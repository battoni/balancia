# Verify

> Last stage of the feature flow. A reviewer that never saw the build conversation checks the
> branch against the spec; QA runs in three layers, cheapest first; the PR maps every R# to the
> test that proves it.
>
> **Usage:** `/battoni-verify <id>`
> Reference: `.claude/feature-flow.md`. Reads `intent.md`, `spec.md`, `state.md` and the branch diff only —
> **never `proposal.html`** (the Chrome driver opens it, not you).
> When `plan.md` has a `## QA` block, it reads that block too (Step 2, "One script").

## Step 0 — Preconditions

- `state.md` says every phase is done, with `pre-commit green` on the Done line. Otherwise stop
  and say which phase is missing.
- Set `state.md` to `Stage: verify`.
- Note the suite counts from `state.md`; they go into the PR.

## Step 1 — Review against the spec (Fable finds, you check)

Run it **once**, on the whole branch, before any Chrome round: a finding fixed after QA means QA
runs again. Spawn the `fable-reviewer` agent (user level, `~/.claude/agents/`) with: the path of `spec.md`,
the base (`main`), the sub-projects touched and the rule files that apply to them
(by path — it reads only the ones named), picked by each sub-project's Type as in step 2 of
`.claude/agents/code-reviewer.md`: always `shared-conventions.md`, the `.claude/rules/` files for
an API or an app, and for anything else the row's own `CLAUDE.md` or `README.md` plus the
`RULES.md` chain of the changed files, and the root `REVIEW.md` when it exists. It checks the spec **and** those
conventions: every R# implemented, every A# with a test that asserts it, nothing built that the
spec does not ask for. When `plan.md` has a `## QA` block, send its path too and say that the QA
seeders it names under Data are in scope: given only `spec.md`, the reviewer flagged a planned
`<Feature>QaSeeder` as "built but no R# asks for it" (qa-dryrun, 17/11/2026). Do not send it the
conversation or your opinion of the build.

Give it the diff command, not just the base, so noise never reaches it:
`git diff main...HEAD -- . ':(exclude)*.lock' ':(exclude)**/package-lock.json' ':(exclude)**/vendor/**' ':(exclude)**/*.generated.*' ':(exclude)**/generated/**' ':(exclude)codelumen/rules/**' ':(exclude)codelumen/commands/**' ':(exclude)docs.balancia/.vitepress/data/**'`
(add any generated path the project has). Ask for findings on changed lines only, each tagged
Important / Nit / Pre-existing, the report opening with the count of each. Pre-existing findings
never block: list them in the PR, or open a small track for them.

Never a `general-purpose` agent on Fable: it starts at ~69k tokens of context against ~13k for
`fable-reviewer` (measured 2026-11-03; one such review cost US$ 3.62). Fable needs the owner's
permission (or `#fable` in the session; an away run uses it only when its session had `#fable`
and `## Away run` says `Reviewer: fable-reviewer`); without it, or when `fable-reviewer` is not installed,
spawn `code-reviewer` on Sonnet with the same inputs.

Check each finding in the file before accepting it. Real → fix (red test first when it is
behaviour), `/battoni-pre-commit`, commit. Rejected → one line with the reason; it goes into the PR.
Write one line in `state.md` → `## QA`: `Review: <n> findings, <x> accepted, <y> rejected` — over
features it shows how much of the reviewer's output is noise.

**Re-review the fixes, at most twice.** When the fixes changed code, spawn `code-reviewer` on
Sonnet over the diff of the fix commits only (`git diff <last commit before the fixes>..HEAD`),
with the list of findings already accepted and rejected so none comes back. Two such rounds at
most: a third round's findings mean the approach is wrong — stop, write it in `state.md`, and put
it to the owner (away: a `W#`) instead of another fix.

**Security pass, by path — not by judgment.** When the diff touches any of these, spawn
`security-auditor` (Sonnet) with the same diff command and `REVIEW.md`:
`git diff --name-only main...HEAD -- 'api.balancia/routes/**' '**/Middleware/**' '**/Policies/**' '**/Auth/**' 'api.balancia/config/**' 'api.balancia/database/migrations/**' '**/*Webhook*' '**/*Payment*' '.env*' '**/.env*' '.claude/hooks/**' '.github/workflows/**' 'scripts/**' 'Makefile'`
(add the project's own sensitive paths). An empty list means no pass, and `## QA` says so. Its
HIGH and MEDIUM issues are handled like Important findings (checked, fixed with a red test, or
rejected with the reason); LOW ones go in the PR. With CI switched off, this is the only security
check a feature gets.

## Step 2 — QA, three layers

Each layer starts only when the one before passed.

1. **Tests** — green from the build (every A# has its test), under the phase gate. Run the full
   `/battoni-pre-commit` once on the final branch: the feature's only run of the full app
   Playwright suite (`.claude/feature-flow.md`, Phase gate). Then what only CI ran, for the
   parts the branch touched: `cd api.balancia && composer audit` (api.balancia), `make docs-build` (codelumen),
   `make portal-build` (`docs.balancia/`), `npm test` in the landing (`public.*/`). With CI off,
   nothing else runs them; a red one is a finding like any other, and an advisory with no fix
   yet is a line in the PR.
2. **Chrome driver** — load the `battoni-test-in-chrome` skill. The script comes from the A# list
   (not written by hand); an A# already proved at a width by Playwright gets no Chrome round at
   that width (cite the test in the Preflight). Every round signs in by opening the API's QA login
   link, `/api/qa/login-as/<username>?to=/<route>`, on the API host (local only —
   `QaLoginAsController`). The username comes from the project's QA notes (e.g. `qa.local.md`).
   A round never reuses the session of the round before. When the spec header says `(approved …)`, add the round
   **Compare with the approved demo** described in the skill, with the `## Screens` list of the spec. You judge only the failures and
   the differences.
3. **A person (a tester, the client)** — only when the owner asks. Load
   `battoni-new-qa-session`: one section per R#, each step citing its A#, then a free-use section.

**One script, when `plan.md` has a `## QA` block.** Layers 2 and 3 then run **the same script**,
so a step fixed in Chrome is fixed for the person too, and the steps below replace what layers 2
and 3 say above (a plan without the block keeps them as written):

- **The script**, after layer 1 — spawn one `general-purpose` agent with `model: sonnet`. Give it
  the paths of `spec.md`, `plan.md` (its `## QA` block), the `battoni-test-in-chrome` skill (Passo 1,
  its format) and the app's locale files; it writes `specs/<id>-*/qa-script.md`. One round per R#;
  the round opens with its seed command (`php artisan db:seed --class=<Feature>QaSeeder`, from
  `## QA` → Data) and its QA login link; each step is action → the exact label on screen, in the
  language `## QA` → Env names (never guessed from the code's default: it guessed pt-BR once and
  the app showed English) → the A# it checks. An A# already proved at a width by Playwright is marked
  `Chrome: skip (<test>)` at that width; the person still gets the step. **Only invented records**:
  the ones the QA and demo seeders create, never a value from a database pulled from production.
  Commit it.
- **Chrome driver** — layer 2 runs `qa-script.md` as the skill's script (it skips Passo 1), with
  the same login and Compare rules. A step that was wrong is fixed **in `qa-script.md`**, so the
  person never meets it. **The rounds run on the data the person will have:** when `## QA` → Human
  round says yes, a separate local database built only by `migrate:fresh --seed` and the QA seeder
  (`DB_DATABASE=<project>_qa<n>`), never a production pull. `qa-script.md` → `## Resultados` opens
  with the database the rounds ran on.
- **A person** — layer 3 runs when `## QA` → Human round says yes, not only when the owner asks.
  Spawn one `general-purpose` agent with `model: sonnet` that loads `battoni-new-qa-session` and
  turns `qa-script.md` into the Claude Docs doc, one section per R#, each step citing its A#, then
  the free-use section: the steps and labels are already checked, so it reads no code and no i18n.
  That holds only when `## Resultados` names a seeders-only database; when the rounds ran on other
  data, the skill's data inventory and Chrome pre-check run before the doc is shared. It returns
  only the link; the doc is private until the owner shares it. When `## QA` says "merge waits", the
  PR stays a draft and `state.md` → Next is "<tester> runs the doc, then
  `/battoni-qa-result <link>`". The doc's link goes into `state.md` → `## QA` the moment it exists
  (`Layer 3 (human, <tester>, <env>): pending. <title> <link>`): it is how `/battoni-qa-result`
  finds this feature days later, merged or not.
  *Retired 16/11/2026: "layer 3 only when the owner asks", for a plan with a `## QA` block.* In a
  downstream project nobody asked until after the merge, so the script was written last, at
  140–209k of context (US$ 4.70 with its unplanned seeder), and it could no longer gate the merge.

Each layer's result is one line in `state.md` → `## QA`.

**Away mode** (`/battoni-run`): layer 3 (the person's round) never runs, it is listed as owed in the PR. With
`Chrome QA: off` in `## Away run`, layer 2 does not run either: `## QA` and the PR list every
round as owed. Nobody answers questions: see the last bullet below.
With a `## QA` block, away mode writes the script and the human doc as above; the person's round
itself is owed, in the PR. With `Chrome QA: off`, the human doc is not written either, since its
steps were never checked.

Problems found:
- **violates an A#** → a bug: a failing test, then the fix (in this branch while it is open; after
  merge, the small track with its own ID, citing the R#);
- **outside the spec** → either the script was wrong (fix the script) or it is a new wish: a new
  D# for the owner, or a new intent. Never fix silently. Away, it is a `W#` and a line in the PR
  for the owner, never built.

## Step 3 — PR

Load `/battoni-create-pr`. Title `<id>: <imperative subject>`. The body opens with the intent's
problem and outcome in two lines and a table **R# → test file::test name**, then the review
findings not applied with the reason, the QA lines, the suite counts, and the three lines of
`/battoni-create-pr`'s `## Risk`: risk, how to revert, and what needs the owner's eyes. As the branch's last
commit, set `state.md` to `Stage: delivered — PR #<n>` and Next to "merge": once merged, it is true.
With a human doc, the QA lines carry its link and whether the merge waits for it; when it waits,
Next is the human round instead of "merge".

End with: the PR link, layers passed, anything that could not be tested and why.
When there is a human doc: its link and "share it with <tester> with edit permission".
