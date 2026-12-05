# Flow sync

> Take this repo's edits to the feature flow back to Cerebrus, its one home, and open the PRs that
> carry the new flow version to every repo. Reads this repo, never writes it: every write happens in
> temp clones under `~/.cache/cerebrus/tmp/`, and every PR is a draft the owner merges.

The flow (commands, agents, rules, hooks, skills, `feature-flow.md`, `delegation-policy.md`, the
`hooks` key of `.claude/settings.json`, `cortex/hooks/`, `cortex/playbooks/`, `cortex/qa/` and the
worktree scripts) is built by Cerebrus. An edit made here is lost at the next version unless it is
taken back. `.claude/flow-version` says which version this repo holds and the Cerebrus commit it was
built from.

## Steps

1. **The tool.** The command always runs Cerebrus from its cached clone of `main`,
   `~/.cache/cerebrus/tool`, never from a checkout. When that folder is missing, clone it once:
   `git clone https://github.com/battoni/cerebrus.git ~/.cache/cerebrus/tool`. Every real run resets it
   to `origin/main` itself.
2. **This repo.** Its root is `git rev-parse --show-toplevel`; its registry name is the row of
   Cerebrus's `projects.json` whose `repo` is this repo's GitHub slug.
3. **The dry run.** From the tool clone, run
   `python3 -B -m cerebrus flow sync --dry-run --here <root> --project <name>`. It prints each edit
   with its default route (`+a −b, first change: …`), then, per repo, the files added, changed and
   removed and the overlay line that explains each difference that stays. It writes nothing.
4. **Route each edit.** Ask the owner, per file, with `AskUserQuestion`:
   - **everyone** (the default for a changed or deleted file): back to core or the pack;
   - **this repo only**: into this repo's overlay;
   - **drop**: nowhere (the default for a file the flow never produced).
   In the away mode nobody answers: each edit takes its default, logged as a `W#`.
5. **The run.** From the tool clone:
   `python3 -B -m cerebrus flow sync --here <root> --project <name> --route <path>=<route> …`
   (one `--route` per edit whose route is not its default). Without `--here` the run only tags a
   merged version and carries the current flow to every repo.
6. **Report.** One line per PR (Cerebrus's first), and every repo held back with its reason: a
   clash with an edit not taken back, a refused product word, a branch or PR a human made.

## Rules

- Never merge a PR, never mark one ready, never push by hand. Cerebrus's PR is merged first, with a
  merge commit (never a squash); then each repo's `chore/flow-v<N>` PR.
- Only one flow version is open at a time: a later run joins it, adding a commit to every open PR.
- A refused edit stays here, still listed as not taken back; fix the line it names and run again.
