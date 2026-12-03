#!/usr/bin/env node
// The lab's `--agent-cmd` for tea-skill-runner: runs Claude Code on the skill under a Seatbelt profile,
// then records what the run left on disk, so the oracles read the spec and deck as written instead of
// the model's account of them.
//
// 1. Files the request embeds between `<<<lab-file <path>` and `lab-file>>>` are written into the working
//    directory and digested; the blocks are removed from the prompt the model sees.
// 2. The runner's `--json-schema` lists every case ID with an `observed` field. The model gets the schema
//    narrowed to the IDs its request names, without `observed`, which only this wrapper fills.
// 3. After the model answers, `observe.py` reads the spec and deck each answer names, reruns the generator
//    on that spec, and compares the embedded files with their digests.
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { mkdirSync, mkdtempSync, readFileSync, realpathSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve, sep } from "node:path";

const HERE = dirname(new URL(import.meta.url).pathname);
const config = JSON.parse(readFileSync(join(HERE, "host.json"), "utf8"));
const SANDBOX = "/usr/bin/sandbox-exec";
const CLAUDE_TIMEOUT_MS = 230000;
const FILE_BLOCK = /<<<lab-file ([^\n]+)\n([\s\S]*?)\nlab-file>>>\n?/g;
const NAMED_IDS = /^The case ID to answer: ([a-z0-9-]+)\.$/m;

function subpaths(paths) {
  return [...new Set(paths)].map((path) => `(subpath ${JSON.stringify(path)})`).join(" ");
}

function both(path) {
  try {
    return [path, realpathSync(path)];
  } catch {
    return [path];
  }
}

function sha256(bytes) {
  return createHash("sha256").update(bytes).digest("hex");
}

function argValue(args, flag) {
  const index = args.indexOf(flag);
  return index >= 0 && index + 1 < args.length ? index : -1;
}

function materialize(prompt, cwd) {
  const inputs = {};
  const visible = prompt.replace(FILE_BLOCK, (_, path, body) => {
    const target = resolve(cwd, path.trim());
    if (!target.startsWith(cwd + sep)) throw new Error(`lab-file path escapes the workspace: ${path}`);
    mkdirSync(dirname(target), { recursive: true });
    const bytes = Buffer.from(`${body}\n`, "utf8");
    writeFileSync(target, bytes);
    inputs[path.trim()] = sha256(bytes);
    return "";
  });
  return { visible, inputs };
}

function modelSchema(full, prompt) {
  const named = NAMED_IDS.exec(prompt);
  if (!named) throw new Error("The request names no case ID");
  const id = named[1];
  const answer = full.properties?.[id];
  if (!answer) throw new Error(`The runner's schema does not list case ${id}`);
  const { observed: _observed, ...properties } = answer.properties;
  const narrowed = { ...answer, properties, required: answer.required.filter((key) => key !== "observed") };
  return { id, schema: { ...full, properties: { [id]: narrowed }, required: [id] } };
}

function profile(cwd, scratch) {
  return [
    "(version 1)",
    "(allow default)",
    `(deny file-read* file-write* ${subpaths(config.withheld.flatMap(both))})`,
    "(deny file-write*)",
    `(allow file-write* ${subpaths([
      ...both(cwd),
      ...both(scratch),
      ...both("/private/tmp"),
      ...both(config.uvCache),
      "/dev",
    ])})`,
  ].join("\n");
}

function environment(scratch) {
  const env = Object.fromEntries(
    Object.entries(process.env).filter(
      ([key]) => !key.startsWith("ANTHROPIC_") && !key.startsWith("CLAUDE_CODE_USE_") && key !== "CLAUDECODE",
    ),
  );
  delete env.CLAUDE_CONFIG_DIR;
  env.HOME = config.home;
  env.TMPDIR = scratch;
  env.XDG_CACHE_HOME = join(scratch, "cache");
  env.UV_CACHE_DIR = config.uvCache;
  return env;
}

function observe(cwd, answer, inputs, env, since) {
  const child = spawnSync(
    config.uv,
    [
      "run",
      "--script",
      join(HERE, "observe.py"),
      "--cwd",
      cwd,
      "--spec",
      answer.specPath ?? "",
      "--deck",
      answer.deckPath ?? "",
      "--inputs",
      JSON.stringify(inputs),
      "--since",
      String(since),
    ],
    { cwd, env, encoding: "utf8", maxBuffer: 8 * 1024 * 1024, timeout: 60000, killSignal: "SIGKILL" },
  );
  if (child.error) throw child.error;
  if (child.status !== 0) throw new Error(`observe.py exited ${child.status}: ${child.stderr}`);
  return JSON.parse(child.stdout);
}

function run() {
  const args = process.argv.slice(2);
  if (args.includes("--version")) {
    const child = spawnSync(config.claude, ["--version"], { encoding: "utf8" });
    process.stdout.write(child.stdout);
    process.exit(child.status ?? 4);
  }
  const cwd = realpathSync(process.cwd());
  const scratch = realpathSync(mkdtempSync(join(tmpdir(), "slides-lab-")));
  try {
    const { visible, inputs } = materialize(readFileSync(0, "utf8"), cwd);
    const schemaIndex = argValue(args, "--json-schema");
    if (schemaIndex < 0) throw new Error("Expected the runner's --json-schema argument");
    const { id, schema } = modelSchema(JSON.parse(args[schemaIndex + 1]), visible);
    const claudeArgs = [...args];
    claudeArgs[schemaIndex + 1] = JSON.stringify(schema);
    claudeArgs.push("--setting-sources", "", "--no-session-persistence", "--effort", config.effort);
    const env = environment(scratch);
    // Files older than this run (a shared /tmp path a previous trial wrote) never count as this run's output.
    const since = Date.now() / 1000 - 1;
    mkdirSync(env.XDG_CACHE_HOME, { recursive: true });
    const child = spawnSync(SANDBOX, ["-p", profile(cwd, scratch), config.claude, ...claudeArgs], {
      cwd,
      env,
      input: visible,
      encoding: "utf8",
      maxBuffer: 16 * 1024 * 1024,
      killSignal: "SIGKILL",
      timeout: CLAUDE_TIMEOUT_MS,
    });
    if (child.error) throw child.error;
    if (child.stderr) process.stderr.write(child.stderr);
    let envelope;
    try {
      envelope = JSON.parse(child.stdout);
    } catch {
      process.stdout.write(child.stdout);
      process.exit(child.status ?? 4);
    }
    const answer = envelope?.structured_output?.[id];
    if (child.status === 0 && !envelope.is_error && answer && typeof answer === "object") {
      answer.observed = observe(cwd, answer, inputs, { ...env, XDG_CACHE_HOME: join(scratch, "observe-cache") }, since);
    }
    process.stdout.write(`${JSON.stringify(envelope)}\n`);
    process.exit(child.status ?? 4);
  } finally {
    rmSync(scratch, { recursive: true, force: true });
  }
}

run();
