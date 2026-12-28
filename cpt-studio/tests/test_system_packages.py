"""scripts/ci/cpt-studio-packages.sh - what packages an image holds, and which of them wait for an update - and the
workflow that asks it every week.

Nothing here starts a container or asks a network: docker, apt, apk, curl and pip_audit are stand-ins with made-up
answers, which fail as the real ones do. `apt-get update` ends well though it fetched nothing, unless --error-on=any is
given. `pip_audit` ends with 1 for an advisory and for an error alike, and passes over a package that PyPI does not know
unless --strict is given. `apk version -t` says nothing of a version it cannot read, and ends with 1. dpkg, which
compares two versions of Debian's, and jq are the machine's own."""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / 'scripts' / 'ci' / 'cpt-studio-packages.sh'
WORKFLOWS = ROOT / '.github' / 'workflows'
INSTALLER = ROOT / 'cpt-studio' / 'ops' / 'install.py'
IMAGE = f'# cpt-studio:made revision {"a1" * 20} sha256:{"b2" * 32}'
WAIT = "These wait. How a release takes them: cpt-studio/ops/INSTALL.md, The image's Debian packages and its Python."
STAND_IN = '''
import json, os, re, sys
from pathlib import Path
folder, name, args = Path(__file__).parent, sys.argv[1], sys.argv[2:]
made = json.loads((folder / 'made.json').read_text())
with open(folder / 'calls', 'a') as calls:
    calls.write(json.dumps([name, *args]) + chr(10))
system = next((arg for arg in args if re.fullmatch('debian:[a-z]+-slim|alpine:[0-9.]+', arg)), None)
if name == 'docker' and args[:-1] == ['buildx', 'imagetools', 'inspect', '--raw']:
    if made['registry'][args[-1]] is None:
        sys.exit('ERROR: made to fail')
    print(made['registry'][args[-1]] if isinstance(made['registry'][args[-1]], str)
          else json.dumps(made['registry'][args[-1]]))
elif name == 'docker' and system and made['container']:
    program = args[args.index(system) + 1:]
    os.execvp(program[0], program)  # the script's own program, with the two apts and the apk below
elif name == 'docker':
    text, *broke_off = made[args[args.index('--entrypoint') + 1] if '--entrypoint' in args else args[0]]
    if '{{.Id}}' in args:
        text = text.split(' ')[-1]
    print(text, end='')
    sys.exit('docker: made to fail' if broke_off else 0)
elif name == 'curl':
    [address] = [arg for arg in args if arg.startswith('https://')]
    if made['web'][address] is None:
        sys.exit('curl: (22) The requested URL returned error: 503' if '-fsS' in args else 0)
    print(made['web'][address] if isinstance(made['web'][address], str) else json.dumps(made['web'][address]))
elif name == 'apk':
    one, other = ([int(part) for part in re.split('[.]|-r', version)] if re.fullmatch('[0-9.]+(-r[0-9]+)?', version)
                  else None for version in args[2:])
    if one is None or other is None:
        sys.exit(1)
    print('<=>'[(one > other) - (one < other) + 1])
elif name == 'apt-get' and not made['fetched']:
    print('W: Some index files failed to download. They have been ignored, or old ones used instead.', file=sys.stderr)
    sys.exit(100 if '--error-on=any' in args else 0)
elif name == 'apt-cache':
    for package in args[1:]:
        for held in made['archive'].get(package, []):
            version, archive = held.split()
            print(f'{package:>10} | {version:>10} | http://deb.debian.org/{archive} {archive}/main amd64 Packages')
elif name == 'gate-python':
    if made['pypi'] is None:
        sys.exit('ERROR:pip_audit._cli:made to fail')
    aside, rows = ' '.join(args).replace('--ignore-vuln=', '--ignore-vuln ').split(), []
    for line in Path(args[args.index('-r') + 1]).read_text().split():
        package, version = line.lower().split('==')
        if package not in made['pypi'] and '--strict' in args:
            sys.exit(f'ERROR:pip_audit._cli:{package}: Dependency not found on PyPI and could not be audited')
        rows += [(package, version, *row) for row in made['pypi'].get(package, []) if row[0] not in aside]
    if rows:
        rows.insert(0, ('Name', 'Version', 'ID', 'Fix Versions'))
        widths = [max(map(len, column)) for column in zip(*rows)]
        rows.insert(1, ['-' * width for width in widths])
        for row in rows:
            print(' '.join(cell.ljust(width) for cell, width in zip(row, widths)).rstrip())
        sys.exit(1)
'''
# An image for which nothing waits, and what is answered about it
CURRENT = ('deb base-files 12.4+deb12u12', 'deb libc-bin 2.36-9+deb12u15', 'deb libc6 2.36-9+deb12u15',
           'deb openssl 3.0.22-1~deb12u2', 'py Django==5.2.9', 'py pip==26.3.1')
MADE = {
    # what docker prints: the image and its revision, and what is read in it; with a second entry it then fails
    'image': [IMAGE.partition(' revision ')[2] + '\n'],
    'dpkg-query': [''.join(f'installed {line}\n' for line in reversed(CURRENT[:4])) +
                   'config-files deb libssl1.1 1.1.1n-0+deb11u5\n'],
    'python': [''.join(f'{line}\n' for line in reversed(CURRENT[4:]))],
    'container': True, 'run': ['', 'fails'],  # whether Debian's container starts, and what is said when it does not
    'fetched': True,
    'archive': {'openssl': ['3.0.22-1~deb12u2 bookworm-security', '3.0.19-1~deb12u2 bookworm'],
                'libc6': ['2.36-9+deb12u15 bookworm-security', '2.36-9+deb12u13 bookworm'],
                'libc-bin': ['2.36-9+deb12u15 bookworm-security'], 'base-files': ['12.4+deb12u12 bookworm']},
    'pypi': {'django': [], 'pip': [], 'jinja2': [['PYSEC-2014-8', '2.7.2'], ['PYSEC-2026-1471', '3.1.6']]},
}
# The two images that others make, by the tag and the digest that are pinned, and nothing waits for either
DATABASE, HELPER = f'postgres:17.12-alpine@sha256:{"c3" * 32}', f'python:3-slim@sha256:{"d4" * 32}'
OTHERS_WAIT = "These wait. How a release takes them: cpt-studio/ops/INSTALL.md, The database's image and the helper's."
NOTHING_TO_TAKE = ("These wait for the image's maker: there is no newer build of {}, so there is nothing to take yet."
                   .format)
OF_DATABASE = ('apk alpine-release 3.25.1-r0 alpine-base', 'apk libcrypto3 3.5.10-r0 openssl',
               'apk libssl3 3.5.10-r0 openssl', 'apk musl 1.2.6-r7 musl', 'apk nss_wrapper 1.1.12-r1 nss_wrapper',
               'postgresql 17.12')
OF_HELPER = 'deb base-files 13.8+deb13u6', 'deb openssl 3.5.10-1~deb13u1', 'py pip==26.3.1'
RELEASES = 'https://www.postgresql.org/versions.json'
MAIN, COMMUNITY = (f'https://secdb.alpinelinux.org/v3.25/{name}.json' for name in ('main', 'community'))


def mended(repository, release='v3.25', **sources):
    """Alpine's answer about one repository: of each source package, the versions that mended something."""
    return {'distroversion': release, 'reponame': repository, 'packages': [
        {'pkg': {'name': name, 'secfixes': {version: ['CVE-2026-1'] for version in versions}}}
        for name, versions in sources.items()]}


def released(major='17', minor='12', supported=True):
    return {'major': major, 'latestMinor': minor, 'relDate': '2026-11-12', 'eolDate': '2029-11-08',
            'supported': supported}


def builds(amd64, riscv64='e6'):
    """The registry's answer about an image: its builds, one for each platform, the two digests given by their half."""
    return {'mediaType': 'application/vnd.oci.image.index.v1+json',
            'manifests': [{'digest': f'sha256:{digest * 32}', 'platform': {'os': system, 'architecture': platform}}
                          for system, platform, digest in (('linux', 'riscv64', riscv64), ('linux', 'amd64', amd64),
                                                           ('unknown', 'unknown', '0f'))]}


MADE.update({
    'registry': {image: builds('f1') for pin in (DATABASE, HELPER) for image in (pin, pin.partition('@')[0])},
    'cat': [''.join(f'C:Q1=\nP:{name}\nV:{version}\nA:x86_64\no:{source}\nF:usr/lib\nR:x\n\n'
                    for name, version, source in (line.split()[1:] for line in reversed(OF_DATABASE[:-1])))
            + 'C:Q1=\nP:.postgresql-rundeps\nV:20261216.022527\nA:noarch\nD:musl\n\n'],
    'postgres': ['postgres (PostgreSQL) 17.12\n'],
    'web': {RELEASES: [released('18', '7'), released(), released('13', '23', False)],
            MAIN: mended('main', openssl=['0', '3.5.10-r0', '3.5.9-r2'], curl=['9.0-r0']),
            COMMUNITY: mended('community', nodejs=['0', '26.1.0-r0'])}})


OF_TRIXIE = {'openssl': ['3.5.10-1~deb13u1 trixie-security'], 'base-files': ['13.8+deb13u6 trixie']}


def whole(*packages):
    """A list as the script writes it: its first line, which counts the packages, and they."""
    kinds = [package.split()[0] for package in packages]
    return [f'{IMAGE} {kinds.count("deb")} deb {kinds.count("py")} py', *packages]


@unittest.skipUnless(SCRIPT.is_file(), 'this tree holds no scripts folder')
class ScriptCase(unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.folder = Path(tempfile.mkdtemp(prefix='system-packages-'))
        self.addCleanup(shutil.rmtree, self.folder)
        for name in ('bin', 'tmp'):
            (self.folder / name).mkdir()
        (self.folder / 'stand_in.py').write_text(STAND_IN, encoding='utf-8')
        for name in ('docker', 'apt-get', 'apt-cache', 'gate-python', 'curl', 'apk'):
            stand_in = self.folder / 'bin' / name
            stand_in.write_text(f'#!/bin/sh\nexec "{sys.executable}" -IB "{self.folder}/stand_in.py" {name} "$@"\n',
                                encoding='utf-8')
            stand_in.chmod(0o700)

    def run_script(self, *args, script=SCRIPT, env=None, **made):
        """(exit code, what it said, what it said beside that, the stand-ins' calls)."""
        (self.folder / 'made.json').write_text(json.dumps({**MADE, **made}), encoding='utf-8')
        (self.folder / 'calls').write_text('', encoding='utf-8')
        done = subprocess.run(
            ['bash', str(script), *args], cwd=self.folder, capture_output=True, text=True, timeout=60,
            env={'PATH': f'{self.folder}/bin:{os.environ["PATH"]}', 'TMPDIR': f'{self.folder}/tmp',
                 'LC_ALL': 'en_US.UTF-8', 'CPT_STUDIO_CI_PYTHON': f'{self.folder}/bin/gate-python', **(env or {})})
        self.assertEqual(list((self.folder / 'tmp').iterdir()), [])  # it takes its own files away
        calls = (self.folder / 'calls').read_text(encoding='utf-8').splitlines()
        return done.returncode, done.stdout, done.stderr, [json.loads(call) for call in calls]

    def check(self, *lines, **how):
        (self.folder / 'list.txt').write_text(''.join(f'{line}\n' for line in lines), encoding='utf-8')
        return self.run_script('check', 'list.txt', **how)

    def assert_cannot_tell(self, answer, why):
        """No sentence of an answer, the reason beside it, and the exit code that stands for it alone."""
        code, out, err, _ = answer
        self.assertEqual((code, out), (2, ''), err)
        self.assertIn(why, err)


class ListTests(ScriptCase):
    def test_it_names_the_image_and_its_revision_and_then_every_package_installed_in_order(self):
        code, out, err, _ = self.run_script('list', 'cpt-studio:made')
        self.assertEqual((code, out.splitlines()), (0, [f'{IMAGE} 4 deb 2 py', *CURRENT]), err)
        (self.folder / 'list.txt').write_text(out, encoding='utf-8')
        self.assertEqual(self.run_script('check', 'list.txt')[0], 0)  # the two modes read one form

    def test_the_image_is_read_with_no_network_no_secret_and_nothing_mounted(self):
        *_, calls = self.run_script('list', 'cpt-studio:made')
        runs = [call[2:] for call in calls if call[:2] == ['docker', 'run']]
        self.assertEqual(len(runs), 2)
        for run in runs:
            before = run[:run.index('cpt-studio:made')]
            self.assertEqual(before[:-1], [
                '--rm', '--pull=never', '--network', 'none', '--read-only', '--cap-drop', 'ALL', '--security-opt',
                'no-new-privileges', '--no-healthcheck', '--entrypoint'])

    def test_an_image_that_others_make_is_named_by_its_pin_and_has_no_revision(self):
        for pin, count, packages in ((DATABASE, '5 apk', OF_DATABASE), (HELPER, '2 deb 1 py', OF_HELPER)):
            with self.subTest(pin=pin):
                code, out, err, calls = self.run_script('list', pin, **{
                    'dpkg-query': [''.join(f'installed {line}\n' for line in OF_HELPER[:2])],
                    'python': [f'{OF_HELPER[2]}\n']})
                # without the bundle that the image made for itself, which is no package of Alpine's
                self.assertEqual((code, out.splitlines()), (0, [f'# {pin} sha256:{"b2" * 32} {count}', *packages]), err)
                for run in [call[2:] for call in calls if call[:2] == ['docker', 'run']]:
                    self.assertEqual(run[:run.index(pin) - 1], [
                        '--rm', '--pull=never', '--network', 'none', '--read-only', '--cap-drop', 'ALL',
                        '--security-opt', 'no-new-privileges', '--no-healthcheck', '--entrypoint'])
                (self.folder / 'list.txt').write_text(out, encoding='utf-8')
                self.assertEqual(self.run_script('check', 'list.txt', archive=OF_TRIXIE)[0], 0)
        for made, why in (
                ({'image': ['', 'fails']}, f'there is no image {DATABASE} here'),
                ({'cat': [*MADE['cat'], 'fails']}, f'the Alpine packages of {DATABASE} cannot be read'),
                ({'cat': ['']}, 'is not of an image of Alpine'),
                ({'cat': ['P:musl\nV:1.2.6-r7\n\n']}, 'is no package and its version: apk musl 1.2.6-r7 '),  # no source
                ({'postgres': ['', 'fails']}, f'{DATABASE} does not say which PostgreSQL it holds'),
                ({'postgres': ['postgres (PostgreSQL) 19beta1\n']}, 'package and its version: postgresql 19beta1'),
                ({'postgres': ['']}, 'does not name one version of PostgreSQL')):
            with self.subTest(made=made):
                self.assert_cannot_tell(self.run_script('list', DATABASE, **made), why)

    def test_a_list_that_is_not_whole_is_not_printed(self):
        for made, why in (
                ({'image': ['', 'fails']}, 'there is no image cpt-studio:made here'),
                ({'image': [f' sha256:{"b2" * 32}\n']}, 'does not name an image, its revision and how many'),
                ({'dpkg-query': [*MADE['dpkg-query'], 'fails']},
                 'the Debian packages of cpt-studio:made cannot be read'),
                ({'dpkg-query': ['']}, 'is not of an image of Debian 12'),
                ({'dpkg-query': ['installed deb base-files 13.8+deb13u2\n']}, 'is not of an image of Debian 12'),
                ({'python': [*MADE['python'], 'fails']}, 'the Python packages of cpt-studio:made cannot be read'),
                ({'python': ['']}, 'names no Python package'),
                ({'python': ['py None==None\n']}, 'is no package and its version: py None==None')):
            with self.subTest(made=made):
                self.assert_cannot_tell(self.run_script('list', 'cpt-studio:made', **made), why)


class CheckTests(ScriptCase):
    def test_nothing_waits_is_said_of_a_list_that_debian_and_pypi_were_asked_about_whole(self):
        code, out, err, calls = self.check(*whole(*CURRENT))
        self.assertEqual((code, out.splitlines()), (
            0, [f'{IMAGE} 4 deb 2 py', 'Asked about 4 packages of Debian and 2 of Python.', 'Nothing waits.']), err)
        [asked] = [call[2:] for call in calls if call[0] == 'apt-cache']
        self.assertEqual(asked, ['base-files', 'libc-bin', 'libc6', 'openssl', 'openssl'])  # the control last
        [asked] = [call for call in calls if call[0] == 'gate-python']
        cache = asked[asked.index('--cache-dir') + 1]
        self.assertTrue(cache.startswith(f'{self.folder}/tmp/'), cache)  # PyPI is asked, not an answer kept from before

    def test_a_newer_version_in_the_security_archive_is_named_with_what_is_installed_and_what_mends_it(self):
        code, out, err, _ = self.check(*whole(
            'deb base-files 12.4+deb12u12',  # a newer one, but in bookworm itself: no security update
            'deb libc6 2.36-9+deb12u15',  # the archive's own
            'deb libexpat1 2.5.0-1+deb12u9',  # as text it would come after the newer one
            'deb libpam-modules 1.5.2-6+deb12u2',  # not in the security archive, where another's name begins like it
            'deb libpam-modules-bin 1.5.2-6+deb12u2',
            'deb libtiff6 1:',  # no version dpkg can read: named, not passed over
            'deb openssl 3.0.22-1~deb12u1',
            'deb passwd 1:4.13+dfsg1-1+deb12u2',
            'deb tzdata 2026f-0+deb12u1',  # ahead of the archive
            'deb zlib1g 1:1.2.13.dfsg-1',  # two are held, the newest first
            'py pip==26.3.1'),
            archive={'base-files': ['12.4+deb12u13 bookworm'],
                     'libc6': ['2.36-9+deb12u15 bookworm-security', '2.36-9+deb12u13 bookworm'],
                     'libexpat1': ['2.5.0-1+deb12u10 bookworm-security', '2.5.0-1+deb12u9 bookworm'],
                     'libpam-modules': ['1.5.2-6+deb12u2 bookworm'],
                     'libpam-modules-bin': ['1.5.2-6+deb12u3 bookworm-security', '1.5.2-6+deb12u2 bookworm'],
                     'libtiff6': ['4.5.0-6+deb12u5 bookworm-security'],
                     'openssl': ['3.0.22-1~deb12u2 bookworm-security', '3.0.19-1~deb12u2 bookworm'],
                     'passwd': ['1:4.13.1+dfsg1-0+deb12u1 bookworm-security'],
                     'tzdata': ['2026c-0+deb12u1 bookworm-security'],
                     'zlib1g': ['1:1.2.13.dfsg-1+deb12u2 bookworm-security',
                                '1:1.2.13.dfsg-1+deb12u1 bookworm-security']})
        self.assertEqual((code, out.splitlines()), (1, [
            f'{IMAGE} 10 deb 1 py', 'Asked about 10 packages of Debian and 1 of Python.',
            'deb libexpat1 2.5.0-1+deb12u9 -> 2.5.0-1+deb12u10',
            'deb libpam-modules-bin 1.5.2-6+deb12u2 -> 1.5.2-6+deb12u3',
            'deb libtiff6 1: -> 4.5.0-6+deb12u5',
            'deb openssl 3.0.22-1~deb12u1 -> 3.0.22-1~deb12u2',
            'deb passwd 1:4.13+dfsg1-1+deb12u2 -> 1:4.13.1+dfsg1-0+deb12u1',
            'deb zlib1g 1:1.2.13.dfsg-1 -> 1:1.2.13.dfsg-1+deb12u2', WAIT]), err)
        manual = (ROOT / 'cpt-studio' / 'ops' / 'INSTALL.md').read_text(encoding='utf-8')
        self.assertIn("\n## The image's Debian packages and its Python\n", manual)  # where the last line sends

    def test_an_advisory_about_a_python_package_is_named_once_with_the_version_that_mends_it(self):
        code, out, err, _ = self.check(*whole(
            *CURRENT[:4], 'py Django==2.4.1', 'py Jinja2==3.1.5', 'py pip==25.0.1'), pypi={
                'django': [['PYSEC-2026-9', '']],  # the control's version
                'jinja2': [['PYSEC-2026-1471', '3.1.6']],  # the control's name
                'pip': [['PYSEC-2026-1796', '26.0'], ['PYSEC-2026-1795', '25.3'], ['PYSEC-2026-1796', '26.0']]})
        self.assertEqual((code, out.splitlines()[2:]), (1, [
            'py django 2.4.1 -> no version yet (PYSEC-2026-9)', 'py jinja2 3.1.5 -> 3.1.6 (PYSEC-2026-1471)',
            'py pip 25.0.1 -> 25.3 (PYSEC-2026-1795)', 'py pip 25.0.1 -> 26.0 (PYSEC-2026-1796)', WAIT]), err)

    def test_the_advisories_set_aside_are_those_of_the_gate_s_own_audit_and_no_other(self):
        [audit] = [line for line in SCRIPT.with_name('verify-cpt-studio.sh').read_text(encoding='utf-8').splitlines()
                   if '-m pip_audit' in line]
        aside = re.findall(r'--ignore-vuln[ =](\S+)', audit)
        *_, calls = self.check(*whole(*CURRENT))
        [asked] = [call for call in calls if call[0] == 'gate-python']
        self.assertEqual([word for word in asked if 'ignore' in word], [f'--ignore-vuln={name}' for name in aside])
        # beside another gate it sets aside what that one does
        script = Path(shutil.copy(SCRIPT, self.folder / 'packages.sh'))
        for audit, waits in (('"$python" -m pip_audit --ignore-vuln CVE-1 --ignore-vuln=CVE-2 -r a.txt', ['CVE-3']),
                             ('"$python" -m pip_audit -r a.txt', ['CVE-1', 'CVE-2', 'CVE-3'])):
            with self.subTest(audit=audit):
                (self.folder / 'verify-cpt-studio.sh').write_text(f'# audit\n{audit}\n', encoding='utf-8')
                code, out, err, _ = self.check(*whole(*CURRENT), script=script, pypi={
                    **MADE['pypi'], 'pip': [['CVE-1', '27'], ['CVE-2', '27'], ['CVE-3', '27']]})
                self.assertEqual((code, re.findall(r'CVE-\d', out)), (1, waits), err)

    def test_a_question_that_nobody_answered_is_never_nothing_waits(self):
        for made, why in (
                ({'container': False}, "Debian's archive did not answer"),
                ({'fetched': False}, "Debian's archive did not answer"),  # and the old lists still name the control
                ({'archive': {}}, "Debian's answer does not name openssl 0"),
                ({'archive': {'openssl': ['3.0.22-1~deb12u2 bookworm']}}, "Debian's answer does not name openssl 0"),
                ({'pypi': None}, "PyPI's answer does not name jinja2 2.4.1"),
                ({'pypi': {**MADE['pypi'], 'jinja2': []}}, "PyPI's answer does not name jinja2 2.4.1"),
                ({'pypi': {'pip': [], 'jinja2': MADE['pypi']['jinja2']}}, 'django: Dependency not found on PyPI')):
            with self.subTest(made=made):
                self.assert_cannot_tell(self.check(*whole(*CURRENT), **made), why)
        strange = 'deb libc6-of-nobody 1.0', 'deb libssl1.1 1.1.1n-0+deb11u5'  # apt-cache passes over what it lacks
        self.assert_cannot_tell(self.check(*whole(*CURRENT[:3], *strange, *CURRENT[3:])),
                                "Debian's archive knows no package libc6-of-nobody, libssl1.1.")
        self.assertEqual(self.check(*whole(*CURRENT), env={'TMPDIR': '/nowhere'})[0], 2)  # nor is any other failure

    def test_a_list_whose_form_is_wrong_is_refused_before_anybody_is_asked(self):
        unnamed = 'does not name an image, its revision and how many packages follow'
        listed = whole(*CURRENT)
        for lines, why in (
                ((), unnamed),
                (CURRENT, unnamed),
                ((IMAGE, *CURRENT), unnamed),
                ([f'{line}\r' for line in listed], unnamed),
                (listed[:1], 'is not of an image of Debian 12'),
                (whole(*CURRENT[1:]), 'is not of an image of Debian 12'),
                (whole('deb base-files 13.8+deb13u2', *CURRENT[1:]), 'is not of an image of Debian 12'),
                (whole(*CURRENT[:4]), 'names no Python package'),
                (listed[:-1], 'is not whole: it holds 4 deb 1 py, and its first line says otherwise'),  # its tail lost
                ((*listed[:3], *listed[4:]), 'is not whole: it holds 3 deb 2 py'),
                ((*listed[:2], listed[-1]), 'is not whole: it holds 1 deb 1 py'),  # a few lines of it
                ((*listed, 'py six==1.17.0'), 'is not whole: it holds 4 deb 3 py'),
                ((*listed, ''), 'is no package and its version: '),
                ((*listed, 'deb zlib1g'), 'is no package and its version: deb zlib1g'),
                ((*listed, 'deb zlib1g 1:1.2 amd64'), 'is no package and its version: deb zlib1g 1:1.2 amd64'),
                ((*listed, 'py pillow 13.0.0'), 'is no package and its version: py pillow 13.0.0')):
            with self.subTest(lines=lines[-1:], count=len(lines)):
                answer = self.check(*lines)
                self.assert_cannot_tell(answer, why)
                self.assertEqual(answer[-1], [])
        self.assert_cannot_tell(self.run_script('check', 'no-such-list'), 'the first line of no-such-list does not')

    def of_others(self, pin, *packages, anew=True, **how):
        """``check`` of a list of another's image, which was built ``anew`` since it was pinned."""
        kinds = [package.split()[0] for package in packages]
        count = (f'{kinds.count("apk")} apk' if 'apk' in kinds else f'{kinds.count("deb")} deb {kinds.count("py")} py')
        registry = {**MADE['registry'], pin.partition('@')[0]: builds('f2' if anew else 'f1')}
        return self.check(f'# {pin} sha256:{"b2" * 32} {count}', *packages, **{'registry': registry, **how})

    def test_what_waits_for_an_image_s_maker_is_named_and_red_only_once_it_was_built_anew(self):
        database = {'web': {**MADE['web'], MAIN: mended('main', openssl=['3.5.11-r0'])}}, [
            'apk libcrypto3 3.5.10-r0 -> 3.5.11-r0', 'apk libssl3 3.5.10-r0 -> 3.5.11-r0']
        helper = {'archive': {**OF_TRIXIE, 'openssl': ['3.5.10-1~deb13u2 trixie-security']}}, [
            'deb openssl 3.5.10-1~deb13u1 -> 3.5.10-1~deb13u2']
        for pin, packages, (made, said) in ((DATABASE, OF_DATABASE, database), (HELPER, OF_HELPER, helper)):
            tag = pin.partition('@')[0]
            with self.subTest(tag=tag):
                code, out, err, calls = self.of_others(pin, *packages, anew=False, **made)
                self.assertEqual((code, out.splitlines()[2:]), (0, [*said, NOTHING_TO_TAKE(tag)]), err)
                self.assertEqual([call[-1] for call in calls if call[1] == 'buildx'], [pin, tag])
                # the build for another platform came later: the whole is another one, and there is nothing to take
                later = {**MADE['registry'], tag: builds('f1', riscv64='e7')}
                self.assertNotEqual(later[tag], later[pin])
                code, out, err, _ = self.of_others(pin, *packages, registry=later, **made)
                self.assertEqual((code, out.splitlines()[-1]), (0, NOTHING_TO_TAKE(tag)), err)
                code, out, err, _ = self.of_others(pin, *packages, **made)
                self.assertEqual((code, out.splitlines()[2:]), (
                    1, [*said, f'There is a newer build of {tag}.', OTHERS_WAIT]), err)

    def test_the_registry_is_asked_only_when_it_decides_and_must_name_both_builds(self):
        web = {**MADE['web'], MAIN: mended('main', openssl=['3.5.11-r0'])}
        archive = {**MADE['archive'], 'openssl': ['3.0.23-1~deb12u1 bookworm-security']}
        for code, answer in ((0, self.of_others(DATABASE, *OF_DATABASE)),  # nothing waits, though it was built anew
                             (1, self.of_others(DATABASE, *OF_DATABASE[:-1], 'postgresql 17.11', web=web)),
                             (1, self.check(*whole(*CURRENT), archive=archive))):  # ours: we build it anew ourselves
            self.assertEqual((answer[0], [call for call in answer[3] if call[1] == 'buildx']), (code, []), answer[2])
        tag, no_digest = DATABASE.partition('@')[0], builds('f2')
        del no_digest['manifests'][1]['digest']
        for of in (tag, DATABASE):
            for made in (None, '', '<html></html>', {}, {'manifests': []}, no_digest, builds('f'),
                         {'manifests': builds('f2')['manifests'][:1]}):  # which is not of the host's platform
                with self.subTest(of=of, made=made):
                    self.assert_cannot_tell(
                        self.of_others(DATABASE, *OF_DATABASE, web=web, registry={**MADE['registry'], of: made}),
                        f'the registry does not say which build of {tag} is pinned and which is the newest')

    def test_the_database_s_image_is_asked_about_at_alpine_and_at_postgresql(self):
        code, out, err, calls = self.of_others(DATABASE, *OF_DATABASE)
        self.assertEqual((code, out.splitlines()[1:]), (
            0, ['Asked about 5 packages of Alpine 3.25 and PostgreSQL 17.12.', 'Nothing waits.']), err)
        self.assertEqual([call[-1] for call in calls if call[0] == 'curl'], [RELEASES, MAIN, COMMUNITY])
        [asked] = [call for call in calls if call[:2] == ['docker', 'run']]
        self.assertEqual(asked[2:7], ['--rm', '-i', '--network', 'none', 'alpine:3.25'])  # its own apk compares

    def test_an_older_minor_and_a_major_that_is_mended_no_more_are_named_first(self):
        waits = {MAIN: mended('main', openssl=['3.5.11-r0'])}
        for releases, version, said in (
                ([released()], '17.11', ['postgresql 17.11 -> 17.12 (of 2026-11-12)']),
                ([released(minor='9')], '17.12', []),  # ahead of a list that is behind
                ([released(minor='13', supported=False)], '17.12', [
                    'postgresql 17.12 -> 17.13 (of 2026-11-12)',
                    'postgresql 17.12 -> a newer major: no more fixes since 2029-11-08'])):
            with self.subTest(version=version, releases=releases):
                code, out, err, _ = self.of_others(DATABASE, *OF_DATABASE[:-1], f'postgresql {version}', anew=False,
                                                   web={**MADE['web'], RELEASES: releases, **waits})
                self.assertEqual((code, out.splitlines()[2:]), (1 if said else 0, [
                    *said, 'apk libcrypto3 3.5.10-r0 -> 3.5.11-r0', 'apk libssl3 3.5.10-r0 -> 3.5.11-r0',
                    OTHERS_WAIT if said else NOTHING_TO_TAKE('postgres:17.12-alpine')]), err)

    def test_a_package_of_alpine_is_named_once_with_the_newest_version_that_mended_its_source(self):
        code, out, err, _ = self.of_others(DATABASE, *OF_DATABASE, web={
            **MADE['web'],
            MAIN: mended('main', openssl=['3.5.9-r2', '3.5.10-r1', '3.5.10-r10', '3.5.10-r9', '0'],  # r10 is the newest
                         musl=['1.2.6-r3', '1.2.5-r9'],  # mended in what is installed already
                         libcrypto3=['9.0-r0']),  # a source of that name is not where libcrypto3 comes from
            COMMUNITY: mended('community', nss_wrapper=['1.1.12:-r2', '1.0-r0'])})  # none that apk can read: named
        self.assertEqual((code, out.splitlines()[2:-2]), (1, [
            'apk libcrypto3 3.5.10-r0 -> 3.5.10-r10', 'apk libssl3 3.5.10-r0 -> 3.5.10-r10',
            'apk nss_wrapper 1.1.12-r1 -> 1.1.12:-r2']), err)
        manual = (ROOT / 'cpt-studio' / 'ops' / 'INSTALL.md').read_text(encoding='utf-8')
        self.assertIn("\n## The database's image and the helper's\n", manual)  # where the last line sends

    def test_the_helper_s_image_is_asked_about_at_the_debian_it_is_of(self):
        code, out, err, calls = self.of_others(HELPER, *OF_HELPER, archive=OF_TRIXIE)
        self.assertEqual((code, out.splitlines()[1:]), (
            0, ['Asked about 2 packages of Debian and 1 of Python.', 'Nothing waits.']), err)
        [asked] = [call for call in calls if call[:2] == ['docker', 'run']]
        self.assertIn('debian:trixie-slim', asked)
        archive = {**OF_TRIXIE, 'base-files': ['13.8+deb13u7 trixie', '13.8+deb13u8 bookworm-security'],
                   'openssl': ['3.5.10-1~deb13u2 trixie-security']}
        code, out, err, _ = self.of_others(HELPER, *OF_HELPER, archive=archive)
        self.assertEqual((code, out.splitlines()[2:-2]), (
            1, ['deb openssl 3.5.10-1~deb13u1 -> 3.5.10-1~deb13u2']), err)

    def test_a_question_about_the_database_that_nobody_answered_is_never_nothing_waits(self):
        web, page = MADE['web'], '<html><title>Please wait</title></html>'
        unnamed = "PostgreSQL's list of its releases does not name 17 and its newest minor"
        for made, why in (
                ({RELEASES: None}, "PostgreSQL's list of its releases did not answer"),
                ({RELEASES: page}, unnamed), ({RELEASES: [released('18', '7')]}, unnamed),
                ({RELEASES: [released(minor='')]}, unnamed), ({RELEASES: [{'major': '17'}]}, unnamed),
                ({MAIN: None}, "Alpine's security database did not answer"),
                ({COMMUNITY: None}, "Alpine's security database did not answer"),
                ({MAIN: page}, "Alpine's security database does not answer about main of v3.25"),
                ({MAIN: mended('main')}, 'does not answer about main of v3.25'),
                ({MAIN: mended('main', release='v3.24', openssl=['9.0-r0'])}, 'does not answer about main of v3.25'),
                ({COMMUNITY: web[MAIN]}, 'does not answer about community of v3.25'),
                ({MAIN: mended('main', curl=['9.0-r0'])}, "Alpine's answer does not name openssl 0")):
            with self.subTest(made=made):
                self.assert_cannot_tell(self.of_others(DATABASE, *OF_DATABASE, web={**web, **made}), why)
        self.assert_cannot_tell(self.of_others(DATABASE, *OF_DATABASE, container=False),
                                "Alpine's apk did not compare the versions")

    def test_a_list_of_another_s_image_whose_form_is_wrong_is_refused_before_anybody_is_asked(self):
        first = f'# {DATABASE} sha256:{"b2" * 32} 5 apk'
        for lines, why in (
                ([f'# postgres:17.12-alpine sha256:{"b2" * 32} 5 apk', *OF_DATABASE], 'does not name an image'),
                ([f'# sha256:{"d4" * 32} sha256:{"b2" * 32} 2 deb 1 py', *OF_HELPER], 'does not name an image'),
                ([first.replace(' 5 apk', ' 6 apk'), *OF_DATABASE],
                 'is not whole: it holds 5 apk, and its first line says otherwise'),
                ([first, *OF_DATABASE[:-1]], 'does not name one version of PostgreSQL'),
                ([first, *OF_DATABASE, 'postgresql 17.11'], 'does not name one version of PostgreSQL'),
                ([first, *OF_DATABASE[1:]], 'is not of an image of Alpine'),
                ([first, *OF_DATABASE, 'py pip==26.3.1'], 'is no package and its version: py pip==26.3.1'),
                ([f'{IMAGE} 5 apk', *OF_DATABASE], 'is no package and its version: apk alpine-release'),  # one of ours
                ([f'# {HELPER} sha256:{"b2" * 32} 1 deb 1 py', CURRENT[0], OF_HELPER[2]],
                 'is not of an image of Debian 13')):
            with self.subTest(lines=lines[:1]):
                answer = self.check(*lines)
                self.assert_cannot_tell(answer, why)
                self.assertEqual(answer[-1], [])

    def test_used_in_another_way_it_says_how_it_is_used(self):
        for args in ((), ('check',), ('list',), ('scan', 'list.txt'), ('check', 'list.txt', 'list.txt')):
            with self.subTest(args=args):
                self.assert_cannot_tell(self.run_script(*args), 'use "cpt-studio-packages.sh list <image>"')


class WorkflowTests(unittest.TestCase):
    def test_it_asks_every_week_about_the_image_that_serves_and_cancels_nothing(self):
        if not WORKFLOWS.is_dir():
            self.skipTest('this tree holds no .github folder')
        scan, gate = ((WORKFLOWS / f'{name}.yml').read_text(encoding='utf-8')
                      for name in ('cpt-studio-scan', 'cpt-studio'))
        settings = [line for line in scan.splitlines() if line.strip() and not line.lstrip().startswith('#')]
        for line in ('  schedule:', '  workflow_dispatch:', '    types: [opened, synchronize]', '  contents: read',
                     '  group: cpt-studio-scan-${{ github.ref }}', '  cancel-in-progress: false'):
            self.assertEqual(settings.count(line), 1, line)
        self.assertRegex(scan, r"(?m)^    - cron: '\d+ \d+ \* \* \d'$")  # one day of the week
        self.assertEqual(re.findall(r"(?m)^      - '(.+)'$", scan),
                         ['.github/workflows/cpt-studio-scan.yml', 'scripts/ci/cpt-studio-packages.sh',
                          'docs/foundation/live-packages.txt', 'docs/foundation/db-packages.txt',
                          'docs/foundation/helper-packages.txt'])  # and the pull request that brings a list has it read
        # each list is a job of its own, so that none is hidden by what waits in another
        self.assertEqual(re.findall(r'(?m)^          - list: (.+)$', scan), ['live', 'db', 'helper'])
        self.assertIn('      fail-fast: false\n', scan)
        self.assertNotIn('continue-on-error', scan)
        self.assertNotIn('schedule:', gate)  # its group cancels a run that is under way

    def test_what_waits_is_red_but_on_a_pull_request_and_what_cannot_be_told_is_red_there_too(self):
        """The step's own lines, run as GitHub runs them, beside a script that ends with the code asked for."""
        scan = WORKFLOWS / 'cpt-studio-scan.yml'
        if not scan.is_file():
            self.skipTest('this tree holds no .github folder')
        [step] = re.findall(r'(?m)^        run: \|\n((?:          .+\n)+)', scan.read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory(prefix='system-packages-') as folder:
            script = Path(folder, 'scripts', 'ci', 'cpt-studio-packages.sh')
            script.parent.mkdir(parents=True)
            script.write_text('echo "$@"\nexit "$MADE"\n', encoding='utf-8')
            for event, codes in (('schedule', (0, 1, 2)), ('workflow_dispatch', (0, 1, 2)),
                                 ('pull_request', (0, 0, 2))):
                for made, code in enumerate(codes):
                    with self.subTest(event=event, made=made):
                        done = subprocess.run(
                            ['bash', '-e', '-c', step], cwd=folder, capture_output=True, text=True,
                            env={'PATH': os.environ['PATH'], 'GITHUB_EVENT_NAME': event, 'MADE': str(made),
                                 'LIST': 'live'})
                        self.assertEqual((done.returncode, done.stdout),
                                         (code, 'check docs/foundation/live-packages.txt\n'), done.stderr)

    @unittest.skipUnless(INSTALLER.is_file() and SCRIPT.is_file(), 'this tree holds no ops or no scripts folder')
    def test_the_lists_of_the_images_that_others_make_are_those_of_the_installer_s_pins(self):
        """A pin that moved without its list would have the old image asked about, and the new one never."""
        spec = importlib.util.spec_from_file_location('install_system_packages', INSTALLER)
        install = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(install)
        for name, at, pin in (('db', 1, install.POSTGRES_IMAGE), ('helper', 2, install.HELPER_IMAGE)):  # by its id
            listed = (ROOT / 'docs' / 'foundation' / f'{name}-packages.txt').read_text(encoding='utf-8')
            self.assertEqual(listed.split()[at], pin, name)
        # a pull request that brings nothing but such a list runs this test too
        gate = (ROOT / '.github' / 'workflows' / 'cpt-studio.yml').read_text(encoding='utf-8')
        for name in ('db', 'helper'):
            self.assertEqual(gate.count(f"      - 'docs/foundation/{name}-packages.txt'\n"), 2, name)
