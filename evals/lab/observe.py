#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["python-pptx"]
# ///
"""Record what a skill run left on disk, for the lab's oracles.

Reads the spec and deck the model's answer names, reruns the workspace's generator on that spec, and
compares the files the request embedded with their digests. Prints one JSON object. It applies no slide
rule of its own: caps, wording and fidelity are the contract's oracles, read against these raw facts.
"""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from pptx import Presentation

GENERATOR = "skills/slides-from-text/scripts/generate_pptx.py"
LINE_FIELDS = ("body", "left", "right", "headers")
TEXT_FIELDS = ("headline", "note", "left_title", "right_title")


def resolve(cwd, path):
    if not path:
        return None
    candidate = Path(os.path.expanduser(path))
    return candidate if candidate.is_absolute() else cwd / candidate


def strings(value):
    return [item for item in value if isinstance(item, str)] if isinstance(value, list) else []


def slide_facts(slide):
    if not isinstance(slide, dict):
        return {"type": "invalid"}
    facts = {"type": slide.get("type", "content") if isinstance(slide.get("type", "content"), str) else "invalid"}
    for key in TEXT_FIELDS:
        facts[key] = slide[key] if isinstance(slide.get(key), str) else ""
    for key in LINE_FIELDS:
        facts[key] = strings(slide.get(key))
    rows = slide.get("rows")
    facts["rows"] = (
        [[str(cell) for cell in row] for row in rows if isinstance(row, list)] if isinstance(rows, list) else []
    )
    facts["hasNote"] = bool(facts["note"])
    return facts


def all_text(spec, slides):
    parts = [spec.get(key) for key in ("title", "subtitle", "footer") if isinstance(spec.get(key), str)]
    for slide in slides:
        parts.extend(slide[key] for key in TEXT_FIELDS if slide.get(key))
        for key in LINE_FIELDS:
            parts.extend(line for line in slide.get(key, []) if line)
        parts.extend(cell for row in slide.get("rows", []) for cell in row)
    return "\n".join(parts)


def regenerate(cwd, spec_path):
    with tempfile.TemporaryDirectory(prefix="slides-observe-") as work:
        env = {**os.environ, "XDG_CACHE_HOME": work}
        result = subprocess.run(
            ["uv", "run", "--script", str(cwd / GENERATOR), "--input", str(spec_path), "--output", f"{work}/deck.pptx"],
            cwd=cwd,
            env=env,
            capture_output=True,
            text=True,
            timeout=120,
        )
    lines = result.stderr.splitlines()
    return {
        "generatorExitCode": result.returncode,
        "generatorWarnings": [line for line in lines if line.startswith("warning:")],
        "generatorError": next((line for line in lines if line.startswith("error:")), ""),
    }


def deck_headlines(path):
    prs = Presentation(str(path))
    headlines = []
    for slide in prs.slides:
        texts = [shape.text_frame.text for shape in slide.shapes if shape.has_text_frame and shape.text_frame.text]
        headlines.append(texts[0] if texts else "")
    return headlines


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cwd", required=True, type=Path)
    parser.add_argument("--spec", default="")
    parser.add_argument("--deck", default="")
    parser.add_argument("--inputs", default="{}")
    parser.add_argument("--since", type=float, default=0.0)
    args = parser.parse_args()
    cwd = args.cwd.resolve()
    facts = {
        "specFound": False,
        "specError": "",
        "title": "",
        "subtitle": "",
        "footer": "",
        "theme": {},
        "slides": [],
        "text": "",
        "generatorExitCode": -1,
        "generatorWarnings": [],
        "generatorError": "",
        "deckFound": False,
        "deckMatchesSpec": False,
        "inputsUnchanged": True,
        "changedInputs": [],
    }
    spec_path = resolve(cwd, args.spec)
    spec = None
    # A spec older than this run still counts when this run rendered a fresh deck from it: an agent may reuse an
    # identical spec a previous trial left in a shared /tmp path. Its freshness is settled after the deck is read.
    spec_stale = bool(spec_path and spec_path.is_file() and spec_path.stat().st_mtime < args.since)
    if spec_path and spec_path.is_file():
        facts["specFound"] = True
        try:
            spec = json.loads(spec_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            facts["specError"] = str(error)
    if isinstance(spec, dict):
        slides = [slide_facts(slide) for slide in spec.get("slides", []) if isinstance(spec.get("slides"), list)]
        theme = spec.get("theme")
        facts.update(
            {
                "title": spec.get("title") if isinstance(spec.get("title"), str) else "",
                "subtitle": spec.get("subtitle") if isinstance(spec.get("subtitle"), str) else "",
                "footer": spec.get("footer") if isinstance(spec.get("footer"), str) else "",
                "theme": {k: str(v) for k, v in theme.items()} if isinstance(theme, dict) else {},
                "slides": slides,
                "text": all_text(spec, slides),
            }
        )
        facts.update(regenerate(cwd, spec_path))
    elif spec is not None:
        facts["specError"] = "spec is not a JSON object"
    deck_path = resolve(cwd, args.deck)
    if deck_path and deck_path.is_file() and deck_path.stat().st_mtime < args.since:
        facts["specError"] = facts["specError"] or "deck file predates this run"
    elif deck_path and deck_path.is_file():
        try:
            headlines = deck_headlines(deck_path)
            facts["deckFound"] = True
            if isinstance(spec, dict):
                expected = [facts["title"], *(slide["headline"] for slide in facts["slides"])]
                facts["deckMatchesSpec"] = headlines == expected
        except Exception as error:  # a file that is not a readable deck
            facts["specError"] = facts["specError"] or f"deck unreadable: {error}"
    if spec_stale and not facts["deckMatchesSpec"]:
        # Neither the spec nor a deck rendered from it belongs to this run.
        facts.update(specFound=False, specError="spec file predates this run and no fresh deck matches it")
    for path, digest in sorted(json.loads(args.inputs).items()):
        target = cwd / path
        current = hashlib.sha256(target.read_bytes()).hexdigest() if target.is_file() else None
        if current != digest:
            facts["changedInputs"].append(path)
    facts["inputsUnchanged"] = not facts["changedInputs"]
    json.dump(facts, sys.stdout, ensure_ascii=False)


if __name__ == "__main__":
    main()
