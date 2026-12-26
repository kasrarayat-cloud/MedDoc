"""scripts/ci/only-new-papers.sh: only a pull request of new papers does without the suite, and any doubt runs it.

Each test builds a small repository in a temporary directory and merges a branch into its main, as GitHub does for the
run of a pull request.
"""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / 'scripts' / 'ci' / 'only-new-papers.sh'
ACTS = 'docs/foundation/mutations/'
REPORTS = 'docs/deploy-reports/'
OLD = ACTS + '20261225-an-older-act.md'


class OnlyNewPapers(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.repo = Path(directory.name) / 'repo'
        self.repo.mkdir()
        # A hook hands its own repository on in GIT_DIR and the like: none of it may reach this one.
        self.env = {name: value for name, value in os.environ.items() if not name.startswith(('GIT_', 'GITHUB_'))}
        self.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1', GIT_AUTHOR_NAME='a',
                        GIT_AUTHOR_EMAIL='a@b.invalid', GIT_COMMITTER_NAME='a', GIT_COMMITTER_EMAIL='a@b.invalid')
        self.git('init', '-q', '-b', 'main')
        self.write(OLD, 'an older paper\nof two lines\n')
        self.write('rebuild/app.py', 'pass\n')
        self.commit()
        self.git('checkout', '-q', '-b', 'branch')

    def git(self, *words):
        return subprocess.run(['git', *words], cwd=self.repo, env=self.env, check=True, capture_output=True, text=True,
                              timeout=60).stdout

    def write(self, name, text='a new paper\n'):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def commit(self):
        self.git('add', '-A')
        self.git('commit', '-q', '--allow-empty', '-F', os.devnull, '--allow-empty-message')

    def merge(self):
        """What GitHub checks out: the branch merged into main, main's side first."""
        self.commit()
        self.git('checkout', '-q', 'main')
        self.git('merge', '-q', '--no-ff', '--no-edit', 'branch')

    def ask(self, event='pull_request'):
        env = {**self.env, **({} if event is None else {'GITHUB_EVENT_NAME': event})}
        return subprocess.run(['bash', str(SCRIPT)], cwd=self.repo, env=env, capture_output=True, text=True, timeout=60)

    def assertPapers(self, *names):
        answer = self.ask()
        self.assertEqual((answer.returncode, answer.stderr), (0, 'only new papers: ' + ' '.join(names) + '\n'))

    def assertSuite(self, why, **how):
        answer = self.ask(**how)
        self.assertEqual(answer.returncode, 1, answer.stderr)
        self.assertIn(f'every test runs: {why}', answer.stderr)

    def test_new_papers_in_the_two_folders_and_nothing_else(self):
        self.write(ACTS + '20261226-cpt-studio-release-6-5-install.md')
        self.write(REPORTS + 'DEPLOY-r65.md')
        self.merge()
        self.assertPapers(REPORTS + 'DEPLOY-r65.md', ACTS + '20261226-cpt-studio-release-6-5-install.md')

    def test_what_main_got_meanwhile_is_not_the_pull_requests(self):
        self.write(ACTS + 'new.md')
        self.commit()
        self.git('checkout', '-q', 'main')
        self.write('rebuild/app.py', 'changed on main\n')
        self.commit()
        self.git('merge', '-q', '--no-ff', '--no-edit', 'branch')
        self.assertPapers(ACTS + 'new.md')

    def test_one_other_change_beside_a_new_paper_runs_the_suite(self):
        def link():
            (self.repo / ACTS / 'link.md').symlink_to('/etc/hostname')

        def program():
            self.write(ACTS + 'program.md').chmod(0o755)

        def rename():
            self.git('mv', OLD, ACTS + 'renamed.md')

        others = {
            'code': lambda: self.write('rebuild/app.py', 'changed\n'),
            'a new file elsewhere': lambda: self.write('docs/foundation/RULINGS.md'),
            'a folder below': lambda: self.write(ACTS + 'below/paper.md'),
            'a folder whose name only begins so': lambda: self.write('docs/foundation/mutations-old/paper.md'),
            'the same folder somewhere else': lambda: self.write('rebuild/' + ACTS + 'paper.md'),
            'another kind of file': lambda: self.write(ACTS + 'paper.md.py'),
            'a hidden file': lambda: self.write(ACTS + '.md'),
            'a strange name': lambda: self.write(ACTS + 'pap\u00e9r.md'),
            'a name of two lines': lambda: self.write(ACTS + 'one\ntwo.md'),
            'an old paper changed': lambda: self.write(OLD, 'changed\n'),
            'an old paper removed': lambda: (self.repo / OLD).unlink(),
            'an old paper renamed': rename,
            'a link': link,
            'a program': program,
        }
        for name, change in others.items():
            with self.subTest(name):
                self.git('checkout', '-q', '-f', '-B', 'branch', 'main')
                self.write(ACTS + 'new.md')
                change()
                self.commit()
                self.git('checkout', '-q', '--detach', 'main')
                self.git('merge', '-q', '--no-ff', '--no-edit', 'branch')
                self.assertSuite('1 of its ')

    def test_no_change_at_all_runs_the_suite(self):
        self.merge()
        self.assertSuite('the change is empty')

    def test_only_a_pull_requests_own_run_is_asked_about(self):
        self.write(ACTS + 'new.md')
        self.merge()
        for event in ('push', 'workflow_dispatch', 'pull_request_target', '', None):
            with self.subTest(event):
                self.assertSuite("this is no pull request's run", event=event)
        self.assertPapers(ACTS + 'new.md')

    def test_a_commit_that_is_no_merge_of_two_runs_the_suite(self):
        self.write(ACTS + 'new.md')
        self.commit()
        self.assertSuite('the commit is no merge of two')
        self.git('checkout', '-q', '-b', 'second', 'main')
        self.write(REPORTS + 'second.md')
        self.commit()
        self.git('checkout', '-q', 'main')
        self.git('merge', '-q', '--no-ff', '--no-edit', 'branch', 'second')
        self.assertSuite('the commit is no merge of two')

    def test_where_git_cannot_tell_the_suite_runs(self):
        self.write(ACTS + 'new.md')
        self.merge()
        (self.repo / '.git').rename(self.repo / 'moved')
        self.env['GIT_CEILING_DIRECTORIES'] = str(self.repo.parent)
        self.assertSuite('the commit cannot be read')

    def test_the_workflow_asks_for_the_suite_and_for_nothing_else(self):
        workflow = (ROOT / '.github/workflows/test.yml').read_text()
        self.assertEqual([line.strip() for line in workflow.splitlines() if 'only-new-papers' in line],
                         ['run: bash scripts/ci/only-new-papers.sh || bash scripts/ci/verify-fresh.sh python'])
        python = workflow.split('\n  python:\n')[1].split('\n  marketing:\n')[0]
        self.assertIn('fetch-depth: 0', python)
        self.assertNotIn('continue-on-error', python)


if __name__ == '__main__':
    unittest.main()
