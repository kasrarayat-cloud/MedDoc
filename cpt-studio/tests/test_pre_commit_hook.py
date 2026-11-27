"""scripts/hooks/pre-commit, run in throwaway repositories (owner direction D437; EXCEL-SPEC X-12, D-X-25; the Excel lane's
refutation round 1, X1-1). Every staged name is read as git stores it, NUL-separated, so no path git prints quoted - a byte
over 0x7f anywhere in it, a tab, a line feed, a double quote, a backslash - lets a document through; a rename or a copy
into a blocked name is refused as an addition is; a spreadsheet is refused wherever it is, the fixture folders' globs
included, while every row of the allowlist (read from the hook itself, never retyped here) still admits its own fixtures;
trailing dots, spaces and control characters hide no extension; a list git cannot give refuses the commit. The
conflict-marker check reads its names the same way, and every blob the commit stores - a rename and a type change too,
whole, from the index (a staged file since deleted on disk included), a name with a colon still a path (X1-13).

Each case is a fresh copy of one repository holding the hook, the ruling check it calls and an empty ledger, with no
global or system git configuration read and no ALLOW_* variable set. Every staged file is a synthetic placeholder, never
a document; everything is written under the test's own temporary folder and removed with it."""
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

HOOK_REPOSITORY = Path(settings.BASE_DIR).resolve().parent
HOOK_FILE = HOOK_REPOSITORY / 'scripts' / 'hooks' / 'pre-commit'
HOOK_RULING_CHECK = HOOK_REPOSITORY / 'scripts' / 'check-ruling-recorded.sh'
HOOK_PLACEHOLDER = b'synthetic placeholder bytes, not a document\n'
HOOK_SPREADSHEETS = ('xlsx', 'xlsm', 'xltx', 'ods', 'fods')
HOOK_DOCUMENTS = ('docx', 'pdf')
# Every shape of path git C-quotes by default (core.quotePath): a byte over 0x7f in the name, or only in a folder; a
# typographic apostrophe; an emoji; a double quote; a backslash; a tab; a line feed.
HOOK_QUOTED_SHAPES = ('José García visit.{}', 'Müller-approved.{}', 'nested/Zoë/CPT-Studio-approved-r2-20261126T184005.{}',
                      'O’Brien approved.{}', 'naïve-\U0001F600.{}', 'a"b.{}', 'back\\slash.{}', 'tab\tname.{}',
                      'line\nfeed.{}')
HOOK_MARKER = b'<<<<<<< HEAD\n'


def hook_environment(home, **extra) -> dict:
    """The environment a case runs in: the caller's, less every GIT_ and ALLOW_ variable, with no global or system git
    configuration and a fixed author."""
    env = {key: value for key, value in os.environ.items() if not key.startswith(('GIT_', 'ALLOW_'))}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1', HOME=str(home), GIT_AUTHOR_NAME='hook test',
               GIT_AUTHOR_EMAIL='hook-test@example.invalid', GIT_COMMITTER_NAME='hook test',
               GIT_COMMITTER_EMAIL='hook-test@example.invalid')
    env.update(extra)
    return env


def allowlist_rows(hook_text: str) -> list:
    """The hook's allowlist as it reads it: each arm of the case over the staged name, (pattern, exact) - read from the
    hook's own text, so a row added later is tested the day it lands."""
    found = re.findall(r'(?ms)^  case "\$f" in\n(.*?)^  esac\n', hook_text)
    assert len(found) == 1, len(found)
    rows = []
    for line in found[0].splitlines():
        arm = re.fullmatch(r'\s*("[^"]+"|[^\s#()"]+)\)\s+continue ;;\s*', line)
        if arm:
            pattern = arm.group(1)
            rows.append((pattern[1:-1], True) if pattern.startswith('"') else (pattern, False))
    return rows


class PreCommitHookTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.git, cls.bash = shutil.which('git'), shutil.which('bash')
        if cls.git is None or cls.bash is None:
            raise unittest.SkipTest('git and bash are needed to run the hook')
        cls.scratch = tempfile.TemporaryDirectory(prefix='pre-commit-hook-')
        root = Path(cls.scratch.name)
        cls.home = root / 'home'
        cls.home.mkdir()
        cls.base = root / 'base'
        (cls.base / 'scripts' / 'hooks').mkdir(parents=True)
        (cls.base / 'docs' / 'foundation').mkdir(parents=True)
        for source, target in ((HOOK_FILE, cls.base / 'scripts' / 'hooks' / 'pre-commit'),
                               (HOOK_RULING_CHECK, cls.base / 'scripts' / 'check-ruling-recorded.sh')):
            target.write_bytes(source.read_bytes())
            target.chmod(0o755)
        (cls.base / 'docs' / 'foundation' / 'RULINGS.md').write_bytes(b'')
        env = hook_environment(cls.home)
        for args in (('init', '-q', '.'), ('add', '-A'), ('commit', '-q', '--no-verify', '-m', 'base')):
            subprocess.run([cls.git, *args], cwd=cls.base, env=env, check=True, capture_output=True)

    @classmethod
    def tearDownClass(cls):
        cls.scratch.cleanup()
        super().tearDownClass()

    def repository(self) -> Path:
        """A fresh copy of the base repository."""
        repo = Path(tempfile.mkdtemp(dir=self.scratch.name)) / 'repo'
        shutil.copytree(self.base, repo, symlinks=True)
        return repo

    def git_in(self, repo, *args, env=None, check=True):
        return subprocess.run([self.git, *args], cwd=repo, env=env or hook_environment(self.home), check=check,
                              capture_output=True)

    def stage(self, repo, name, data=HOOK_PLACEHOLDER):
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        self.git_in(repo, 'add', '--', name)

    def hook(self, repo, **extra) -> subprocess.CompletedProcess:
        result = subprocess.run([self.bash, 'scripts/hooks/pre-commit'], cwd=repo,
                                env=hook_environment(self.home, **extra), capture_output=True)
        self.assertEqual(list((repo / '.git').glob('pre-commit-names.*')), [], 'the hook left its list of names behind')
        return result

    def verdicts(self, cases, **extra) -> dict:
        """{name: the hook's exit status} for each (name, data) staged alone in a fresh repository."""
        out = {}
        for name, data in cases:
            repo = self.repository()
            self.stage(repo, name, data)
            out[name] = self.hook(repo, **extra).returncode
        return out

    def test_every_path_git_quotes_is_read_as_stored_and_refused(self):
        names = [shape.format(kind) for shape in HOOK_QUOTED_SHAPES for kind in HOOK_SPREADSHEETS + HOOK_DOCUMENTS]
        names += [shape.format('XLSX') for shape in HOOK_QUOTED_SHAPES]
        names += ['junk\ncolon_blank_answers.pdf', 'en–dash.pdf', 'Müller.docx']  # the last line an allowlisted name
        # the ASCII controls, which the hook refused before: still refused
        names += ['a.xlsx', 'b.XLSX', 'walk-good.Xlsx', 'with space approved.xlsx', 'c.xlsm', 'd.xltx', 'e.ods', 'f.fods',
                  'g.PDF', 'h.Docx', 'COLON_BLANK_ANSWERS.PDF', 'exports/plain/CPT-Studio-approved-r1-20261126T184000.xlsx']
        self.assertEqual(len(names), len(set(names)))
        for locale in ('C', 'C.UTF-8'):
            got = self.verdicts([(name, HOOK_PLACEHOLDER) for name in names], LC_ALL=locale)
            self.assertEqual({name: code for name, code in got.items() if code != 1}, {}, locale)
        # whatever core.quotePath says: false still quotes a double quote, a backslash and a tab
        for name in ('a"b.xlsx', 'back\\slash.xlsx', 'tab\tname.xlsx', 'Müller-approved.xlsx'):
            with self.subTest(quote_path_false=name):
                repo = self.repository()
                self.git_in(repo, 'config', 'core.quotePath', 'false')
                self.stage(repo, name)
                self.assertEqual(self.hook(repo).returncode, 1)
        repo = self.repository()
        for name in ('notes.txt', 'Müller-approved.xlsx'):  # staged with an allowed file, still refused
            self.stage(repo, name)
        refused = self.hook(repo)
        self.assertEqual(refused.returncode, 1)
        self.assertIn(b'BLOCKED: a clinical document is being added', refused.stderr)
        self.assertIn(b'no allowlist row admits one', refused.stderr)

    def test_trailing_dots_spaces_and_control_characters_hide_no_extension(self):
        names = ('x.xlsx ', 'x.xlsx.', 'x.ods. .', 'x.pdf..', 'x.docx\t', 'x.xltx\n', 'x.fods\x7f', 'colon_blank_answers.pdf ',
                 'WM IOV Template.docx.')
        got = self.verdicts([(name, HOOK_PLACEHOLDER) for name in names])
        self.assertEqual(got, dict.fromkeys(names, 1))

    def test_a_rename_or_a_copy_into_a_blocked_name_is_refused_as_an_addition_is(self):
        old_body = b'synthetic placeholder, line one\nline two\nline three\nline four\n'
        cases = [  # (committed first, renamed to, appended, expected)
            ('walk-good.bin', 'walk-good.xlsx', b'', 1),                       # a rename, 100% similar
            ('readback.txt', 'readback.fods', b'one more line\n', 1),           # a rename with a change
            ('walk-good.bin', 'Müller "approved".xlsx', b'', 1),                # into a name git quotes
            ('blank.bin', 'apps/transcribe-md/tests/e2e/fixtures/filled.xlsx', b'', 1),  # into a fixture folder
            ('colon_blank_answers.pdf', 'colon_blank_answers-copy.pdf', b'', 1),  # an exact fixture's new name
            ('notes.txt', 'notes-renamed.txt', b'', 0),
            ('apps/transcribe-md/tests/e2e/fixtures/a.pdf', 'apps/transcribe-md/tests/e2e/fixtures/b.pdf', b'', 0),
        ]
        for before, after, appended, expected in cases:
            with self.subTest(rename=after):
                repo = self.repository()
                self.stage(repo, before, old_body)
                self.git_in(repo, 'commit', '-q', '--no-verify', '-m', 'the old name')
                (repo / after).parent.mkdir(parents=True, exist_ok=True)
                self.git_in(repo, 'mv', '--', before, after)
                if appended:
                    with (repo / after).open('ab') as out:
                        out.write(appended)
                    self.git_in(repo, 'add', '--', after)
                status = self.git_in(repo, 'diff', '--cached', '--name-status').stdout
                self.assertTrue(status.startswith(b'R'), status)  # git saw a rename, not an addition
                self.assertEqual(self.hook(repo).returncode, expected)
        # with rename detection off, the same move is a deletion and an addition: refused the same way
        repo = self.repository()
        self.stage(repo, 'walk-good.bin', old_body)
        self.git_in(repo, 'commit', '-q', '--no-verify', '-m', 'the old name')
        self.git_in(repo, 'config', 'diff.renames', 'false')
        self.git_in(repo, 'mv', '--', 'walk-good.bin', 'walk-good.xlsx')
        self.assertEqual(self.hook(repo).returncode, 1)
        # a copy, where git is told to find copies: listed as one, refused as one
        repo = self.repository()
        self.stage(repo, 'source.txt', old_body)
        self.git_in(repo, 'commit', '-q', '--no-verify', '-m', 'the source')
        self.git_in(repo, 'config', 'diff.renames', 'copies')
        (repo / 'copy.xlsx').write_bytes(old_body)
        with (repo / 'source.txt').open('ab') as out:
            out.write(b'changed\n')
        self.git_in(repo, 'add', '--', 'source.txt', 'copy.xlsx')
        self.assertIn(b'C100\tsource.txt\tcopy.xlsx', self.git_in(repo, 'diff', '--cached', '--name-status').stdout)
        self.assertEqual(self.hook(repo).returncode, 1)

    def test_every_allowlisted_fixture_is_still_allowed_and_no_row_admits_a_spreadsheet(self):
        rows = allowlist_rows(HOOK_FILE.read_text(encoding='utf-8'))
        exact = [pattern for pattern, is_exact in rows if is_exact]
        globs = [pattern for pattern, is_exact in rows if not is_exact]
        self.assertIn('WM IOV Template.docx', exact)  # the read found the list (AGENTS.md's table names these)
        self.assertIn('colon_blank_answers.pdf', exact)
        self.assertGreaterEqual(len(globs), 3)
        self.assertTrue(all(pattern.endswith('/*') for pattern in globs), globs)

        def inside(pattern, name):  # a path one glob row admits: each '*' a folder of its own
            return pattern[:-1].replace('*', 'lib') + name
        allowed = list(exact)
        allowed += [inside(pattern, name) for pattern in globs for name in ('blank.pdf', 'sample-form.docx',
                                                                            'échantillon.pdf', 'deep/Formulaire é.docx')]
        allowed += ['notes.txt', 'data.csv', 'Müller.csv', 'résumé.txt', 'dir.x/file', 'README']  # no document at all
        got = self.verdicts([(name, HOOK_PLACEHOLDER) for name in allowed])
        self.assertEqual({name: code for name, code in got.items() if code != 0}, {})
        refused = [inside(pattern, f'filled-approved.{kind}') for pattern in globs for kind in HOOK_SPREADSHEETS]
        refused += [inside(pattern, 'sub/readback.ODS') for pattern in globs]
        refused += [inside(pattern, 'Müller.XLSX') for pattern in globs]
        refused += [name.upper() for name in exact if name.upper() != name]  # the exact names stay exact
        refused += [Path(name).with_suffix('.xlsx').as_posix() for name in exact]  # beside each exact fixture
        got = self.verdicts([(name, HOOK_PLACEHOLDER) for name in refused])
        self.assertEqual({name: code for name, code in got.items() if code != 1}, {})
        repo = self.repository()  # nothing staged: nothing to refuse
        self.assertEqual(self.hook(repo).returncode, 0)

    def test_a_list_git_cannot_give_refuses_the_commit(self):
        wrapper = Path(tempfile.mkdtemp(dir=self.scratch.name))
        script = wrapper / 'git'
        script.write_text('#!/usr/bin/env bash\n'
                          'for argument in "$@"; do [ "$argument" = "--diff-filter=${HOOK_TEST_FAIL:-none}" ] && exit 3; done\n'
                          f'exec {self.git} "$@"\n', encoding='utf-8')
        script.chmod(0o755)
        path = f'{wrapper}{os.pathsep}{os.environ.get("PATH", "")}'
        for failing, expected in (('ACR', 3), ('ACMRT', 3), ('none', 0)):
            with self.subTest(failing=failing):
                repo = self.repository()
                self.stage(repo, 'notes.txt')
                self.assertEqual(self.hook(repo, PATH=path, HOOK_TEST_FAIL=failing).returncode, expected)
        repo = self.repository()
        self.stage(repo, 'notes.txt')
        result = subprocess.run([self.bash, 'scripts/hooks/pre-commit'], cwd=repo, capture_output=True,
                                env=hook_environment(self.home, GIT_DIR=str(repo / 'no-such-git-directory')))
        self.assertNotEqual(result.returncode, 0)  # git cannot read the repository: refused, never passed

    def test_a_real_commit_through_core_hooks_path_is_refused_and_one_of_an_allowed_file_lands(self):
        message = Path(tempfile.mkdtemp(dir=self.scratch.name)) / 'message.txt'
        message.write_text('a synthetic commit of the hook test\n', encoding='utf-8')
        for names, lands in ((['Müller-approved.xlsx'], False), (['notes.txt', 'José García visit.xlsx'], False),
                             (['notes.txt'], True)):
            with self.subTest(names=names):
                repo = self.repository()
                self.git_in(repo, 'config', 'core.hooksPath', 'scripts/hooks')
                head = self.git_in(repo, 'rev-parse', 'HEAD').stdout
                for name in names:
                    self.stage(repo, name)
                made = self.git_in(repo, 'commit', '-q', '-F', str(message), check=False)
                self.assertEqual(made.returncode == 0, lands, made.stderr)
                tree = self.git_in(repo, 'ls-tree', '-r', '-z', '--name-only', 'HEAD').stdout.split(b'\0')
                for name in names:
                    self.assertEqual(name.encode('utf-8') in tree, lands, name)
                if not lands:
                    self.assertEqual(self.git_in(repo, 'rev-parse', 'HEAD').stdout, head)

    def test_the_conflict_marker_check_reads_the_same_list_and_every_blob_whole(self):
        filler = b'synthetic filler line\n' * 200_000  # 4.4 MB, past what a pipe holds
        cases = [('conflict-é.txt', HOOK_MARKER, 1), ('conflict file.txt', HOOK_MARKER, 1), ('conflict.txt', HOOK_MARKER, 1),
                 ('tab\tconflict.txt', b'text\n=======\n', 1), ('clean-é.txt', b'no marker here\n', 0),
                 ('large.txt', HOOK_MARKER + filler, 1), ('large-clean.txt', filler, 0)]
        for name, data, expected in cases:
            with self.subTest(name=name):
                repo = self.repository()
                self.stage(repo, name, data)
                result = self.hook(repo)
                self.assertEqual(result.returncode, expected, result.stderr[-400:])
                if expected:
                    self.assertIn(b'BLOCKED: a conflict marker is staged.', result.stderr)

    def test_a_rename_a_type_change_a_file_gone_from_disk_and_a_name_with_a_colon_are_read_for_markers(self):
        """X1-13 (the round-1 check's finding 4): the conflict check reads every blob the commit stores, from the
        index - a rename (moved with a marker added, or a pure move of a file that holds one), a type change (a symlink
        become a file), a staged file since deleted on disk, and a name that starts with a digit 0-3 and a colon, which
        ':<name>' read as another stage of another path. A clean one of each, and a gitlink (no blob), still pass."""
        lines = b''.join(b'synthetic line %d\n' % number for number in range(40))

        def committed(repo, name, data):  # committed first, past the hook
            self.stage(repo, name, data)
            self.git_in(repo, 'commit', '-q', '--no-verify', '-m', 'before')

        def moved(data, appended):
            def case(repo):
                committed(repo, 'orig.txt', data)
                self.git_in(repo, 'mv', '--', 'orig.txt', 'renamed.txt')
                if appended:
                    with (repo / 'renamed.txt').open('ab') as out:
                        out.write(appended)
                    self.git_in(repo, 'add', '--', 'renamed.txt')
                return b'R100' if not appended else b'R'
            return case

        def retyped(data):
            def case(repo):
                (repo / 'target.txt').write_bytes(b'synthetic target\n')
                (repo / 'link.txt').symlink_to('target.txt')
                self.git_in(repo, 'add', '--', 'target.txt', 'link.txt')
                self.git_in(repo, 'commit', '-q', '--no-verify', '-m', 'a symlink')
                (repo / 'link.txt').unlink()
                (repo / 'link.txt').write_bytes(data)
                self.git_in(repo, 'add', '--', 'link.txt')
                return b'T'
            return case

        def gone(repo):  # staged, then deleted from the working tree alone
            self.stage(repo, 'gone.txt', HOOK_MARKER)
            (repo / 'gone.txt').unlink()
            return b'A'

        def named(name, data):
            def case(repo):
                self.stage(repo, name, data)
                return b'A'
            return case

        def gitlink(repo):  # a nested repository staged as a gitlink, its one commit's message a marker line
            inner = repo / 'inner'
            inner.mkdir()
            self.git_in(inner, 'init', '-q', '.')
            self.git_in(inner, 'commit', '-q', '--allow-empty', '-m', '=======')
            self.git_in(repo, 'add', '--', 'inner')
            return b'A'

        clean = b'no marker here\n'
        cases = [('a rename with a marker added', moved(lines, HOOK_MARKER), 1),
                 ('a pure rename of a file that holds a marker', moved(lines + HOOK_MARKER, b''), 1),
                 ('a symlink become a file with a marker', retyped(HOOK_MARKER), 1),
                 ('a staged file deleted on disk', gone, 1)]
        cases += [(f'the name {name!r}', named(name, HOOK_MARKER), 1) for name in ('0:y.txt', '1:x.txt', '2:z.txt', '3:w.txt')]
        cases += [('a clean rename', moved(lines, b''), 0), ('a rename with a clean line added', moved(lines, clean), 0),
                  ('a symlink become a clean file', retyped(clean), 0), ("the name '1:clean.txt', clean", named('1:clean.txt', clean), 0),
                  ('a gitlink', gitlink, 0)]
        for label, make, expected in cases:
            with self.subTest(case=label):
                repo = self.repository()
                shape = make(repo)
                listed = self.git_in(repo, 'diff', '--cached', '--name-status').stdout
                self.assertTrue(listed.startswith(shape), listed)  # git saw the shape the case names
                result = self.hook(repo)
                self.assertEqual(result.returncode, expected, result.stderr[-400:])
                self.assertEqual(b'BLOCKED: a conflict marker is staged.' in result.stderr, bool(expected), result.stderr[-400:])

    def test_the_hook_is_executable_and_committed_executable(self):
        self.assertTrue(os.access(HOOK_FILE, os.X_OK))
        inside = subprocess.run([self.git, 'rev-parse', '--is-inside-work-tree'], cwd=HOOK_REPOSITORY, capture_output=True,
                                env=hook_environment(self.home), check=False)
        if inside.returncode != 0 or inside.stdout.strip() != b'true':
            self.skipTest('the tree is not a git checkout here, so its index cannot be read')
        listed = subprocess.run([self.git, 'ls-files', '-s', '--', 'scripts/hooks/pre-commit'], cwd=HOOK_REPOSITORY,
                                capture_output=True, env=hook_environment(self.home), check=True).stdout
        self.assertTrue(listed.startswith(b'100755 '), listed)
