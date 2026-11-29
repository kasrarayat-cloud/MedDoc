#!/usr/bin/env python3
"""routing_lab.py - plan and judge tests/nginx-routing.sh (test-only; standard library).

  plan  --mode live|fixtures --deploy D --fixtures F --scratch S [--variant normal|late-name|broken]
        writes S/plan.json and S/probes.txt: the config set nginx loads (as read-only mounts),
        the dummy certificates to make, and every probe (each name nginx serves, on each socket,
        plus an unknown name per socket)
  judge --deploy D --scratch S [--variant ...]
        reads S/nginx-t-{before,after}.out and S/probes-{before,after}.txt and decides

In live mode the planner reads /etc/nginx's configuration files as the invoking user (they are
world-readable) to learn what nginx loads; it never opens a certificate, a key or a password file:
every one the configuration names is replaced by a dummy in the test container.
"""
import argparse
import glob
import hashlib
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load_fd(deploy):
    spec = importlib.util.spec_from_file_location('frontdeploy', os.path.join(deploy, 'frontdeploy.py'))
    fd = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fd)
    return fd


SSL_FILE_DIRECTIVES = ('ssl_certificate', 'ssl_certificate_key', 'ssl_dhparam', 'ssl_trusted_certificate',
                       'ssl_client_certificate', 'ssl_crl', 'ssl_password_file', 'ssl_stapling_file',
                       'ssl_session_ticket_key')
CERTBOT_OPTIONS = '''# TEST STAND-IN for /etc/letsencrypt/options-ssl-nginx.conf (certbot's published default;
# the live file is not read by this test).
ssl_session_cache shared:le_nginx_SSL:10m;
ssl_session_timeout 1440m;
ssl_session_tickets off;

ssl_protocols TLSv1.2 TLSv1.3;
ssl_prefer_server_ciphers off;

ssl_ciphers "ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384:ECDHE-ECDSA-CHACHA20-POLY1305:ECDHE-RSA-CHACHA20-POLY1305:DHE-RSA-AES128-GCM-SHA256:DHE-RSA-AES256-GCM-SHA384";
'''
UNKNOWN = 'qf-unknown-name.invalid'
OLD_PATH = '/privacy'   # an old site's path: on the two names, after quillfront, a 301 to "/" (D467)
PAGE_SOCKS = ('0.0.0.0:443', '[::]:443')


def walk(fd, tree, path, out):
    """Collect include targets, ssl file paths (with their server's cert/key pairing) and auth files."""
    for d in tree:
        if d['name'] == 'include' and d['args']:
            out['includes'].append(d['args'][0])
        elif d['name'] in SSL_FILE_DIRECTIVES and d['args']:
            out['ssl'].append((d['name'], d['args'][0]))
        elif d['name'] == 'auth_basic_user_file' and d['args']:
            out['auth'].append(d['args'][0])
        if d['block'] is not None:
            if d['name'] == 'server':
                c = [x['args'][0] for x in d['block'] if x['name'] == 'ssl_certificate' and x['args']]
                k = [x['args'][0] for x in d['block'] if x['name'] == 'ssl_certificate_key' and x['args']]
                if c or k:
                    if len(c) != 1 or len(k) != 1:
                        raise ValueError('%s: a server block with %d certificate(s) and %d key(s)' % (path, len(c), len(k)))
                    out['pairs'].append((c[0], k[0]))
            walk(fd, d['block'], path, out)


def plan(a):
    fd = load_fd(a.deploy)
    s = a.scratch
    mounts, links, notes = [], [], []
    files_in_order = []   # (label, text) of the files that hold server blocks, in nginx's load order
    if a.mode == 'live':
        nginx_conf, mime = '/etc/nginx/nginx.conf', '/etc/nginx/mime.types'
        confd = sorted(glob.glob('/etc/nginx/conf.d/*.conf'))
        modules = sorted(glob.glob('/etc/nginx/modules-enabled/*.conf'))
        if confd or modules:
            raise ValueError('live conf.d or modules-enabled is not empty (%s %s): extend the plan first' % (confd, modules))
        enabled_dir = '/etc/nginx/sites-enabled'
        snippets_src = '/etc/nginx/snippets'
    else:
        nginx_conf = os.path.join(a.fixtures, 'host-nginx.conf')
        mime = os.path.join(a.fixtures, 'host-mime.types')
        confd = sorted(glob.glob(os.path.join(a.fixtures, 'conf.d', '*.conf')))
        enabled_dir = None
        snippets_src = os.path.join(a.fixtures, 'snippets')
    mounts.append((nginx_conf, '/etc/nginx/nginx.conf'))
    mounts.append((mime, '/etc/nginx/mime.types'))
    for p in confd:
        mounts.append((p, '/etc/nginx/conf.d/' + os.path.basename(p)))
        files_in_order.append(('conf.d/' + os.path.basename(p), open(p, encoding='utf-8').read()))
    enabled = []   # (link name, link target, source file on this machine, container path of the target)
    if a.mode == 'live':
        for name in sorted(os.listdir(enabled_dir)):
            lp = os.path.join(enabled_dir, name)
            if not os.path.islink(lp):
                raise ValueError('live sites-enabled/%s is not a symlink' % name)
            target = os.readlink(lp)
            real = os.path.realpath(lp)
            if not real.startswith('/etc/nginx/sites-available/'):
                raise ValueError('live sites-enabled/%s -> %s, outside sites-available' % (name, target))
            if name == 'quillfront':
                # installed by the first act (2026-11-29): the "before" set is the configuration without it, and the
                # "after" set adds the repository's file in its place, which must be these very bytes
                want = open(os.path.join(a.deploy, 'nginx', 'quillfront'), 'rb').read()
                if target != '/etc/nginx/sites-available/quillfront' or open(real, 'rb').read() != want:
                    raise ValueError('the live quillfront is not the repository\'s nginx/quillfront and its link: the "after" '
                                     'set would not be the live one')
                notes.append('the live quillfront (installed by the first act) is the repository\'s file, byte for byte: '
                             'left out of the "before" set, it is the "after" set\'s quillfront')
                continue
            enabled.append((name, target, real, real))
    else:
        enabled.append(('quillmd', '../sites-available/quillmd', os.path.join(a.deploy, 'nginx', 'quillmd.baseline'),
                        '/etc/nginx/sites-available/quillmd'))
        for p in sorted(glob.glob(os.path.join(a.fixtures, 'sites', '*'))):
            n = os.path.basename(p)
            enabled.append((n, '/etc/nginx/sites-available/' + n, p, '/etc/nginx/sites-available/' + n))
        enabled.sort()
    qf_name = {'late-name': 'zz-quillfront'}.get(a.variant, 'quillfront')
    qf_src = os.path.join(a.deploy, 'nginx', 'quillfront')
    if a.variant == 'broken':
        broken = open(qf_src, 'rb').read().replace(b'    location = /site.js {\n', b'    location = /site.js \n', 1)
        assert broken != open(qf_src, 'rb').read(), 'the broken variant did not apply'
        qf_src = os.path.join(s, 'quillfront.broken')
        open(qf_src, 'wb').write(broken)
    facts = {'includes': [], 'ssl': [], 'auth': [], 'pairs': []}
    for name, target, src, dst in enabled:
        mounts.append((src, dst))
        links.append((name, target))
        text = open(src, encoding='utf-8').read()
        files_in_order.append((name, text))
        walk(fd, fd.nginx_tree(text), src, facts)
    walk(fd, fd.nginx_tree(open(os.path.join(a.deploy, 'nginx', 'quillfront'), encoding='utf-8').read()), 'quillfront', facts)
    # includes: snippets mounted read-only; certbot's options file by a stand-in
    for inc in sorted(set(facts['includes'])):
        if '*' in inc:
            raise ValueError('a glob include inside a vhost: %s' % inc)
        if inc.startswith('/etc/nginx/snippets/'):
            src = os.path.join(snippets_src, os.path.basename(inc))
            if not os.path.isfile(src):
                raise ValueError('included snippet missing here: %s' % inc)
            mounts.append((src, inc))
        elif inc == '/etc/letsencrypt/options-ssl-nginx.conf':
            p = os.path.join(s, 'standin-options-ssl-nginx.conf')
            open(p, 'w').write(CERTBOT_OPTIONS)
            mounts.append((p, inc))
            notes.append('%s: a stand-in with certbot\'s published defaults (the live file is not read)' % inc)
        else:
            raise ValueError('an include this plan does not know: %s' % inc)
    if a.mode == 'fixtures':
        for p in sorted(glob.glob(os.path.join(snippets_src, '*'))):
            dst = '/etc/nginx/snippets/' + os.path.basename(p)
            if dst not in [m[1] for m in mounts]:
                mounts.append((p, dst))
    # every certificate, key, dhparam and password file: a dummy
    certs, cert_cn = [], {}
    for i, (c, k) in enumerate(sorted(set(facts['pairs']))):
        if c in cert_cn:
            raise ValueError('certificate %s paired with two keys' % c)
        slug = re.sub(r'[^A-Za-z0-9]+', '-', c.strip('/'))[-48:].strip('-')  # a CN is at most 64 characters
        cert_cn[c] = 'qf-dummy-%02d-%s' % (i, slug)
        certs.append({'cert': c, 'key': k, 'cn': cert_cn[c], 'dir': 'pair-%02d' % i})
    dh = sorted({p for d, p in facts['ssl'] if d == 'ssl_dhparam'})
    other_ssl = sorted({p for d, p in facts['ssl'] if d not in ('ssl_certificate', 'ssl_certificate_key', 'ssl_dhparam')})
    if other_ssl:
        raise ValueError('ssl files this plan does not make dummies for: %s' % other_ssl)
    auth = sorted(set(facts['auth']))
    # the web root the page's locations read: a marker page
    mounts.append((os.path.join(s, 'www-current'), '/var/www/quillmd-front/current'))
    # probes: every exact name on every socket of the "before" set, plus an unknown name per socket
    socks, _ = fd.routes_of(files_in_order)
    tls_socks = set()
    for label, text in files_in_order:
        for d in fd.nginx_tree(text):
            if d['name'] == 'server' and d['block'] is not None:
                for la in fd.server_facts(d)[1]:
                    if la and 'ssl' in la[1:]:
                        tls_socks.add(fd.listen_socket(la[0]))
    probes = []
    for sock in sorted(socks):
        addr, port = sock.rsplit(':', 1)
        caddr = {'0.0.0.0': '127.0.0.1', '[::]': '[::1]'}.get(addr, addr)
        for name in sorted(socks[sock]['names']) + [UNKNOWN]:
            probes.append({'name': name, 'sock': sock, 'addr': caddr, 'port': int(port), 'tls': sock in tls_socks, 'path': '/'})
            if name in fd.TARGET_NAMES and sock in PAGE_SOCKS:
                probes.append({'name': name, 'sock': sock, 'addr': caddr, 'port': int(port), 'tls': sock in tls_socks,
                               'path': OLD_PATH})
    with open(os.path.join(s, 'probes.txt'), 'w') as f:
        for p in probes:
            f.write('%s %s %s %d %s %s\n' % (p['sock'], p['name'], p['addr'], p['port'], 'tls' if p['tls'] else 'plain', p['path']))
    sources = {name: src for name, target, src, dst in enabled}
    sources.update({'conf.d/' + os.path.basename(p): p for p in confd})
    res = {'mode': a.mode, 'variant': a.variant, 'mounts': mounts, 'links': links, 'qf_name': qf_name, 'qf_src': qf_src,
           'sources': sources,
           'certs': certs, 'dhparams': dh, 'auth_dummies': auth, 'probes': probes, 'notes': notes,
           'order': [label for label, _ in files_in_order]}
    json.dump(res, open(os.path.join(s, 'plan.json'), 'w'), indent=1)
    # the mount lines bash reads: before and after differ only by quillfront and its link
    with open(os.path.join(s, 'mounts.txt'), 'w') as f:
        for src, dst in mounts:
            f.write('%s\t%s\n' % (src, dst))
    with open(os.path.join(s, 'links.txt'), 'w') as f:
        for n, t in links:
            f.write('%s\t%s\n' % (n, t))
    with open(os.path.join(s, 'certs.txt'), 'w') as f:
        for c in certs:
            f.write('%s\t%s\t%s\t%s\n' % (c['dir'], c['cn'], c['cert'], c['key']))
    with open(os.path.join(s, 'dummies.txt'), 'w') as f:
        for p in dh:
            f.write('dhparam\t%s\n' % p)
        for p in auth:
            f.write('auth\t%s\n' % p)
    print('plan: %d files with server blocks in load order (%s), %d read-only mounts, %d certificate pair(s) to dummy, '
          '%d dhparam, %d password file(s) to dummy, %d probes; quillfront as sites-enabled/%s'
          % (len(files_in_order), ', '.join(res['order']), len(mounts), len(certs), len(dh), len(auth), len(probes), qf_name))
    for n in notes:
        print('plan: ' + n)
    return 0


# --- judging ----------------------------------------------------------------

def parse_probe_results(path):
    """Lines: PROBE <sock> <name> | cn=<subject CN or -> status=<code> loc=<location or -> body=<sha256 of the body>"""
    res = {}
    for line in open(path, encoding='utf-8', errors='replace'):
        m = re.match(r'^PROBE (\S+) (\S+) \| cn=(\S*) status=(\S*) loc=(\S*) body=(\S*)$', line.strip())
        if m:
            res[(m.group(1), m.group(2))] = {'cn': m.group(3), 'status': m.group(4), 'loc': m.group(5), 'body': m.group(6)}
    return res


def judge(a):
    fd = load_fd(a.deploy)
    s = a.scratch
    P = json.load(open(os.path.join(s, 'plan.json')))
    results, fails = [], 0

    def check(what, ok, detail=''):
        nonlocal fails
        results.append(('PASS' if ok else 'FAIL', what, detail))
        if not ok:
            fails += 1
        print('  %s  %s%s' % ('PASS' if ok else 'FAIL', what, ('   [%s]' % detail) if detail else ''))

    before_t = open(os.path.join(s, 'nginx-t-before.out'), encoding='utf-8', errors='replace').read()
    after_t = open(os.path.join(s, 'nginx-t-after.out'), encoding='utf-8', errors='replace').read()
    qf = open(P['qf_src'], 'rb').read()
    ok_b = 'NGINX-T-RC=0' in before_t and 'test is successful' in before_t
    ok_a = 'NGINX-T-RC=0' in after_t and 'test is successful' in after_t
    check('nginx -t passes on the %s config set as it is' % P['mode'], ok_b)
    if P['variant'] == 'broken':
        check('negative control: a broken quillfront FAILS nginx -t', not ok_a)
        return 1 if fails else 0
    check('nginx -t passes with quillfront added (sites-enabled/%s)' % P['qf_name'], ok_a)
    alone_p = os.path.join(s, 'nginx-t-alone.out')
    if P['variant'] == 'normal':
        alone = open(alone_p, encoding='utf-8', errors='replace').read() if os.path.isfile(alone_p) else ''
        check('nginx -t passes with quillfront ALONE in sites-enabled (no map or variable of the quillmd vhost: D467)',
              'NGINX-T-RC=0' in alone and 'test is successful' in alone,
              '; '.join(l for l in alone.splitlines() if '[emerg]' in l)[:300])
    wb, wa = fd.nginx_t_lines(before_t), fd.nginx_t_lines(after_t)
    expected = fd.expected_nginx_t_additions(qf)
    print('  ·  nginx -t warnings, raw: before %d, after %d' % (len(wb), len(wa)))
    for l in wb:
        print('       before: ' + l)
    for l in wa:
        if l not in wb:
            print('       after only: ' + l)
    for l in wb:
        if l not in wa:
            print('       before only: ' + l)
    unexpected, missing, removed = fd.nginx_t_delta(before_t, after_t, expected)
    if P['variant'] == 'late-name':
        print('  ·  (late-name: the warnings are reported, not judged; this variant only shows the sort order decides)')
        unexpected = missing = removed = []
    check('nginx -t adds exactly the declared warnings (the 4 "conflicting server name ... ignored"; a protocol-options '
          'warning may name quillfront instead of quillmd)', not unexpected and not missing,
          'unexpected %s; missing %s' % (unexpected, missing))
    check('nginx -t removes no warning (with that rule)', removed == [], '%s' % removed)
    # static routes
    order = P['order']
    texts = [(label, open(P['sources'][label], encoding='utf-8').read()) for label in order]
    after_texts = sorted(texts + [(P['qf_name'], qf.decode('utf-8'))],
                         key=lambda t: (0 if t[0].startswith('conf.d/') else 1, t[0]))
    rb, _ = fd.routes_of(texts)
    ra, conflicts = fd.routes_of(after_texts)
    qf_id = P['qf_name'] + '#0'
    moved, default_moved = [], []
    for sock in sorted(set(rb) | set(ra)):
        b, aa = rb.get(sock, {'default': None, 'names': {}}), ra.get(sock, {'default': None, 'names': {}})
        if b['default'] != aa['default']:
            default_moved.append((sock, b['default'], aa['default']))
        for n in sorted(set(b['names']) | set(aa['names'])):
            if b['names'].get(n) != aa['names'].get(n):
                moved.append((sock, n, b['names'].get(n), aa['names'].get(n)))
    want_moves = sorted((sock, n) for n in fd.TARGET_NAMES for sock in ('0.0.0.0:443', '[::]:443'))
    if P['variant'] == 'late-name':
        check('negative control: sorted AFTER the quillmd vhost (sites-enabled/%s), quillfront wins NO name' % P['qf_name'],
              moved == [], '%d moved' % len(moved))
    else:
        check('routes: quillfront takes exactly quillmd.com and www.quillmd.com on 0.0.0.0:443 and [::]:443',
              sorted((m[0], m[1]) for m in moved) == want_moves and all(m[3] == qf_id for m in moved),
              '; '.join('%s %s: %s -> %s' % m for m in moved))
        check('routes: both names came from the quillmd vhost\'s block (sites-enabled/quillmd#1)',
              all(m[2] == 'quillmd#1' for m in moved), ', '.join(sorted({str(m[2]) for m in moved})))
    check('routes: the default server of every socket is unchanged', default_moved == [],
          '; '.join('%s: %s -> %s' % d for d in default_moved) or ', '.join('%s=%s' % (k, v['default']) for k, v in sorted(rb.items())))
    # runtime probes
    pb = parse_probe_results(os.path.join(s, 'probes-before.txt'))
    pa = parse_probe_results(os.path.join(s, 'probes-after.txt'))
    marker = hashlib.sha256(open(os.path.join(s, 'www-current', 'index.html'), 'rb').read()).hexdigest()
    check('every planned probe answered in both runs', len(pb) == len(P['probes']) == len(pa),
          'planned %d, before %d, after %d' % (len(P['probes']), len(pb), len(pa)))
    page = {(sock, n) for sock, n in want_moves}
    olds = {(sock, n + OLD_PATH) for sock, n in want_moves}
    same, diff = 0, []
    for k in sorted(set(pb) | set(pa)):
        if k in page or k in olds:
            continue
        if pb.get(k) == pa.get(k):
            same += 1
        else:
            diff.append('%s %s: %s -> %s' % (k[0], k[1], pb.get(k), pa.get(k)))
    check('runtime: every other name on every socket answers exactly as before (certificate, status, Location, body)',
          not diff, '%d same; %s' % (same, '; '.join(diff[:4])))
    for sock, n in want_moves:
        b, aa = pb.get((sock, n), {}), pa.get((sock, n), {})
        if P['variant'] == 'late-name':
            check('negative control, runtime: %s on %s is NOT the page (the quillmd vhost still answers)' % (n, sock),
                  aa.get('body') != marker and aa == b, '%s -> %s' % (b, aa))
        else:
            check('runtime: %s on %s answers from quillfront (200, the page\'s bytes); before it did not' % (n, sock),
                  aa.get('status') == '200' and aa.get('body') == marker and b.get('body') != marker,
                  'before %s %s, after %s %s' % (b.get('status'), b.get('body', '')[:8], aa.get('status'), aa.get('body', '')[:8]))
    for sock, n in want_moves:
        k = (sock, n + OLD_PATH)
        b, aa = pb.get(k, {}), pa.get(k, {})
        if P['variant'] == 'late-name':
            check('negative control, runtime: %s%s on %s is NOT redirected (the quillmd vhost still answers)' % (n, OLD_PATH, sock),
                  aa == b and aa.get('status') != '301', '%s -> %s' % (b, aa))
        else:
            check('runtime: %s%s on %s answers a 301 to "/" from quillfront (D467); before it did not'
                  % (n, OLD_PATH, sock),
                  aa.get('status') == '301' and aa.get('loc') == '/' and b.get('status') not in (None, '301')
                  and aa.get('cn') == pa.get((sock, n), {}).get('cn'),
                  'before %s %s, after %s %s' % (b.get('status'), b.get('loc'), aa.get('status'), aa.get('loc')))
    for sock in sorted(rb):
        k = (sock, UNKNOWN)
        first = rb[sock]['default']
        cn = pb.get(k, {}).get('cn')
        detail = 'default %s; certificate CN %s' % (first, cn)
        check('runtime: an unknown name on %s gets the same default server before and after' % sock, pb.get(k) == pa.get(k) and k in pb, detail)
    if P['mode'] == 'live':
        print('  ·  live default servers: ' + ', '.join('%s=%s' % (k, v['default']) for k, v in sorted(rb.items())))
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('plan'); p.add_argument('--mode', required=True, choices=['live', 'fixtures'])
    p.add_argument('--deploy', required=True); p.add_argument('--fixtures', required=True); p.add_argument('--scratch', required=True)
    p.add_argument('--variant', default='normal', choices=['normal', 'late-name', 'broken'])
    j = sub.add_parser('judge'); j.add_argument('--deploy', required=True); j.add_argument('--scratch', required=True)
    a = ap.parse_args()
    try:
        return plan(a) if a.cmd == 'plan' else judge(a)
    except (ValueError, OSError) as e:
        print('  FAIL  %s' % e)
        return 1


if __name__ == '__main__':
    sys.exit(main())
