"""scripts/hooks/pre-commit, run in throwaway repositories (owner direction D437; EXCEL-SPEC X-12, D-X-25; the Excel lane's
refutation round 1, X1-1). Every staged name is read as git stores it, NUL-separated, so no path git prints quoted - a byte
over 0x7f anywhere in it, a tab, a line feed, a double quote, a backslash - lets a document through; a rename or a copy
into a blocked name is refused as an addition is; a spreadsheet is refused wherever it is, the fixture folders' globs
included, while every row of the allowlist (read from the hook itself, never retyped here) still admits its own fixtures;
trailing dots, spaces and control characters hide no extension; a list git cannot give refuses the commit. The
conflict-marker check reads its names the same way, and every blob the commit stores - a rename and a type change too,
whole, from the index (a staged file since deleted on disk included), a name with a colon still a path (X1-13).

Round 2 (X2-5): every blob is read by its object id, so a name shaped like git describe's output is a path, never a
revision; a blob that cannot be read refuses; a lone '=======' in a CRLF file is a marker; every staged file but a
deletion is read for documents too - a change and a type change of a tracked workbook included - and for what its bytes
are, whatever its name: an OOXML or ODF package or an OLE2 file is an office document, held to the allowlist, and one
holding a workbook's parts is a spreadsheet, never admitted, beside the five spreadsheet types' five more (.xls .xlsb
.xltm .ots .numbers); the two doors open only on a declared reason, as DECLARE_CANCELLATION's check takes one, and the
document door never admits a spreadsheet; a refusal that says a spreadsheet is never committed offers no door; and no
refusal's words are ever run.

Round 3: both doors take a declared reason by the one rule in scripts/lib/inflight.sh, which the hook sources - 12 or more
characters once trimmed, a letter among them, never a bare token - and a hook that cannot read it opens no door (X3-1). An
OLE2 file whose directory names a Workbook or Book stream, or an EncryptedPackage, is a spreadsheet (X3-2). The allowlist
is read as a closed world: a line of it that is not blank, a comment or one arm fails the test (X3-4). The document
refusal names no folder, only an exact row with the date and what was read (X3-7). CI runs these tests when the hook, a
file it calls or sources, or AGENTS.md changes, not only cpt-studio/ (X3-3).

After the after-B wave (X-D5-1): the workflow's path filters are read as GitHub reads them - '*' never crosses '/', '**'
does, a '!' counts in its order - and a line of the list or a character of a filter this test cannot read fails.

Each case is a fresh copy of one repository holding the hook, the ruling check it calls, the shared library it sources
and an empty ledger, with no global or system git configuration read and no ALLOW_* variable set. Every staged file is a
synthetic placeholder, never a document - an office container's parts placeholders too; everything is written under the
test's own temporary folder and removed with it."""
import io
import os
import re
import shutil
import struct
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

HOOK_REPOSITORY = Path(settings.BASE_DIR).resolve().parent
HOOK_FILE = HOOK_REPOSITORY / 'scripts' / 'hooks' / 'pre-commit'
HOOK_RULING_CHECK = HOOK_REPOSITORY / 'scripts' / 'check-ruling-recorded.sh'
# the shared declared-reason check the hook sources (X3-1), and the transport that library loads with it
HOOK_LIBRARY_FILES = ('inflight.sh', 'runs-api.sh')
HOOK_PLACEHOLDER = b'synthetic placeholder bytes, not a document\n'
HOOK_SPREADSHEETS = ('xlsx', 'xlsm', 'xltx', 'ods', 'fods', 'xltm', 'xlsb', 'xls', 'ots', 'numbers')
HOOK_DOCUMENTS = ('docx', 'pdf')
HOOK_REASON = 'a synthetic case of the hook test, read and adjudicated'  # a declared reason: words, 12 or more
HOOK_BARE = ('', '1', '0', 'no', 'false', 'true', 'TRUE', 'yes', 'Y', 'on', 'force', 'skip', ' ', 'x' * 11)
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


def hook_container(kind: str) -> bytes:
    """A synthetic office container whose parts are placeholders, never a document: an OOXML workbook or word document
    (deflated, as Excel and Word write them, so only the parts' names can be read in its bytes), an ODF spreadsheet or
    text document (its mimetype first and stored, as ODF requires), or an OLE2 compound file's header."""
    if kind == 'ole2':
        return bytes.fromhex('d0cf11e0a1b11ae1') + HOOK_PLACEHOLDER
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as archive:
        if kind.startswith('odf-'):
            archive.writestr(zipfile.ZipInfo('mimetype'), f'application/vnd.oasis.opendocument.{kind[4:]}')
            archive.writestr('content.xml', HOOK_PLACEHOLDER)
        else:
            archive.writestr('[Content_Types].xml', HOOK_PLACEHOLDER)
            archive.writestr({'ooxml-workbook': 'xl/workbook.xml', 'ooxml-word': 'word/document.xml'}[kind],
                             HOOK_PLACEHOLDER)
    return buffer.getvalue()


def hook_ole2(*streams: str, sector_shift: int = 9, content: bytes = b'') -> bytes:
    """A synthetic OLE2 compound file whose streams are empty placeholders, never a document (X3-2): a header, one FAT
    sector, one directory sector holding a root entry and one stream entry per name in ``streams`` - UTF-16LE and ended
    by a NUL, as the format writes names, each entry 128 bytes - and, when ``content`` is given, one more sector of those
    bytes, where a stream's bytes would be, never in the directory. ``sector_shift`` 9 is version 3's 512-byte sector,
    12 version 4's 4096-byte one."""
    size, free, end, none = 1 << sector_shift, 0xFFFFFFFF, 0xFFFFFFFE, 0xFFFFFFFF
    header = (bytes.fromhex('d0cf11e0a1b11ae1') + bytes(16)
              + struct.pack('<5H', 0x3E, 3 if sector_shift == 9 else 4, 0xFFFE, sector_shift, 6) + bytes(6)
              # directory sectors (version 3 counts none), FAT sectors, the first directory sector, the transaction,
              # the mini stream's cutoff, the mini FAT's first sector and count, the DIFAT's first sector and count
              + struct.pack('<9I', 0 if sector_shift == 9 else 1, 1, 1, 0, 4096, end, 0, end, 0)
              + struct.pack('<109I', 0, *[free] * 108))  # the FAT is sector 0
    fat = struct.pack(f'<{size // 4}I', 0xFFFFFFFD, end, end if content else free, *[free] * (size // 4 - 3))

    def entry(name, kind, child=none, right=none):
        encoded = name.encode('utf-16-le') + b'\0\0'
        return (encoded.ljust(64, b'\0') + struct.pack('<HBB', len(encoded), kind, 1) + struct.pack('<3I', none, right, child)
                + bytes(16) + struct.pack('<I', 0) + bytes(16) + struct.pack('<IQ', end, 0))

    entries = [entry('Root Entry', 5, child=1 if streams else none)]
    entries += [entry(name, 2, right=index + 2 if index + 1 < len(streams) else none) for index, name in enumerate(streams)]
    if len(header) != 512 or any(len(item) != 128 for item in entries) or len(entries) * 128 > size or len(content) > size:
        raise ValueError('not a compound file of this shape')
    body = header.ljust(size, b'\0') + fat + b''.join(entries).ljust(size, b'\0')
    return body + content.ljust(size, b'\0') if content else body


def hook_zip(names, size=0) -> bytes:
    """A plain zip - no office package's parts - of placeholder entries, the first ``size`` bytes long if given."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_STORED) as archive:
        for name in names:
            archive.writestr(name, HOOK_PLACEHOLDER * (size // len(HOOK_PLACEHOLDER) + 1) if size else HOOK_PLACEHOLDER)
            size = 0
    return buffer.getvalue()


def allowlist_rows(hook_text: str) -> list:
    """The hook's allowlist as it reads it: each arm of the case over the staged name, (pattern, exact) - read from the
    hook's own text, so a row added later is tested the day it lands. Read as a closed world (round 3, hook-5, X3-4):
    every line of the case is blank, a comment, or one arm - one quoted exact name or one bare glob, then ') continue
    ;;' - and any other line fails, so an arm this reader cannot read (a trailing comment, two names in one arm, a
    'continue;;') is never silently left out of the tests that read the list while the hook admits its file."""
    found = re.findall(r'(?ms)^  case "\$f" in\n(.*?)^  esac\n', hook_text)
    if len(found) != 1:
        raise AssertionError(f'{len(found)} allowlist blocks, not one')
    rows = []
    for line in found[0].splitlines():
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        arm = re.fullmatch(r'\s*("[^"|]+"|[^\s#()"|]+)\)\s+continue ;;\s*', line)
        if not arm:
            raise AssertionError(f'an allowlist line this test cannot read as one arm: {line!r}')
        pattern = arm.group(1)
        rows.append((pattern[1:-1], True) if pattern.startswith('"') else (pattern, False))
    return rows


def workflow_path_filters(text: str, event: str) -> list:
    """The ``paths`` filters of ``event`` in a workflow's ``on:`` block, in their order (X-D5-1). Only that list is read,
    never another list of the event's, and it is read as a closed world: each of its lines is blank, a comment, or one
    item - one filter in single quotes, or in double quotes with no backslash, a comment after it allowed - and any other
    line fails, so no filter, a negation least of all, is left out of the reading in silence."""
    triggers = re.search(r'(?ms)^on:\n(.*?)(?=^\S|\Z)', text)
    block = triggers and re.search(rf'(?ms)^  {event}:\n(.*?)(?=^  \S|\Z)', triggers.group(1))
    if not block:
        raise AssertionError(f'no {event} trigger in the workflow')
    lists = re.findall(r'(?ms)^    paths:\n(.*?)(?=^    \S|\Z)', block.group(1))
    if len(lists) != 1:
        raise AssertionError(f'{len(lists)} paths lists under {event}, not one')
    filters = []
    for line in lists[0].splitlines():
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        item = re.fullmatch(r'''      - (?:'([^']+)'|"([^"\\]+)")(?:\s+#.*)?\s*''', line)
        if not item:
            raise AssertionError(f'a paths line this test cannot read as one filter: {line!r}')
        filters.append(item.group(1) or item.group(2))
    return filters


def workflow_filter_regex(pattern: str) -> re.Pattern:
    """One path filter as GitHub matches a changed file's path against it (X-D5-1; its filter pattern cheat sheet): '*'
    any run of characters but '/'; '**' any run, '/' included, and '**/' at the start or after a '/' any folders or none
    (GitHub's '**/README.md' matches the root's README.md); every other character itself. A character GitHub gives a
    meaning this reader does not read ('?', '+', '[', ']', a backslash) fails, never guessed at."""
    if re.search(r'[?+\[\]\\]', pattern):
        raise AssertionError(f'a path filter this test does not read: {pattern!r}')
    translated = {'**/': '(?:.*/)?', '**': '.*', '*': '[^/]*'}
    return re.compile(re.sub(r'(?:^|(?<=/))\*\*/|\*\*|\*|[^*]+',
                             lambda token: translated.get(token[0], re.escape(token[0])), pattern), re.DOTALL)


def workflow_runs_for(path: str, filters) -> bool:
    """Whether a change to ``path`` alone starts the workflow under its ``paths`` filters, read in their order as GitHub
    reads them (X-D5-1): a '!' filter that matches after a match leaves the path out, and a filter that matches after
    that takes it in again - the last filter that matches decides, and a path no filter matches is left out."""
    runs = False
    for one in filters:
        negated = one.startswith('!')
        if workflow_filter_regex(one[1:] if negated else one).fullmatch(path):
            runs = not negated
    return runs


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
        (cls.base / 'scripts' / 'lib').mkdir(parents=True)
        (cls.base / 'docs' / 'foundation').mkdir(parents=True)
        copies = [(HOOK_FILE, cls.base / 'scripts' / 'hooks' / 'pre-commit'),
                  (HOOK_RULING_CHECK, cls.base / 'scripts' / 'check-ruling-recorded.sh')]
        copies += [(HOOK_REPOSITORY / 'scripts' / 'lib' / name, cls.base / 'scripts' / 'lib' / name) for name in HOOK_LIBRARY_FILES]
        for source, target in copies:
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
        self.assertIn(b'BLOCKED: a spreadsheet is staged.', refused.stderr)
        self.assertIn(b'no allowlist row and no\n  variable admits one', refused.stderr)
        self.assertNotIn(b'ALLOW_', refused.stderr)  # it says never: it offers no door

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
                          'for argument in "$@"; do [ "$argument" = "${HOOK_TEST_FAIL:-none}" ] && exit 3; done\n'
                          f'exec {self.git} "$@"\n', encoding='utf-8')
        script.chmod(0o755)
        path = f'{wrapper}{os.pathsep}{os.environ.get("PATH", "")}'
        # one list now, read by both checks (X2-5); and a blob git cannot give is a doubt, which refuses
        for failing, expected in (('--diff-filter=ACMRT', 3), ('cat-file', 1), ('none', 0)):
            with self.subTest(failing=failing):
                repo = self.repository()
                self.stage(repo, 'notes.txt')
                result = self.hook(repo, PATH=path, HOOK_TEST_FAIL=failing)
                self.assertEqual(result.returncode, expected, result.stderr[-400:])
                self.assertEqual(b'BLOCKED: a staged file cannot be read.' in result.stderr, failing == 'cat-file')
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
                 ('large.txt', HOOK_MARKER + filler, 1), ('large-clean.txt', filler, 0),
                 # a CRLF file (round 2, hook-5): a lone separator left by a half-resolved conflict, all three, none
                 ('crlf-separator.txt', b'text\r\n=======\r\n', 1),
                 ('crlf-all-three.txt', b'<<<<<<< HEAD\r\nours\r\n=======\r\ntheirs\r\n>>>>>>> side\r\n', 1),
                 ('crlf-clean.txt', b'no marker here\r\n========\r\n= ======\r\n', 0)]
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

    def test_a_name_shaped_like_git_describe_output_is_read_by_its_blob(self):
        """Round 2, hook-0: git resolves ':0:<name>' as a revision before it reads the index, so a name ending in -g<hex>
        that abbreviates one object - git describe's shape - read that object: a staged marker passed, and a clean file
        was refused for another blob's markers. Each case first asserts git still misreads the name (the re-tester's
        cases)."""
        clean = b'no marker here\n'
        env = hook_environment(self.home)
        cases = (('VERSION-v2.1-3-g{head7}', HOOK_MARKER, 1), ('release-g{head7}~0', HOOK_MARKER, 1),
                 ('dir/sub/build-g{head}', HOOK_MARKER, 1), ('notes-g{tree7}', HOOK_MARKER, 1),
                 ('notes-g{other7}', clean, 0))
        for template, data, expected in cases:
            with self.subTest(template=template):
                repo = self.repository()
                head = self.git_in(repo, 'rev-parse', 'HEAD').stdout.decode().strip()
                tree = self.git_in(repo, 'rev-parse', 'HEAD^{tree}').stdout.decode().strip()
                other = subprocess.run([self.git, 'hash-object', '-w', '--stdin'], cwd=repo, env=env, check=True,
                                       capture_output=True,
                                       input=b'<<<<<<< a\nx\n=======\ny\n>>>>>>> b\n').stdout.decode().strip()
                name = template.format(head7=head[:7], head=head, tree7=tree[:7], other7=other[:7])
                self.stage(repo, name, data)
                staged = self.git_in(repo, 'ls-files', '-s', '-z').stdout.split(b'\0')
                blob = next(row.split(b' ')[1] for row in staged if row.endswith(b'\t' + name.encode()))
                misread = self.git_in(repo, 'rev-parse', f':0:{name}').stdout.strip()
                # On a git that still misreads this name (2.43, this host) the case tests the hook's fix; a newer git
                # reads ':0:<name>' as the index path (2.56.1, the CI runner, measured 2026-12-03), where the misread
                # cannot happen - the hook must still give the expected outcome on both, asserted below either way.
                if misread != blob:
                    self.assertNotEqual(misread, blob)
                result = self.hook(repo)
                self.assertEqual(result.returncode, expected, result.stderr[-400:])
                self.assertEqual(b'BLOCKED: a conflict marker is staged.' in result.stderr, bool(expected),
                                 result.stderr[-400:])

    def test_a_blob_that_cannot_be_read_refuses_the_commit(self):
        """A staged blob the object store no longer holds (its loose object removed after git add): a doubt, refused -
        never read as a blob without a marker or a document."""
        for name in ('notes.txt', 'approved.xlsx', 'blank.docx'):
            with self.subTest(name=name):
                repo = self.repository()
                self.stage(repo, name)
                blob = self.git_in(repo, 'rev-parse', f':0:{name}').stdout.decode().strip()
                (repo / '.git' / 'objects' / blob[:2] / blob[2:]).unlink()
                self.assertNotEqual(self.git_in(repo, 'cat-file', '-t', blob, check=False).returncode, 0)
                result = self.hook(repo, ALLOW_CLINICAL_DOC=HOOK_REASON, ALLOW_CONFLICT_MARKER=HOOK_REASON)
                self.assertEqual(result.returncode, 1, result.stderr[-400:])
                self.assertIn(b'BLOCKED: a staged file cannot be read.', result.stderr)

    def test_only_a_declared_reason_opens_either_door_by_the_one_shared_rule(self):
        """Round 2, hook-6: ALLOW_CONFLICT_MARKER opened on any non-empty value, 0 and no included. Round 3, hook-6
        (X3-1): twelve blanks, tabs, dots or digits then opened both doors, and inflight_declaration_ok,
        DECLARE_CANCELLATION's check, took each of them too. The one rule now lives in scripts/lib/inflight.sh alone,
        which the hook sources: 12 or more characters once the white space around them is trimmed, a letter among them,
        never a bare token. Both doors open on exactly the values that check takes - an empty value on neither, as no
        declaration was made - in the C locale and in C.UTF-8, where a letter is the locale's (under C, ASCII only);
        an opened door says what it admitted and why."""
        library = HOOK_REPOSITORY / 'scripts' / 'lib' / 'inflight.sh'
        refused = (*HOOK_BARE, ' ' * 12, '\t' * 12, '.' * 12, '-' * 12, '1' * 12, ' \t' * 6, '  yes yes yes  ',
                   ' ' * 6 + 'abcdefghijk', 'abcdefghijk' + '\t' * 3, '  true' + ' ' * 10)
        opened = (HOOK_REASON, 'x' * 12, '  a synthetic reason, padded  ', 'a1b2c3d4e5f6', '\ta reason after a tab')
        by_locale = {'é' * 12: {'C': False, 'C.UTF-8': True}}
        self.assertEqual(len(set(refused) | set(opened) | set(by_locale)), len(refused) + len(opened) + len(by_locale))
        for locale in ('C', 'C.UTF-8'):
            expected = {**dict.fromkeys(refused, False), **dict.fromkeys(opened, True),
                        **{value: verdicts[locale] for value, verdicts in by_locale.items()}}
            for value, opens in expected.items():
                with self.subTest(locale=locale, value=value):
                    theirs = value != '' and subprocess.run(
                        [self.bash, '-c', '. "$1" && inflight_declaration_ok "$2"', 'inflight', str(library), value],
                        env=hook_environment(self.home, LC_ALL=locale), capture_output=True).returncode == 0
                    self.assertEqual(theirs, opens, 'inflight_declaration_ok, DECLARE_CANCELLATION\'s check')
                    repo = self.repository()
                    self.stage(repo, 'conflict.txt', HOOK_MARKER)
                    conflict = self.hook(repo, ALLOW_CONFLICT_MARKER=value, LC_ALL=locale)
                    self.assertIn(b'BLOCKED: a conflict marker is staged.', conflict.stderr)
                    repo = self.repository()
                    self.stage(repo, 'unlisted-blank-form.docx')
                    document = self.hook(repo, ALLOW_CLINICAL_DOC=value, LC_ALL=locale)
                    self.assertEqual((conflict.returncode, document.returncode), (0, 0) if opens else (1, 1),
                                     (conflict.stderr[-300:], document.stderr[-300:]))
                    if opens:
                        self.assertIn(f'ALLOW_CONFLICT_MARKER declared: {value}'.encode(), conflict.stderr)
                        self.assertIn(f'ALLOW_CLINICAL_DOC declared: {value}'.encode(), document.stderr)
                        self.assertIn(b'unlisted-blank-form.docx', document.stderr)

    def test_a_hook_that_cannot_read_the_shared_check_opens_no_door(self):
        """X3-1: the doors' rule lives in scripts/lib/inflight.sh alone, and the hook keeps no copy of it. A hook beside
        no readable library, or beside one that cannot load its own transport (whose check then refuses every
        declaration), opens neither door, still refuses what it refuses, and holds up no commit that needs no door."""
        hook_text = HOOK_FILE.read_text(encoding='utf-8')
        self.assertEqual(hook_text.count('inflight_declaration_ok "$1"'), 1)
        self.assertNotIn('force|skip', hook_text)  # the bare tokens are listed in the library alone
        for missing, says in (('scripts/lib/inflight.sh', b'scripts/lib/inflight.sh cannot be read'),
                              ('scripts/lib/runs-api.sh', b'lib/runs-api.sh is missing or unreadable')):
            with self.subTest(missing=missing):
                repo = self.repository()
                (repo / missing).unlink()
                self.stage(repo, 'notes.txt')
                self.assertEqual(self.hook(repo).returncode, 0, 'a commit that needs no door')
                results = []
                for name, data, door in (('conflict.txt', HOOK_MARKER, 'ALLOW_CONFLICT_MARKER'),
                                         ('unlisted-blank-form.docx', HOOK_PLACEHOLDER, 'ALLOW_CLINICAL_DOC')):
                    repo = self.repository()
                    (repo / missing).unlink()
                    self.stage(repo, name, data)
                    results.append(self.hook(repo, **{door: HOOK_REASON}))
                self.assertEqual([result.returncode for result in results], [1, 1])
                for result in results:
                    self.assertNotIn(b'declared:', result.stderr)
                    self.assertIn(says, result.stderr)

    def test_a_spreadsheet_is_never_admitted_and_a_refusal_that_says_never_offers_no_door(self):
        """Round 2, hook-1: the refusal said a spreadsheet is never committed, then offered ALLOW_CLINICAL_DOC=1, which
        committed it. The document door now never admits a spreadsheet - by its name or its bytes - and a refusal that
        says never offers no door; the door admits the documents it lists, saying so."""
        workbook = hook_container('ooxml-workbook')
        cases = (([('approved.xlsx', HOOK_PLACEHOLDER)], 1), ([('approved.bin', workbook)], 1),
                 ([('blank-form.docx', HOOK_PLACEHOLDER), ('approved.xlsx', HOOK_PLACEHOLDER)], 1),
                 ([('blank-form.docx', HOOK_PLACEHOLDER)], 0), ([('blank-form.bin', hook_container('ooxml-word'))], 0))
        for staged, expected in cases:
            with self.subTest(staged=[name for name, _ in staged]):
                repo = self.repository()
                for name, data in staged:
                    self.stage(repo, name, data)
                result = self.hook(repo, ALLOW_CLINICAL_DOC=HOOK_REASON)
                self.assertEqual(result.returncode, expected, result.stderr[-400:])
                for name, _ in staged:
                    self.assertIn(name.encode(), result.stderr)
                if expected:
                    self.assertIn(b'BLOCKED: a spreadsheet is staged.', result.stderr)
                    self.assertIn(b'is never\n  committed', result.stderr)
                    self.assertNotIn(b'ALLOW_', result.stderr)  # it says never: no door is offered
                else:
                    self.assertIn(f'ALLOW_CLINICAL_DOC declared: {HOOK_REASON}'.encode(), result.stderr)
                    self.assertIn(b'Admitted outside the allowlist', result.stderr)
                    self.assertNotIn(b'never committed', result.stderr.replace(b'\n  ', b' '))
        repo = self.repository()  # without the door, a document's refusal offers it, and says no "never"
        self.stage(repo, 'blank-form.docx')
        refused = self.hook(repo)
        self.assertEqual(refused.returncode, 1)
        self.assertIn(b'BLOCKED: a clinical document is being added', refused.stderr)
        self.assertIn(b"ALLOW_CLINICAL_DOC='", refused.stderr)
        self.assertNotIn(b'never committed', refused.stderr.replace(b'\n  ', b' '))

    def test_a_tracked_workbook_changed_or_retyped_is_refused_and_one_removed_is_not(self):
        """Round 2, hook-1 and hook-2: a document or a workbook let in once - past the hook, as a door, --no-verify or a
        clone without the hook can - passed every later change (M) unread, and a symlink or a gitlink under a blocked
        name become a file (T) passed too. Every staged file but a deletion is read now; removing a stray with git rm
        is never refused, and a change to an allowlisted fixture or a text file still passes."""
        def committed(repo, name, data=HOOK_PLACEHOLDER):  # past the hook
            self.stage(repo, name, data)
            self.git_in(repo, 'commit', '-q', '--no-verify', '-m', 'let in past the hook')

        def changed(repo, name):
            committed(repo, name)
            self.stage(repo, name, HOOK_PLACEHOLDER + b'filled in later\n')
            return b'M'

        def from_symlink(repo, name):
            (repo / name).parent.mkdir(parents=True, exist_ok=True)
            (repo / name).symlink_to('target.txt')
            (repo / 'target.txt').write_bytes(HOOK_PLACEHOLDER)
            self.git_in(repo, 'add', '--', name, 'target.txt')
            self.git_in(repo, 'commit', '-q', '--no-verify', '-m', 'a symlink')
            (repo / name).unlink()
            self.stage(repo, name)
            return b'T'

        def from_gitlink(repo, name):
            head = self.git_in(repo, 'rev-parse', 'HEAD').stdout.decode().strip()
            self.git_in(repo, 'update-index', '--add', '--cacheinfo', f'160000,{head},{name}')
            self.git_in(repo, 'commit', '-q', '--no-verify', '-m', 'a gitlink')
            self.stage(repo, name)
            return b'T'

        blocked = ('approved.xlsx', 'approved.xlsm', 'approved.xltx', 'approved.ods', 'approved.fods', 'approved.xls',
                   'approved.docx', 'approved.pdf', 'Müller-approved.XLSX', 'apps/transcribe-md/tests/e2e/fixtures/filled.xlsx')
        allowed = ('WM IOV Template.docx', 'apps/transcribe-md/tests/e2e/fixtures/sample-form.docx', 'notes.txt')
        for names, expected in ((blocked, 1), (allowed, 0)):
            for name in names:
                for make in (changed, from_symlink, from_gitlink):
                    with self.subTest(name=name, shape=make.__name__):
                        repo = self.repository()
                        status = make(repo, name)
                        listed = self.git_in(repo, 'diff', '--cached', '--name-status').stdout
                        self.assertTrue(listed.startswith(status + b'\t'), listed)  # git saw the shape the case names
                        result = self.hook(repo)
                        self.assertEqual(result.returncode, expected, result.stderr[-400:])
        for name in ('approved.xlsx', 'approved.docx'):  # removing a stray, however it got in, is never refused
            with self.subTest(removed=name):
                repo = self.repository()
                committed(repo, name)
                self.git_in(repo, 'rm', '-q', '--', name)
                self.assertTrue(self.git_in(repo, 'diff', '--cached', '--name-status').stdout.startswith(b'D\t'))
                self.assertEqual(self.hook(repo).returncode, 0)

    def test_an_office_container_is_what_its_bytes_say_whatever_its_name(self):
        """Round 2, hook-3: the export's own bytes passed under a download's or a backup's name, and a workbook saved
        as .xls or .xlsb passed. A staged file is what its bytes are: an OOXML workbook or an ODF spreadsheet is a
        spreadsheet, never admitted, at any name; an OOXML word document, an ODF text or an OLE2 file is a document,
        held to the allowlist as a .docx is; a plain zip, an image, a large file and a text that quotes the parts' names
        are none of these."""
        sheets = {kind: hook_container(kind) for kind in ('ooxml-workbook', 'odf-spreadsheet')}
        documents = {kind: hook_container(kind) for kind in ('ooxml-word', 'odf-text', 'ole2')}
        names = ('CPT-Studio-approved-r2-20261126T184000.xlsx.crdownload', 'approved.xlsx.part', 'approved.xlsx~',
                 'approved.xlsx.bak', 'approved.xlsx.zip', 'approved', 'nested/dir/visit.bin', 'Müller-approved.dat')
        refused = [(f'{kind}/{name}', data) for name in names for kind, data in {**sheets, **documents}.items()]
        exact, folder = 'WM IOV Template.docx', 'apps/transcribe-md/tests/e2e/fixtures/sample-form.docx'
        refused += [(name, data) for name in (exact, folder) for data in sheets.values()]  # a workbook at a fixture's name
        got = self.verdicts(refused)
        self.assertEqual({name: code for name, code in got.items() if code != 1}, {})
        admitted = [(name, data) for name in (exact, folder) for data in documents.values()]
        admitted += [('archive.zip', hook_zip(['notes.txt', 'image.png'])), ('large.zip', hook_zip(['big.bin'], 1 << 20)),
                     ('image.png', b'\x89PNG\r\n\x1a\n' + HOOK_PLACEHOLDER * 30_000),
                     ('notes.txt', b'[Content_Types].xml xl/workbook.xml application/vnd.oasis.opendocument.spreadsheet\n'),
                     ('large.bin', HOOK_PLACEHOLDER * 30_000)]
        got = self.verdicts(admitted)
        self.assertEqual({name: code for name, code in got.items() if code != 0}, {})
        # the door admits a document by its bytes, and never a spreadsheet by its bytes
        self.assertEqual(self.verdicts([('approved.bin', documents['ooxml-word'])], ALLOW_CLINICAL_DOC=HOOK_REASON),
                         {'approved.bin': 0})
        self.assertEqual(self.verdicts([('approved.bin', sheets['ooxml-workbook'])], ALLOW_CLINICAL_DOC=HOOK_REASON),
                         {'approved.bin': 1})

    def test_an_ole2_file_whose_directory_names_a_workbook_is_a_spreadsheet(self):
        """Round 3, hook-1 and the check's finding 1 (X3-2): every OLE2 file was a document, so an Excel 97-2003
        workbook's bytes under a download's or a backup's name were admitted by the door, and at a fixture folder by no
        door at all, and so was a password-encrypted workbook. An OLE2 file whose directory names a Workbook stream, a
        Book stream (Excel 5.0 and 95) or an EncryptedPackage - in any case, at any entry, in 512- or 4096-byte
        sectors - is a spreadsheet: refused at every name, by no door. Any other OLE2 file is a document, held to the
        allowlist and admitted by the door as before - a Word file, a name that only begins with Workbook or Book, and
        a stream's bytes that hold the name off an entry's boundary among them."""
        door = {'ALLOW_CLINICAL_DOC': HOOK_REASON}
        workbook = hook_ole2('Workbook')
        sheets = [('approved.xls.bak', workbook, door), ('CPT-Studio-approved-r2-20261126T184000.xls.crdownload', workbook, door),
                  ('apps/transcribe-md/tests/e2e/fixtures/approved.bin', workbook, {}), ('WM IOV Template.docx', workbook, {}),
                  ('approved.xls', workbook, door), ('approved-95.bin', hook_ole2('Book'), door),
                  ('approved-upper.bin', hook_ole2('WORKBOOK'), door), ('approved-v4.bin', hook_ole2('workbook', sector_shift=12), door),
                  ('approved-second-entry.bin', hook_ole2('\x05SummaryInformation', 'Workbook'), door),
                  ('approved-encrypted.bin', hook_ole2('EncryptionInfo', 'EncryptedPackage'), door),
                  ('approved-encrypted-v4.bin', hook_ole2('EncryptionInfo', 'encryptedpackage', sector_shift=12), door)]
        for name, data, extra in sheets:
            with self.subTest(spreadsheet=name):
                repo = self.repository()
                self.stage(repo, name, data)
                result = self.hook(repo, **extra)
                self.assertEqual(result.returncode, 1, result.stderr[-400:])
                self.assertIn(b'BLOCKED: a spreadsheet is staged.', result.stderr)
                self.assertNotIn(b'ALLOW_', result.stderr)  # it says never: no door is offered
        word = hook_ole2('WordDocument', '1Table')
        quoted = hook_ole2('WordDocument', content=b'synthetic placeholder text ' + 'Workbook'.encode('utf-16-le') + b'\0\0')
        documents = [('approved.bin', word), ('approved-workbooks.bin', hook_ole2('Workbooks')), ('approved-book1.bin', hook_ole2('Book1')),
                     ('quoted.bin', quoted), ('bare-header.bin', hook_container('ole2'))]
        self.assertEqual(quoted.index('Workbook'.encode('utf-16-le')) % 128, 27)  # off a directory entry's boundary
        for name, data in documents:
            with self.subTest(document=name):
                self.assertEqual(self.verdicts([(name, data)], **door), {name: 0})  # the door admits a document
                repo = self.repository()
                self.stage(repo, name, data)
                refused = self.hook(repo)  # and without it, it is refused as a document, never as a spreadsheet
                self.assertEqual(refused.returncode, 1)
                self.assertIn(b'BLOCKED: a clinical document is being added', refused.stderr)
                self.assertNotIn(b'spreadsheet is staged', refused.stderr)
        self.assertEqual(self.verdicts([('WM IOV Template.docx', word), ('apps/transcribe-md/tests/e2e/fixtures/sample-form.docx', word)]),
                         {'WM IOV Template.docx': 0, 'apps/transcribe-md/tests/e2e/fixtures/sample-form.docx': 0})

    def test_the_document_refusal_names_no_folder_only_an_exact_row(self):
        """Round 3, hook-8 (X3-7): the document refusal told a member to put a fixture under
        apps/transcribe-md/tests/e2e/fixtures/ or apps/transcribe-md/src/<folder>/__fixtures__/ - folders of an app
        retired on 2026-09-17 whose rows admit any document there with no door, so following the advice admitted
        apps/transcribe-md/tests/e2e/fixtures/deep/er/visit-123.pdf. The refusal now names no folder of the allowlist:
        the way in is an exact row, with the date and what was read, or a declared reason."""
        repo = self.repository()
        self.stage(repo, 'visit-123.pdf')
        refused = self.hook(repo)
        self.assertEqual(refused.returncode, 1)
        self.assertIn(b'BLOCKED: a clinical document is being added', refused.stderr)
        words = refused.stderr.replace(b'\n  ', b' ')
        self.assertIn(b'add an exact row for it to the allowlist in scripts/hooks/pre-commit, with the date and what you read.', words)
        self.assertIn(b"ALLOW_CLINICAL_DOC='", refused.stderr)
        globs = [pattern for pattern, exact in allowlist_rows(HOOK_FILE.read_text(encoding='utf-8')) if not exact]
        self.assertGreaterEqual(len(globs), 3)
        for pattern in globs:
            self.assertNotIn(pattern.split('*')[0].encode(), refused.stderr, pattern)
        self.assertNotIn(b'__fixtures__', refused.stderr)

    def test_no_refusal_s_words_are_ever_run(self):
        """Round 2, hook-4: the conflict refusal's here-document was unquoted, so the backticks around '| tail' ran as a
        command substitution on every refusal - a bash syntax error printed and the advice cut short. Every refusal now
        prints its words as written: none holds a backtick, none runs, and the advice line is whole."""
        wrapper = Path(tempfile.mkdtemp(dir=self.scratch.name))
        (wrapper / 'git').write_text('#!/usr/bin/env bash\n[ "$1" = cat-file ] && exit 3\n'
                                     f'exec {self.git} "$@"\n', encoding='utf-8')
        (wrapper / 'git').chmod(0o755)
        unreadable = {'PATH': f'{wrapper}{os.pathsep}{os.environ.get("PATH", "")}'}
        refusals = ((('conflict.txt', HOOK_MARKER), {}, b'BLOCKED: a conflict marker is staged.'),
                    (('approved.xlsx', HOOK_PLACEHOLDER), {}, b'BLOCKED: a spreadsheet is staged.'),
                    (('blank-form.docx', HOOK_PLACEHOLDER), {}, b'BLOCKED: a clinical document is being added'),
                    (('notes.txt', HOOK_PLACEHOLDER), unreadable, b'BLOCKED: a staged file cannot be read.'))
        for (name, data), extra, headline in refusals:
            with self.subTest(refusal=headline):
                repo = self.repository()
                self.stage(repo, name, data)
                result = self.hook(repo, **extra)
                self.assertEqual(result.returncode, 1)
                self.assertIn(headline, result.stderr)
                for ran in (b'`', b'command substitution', b'syntax error', b'command not found'):
                    self.assertNotIn(ran, result.stderr)
                self.assertIsNone(re.search(rb': line [0-9]+: ', result.stderr), result.stderr)  # bash's own words
        repo = self.repository()
        self.stage(repo, 'conflict.txt', HOOK_MARKER)
        self.assertIn(b"git diff --name-only --diff-filter=U     # the authority, never '| tail'\n", self.hook(repo).stderr)

    def test_agents_md_s_allowlist_table_holds_the_hook_s_rows(self):
        """Round 2, hook-7: AGENTS.md's table, which says it is the hook's list, had lost a row (the rebuild fixture) and
        spelled the three folder rows as no engine the hook uses matches them. It is held to the hook's rows, in its
        order and as written - AGENTS.md's own rule: if the two disagree, the hook is right and the table is stale."""
        text = (HOOK_REPOSITORY / 'AGENTS.md').read_text(encoding='utf-8')
        table = re.search(r'(?ms)^#### The fixture allowlist is ONE list.*?^\| Allowed \| Why \|\n\|---\|---\|\n(.*?)\n\n', text)
        self.assertIsNotNone(table, 'the table was not found')
        rows = re.findall(r'(?m)^\| `([^`]+)` \|', table.group(1))
        self.assertEqual(len(rows), len(table.group(1).splitlines()))  # every row of the table read
        self.assertEqual(rows, [pattern for pattern, _ in allowlist_rows(HOOK_FILE.read_text(encoding='utf-8'))])

    def test_the_allowlist_is_read_as_a_closed_world(self):
        """Round 3, hook-5 (X3-4): allowlist_rows dropped every line of the case it could not parse, so a row written
        with a trailing comment, as two names in one arm, or with 'continue;;' admitted its file while every test that
        reads the list - the AGENTS.md table's among them - read one row fewer and passed. Every line is now blank, a
        comment or one arm, and any other line fails; the hook's own list reads whole, and a row added in the plain form
        is read as one more row."""
        text = HOOK_FILE.read_text(encoding='utf-8')
        rows = allowlist_rows(text)
        block = re.search(r'(?ms)^  case "\$f" in\n(.*?)^  esac\n', text).group(1)
        arms = [line for line in block.splitlines() if line.strip() and not line.lstrip().startswith('#')]
        self.assertEqual(len(rows), len(arms))  # every arm of the hook's list read
        self.assertGreaterEqual(len(rows), 8)
        anchor = '    "colon_blank_answers.pdf")                           continue ;;\n'
        self.assertEqual(text.count(anchor), 1)
        for planted in ('    "docs/blank-intake.pdf") continue ;;  # read 2026-12-01: blank\n',
                        '    "docs/blank-intake.pdf"|"docs/blank-consent.pdf") continue ;;\n',
                        '    docs/forms/*|docs/blank/*) continue ;;\n',
                        '    "docs/blank-intake.pdf") continue;;\n',
                        '    "docs/blank-intake.pdf")\n        continue ;;\n'):
            with self.subTest(planted=planted):
                with self.assertRaises(AssertionError):
                    allowlist_rows(text.replace(anchor, anchor + planted))
        added = allowlist_rows(text.replace(anchor, anchor + '    "docs/blank-intake.pdf") continue ;;\n'))
        self.assertEqual(added, rows[:rows.index(('colon_blank_answers.pdf', True)) + 1] + [('docs/blank-intake.pdf', True)]
                         + rows[rows.index(('colon_blank_answers.pdf', True)) + 1:])

    def ci_workflow(self) -> str:
        """The text of cpt-studio.yml, the only workflow that runs these tests."""
        workflow = HOOK_REPOSITORY / '.github' / 'workflows' / 'cpt-studio.yml'
        if not workflow.is_file():
            self.skipTest('the tree holds no .github folder here, so there is no workflow to read')
        return workflow.read_text(encoding='utf-8')

    def ci_misses(self, text: str) -> dict:
        """{event: each file these tests read whose change alone would start no run} under a workflow text's filters."""
        needed = [path.relative_to(HOOK_REPOSITORY).as_posix() for path in (Path(__file__).resolve(), HOOK_FILE, HOOK_RULING_CHECK)]
        needed += [f'scripts/lib/{name}' for name in HOOK_LIBRARY_FILES] + ['AGENTS.md']
        return {event: [path for path in needed if not workflow_runs_for(path, workflow_path_filters(text, event))]
                for event in ('pull_request', 'push')}

    def test_ci_runs_these_tests_when_the_hook_or_anything_they_read_changes(self):
        """Round 3, hook-0 (X3-3): the only workflow that runs these tests (cpt-studio.yml) started only for changes
        under cpt-studio/, so a pull request that changed the hook alone, AGENTS.md's allowlist table alone or
        scripts/lib/inflight.sh alone ran none of them, and the next pull request under cpt-studio/ failed for a change
        it never made. Both its pull_request and its push paths now cover every file these tests read from the
        repository: this module, the hook, the ruling check and the library it calls and sources, and AGENTS.md - each
        held to the filters as GitHub reads them (X-D5-1)."""
        text = self.ci_workflow()
        for event in ('pull_request', 'push'):
            self.assertIn('cpt-studio/**', workflow_path_filters(text, event), event)
        self.assertEqual(self.ci_misses(text), {'pull_request': [], 'push': []})

    def test_the_workflow_s_path_filters_are_read_as_github_reads_them(self):
        """X-D5-1 (the independent check after the after-B wave): X3-3's test read the filters with fnmatch, whose '*'
        crosses '/' and whose '!' is a letter, and read single-quoted lines only, so filters GitHub starts no run under -
        'scripts/*' for the hook, a '!' after the hook's folder - passed it, while '**/AGENTS.md', which GitHub reads as
        the root's AGENTS.md too, failed it. The filters are read as GitHub reads them: '*' never crosses '/', '**' does,
        and they count in their order, a '!' leaving out what matched before it; a line of the list or a character of a
        filter this test cannot read fails. GitHub's own examples first, then cases planted in the workflow's text."""
        # GitHub's filter pattern cheat sheet (workflow syntax, filter patterns): each row's filters, the paths it gives
        # as matching them, and paths beside them that must not match (the negation row's are GitHub's own)
        documented = ((('*',), ('README.md', 'server.rb'), ('docs/README.md',)),
                      (('*.js',), ('app.js', 'index.js'), ('js/index.js',)),
                      (('**',), ('all/the/files.md',), ()),
                      (('**.js',), ('index.js', 'js/index.js', 'src/js/app.js'), ('index.jsx',)),
                      (('docs/*',), ('docs/README.md', 'docs/file.txt'), ('docs/mona/octocat.txt',)),
                      (('docs/**',), ('docs/README.md', 'docs/mona/octocat.txt'), ('README.md',)),
                      (('docs/**/*.md',), ('docs/README.md', 'docs/mona/hello-world.md', 'docs/a/markdown/file.md'),
                       ('docs/mona/octocat.txt',)),
                      (('**/docs/**',), ('docs/hello.md', 'dir/docs/my-file.txt', 'space/docs/plan/space.doc'),
                       ('mydocs/hello.md',)),
                      (('**/README.md',), ('README.md', 'js/README.md'), ('js/README.mdx',)),
                      (('**/*src/**',), ('a/src/app.js', 'my-src/code/js/app.js'), ('src',)),
                      (('**/*-post.md',), ('my-post.md', 'path/their-post.md'), ('post.md',)),
                      (('**/migrate-*.sql',), ('migrate-10909.sql', 'db/migrate-v1.0.sql', 'db/sept/migrate-v1.sql'),
                       ('migrate.sql',)),
                      (('*.md', '!README.md'), ('hello.md',), ('README.md', 'docs/hello.md')),
                      (('*.md', '!README.md', 'README*'), ('hello.md', 'README.md', 'README.doc'), ()))
        for filters, started, left in documented:
            with self.subTest(filters=filters):
                self.assertEqual([path for path in started + left if workflow_runs_for(path, filters)], list(started))
        text = self.ci_workflow()
        first, agents, hooks = "      - 'cpt-studio/**'\n", "      - 'AGENTS.md'\n", "      - 'scripts/hooks/**'\n"
        scripts = hooks + ("      - 'scripts/lib/inflight.sh'\n      - 'scripts/lib/runs-api.sh'\n"
                           "      - 'scripts/check-ruling-recorded.sh'\n")
        for anchor in (first, agents, hooks, scripts):
            self.assertEqual(text.count(anchor), 2, anchor)  # once in each event's list
        hook, negation = ['scripts/hooks/pre-commit'], "      - '!scripts/hooks/pre-commit'\n"
        planted = (((hooks, "      - 'scripts/*'\n"), hook),  # '*' never crosses '/'
                   ((hooks, "      - 'scripts/*/pre-commit'\n"), []),  # ... and stands for one folder's name
                   ((scripts, "      - 'scripts/**'\n"), []),  # '**' crosses '/'
                   ((agents, "      - '**/AGENTS.md'\n"), []),  # ... and '**/' stands for no folder too
                   ((hooks, hooks + negation), hook),  # a '!' after a match leaves the path out
                   ((hooks, hooks + negation + "      - 'scripts/hooks/pre-*'\n"), []),  # ... and a match after it takes it in
                   ((first, "      - '!AGENTS.md'\n" + first), []),  # a '!' before any match leaves out nothing
                   ((hooks, hooks + '      - "!scripts/hooks/*"\n'), hook))  # a filter in double quotes is read too
        for (old, new), missing in planted:
            with self.subTest(planted=new):
                self.assertEqual(self.ci_misses(text.replace(old, new)), {'pull_request': missing, 'push': missing})
        for unreadable in ("      - scripts/lib/inflight.sh\n", "      - 'scripts/lib/inflight.sh' - 'AGENTS.md'\n",
                           "      - 'scripts/hooks/pre-commit?'\n", "      - '!scripts/hooks/pre-comm[i]t'\n"):
            with self.subTest(unreadable=unreadable):
                with self.assertRaisesRegex(AssertionError, 'this test (cannot|does not) read'):
                    self.ci_misses(text.replace(hooks, hooks + unreadable))

    def test_the_hook_is_executable_and_committed_executable(self):
        self.assertTrue(os.access(HOOK_FILE, os.X_OK))
        inside = subprocess.run([self.git, 'rev-parse', '--is-inside-work-tree'], cwd=HOOK_REPOSITORY, capture_output=True,
                                env=hook_environment(self.home), check=False)
        if inside.returncode != 0 or inside.stdout.strip() != b'true':
            self.skipTest('the tree is not a git checkout here, so its index cannot be read')
        listed = subprocess.run([self.git, 'ls-files', '-s', '--', 'scripts/hooks/pre-commit'], cwd=HOOK_REPOSITORY,
                                capture_output=True, env=hook_environment(self.home), check=True).stdout
        self.assertTrue(listed.startswith(b'100755 '), listed)
