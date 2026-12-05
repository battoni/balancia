---
name: battoni-away-results
description: Build an away run's results page, `specs/<id>/results.html`. It's a local file the owner opens when they come back. It covers what was built, how the run went, the problems found, every decision taken while they were away (in plain words, with an example, a Details side panel, and Keep / Reverse / Ask me buttons that build one line to paste back), and what needs them, with exact steps. Load at the end of `/battoni-run` (Step 3), or when asked for "the results page", "results.html" or "rebuild the results".
---

# battoni-away-results

The owner comes back from an away run to several projects at once. The PR's dense `W#` list and the closing message make them dig back into the process, so this page explains instead:

- what was built;
- how the run went;
- what went wrong;
- each decision taken for them;
- what is now on them.

It respects their time: plain words, an example for every decision, details one click away, never in the way.

## Inputs, both in `specs/<id>/`

- **`decisions.md`**: one block per `W#`. Each builder writes its block when it takes the decision, because that is the only moment the reasoning exists (`.claude/feature-flow.md`, "Decided while you were away"). The format:

  ```
  ## W3 · F2 · look — Where files that could go either way are placed
  **Question:** One plain sentence. No file, function or variable names.
  **Chosen:** What was picked, in plain words.
  **Example:** A concrete scenario in one of the owner's real repos.
  **Why:** Why this option over the others (name them briefly).
  **How it works:** The mechanics; code names in backticks are fine here.
  **When it matters:** When the owner would notice it, or "Almost never: …".
  **If you reverse it:** What changes for the owner and the repos.
  **To reverse:** The exact change.
  ```

  The heading is `## W<n> · <F<n> | verify> · <look | routine> — <title of about 8 words>`.
  - **look**: it changes what the owner sees or must do, what reaches other repos, or what gets pushed, merged or tagged; a later feature depends on it; or it is costly to undo.
  - **routine**: internal layout, naming, test mechanics. It is invisible outside the repo and cheap to undo.

  Choose honestly: a page of fifty `look` cards is the wall this skill exists to remove.

- **`results.json`**: written in Step 3 by the run's coordinator from `state.md`, `plan.md`, the PR body and the run's own notes. The schema:

  ```json
  {
    "id": "<id>", "title": "<the feature, in plain words>", "repo": "<repo>", "generated": "<YYYY-MM-DD>",
    "outcome": {"status": "done | blocked | stopped", "line": "<one plain sentence>"},
    "pr": {"number": 3, "url": "https://github.com/…"},
    "run": {"started": "<date time>", "ended": "<date time>", "phases": 20, "retries": 0},
    "stats": [{"label": "Unit tests", "value": "922", "note": "70 pinned"}],
    "built": [{"title": "…", "plain": "…", "example": "…", "details": [{"label": "How", "text": "…"}]}],
    "phases": [{"id": "F1", "title": "…", "attempts": 1, "commit": "abc1234"}],
    "problems": [{"title": "…", "plain": "…", "status": "fixed | open | owed", "details": [{"label": "Why", "text": "…"}]}],
    "needs": [{"title": "…", "plain": "…", "steps": ["…"],
               "links": [{"label": "…", "href": "file:///abs/path | https://…"}],
               "details": [{"label": "Why", "text": "…"}],
               "choices": {"prompt": "…", "prefix": "<id> routes", "copy": "Copy routes", "then": "…",
                           "items": [{"key": "<what the line names>", "label": "…", "plain": "…",
                                      "options": ["repo", "drop"], "suggested": "repo"}]}}]
  }
  ```

  `choices` is optional: use it when a need is a list of small picks (routes, keep or drop). Each item shows its options with the suggestion already picked, and **Copy** builds one line, `<prefix>: <key> = <pick> · …`, for the owner to paste into a session. Never send the owner to a raw data file (a TSV, a log) to make the picks.

  Leave out `decisions`: `build.py` fills it from `decisions.md`.

## Writing rules

- The reader has a minute or two per item. Use plain English and short sentences. Define project jargon in a few words the first time it appears.
- **`needs`** is the most important section. Each item says what it is and why it is on the owner, gives concrete examples from the real files, and lists `steps` so exact that they can be followed without opening anything else: the command, which repo, what to decide. Give every file as a `file://` absolute link, and never truncate a path.
- **A step that was never proven on a real repo starts with `**Untested:**`**, for example a command that only ran on fakes or in tests, or one you suggest that the run never used. The owner follows these steps on real repos. An unmarked step reads as proven, and a wrong one costs more than a pause to recheck.
- **Rebuild the page when what it describes changes.** A decision reversed, a route chosen, or a new dry run makes its steps out of date.
- **`built`**: 4–7 items, each with an example of using it.
- **`problems`**: review findings, fixed and left open (with the reason), Chrome checks still owed, and a pitfall worth knowing.
- Text fields accept `code` in backticks and **bold** only.
- Never invent anything. When a fact can't be confirmed, say so. Every past transcript is local: the coordinator's session is `~/.claude/projects/<cwd-slug>/<session>.jsonl`, and its builders are under `<session>/subagents/`. Read the slice you need there.

## Build

```sh
python3 .claude/skills/battoni-away-results/build.py specs/<id>
```

This writes `specs/<id>/results.html`, embedding both inputs in `template.html`. A `decisions.md` block missing a field, or with a bad heading, is refused with its `W#`: fix the block, never the script. Commit `results.json`, `decisions.md` and `results.html` with `state.md`.

## On the page

- **Needs you** comes first, then the decisions:
  - `look` decisions are full cards;
  - `routine` decisions are one-line rows;
  - every decision has **Details**, a side panel with Why, How it works, When it matters, If you reverse it and To reverse.
- **Keep / Reverse / Ask me** are remembered in the browser. **Copy answers** builds one line, for example `<id>: reverse W3, W17 · ask W40 · keep the rest`.
- The owner pastes that line into a session in the repo. For each `reverse`, follow its **To reverse** (a spec change becomes a `C#`), with a red test first where code changes. For each `ask`, explain that decision in chat with its Details and its transcript. Then rebuild the page.

The page is local: open it at its absolute path. It becomes an Artifact only when the owner asks.
