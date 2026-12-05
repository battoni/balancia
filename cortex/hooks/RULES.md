# Claude Code hooks — rules

The hooks live in `.claude/hooks/`; their tests live here (`test_claude_hooks.py`), because every
file in `.claude/hooks/` becomes a row of the features catalogue. Run:
`python3 cortex/hooks/test_claude_hooks.py`.

- A hook fails open: a payload it cannot read exits 0, an internal error exits 1 (Claude Code
  shows it and runs the command). Only exit 2 blocks. A guard that breaks every Bash call is worse
  than no guard.
- `pre-bash-guard.sh` reads where a command runs (the payload's `cwd`, then `cd`, `git -C`,
  `env -C`), not only what it says. The main checkout refuses a branch move, `commit`, `merge`,
  `cherry-pick`, `revert`, `rebase`, `am`, `branch -f|-m|-M|-d|-D` (and their long forms),
  `update-ref`, a writing `symbolic-ref`, `reset --hard|--keep|--merge`, a `reset`
  to another commit, `pull --rebase|-r|--no-ff`, a `pull` of a branch other than `main`, and
  `gh pr checkout`; the `--abort`/`--quit` forms pass. A worktree refuses a move off its own branch,
  `rebase <upstream> <other branch>` included.
- The main checkout also refuses taking work that is not main's into its tree without moving HEAD:
  `git stash pop|apply|branch` (the stash stack is shared by every worktree, so a pop there takes
  another session's work), `git read-tree -u`, and a restore from a revision off main's line
  (`restore --source=<rev>`, `checkout <rev> -- <path>`). `HEAD`, `@`, `main`, `origin/main` and
  their `~`/`^` ancestors are main's line, so the owner's recovery stays open: `git restore <path>`,
  `git checkout -- <path>`, `git checkout origin/main -- <path>`, plain `git pull`, `--abort`.
- The force push (`--force*`, a `-…f` flag, a `+refspec`) is read per parsed command, like the branch
  guard: wrappers, `-C`, `bash -c`, `eval` and a heredoc feeding a shell do not hide it, and quoted
  text or a heredoc body never matches. As a text pattern it spanned quotes and newlines and refused
  a state.md edit whose heredoc mentioned a push and, lines later, a `-f` (16/11/2026); the pattern is
  kept only for a command with unbalanced quotes, which the parser cannot split. `sudo`, `doas` and
  `ssh <host> <command>` do not hide it either: the per-command reader let all three through until
  the F31 review (16/11/2026), which the text pattern had refused; the words after an `ssh` host are
  read as the script the remote shell runs (only for the force push: a remote commit is not the
  main checkout's). The value of `-o`/`--push-option` is not a `+refspec`. Every sudo option that
  takes a value is read as one (`-h host` included: it let the push through until the F32 review).
  sudo's `-h`, `-a` and `-c` (and `--auth-type`, `--login-class`) are read both ways, as a flag and
  as taking a value, and a command refused by either reading is refused, branch guard included:
  taking a value only, the F32 fix let `sudo -h git push -f` through with `git` read as the host,
  which the flag reading had refused (F33 review, 16/11/2026; W157).
- A raw-disk write is a redirect to a whole disk or `dd … of=<disk>` (`sd*`, `hd*`, `vd*`, `xvd*`,
  `nvme*`, `mmcblk*`, macOS `disk*`/`rdisk*`). Only the redirect was read until the F32 review
  (16/11/2026), though CLAUDE.md said the guard blocks raw-disk writes. Since the F33 review both are
  read per parsed command like the force push: the shell's quotes are gone (`of='/dev/sda'`,
  `> "/dev/sda"` passed as text patterns), any `dd` word counts (`sudo dd`, `find -exec dd`), nested
  scripts and `ssh` are read, and a mention is text (`echo 'dd of=/dev/sda'`, a commit message, a
  heredoc body, `grep of=/dev/sda log` were refused as text). The text patterns, with an optional
  quote, are kept only for unbalanced quotes. A `$(…)` or backtick inside double quotes or an
  unquoted heredoc body runs, so for the force push and the raw-disk writes its script is read as
  commands (`echo "$(dd of=<disk>)"` passed the first per-command scan, which the text patterns had
  refused; F33 re-review). Single-quoted text and a quoted-delimiter heredoc stay inert. The branch
  guard still reads such a substitution as text (Known Gaps). Reading a disk (`if=`) and `of=` a file or `/dev/null`
  pass.
- What it reads as commands: each simple command between `;`, `&&`, `||`, `|`, `&`, `(`, `)`, an
  unquoted backtick and newlines (a `\<newline>` joins the line first), after dropping `VAR=x`, `rtk`, `env`, `nice`,
  `time`, `timeout`, `xargs`, `nohup`, `sudo`, `doas` and their options (read the way getopt reads
  them: `-uroot` is `-u root`; `env -C`/`sudo -D` move the place); the script of `bash -c`/`sh -c`/`zsh -c` and `eval`. Never a quoted argument, and
  never a heredoc body (unless the heredoc feeds a shell).
- `cd -` returns to the place before the last `cd` in the same command; with none, the place is
  unknown and read as the main checkout (the strictest reading), never as a folder named `-`. The
  refusal says so and names the way out (`cd <absolute path>`, `git -C <path>`): the payload carries
  only `cwd`, never the shell's `OLDPWD`, and the hook's own `OLDPWD` is Claude Code's, not the
  Bash tool shell's, so nothing can name that folder.

## Known Gaps

- **git 2.31 or later.** The branch guard asks `git rev-parse --path-format=absolute`; an older git
  fails the call and the guard is silently off (the pattern list still runs). Every machine that
  runs these hooks has a newer git today; nothing checks it.
- **`main` is a literal.** A `pull` counts as safe in the main checkout only when it names `main`
  (or no branch); a repo whose default branch is `master` would see `git pull origin master`
  refused. Same literal as `scripts/worktree.py` (see `scripts/RULES.md`).
- **A script file is not read.** `bash ./x.sh` or `make <target>` running a commit in the main
  checkout passes: the guard reads the command text, not what it calls.
- **A command built at run time is not read.** The parser reads words as written, so a git command
  whose name or subcommand only exists once the shell expands it passes: `$(echo git) commit`,
  `g=git; $g commit`, `find . -exec git commit …`, `python3 -c "os.system('git commit')"`,
  `echo "$(git commit)"` (a substitution inside double quotes is read as text) and a git alias
  (`git ci` for `commit`). Reading them would need a shell, not a parser.
- **Main's tree can still be dirtied by file-level writes.** `git clean -fd` and `git apply` change
  files in the main checkout without touching HEAD or another revision, the same class as `rm`,
  `sed -i` or an Edit, which the guard does not read either; the work they leave can never be
  committed there, and `git restore`/`git checkout -- <path>` undo it (W148).
- **Only two raw-disk writers are read.** `tee /dev/sda`, `cp x /dev/sda`, `cat x >| /dev/sda` (the
  `|` splits it), `pv`/`mkfs`/`diskutil` and the like pass, and so do device-mapper, loop and md
  devices (`/dev/dm-0`, `/dev/mapper/*`, `/dev/loop0`, `/dev/md0`). The rule names the redirect and
  `dd`, the two forms CLAUDE.md promises; a whole list of writers is a blacklist that never ends
  (F33 review, 16/11/2026; W158). A quoted word with no space that holds a redirect
  (`echo 'x>/dev/sda'`) is still refused: once parsed it reads like `x>/dev/sda`.
