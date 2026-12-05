"""Tests for scripts/flow-status.py — run: python3 scripts/test_flow_status.py (or `make test-scripts`)

Every repository here is a throwaway git repo in a temp folder, with invented features.
"""
import importlib.util
import os
import dataclasses
import json
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
spec = importlib.util.spec_from_file_location('flow_status', HERE / 'flow-status.py')
flow = importlib.util.module_from_spec(spec)
sys.modules['flow_status'] = flow
spec.loader.exec_module(flow)

STATE = """# State: {id} — {title}
Stage: {stage}

## Next
{next}

## Pitfalls
- none
"""


def git(cwd, *args):
    env = {**os.environ, 'GIT_AUTHOR_NAME': 't', 'GIT_AUTHOR_EMAIL': 't@t', 'GIT_COMMITTER_NAME': 't', 'GIT_COMMITTER_EMAIL': 't@t'}
    subprocess.run(['git', '-C', str(cwd), *args], check=True, capture_output=True, env=env)


def write_state(repo, folder, feature_id, stage, next_line, title='Invented feature'):
    path = repo / 'specs' / folder / 'state.md'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(STATE.format(id=feature_id, title=title, stage=stage, next=next_line))


class FlowStatusTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.repo = self.tmp / 'acme'
        self.repo.mkdir()
        git(self.repo, 'init', '-q', '-b', 'main')
        (self.repo / '.claude' / 'commands').mkdir(parents=True)
        (self.repo / '.claude' / 'commands' / 'battoni-intent.md').write_text('# Intent\n')
        (self.repo / '.cortex-sync.conf').write_text('PROJECT=acme\nTASK_PREFIX=acme\n')
        write_state(self.repo, 'acme-1-old-thing', 'acme-1', 'delivered — PR #3', 'Nothing.')
        git(self.repo, 'add', '-A')
        git(self.repo, 'commit', '-q', '-m', 'init')

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def feature_branch(self, branch, folder, feature_id, stage, next_line, worktree=None):
        if worktree:
            git(self.repo, 'worktree', 'add', '-q', '-b', branch, str(worktree), 'main')
            write_state(worktree, folder, feature_id, stage, next_line)
            git(worktree, 'add', '-A')
            git(worktree, 'commit', '-q', '-m', f'{feature_id}: state')
            return

        git(self.repo, 'checkout', '-q', '-b', branch)
        write_state(self.repo, folder, feature_id, stage, next_line)
        git(self.repo, 'add', '-A')
        git(self.repo, 'commit', '-q', '-m', f'{feature_id}: state')
        git(self.repo, 'checkout', '-q', 'main')

    def items(self, show_delivered=False):
        return {item.id: item for item in flow.collect(self.repo, with_prs=False, show_delivered=show_delivered)}

    def test_feature_on_its_branch_is_read_from_that_branch(self):
        self.feature_branch('feature/acme-2-new-thing', 'acme-2-new-thing', 'acme-2', 'build F3/9', '**Next:** `/battoni-start-session acme-2` builds F4.', worktree=self.tmp / 'wt-2')

        item = self.items()['acme-2']

        self.assertEqual(item.stage, 'build F3/9')
        self.assertEqual(item.branch, 'feature/acme-2-new-thing')
        self.assertEqual(Path(item.worktree).resolve(), (self.tmp / 'wt-2').resolve())

    def test_delivered_feature_on_main_is_hidden_unless_asked(self):
        self.assertNotIn('acme-1', self.items())
        self.assertEqual(self.items(show_delivered=True)['acme-1'].stage, 'delivered — PR #3')

    def test_small_track_branch_without_a_folder_is_listed(self):
        git(self.repo, 'checkout', '-q', '-b', 'fix/acme-5-typo')
        (self.repo / 'x.txt').write_text('x')
        git(self.repo, 'add', '-A')
        git(self.repo, 'commit', '-q', '-m', 'acme-5: Fix the typo')
        git(self.repo, 'checkout', '-q', 'main')

        item = self.items()['acme-5']

        self.assertEqual(item.stage, 'small (no spec folder)')
        self.assertEqual(item.worktree, None)

    def test_merged_branch_is_not_listed_as_ongoing(self):
        git(self.repo, 'checkout', '-q', '-b', 'fix/acme-6-done')
        (self.repo / 'y.txt').write_text('y')
        git(self.repo, 'add', '-A')
        git(self.repo, 'commit', '-q', '-m', 'acme-6: Fix it')
        git(self.repo, 'checkout', '-q', 'main')
        git(self.repo, 'merge', '-q', '--no-ff', '-m', 'merge', 'fix/acme-6-done')

        self.assertNotIn('acme-6', self.items())

    def test_a_small_track_merged_only_on_the_remote_is_not_listed_once_fetched(self):
        remote = self.tmp / 'origin.git'
        git(self.tmp, 'init', '-q', '--bare', '-b', 'main', str(remote))
        git(self.repo, 'remote', 'add', 'origin', str(remote))
        git(self.repo, 'push', '-q', '-u', 'origin', 'main')
        git(self.repo, 'checkout', '-q', '-b', 'fix/acme-7-merged-there')
        (self.repo / 'z.txt').write_text('z')
        git(self.repo, 'add', '-A')
        git(self.repo, 'commit', '-q', '-m', 'acme-7: Fix it')
        git(self.repo, 'checkout', '-q', 'main')
        git(self.repo, 'push', '-q', 'origin', 'fix/acme-7-merged-there')
        other = self.tmp / 'other'
        git(self.tmp, 'clone', '-q', str(remote), str(other))
        git(other, 'merge', '-q', '--no-ff', '-m', 'Merge pull request', 'origin/fix/acme-7-merged-there')
        git(other, 'push', '-q', 'origin', 'main')

        stale = {item.id for item in flow.collect(self.repo, with_prs=False)}
        fetched = {item.id for item in flow.collect(self.repo, with_prs=False, fetch=True)}

        self.assertIn('acme-7', stale)
        self.assertNotIn('acme-7', fetched)

    def test_fetch_without_a_remote_still_reports(self):
        self.feature_branch('feature/acme-8-local', 'acme-8-local', 'acme-8', 'build F1/2', 'Build.')

        self.assertIn('acme-8', {item.id for item in flow.collect(self.repo, with_prs=False, fetch=True)})

    def test_merged_small_track_is_read_from_the_history_when_asked(self):
        git(self.repo, 'checkout', '-q', '-b', 'fix/acme-6-done')
        (self.repo / 'y.txt').write_text('y')
        git(self.repo, 'add', '-A')
        git(self.repo, 'commit', '-q', '-m', 'acme-6: Fix the login link')
        (self.repo / 'z.txt').write_text('z')
        git(self.repo, 'add', '-A')
        git(self.repo, 'commit', '-q', '-m', 'acme-6: Clear the leftover row')
        git(self.repo, 'checkout', '-q', 'main')
        git(self.repo, 'merge', '-q', '--no-ff', '-m', 'Merge pull request #9 from someone/fix/acme-6-done', 'fix/acme-6-done')
        git(self.repo, 'branch', '-q', '-D', 'fix/acme-6-done')

        self.assertNotIn('acme-6', self.items())

        rows = [[part.strip() for part in line.split(' | ')] for line in flow.render([(self.repo, flow.collect(self.repo, with_prs=False, show_delivered=True))]).splitlines()]

        self.assertIn(['acme-6', 'merged · PR #9', 'Fix the login link', '—'], rows)

    def test_feature_branch_checked_out_in_the_main_folder_is_flagged(self):
        self.feature_branch('feature/acme-7-risky', 'acme-7-risky', 'acme-7', 'spec', 'Write it.')
        git(self.repo, 'checkout', '-q', 'feature/acme-7-risky')

        item = self.items()['acme-7']

        self.assertTrue(item.in_main_folder)
        text = flow.render([(self.repo, flow.collect(self.repo, with_prs=False))])
        self.assertIn('main folder', text)
        row = [part.strip() for part in text.splitlines()[0].split(' | ')]
        self.assertEqual(row[3], f"git -C {self.repo} switch main && make -C {self.repo} wt-new ID=acme-7 BRANCH=feature/acme-7-risky")

    def test_a_folder_with_no_task_number_is_not_listed(self):
        write_state(self.repo, 'acme-notes', 'acme-notes', 'build F1/2', 'Nothing.')
        git(self.repo, 'add', '-A')
        git(self.repo, 'commit', '-q', '-m', 'notes')

        self.assertEqual(set(self.items()), set())

    def test_d14_script_and_test_are_never_merge_or_local_in_the_manifest(self):
        engine = REPO / 'cortex' / 'sync' / 'sync.py'
        if not engine.is_file():
            self.skipTest('no sync engine here')
        if (REPO / '.cortex-sync.conf').is_file():
            self.skipTest("a child: its manifest copy drives no sync (balancia's does, and the flow travels as Cerebrus's PRs)")
        engine_spec = importlib.util.spec_from_file_location('flow_test_sync_manifest', engine)
        sync = importlib.util.module_from_spec(engine_spec)
        engine_spec.loader.exec_module(sync)
        rules = sync.load_manifest(REPO)
        # OVERWRITE while balancia's sync carried the flow; SKIP since the flow travels as Cerebrus's
        # flow PRs (cerebrus-3). Never MERGE or LOCAL: a fix must reach every project.
        for rel in ('scripts/flow-status.py', 'scripts/test_flow_status.py'):
            self.assertIn(sync.classify(rel, rules), ('OVERWRITE', 'SKIP'), rel)

    def test_discover_finds_flow_repos_and_skips_excluded_ones(self):
        other = self.tmp / 'animalsfirst' / 'code'
        other.mkdir(parents=True)
        git(other, 'init', '-q', '-b', 'main')
        (other / '.claude' / 'commands').mkdir(parents=True)
        (other / '.claude' / 'commands' / 'battoni-intent.md').write_text('# Intent\n')
        plain = self.tmp / 'plain'
        plain.mkdir()
        git(plain, 'init', '-q', '-b', 'main')

        found = [path.resolve() for path in flow.discover([self.tmp])]

        self.assertEqual(found, [self.repo.resolve()])

    def test_render_says_how_to_resume_in_the_worktree(self):
        self.feature_branch('feature/acme-2-new-thing', 'acme-2-new-thing', 'acme-2', 'build F3/9', 'Build F4.', worktree=self.tmp / 'wt-2')

        text = flow.render([(self.repo, flow.collect(self.repo, with_prs=False))])

        row = [part.strip() for part in text.splitlines()[0].split(' | ')]

        self.assertEqual(row, ['acme-2', 'build F3/9', 'Invented feature', f"cd {(self.tmp / 'wt-2').resolve()} && cc acme-2"])

    def test_one_line_per_feature_with_short_state(self):
        self.feature_branch('feature/acme-2-new-thing', 'acme-2-new-thing', 'acme-2', 'build F3/9', 'Build F4.', worktree=self.tmp / 'wt-2')
        self.feature_branch('feature/acme-3-other', 'acme-3-other', 'acme-3', 'verified — PR not opened (remote empty)', 'Publish.')

        lines = flow.render([(self.repo, flow.collect(self.repo, with_prs=False, show_delivered=True))]).splitlines()
        rows = [[part.strip() for part in line.split(' | ')] for line in lines]

        self.assertEqual([row[:2] for row in rows], [['acme-1', 'merged · PR #3'], ['acme-2', 'build F3/9'], ['acme-3', 'verified']])
        self.assertEqual(rows[0][3], '—')
        self.assertEqual(rows[2][3], f"make -C {self.repo} wt-new ID=acme-3 BRANCH=feature/acme-3-other")
        bars = lambda line: tuple(index for index in range(len(line)) if line.startswith(' | ', index))
        self.assertEqual(len({bars(line) for line in lines}), 1)

    def test_small_track_what_is_the_branch_slug_in_words(self):
        git(self.repo, 'checkout', '-q', '-b', 'fix/acme-5-fix-the-typo')
        (self.repo / 'x.txt').write_text('x')
        git(self.repo, 'add', '-A')
        git(self.repo, 'commit', '-q', '-m', 'acme-5: Fix the typo')
        git(self.repo, 'checkout', '-q', 'main')

        row = [part.strip() for part in flow.render([(self.repo, flow.collect(self.repo, with_prs=False))]).splitlines()[0].split(' | ')]

        self.assertEqual(row[:3], ['acme-5', 'small', 'fix the typo'])

    def test_an_item_carries_no_next_field_the_report_never_shows(self):
        # The line is `id | state | what | how` (owner, 10/11/2026); a parsed `## Next` that no
        # column shows was dead weight the doc called "kept for the report" (F29 review).
        self.assertNotIn('next', {field.name for field in dataclasses.fields(flow.Item)})

    def test_how_quotes_paths_and_branch_names_for_the_shell(self):
        repo = Path('/srv/my repo')
        item = flow.Item(id='acme-2', title='x', stage='spec', branch='feature/acme-2-a;b')

        self.assertEqual(flow.how(item, repo), "make -C '/srv/my repo' wt-new ID=acme-2 BRANCH='feature/acme-2-a;b'")

        item.in_main_folder = True
        self.assertEqual(flow.how(item, repo), "git -C '/srv/my repo' switch main && make -C '/srv/my repo' wt-new ID=acme-2 BRANCH='feature/acme-2-a;b'")

        item.in_main_folder = False
        item.worktree = str(Path.home() / 'my wt')
        self.assertEqual(flow.how(item, repo), "cd ~/'my wt' && cc acme-2")
        self.assertEqual(shlex.split(flow.how(item, repo).split(' && ')[0])[1], '~/my wt')

    def test_a_feature_with_no_branch_has_nothing_to_open(self):
        write_state(self.repo, 'acme-4-planned', 'acme-4', 'build F1/2', 'Build F2.')
        git(self.repo, 'add', '-A')
        git(self.repo, 'commit', '-q', '-m', 'acme-4: state')

        rows = [[part.strip() for part in line.split(' | ')] for line in flow.render([(self.repo, flow.collect(self.repo, with_prs=False))]).splitlines()]

        self.assertEqual(rows, [['acme-4', 'build F1/2', 'Invented feature', '—']])

    def test_render_warns_when_the_main_folder_is_off_main(self):
        git(self.repo, 'checkout', '-q', '-b', 'chore/stray')

        text = flow.render([(self.repo, flow.collect(self.repo, with_prs=False))])

        self.assertIn('⚠ acme: the main folder is on chore/stray, not main.', text)
        git(self.repo, 'checkout', '-q', 'main')
        self.assertNotIn('not main', flow.render([(self.repo, flow.collect(self.repo, with_prs=False))]))

    def gh_stub(self, body):
        """A `gh` on PATH that prints `body` for `gh pr list`, or no `gh` at all when body is None."""
        bin_dir = self.tmp / 'bin'
        bin_dir.mkdir(exist_ok=True)
        if body is not None:
            stub = bin_dir / 'gh'
            stub.write_text('#!/bin/sh\n/bin/cat <<\'EOF\'\n' + body + '\nEOF\n')
            stub.chmod(0o755)
        old = os.environ['PATH']
        os.environ['PATH'] = str(bin_dir)
        self.addCleanup(os.environ.__setitem__, 'PATH', old)

    def test_open_prs_reads_gh_and_marks_drafts(self):
        self.gh_stub(json.dumps([
            {'number': 12, 'headRefName': 'feature/acme-2-new-thing', 'isDraft': True},
            {'number': 13, 'headRefName': 'fix/acme-5-typo', 'isDraft': False},
        ]))

        self.assertEqual(flow.open_prs(self.repo), {'feature/acme-2-new-thing': '#12 draft', 'fix/acme-5-typo': '#13'})

    def test_open_prs_is_empty_when_gh_is_missing_or_says_nonsense(self):
        self.gh_stub(None)
        self.assertEqual(flow.open_prs(self.repo), {})

        self.gh_stub('not json')
        self.assertEqual(flow.open_prs(self.repo), {})

        self.gh_stub('[{"number": 1}]')
        self.assertEqual(flow.open_prs(self.repo), {})

    def test_current_repo_from_a_worktree_is_its_main_folder(self):
        self.feature_branch('feature/acme-2-new-thing', 'acme-2-new-thing', 'acme-2', 'build F3/9', 'Build F4.', worktree=self.tmp / 'wt-2')
        (self.tmp / 'wt-2' / 'specs').mkdir(exist_ok=True)

        self.assertEqual(flow.current_repo(self.tmp / 'wt-2' / 'specs').resolve(), self.repo.resolve())
        self.assertEqual(flow.current_repo(self.repo).resolve(), self.repo.resolve())
        self.assertIsNone(flow.current_repo(self.tmp))


if __name__ == '__main__':
    unittest.main(verbosity=1)
