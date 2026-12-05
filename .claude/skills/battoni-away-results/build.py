#!/usr/bin/env python3
"""Build an away run's results page: `python3 .claude/skills/battoni-away-results/build.py specs/<id>`.

Reads `results.json` (the run's summary, written by the run's last step) and `decisions.md` (one
block per W#, written by each builder as it decides) from the feature folder, and writes
`results.html` next to them from this skill's `template.html`. Standard library only.
"""

import json
import re
import sys
from pathlib import Path

PLACEHOLDER = "__RESULTS_JSON__"
TEMPLATE = Path(__file__).resolve().parent / "template.html"
HEADING = re.compile(r"^## (W\d+) · (F\d+|verify) · (look|routine) — (\S.*)$")
TOP = (("question", "Question"), ("chosen", "Chosen"), ("example", "Example"))
DETAILS = ("Why", "How it works", "When it matters", "If you reverse it", "To reverse")


class ResultsError(ValueError):
    """An input refused, with the reason."""


def _field(block_id, lines, label):
    prefix = "**%s:** " % label
    found = [line[len(prefix):].strip() for line in lines if line.startswith(prefix)]
    if len(found) != 1 or not found[0]:
        raise ResultsError("%s: no **%s:** line (or more than one)" % (block_id, label))
    return found[0]


def parse_decisions(text):
    """The decisions in `decisions.md`, in file order, each with its top fields and its details."""
    decisions = []
    seen = set()
    for chunk in re.split(r"(?m)^(?=## )", text):
        lines = [line for line in chunk.strip().splitlines() if line.strip()]
        if not lines:
            continue
        match = HEADING.match(lines[0])
        if not match:
            raise ResultsError("a decision heading is not `## W<n> · <F<n>|verify> · <look|routine> — <title>`: %s"
                               % lines[0][:80])
        block_id, phase, tier, title = match.groups()
        if block_id in seen:
            raise ResultsError("%s twice in decisions.md" % block_id)
        seen.add(block_id)
        decision = {"id": block_id, "phase": phase, "tier": tier, "title": title.strip()}
        for key, label in TOP:
            decision[key] = _field(block_id, lines[1:], label)
        decision["details"] = [{"label": label, "text": _field(block_id, lines[1:], label)} for label in DETAILS]
        decisions.append(decision)
    return decisions


def render(results, decisions, template=None):
    """The page: the template with the data embedded, unable to close its own script tag."""
    page = TEMPLATE.read_text(encoding="utf-8") if template is None else template
    data = dict(results)
    data["decisions"] = decisions
    embedded = json.dumps(data, ensure_ascii=False, indent=1).replace("</", "<\\/")
    return page.replace(PLACEHOLDER, embedded, 1)


def main(argv):
    if len(argv) != 1:
        print("usage: build.py <feature folder>", file=sys.stderr)
        return 2
    folder = Path(argv[0])
    try:
        results = json.loads((folder / "results.json").read_text(encoding="utf-8"))
        decisions_md = folder / "decisions.md"
        decisions = parse_decisions(decisions_md.read_text(encoding="utf-8")) if decisions_md.exists() else []
    except (OSError, ValueError) as error:
        print("build.py: %s" % error, file=sys.stderr)
        return 1
    out = folder / "results.html"
    out.write_text(render(results, decisions), encoding="utf-8")
    print("wrote %s (%d decisions)" % (out.resolve(), len(decisions)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
