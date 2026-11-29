#!/usr/bin/env python3
"""Unit tests of frontdeploy.py (stdlib unittest). Run:
    python3 -I -B front/quillmd/deploy/tests/test_frontdeploy.py
Scratch goes under $QF_SCRATCH (default ~/quillmd-front-tests) and is not deleted."""
import hashlib
import base64
import importlib.util
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
DEPLOY = os.path.dirname(HERE)
spec = importlib.util.spec_from_file_location('frontdeploy', os.path.join(DEPLOY, 'frontdeploy.py'))
fd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fd)
SCRATCH = os.environ.get('QF_SCRATCH') or os.path.expanduser('~/quillmd-front-tests')
os.makedirs(SCRATCH, exist_ok=True)
SRC_ROOT = os.environ.get('QF_SRC_ROOT') or os.path.abspath(os.path.join(DEPLOY, '..', '..', '..'))
def rd(path, mode='r'):
    with open(path, mode) as f:
        return f.read()


def wr(path, data, mode='w'):
    with open(path, mode) as f:
        f.write(data)


BASELINE = rd(os.path.join(DEPLOY, 'nginx', 'quillmd.baseline'), 'rb')
TEMPLATE = rd(os.path.join(DEPLOY, 'nginx', 'quillfront-locations.in'), 'rb')
QUILLFRONT = rd(os.path.join(DEPLOY, 'nginx', 'quillfront'), 'rb')
BASELINE_SHA = 'b3ab66023547790e861c3d12b39d8b268de8748ba6453f830194a4df6e4a3dbb'   # QUILLMD_VHOST_AFTER
CSP = fd.csp_for(["'sha256-abc='"])


def quiet(fn, *a, **k):
    buf = io.StringIO()
    with redirect_stdout(buf):
        r = fn(*a, **k)
    return r, buf.getvalue()


def args(**kw):
    return type('A', (), kw)


def make_repo(index_html=None, extra=None, after_pin=BASELINE_SHA):
    """A minimal repo: the deploy folder (copied), a small valid site, a stub of CPT Studio's installer
    pinning the quillmd vhost, and nginx/quillfront rendered for that site."""
    root = tempfile.mkdtemp(prefix='unit-', dir=SCRATCH)
    dst = os.path.join(root, 'front', 'quillmd', 'deploy')
    shutil.copytree(DEPLOY, dst, ignore=shutil.ignore_patterns('tests', '__pycache__'))
    site = os.path.join(root, 'front', 'quillmd', 'site')
    os.makedirs(os.path.join(site, 'fonts'))
    if index_html is None:
        index_html = ('<!DOCTYPE html>\n<html><head><meta charset="utf-8">\n<script>\nvar a = 1;\n</script>\n'
                      '<link rel="icon" href="data:image/svg+xml,%3Csvg%3E%3C/svg%3E">\n'
                      '<link rel="stylesheet" href="fonts/fonts.css">\n<link rel="stylesheet" href="site.css">\n'
                      '</head><body><a href="/privacy">Privacy</a><script src="site.js"></script></body></html>\n')
    files = {
        'index.html': index_html.encode(),
        'site.css': b'body{}\n',
        'site.js': b'document.documentElement.classList.add("x");\n',
        'fonts/fonts.css': b'@font-face{font-family:"T";src:url(t.woff2) format("woff2")}\n',
        'fonts/t.woff2': b'wOF2' + b'\0' * 60,
    }
    files.update(extra or {})
    for r, data in files.items():
        p = os.path.join(site, *r.split('/'))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f:
            f.write(data)
    os.makedirs(os.path.join(root, 'cpt-studio', 'ops'))
    with open(os.path.join(root, 'cpt-studio', 'ops', 'install.py'), 'w') as f:
        f.write("QUILLMD_VHOST_BEFORE = '%s'\nQUILLMD_VHOST_AFTER = '%s'\n" % ('e' * 64, after_pin))
    # the co-tenant check the update act runs (a program row of its manifest)
    os.makedirs(os.path.join(root, 'scripts'))
    shutil.copy2(os.path.join(SRC_ROOT, *fd.COTENANTS_REL.split('/')), os.path.join(root, *fd.COTENANTS_REL.split('/')))
    problems, info, hashes, _ = fd.scan_site(root)
    if not problems:
        qf, _ = fd.render_quillfront(BASELINE, TEMPLATE, fd.csp_for(hashes))
        with open(os.path.join(dst, 'nginx', 'quillfront'), 'wb') as f:
            f.write(qf)
    return root


class Render(unittest.TestCase):
    def test_baseline_is_quillmd_vhost_after(self):
        self.assertEqual(hashlib.sha256(BASELINE).hexdigest(), BASELINE_SHA)

    def test_staged_quillfront_is_the_rendering(self):
        problems, info, hashes, _ = fd.scan_site(SRC_ROOT)
        self.assertEqual(problems, [])
        new, notes = fd.render_quillfront(BASELINE, TEMPLATE, fd.csp_for(hashes))
        self.assertEqual(new, QUILLFRONT)

    def test_the_quillmd_blocks_head_is_in_it_byte_for_byte_and_the_proxy_is_not(self):
        new, _ = fd.render_quillfront(BASELINE, TEMPLATE, CSP)
        lines = BASELINE.split(b'\n')
        self.assertEqual(lines[22], b'server {')
        self.assertEqual(lines[31], b'    client_max_body_size 200m;')
        self.assertEqual(new.count(b'\n'.join(lines[22:31]) + b'\n'), 1)   # "server {" .. ssl_protocols and its blank line, 23-31
        self.assertEqual(new.count(b'\n'.join(lines[33:56])), 0)          # the proxy's "location /" { ... }, 34-56: gone (D467)
        block, _, _ = fd.quillmd_block(BASELINE)
        at = block.index(fd.ANCHOR)
        body = new[new.index(b'server {'):-1]
        locs, _ = fd.render_locations(TEMPLATE, CSP)
        self.assertEqual(body, block[:at] + locs + b'}')                   # the block's head, the locations, its end; nothing else
        every = [d['name'] for d in fd.all_directives(fd.nginx_tree(new.decode()))]
        self.assertNotIn('client_max_body_size', every)
        self.assertEqual([n for n in every if n.startswith('proxy_')], [])
        self.assertNotIn(b'connection_upgrade', new)                       # no map of the quillmd vhost, not even named
        self.assertEqual(fd.map_variables(BASELINE.decode()), ['$connection_upgrade_qmd'])

    def test_location_root_is_the_301_to_the_page(self):
        new, _ = fd.render_quillfront(BASELINE, TEMPLATE, CSP)
        srv = fd.nginx_tree(new.decode())[0]
        root = [c for c in srv['block'] if c['name'] == 'location' and c['args'] == ['/']]
        self.assertEqual(len(root), 1)
        self.assertIsNone(fd.redirect_home_location(root[0]))
        got = {c['name']: c['args'] for c in root[0]['block'] if c['name'] != 'add_header'}
        self.assertEqual(got, {'absolute_redirect': ['off'], 'return': ['301', '/']})
        self.assertIn('Cache-Control "no-cache" always', new.decode().split('location / {')[1])

    def test_one_server_block_with_the_locations_in_order(self):
        new, _ = fd.render_quillfront(BASELINE, TEMPLATE, CSP)
        tree = fd.nginx_tree(new.decode())
        self.assertEqual([d['name'] for d in tree], ['server'])
        self.assertEqual([' '.join(c['args']) for c in tree[0]['block'] if c['name'] == 'location'], fd.WANT_LOCATIONS)
        names, socks = fd.quillfront_sockets(new)
        self.assertEqual(names, ['quillmd.com', 'www.quillmd.com'])
        self.assertEqual(socks, ['0.0.0.0:443', '[::]:443'])

    def test_every_location_carries_the_full_header_set(self):
        new, _ = fd.render_quillfront(BASELINE, TEMPLATE, CSP)
        text = new.decode()
        self.assertEqual(text.count('add_header Content-Security-Policy "%s" always;' % CSP), 6)   # "location /" too
        for name in fd.HEADER_CASE.values():
            self.assertEqual(text.count('add_header %s ' % name), 6, name)
        def names(tree):
            for d in tree:
                yield d['name']
                if d['block'] is not None:
                    yield from names(d['block'])
        self.assertNotIn('include', list(names(fd.nginx_tree(text))))   # no snippet: the act's own paths are two

    def test_anchor_twice_refused(self):
        doubled = BASELINE.replace(b'    server_name pro.quillmd.com;\n',
                                   b'    server_name pro.quillmd.com;\n' + fd.ANCHOR + b'    }\n', 1)
        with self.assertRaisesRegex(ValueError, 'anchor'):
            fd.render_quillfront(doubled, TEMPLATE, CSP)

    def test_anchor_missing_refused(self):
        with self.assertRaisesRegex(ValueError, 'anchor'):
            fd.render_quillfront(BASELINE.replace(b'client_max_body_size 200m;', b'client_max_body_size 100m;', 1), TEMPLATE, CSP)

    def test_target_block_missing_or_doubled_refused(self):
        with self.assertRaisesRegex(ValueError, '0 server blocks'):
            fd.render_quillfront(BASELINE.replace(b'    server_name quillmd.com www.quillmd.com;\n', b'    server_name x.example;\n', 1), TEMPLATE, CSP)
        with self.assertRaisesRegex(ValueError, '2 server blocks'):
            fd.render_quillfront(BASELINE + b'server {\n    listen 443 ssl;\n    server_name quillmd.com www.quillmd.com;\n}\n', TEMPLATE, CSP)

    def test_template_refusals(self):
        with self.assertRaisesRegex(ValueError, 'no @@HEADERS@@'):
            fd.render_quillfront(BASELINE, TEMPLATE.replace(b'@@HEADERS@@', b'# none'), CSP)
        with self.assertRaisesRegex(ValueError, 'location blocks only'):
            fd.render_quillfront(BASELINE, b'    add_header X-Bad "1";\n    location = /x {\n        @@HEADERS@@\n    }\n', CSP)
        with self.assertRaisesRegex(ValueError, 'closing brace and one newline'):
            fd.render_quillfront(BASELINE, TEMPLATE.rstrip(b'\n') + b'\n\n', CSP)
        with self.assertRaisesRegex(ValueError, 'closing brace and one newline'):
            fd.render_quillfront(BASELINE, TEMPLATE.rstrip(b'\n'), CSP)

    def test_a_template_that_proxies_or_reads_the_vhosts_map_is_refused(self):
        js = b'    location = /site.js {\n'
        self.assertEqual(TEMPLATE.count(js), 1)
        with self.assertRaisesRegex(ValueError, 'proxies'):
            fd.render_quillfront(BASELINE, TEMPLATE.replace(js, js + b'        proxy_pass https://127.0.0.1:8443;\n'), CSP)
        with self.assertRaisesRegex(ValueError, 'a map of the quillmd vhost'):
            fd.render_quillfront(BASELINE, TEMPLATE.replace(js, js + b'        add_header X-Up $connection_upgrade_qmd;\n'), CSP)
        with self.assertRaisesRegex(ValueError, 'a map of the quillmd vhost'):
            fd.render_quillfront(BASELINE, TEMPLATE.replace(js, js + b'        add_header X-Up "${connection_upgrade_qmd}";\n'), CSP)
        with self.assertRaisesRegex(ValueError, 'includes another file'):
            fd.render_quillfront(BASELINE, TEMPLATE.replace(js, js + b'        include /etc/nginx/snippets/x.conf;\n'), CSP)

    def test_a_location_root_that_is_not_the_301_is_refused(self):
        r301 = b'        return 301 /;\n'
        off = b'        absolute_redirect off;\n'
        self.assertEqual(TEMPLATE.count(r301), 1)
        self.assertEqual(TEMPLATE.count(off), 1)
        for bad, why in ((TEMPLATE.replace(r301, b'        return 302 /;\n'), 'return 301 /'),
                         (TEMPLATE.replace(r301, b'        return 301 https://quillmd.com/;\n'), 'return 301 /'),
                         (TEMPLATE.replace(r301, r301 + r301), 'return 301 /'),
                         (TEMPLATE.replace(off, b''), 'absolute_redirect off'),
                         (TEMPLATE.replace(r301, r301 + b'        root /var/www;\n'), 'other directives')):
            with self.assertRaisesRegex(ValueError, why):
                fd.render_quillfront(BASELINE, bad, CSP)

    def test_anything_else_after_the_anchor_is_refused(self):
        # a directive the quillmd block gains after its upload limit would be dropped with the proxy: refused
        end = b'        proxy_read_timeout    300s;\n    }\n}\n'
        self.assertEqual(BASELINE.count(end), 1)
        for extra in (b'    location /api/ {\n        return 404;\n    }\n', b'    add_header X-Later "1" always;\n'):
            with self.assertRaisesRegex(ValueError, 'not exactly'):
                fd.render_quillfront(BASELINE.replace(end, end[:-2] + extra + b'}\n'), TEMPLATE, CSP)

    def test_declared_warnings(self):
        self.assertEqual(fd.expected_nginx_t_additions(QUILLFRONT), [
            '[warn] conflicting server name "quillmd.com" on 0.0.0.0:443, ignored',
            '[warn] conflicting server name "quillmd.com" on [::]:443, ignored',
            '[warn] conflicting server name "www.quillmd.com" on 0.0.0.0:443, ignored',
            '[warn] conflicting server name "www.quillmd.com" on [::]:443, ignored'])


class NginxT(unittest.TestCase):
    PRE = ('2026/11/29 05:47:31 [warn] 91#91: protocol options redefined for 0.0.0.0:443 in /etc/nginx/sites-enabled/quillmd:83\n'
           'nginx: [warn] protocol options redefined for 0.0.0.0:443 in /etc/nginx/sites-enabled/quillmd:83\n'
           'nginx: [warn] protocol options redefined for 0.0.0.0:443 in /etc/nginx/sites-enabled/voice.kasitcorp.com:28\n'
           'nginx: the configuration file /etc/nginx/nginx.conf syntax is ok\nnginx: configuration file /etc/nginx/nginx.conf test is successful\nNGINX-T-RC=0\n')
    CONFL = ''.join('nginx: [warn] conflicting server name "%s" on %s, ignored\n' % (n, s)
                    for n in ('quillmd.com', 'www.quillmd.com') for s in ('0.0.0.0:443', '[::]:443'))

    def after(self, extra=''):
        moved = self.PRE.replace('sites-enabled/quillmd:83', 'sites-enabled/quillfront:27')
        return moved.replace('NGINX-T-RC=0', '') + self.CONFL + extra + 'NGINX-T-RC=0\n'

    def delta(self, after):
        return fd.nginx_t_delta(self.PRE, after, fd.expected_nginx_t_additions(QUILLFRONT))

    def test_line_numbers_and_pids_do_not_count(self):
        b = 'x [warn] 91#91: protocol options redefined for 0.0.0.0:443 in /etc/nginx/sites-enabled/quillmd:83\n'
        self.assertEqual(fd.nginx_t_lines(b), fd.nginx_t_lines(b.replace('91#91', '556#556').replace(':83', ':129')))

    def test_the_measured_change_is_accepted(self):
        # measured on the live set: the 4 conflicts added; the quillmd vhost's protocol-options line now names quillfront
        self.assertEqual(self.delta(self.after()), ([], [], []))

    def test_a_second_protocol_line_is_caught(self):
        extra = 'nginx: [warn] protocol options redefined for 0.0.0.0:443 in /etc/nginx/sites-enabled/quillmd:83\n'
        unexpected, missing, removed = self.delta(self.after(extra))
        self.assertEqual(len(unexpected), 1)

    def test_a_new_warning_a_missing_conflict_and_a_removed_line_are_caught(self):
        self.assertTrue(self.delta(self.after('nginx: [warn] a warning nobody declared\n'))[0])
        self.assertTrue(self.delta(self.after().replace('"www.quillmd.com" on [::]:443', '"x" on [::]:443'))[1])
        self.assertTrue(self.delta(self.after().replace('voice.kasitcorp.com:28', 'other:28'))[2])

    def test_rollback_compares_as_the_same(self):
        self.assertEqual(fd.nginx_t_delta(self.PRE, self.PRE, []), ([], [], []))
        self.assertTrue(fd.nginx_t_delta(self.PRE, self.after(), [])[0])


class Routes(unittest.TestCase):
    def conf_dir(self, extra=None, drop=()):
        d = tempfile.mkdtemp(prefix='routes-', dir=SCRATCH)
        for name in os.listdir(os.path.join(HERE, 'fixtures', 'sites')):
            if name not in drop:
                shutil.copy(os.path.join(HERE, 'fixtures', 'sites', name), d)
        shutil.copy(os.path.join(DEPLOY, 'nginx', 'quillmd.baseline'), os.path.join(d, 'quillmd'))
        for name, text in (extra or {}).items():
            wr(os.path.join(d, name), text)
        return d

    def test_exactly_the_two_names_on_both_sockets(self):
        moved, dmoved, rb, ra = fd.route_delta(self.conf_dir(), os.path.join(HERE, 'fixtures', 'conf.d'), QUILLFRONT)
        self.assertEqual(sorted((m[0], m[1]) for m in moved), sorted((s, n) for n in fd.TARGET_NAMES for s in ('0.0.0.0:443', '[::]:443')))
        self.assertTrue(all(m[2] == 'quillmd#1' and m[3] == 'quillfront#0' for m in moved))
        self.assertEqual(dmoved, [])
        self.assertEqual(quiet(fd.cmd_route_check, args(repo=SRC_ROOT, conf_dir=self.conf_dir(), confd_dir=None))[0], 0)

    def test_a_late_name_wins_nothing(self):
        moved, dmoved, _, _ = fd.route_delta(self.conf_dir(), None, QUILLFRONT, qf_name='zz-quillfront')
        self.assertEqual(moved, [])

    def test_no_earlier_ipv6_server_makes_quillfront_a_default(self):
        # without the co-tenant that is first on [::]:443 (leathererp on the host), quillfront would become its
        # default server: route-check refuses
        d = self.conf_dir(drop=('ipv6-cotenant-test',))
        moved, dmoved, _, _ = fd.route_delta(d, None, QUILLFRONT)
        self.assertTrue(any(x[0] == '[::]:443' for x in dmoved), dmoved)
        self.assertEqual(quiet(fd.cmd_route_check, args(repo=SRC_ROOT, conf_dir=d, confd_dir=None))[0], 1)

    def test_a_default_server_flag_is_honoured(self):
        socks, _ = fd.routes_of([('a', 'server { listen 443 ssl; server_name a; }'),
                                 ('b', 'server { listen 443 ssl default_server; server_name b; }')])
        self.assertEqual(socks['0.0.0.0:443']['default'], 'b#0')


ETC_T = '2026-11-29 07:00:00.000000000 +0000'


def etc_text(entries, named=(), done=True, mode='sha', dump='0', when=ETC_T):
    lines = ['ETC-STATE v1 %s' % mode]
    for t, path, sha, link in entries:
        size = '4096' if t == 'D' else '10'
        lines.append('E %s %s 0 0 %s %s %s %s %s' % (t, '755' if t == 'D' else ('777' if t == 'L' else '644'), size, sha, when, when, path))
        if t == 'L':
            lines.append('E-LINK %s -> %s' % (path, link))
    if mode == 'sha':
        lines.append('NGINX-T-DUMP-RC=%s' % dump)
    for kind, path in named:
        lines.append('N %s %s' % (kind, path))
        lines.append('S L F 10 %s %s %s' % (when, when, path))
        lines.append('S l F 10 %s %s %s' % (when, when, path))
    if done:
        lines.append('ETC-STATE-DONE')
    return '\n'.join(lines) + '\n'


class Etc(unittest.TestCase):
    BASE = [('D', '/etc/nginx', '-', None), ('F', '/etc/nginx/nginx.conf', 'a' * 64, None),
            ('F', '/etc/nginx/sites-available/quillmd', 'b' * 64, None),
            ('L', '/etc/nginx/sites-enabled/quillmd', '-', '../sites-available/quillmd')]
    NAMED = [('conf', '/etc/nginx/nginx.conf'), ('ssl_certificate', '/etc/letsencrypt/live/quillmd.com/fullchain.pem')]

    def run_cmp(self, pre, now, act):
        d = tempfile.mkdtemp(prefix='etc-', dir=SCRATCH)
        wr(os.path.join(d, 'pre'), pre)
        wr(os.path.join(d, 'now'), now)
        return quiet(fd.cmd_etc_compare, args(pre=os.path.join(d, 'pre'), now=os.path.join(d, 'now'), repo=SRC_ROOT, act=act))

    def with_qf(self, sha=None, link=fd.QF_LINK_TARGET):
        return self.BASE + [('F', fd.QF_FILE, sha or hashlib.sha256(QUILLFRONT).hexdigest(), None), ('L', fd.QF_LINK, '-', link)]

    def test_equal_and_the_act_present(self):
        pre = etc_text(self.BASE, self.NAMED)
        self.assertEqual(self.run_cmp(pre, pre, 'absent')[0], 0)
        now = etc_text(self.with_qf(), self.NAMED + [('conf', fd.QF_LINK)])
        self.assertEqual(self.run_cmp(pre, now, 'present')[0], 0, self.run_cmp(pre, now, 'present')[1])

    def test_differences_are_caught(self):
        pre = etc_text(self.BASE, self.NAMED)
        changed = etc_text([e if e[1] != '/etc/nginx/sites-available/quillmd' else (e[0], e[1], 'c' * 64, None) for e in self.BASE], self.NAMED)
        self.assertEqual(self.run_cmp(pre, changed, 'absent')[0], 1)
        extra = etc_text(self.BASE + [('F', '/etc/nginx/conf.d/new.conf', 'd' * 64, None)], self.NAMED)
        self.assertEqual(self.run_cmp(pre, extra, 'absent')[0], 1)
        renewed = etc_text(self.BASE, self.NAMED).replace('S L F 10 %s %s /etc/letsencrypt' % (ETC_T, ETC_T),
                                                          'S L F 11 %s %s /etc/letsencrypt' % (ETC_T, ETC_T))
        self.assertEqual(self.run_cmp(pre, renewed, 'absent')[0], 1)

    def test_the_act_paths_must_be_exactly_ours(self):
        pre = etc_text(self.BASE, self.NAMED)
        wrong_link = etc_text(self.with_qf(link='/elsewhere'), self.NAMED + [('conf', fd.QF_LINK)])
        self.assertEqual(self.run_cmp(pre, wrong_link, 'present')[0], 1)
        wrong_file = etc_text(self.with_qf(sha='e' * 64), self.NAMED + [('conf', fd.QF_LINK)])
        self.assertEqual(self.run_cmp(pre, wrong_file, 'present')[0], 1)
        self.assertEqual(self.run_cmp(pre, etc_text(self.with_qf(), self.NAMED), 'absent')[0], 1)

    def test_an_incomplete_listing_cannot_be_judged(self):
        pre = etc_text(self.BASE, self.NAMED)
        self.assertEqual(self.run_cmp(pre, etc_text(self.BASE, self.NAMED, done=False), 'absent')[0], 2)
        self.assertEqual(self.run_cmp(pre, etc_text(self.BASE, self.NAMED, dump='1'), 'absent')[0], 2)


class Freshness(unittest.TestCase):
    def workers_at(self, ns):
        """A workers listing whose oldest running worker started at ns (since the epoch)."""
        tck = os.sysconf('SC_CLK_TCK')
        boot = time.time_ns() - fd.read_uptime_ns()
        ticks = (ns - boot) * tck // 10 ** 9
        return 'MASTER 1\nWORKER 7 running %d\nWORKER 8 running %d\nWORKERS-DONE rc=0\n' % (ticks + 5, ticks)

    def stamp(self, ns):
        t = time.gmtime(ns // 10 ** 9)
        return time.strftime('%Y-%m-%d %H:%M:%S', t) + '.%09d +0000' % (ns % 10 ** 9)

    def check(self, workers_ns, file_ns, named=()):
        d = tempfile.mkdtemp(prefix='fresh-', dir=SCRATCH)
        wr(os.path.join(d, 'w'), self.workers_at(workers_ns))
        wr(os.path.join(d, 'e'), etc_text(Etc.BASE, named, when=self.stamp(file_ns)))
        return quiet(fd.cmd_freshness, args(workers=os.path.join(d, 'w'), etc=os.path.join(d, 'e'), tolerance_ms=50))

    def test_older_files_pass_and_newer_ones_refuse(self):
        w = time.time_ns() - 60 * 10 ** 9
        self.assertEqual(self.check(w, w - 2 * 10 ** 9)[0], 0)
        rc, outp = self.check(w, w + 2 * 10 ** 9)
        self.assertEqual(rc, 1)
        self.assertIn('after the running workers started', outp)

    def test_a_renewed_certificate_refuses(self):
        w = time.time_ns() - 60 * 10 ** 9
        self.assertEqual(self.check(w, w + 10 ** 9, named=Etc.NAMED)[0], 1)

    def test_sub_second_precision(self):
        # the live case: CPT's write 0.33 s before the workers started must pass; btime (whole seconds) would refuse it
        w = time.time_ns() - 60 * 10 ** 9
        self.assertEqual(self.check(w, w - 330 * 10 ** 6)[0], 0)
        self.assertEqual(self.check(w, w + 330 * 10 ** 6)[0], 1)

    def test_ts_parsing(self):
        self.assertEqual(fd.ts_ns('1970-01-01 00:00:01.500000000 +0000'), 1500000000)
        self.assertEqual(fd.ts_ns('1970-01-01 01:00:01.5 +0100'), 1500000000)


class CptPin(unittest.TestCase):
    def test_pins_read_exactly_once(self):
        r = make_repo()
        self.assertEqual(fd.cpt_pins(r)['QUILLMD_VHOST_AFTER'], BASELINE_SHA)
        with open(os.path.join(r, 'cpt-studio', 'ops', 'install.py'), 'a') as f:
            f.write("QUILLMD_VHOST_AFTER = '%s'\n" % ('f' * 64))
        with self.assertRaisesRegex(ValueError, '2 time'):
            fd.cpt_pins(r)

    def test_the_live_installer_pins_the_baseline(self):
        p = os.path.join(SRC_ROOT, 'cpt-studio', 'ops', 'install.py')
        if not os.path.isfile(p):
            self.skipTest('no cpt-studio/ops/install.py under %s' % SRC_ROOT)
        self.assertEqual(fd.cpt_pins(SRC_ROOT)['QUILLMD_VHOST_AFTER'], BASELINE_SHA)

    def test_manifest_refuses_a_baseline_cpt_does_not_pin(self):
        r = make_repo(after_pin='0' * 64)
        with self.assertRaisesRegex(ValueError, 'QUILLMD_VHOST_AFTER'):
            fd.build_manifest(r)


class Site(unittest.TestCase):
    def test_good_site_passes(self):
        r = make_repo()
        self.assertEqual(quiet(fd.check_site, r)[0][0], [])

    def test_remote_stylesheet_refused(self):
        r = make_repo(index_html='<!DOCTYPE html><meta charset="utf-8"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter">')
        self.assertTrue(any('another origin' in p for p in quiet(fd.check_site, r)[0][0]))

    def test_inline_handler_refused(self):
        r = make_repo(index_html='<!DOCTYPE html><meta charset="utf-8"><button onclick="x()">x</button>')
        self.assertTrue(any('event handler' in p for p in quiet(fd.check_site, r)[0][0]))

    def test_unserved_top_level_file_refused(self):
        r = make_repo(extra={'logo.png': b'\x89PNG'})
        self.assertTrue(any('never be served' in p for p in quiet(fd.check_site, r)[0][0]))

    def test_a_changed_inline_script_makes_quillfront_stale(self):
        r = make_repo()
        with open(os.path.join(r, 'front', 'quillmd', 'site', 'index.html'), 'a') as f:
            f.write('<script>var changed = 2;</script>\n')
        problems = quiet(fd.check_site, r)[0][0]
        self.assertTrue(any('stale' in x for x in problems), problems)

    def test_eval_refused(self):
        r = make_repo(extra={'site.js': b'eval("1");\n'})
        self.assertTrue(any('eval(' in p for p in quiet(fd.check_site, r)[0][0]))

    def test_csp_hash_of_a_known_script(self):
        want = "'sha256-%s'" % base64.b64encode(hashlib.sha256(b'alert(1)').digest()).decode()
        self.assertEqual(fd.inline_script_hashes('<p><script>alert(1)</script>'), [want])
        self.assertEqual(fd.inline_script_hashes('<script>\r\nx\r\n</script>'), fd.inline_script_hashes('<script>\nx\n</script>'))


class Manifest(unittest.TestCase):
    def test_roundtrip_and_changed_bytes(self):
        r = make_repo()
        decl = os.path.join(r, 'decl.md')
        with open(decl, 'w') as f:
            f.write('# x\n%s\n```text\n{{MANIFEST}}\n```\n%s\n' % (fd.MANIFEST_BEGIN, fd.MANIFEST_END))
        a = args(repo=r, declaration=decl, write_declaration=None)
        self.assertEqual(quiet(fd.cmd_check_decl, a)[0], 1)                 # the placeholder is refused
        a.write_declaration = decl
        self.assertEqual(quiet(fd.cmd_manifest, a)[0], 0)
        self.assertEqual(quiet(fd.cmd_check_decl, a)[0], 0)
        text = rd(decl)
        self.assertIn('quillmd-vhost   sha256=' + BASELINE_SHA, text)
        self.assertIn('quillfront-link /etc/nginx/sites-enabled/quillfront -> /etc/nginx/sites-available/quillfront', text)
        self.assertEqual(text.count('nginx-t-adds'), 4)
        for rel_path, tail in (('front/quillmd/site/site.css', b'/* one more byte */\n'),
                               ('front/quillmd/deploy/steps.sh', b'# changed\n'),
                               ('front/quillmd/deploy/root/reload.sh', b'# changed\n')):
            p = os.path.join(r, *rel_path.split('/'))
            with open(p, 'rb') as f:
                old = f.read()
            with open(p, 'ab') as f:
                f.write(tail)
            rc, outp = quiet(fd.cmd_check_decl, a)
            self.assertEqual(rc, 1, rel_path)
            with open(p, 'wb') as f:
                f.write(old)
        self.assertEqual(quiet(fd.cmd_check_decl, a)[0], 0)


class Listing(unittest.TestCase):
    def listing(self, r, tweak=None):
        lines = ['ROOT 755 0 0', 'D 755 0 0 - fonts']
        for rel_path, p in fd.site_files(r):
            lines.append('F 644 0 0 %s %s' % (fd.sha256(rd(p, 'rb')), rel_path))
        if tweak:
            lines = tweak(lines)
        path = os.path.join(r, 'listing.txt')
        with open(path, 'w') as f:
            f.write('\n'.join(sorted(lines)) + '\n')
        return path

    def test_good_and_every_kind_of_bad(self):
        r = make_repo()
        run = lambda p: quiet(fd.cmd_verify_listing, args(repo=r, listing=p, root_line=True))[0]
        self.assertEqual(run(self.listing(r)), 0)
        cases = {
            'mode': lambda L: [l.replace('F 644', 'F 664', 1) if 'site.css' in l else l for l in L],
            'owner': lambda L: [l.replace('F 644 0 0', 'F 644 1000 0') if 'site.js' in l else l for l in L],
            'sha': lambda L: [re.sub(r' [0-9a-f]{64} ', ' ' + 'f' * 64 + ' ', l) if l.endswith(' index.html') else l for l in L],
            'extra': lambda L: L + ['F 644 0 0 %s extra.txt' % ('0' * 64)],
            'missing': lambda L: [l for l in L if not l.endswith(' site.js')],
            'symlink': lambda L: L + ['L - - - - link'],
            'rootmode': lambda L: [l.replace('ROOT 755', 'ROOT 777') for l in L],
        }
        for name, tweak in cases.items():
            self.assertEqual(run(self.listing(r, tweak)), 1, name)


class CptReader(unittest.TestCase):
    """CPT Studio's installer parses every enabled vhost with its own reader (its preflight's routing snapshot):
    run that reader, taken from cpt-studio/ops/install.py, on quillfront."""
    def reader(self):
        import ast
        p = os.path.join(SRC_ROOT, 'cpt-studio', 'ops', 'install.py')
        if not os.path.isfile(p):
            self.skipTest('no cpt-studio/ops/install.py under %s' % SRC_ROOT)
        tree = ast.parse(rd(p))
        ns = {'re': re}
        for node in tree.body:
            if isinstance(node, ast.Assign) and any(getattr(t, 'id', '') == 'UNMATCHED_HOST' for t in node.targets):
                exec(compile(ast.Module([node], []), p, 'exec'), ns)
            if isinstance(node, ast.FunctionDef) and node.name in ('nginx_tokens', 'parse_server_blocks', 'parse_listen',
                                                                    'names_host_on', 'routing_targets'):
                exec(compile(ast.Module([node], []), p, 'exec'), ns)
        return ns

    def test_cpt_reads_quillfront_as_one_block_for_the_two_names(self):
        ns = self.reader()
        qf = QUILLFRONT.decode()
        blocks = ns['parse_server_blocks'](qf)
        self.assertEqual([b['server_names'] for b in blocks], [['quillmd.com', 'www.quillmd.com']])
        self.assertFalse(ns['names_host_on'](qf, 'admin.quillmd.com'))
        enabled = [rd(os.path.join(HERE, 'fixtures', 'sites', n)) for n in sorted(os.listdir(os.path.join(HERE, 'fixtures', 'sites')))]
        enabled.append(BASELINE.decode())
        self.assertEqual(sorted(ns['routing_targets'](enabled)), sorted(ns['routing_targets'](enabled + [qf])))


class RedirectCheck(unittest.TestCase):
    """POST's check of an old site's path after D467 (frontdeploy.check_redirect_home), on made-up answers."""
    def checks(self):
        c = fd.Checks(time.monotonic() + 60)
        c.sec = fd.SEC_FIXED + [('content-security-policy', CSP)]
        return c

    def resp(self, status=301, location='/', via=None, cache='no-cache', drop=None, twice=None):
        h = [[n, v] for n, v in fd.SEC_FIXED + [('content-security-policy', CSP)] if n != drop]
        if location is not None:
            h.append(['location', location])
        if cache is not None:
            h.append(['cache-control', cache])
        if via:
            h.append(['via', via])
        if twice:
            h.append([twice, dict(h)[twice]])
        return {'url': 'https://quillmd.com/privacy', 'status': status, 'headers': h}

    def ok(self, r, host='quillmd.com'):
        return quiet(fd.check_redirect_home, self.checks(), 'x', r, host)[0]

    def test_the_301_to_the_page_passes(self):
        self.assertTrue(self.ok(self.resp()))
        self.assertTrue(self.ok(self.resp(location='https://quillmd.com/')))
        self.assertTrue(self.ok(self.resp(location='https://www.quillmd.com/'), 'www.quillmd.com'))

    def test_anything_else_fails(self):
        for r in (self.resp(location='https://www.quillmd.com/'),     # another host's "/"
                  self.resp(location='/privacy'), self.resp(location='//quillmd.com/'), self.resp(location=None),
                  self.resp(status=200), self.resp(status=302), self.resp(status=308),
                  self.resp(via='1.1 Caddy'), self.resp(cache=None), self.resp(cache='max-age=3600'),
                  self.resp(drop='content-security-policy'), self.resp(drop='strict-transport-security'),
                  self.resp(twice='location'), self.resp(twice='x-frame-options')):
            self.assertFalse(self.ok(r), r)


class Budget(unittest.TestCase):
    def test_the_declaration_names_the_budget(self):
        out = subprocess.run(['bash', os.path.join(DEPLOY, 'act.sh'), '--budget'], capture_output=True, text=True, timeout=60).stdout
        m = re.search(r'^RULED_ACT_MAX_SECS=(\d+)$', out, re.M)
        self.assertTrue(m, out)
        decl = os.path.join(SRC_ROOT, 'docs', 'foundation', 'mutations', '20261129-quillmd-front-page.md')
        if not os.path.isfile(decl):
            self.skipTest('no declaration under %s' % SRC_ROOT)
        text = rd(decl)
        named = set(re.findall(r'RULED_ACT_MAX_SECS=(\d+)', text))
        self.assertEqual(named, {m.group(1)}, 'the declaration names %s; act.sh --budget derives %s' % (named, m.group(1)))

    def test_the_budget_is_the_sum_of_the_step_bounds(self):
        out = subprocess.run(['bash', '-c', '. "$1"; echo "$(budget_need) $(budget_need_c) $(phase_worst rollback) $(step_worst root-reload)"',
                              'x', os.path.join(DEPLOY, 'steps.sh')], capture_output=True, text=True, timeout=60).stdout.split()
        need, need_c, rb, reload = map(int, out)
        self.assertEqual(reload, 10 + 5 + 45 + 5 + (12 + 8 + 5 + 5 + 2 + 1))
        self.assertGreater(need, need_c)
        self.assertGreater(need_c, rb)


# ---------------------------------------------------------------------------
# The update act (act-update.sh): its manifest, the release listings, /etc/nginx unchanged, its probe's pieces
# ---------------------------------------------------------------------------
UPDATE_DECL = os.path.join(SRC_ROOT, 'docs', 'foundation', 'mutations', '20261129-quillmd-front-page-update-1.md')


def manifest_row(lines, kind):
    return [l for l in lines if l.split(' ', 1)[0] == kind]


class UpdateManifest(unittest.TestCase):
    def decl(self, r):
        d = os.path.join(r, 'decl-update.md')
        wr(d, '# x\n%s\n```text\n{{MANIFEST}}\n```\n%s\n' % (fd.MANIFEST_BEGIN, fd.MANIFEST_END))
        return d

    def test_roundtrip_the_release_named_by_its_content_and_the_kinds_kept_apart(self):
        r = make_repo()
        d = self.decl(r)
        a = args(repo=r, declaration=d, write_declaration=d, kind='update')
        self.assertEqual(quiet(fd.cmd_check_decl, a)[0], 1)                 # the placeholder is refused
        self.assertEqual(quiet(fd.cmd_manifest, a)[0], 0)
        self.assertEqual(quiet(fd.cmd_check_decl, a)[0], 0)
        lines = fd.build_update_manifest(r)
        self.assertEqual(lines[0], fd.UPDATE_MANIFEST_HEAD)
        tree = manifest_row(lines, 'site-tree')[0].split('sha256=')[1]
        self.assertEqual(len(manifest_row(lines, 'release')), 1)
        self.assertIn(' %s/releases/%s ' % (fd.WEB_BASE, tree[:12]), manifest_row(lines, 'release')[0] + ' ')
        self.assertEqual(manifest_row(lines, 'quillfront')[0].split()[1], 'sha256=' + hashlib.sha256(rd(os.path.join(r, *fd.QUILLFRONT_REL.split('/')), 'rb')).hexdigest())
        self.assertEqual(manifest_row(lines, 'quillmd-vhost')[0].split()[1], 'sha256=' + BASELINE_SHA)
        progs = [l.split()[-1] for l in manifest_row(lines, 'program')]
        for p in ('front/quillmd/deploy/act-update.sh', 'front/quillmd/deploy/steps.sh', 'front/quillmd/deploy/frontdeploy.py',
                  'front/quillmd/deploy/root/stage-update.sh', 'front/quillmd/deploy/root/swap-from.sh', 'front/quillmd/deploy/root/list.sh',
                  'scripts/check-cotenants.sh'):
            self.assertIn(p, progs)
        self.assertNotIn('nginx-t-adds', [l.split(' ', 1)[0] for l in lines])   # no nginx change, no warnings to accept
        rc, outp = quiet(fd.cmd_check_decl, args(repo=r, declaration=d, kind='first'))
        self.assertEqual(rc, 1)
        self.assertIn('not a manifest of the kind', outp)
        for rel_path in ('front/quillmd/site/site.js', 'front/quillmd/deploy/act-update.sh', 'front/quillmd/deploy/root/swap-from.sh',
                         'front/quillmd/deploy/root/stage-update.sh', 'front/quillmd/deploy/nginx/quillfront-locations.in',
                         'scripts/check-cotenants.sh'):
            p = os.path.join(r, *rel_path.split('/'))
            old = rd(p, 'rb')
            wr(p, old + b'# changed\n', 'wb')
            self.assertEqual(quiet(fd.cmd_check_decl, a)[0], 1, rel_path)
            wr(p, old, 'wb')
        self.assertEqual(quiet(fd.cmd_check_decl, a)[0], 0)

    def test_a_changed_site_byte_moves_the_release_name(self):
        r = make_repo()
        before = manifest_row(fd.build_update_manifest(r), 'release')[0]
        with open(os.path.join(r, 'front', 'quillmd', 'site', 'site.css'), 'a') as f:
            f.write('/* one more byte */\n')
        after = manifest_row(fd.build_update_manifest(r), 'release')[0]
        self.assertNotEqual(before, after)

    def test_a_changed_inline_script_cannot_ship_as_an_update(self):
        # the CSP moves: check-site refuses the stale quillfront, and once quillfront is re-rendered for the new CSP its
        # manifest row is no longer the installed file's, which the act's PRE then refuses (e2e-update.sh, drift)
        r = make_repo()
        qf_path = os.path.join(r, *fd.QUILLFRONT_REL.split('/'))
        installed = hashlib.sha256(rd(qf_path, 'rb')).hexdigest()
        with open(os.path.join(r, 'front', 'quillmd', 'site', 'index.html'), 'a') as f:
            f.write('<script>var changed = 2;</script>\n')
        with self.assertRaisesRegex(ValueError, 'check-site fails'):
            fd.build_update_manifest(r)
        _, _, hashes, _ = fd.scan_site(r)
        wr(qf_path, fd.render_quillfront(BASELINE, TEMPLATE, fd.csp_for(hashes))[0], 'wb')
        row = manifest_row(fd.build_update_manifest(r), 'quillfront')[0]
        self.assertNotIn(installed, row)

    def test_the_staged_update_declaration_is_this_tree(self):
        if not os.path.isfile(UPDATE_DECL):
            self.skipTest('no update declaration under %s' % SRC_ROOT)
        self.assertEqual(quiet(fd.cmd_check_decl, args(repo=SRC_ROOT, declaration=UPDATE_DECL, kind='update'))[0], 0)


# the line act-update.sh's PRE reads (its sed pattern, as a regex): the release current must link to, by name and site-tree
PREVIOUS_RE = re.compile(r'^<!-- quillmd-front-previous: releases/([0-9a-f]{12}) site-tree=([0-9a-f]{64}) -->$', re.M)
FIRST_DECL = os.path.join(SRC_ROOT, 'docs', 'foundation', 'mutations', '20261129-quillmd-front-page.md')


class UpdatePrevious(unittest.TestCase):
    """update-1 names the release the live host serves (the first act's), and PRE refuses any other: its Baseline line."""
    def previous(self):
        if not os.path.isfile(UPDATE_DECL) or not os.path.isfile(FIRST_DECL):
            self.skipTest('no declarations under %s' % SRC_ROOT)
        found = PREVIOUS_RE.findall(rd(UPDATE_DECL))
        self.assertEqual(len(found), 1, 'the previous-release line, exactly once at column 0: %r' % (found,))
        self.assertEqual(rd(UPDATE_DECL).count('quillmd-front-previous:'), 1)
        return found[0]

    def test_update_1_names_the_first_acts_bytes_once(self):
        name, tree = self.previous()
        first_tree = manifest_row(fd.declared_manifest(rd(FIRST_DECL)), 'site-tree')
        self.assertEqual(len(first_tree), 1)
        self.assertEqual(first_tree[0].split('sha256=')[1], tree, 'the previous release is the first act\'s bytes')

    def test_the_previous_name_is_the_commit_the_first_act_ran_from(self):
        # act.sh names its release after the commit it runs from (the first 12 hex digits of HEAD): where this checkout
        # has that commit (read-only git: rev-parse, ls-tree, cat-file), its front/quillmd/site is the declared site-tree
        name, tree = self.previous()
        env = dict(os.environ, GIT_OPTIONAL_LOCKS='0')
        def git(*a, text=True):
            return subprocess.run(['git', '-C', SRC_ROOT] + list(a), capture_output=True, text=text, timeout=30, env=env).stdout
        try:
            commit = git('rev-parse', '--verify', '--quiet', name + '^{commit}').strip()
        except (OSError, subprocess.SubprocessError):
            commit = ''
        if len(commit) != 40:
            self.skipTest('the commit %s is not in the checkout at %s' % (name, SRC_ROOT))
        pairs = []
        for line in git('ls-tree', '-r', commit, '--', fd.SITE_REL + '/').splitlines():
            meta, path = line.split('\t', 1)
            pairs.append((path[len(fd.SITE_REL) + 1:], hashlib.sha256(git('cat-file', 'blob', meta.split()[2], text=False)).hexdigest()))
        self.assertEqual(len(pairs), 32)
        self.assertEqual(fd.site_tree_of(pairs), tree, 'releases/%s is commit %s\'s site' % (name, commit[:12]))


def release_text(files, root='ROOT 755 0 0', extra=(), done='LIST-DONE'):
    lines = [root, 'D 755 0 0 - fonts'] + ['F 644 0 0 %s %s' % (s, p) for p, s in sorted(files.items())] + list(extra)
    if done:
        lines.append(done)
    return '\n'.join(lines) + '\n'


class ReleaseListing(unittest.TestCase):
    def files(self, r):
        return {rp: fd.sha256(rd(p, 'rb')) for rp, p in fd.site_files(r)}

    def write(self, r, name, text):
        p = os.path.join(r, name)
        wr(p, text)
        return p

    def test_a_complete_release_and_its_tree_is_the_manifests(self):
        r = make_repo()
        files = self.files(r)
        rc, outp = quiet(fd.cmd_release_check, args(listing=self.write(r, 'l.txt', release_text(files))))
        self.assertEqual(rc, 0, outp)
        tree = manifest_row(fd.build_update_manifest(r), 'site-tree')[0].split('sha256=')[1]
        self.assertIn(tree, outp)
        # what act-update.sh's PRE reads from this line (its sed pattern) to compare with the declared previous release
        self.assertEqual(re.findall(r'; site-tree sha256 ([0-9a-f]{64})', outp), [tree])

    def test_every_kind_of_unusable_release_is_refused(self):
        r = make_repo()
        files = self.files(r)
        no_index = dict(files)
        del no_index['index.html']
        cases = {
            'incomplete': release_text(files, done=None),
            'failed': release_text(files, extra=['LIST-FAIL no-release /x']),
            'root mode': release_text(files, root='ROOT 777 0 0'),
            'file mode': release_text(files).replace('F 644 0 0', 'F 664 0 0', 1),
            'owner': release_text(files).replace('F 644 0 0', 'F 644 1000 0', 1),
            'directory mode': release_text(files).replace('D 755 0 0 - fonts', 'D 775 0 0 - fonts'),
            'symlink': release_text(files, extra=['L - - - - fonts/evil']),
            'no index.html': release_text(no_index),
        }
        for name, text in cases.items():
            self.assertEqual(quiet(fd.cmd_release_check, args(listing=self.write(r, 'bad.txt', text)))[0], 1, name)

    def test_same_listing(self):
        r = make_repo()
        files = self.files(r)
        a = self.write(r, 'a.txt', release_text(files) + 'CURRENT releases/aaaaaaaaaaaa\n')
        self.assertEqual(quiet(fd.cmd_same_listing, args(a=a, b=self.write(r, 'b.txt', release_text(files))))[0], 0)
        changed = dict(files, **{'site.js': 'f' * 64})
        extra = dict(files, **{'fonts/x.txt': '0' * 64})
        for name, text in (('sha', release_text(changed)), ('extra file', release_text(extra)),
                           ('mode', release_text(files).replace('F 644 0 0', 'F 600 0 0', 1)),
                           ('root', release_text(files, root='ROOT 700 0 0')), ('incomplete', release_text(files, done=None))):
            self.assertEqual(quiet(fd.cmd_same_listing, args(a=a, b=self.write(r, 'c.txt', text)))[0], 1, name)


class EtcSame(unittest.TestCase):
    NOSHA = [('D', '/etc/nginx', '-', None), ('F', '/etc/nginx/nginx.conf', '-', None),
             ('F', '/etc/nginx/sites-available/quillfront', '-', None),
             ('L', '/etc/nginx/sites-enabled/quillfront', '-', '/etc/nginx/sites-available/quillfront')]

    def run_same(self, pre, now):
        d = tempfile.mkdtemp(prefix='etcsame-', dir=SCRATCH)
        wr(os.path.join(d, 'pre'), pre)
        wr(os.path.join(d, 'now'), now)
        return quiet(fd.cmd_etc_same, args(pre=os.path.join(d, 'pre'), now=os.path.join(d, 'now')))

    def test_equal_passes_and_every_change_is_caught(self):
        pre = etc_text(self.NOSHA, mode='nosha')
        self.assertEqual(self.run_same(pre, pre)[0], 0)
        later = '2026-11-29 18:00:00.000000001 +0000'
        touched = pre.replace('%s %s /etc/nginx/nginx.conf' % (ETC_T, ETC_T), '%s %s /etc/nginx/nginx.conf' % (ETC_T, later))
        self.assertNotEqual(touched, pre)
        self.assertEqual(self.run_same(pre, touched)[0], 1)                                      # a ctime alone
        relinked = pre.replace('-> /etc/nginx/sites-available/quillfront', '-> /elsewhere')
        self.assertEqual(self.run_same(pre, relinked)[0], 1)
        grown = etc_text(self.NOSHA + [('F', '/etc/nginx/conf.d/new.conf', '-', None)], mode='nosha')
        self.assertEqual(self.run_same(pre, grown)[0], 1)
        resized = pre.replace('E F 644 0 0 10 - %s %s /etc/nginx/nginx.conf' % (ETC_T, ETC_T), 'E F 644 0 0 11 - %s %s /etc/nginx/nginx.conf' % (ETC_T, ETC_T))
        self.assertNotEqual(resized, pre)
        self.assertEqual(self.run_same(pre, resized)[0], 1)

    def test_an_incomplete_or_mixed_pair_cannot_be_judged(self):
        pre = etc_text(self.NOSHA, mode='nosha')
        self.assertEqual(self.run_same(pre, etc_text(self.NOSHA, mode='nosha', done=False))[0], 2)
        self.assertEqual(self.run_same(pre, etc_text(self.NOSHA, mode='sha'))[0], 2)
        self.assertEqual(self.run_same(pre, pre + 'E-UNREADABLE-DIR /etc/nginx/private\n')[0], 2)


class UpdateProbePieces(unittest.TestCase):
    """The update probe's checks on made-up answers: a served file, and the headers it compares with PRE's."""
    def checks(self):
        c = fd.Checks(time.monotonic() + 60)
        c.sec = fd.SEC_FIXED + [('content-security-policy', CSP)]
        return c

    def resp(self, status=200, sha='a' * 64, ctype='text/html; charset=utf-8', cache='no-cache', via=None, drop=None, twice=None, extra=()):
        h = [[n, v] for n, v in fd.SEC_FIXED + [('content-security-policy', CSP)] if n != drop]
        if ctype is not None:
            h.append(['content-type', ctype])
        if cache is not None:
            h.append(['cache-control', cache])
        if via:
            h.append(['via', via])
        if twice:
            h.append([twice, dict(h)[twice]])
        h.extend([list(x) for x in extra])
        return {'url': 'https://quillmd.com/', 'status': status, 'headers': h, 'body_sha256': sha, 'body_len': 10}

    def ok(self, r, rel_path='index.html', want='a' * 64):
        return quiet(fd.check_served, self.checks(), 'x', r, want, rel_path)[0]

    def test_a_served_file(self):
        self.assertTrue(self.ok(self.resp()))
        self.assertTrue(self.ok(self.resp(ctype='font/woff2', cache=fd.CACHE_YEAR), 'fonts/a.woff2'))
        for r in (self.resp(sha='b' * 64), self.resp(status=304), self.resp(status=404), self.resp(via='1.1 Caddy'),
                  self.resp(ctype='text/plain'), self.resp(cache=fd.CACHE_YEAR), self.resp(cache=None),
                  self.resp(drop='content-security-policy'), self.resp(twice='x-frame-options')):
            self.assertFalse(self.ok(r), r)
        self.assertFalse(self.ok(self.resp(cache='no-cache'), 'fonts/a.woff2'))

    def test_only_what_moves_with_content_is_left_out_of_the_comparison(self):
        moving = [('date', 'x'), ('etag', '"1"'), ('last-modified', 'y'), ('content-length', '5'), ('connection', 'close'), ('keep-alive', 't')]
        a = fd.norm_headers(self.resp(extra=moving))
        b = fd.norm_headers(self.resp(extra=[(k, v + '2') for k, v in moving]))
        self.assertEqual(a, b)
        self.assertIn('content-security-policy', a)
        cors = fd.norm_headers(self.resp(extra=[('access-control-allow-origin', '*')]))
        self.assertNotEqual(a, cors)
        self.assertIn('access-control-allow-origin', fd.header_diff(a, cors))
        other_csp = fd.norm_headers(self.resp(drop='content-security-policy', extra=[('content-security-policy', "default-src 'none'")]))
        self.assertIn('content-security-policy', fd.header_diff(a, other_csp))

    def test_the_rollback_is_back_only_when_every_file_of_the_previous_release_is(self):
        # rollback_verdict: 1 (MANUAL: the page is not confirmed back) unless every file of the previous release, "/"
        # included and "/" over IPv6 when probed, answered with its own bytes on both hosts; 3 when only another row differs
        want = {'index.html': 'a' * 64, 'site.js': 'b' * 64, 'site.css': 'c' * 64, 'fonts/t.woff2': 'd' * 64}
        v6 = '::1'
        def rows(bad=(), missing=(), others_bad=False):
            ids = ['https://%s%s' % (h, fd.served_path(p)) for p in want for h in fd.PAGE_HOSTS]
            ids += ['https://%s/ [%s]:443' % (h, v6) for h in fd.PAGE_HOSTS]
            out = [{'id': i, 'ok': i not in bad} for i in ids if i not in missing]
            out.append({'id': "every answer's headers as PRE recorded them", 'ok': not others_bad})
            out.append({'id': 'co-tenant https://pro.quillmd.com/', 'ok': True})
            return out
        self.assertEqual(fd.rollback_verdict(rows(others_bad=True), want, v6), 3)                   # back; the headers moved
        for bad in ('https://quillmd.com/site.js', 'https://www.quillmd.com/site.css', 'https://quillmd.com/fonts/t.woff2',
                    'https://www.quillmd.com/', 'https://quillmd.com/ [::1]:443'):
            self.assertEqual(fd.rollback_verdict(rows(bad=(bad,), others_bad=True), want, v6), 1, bad)
        self.assertEqual(fd.rollback_verdict(rows(missing=('https://www.quillmd.com/site.js',), others_bad=True), want, v6), 1)
        # without IPv6 rows (a test host without ACT_TEST_ADDR6) the IPv4 answers decide
        no6 = [r for r in rows(others_bad=True) if '[::1]' not in r['id']]
        self.assertEqual(fd.rollback_verdict(no6, want, None), 3)
        self.assertEqual(fd.rollback_verdict(no6, want, v6), 1)


class UpdateBudget(unittest.TestCase):
    def test_the_update_declaration_names_the_update_budget(self):
        out = subprocess.run(['bash', os.path.join(DEPLOY, 'act-update.sh'), '--budget'], capture_output=True, text=True, timeout=60).stdout
        m = re.search(r'^RULED_ACT_MAX_SECS=(\d+)$', out, re.M)
        self.assertTrue(m, out)
        if not os.path.isfile(UPDATE_DECL):
            self.skipTest('no update declaration under %s' % SRC_ROOT)
        named = set(re.findall(r'RULED_ACT_MAX_SECS=(\d+)', rd(UPDATE_DECL)))
        self.assertEqual(named, {m.group(1)}, 'the update declaration names %s; act-update.sh --budget derives %s' % (named, m.group(1)))

    def test_the_update_budget_is_the_sum_of_its_step_bounds(self):
        out = subprocess.run(['bash', os.path.join(DEPLOY, 'act-update.sh'), '--budget'], capture_output=True, text=True, timeout=60).stdout
        rows = dict(re.findall(r'^  (pre|stage|swap|post|rollback|fast) +(\d+)s', out, re.M))
        need = int(re.search(r'NEED   = .* = (\d+)s', out).group(1))
        need_c = int(re.search(r'NEED_C = .* = (\d+)s', out).group(1))
        self.assertEqual(need, sum(int(rows[k]) for k in ('pre', 'stage', 'swap', 'post', 'rollback')) + 120)
        self.assertEqual(need_c, sum(int(rows[k]) for k in ('swap', 'post', 'rollback')) + 120)
        self.assertEqual(int(rows['swap']), 10 + 5 + 15 + 5 + (12 + 8 + 5 + 5 + 2 + 1))   # one root step: swap-from.sh


if __name__ == '__main__':
    unittest.main(verbosity=1)
