#!/usr/bin/env python3
"""Feed the Claude Code hooks a real hook payload on stdin and check what they do.

Claude Code hands a PreToolUse/PostToolUse hook its input as JSON on stdin, with the tool's
arguments under `tool_input` and `file_path` as an ABSOLUTE path. The first version of these
hooks read a `CLAUDE_TOOL_INPUT` variable that is never set and matched `api.balancia/*.php` against
an absolute path, so neither ever fired. These tests pipe the payload exactly as it arrives.

`CLAUDE_HOOK_DRY_RUN=1` makes post-edit.sh print the formatter command instead of running it.

The tests live here, not in .claude/hooks/, because every file in that directory becomes a
row of the features catalogue (app.balancia/scripts/build-features.mjs).

Run: python3 cortex/hooks/test_claude_hooks.py
"""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HOOKS = ROOT / '.claude' / 'hooks'


def run_hook(script: str, payload: object, dry_run: bool = False, project_dir: Path = ROOT) -> subprocess.CompletedProcess:
    env = {**os.environ, 'CLAUDE_PROJECT_DIR': str(project_dir)}
    env.pop('CLAUDE_TOOL_INPUT', None)

    if dry_run:
        env['CLAUDE_HOOK_DRY_RUN'] = '1'

    stdin = payload if isinstance(payload, str) else json.dumps(payload)

    return subprocess.run(
        ['bash', str(HOOKS / script)],
        input=stdin,
        capture_output=True,
        text=True,
        env=env,
        cwd='/',
        timeout=30,
    )


def bash_payload(command: str) -> dict:
    return {'hook_event_name': 'PreToolUse', 'tool_name': 'Bash', 'tool_input': {'command': command}}


def edit_payload(relative: str) -> dict:
    return {
        'hook_event_name': 'PostToolUse',
        'tool_name': 'Edit',
        'tool_input': {'file_path': str(ROOT / relative)},
    }


class PreBashGuardTest(unittest.TestCase):
    BLOCKED = [
        'git push --force',
        'git push -f origin main',
        'git push origin main --force',
        'git push origin main -f',
        'rm -rf /',
        'rm -rf / --no-preserve-root',
        'rm -rf /*',
        'rm -rf ~',
        'rm -rf ~/',
        'sqlite3 db "DROP TABLE users"',
        'mysql -e "drop table users"',
        'cat x > /dev/sda',
        # The force push is read per parsed command: wrappers, nested shells and `-C` do not hide it.
        'git push origin +main',
        'git push origin +refs/heads/x:refs/heads/x',
        'git push --force-with-lease',
        'rtk git push -f',
        'git -C x push -uf origin y',
        'env -i git push --force',
        'cd x && git push --force',
        "bash -c 'git push -f origin x'",
        "bash <<'EOF'\ngit push -f\nEOF",
        'echo `git push -f`',
        # Privilege and remote wrappers run the command too (allowed between 9afe816 and the F31
        # review fix, refused by the old text pattern).
        'sudo git push --force',
        'sudo -u bob git push -f origin x',
        'sudo -E -u bob -- git push --force',
        'sudo --user=bob git push +main',
        'doas git push -f',
        'doas -u bob git push --force',
        'ssh host git push --force',
        'ssh -p 22 -i key host git push -f origin x',
        "ssh host 'git push --force'",
        "ssh -t host 'cd repo && git push -f'",
        'sudo ssh host git push --force',
        # Every sudo option that takes a value hides nothing (`-h host` let the push through until
        # the F32 review, 16/11/2026).
        'sudo -h host git push -f',
        'sudo -hhost git push --force',
        'sudo -p prompt git push -f',
        'sudo -r role -t type git push -f',
        'sudo -T 5 -U bob git push -f',
        'sudo -R /x git push -f',
        'sudo -a style -c class git push -f',
        # A raw-disk write through `dd` (passed until the F32 review, though CLAUDE.md said the
        # guard blocks it), also behind sudo and on other disk names.
        'dd if=x of=/dev/sda',
        'sudo dd if=img of=/dev/sdb bs=4M',
        'dd if=img of=/dev/disk2',
        'sudo dd if=img of=/dev/rdisk2 bs=1m',
        'dd if=img of=/dev/nvme0n1',
        'cat img > /dev/disk2',
        # A bare `-h` before a command word is sudo's flag, not a host that swallows the command
        # (`sudo -h git push -f` passed after the F32 fix made `-h` take a value; F33 review).
        'sudo -h git push -f',
        'sudo -h /usr/bin/git push --force',
        'sudo -h rtk git push -f',
        'sudo -h env git push -f',
        'sudo -h -u bob git push -f',
        'sudo -a git push -f',
        'sudo -c git push --force',
        'sudo --auth-type git push -f',
        'sudo -u git git push -f',
        # The shell strips the quotes, so a quoted disk is the same disk (passed until the F33
        # review), and the disk checks are read per parsed command: redirects in every form,
        # nested shells and wrappers.
        "dd of='/dev/sda'",
        'dd if=x of="/dev/sda"',
        "cat x > '/dev/sda'",
        'cat x >"/dev/sdb"',
        'echo hi>/dev/sda',
        'echo hi> /dev/sda',
        'cat x >> /dev/sda',
        'cat x 1>/dev/sda',
        'cat x &>/dev/sda',
        "bash -c 'dd if=x of=/dev/sda'",
        "bash -c 'cat x > /dev/sda'",
        'rtk proxy dd if=x of=/dev/sda',
        '/bin/dd if=x of=/dev/sda',
        'echo $(dd if=x of=/dev/sda)',
        'find . -name img -exec dd if={} of=/dev/sda \\;',
        "ssh host 'dd if=x of=/dev/sda'",
        # Unbalanced quotes fall back to the text patterns.
        'dd if=x of=/dev/sda "',
        # A substitution runs inside double quotes and an unquoted heredoc body (refused by the
        # text patterns, allowed by the first per-command scan; F33 re-review).
        'echo "$(cat x > /dev/sda)"',
        'echo "$(dd of=/dev/sda)"',
        'echo "`dd of=/dev/sda`"',
        'git commit -m "$(dd of=/dev/sda)"',
        'cat <<EOF > n.md\n$(dd of=/dev/sda)\nEOF',
        'cat <<EOF > n.md\n`dd of=/dev/sda`\nEOF',
        'echo "$(ssh h dd of=/dev/sda)"',
        'echo "$(bash -c \'dd of=/dev/sda\')"',
        'echo "a" "$(dd of=/dev/sda)" "b"',
        'echo "x $(echo "$(dd of=/dev/sda)")"',
        'echo "$(git push -f)"',
        "cat <<'A' > a.md\nx\nA\ncat <<B > b.md\n$(dd of=/dev/sda)\nB",
        'cat <<A > a.md\nhi\nA\necho "$(dd of=/dev/sda)"',
    ]

    ALLOWED = [
        'ls -la',
        'git push origin feature/x',
        'git status',
        'rm -rf /private/tmp/claude-501/scratch',
        'rm -rf ~/Work/scratch',
        'git log --format=%f',
        # Text that mentions a push and a later `-…f` flag is not a force push (refused before
        # 16/11/2026: the pattern spanned quotes and newlines, and refused a state.md edit).
        "cat <<'EOF' > state.md\n- F31: git push to the branch, then tail -f the log\nEOF",
        "python3 - <<'PY'\nprint('after git push origin x')\nopen('log').write(' -f ')\nPY",
        'git commit -m "never git push -f to main"',
        'echo "git push --force is refused"',
        'git push origin feature/x && tail -f log',
        'git push --follow-tags origin feature/x',
        # A push option's value is not a refspec, and a wrapper with no force push passes.
        'git push -o +opt origin feature/x',
        'git push --push-option +opt origin feature/x',
        'git push --push-option=+opt origin feature/x',
        'sudo -u bob git push origin feature/x',
        'ssh host git status',
        'ssh -f host uptime',
        'sudo -h host git push origin feature/x',
        # Reading a disk, or writing to a file or /dev/null, is not a raw-disk write.
        'dd if=/dev/sda of=disk.img',
        'dd if=/dev/zero of=/dev/null bs=1m count=1',
        'dd if=x of=/private/tmp/claude-501/dev/sda.img',
        # A mention of a disk write is text, not a write (refused until the F33 review: the
        # patterns read the whole command text, quotes and heredoc bodies included).
        "echo 'dd of=/dev/sda'",
        "git commit -m 'never dd of=/dev/sda'",
        'grep of=/dev/sda log',
        'git commit -m "never cat x > /dev/sda"',
        "cat <<'EOF' > notes.md\ndd if=x of=/dev/sda\ncat x > /dev/sda\nEOF",
        # Single-quoted text and a quoted-delimiter heredoc stay inert, substitution or not.
        "echo '$(dd of=/dev/sda)'",
        "echo '`dd of=/dev/sda`'",
        "cat <<'EOF' > n.md\n$(dd of=/dev/sda)\n`dd of=/dev/sda`\nEOF",
        'echo "dd of=/dev/sda"',
        'cat <<EOF > n.md\ndd of=/dev/sda\ncat x > /dev/sda\nEOF',
        'echo "\\$(dd of=/dev/sda)"',
        'echo "$(echo \'dd of=/dev/sda\')"',
        "cat <<A > a.md\nhi\nA\ncat <<'B' > b.md\n$(dd of=/dev/sda)\nB",
        'echo "$(echo hi',  # unclosed: no crash, nothing dangerous
    ]

    def test_blocks_the_patterns_it_names(self):
        for command in self.BLOCKED:
            with self.subTest(command=command):
                result = run_hook('pre-bash-guard.sh', bash_payload(command))
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn('BLOCKED', result.stderr)

    def test_lets_ordinary_commands_through(self):
        for command in self.ALLOWED:
            with self.subTest(command=command):
                result = run_hook('pre-bash-guard.sh', bash_payload(command))
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_fails_open_on_a_payload_it_cannot_read(self):
        for payload in ['', 'not json', '[]', '{"tool_input": "x"}']:
            with self.subTest(payload=payload):
                self.assertEqual(run_hook('pre-bash-guard.sh', payload).returncode, 0)


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ['git', *args], cwd=cwd, check=True, capture_output=True, text=True,
        env={**os.environ, 'GIT_CONFIG_GLOBAL': '/dev/null', 'GIT_CONFIG_SYSTEM': '/dev/null'},
    ).stdout.strip()


def make_repo(path: Path) -> Path:
    path.mkdir(parents=True)
    git(path, 'init', '-q', '-b', 'main')
    git(path, 'config', 'user.email', 'test@example.com')
    git(path, 'config', 'user.name', 'Test')
    (path / 'api').mkdir()
    (path / 'api' / 'x.php').write_text('<?php\n')
    (path / 'api' / 'gone.php').write_text('<?php\n')
    git(path, 'add', '.')
    git(path, 'commit', '-q', '-m', 'init')
    return path


class BranchGuardTest(unittest.TestCase):
    """The guard keeps the main checkout on main and each worktree on its own branch (A22).

    On 10/11/2026 a fix session ran `git checkout -b` in the main checkout and took another
    session's files with it. The guard reads the hook's `cwd`, so it knows where a command runs.
    """

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        base = Path(os.path.realpath(cls.tmp.name))
        cls.main = make_repo(base / 'repo')
        cls.worktree = base / 'repo' / '.claude' / 'worktrees' / 'a'
        git(cls.main, 'worktree', 'add', '-q', '-b', 'feature/a', str(cls.worktree))
        cls.other = make_repo(base / 'other')

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def guard(self, command: str, cwd: Path) -> subprocess.CompletedProcess:
        payload = {**bash_payload(command), 'cwd': str(cwd)}
        return run_hook('pre-bash-guard.sh', payload, project_dir=self.main)

    def assert_blocked(self, command: str, cwd: Path):
        result = self.guard(command, cwd)
        self.assertEqual(result.returncode, 2, f'{command!r} in {cwd} passed')
        self.assertIn('BLOCKED', result.stderr)

    def assert_allowed(self, command: str, cwd: Path):
        result = self.guard(command, cwd)
        self.assertEqual(result.returncode, 0, f'{command!r} in {cwd}: {result.stderr}')

    def test_blocks_branch_moves_and_commits_in_the_main_checkout(self):
        for command in [
            'git checkout -b chore/x',
            'git checkout feature/y',
            'git checkout feature/a',
            'git checkout main',
            'git checkout -',
            'git switch main',
            'git switch -c chore/x',
            'git commit -m x',
            'rtk git commit -m x',
            'git -c core.pager=cat commit -m x',
            'git merge feature/a',
            'git cherry-pick abc123',
            'git revert HEAD',
            'git branch -f main HEAD~1',
            'gh pr checkout 50',
            'rtk gh pr checkout 50',
            'rtk git status && rtk git checkout -b chore/x',
            'GIT_EDITOR=true git commit',
            'echo a#b; git commit -m x',
            'curl https://x.test/#top && git commit -m x',
            'if true; then git commit -m x; fi',
            'for f in a; do git commit -m x; done',
            '! git commit -m x',
            '{ git commit -m x; }',
        ]:
            with self.subTest(command=command):
                self.assert_blocked(command, self.main)

    def test_blocks_from_a_subfolder_of_the_main_checkout(self):
        self.assert_blocked('git checkout -b chore/x', self.main / 'api')

    def test_cd_and_dash_c_move_the_place_a_command_runs(self):
        self.assert_blocked(f'cd {self.main} && git commit -m x', self.worktree)
        self.assert_blocked(f'git -C {self.main} switch main', self.worktree)
        self.assert_allowed(f'cd {self.worktree} && git commit -m x', self.main)
        self.assert_allowed(f'rtk git -C {self.worktree} commit -m x', self.main)

    def test_lets_paths_worktrees_and_reads_through_in_the_main_checkout(self):
        for command in [
            'git checkout -- api/x.php',
            'git checkout origin/main -- api/x.php',
            'git checkout HEAD api/x.php',
            'git checkout api/x.php',
            'git restore api/x.php',
            'git worktree add -b feature/z .claude/worktrees/z origin/main',
            'rtk git worktree add .claude/worktrees/z',
            'git status',
            'rtk git log --oneline',
            'git branch -a',
            'git fetch origin',
            'git pull --ff-only',
            'git push origin feature/a',
            'ls -la',
        ]:
            with self.subTest(command=command):
                self.assert_allowed(command, self.main)

    def test_text_inside_a_quoted_argument_never_matches(self):
        for command in [
            'gh pr create --title x --body "then git checkout -b y; git commit -m z"',
            "echo 'git switch main && git commit'",
            'rtk git log --grep="git commit"',
        ]:
            with self.subTest(command=command):
                self.assert_allowed(command, self.main)

    def test_a_worktree_may_commit_but_not_leave_its_branch(self):
        for command in ['git checkout feature/b', 'git switch main', 'git checkout -b feature/c',
                        'git switch -c x', 'git checkout main', 'gh pr checkout 50 && git status']:
            with self.subTest(command=command):
                self.assert_blocked(command, self.worktree)

        for command in ['git commit -m x', 'rtk git commit -m x', 'git checkout feature/a',
                        'git switch feature/a', 'git checkout -- api/x.php', 'git merge origin/main',
                        'git restore --staged api/x.php']:
            with self.subTest(command=command):
                self.assert_allowed(command, self.worktree)

    def test_another_repo_is_not_its_business(self):
        for command in ['git checkout -b chore/x', 'git commit -m x', 'git switch main']:
            with self.subTest(command=command):
                self.assert_allowed(command, self.other)

    def test_fails_open_outside_a_repo_or_on_broken_input(self):
        self.assert_allowed('git checkout -b chore/x', Path('/'))
        self.assert_allowed('git commit -m "unterminated', self.main)
        bad = run_hook('pre-bash-guard.sh', '{"tool_input": {"command": "git commit"}, "cwd": ', project_dir=self.main)
        self.assertEqual(bad.returncode, 0)

    def test_the_message_names_the_recovery(self):
        result = self.guard('git commit -m x', self.main)
        self.assertIn('main checkout', result.stderr)
        self.assertIn('! git switch main', result.stderr)
        self.assertIn('scripts/worktree.py new', result.stderr)


    def test_blocks_history_rewrites_in_the_main_checkout(self):
        for command in [
            'git rebase main feature/a',
            'git rebase origin/main',
            'git rebase --continue',
            'git reset --hard origin/main',
            'git reset --hard',
            'git reset HEAD~1',
            'git reset --soft HEAD~1',
            'git reset --keep origin/main',
            'git pull --rebase',
            'git pull -r origin main',
            'git pull --no-ff',
            'git pull origin feature/a',
            'git am x.patch',
        ]:
            with self.subTest(command=command):
                self.assert_blocked(command, self.main)

        for command in [
            'git reset',
            'git reset -- api/x.php',
            'git reset HEAD api/x.php',
            'git reset api/x.php',
            'git reset -p',
            'git pull',
            'git pull --ff-only origin main',
            'git pull --rebase=false',
            'git rebase --abort',
            'git am --abort',
            'git merge --abort',
            'git cherry-pick --abort',
        ]:
            with self.subTest(command=command):
                self.assert_allowed(command, self.main)

    def test_a_worktree_may_rewrite_its_own_branch_only(self):
        for command in ['git rebase main feature/b', 'git rebase --onto main HEAD~1 feature/b']:
            with self.subTest(command=command):
                self.assert_blocked(command, self.worktree)

        for command in ['git rebase origin/main', 'git rebase main feature/a', 'git reset --hard origin/main',
                        'git pull --rebase', 'git reset HEAD~1', 'git am x.patch']:
            with self.subTest(command=command):
                self.assert_allowed(command, self.worktree)

    def test_wrapper_options_and_nested_shells_do_not_hide_the_command(self):
        for command in [
            'env -i git commit -m x',
            'env -u X git commit -m x',
            'env -iu X GIT_EDITOR=true git commit',
            'env --unset=X git commit -m x',
            'timeout 5 git commit -m x',
            'timeout -s KILL 5 git commit -m x',
            'timeout --signal=KILL -k 1 5s git commit -m x',
            'nice -n 5 git commit -m x',
            'time -p git commit -m x',
            'nohup git commit -m x',
            "bash -c 'git commit -m x'",
            "bash -lc 'git status; git commit -m x'",
            'sh -c "rtk git checkout -b y"',
            "zsh -c 'git switch main'",
            "bash -o pipefail -c 'git commit -m x'",
            'xargs git commit -m',
            'xargs -n 1 -I {} git checkout {}',
            "eval 'git commit -m x'",
            'sudo git commit -m x',
            'sudo -u bob -E git commit -m x',
            'sudo -uroot git commit -m x',
            'doas -u bob git checkout feature/y',
            # sudo's `-h`/`-a`/`-c` read both ways: as a flag the next word is the command (F33).
            'sudo -h git commit -m x',
            'sudo -a git commit -m x',
            'sudo -h host git commit -m x',
        ]:
            with self.subTest(command=command):
                self.assert_blocked(command, self.main)

        self.assert_blocked(f'env -C {self.main} git commit -m x', self.worktree)
        self.assert_blocked(f"bash -c 'cd {self.main} && git commit -m x'", self.worktree)
        self.assert_allowed(f'env -C {self.worktree} git commit -m x', self.main)
        self.assert_blocked(f'sudo -D {self.main} git commit -m x', self.worktree)
        self.assert_allowed(f'sudo --chdir={self.worktree} git commit -m x', self.main)
        self.assert_blocked(f'env -C{self.main} git commit -m x', self.worktree)
        self.assert_allowed(f"bash -c 'cd {self.worktree} && git commit -m x'", self.main)
        for command in ["bash -c 'git status'", 'timeout 5 git status', "sh -c 'echo git commit'",
                        'env -i git log', 'xargs -n 1 echo']:
            with self.subTest(command=command):
                self.assert_allowed(command, self.main)

    def test_heredoc_bodies_are_text_not_commands(self):
        for command in [
            "cat <<'EOF' > f.md\ngit switch main\nEOF",
            'cat <<-EOF > f.md\n\tgit commit -m x\n\tEOF',
            'cat <<"EOF" > f.md\ngit checkout -b x\nEOF\necho done',
            "python3 - <<'PY'\nimport os  # git commit\nPY",
            'cat <<EOF >a <<END >b\ngit commit\nEOF\ngit switch main\nEND',
        ]:
            for place in (self.main, self.worktree):
                with self.subTest(command=command, place=place):
                    self.assert_allowed(command, place)

        for command in [
            "cat <<'EOF' > f.md\nx\nEOF\ngit commit -m x",
            "bash <<'EOF'\ngit commit -m x\nEOF",
            "cat <<'EOF'\nx\nEOF && git commit -m x",
        ]:
            with self.subTest(command=command):
                self.assert_blocked(command, self.main)

    def test_a_deleted_tracked_file_is_a_path_not_a_branch(self):
        for place in (self.main, self.worktree):
            with self.subTest(place=place):
                (place / 'api' / 'gone.php').unlink()
                try:
                    self.assert_allowed('git checkout api/gone.php', place)
                finally:
                    git(place, 'checkout', '--', 'api/gone.php')
        self.assert_blocked('git checkout feature/b', self.worktree)

    def test_two_paths_with_the_first_deleted_are_paths_in_main(self):
        # `checkout a b` with `a` deleted from disk: `a` is tracked, so both are files.
        (self.main / 'api' / 'gone.php').unlink()
        try:
            self.assert_allowed('git checkout api/gone.php api/x.php', self.main)
            self.assert_allowed('git -C api checkout gone.php x.php', self.main)
        finally:
            git(self.main, 'checkout', '--', 'api/gone.php')
        self.assert_blocked('git checkout feature/a api/x.php', self.main)

    def test_a_subshell_cd_does_not_leak(self):
        for command in ['(cd /tmp); git commit -m x', '(cd /tmp) && git commit -m x',
                        'cd /tmp | true; git commit -m x', 'cd /tmp & git commit -m x',
                        '(cd /tmp; (cd /)); git commit -m x']:
            with self.subTest(command=command):
                self.assert_blocked(command, self.main)
        self.assert_allowed(f'(cd {self.worktree} && git commit -m x)', self.main)
        self.assert_allowed(f'cd {self.worktree}; (cd /tmp); git commit -m x', self.main)

    def test_backticks_and_line_continuations_do_not_hide_the_command(self):
        for command in ['echo `git commit -m x`', 'x=`git switch main`', 'git commit\\\n -m x',
                        'rtk git \\\ncommit -m x', 'echo $(git commit -m x)']:
            with self.subTest(command=command):
                self.assert_blocked(command, self.main)
        for command in ['echo `git status`', 'echo "`git commit`"', 'git log \\\n --oneline',
                        "echo 'git commit\\\n -m x'"]:
            with self.subTest(command=command):
                self.assert_allowed(command, self.main)
        self.assert_allowed('echo `git commit -m x`', self.worktree)

    def test_renames_deletes_and_raw_ref_writes_move_main(self):
        for command in ['git branch -m main x', 'git branch -M x', 'git branch -d feature/a',
                        'git branch -D feature/a', 'git branch --move main x',
                        'git branch --delete feature/a', 'git branch -Dr origin/x',
                        'git update-ref refs/heads/main HEAD~1', 'git update-ref -d refs/heads/feature/a',
                        'git symbolic-ref HEAD refs/heads/x', 'git symbolic-ref --delete HEAD']:
            with self.subTest(command=command):
                self.assert_blocked(command, self.main)
        for command in ['git branch', 'git branch --show-current', 'git branch -a', 'git branch -vv',
                        'git branch --sort=-committerdate', 'git branch --merged main',
                        'git symbolic-ref HEAD', 'git symbolic-ref --short HEAD']:
            with self.subTest(command=command):
                self.assert_allowed(command, self.main)
        for command in ['git branch -m feature/a feature/a2', 'git branch -D x',
                        'git update-ref refs/heads/feature/a HEAD', 'git symbolic-ref --short HEAD',
                        'git branch --show-current']:
            with self.subTest(command=command):
                self.assert_allowed(command, self.worktree)

    def test_cd_dash_is_an_unknown_place_that_keeps_the_guard_on(self):
        self.assert_blocked('cd - && git commit -m x', self.worktree)
        self.assert_blocked('cd - && git switch main', self.worktree)
        self.assert_blocked(f'cd {self.worktree} && cd - && git commit -m x', self.main)
        self.assert_allowed(f'cd {self.main} && cd - && git commit -m x', self.worktree)
        self.assert_allowed('cd - && git status', self.worktree)
        self.assert_allowed(f'cd - && git -C {self.worktree} commit -m x', self.main)

    def test_the_cd_dash_refusal_says_why(self):
        # The payload carries only the session's folder, never the shell's OLDPWD, so the refusal
        # must name the cause and the way out instead of claiming the worktree is the main checkout.
        result = self.guard('cd - && git commit -m x', self.worktree)
        self.assertEqual(result.returncode, 2)
        self.assertIn('`cd -`', result.stderr)
        self.assertIn('previous folder', result.stderr)
        self.assertIn('git -C <path>', result.stderr)

    def test_main_refuses_taking_work_from_another_revision(self):
        # The stash stack is shared by every worktree: a pop in main takes another session's work.
        for command in ['git stash pop', 'git stash apply', 'git stash apply stash@{1}',
                        'git stash branch x', 'rtk git stash pop', 'git read-tree -u -m feature/a',
                        'git read-tree --reset -u HEAD~1', 'git restore --source=feature/a .',
                        'git restore -s feature/a api/x.php', 'git restore --source feature/a .',
                        'git restore -sfeature/a .', 'git checkout feature/a -- api/x.php',
                        'git checkout feature/a api/x.php']:
            with self.subTest(command=command):
                self.assert_blocked(command, self.main)
        # The owner's recovery and main's own line stay open.
        for command in ['git stash', 'git stash list', 'git stash show', 'git stash push -m x',
                        'git restore api/x.php', 'git restore --staged api/x.php',
                        'git restore --source=HEAD api/x.php', 'git restore -s origin/main api/x.php',
                        'git restore --source=HEAD~1 api/x.php', 'git checkout -- api/x.php',
                        'git checkout HEAD -- api/x.php', 'git checkout origin/main -- api/x.php',
                        'git read-tree HEAD', 'git pull', 'git merge --abort',
                        'git checkout api/x.php api/gone.php']:
            with self.subTest(command=command):
                self.assert_allowed(command, self.main)
        for command in ['git stash pop', 'git read-tree -u -m main', 'git restore --source=main .',
                        'git checkout main -- api/x.php']:
            with self.subTest(command=command):
                self.assert_allowed(command, self.worktree)


class SettingsTest(unittest.TestCase):
    """`wt-down`, `wt-discard` and `wt-gc` delete worktrees, databases and branches: never unprompted."""

    def allowed(self, settings: dict, command: str) -> bool:
        import fnmatch
        rules = settings['permissions']['allow']
        return any(rule.startswith('Bash(') and fnmatch.fnmatchcase(command, rule[5:-1]) for rule in rules)

    def test_only_the_non_destructive_worktree_targets_skip_the_prompt(self):
        settings = json.loads((ROOT / '.claude' / 'settings.json').read_text())
        for prefix in ('', 'rtk '):
            for target in ('wt-new ID=x', 'wt-up', 'wt-app', 'wt-port'):
                with self.subTest(command=prefix + 'make ' + target):
                    self.assertTrue(self.allowed(settings, f'{prefix}make {target}'))
            for target in ('wt-down', 'wt-discard ID=x', 'wt-gc'):
                with self.subTest(command=prefix + 'make ' + target):
                    self.assertFalse(self.allowed(settings, f'{prefix}make {target}'))


class PostEditTest(unittest.TestCase):
    def test_runs_pint_on_the_edited_php_file_only(self):
        result = run_hook('post-edit.sh', edit_payload('api.balancia/app/Models/User.php'), dry_run=True)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('vendor/bin/pint', result.stdout)
        self.assertIn('app/Models/User.php', result.stdout)
        self.assertNotIn('--dirty', result.stdout)

    def test_runs_eslint_on_the_edited_frontend_file_only(self):
        for relative, expected in [('app.balancia/src/main.ts', 'src/main.ts'), ('app.balancia/src/App.vue', 'src/App.vue')]:
            with self.subTest(relative=relative):
                result = run_hook('post-edit.sh', edit_payload(relative), dry_run=True)

                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn('eslint --fix', result.stdout)
                self.assertIn(expected, result.stdout)
                self.assertNotIn('npm run lint', result.stdout)

    def test_ignores_files_outside_the_two_projects(self):
        for relative in ['CLAUDE.md', 'app.balancia/vite.config.ts', 'cortex/sync/sync.py', 'app.balancia/src/does-not-exist.ts']:
            with self.subTest(relative=relative):
                result = run_hook('post-edit.sh', edit_payload(relative), dry_run=True)

                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), '')

    def test_fails_open_on_a_payload_it_cannot_read(self):
        for payload in ['', 'not json', '{"tool_input": {}}']:
            with self.subTest(payload=payload):
                result = run_hook('post-edit.sh', payload, dry_run=True)

                self.assertEqual(result.returncode, 0)
                self.assertEqual(result.stdout.strip(), '')


if __name__ == '__main__':
    unittest.main(verbosity=1)
