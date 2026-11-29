#!/usr/bin/env python3
"""frontdeploy.py - the QuillMD front page act's helper (D465, 2026-11-29).

Standard library only. Always run isolated and without bytecode, so nothing is
imported from, or written into, the checkout:

    python3 -I -B front/quillmd/deploy/frontdeploy.py <command> [options]

Commands (each prints what it found; exit 0 = pass, 1 = refused/failed, 2 = cannot tell):

  check-site      --repo R                  the site, its references, the CSP and nginx/quillfront agree
  render-vhost    --repo R [--write] [--vhost-in F|-]
                                            nginx/quillfront: the quillmd vhost's :443 block for
                                            quillmd.com www.quillmd.com with the page's own locations
                                            (from nginx/quillmd.baseline, or the live file given)
  cpt-pin         --repo R                  QUILLMD_VHOST_AFTER / _BEFORE of cpt-studio/ops/install.py
  manifest        --repo R [--write-declaration D]
                                            the manifest block the declaration pins
  check-decl      --repo R --declaration D  the declaration's manifest equals this checkout
  verify-listing  --repo R --listing F|-    a release directory listing equals the site
  nginx-t-compare --before F --after F (--repo R | --same)
                                            nginx -t passed; it added exactly the declared warnings
                                            (--repo) or exactly none (--same), and removed none
  etc-compare     --pre F --now F --repo R --act present|absent
                                            /etc/nginx (and every file the configuration names) is as
                                            PRE read it, the act's own two paths aside, which must be
                                            in the state given
  freshness       --workers F --etc F [--tolerance-ms N]
                                            nothing under /etc/nginx, and no file the configuration
                                            names, changed after the oldest running worker started
  routes          --conf F [--conf F ...]   the server nginx picks for every name and listen socket
  route-check     --repo R --conf-dir D [--confd-dir D]
                                            with quillfront added to the enabled vhosts, exactly
                                            quillmd.com and www.quillmd.com move to it, on each of its
                                            sockets, from the quillmd vhost; no default server moves
  probe           --repo R --phase pre|post|rollback --conf-dir D --out F [--pre F]
                  [--deadline-secs N]       the HTTP checks of the act's PRE, POST and rollback

The update act (act-update.sh: a new release of the page while quillfront is installed; no nginx change):

  manifest        --repo R --kind update [--write-declaration D]
  check-decl      --repo R --kind update --declaration D
                                            as above, for the update manifest (it names the release:
                                            releases/<the first 12 hex digits of the site-tree sha256>)
  release-check   --listing F               a release directory's listing (list.sh) is complete, root-owned,
                                            dirs 755 and files 644; prints its site-tree sha256
  same-listing    --a F --b F               two listings of one release directory are equal, file for file
  etc-same        --pre F --now F           two listings of /etc/nginx (etc-state.sh) are equal in every field,
                                            the times included: nothing there was touched in between
  probe           --repo R --phase update-pre|update-post|update-rollback --conf-dir D --out F
                  [--pre F] [--prev-listing F] [--deadline-secs N]
                                            the update act's HTTP checks: every file of the release that should
                                            be served, on both hosts, its bytes and its headers (no Origin
                                            header is ever sent); the headers equal PRE's; the old paths' 301s,
                                            the QuillMD hosts and every co-tenant as at PRE

The probes talk to this host's nginx at 127.0.0.1 and [::1] with the real host
name as SNI and Host (prod), or to a test container (ACT_MODE=test,
ACT_TEST_ADDR, ACT_TEST_PORTMAP, ACT_TEST_CAFILE). They are GET/HEAD only and
write nothing.
"""

import argparse
import base64
import calendar
import difflib
import gzip
import hashlib
import http.client
import json
import os
import posixpath
import re
import socket
import ssl
import stat
import sys
import time
import urllib.parse
from html.parser import HTMLParser

# ---------------------------------------------------------------------------
# Paths and fixed facts
# ---------------------------------------------------------------------------
DEPLOY_REL = 'front/quillmd/deploy'
SITE_REL = 'front/quillmd/site'
NGINX_REL = DEPLOY_REL + '/nginx'
BASELINE_REL = NGINX_REL + '/quillmd.baseline'
TEMPLATE_REL = NGINX_REL + '/quillfront-locations.in'
QUILLFRONT_REL = NGINX_REL + '/quillfront'
ROOT_REL = DEPLOY_REL + '/root'
CPT_INSTALL_REL = 'cpt-studio/ops/install.py'
COTENANTS_REL = 'scripts/check-cotenants.sh'   # the update act runs it: a PRE refusal and a POST rollback trigger

LIVE_VHOST = '/etc/nginx/sites-available/quillmd'
QF_FILE = '/etc/nginx/sites-available/quillfront'
QF_LINK = '/etc/nginx/sites-enabled/quillfront'
QF_LINK_TARGET = '/etc/nginx/sites-available/quillfront'
ACT_PATHS = (QF_FILE, QF_LINK)
WEB_BASE = '/var/www/quillmd-front'

# In the quillmd vhost's :443 block for quillmd.com www.quillmd.com, everything from
# "client_max_body_size 200m;" (the ANCHOR) to the block's closing brace is what only
# the proxy to Caddy needed: the upload limit and "location /" (which also reads the
# vhost's map $connection_upgrade_qmd). D467 (2026-11-29): the old site comes off
# quillmd.com, so quillfront keeps the block's bytes before the anchor (listen,
# server_name, TLS) verbatim and puts the page's locations there instead, its own
# "location /" (a 301 to "/") last. Nothing is proxied; no map of the vhost is used.
ANCHOR = (b'    client_max_body_size 200m;\n\n'
          b'    location / {\n'
          b'        proxy_pass            https://127.0.0.1:8443;\n')
DROPPED = ['client_max_body_size', 'location /']   # what follows the anchor, exactly
TARGET_NAMES = ['quillmd.com', 'www.quillmd.com']
PAGE_HOSTS = ('quillmd.com', 'www.quillmd.com')
WANT_LOCATIONS = ['= /', '= /site.css', '= /site.js', '^~ /fonts/', '/']
HEADERS_MARK = '@@HEADERS@@'

MANIFEST_BEGIN = '<!-- quillmd-front-manifest:begin -->'
MANIFEST_END = '<!-- quillmd-front-manifest:end -->'
MANIFEST_HEAD = 'quillmd-front manifest v2'
UPDATE_MANIFEST_HEAD = 'quillmd-front update manifest v1'
RELEASE_NAME_RE = re.compile(r'^[0-9a-f]{12}$')

# Caddy's MODE B headers (Caddyfile, (security_headers_mode_b)), re-stated. Only
# the CSP differs, and it is built from the page below.
SEC_FIXED = [
    ('strict-transport-security', 'max-age=31536000; includeSubDomains; preload'),
    ('x-content-type-options', 'nosniff'),
    ('x-frame-options', 'SAMEORIGIN'),
    ('referrer-policy', 'strict-origin-when-cross-origin'),
    ('permissions-policy', 'microphone=(self), camera=(self), geolocation=()'),
]
CSP_TEMPLATE = ("default-src 'self'; script-src 'self'{hashes}; style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data:; font-src 'self'; connect-src 'self'; frame-ancestors 'self'; "
                "form-action 'self'; base-uri 'self'; object-src 'none';")
HEADER_CASE = {
    'strict-transport-security': 'Strict-Transport-Security',
    'x-content-type-options': 'X-Content-Type-Options',
    'x-frame-options': 'X-Frame-Options',
    'referrer-policy': 'Referrer-Policy',
    'permissions-policy': 'Permissions-Policy',
    'content-security-policy': 'Content-Security-Policy',
}

CACHE_NO = 'no-cache'
CACHE_YEAR = 'public, max-age=31536000, immutable'
CONTENT_TYPES = {  # /etc/nginx/mime.types on the host (Ubuntu nginx 1.24)
    '.html': 'text/html; charset=utf-8',  # the location sets "charset utf-8"
    '.css': 'text/css',
    '.js': 'application/javascript',
    '.woff2': 'font/woff2',
    '.txt': 'text/plain',
}
TOP_FILES = ('index.html', 'site.css', 'site.js')
FONT_EXTS = ('.woff2', '.css', '.txt')
NAME_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]*$')

PROBE_TIMEOUT = 10.0
BODY_MAX = 8 << 20
COTENANT_BODY_MAX = 64 << 10

# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def read_bytes(path):
    if path == '-':
        return sys.stdin.buffer.read()
    with open(path, 'rb') as f:
        return f.read()


def out(*parts):
    print(*parts, flush=True)


def rel(repo, relpath):
    return os.path.join(repo, *relpath.split('/'))


# ---------------------------------------------------------------------------
# nginx configuration: a tokenizer and a block tree (enough for vhost files)
# ---------------------------------------------------------------------------


class NginxParseError(ValueError):
    pass


def nginx_tokens(text):
    """Yield (kind, value, start, end). kind is 'word', '{', '}' or ';'.
    Comments are skipped; quoted strings are words (quotes removed)."""
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c in ' \t\r\n':
            i += 1
            continue
        if c == '#':
            j = text.find('\n', i)
            i = n if j < 0 else j + 1
            continue
        if c in '{};':
            yield (c, c, i, i + 1)
            i += 1
            continue
        if c in '"\'':
            j = i + 1
            while j < n and text[j] != c:
                j += 2 if text[j] == '\\' else 1
            if j >= n:
                raise NginxParseError('unterminated quote at offset %d' % i)
            yield ('word', text[i + 1:j], i, j + 1)
            i = j + 1
            continue
        j = i
        while j < n and text[j] not in ' \t\r\n{};':
            if text[j] == '\\':
                j += 2
            elif text[j] == '$' and j + 1 < n and text[j + 1] == '{':
                k = text.find('}', j)
                if k < 0:
                    raise NginxParseError('unterminated ${ at offset %d' % j)
                j = k + 1
            else:
                j += 1
        yield ('word', text[i:j], i, j)
        i = j


def nginx_tree(text):
    """A list of directives: {name, args, start, end, block (list or None),
    body_start, body_end}. Offsets index into text."""
    root = []
    stack = [root]
    opened = []
    words = []
    first = None
    for kind, val, s, e in nginx_tokens(text):
        if kind == 'word':
            if not words:
                first = s
            words.append(val)
        elif kind == ';':
            if not words:
                raise NginxParseError('";" without a directive at offset %d' % s)
            stack[-1].append({'name': words[0], 'args': words[1:], 'start': first, 'end': e, 'block': None})
            words = []
        elif kind == '{':
            if not words:
                raise NginxParseError('"{" without a directive at offset %d' % s)
            d = {'name': words[0], 'args': words[1:], 'start': first, 'body_start': e, 'block': []}
            stack[-1].append(d)
            stack.append(d['block'])
            opened.append(d)
            words = []
        else:
            if words or not opened:
                raise NginxParseError('unbalanced "}" at offset %d' % s)
            d = opened.pop()
            d['body_end'] = s
            d['end'] = e
            stack.pop()
    if words or opened:
        raise NginxParseError('unterminated block or directive at the end of the file')
    return root


def server_facts(d):
    names, listens = [], []
    for c in d['block'] or []:
        if c['name'] == 'server_name':
            names.extend(c['args'])
        elif c['name'] == 'listen':
            listens.append(c['args'])
    return names, listens


def target_server(tree):
    found = []
    for d in tree:
        if d['name'] != 'server' or d['block'] is None:
            continue
        names, listens = server_facts(d)
        if names == TARGET_NAMES and any(re.search(r'(^|:)443$', la[0]) for la in listens if la):
            found.append(d)
    return found


def listen_socket(arg):
    """nginx's address:port for a listen argument: '443' -> '0.0.0.0:443',
    '[::]:443' -> '[::]:443', '1.2.3.4:80' -> itself; None if not understood."""
    m = re.match(r'^(?:(?P<a>\[[^\]]*\]|[^:\[\]]+):)?(?P<p>\d+)$', arg)
    if not m:
        return None
    a = m.group('a')
    if a in (None, '*'):
        a = '0.0.0.0'
    return '%s:%s' % (a, m.group('p'))


# ---------------------------------------------------------------------------
# nginx/quillfront: rendered from the quillmd vhost's :443 block
# ---------------------------------------------------------------------------


def header_lines(csp):
    return ['add_header %s "%s" always;' % (HEADER_CASE[n], v) for n, v in SEC_FIXED + [('content-security-policy', csp)]]


def render_locations(template, csp):
    """The template with every @@HEADERS@@ line replaced by the header set at that line's indentation."""
    text = template.decode('utf-8')
    lines, n = [], 0
    for line in text.split('\n'):
        if line.strip() == HEADERS_MARK:
            ind = line[:len(line) - len(line.lstrip())]
            lines.extend(ind + h for h in header_lines(csp))
            n += 1
        elif HEADERS_MARK in line:
            raise ValueError('a %s marker that is not alone on its line' % HEADERS_MARK)
        else:
            lines.append(line)
    if n == 0:
        raise ValueError('the locations template has no %s line' % HEADERS_MARK)
    return '\n'.join(lines).encode('utf-8'), n


QUILLFRONT_HEAD = '''\
# quillfront - the QuillMD front page on quillmd.com and www.quillmd.com (D465, 2026-11-29),
# and the old site off those two names (D467, 2026-11-29).
# GENERATED by front/quillmd/deploy/frontdeploy.py render-vhost from the quillmd vhost's :443
# block (front/quillmd/deploy/nginx/quillmd.baseline, sha256 %(base)s,
# which cpt-studio/ops/install.py pins as QUILLMD_VHOST_AFTER), the locations template
# front/quillmd/deploy/nginx/quillfront-locations.in and the CSP of front/quillmd/site/index.html.
# Do not edit by hand: check-site refuses drift.
#
# Installed as /etc/nginx/sites-available/quillfront, enabled by the link
# /etc/nginx/sites-enabled/quillfront, by front/quillmd/deploy/act.sh under
# docs/foundation/mutations/20261129-quillmd-front-page.md. The act writes nothing else
# under /etc/nginx: the quillmd vhost keeps every byte.
#
# nginx reads sites-enabled/* in sorted order, and "quillfront" sorts before "quillmd", so
# this block is the one nginx uses for quillmd.com and www.quillmd.com on 0.0.0.0:443 and
# [::]:443. nginx -t then warns 'conflicting server name "quillmd.com" on 0.0.0.0:443,
# ignored' (and for www.quillmd.com, and on [::]:443) about the quillmd vhost's block for
# the two names, which no longer answers. The default servers of both sockets are earlier
# files' and do not move. Below, the quillmd vhost's block up to its upload limit, verbatim
# (listen, server_name, the certificate, key and ssl_protocols are its bytes), then, in
# place of what only its proxy to Caddy needed (client_max_body_size and "location /"),
# the page's locations: "/" and the page's files from /var/www/quillmd-front/current, and
# every other path a 301 to "/". Nothing is proxied, and no variable or map of the quillmd
# vhost is used: nginx loads this file with or without that vhost enabled.
#
# Taking the page down: remove the sites-enabled link (and this file), nginx -t, reload.
# Both names then go back to the quillmd vhost's block (the old site, through Caddy),
# byte-identical all along.
'''


def quillmd_block(vhost):
    """(block bytes, its start, its end) of the quillmd vhost's :443 server block for
    quillmd.com www.quillmd.com. Raises ValueError unless found exactly once with the
    anchor inside it, exactly once."""
    text = vhost.decode('utf-8')
    tree = nginx_tree(text)
    targets = target_server(tree)
    if len(targets) != 1:
        raise ValueError('%d server blocks have server_name %s on :443 (expected exactly 1)'
                         % (len(targets), ' '.join(TARGET_NAMES)))
    t = targets[0]
    start_b = len(text[:t['start']].encode('utf-8'))
    end_b = len(text[:t['end']].encode('utf-8'))
    block = vhost[start_b:end_b]
    if vhost.count(ANCHOR) != 1 or block.count(ANCHOR) != 1:
        raise ValueError('the anchor (client_max_body_size, then location / proxying to Caddy) occurs %d time(s) '
                         'in the vhost and %d in the target block (expected exactly 1 and 1)'
                         % (vhost.count(ANCHOR), block.count(ANCHOR)))
    return block, start_b, end_b


def direct_texts(block_bytes):
    """{directive name: [its source text, ...]} of a server block's direct children,
    and the source text of its 'location /' block."""
    text = block_bytes.decode('utf-8')
    tree = nginx_tree(text)
    if len(tree) != 1 or tree[0]['name'] != 'server' or tree[0]['block'] is None:
        raise ValueError('not exactly one server block')
    got, loc_root = {}, []
    for c in tree[0]['block']:
        src = text[c['start']:c['end']]
        if c['name'] == 'location':
            if c['args'] == ['/']:
                loc_root.append(src)
            continue
        got.setdefault(c['name'], []).append(src)
    return got, loc_root, tree[0]


def all_directives(tree):
    """Every directive of a tree, nested ones included, in order."""
    for d in tree:
        yield d
        if d['block'] is not None:
            yield from all_directives(d['block'])


def map_variables(conf_text):
    """The variables the top-level "map" blocks of a configuration file define."""
    return [d['args'][1] for d in nginx_tree(conf_text) if d['name'] == 'map' and d['block'] is not None
            and len(d['args']) == 2]


def uses_variable(conf_text, var):
    """True when a word of the configuration (comments aside) names the variable, as $v or ${v}."""
    name = var.lstrip('$')
    pat = re.compile(r'\$(?:%s\b|\{%s\})' % (re.escape(name), re.escape(name)))
    return any(pat.search(val) for kind, val, _, _ in nginx_tokens(conf_text) if kind == 'word')


def redirect_home_location(loc):
    """None when a "location /" block is the page's 301 to "/" (absolute_redirect off, return 301 /,
    nothing proxied, nothing served from disk), else what is wrong with it."""
    if loc['block'] is None:
        return 'not a block'
    names = [c['name'] for c in loc['block']]
    returns = [c['args'] for c in loc['block'] if c['name'] == 'return']
    if returns != [['301', '/']]:
        return 'its return is %r, not exactly one "return 301 /"' % returns
    if [c['args'] for c in loc['block'] if c['name'] == 'absolute_redirect'] != [['off']]:
        return 'it does not set "absolute_redirect off" (the Location must be "/")'
    other = sorted(set(names) - {'return', 'absolute_redirect', 'add_header'})
    if other:
        return 'it holds other directives: %s' % ', '.join(other)
    return None


def render_quillfront(vhost, template, csp):
    """Returns (quillfront bytes, notes). Raises ValueError on any refusal."""
    notes = []
    block, _, _ = quillmd_block(vhost)
    notes.append('the quillmd vhost\'s :443 block for %s: found once (%d bytes), the anchor in it once'
                 % (' '.join(TARGET_NAMES), len(block)))
    locs, n_marks = render_locations(template, csp)
    if not locs.endswith(b'    }\n') or locs.endswith(b'\n\n'):
        raise ValueError('the locations template must end with its last location\'s closing brace and one newline')
    ins_tree = nginx_tree(locs.decode('utf-8'))
    if not ins_tree or any(d['name'] != 'location' or d['block'] is None for d in ins_tree):
        raise ValueError('the locations template must hold location blocks only')
    at = block.index(ANCHOR)
    kept, dropped = block[:at], block[at:]
    # what is dropped is exactly the proxy's part: the upload limit, then "location /", then the block's end
    if not dropped.endswith(b'}'):
        raise ValueError('internal: the target block does not end with its closing brace')
    d_tree = nginx_tree(dropped[:-1].decode('utf-8'))
    d_names = [d['name'] + ('' if d['block'] is None else ' ' + ' '.join(d['args'])) for d in d_tree]
    if d_names != DROPPED:
        raise ValueError('after the anchor the quillmd block holds %r, not exactly %r (what only the proxy needed): '
                         'a new directive there would be dropped silently' % (d_names, DROPPED))
    if not any(c['name'] == 'proxy_pass' for c in d_tree[1]['block']):
        raise ValueError('internal: the dropped "location /" is not the proxy')
    server = kept + locs + b'}'
    head = (QUILLFRONT_HEAD % {'base': sha256(vhost)}).encode('utf-8')
    new = head + server + b'\n'
    # every byte of the quillmd block before the anchor is in the result, in order, then only the locations
    if new[len(head):len(head) + at] != kept or new[len(head) + at:-2] != locs:
        raise ValueError('internal: the result is not the block\'s head followed by the locations')
    # the result parses into one server block whose other directives are the quillmd block's own text
    a_dir, a_root, _ = direct_texts(block)
    b_dir, b_root, srv = direct_texts(server)
    a_kept = {k: v for k, v in a_dir.items() if k not in DROPPED}
    if 'client_max_body_size' not in a_dir or a_kept != b_dir:
        raise ValueError('the server-level directives are not the quillmd block\'s, client_max_body_size aside')
    got_locs = [' '.join(c['args']) for c in srv['block'] if c['name'] == 'location']
    if got_locs != WANT_LOCATIONS:
        raise ValueError('the block\'s locations are %r, expected %r' % (got_locs, WANT_LOCATIONS))
    if len(b_root) != 1 or b_root == a_root:
        raise ValueError('"location /" is not the template\'s own')
    why = redirect_home_location([c for c in srv['block'] if c['name'] == 'location' and c['args'] == ['/']][0])
    if why:
        raise ValueError('"location /" is not the 301 to "/": %s' % why)
    names, listens = server_facts(srv)
    if names != TARGET_NAMES:
        raise ValueError('server_name is %r' % names)
    tree = nginx_tree(new.decode('utf-8'))
    if [d['name'] for d in tree] != ['server']:
        raise ValueError('quillfront must hold exactly one server block and nothing else')
    every = [d['name'] for d in all_directives(tree)]
    proxied = sorted({n for n in every if n.startswith(('proxy_', 'fastcgi_', 'uwsgi_', 'scgi_', 'grpc_'))})
    if proxied:
        raise ValueError('quillfront proxies (%s): D467 takes the old site off these two names' % ', '.join(proxied))
    if 'include' in every:
        raise ValueError('quillfront includes another file: the act\'s own paths must stay two')
    text = new.decode('utf-8')
    used = [v for v in map_variables(vhost.decode('utf-8')) if uses_variable(text, v)]
    if used:
        raise ValueError('quillfront uses %s, a map of the quillmd vhost: it must load without that vhost'
                         % ', '.join(used))
    notes.append('listen %s; server_name %s; ssl_certificate, ssl_certificate_key and ssl_protocols: the quillmd '
                 'block\'s own bytes' % (', '.join(' '.join(la) for la in listens), ' '.join(names)))
    notes.append('dropped, as only the proxy to Caddy needed them: %s (no proxy, no map of the quillmd vhost: %s)'
                 % (' and '.join('"%s"' % d for d in DROPPED), ', '.join(map_variables(vhost.decode('utf-8'))) or 'none'))
    notes.append('the page\'s locations (%s) and "location /" (a 301 to "/"), each with the %d security headers '
                 '(%d header sets)' % (', '.join(WANT_LOCATIONS[:-1]), len(header_lines(csp)), n_marks))
    return new, notes


def quillfront_sockets(qf):
    srv = nginx_tree(qf.decode('utf-8'))[0]
    names, listens = server_facts(srv)
    return names, [listen_socket(la[0]) for la in listens if la]


def expected_nginx_t_additions(qf):
    """The warnings nginx -t adds once quillfront loads before the quillmd vhost: one
    'conflicting server name' per name and socket, about the later (quillmd) block."""
    names, socks = quillfront_sockets(qf)
    return sorted('[warn] conflicting server name "%s" on %s, ignored' % (n, s) for n in names for s in socks)


# ---------------------------------------------------------------------------
# The site: files, references, inline scripts, the CSP
# ---------------------------------------------------------------------------


def site_files(repo):
    """[(relpath, abspath)] of every regular file, sorted; raises on anything odd."""
    root = rel(repo, SITE_REL)
    if not os.path.isdir(root) or os.path.islink(root):
        raise ValueError('%s is not a directory' % SITE_REL)
    found = []
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        for name in list(dirnames) + list(filenames):
            p = os.path.join(dirpath, name)
            r = os.path.relpath(p, root).replace(os.sep, '/')
            st = os.lstat(p)
            if not NAME_RE.match(name):
                raise ValueError('bad file name in the site: %r' % r)
            if stat.S_ISLNK(st.st_mode):
                raise ValueError('symlink in the site: %s' % r)
            if stat.S_ISDIR(st.st_mode):
                continue
            if not stat.S_ISREG(st.st_mode):
                raise ValueError('not a regular file: %s' % r)
            found.append((r, p))
    found.sort()
    return found


def served_path(relpath):
    if relpath == 'index.html':
        return '/'
    return '/' + relpath


def expected_type(relpath):
    return CONTENT_TYPES.get(os.path.splitext(relpath)[1].lower())


def expected_cache(relpath):
    return CACHE_YEAR if relpath.startswith('fonts/') and relpath.endswith('.woff2') else CACHE_NO


def url_to_site(path):
    """A same-origin URL path -> the site file serving it, or None."""
    if path == '/':
        return 'index.html'
    if path in ('/site.css', '/site.js'):
        return path[1:]
    if path.startswith('/fonts/') and len(path) > len('/fonts/'):
        return path[1:]
    return None


class PageScan(HTMLParser):
    RESOURCE = {('script', 'src'), ('img', 'src'), ('img', 'srcset'), ('source', 'src'), ('source', 'srcset'),
                ('video', 'src'), ('video', 'poster'), ('audio', 'src'), ('track', 'src'), ('iframe', 'src'),
                ('embed', 'src'), ('object', 'data'), ('input', 'src'), ('image', 'href'), ('image', 'xlink:href'),
                ('use', 'href'), ('use', 'xlink:href'), ('feimage', 'href')}
    LINK_RES = {'stylesheet', 'icon', 'shortcut', 'apple-touch-icon', 'preload', 'modulepreload', 'manifest',
                'prefetch', 'mask-icon'}
    LINK_HINT = {'preconnect', 'dns-prefetch'}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.refs = []      # (kind, tag, attr, value)
        self.problems = []
        self.inline_scripts = 0
        self.style_attrs = 0
        self.style_elems = 0
        self._in_script = False

    def handle_starttag(self, tag, attrs):
        self._tag(tag, attrs)
        if tag == 'script':
            self._in_script = not any(k == 'src' for k, _ in attrs)
            if self._in_script:
                self.inline_scripts += 1
        if tag == 'style':
            self.style_elems += 1

    def handle_startendtag(self, tag, attrs):
        self._tag(tag, attrs)

    def _tag(self, tag, attrs):
        a = {k: (v or '') for k, v in attrs}
        for k, v in attrs:
            v = v or ''
            if k.startswith('on'):
                self.problems.append('inline event handler <%s %s=...> (the CSP blocks it)' % (tag, k))
            if v.strip().lower().startswith('javascript:'):
                self.problems.append('javascript: URL in <%s %s> (the CSP blocks it)' % (tag, k))
            if k == 'style':
                self.style_attrs += 1
        if tag == 'base':
            self.problems.append('<base> element (not allowed; it would re-root every relative path)')
        if tag == 'link' and 'href' in a:
            rels = set(a.get('rel', '').lower().split())
            if rels & self.LINK_RES:
                self.refs.append(('resource', tag, 'href', a['href']))
            elif rels & self.LINK_HINT:
                self.refs.append(('hint', tag, 'href', a['href']))
        for (t, k) in self.RESOURCE:
            if t == tag and k in a:
                vals = [a[k]]
                if k == 'srcset':
                    vals = [part.strip().split()[0] for part in a[k].split(',') if part.strip()]
                for v in vals:
                    self.refs.append(('resource', tag, k, v))
        if tag == 'a' and 'href' in a:
            self.refs.append(('link', tag, 'href', a['href']))
        if tag == 'form':
            self.refs.append(('form', tag, 'action', a.get('action', '')))


INLINE_SCRIPT_RE = re.compile(r'<script(?P<attrs>(?:\s[^>]*)?)>(?P<body>.*?)</script\s*>', re.S | re.I)


def normalize_newlines(text):
    return text.replace('\r\n', '\n').replace('\r', '\n')


def inline_script_hashes(html_text):
    """sha256 CSP hash-sources of the inline scripts, in document order, computed
    over the element's text exactly as a browser parses it."""
    text = normalize_newlines(html_text)
    # leave comments out, as the browser does
    text_nc = re.sub(r'<!--.*?-->', lambda m: ' ' * len(m.group(0)), text, flags=re.S)
    hashes = []
    for m in INLINE_SCRIPT_RE.finditer(text_nc):
        if re.search(r'\ssrc\s*=', m.group('attrs') or '', re.I):
            continue
        body = text[m.start('body'):m.end('body')]
        hashes.append("'sha256-%s'" % base64.b64encode(hashlib.sha256(body.encode('utf-8')).digest()).decode())
    return hashes


def classify_url(value):
    v = value.strip()
    if not v:
        return 'empty', v
    if v.startswith('#'):
        return 'fragment', v
    low = v.lower()
    if low.startswith('data:'):
        return 'data', v
    if low.startswith('javascript:'):
        return 'javascript', v
    if low.startswith('mailto:') or low.startswith('tel:'):
        return 'mail', v
    if re.match(r'^[a-z][a-z0-9+.-]*:', low) or v.startswith('//'):
        return 'external', v
    return 'local', v


def resolve_local(base_dir_url, value):
    path = value.split('#', 1)[0].split('?', 1)[0]
    if not path.startswith('/'):
        path = posixpath.join(base_dir_url, path)
    norm = posixpath.normpath(path)
    if path.endswith('/') and norm != '/':
        norm += '/'
    return norm


CSS_URL_RE = re.compile(r'url\(\s*(?P<q>["\']?)(?P<u>.*?)(?P=q)\s*\)', re.S | re.I)
CSS_IMPORT_RE = re.compile(r'@import\s+(?:url\()?\s*["\']?(?P<u>[^"\')\s;]+)', re.I)


def scan_site(repo):
    """Returns (problems, info, hashes, files)."""
    problems, info = [], []
    try:
        files = site_files(repo)
    except (ValueError, OSError) as e:
        return ['site: %s' % e], info, [], []
    names = [r for r, _ in files]
    byrel = dict(files)
    for top in TOP_FILES:
        if top not in byrel:
            problems.append('site: %s is missing' % top)
    for r in names:
        if '/' not in r:
            if r not in TOP_FILES:
                problems.append('site: %s would never be served (only %s and fonts/ are)' % (r, ', '.join(TOP_FILES)))
        else:
            first, rest = r.split('/', 1)
            if first != 'fonts':
                problems.append('site: %s would never be served (only fonts/ is served below the top)' % r)
            elif not rest.lower().endswith(FONT_EXTS):
                problems.append('site: %s has a type the fonts location is not declared for (%s)' % (r, ' '.join(FONT_EXTS)))
        if expected_type(r) is None:
            problems.append('site: %s has no declared content type' % r)
    if not any(r.startswith('fonts/') and r.endswith('.woff2') for r in names):
        problems.append('site: no font under fonts/ (the act checks at least one .woff2)')
    hashes = []
    if 'index.html' in byrel:
        raw = read_bytes(byrel['index.html'])
        try:
            html = raw.decode('utf-8')
        except UnicodeDecodeError:
            return problems + ['index.html is not UTF-8'], info, [], files
        if not re.search(r'<meta\s+charset=["\']?utf-8', html, re.I):
            problems.append('index.html: no <meta charset="utf-8">')
        scan = PageScan()
        scan.feed(normalize_newlines(html))
        scan.close()
        problems.extend('index.html: ' + p for p in scan.problems)
        hashes = inline_script_hashes(html)
        if len(hashes) != scan.inline_scripts:
            problems.append('index.html: %d inline scripts parsed but %d hashed' % (scan.inline_scripts, len(hashes)))
        info.append('index.html: %d inline script(s), %d <style> element(s), %d style attribute(s)'
                    % (len(hashes), scan.style_elems, scan.style_attrs))
        for kind, tag, attr, value in scan.refs:
            cls, v = classify_url(value)
            if kind == 'link':
                if cls == 'local':
                    p = resolve_local('/', v)
                    info.append('index.html: link <a href="%s"> -> %s' % (v, 'the new page' if url_to_site(p) else 'not the page\'s: a 301 to "/" (D467)'))
                continue
            if kind == 'hint':
                if cls == 'external':
                    info.append('index.html: WARNING a %s hint to %s (harmless under the CSP, but it opens a connection)' % (tag, v))
                continue
            if kind == 'form':
                if cls == 'external':
                    problems.append('index.html: <form action="%s"> is blocked by form-action \'self\'' % v)
                continue
            if cls in ('fragment', 'empty'):
                continue
            if cls == 'data':
                if tag in ('img', 'link', 'image', 'source', 'video', 'input'):
                    continue
                problems.append('index.html: data: URL in <%s %s> (the CSP allows data: for images only)' % (tag, attr))
                continue
            if cls == 'external':
                problems.append('index.html: <%s %s="%s"> loads from another origin (the CSP allows none)' % (tag, attr, v))
                continue
            if cls in ('javascript', 'mail'):
                problems.append('index.html: <%s %s="%s"> is not a loadable resource' % (tag, attr, v))
                continue
            p = resolve_local('/', v)
            f = url_to_site(p)
            if f is None:
                problems.append('index.html: <%s %s="%s"> resolves to %s, which the new locations do not serve' % (tag, attr, v, p))
            elif f not in byrel:
                problems.append('index.html: <%s %s="%s"> -> %s does not exist in the site' % (tag, attr, v, f))
    css_files = [r for r in names if r.endswith('.css')]
    for r in css_files:
        text = read_bytes(byrel[r]).decode('utf-8', 'replace')
        text = re.sub(r'/\*.*?\*/', ' ', text, flags=re.S)
        base = '/' + (posixpath.dirname(r) + '/' if '/' in r else '')
        refs = [m.group('u') for m in CSS_URL_RE.finditer(text)] + [m.group('u') for m in CSS_IMPORT_RE.finditer(text)]
        n_local = 0
        for u in refs:
            cls, v = classify_url(u)
            if cls in ('fragment', 'empty'):
                continue
            if cls == 'data':
                if not v.lower().startswith('data:image/'):
                    problems.append('%s: data: URL that is not an image (font-src allows no data:)' % r)
                continue
            if cls != 'local':
                problems.append('%s: url(%s) loads from another origin (the CSP allows none)' % (r, v))
                continue
            p = resolve_local(base, v)
            f = url_to_site(p)
            n_local += 1
            if f is None:
                problems.append('%s: url(%s) resolves to %s, which the new locations do not serve' % (r, v, p))
            elif f not in byrel:
                problems.append('%s: url(%s) -> %s does not exist in the site' % (r, v, f))
        info.append('%s: %d local url() reference(s), all served' % (r, n_local) if not any(x.startswith(r + ':') for x in problems)
                    else '%s: %d local url() reference(s)' % (r, n_local))
    if 'site.js' in byrel:
        js = read_bytes(byrel['site.js']).decode('utf-8', 'replace')
        for pat, why in ((r'\beval\s*\(', 'eval('), (r'\bnew\s+Function\s*\(', 'new Function('),
                         (r'\bset(?:Timeout|Interval)\s*\(\s*["\']', 'a string timer')):
            if re.search(pat, js):
                problems.append('site.js: uses %s, which script-src without \'unsafe-eval\' blocks' % why)
        for pat, why in ((r'\bnew\s+Worker\s*\(', 'new Worker('), (r'\bfetch\s*\(', 'fetch('),
                         (r'XMLHttpRequest', 'XMLHttpRequest'), (r'\bWebSocket\s*\(', 'WebSocket('),
                         (r'\bimport\s*\(', 'import(')):
            if re.search(pat, js):
                info.append('site.js: uses %s (allowed to the same origin only)' % why)
        if re.search(r'\.style\.cssText\s*=|setAttribute\(\s*["\']style', js):
            info.append("site.js: sets inline styles (style.cssText): style-src keeps 'unsafe-inline'")
    return problems, info, hashes, files


def csp_for(hashes):
    return CSP_TEMPLATE.format(hashes=''.join(' ' + h for h in hashes))


def vhost_csp(qf_bytes):
    """The CSP values in quillfront (every add_header Content-Security-Policy line), as a set."""
    return set(re.findall(r'add_header Content-Security-Policy "([^"]*)" always;', qf_bytes.decode('utf-8', 'replace')))


def check_site(repo, quiet=False):
    """(problems, hashes, files, rendered quillfront or None)."""
    problems, info, hashes, files = scan_site(repo)
    rendered = None
    if not problems:
        try:
            base = read_bytes(rel(repo, BASELINE_REL))
            tmpl = read_bytes(rel(repo, TEMPLATE_REL))
            rendered, _ = render_quillfront(base, tmpl, csp_for(hashes))
        except (ValueError, OSError, UnicodeDecodeError) as e:
            problems.append('cannot render %s: %s' % (QUILLFRONT_REL, e))
    qf_path = rel(repo, QUILLFRONT_REL)
    if not os.path.isfile(qf_path):
        problems.append('%s is missing (run "frontdeploy.py render-vhost --repo . --write")' % QUILLFRONT_REL)
    elif rendered is not None:
        have = read_bytes(qf_path)
        if have != rendered:
            problems.append('%s is stale for this site and baseline: run "frontdeploy.py render-vhost --repo . --write"'
                            % QUILLFRONT_REL)
        csps = vhost_csp(have)
        if csps != {csp_for(hashes)}:
            problems.append('%s does not carry exactly this page\'s CSP on every location' % QUILLFRONT_REL)
        for h in hashes:
            if not all(h in c for c in csps):
                problems.append('%s\'s CSP lacks the inline script hash %s' % (QUILLFRONT_REL, h))
    if not quiet:
        for line in info:
            out('  · ' + line)
        for p in problems:
            out('  🔴 ' + p)
        if not problems:
            out('  🟢 the site, its references and %s agree (%d files; CSP: %s)' % (QUILLFRONT_REL, len(files), csp_for(hashes)))
    return problems, hashes, files, rendered


# ---------------------------------------------------------------------------
# CPT Studio's installer pins the quillmd vhost (its coupling invariant)
# ---------------------------------------------------------------------------

CPT_PIN_RE = re.compile(r"^(QUILLMD_VHOST_(?:AFTER|BEFORE)) = '([0-9a-f]{64})'$", re.M)


def cpt_pins(repo):
    """{'QUILLMD_VHOST_AFTER': sha, 'QUILLMD_VHOST_BEFORE': sha} from the checkout's
    cpt-studio/ops/install.py. Raises ValueError unless each is assigned exactly once."""
    p = rel(repo, CPT_INSTALL_REL)
    text = read_bytes(p).decode('utf-8', 'replace')
    found = {}
    for name, val in CPT_PIN_RE.findall(text):
        found.setdefault(name, []).append(val)
    pins = {}
    for name in ('QUILLMD_VHOST_AFTER', 'QUILLMD_VHOST_BEFORE'):
        vals = found.get(name, [])
        if len(vals) != 1:
            raise ValueError('%s assigns %s %d time(s) (expected exactly 1)' % (CPT_INSTALL_REL, name, len(vals)))
        pins[name] = vals[0]
    return pins


# ---------------------------------------------------------------------------
# The manifest the declaration pins
# ---------------------------------------------------------------------------


def program_files(repo):
    files = [DEPLOY_REL + '/act.sh', DEPLOY_REL + '/steps.sh', DEPLOY_REL + '/frontdeploy.py']
    rdir = rel(repo, ROOT_REL)
    if os.path.isdir(rdir):
        files += sorted(ROOT_REL + '/' + n for n in os.listdir(rdir) if n.endswith('.sh'))
    return files


def build_manifest(repo):
    problems, hashes, files, rendered = check_site(repo, quiet=True)
    if problems:
        raise ValueError('check-site fails: ' + '; '.join(problems))
    base = read_bytes(rel(repo, BASELINE_REL))
    pins = cpt_pins(repo)
    if sha256(base) != pins['QUILLMD_VHOST_AFTER']:
        raise ValueError('%s (sha256 %s) is not the state %s pins as QUILLMD_VHOST_AFTER (%s)'
                         % (BASELINE_REL, sha256(base)[:12], CPT_INSTALL_REL, pins['QUILLMD_VHOST_AFTER'][:12]))
    qf = read_bytes(rel(repo, QUILLFRONT_REL))
    tmpl = read_bytes(rel(repo, TEMPLATE_REL))
    lines = [MANIFEST_HEAD]

    def row(kind, data, label):
        lines.append('%-15s sha256=%s bytes=%d %s' % (kind, sha256(data), len(data), label))

    row('quillmd-vhost', base, '%s, never written (= %s = %s QUILLMD_VHOST_AFTER)' % (LIVE_VHOST, BASELINE_REL, CPT_INSTALL_REL))
    row('quillfront', qf, '%s (= %s)' % (QF_FILE, QUILLFRONT_REL))
    lines.append('%-15s %s -> %s' % ('quillfront-link', QF_LINK, QF_LINK_TARGET))
    row('template', tmpl, TEMPLATE_REL)
    lines.append('%-15s %s' % ('csp', csp_for(hashes)))
    for w in expected_nginx_t_additions(qf):
        lines.append('%-15s %s' % ('nginx-t-adds', w))
    for p in program_files(repo):
        row('program', read_bytes(rel(repo, p)), p)
    tree_lines = []
    for r, p in files:
        data = read_bytes(p)
        row('site', data, r)
        tree_lines.append('%s  %s\n' % (sha256(data), r))
    lines.append('%-15s %d' % ('site-files', len(files)))
    lines.append('%-15s sha256=%s' % ('site-tree', sha256(''.join(tree_lines).encode())))
    return lines


def site_tree_of(pairs):
    """The site-tree sha256 of [(relpath, sha256)]: the sha256 of "<sha256>  <relpath>\\n" per file, in
    relpath order (the formula of the manifest's site-tree row)."""
    return sha256(''.join('%s  %s\n' % (s, r) for r, s in sorted(pairs)).encode())


def release_name(tree_sha):
    """The update act names a release by its content: the first 12 hex digits of its site-tree sha256."""
    return tree_sha[:12]


def update_program_files(repo):
    """Every file the update act runs: itself, steps.sh, this helper, the root steps, and scripts/check-cotenants.sh
    (a PRE refusal and a POST rollback trigger: a program the act runs is a program its manifest pins)."""
    files = [DEPLOY_REL + '/act-update.sh', DEPLOY_REL + '/steps.sh', DEPLOY_REL + '/frontdeploy.py']
    rdir = rel(repo, ROOT_REL)
    if os.path.isdir(rdir):
        files += sorted(ROOT_REL + '/' + n for n in os.listdir(rdir) if n.endswith('.sh'))
    return files + [COTENANTS_REL]


def build_update_manifest(repo):
    """The update act's manifest: what it must find installed and never writes (the quillmd vhost, quillfront
    and its link, the CSP they carry), the release it creates (named by the site's content), the program that
    ships it and every byte of the site. check-site must pass, so the checkout's quillfront is the rendering
    of this site's CSP: an inline script changed since the installed quillfront moves that CSP, and the act
    then refuses (the installed file differs from this row) instead of shipping a page its CSP blocks."""
    problems, hashes, files, rendered = check_site(repo, quiet=True)
    if problems:
        raise ValueError('check-site fails: ' + '; '.join(problems))
    base = read_bytes(rel(repo, BASELINE_REL))
    pins = cpt_pins(repo)
    if sha256(base) != pins['QUILLMD_VHOST_AFTER']:
        raise ValueError('%s (sha256 %s) is not the state %s pins as QUILLMD_VHOST_AFTER (%s)'
                         % (BASELINE_REL, sha256(base)[:12], CPT_INSTALL_REL, pins['QUILLMD_VHOST_AFTER'][:12]))
    qf = read_bytes(rel(repo, QUILLFRONT_REL))
    tmpl = read_bytes(rel(repo, TEMPLATE_REL))
    lines = [UPDATE_MANIFEST_HEAD]

    def row(kind, data, label):
        lines.append('%-15s sha256=%s bytes=%d %s' % (kind, sha256(data), len(data), label))

    row('quillmd-vhost', base, '%s, never written (= %s = %s QUILLMD_VHOST_AFTER)' % (LIVE_VHOST, BASELINE_REL, CPT_INSTALL_REL))
    row('quillfront', qf, '%s, installed, never written: the live file must be these bytes (= %s)' % (QF_FILE, QUILLFRONT_REL))
    lines.append('%-15s %s -> %s, never written' % ('quillfront-link', QF_LINK, QF_LINK_TARGET))
    row('template', tmpl, TEMPLATE_REL)
    lines.append('%-15s %s' % ('csp', csp_for(hashes)))
    data = [(r, read_bytes(p)) for r, p in files]
    tree = site_tree_of([(r, sha256(d)) for r, d in data])
    lines.append('%-15s %s/releases/%s (new; named by the first 12 hex digits of the site-tree sha256 below)'
                 % ('release', WEB_BASE, release_name(tree)))
    for p in update_program_files(repo):
        row('program', read_bytes(rel(repo, p)), p)
    for r, d in data:
        row('site', d, r)
    lines.append('%-15s %d' % ('site-files', len(files)))
    lines.append('%-15s sha256=%s' % ('site-tree', tree))
    return lines


MANIFEST_KINDS = {'first': (MANIFEST_HEAD, build_manifest), 'update': (UPDATE_MANIFEST_HEAD, build_update_manifest)}


def manifest_block(lines):
    return '\n'.join([MANIFEST_BEGIN, '```text'] + lines + ['```', MANIFEST_END])


def declared_manifest(decl_text):
    b = decl_text.find(MANIFEST_BEGIN)
    e = decl_text.find(MANIFEST_END)
    if b < 0 or e < 0 or e < b or decl_text.count(MANIFEST_BEGIN) != 1 or decl_text.count(MANIFEST_END) != 1:
        raise ValueError('the declaration has no single manifest block (%s ... %s)' % (MANIFEST_BEGIN, MANIFEST_END))
    body = decl_text[b + len(MANIFEST_BEGIN):e].strip('\n').split('\n')
    body = [l for l in body if not l.startswith('```')]
    return body


def cmd_manifest(a):
    try:
        lines = MANIFEST_KINDS[getattr(a, 'kind', None) or 'first'][1](a.repo)
    except (ValueError, OSError) as e:
        out('🔴 manifest: %s' % e)
        return 1
    block = manifest_block(lines)
    if a.write_declaration:
        with open(a.write_declaration, encoding='utf-8') as f:
            text = f.read()
        b = text.find(MANIFEST_BEGIN)
        e = text.find(MANIFEST_END)
        if b < 0 or e < 0 or text.count(MANIFEST_BEGIN) != 1 or text.count(MANIFEST_END) != 1:
            out('🔴 %s has no single manifest block to replace' % a.write_declaration)
            return 1
        new = text[:b] + block + text[e + len(MANIFEST_END):]
        with open(a.write_declaration, 'w', encoding='utf-8') as f:
            f.write(new)
        out('manifest written into %s (%d lines)' % (a.write_declaration, len(lines)))
    else:
        out(block)
    return 0


def cmd_check_decl(a):
    try:
        with open(a.declaration, encoding='utf-8') as f:
            text = f.read()
    except OSError as e:
        out('🔴 cannot read the declaration: %s' % e)
        return 1
    if '{{' in text:
        out('🔴 the declaration still carries a {{PLACEHOLDER}}: fill it before the act')
        return 1
    kind = getattr(a, 'kind', None) or 'first'
    head, build = MANIFEST_KINDS[kind]
    try:
        declared = declared_manifest(text)
        computed = build(a.repo)
    except (ValueError, OSError) as e:
        out('🔴 %s' % e)
        return 1
    if not declared or declared[0] != head:
        out('🔴 the declaration\'s manifest begins %r, not %r: it is not a manifest of the kind --kind %s checks'
            % (declared[0] if declared else '', head, kind))
        return 1
    if declared == computed:
        out('🟢 the declaration\'s manifest equals this checkout, line for line (%d lines)' % len(computed))
        return 0
    out('🔴 the declaration\'s manifest differs from this checkout:')
    for line in difflib.unified_diff(declared, computed, 'declared', 'checkout', lineterm='', n=0):
        out('   ' + line)
    return 1


# ---------------------------------------------------------------------------
# render-vhost / cpt-pin / listing commands
# ---------------------------------------------------------------------------


def cmd_render_vhost(a):
    problems, info, hashes, files = scan_site(a.repo)
    if problems:
        for p in problems:
            out('🔴 ' + p)
        return 1
    try:
        vhost = read_bytes(a.vhost_in) if a.vhost_in else read_bytes(rel(a.repo, BASELINE_REL))
        tmpl = read_bytes(rel(a.repo, TEMPLATE_REL))
        new, notes = render_quillfront(vhost, tmpl, csp_for(hashes))
    except (ValueError, OSError, UnicodeDecodeError) as e:
        out('🔴 render-vhost: %s' % e)
        return 1
    out('  quillmd vhost in: sha256=%s bytes=%d (%s)' % (sha256(vhost), len(vhost), a.vhost_in or BASELINE_REL))
    for n in notes:
        out('  · ' + n)
    out('  quillfront     : sha256=%s bytes=%d' % (sha256(new), len(new)))
    if a.expect_vhost and sha256(vhost) != a.expect_vhost:
        out('🔴 the quillmd vhost read is not %s' % a.expect_vhost)
        return 1
    qf_path = rel(a.repo, QUILLFRONT_REL)
    if a.write:
        with open(qf_path, 'wb') as f:
            f.write(new)
        out('  wrote %s' % QUILLFRONT_REL)
    elif not os.path.isfile(qf_path) or read_bytes(qf_path) != new:
        out('🔴 the rendering differs from %s' % QUILLFRONT_REL)
        return 1
    else:
        out('  🟢 equals %s byte for byte' % QUILLFRONT_REL)
    return 0


def cmd_cpt_pin(a):
    try:
        pins = cpt_pins(a.repo)
    except (ValueError, OSError) as e:
        out('🔴 cpt-pin: %s' % e)
        return 1
    for k in ('QUILLMD_VHOST_AFTER', 'QUILLMD_VHOST_BEFORE'):
        out('%s %s' % (k, pins[k]))
    return 0


LISTING_RE = re.compile(r'^(?P<t>[DFLX]) (?P<mode>\S+) (?P<uid>\S+) (?P<gid>\S+) (?P<sha>\S+) (?P<path>.+)$')


def cmd_verify_listing(a):
    try:
        files = site_files(a.repo)
    except (ValueError, OSError) as e:
        out('🔴 %s' % e)
        return 1
    want_f = {r: sha256(read_bytes(p)) for r, p in files}
    want_d = set()
    for r in want_f:
        parts = r.split('/')[:-1]
        for i in range(1, len(parts) + 1):
            want_d.add('/'.join(parts[:i]))
    got_f, got_d, problems = {}, set(), []
    text = read_bytes(a.listing).decode('utf-8', 'replace')
    for line in text.splitlines():
        if not line.strip() or not line[0] in 'DFLX' or not LISTING_RE.match(line):
            continue
        m = LISTING_RE.match(line)
        t, path = m.group('t'), m.group('path')
        if t in 'LX':
            problems.append('not a file or directory: %s' % path)
            continue
        if m.group('uid') != '0' or m.group('gid') != '0':
            problems.append('%s is owned %s:%s, not root:root' % (path, m.group('uid'), m.group('gid')))
        if t == 'D':
            got_d.add(path)
            if m.group('mode') != '755':
                problems.append('directory %s has mode %s, not 755' % (path, m.group('mode')))
        else:
            got_f[path] = m.group('sha')
            if m.group('mode') != '644':
                problems.append('file %s has mode %s, not 644' % (path, m.group('mode')))
    for r in sorted(set(want_f) | set(got_f)):
        if r not in got_f:
            problems.append('missing: %s' % r)
        elif r not in want_f:
            problems.append('extra: %s' % r)
        elif got_f[r] != want_f[r]:
            problems.append('sha256 differs: %s' % r)
    for d in sorted(want_d ^ got_d):
        problems.append('directory %s: %s' % (d, 'missing' if d in want_d else 'extra'))
    if a.root_line:
        m = re.search(r'^ROOT (\S+) (\S+) (\S+)$', text, re.M)
        if not m or m.groups() != ('755', '0', '0'):
            problems.append('the release directory itself is not 755 root:root (%s)' % (' '.join(m.groups()) if m else 'unread',))
    for p in problems:
        out('  🔴 ' + p)
    if problems:
        return 1
    out('  🟢 %d files, every sha256 equal to the checkout; %d directories; dirs 755, files 644, root:root'
        % (len(got_f), len(got_d)))
    return 0


def parse_release_listing(text):
    """A release directory's listing as root/list.sh (or a stage step) prints it: its ROOT line, every file
    and directory (mode, owner, sha256), anything else, whether it ended (LIST-DONE / STAGE-LISTED), and the
    CURRENT line if any."""
    st = {'root': None, 'files': {}, 'dirs': {}, 'other': [], 'done': False, 'current': None, 'fail': []}
    for line in text.splitlines():
        if line in ('LIST-DONE', 'STAGE-LISTED'):
            st['done'] = True
            continue
        if line.startswith(('LIST-FAIL', 'STAGE-FAIL')):
            st['fail'].append(line)
            continue
        m = re.match(r'^ROOT (\S+) (\S+) (\S+)$', line)
        if m:
            st['root'] = m.groups()
            continue
        m = re.match(r'^CURRENT (\S+)', line)
        if m:
            st['current'] = m.group(1)
            continue
        if not line or line[0] not in 'DFLX' or line[1:2] != ' ':
            continue
        m = LISTING_RE.match(line)
        if not m:
            st['other'].append(line)
            continue
        t, path = m.group('t'), m.group('path')
        if t == 'F':
            st['files'][path] = (m.group('mode'), m.group('uid'), m.group('gid'), m.group('sha'))
        elif t == 'D':
            st['dirs'][path] = (m.group('mode'), m.group('uid'), m.group('gid'))
        else:
            st['other'].append(line)
    return st


def release_problems(st):
    """What makes a release listing unusable as a release nginx serves (and a rollback swaps back to)."""
    p = list(st['fail'])
    if not st['done']:
        p.append('the listing did not complete')
    if st['root'] != ('755', '0', '0'):
        p.append('the release directory itself is not 755 root:root (%s)' % (' '.join(st['root']) if st['root'] else 'unread'))
    for path, (mode, uid, gid, _) in sorted(st['files'].items()):
        if (mode, uid, gid) != ('644', '0', '0'):
            p.append('file %s is %s %s:%s, not 644 root:root' % (path, mode, uid, gid))
    for path, (mode, uid, gid) in sorted(st['dirs'].items()):
        if (mode, uid, gid) != ('755', '0', '0'):
            p.append('directory %s is %s %s:%s, not 755 root:root' % (path, mode, uid, gid))
    p.extend('not a file or directory: %s' % line for line in st['other'])
    if 'index.html' not in st['files']:
        p.append('no index.html')
    return p


def listing_tree(st):
    return site_tree_of([(path, f[3]) for path, f in st['files'].items()])


def cmd_release_check(a):
    st = parse_release_listing(read_bytes(a.listing).decode('utf-8', 'replace'))
    problems = release_problems(st)
    for p in problems:
        out('  🔴 ' + p)
    if problems:
        return 1
    out('  🟢 a complete release: %d files and %d directories, root:root, dirs 755, files 644; site-tree sha256 %s%s'
        % (len(st['files']), len(st['dirs']), listing_tree(st), '; current -> %s' % st['current'] if st['current'] else ''))
    return 0


def cmd_same_listing(a):
    x = parse_release_listing(read_bytes(a.a).decode('utf-8', 'replace'))
    y = parse_release_listing(read_bytes(a.b).decode('utf-8', 'replace'))
    problems = []
    for name, st in (('first', x), ('second', y)):
        if not st['done'] or st['fail']:
            problems.append('the %s listing did not complete' % name)
    if x['root'] != y['root']:
        problems.append('the directory itself: %s, then %s' % (x['root'], y['root']))
    for path in sorted(set(x['files']) | set(y['files'])):
        if x['files'].get(path) != y['files'].get(path):
            problems.append('%s: %s, then %s' % (path, x['files'].get(path, 'absent'), y['files'].get(path, 'absent')))
    for path in sorted(set(x['dirs']) | set(y['dirs'])):
        if x['dirs'].get(path) != y['dirs'].get(path):
            problems.append('directory %s: %s, then %s' % (path, x['dirs'].get(path, 'absent'), y['dirs'].get(path, 'absent')))
    for p in problems:
        out('  🔴 ' + p)
    if problems:
        return 1
    out('  🟢 the same release, file for file: %d files (site-tree sha256 %s), %d directories, modes and owners unchanged'
        % (len(x['files']), listing_tree(x), len(x['dirs'])))
    return 0


# ---------------------------------------------------------------------------
# nginx -t: warnings compared by message
# ---------------------------------------------------------------------------

WARN_RE = re.compile(r'\[(warn|error|crit|alert|emerg)\]')


def nginx_t_lines(text):
    """The warning/error lines of nginx -t, with "file:line" reduced to "file":
    a warning that was there before must not count as new because a line number
    or a pid differs."""
    lines = set()
    for l in text.splitlines():
        m = WARN_RE.search(l)
        if not m:
            continue
        msg = l[m.start():].strip()
        # nginx prints each warning twice: "<date> [warn] <pid>#<tid>: msg" and
        # "nginx: [warn] msg". The pid differs on every run, so it goes too.
        msg = re.sub(r'^\[(\w+)\] \d+#\d+: ', r'[\1] ', msg)
        lines.add(re.sub(r'(/\S+?):\d+\b', r'\1', msg))
    return sorted(lines)


PROTO_RE = re.compile(r'^(\[warn\] protocol options redefined for \S+ in )/etc/nginx/sites-enabled/(quillmd|quillfront)$')
PROTO_AS = '/etc/nginx/sites-enabled/{quillmd|quillfront}'


def nginx_t_counter(text):
    """The distinct warning lines of nginx -t (nginx_t_lines) as a multiset, a protocol-options
    warning naming sites-enabled/quillmd or sites-enabled/quillfront counted under one name:
    quillfront carries the quillmd block's listen lines byte for byte and loads first, so nginx
    names it, not the quillmd vhost, for the same socket (measured). Two such lines stay two."""
    c = {}
    for l in nginx_t_lines(text):
        m = PROTO_RE.match(l)
        k = m.group(1) + PROTO_AS if m else l
        c[k] = c.get(k, 0) + 1
    return c


def nginx_t_delta(before, after, expected_added):
    """(added but not declared, declared but not added, removed), each a sorted list."""
    b, n = nginx_t_counter(before), nginx_t_counter(after)
    exp = {}
    for l in expected_added:
        exp[l] = exp.get(l, 0) + 1
    added = {k: n[k] - b.get(k, 0) for k in n if n[k] > b.get(k, 0)}
    removed = sorted(k for k in b for _ in range(b[k] - n.get(k, 0)) if b[k] > n.get(k, 0))
    unexpected = sorted(k for k in added for _ in range(added[k] - exp.get(k, 0)) if added[k] > exp.get(k, 0))
    missing = sorted(k for k in exp for _ in range(exp[k] - added.get(k, 0)) if exp[k] > added.get(k, 0))
    return unexpected, missing, removed


def cmd_nginx_t_compare(a):
    before = read_bytes(a.before).decode('utf-8', 'replace')
    after = read_bytes(a.after).decode('utf-8', 'replace')
    ok_after = 'test is successful' in after and 'NGINX-T-RC=0' in after
    if not ok_after:
        out('🔴 nginx -t did not pass')
        return 1
    if a.same:
        expected = []
    else:
        try:
            expected = expected_nginx_t_additions(read_bytes(rel(a.repo, QUILLFRONT_REL)))
        except (ValueError, OSError) as e:
            out('🔴 cannot read the declared additions: %s' % e)
            return 2
    b = nginx_t_lines(before)
    unexpected, missing, removed = nginx_t_delta(before, after, expected)
    problems = (['added, not declared: ' + l for l in unexpected] + ['declared, not added: ' + l for l in missing]
                + ['removed: ' + l for l in removed])
    if problems:
        out('🔴 nginx -t passes, but its warnings are not the declared ones:')
        for p in problems:
            out('   ' + p)
        return 1
    if expected:
        out('🟢 nginx -t passes; it adds exactly the %d declared warning(s) to the %d it had, and removes none:'
            % (len(expected), len(b)))
        for l in expected:
            out('   + ' + l)
    else:
        out('🟢 nginx -t passes, with exactly the %d warning(s) it had' % len(b))
    return 0


# ---------------------------------------------------------------------------
# /etc/nginx and every file the configuration names: listings and freshness
# ---------------------------------------------------------------------------
# root/etc-state.sh prints, for every entry under /etc/nginx:
#   E <t> <mode> <uid> <gid> <size> <sha256|-|unreadable> <mtime: 3 words> <ctime: 3 words> <path>
#   E-LINK <path> -> <target>                         (for a symlink)
# and for every file the loaded configuration names (nginx -T: every configuration
# file, every ssl_* file):
#   N <kind> <path>
#   S <L|l> <t> <size> <mtime: 3 words> <ctime: 3 words> <path>   (stat -L and lstat)

TS = r'\d{4}-\d\d-\d\d \d\d:\d\d:\d\d(?:\.\d+)? [+-]\d{4}'
E_RE = re.compile(r'^E (?P<t>\S) (?P<mode>\S+) (?P<uid>\S+) (?P<gid>\S+) (?P<size>\S+) (?P<sha>\S+) '
                  r'(?P<m>' + TS + r') (?P<c>' + TS + r') (?P<path>/.*)$')
LINK_RE = re.compile(r'^E-LINK (?P<path>/\S*) -> (?P<target>.*)$')
N_RE = re.compile(r'^N (?P<kind>\S+) (?P<path>.+)$')
S_RE = re.compile(r'^S (?P<how>[Ll]) (?P<t>\S) (?P<size>\S+) '
                  r'(?P<m>' + TS + r') (?P<c>' + TS + r') (?P<path>/.*)$')


def ts_ns(text):
    """'2026-11-28 16:30:06.735799841 +0000' -> ns since the epoch (UTC offset applied)."""
    m = re.match(r'^(\d{4})-(\d\d)-(\d\d) (\d\d):(\d\d):(\d\d)(?:\.(\d+))? ([+-])(\d\d)(\d\d)$', text)
    if not m:
        raise ValueError('not a stat time: %r' % text)
    y, mo, d, h, mi, s, frac, sign, oh, om = m.groups()
    secs = calendar.timegm((int(y), int(mo), int(d), int(h), int(mi), int(s), 0, 0, 0))
    off = (int(oh) * 3600 + int(om) * 60) * (1 if sign == '+' else -1)
    ns = int((frac or '0').ljust(9, '0')[:9])
    return (secs - off) * 10 ** 9 + ns


def parse_etc_state(text):
    st = {'entries': {}, 'links': {}, 'named': {}, 'stats': {}, 'done': False, 'mode': None, 'dump_rc': None,
          'problems': [], 'unreadable': []}
    for line in text.splitlines():
        if line.startswith('E-UNREADABLE'):
            st['unreadable'].append(line.split(' ', 1)[-1])
        elif line.startswith('ETC-STATE v1 '):
            st['mode'] = line.split()[-1]
        elif line == 'ETC-STATE-DONE':
            st['done'] = True
        elif line.startswith('NGINX-T-DUMP-RC='):
            st['dump_rc'] = line.split('=', 1)[1]
        elif line.startswith('E-LINK '):
            m = LINK_RE.match(line)
            if m:
                st['links'][m.group('path')] = m.group('target')
            else:
                st['problems'].append('unparsed: ' + line)
        elif line.startswith('E '):
            m = E_RE.match(line)
            if not m:
                st['problems'].append('unparsed: ' + line)
                continue
            g = m.groupdict()
            st['entries'][g['path']] = {'t': g['t'], 'mode': g['mode'], 'uid': g['uid'], 'gid': g['gid'],
                                        'size': g['size'], 'sha': g['sha'], 'm': ts_ns(g['m']), 'c': ts_ns(g['c'])}
        elif line.startswith('N '):
            m = N_RE.match(line)
            if m:
                st['named'].setdefault(m.group('path'), set()).add(m.group('kind'))
        elif line.startswith('S '):
            m = S_RE.match(line)
            if not m:
                st['problems'].append('unparsed: ' + line)
                continue
            g = m.groupdict()
            st['stats'][(g['path'], g['how'])] = {'t': g['t'], 'size': g['size'], 'm': ts_ns(g['m']), 'c': ts_ns(g['c'])}
    return st


def entry_key(e, link):
    """What must not change about an entry: a directory's type, mode and owner (its
    size and times move when entries come and go); a file's sha256 too; a link's target."""
    if e['t'] == 'D':
        return ('D', e['mode'], e['uid'], e['gid'])
    if e['t'] == 'L':
        return ('L', e['uid'], e['gid'], link)
    return (e['t'], e['mode'], e['uid'], e['gid'], e['size'], e['sha'])


def describe(e, link):
    if e is None:
        return 'absent'
    if e['t'] == 'L':
        return 'symlink -> %s' % link
    if e['t'] == 'D':
        return 'directory %s %s:%s' % (e['mode'], e['uid'], e['gid'])
    return '%s %s %s:%s %s bytes sha256 %s' % ('file' if e['t'] == 'F' else e['t'], e['mode'], e['uid'], e['gid'],
                                             e['size'], e['sha'][:12])


def cmd_etc_compare(a):
    try:
        pre = parse_etc_state(read_bytes(a.pre).decode('utf-8', 'replace'))
        now = parse_etc_state(read_bytes(a.now).decode('utf-8', 'replace'))
        qf_sha = sha256(read_bytes(rel(a.repo, QUILLFRONT_REL)))
    except (ValueError, OSError) as e:
        out('🔴 cannot read the listings: %s' % e)
        return 2
    for name, st in (('PRE', pre), ('now', now)):
        if not st['done'] or st['problems'] or st['mode'] != 'sha' or st['dump_rc'] != '0' or st['unreadable']:
            out('🔴 the %s listing is incomplete or not a root listing (done=%s mode=%s nginx-T=%s, %d unparsed line(s))'
                % (name, st['done'], st['mode'], st['dump_rc'], len(st['problems'])))
            for p in st['problems'][:5]:
                out('   ' + p)
            return 2
    problems = []
    paths = sorted((set(pre['entries']) | set(now['entries'])) - set(ACT_PATHS))
    for p in paths:
        e1, e2 = pre['entries'].get(p), now['entries'].get(p)
        k1 = entry_key(e1, pre['links'].get(p)) if e1 else None
        k2 = entry_key(e2, now['links'].get(p)) if e2 else None
        if k1 != k2:
            problems.append('%s: %s at PRE, %s now' % (p, describe(e1, pre['links'].get(p)), describe(e2, now['links'].get(p))))
    named = sorted((set(k for k in pre['stats']) | set(k for k in now['stats'])))
    for key in named:
        path, how = key
        if path in ACT_PATHS:
            continue
        s1, s2 = pre['stats'].get(key), now['stats'].get(key)
        if s1 != s2:
            problems.append('%s (%s, named by the configuration): %s at PRE, %s now'
                            % (path, 'its target' if how == 'L' else 'the name itself',
                               'absent' if s1 is None else '%s %s bytes' % (s1['t'], s1['size']),
                               'absent' if s2 is None else '%s %s bytes, changed' % (s2['t'], s2['size'])))
    pre_named = {p for p in pre['named'] if p not in ACT_PATHS}
    now_named = {p for p in now['named'] if p not in ACT_PATHS}
    for p in sorted(pre_named ^ now_named):
        problems.append('%s: named by the configuration %s' % (p, 'at PRE only' if p in pre_named else 'now only'))
    # the act's own two paths
    f, l = now['entries'].get(QF_FILE), now['entries'].get(QF_LINK)
    if a.act == 'present':
        if not f or f['t'] != 'F' or (f['mode'], f['uid'], f['gid'], f['sha']) != ('644', '0', '0', qf_sha):
            problems.append('%s is not the declared file (644 root:root, sha256 %s): %s' % (QF_FILE, qf_sha[:12], describe(f, None)))
        if not l or l['t'] != 'L' or now['links'].get(QF_LINK) != QF_LINK_TARGET:
            problems.append('%s is not the link to %s: %s' % (QF_LINK, QF_LINK_TARGET, describe(l, now['links'].get(QF_LINK))))
        if QF_LINK not in now['named']:
            problems.append('the loaded configuration does not name %s (nginx -T)' % QF_LINK)
    else:
        for p, e in ((QF_FILE, f), (QF_LINK, l)):
            if e is not None:
                problems.append('%s exists: %s' % (p, describe(e, now['links'].get(p))))
    for p in problems:
        out('  🔴 ' + p)
    if problems:
        out('  🔴 /etc/nginx is not as PRE read it, the act\'s own two paths aside (%d difference(s))' % len(problems))
        return 1
    out('  🟢 /etc/nginx: %d entries as PRE read them (sha256, mode, owner, link target), and %d file(s) the '
        'configuration names unchanged; the act\'s two paths %s'
        % (len(paths), len({k[0] for k in named if k[0] not in ACT_PATHS}),
           'present as declared' if a.act == 'present' else 'absent'))
    return 0


def cmd_etc_same(a):
    """The update act writes nothing under /etc/nginx: its listings before and after (etc-state.sh, the same
    mode both times) must be equal in every field of every entry, the times included, and in every link's
    target, and both complete."""
    try:
        pre = parse_etc_state(read_bytes(a.pre).decode('utf-8', 'replace'))
        now = parse_etc_state(read_bytes(a.now).decode('utf-8', 'replace'))
    except (ValueError, OSError) as e:
        out('🔴 cannot read the listings: %s' % e)
        return 2
    for name, st in (('PRE', pre), ('now', now)):
        if not st['done'] or st['problems'] or st['unreadable'] or not st['entries']:
            out('🔴 the %s listing is incomplete (done=%s, %d unparsed line(s), %d unreadable, %d entries)'
                % (name, st['done'], len(st['problems']), len(st['unreadable']), len(st['entries'])))
            return 2
    if pre['mode'] != now['mode']:
        out('🔴 the two listings are not of the same kind (%s, %s)' % (pre['mode'], now['mode']))
        return 2
    problems = []
    for p in sorted(set(pre['entries']) | set(now['entries'])):
        e1, e2 = pre['entries'].get(p), now['entries'].get(p)
        if e1 != e2:
            if e1 and e2:
                what = ', '.join('%s %s -> %s' % (k, fmt_ns(e1[k]) if k in 'mc' else e1[k], fmt_ns(e2[k]) if k in 'mc' else e2[k])
                                 for k in ('t', 'mode', 'uid', 'gid', 'size', 'sha', 'm', 'c') if e1[k] != e2[k])
            else:
                what = 'absent at PRE' if e1 is None else 'absent now'
            problems.append('%s: %s' % (p, what))
    for p in sorted(set(pre['links']) | set(now['links'])):
        if pre['links'].get(p) != now['links'].get(p):
            problems.append('%s: links to %s at PRE, to %s now' % (p, pre['links'].get(p), now['links'].get(p)))
    for k in sorted(set(pre['stats']) | set(now['stats'])):
        if pre['stats'].get(k) != now['stats'].get(k):
            problems.append('%s (named by the configuration): changed' % k[0])
    for p in problems:
        out('  🔴 ' + p)
    if problems:
        out('  🔴 /etc/nginx is not as PRE read it (%d difference(s))' % len(problems))
        return 1
    out('  🟢 /etc/nginx exactly as PRE read it: %d entries, every type, mode, owner, size%s and time unchanged, '
        'every link the same' % (len(now['entries']), ', sha256' if now['mode'] == 'sha' else ''))
    return 0


def read_uptime_ns():
    with open('/proc/uptime') as f:
        up = f.read().split()[0]
    whole, _, frac = up.partition('.')
    return int(whole) * 10 ** 9 + int((frac or '0').ljust(9, '0')[:9])


def worker_start_ns(workers_text):
    """(the oldest running worker's start, ns since the epoch; how many; the master pid). The
    boot time is now minus /proc/uptime (sub-second; /proc/stat's btime is whole seconds),
    and a worker's start is the boot time plus its /proc/<pid>/stat starttime."""
    master, starts = None, []
    for line in workers_text.splitlines():
        m = re.match(r'^MASTER (\d+)$', line)
        if m:
            master = m.group(1)
        m = re.match(r'^WORKER (\d+) running (\d+)$', line)
        if m:
            starts.append(int(m.group(2)))
    if not starts:
        raise ValueError('no running worker with a start time in the listing')
    tck = os.sysconf('SC_CLK_TCK')
    t0 = time.time_ns()
    up = read_uptime_ns()
    t1 = time.time_ns()
    boot = (t0 + t1) // 2 - up
    return boot + min(starts) * 10 ** 9 // tck, len(starts), master


def fmt_ns(ns):
    return time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime(ns // 10 ** 9)) + '.%03dZ' % (ns % 10 ** 9 // 10 ** 6)


def cmd_freshness(a):
    try:
        ws, n, master = worker_start_ns(read_bytes(a.workers).decode('utf-8', 'replace'))
        st = parse_etc_state(read_bytes(a.etc).decode('utf-8', 'replace'))
    except (ValueError, OSError) as e:
        out('🔴 cannot tell: %s' % e)
        return 2
    if not st['done'] or st['problems'] or (st['unreadable'] and st['mode'] == 'sha'):
        out('🔴 cannot tell: the listing is incomplete (%d unparsed line(s), %d unreadable)' % (len(st['problems']), len(st['unreadable'])))
        return 2
    for p in st['unreadable']:
        out('  · not readable as this user (the root listing reads it): %s' % p)
    limit = ws - a.tolerance_ms * 10 ** 6
    late = []
    for p, e in sorted(st['entries'].items()):
        t = max(e['m'], e['c'])
        if t > limit:
            late.append((t, p, 'under /etc/nginx'))
    for (p, how), s in sorted(st['stats'].items()):
        t = max(s['m'], s['c'])
        if t > limit:
            late.append((t, p, 'named by the configuration (%s)' % ('its target' if how == 'L' else 'the name')))
    named_note = ''
    if st['mode'] != 'sha':
        named_note = ' (this listing is not a root one: the files the configuration names outside /etc/nginx were not read)'
    newest = max([max(e['m'], e['c']) for e in st['entries'].values()]
                 + [max(s['m'], s['c']) for s in st['stats'].values()] or [0])
    out('  · the oldest of the master %s\'s %d running workers started %s; the newest change read: %s%s'
        % (master, n, fmt_ns(ws), fmt_ns(newest) if newest else 'none', named_note))
    if late:
        for t, p, why in sorted(late):
            out('  🔴 %s (%s) changed at %s, after the running workers started: a reload now would load it'
                % (p, why, fmt_ns(t)))
        return 1
    out('  🟢 nothing under /etc/nginx and no file the configuration names changed after the running workers '
        'started (%d entries, %d named files; margin %d ms)' % (len(st['entries']), len({k[0] for k in st['stats']}),
                                                               (ws - newest) // 10 ** 6 if newest else 0))
    return 0


# ---------------------------------------------------------------------------
# routes: the server nginx picks, per listen socket and name
# ---------------------------------------------------------------------------


def routes_of(conf_files):
    """conf_files: [(label, text)] in the order nginx loads them. Returns
    {socket: {'default': id, 'names': {name: id}, 'servers': [id...]}} and the
    conflicts [(name, socket, kept id, ignored id)]. An id is '<label>#<n>' (the
    n-th server block of that file). Exact names only; '_' and '' match nothing."""
    socks, conflicts = {}, []
    for label, text in conf_files:
        tree = nginx_tree(text)
        n = 0
        for d in tree:
            if d['name'] == 'http' and d['block'] is not None:
                raise ValueError('%s: an http block (pass only the files that hold server blocks)' % label)
            if d['name'] != 'server' or d['block'] is None:
                continue
            sid = '%s#%d' % (label, n)
            n += 1
            names, listens = server_facts(d)
            if not listens:
                listens = [['80']]
            for la in listens:
                sock = listen_socket(la[0])
                if sock is None:
                    continue
                s = socks.setdefault(sock, {'default': None, 'names': {}, 'servers': [], 'default_server': False})
                if sid not in s['servers']:
                    s['servers'].append(sid)
                if 'default_server' in la[1:] or 'default' in la[1:]:
                    s['default'] = sid
                    s['default_server'] = True
                elif s['default'] is None:
                    s['default'] = sid
                for name in names:
                    if name in ('_', '') or name.startswith('~') or '*' in name or name.startswith('.'):
                        continue
                    name = name.lower()
                    if name in s['names']:
                        if s['names'][name] != sid:
                            conflicts.append((name, sock, s['names'][name], sid))
                    else:
                        s['names'][name] = sid
    return socks, conflicts


def route_delta(conf_dir, confd_dir, qf_bytes, qf_name='quillfront'):
    """nginx's routes for the enabled vhosts (conf.d/*.conf first, then sites-enabled/*, each sorted,
    as nginx.conf includes them) without and with quillfront: (moved [(socket, name, before, after)],
    defaults moved [(socket, before, after)], the routes without, the routes with)."""
    base = []
    if confd_dir and os.path.isdir(confd_dir):
        for fn in sorted(os.listdir(confd_dir)):
            p = os.path.join(confd_dir, fn)
            if fn.endswith('.conf') and os.path.isfile(p):
                base.append(('conf.d/' + fn, read_bytes(p).decode('utf-8', 'replace')))
    enabled = []
    for fn in sorted(os.listdir(conf_dir)):
        p = os.path.join(conf_dir, fn)
        if fn != qf_name and os.path.isfile(p):
            enabled.append((fn, read_bytes(p).decode('utf-8', 'replace')))
    without = base + enabled
    with_qf = base + sorted(enabled + [(qf_name, qf_bytes.decode('utf-8'))], key=lambda t: t[0])
    rb, _ = routes_of(without)
    ra, _ = routes_of(with_qf)
    moved, dmoved = [], []
    for sock in sorted(set(rb) | set(ra)):
        b = rb.get(sock, {'default': None, 'names': {}})
        n = ra.get(sock, {'default': None, 'names': {}})
        if b['default'] != n['default']:
            dmoved.append((sock, b['default'], n['default']))
        for name in sorted(set(b['names']) | set(n['names'])):
            if b['names'].get(name) != n['names'].get(name):
                moved.append((sock, name, b['names'].get(name), n['names'].get(name)))
    return moved, dmoved, rb, ra


def cmd_route_check(a):
    try:
        qf = read_bytes(rel(a.repo, QUILLFRONT_REL))
        moved, dmoved, rb, ra = route_delta(a.conf_dir, a.confd_dir, qf)
        names, socks = quillfront_sockets(qf)
    except (ValueError, OSError, NginxParseError) as e:
        out('🔴 cannot tell: %s' % e)
        return 2
    want = sorted((s, n) for n in TARGET_NAMES for s in socks)
    problems = []
    if sorted((m[0], m[1]) for m in moved) != want:
        problems.append('quillfront would take %s, not exactly %s'
                        % (', '.join('%s on %s' % (m[1], m[0]) for m in moved) or 'nothing', ', '.join('%s on %s' % (n, s) for s, n in want)))
    for m in moved:
        if m[3] != 'quillfront#0' or not str(m[2]).startswith('quillmd#'):
            problems.append('%s on %s would move from %s to %s (expected from the quillmd vhost to quillfront)' % (m[1], m[0], m[2], m[3]))
    for d in dmoved:
        problems.append('the default server of %s would move from %s to %s' % d)
    for s in sorted(rb):
        out('  · %-12s default %-24s %d name(s)' % (s, rb[s]['default'], len(rb[s]['names'])))
    for m in moved:
        out('  · %s on %s: %s -> %s' % (m[1], m[0], m[2], m[3]))
    for p in problems:
        out('  🔴 ' + p)
    if problems:
        return 1
    out('  🟢 with quillfront, exactly %s move from the quillmd vhost to quillfront; no default server moves; '
        'every other name stays where it is' % ' and '.join('%s on %s' % (n, s) for s, n in want))
    return 0


def cmd_routes(a):
    files = []
    for p in a.conf:
        label = os.path.basename(p)
        files.append((label, read_bytes(p).decode('utf-8', 'replace')))
    try:
        socks, conflicts = routes_of(files)
    except (ValueError, NginxParseError) as e:
        out('🔴 %s' % e)
        return 1
    res = {'sockets': {k: {'default': v['default'], 'names': v['names']} for k, v in sorted(socks.items())},
           'conflicts': [list(c) for c in conflicts]}
    out(json.dumps(res, indent=1, sort_keys=True))
    return 0


# ---------------------------------------------------------------------------
# HTTP probes
# ---------------------------------------------------------------------------


class Target:
    def __init__(self):
        self.mode = os.environ.get('ACT_MODE', 'prod')
        self.portmap = {}
        if self.mode == 'test':
            self.addr = os.environ.get('ACT_TEST_ADDR', '127.0.0.1')
            self.addr6 = os.environ.get('ACT_TEST_ADDR6') or None
            self.cafile = os.environ.get('ACT_TEST_CAFILE') or None
            for part in os.environ.get('ACT_TEST_PORTMAP', '').split(','):
                if part.strip():
                    k, v = part.split('=')
                    self.portmap[int(k)] = int(v)
        else:
            self.addr = '127.0.0.1'
            self.addr6 = '::1'
            self.cafile = None
        self.public = self.mode == 'prod'

    def port(self, p):
        return self.portmap.get(p, p)


def fetch(target, scheme, host, path='/', method='GET', port=None, extra=None, max_body=BODY_MAX,
          addr=None, timeout=PROBE_TIMEOUT):
    port = port or (443 if scheme == 'https' else 80)
    r = {'url': '%s://%s%s%s' % (scheme, host, '' if port in (80, 443) else ':%d' % port, path), 'method': method}
    t0 = time.monotonic()
    sock = None
    try:
        sock = socket.create_connection((addr or target.addr, target.port(port) if addr is None else port),
                                        timeout=min(5.0, timeout))
        sock.settimeout(timeout)
        if scheme == 'https':
            ctx = ssl.create_default_context(cafile=target.cafile) if target.cafile else ssl.create_default_context()
            try:
                sock = ctx.wrap_socket(sock, server_hostname=host)
            except ssl.SSLCertVerificationError as e:
                r['error'] = 'tls-verify: %s' % (getattr(e, 'verify_message', '') or e)
                return r
            except (ssl.SSLError, OSError) as e:
                r['error'] = 'tls: %s' % (getattr(e, 'reason', None) or e)
                return r
        hdrs = [('Host', host), ('User-Agent', 'quillmd-front-act/2'), ('Accept', '*/*'), ('Connection', 'close')]
        hdrs += list(extra or [])
        req = '%s %s HTTP/1.1\r\n%s\r\n\r\n' % (method, path, '\r\n'.join('%s: %s' % h for h in hdrs))
        sock.sendall(req.encode('ascii'))
        resp = http.client.HTTPResponse(sock, method=method)
        resp.begin()
        r['status'] = resp.status
        r['headers'] = [[k.lower(), v] for k, v in resp.getheaders()]
        body = b''
        if method != 'HEAD':
            while len(body) <= max_body:
                if time.monotonic() - t0 > timeout:
                    r['error'] = 'timeout reading the body'
                    break
                chunk = resp.read(65536)
                if not chunk:
                    break
                body += chunk
            if len(body) > max_body:
                r['truncated'] = True
                body = body[:max_body]
        r['_body'] = body
        r['body_sha256'] = sha256(body)
        r['body_len'] = len(body)
    except socket.timeout:
        r['error'] = 'timeout'
    except (ConnectionError, OSError) as e:
        r['error'] = 'connect: %s' % (e.__class__.__name__)
    except (http.client.HTTPException, ValueError) as e:
        r['error'] = 'protocol: %s' % e.__class__.__name__
    finally:
        r['ms'] = int((time.monotonic() - t0) * 1000)
        try:
            if sock:
                sock.close()
        except OSError:
            pass
    return r


def hvals(r, name):
    return [v for k, v in r.get('headers', []) if k == name]


def hval(r, name):
    v = hvals(r, name)
    return v[0] if len(v) == 1 else None


def from_caddy(r):
    return any('caddy' in v.lower() for v in hvals(r, 'via'))


def location(r):
    """The Location header resolved against the request URL, as curl's
    %{redirect_url} (and so scripts/check-cotenants.sh) reports it."""
    loc = hval(r, 'location')
    return urllib.parse.urljoin(r['url'], loc) if loc else None


def brief(r):
    if 'error' in r and 'status' not in r:
        return 'error(%s)' % r['error']
    s = '%s' % r.get('status')
    loc = location(r)
    if loc:
        s += ' -> ' + loc
    s += ' via-caddy' if from_caddy(r) else ''
    return s


class Checks:
    def __init__(self, deadline):
        self.rows = []
        self.deadline = deadline
        self.failed = False

    def left(self):
        return self.deadline - time.monotonic()

    def add(self, cid, ok, observed, expected, detail=''):
        self.rows.append({'id': cid, 'ok': bool(ok), 'observed': observed, 'expected': expected, 'detail': detail})
        mark = '🟢' if ok else '🔴'
        out('  %s %-46s %s%s' % (mark, cid, observed, ('' if ok else '   (expected: %s)' % expected)))
        if detail and not ok:
            out('       ' + detail)
        if not ok:
            self.failed = True
        return ok

    def out_of_time(self):
        if self.left() <= 0:
            self.add('deadline', False, 'the phase\'s time budget ran out', 'every check inside the budget')
            return True
        return False


def check_page_answer(c, cid, r, data, relpath, extra_note=''):
    """The new page's answer: status, bytes, type, cache, the security headers, not Caddy."""
    problems = []
    if r.get('status') != 200:
        return c.add(cid, False, brief(r), '200 from host nginx')
    if from_caddy(r):
        problems.append('came through Caddy (via: %s)' % ', '.join(hvals(r, 'via')))
    if r.get('body_sha256') != sha256(data) or r.get('truncated'):
        problems.append('body sha256 %s != %s' % (str(r.get('body_sha256'))[:16], sha256(data)[:16]))
    ct = hvals(r, 'content-type')
    if ct != [expected_type(relpath)]:
        problems.append('content-type %r != %r' % (ct, expected_type(relpath)))
    cc = hvals(r, 'cache-control')
    if cc != [expected_cache(relpath)]:
        problems.append('cache-control %r != %r' % (cc, expected_cache(relpath)))
    for name, value in c.sec:
        got = hvals(r, name)
        if got != [value]:
            problems.append('%s %r != [%r]' % (name, got, value))
    return c.add(cid, not problems, '200, %d bytes, sha256 %s…%s' % (r.get('body_len', 0), str(r.get('body_sha256'))[:12], extra_note),
                 '200, the checkout\'s bytes, the declared headers', '; '.join(problems))


def check_old(c, cid, r, status, ctype_prefix=None):
    ok = r.get('status') == status and from_caddy(r)
    if ok and ctype_prefix:
        ok = (hval(r, 'content-type') or '').lower().startswith(ctype_prefix)
    return c.add(cid, ok, brief(r) + (' ' + (hval(r, 'content-type') or '') if ctype_prefix else ''),
                 '%s from the old site (via Caddy)%s' % (status, ' ' + ctype_prefix if ctype_prefix else ''))


# The old site's paths the POST checks (D467): its pages, and an asset PRE finds on /privacy
OLD_PAGES = ('/privacy', '/terms', '/pricing', '/hipaa')


def check_redirect_home(c, cid, r, host):
    """An old site's path after D467: 301 from host nginx (not via Caddy), Location exactly "/" (or
    "https://<host>/"), cache-control no-cache, and the declared security headers."""
    if r.get('status') != 301:
        return c.add(cid, False, brief(r), '301 -> / from host nginx (D467)')
    problems = []
    locs = hvals(r, 'location')
    if locs not in (['/'], ['https://%s/' % host]):
        problems.append('location %r is not "/" (or "https://%s/")' % (locs, host))
    if from_caddy(r):
        problems.append('came through Caddy (via: %s)' % ', '.join(hvals(r, 'via')))
    cc = hvals(r, 'cache-control')
    if cc != [CACHE_NO]:
        problems.append('cache-control %r != %r' % (cc, CACHE_NO))
    for name, value in c.sec:
        got = hvals(r, name)
        if got != [value]:
            problems.append('%s %r != [%r]' % (name, got, value))
    return c.add(cid, not problems, '301, location %s' % (locs[0] if len(locs) == 1 else locs),
                 '301, location "/" (or "https://%s/"), from host nginx, the declared headers' % host, '; '.join(problems))


def derive_cotenants(conf_dir):
    """(scheme, port, name, file) for every named host every enabled vhost serves."""
    rows, notes = [], []
    for fn in sorted(os.listdir(conf_dir)):
        p = os.path.join(conf_dir, fn)
        if not os.path.isfile(p):
            continue
        text = read_bytes(p).decode('utf-8', 'replace')
        try:
            tree = nginx_tree(text)
        except NginxParseError as e:
            raise ValueError('cannot parse %s: %s' % (fn, e))
        for d in tree:
            if d['name'] != 'server' or d['block'] is None:
                continue
            names, listens = server_facts(d)
            for la in listens:
                if not la:
                    continue
                m = re.match(r'^(?:(?P<a>\[[^\]]*\]|[^:\[\]]+):)?(?P<p>\d+)$', la[0])
                if not m:
                    notes.append('%s: listen %s not understood, not probed' % (fn, la[0]))
                    continue
                a_ = m.group('a') or ''
                if a_ and a_ not in ('*', '0.0.0.0', '[::]'):
                    notes.append('%s: listen %s is not a public wildcard, not probed' % (fn, la[0]))
                    continue
                scheme = 'https' if 'ssl' in la[1:] else 'http'
                for n in names:
                    if n in ('_', '') or n.startswith('~') or '*' in n:
                        continue
                    rows.append((scheme, int(m.group('p')), n, fn))
    seen, uniq = set(), []
    for row in rows:
        k = row[:3]
        if k not in seen:
            seen.add(k)
            uniq.append(row)
    return uniq, notes


def cotenant_key(row):
    scheme, port, name, _ = row
    return '%s://%s:%d/' % (scheme, name, port)


def probe_cotenants(target, rows, c, compare=None, label='co-tenant'):
    snap = {}
    for row in rows:
        scheme, port, name, fn = row
        if scheme == 'https' and port == 443 and name in PAGE_HOSTS:
            continue  # its "/" is what changes; checked by the page rows
        if c.out_of_time():
            break
        key = cotenant_key(row)
        r = fetch(target, scheme, name, '/', port=port, max_body=COTENANT_BODY_MAX)
        got = brief(r)
        if compare is not None:
            want = compare.get(key)
            tries = 1
            while want is not None and got != want and tries < 4 and c.left() > 8:
                time.sleep(3)
                r = fetch(target, scheme, name, '/', port=port, max_body=COTENANT_BODY_MAX)
                got = brief(r)
                tries += 1
            snap[key] = got
            c.add('%s %s' % (label, key), got == want, got + ('' if tries == 1 else ' (after %d tries)' % tries),
                  want if want is not None else '(not in the PRE snapshot)', 'served by %s' % fn)
        else:
            snap[key] = got
            out('  ·  %-46s %s   (%s)' % ('%s %s' % (label, key), got, fn))
    return snap


def probe_quillmd_hosts(target, c):
    """QuillMD's other hosts, as scripts/check-cotenants.sh reads them, and the five :80 redirects."""
    out('  -- QuillMD\'s other hosts (the rows of scripts/check-cotenants.sh, and the :80 redirects)')
    fixed = [
        ('https', 'pro.quillmd.com', lambda r: r.get('status') == 410 and b'MedDoc Pro was decommissioned' in (r.get('_body') or b''), '410 with the decommission text'),
        ('https', 'app.quillmd.com', lambda r: r.get('status') == 302, '302'),
        ('https', 'admin.quillmd.com', lambda r: r.get('status') == 302 and location(r) == 'https://admin.quillmd.com/login/', '302 -> https://admin.quillmd.com/login/'),
    ]
    for scheme, h, pred, want in fixed:
        r = fetch(target, scheme, h, '/')
        c.add('%s://%s/' % (scheme, h), pred(r), brief(r), want)
    for h in ('quillmd.com', 'www.quillmd.com', 'app.quillmd.com', 'admin.quillmd.com', 'pro.quillmd.com'):
        r = fetch(target, 'http', h, '/')
        c.add('http://%s/' % h, r.get('status') == 301 and location(r) == 'https://%s/' % h, brief(r), '301 -> https://%s/' % h)


def first_old_css(body):
    m = re.search(rb'href="(/_next/static/[^"?#]+\.css)"', body or b'')
    return m.group(1).decode() if m else None


def run_probe(a):
    target = Target()
    deadline = time.monotonic() + a.deadline_secs
    c = Checks(deadline)
    problems, hashes, files, _ = check_site(a.repo, quiet=True)
    if problems:
        out('🔴 the site does not pass check-site; the probes cannot be judged: ' + '; '.join(problems))
        return 2
    delay = os.environ.get('ACT_TEST_PROBE_DELAY_' + a.phase.upper()) if target.mode == 'test' else None
    if delay:
        out('  [test] the probe sleeps %s s first (ACT_TEST_PROBE_DELAY_%s)' % (delay, a.phase.upper()))
        time.sleep(float(delay))
    c.sec = SEC_FIXED + [('content-security-policy', csp_for(hashes))]
    data = {r: read_bytes(p) for r, p in files}
    index = data['index.html']
    font = sorted(r for r in data if r.startswith('fonts/') and r.endswith('.woff2'))[0]
    try:
        cot_rows, notes = derive_cotenants(a.conf_dir)
    except (ValueError, OSError) as e:
        out('🔴 cannot derive the co-tenant set: %s' % e)
        return 2
    for n in notes:
        out('  · ' + n)
    result = {'phase': a.phase, 'mode': target.mode, 'started': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
              'cotenant_rows': [list(r) for r in cot_rows]}
    pre = None
    if a.phase in ('post', 'rollback'):
        with open(a.pre) as f:
            pre = json.load(f)
    v6 = target.addr6
    if not v6:
        out('  · no IPv6 rows (test mode without ACT_TEST_ADDR6): the [::]:443 socket is covered by tests/nginx-routing.sh')
    if a.phase == 'pre':
        out('  -- the hosts the new page takes over, as they answer now (the old site)')
        for h in PAGE_HOSTS:
            r = fetch(target, 'https', h, '/')
            ok = (r.get('status') == 200 and from_caddy(r) and r.get('body_sha256') != sha256(index)
                  and (hval(r, 'content-type') or '').lower().startswith('text/html'))
            c.add('https://%s/' % h, ok, brief(r) + ' ' + (hval(r, 'content-type') or ''),
                  '200 text/html from the old site (via Caddy), not the new page')
            if v6:
                r = fetch(target, 'https', h, '/', addr=v6, port=443)
                c.add('https://%s/ [%s]:443' % (h, v6), r.get('status') == 200 and from_caddy(r)
                      and r.get('body_sha256') != sha256(index), brief(r), '200 from the old site (via Caddy) on IPv6')
        r = fetch(target, 'https', 'quillmd.com', '/privacy')
        check_old(c, 'https://quillmd.com/privacy', r, 200, 'text/html')
        old_css = first_old_css(r.get('_body'))
        c.add('old asset found on /privacy', old_css is not None, old_css or 'none', 'a /_next/static/....css stylesheet')
        result['old_asset'] = old_css
        for p in OLD_PAGES[1:]:
            check_old(c, 'https://quillmd.com' + p, fetch(target, 'https', 'quillmd.com', p), 200, 'text/html')
        check_old(c, 'https://www.quillmd.com/privacy', fetch(target, 'https', 'www.quillmd.com', '/privacy'), 200, 'text/html')
        if old_css:
            check_old(c, 'https://quillmd.com' + old_css, fetch(target, 'https', 'quillmd.com', old_css), 200, 'text/css')
        for p in ('/site.css', '/site.js', '/' + font):
            check_old(c, 'https://quillmd.com' + p, fetch(target, 'https', 'quillmd.com', p), 404)
        r = fetch(target, 'https', 'quillmd.com', '/fonts/')
        check_old(c, 'https://quillmd.com/fonts/', r, 308)
        result['fonts_dir_before'] = brief(r)
        check_old(c, 'https://quillmd.com/index.html', fetch(target, 'https', 'quillmd.com', '/index.html'), 404)
    elif a.phase == 'post':
        out('  -- the new page on both hosts')
        for h in PAGE_HOSTS:
            r = fetch(target, 'https', h, '/')
            check_page_answer(c, 'https://%s/' % h, r, index, 'index.html')
            if v6 and not c.failed:
                r = fetch(target, 'https', h, '/', addr=v6, port=443)
                check_page_answer(c, 'https://%s/ [%s]:443' % (h, v6), r, index, 'index.html')
            if c.failed:
                break
        if not c.failed:
            r = fetch(target, 'https', 'quillmd.com', '/', extra=[('Accept-Encoding', 'gzip')])
            body = r.get('_body') or b''
            try:
                plain = gzip.decompress(body) if hvals(r, 'content-encoding') == ['gzip'] else None
            except OSError:
                plain = None
            c.add('https://quillmd.com/ (gzip)', r.get('status') == 200 and plain == index,
                  '%s %s, %s' % (r.get('status'), hvals(r, 'content-encoding'), 'unzips to the checkout\'s bytes' if plain == index else 'does not unzip to the checkout\'s bytes'),
                  '200 gzip, the checkout\'s bytes')
            r = fetch(target, 'https', 'quillmd.com', '/', method='HEAD')
            c.add('HEAD https://quillmd.com/', r.get('status') == 200 and not from_caddy(r)
                  and hvals(r, 'content-length') == [str(len(index))], '%s content-length %s' % (r.get('status'), hvals(r, 'content-length')),
                  '200 content-length %d, not via Caddy' % len(index))
        if not c.failed:
            out('  -- the page\'s own files')
            for relpath in sorted(data):
                if relpath == 'index.html':
                    continue
                for h in PAGE_HOSTS:
                    if c.out_of_time():
                        break
                    r = fetch(target, 'https', h, served_path(relpath))
                    check_page_answer(c, 'https://%s/%s' % (h, relpath), r, data[relpath], relpath)
                    if c.failed:
                        break
                if c.failed:
                    break
        if not c.failed:
            r = fetch(target, 'https', 'quillmd.com', '/fonts/')
            c.add('https://quillmd.com/fonts/', r.get('status') == 404 and not from_caddy(r)
                  and hvals(r, 'content-security-policy') == [csp_for(hashes)],
                  brief(r), '404 from host nginx with the page\'s headers (before: %s)' % pre.get('fonts_dir_before'))
        if not c.failed:
            out('  -- the old site\'s paths: a 301 to "/" from nginx, nothing through Caddy (D467)')
            old_asset = pre.get('old_asset')
            if not old_asset:
                c.add('the old asset PRE found on /privacy', False, 'none recorded in PRE', 'a /_next/static/....css path')
            for h in PAGE_HOSTS:
                for p in OLD_PAGES + ((old_asset,) if old_asset else ()) + ('/index.html',):
                    if c.out_of_time():
                        break
                    check_redirect_home(c, 'https://%s%s' % (h, p), fetch(target, 'https', h, p), h)
                if v6 and not c.out_of_time():
                    check_redirect_home(c, 'https://%s/privacy [%s]:443' % (h, v6), fetch(target, 'https', h, '/privacy', addr=v6, port=443), h)
    elif a.phase == 'rollback':
        out('  -- the old site back on "/"')
        for h in PAGE_HOSTS:
            r = fetch(target, 'https', h, '/')
            c.add('https://%s/' % h, r.get('status') == 200 and from_caddy(r) and r.get('body_sha256') != sha256(index),
                  brief(r), '200 from the old site (via Caddy)')
            if v6:
                r = fetch(target, 'https', h, '/', addr=v6, port=443)
                c.add('https://%s/ [%s]:443' % (h, v6), r.get('status') == 200 and from_caddy(r)
                      and r.get('body_sha256') != sha256(index), brief(r), '200 from the old site (via Caddy) on IPv6')
        check_old(c, 'https://quillmd.com/site.css', fetch(target, 'https', 'quillmd.com', '/site.css'), 404)
        for h in PAGE_HOSTS:   # the old site's pages are back too (D467's 301s went with quillfront); not a
            # "/" row: if only these fail, quillfront is gone and "/" is the old site's (exit 4, THE FINDING)
            check_old(c, 'old page https://%s/privacy' % h, fetch(target, 'https', h, '/privacy'), 200, 'text/html')
    if a.phase == 'pre' or not c.failed or a.phase == 'rollback':
        probe_quillmd_hosts(target, c)
        out('  -- every co-tenant this nginx serves (derived from %s)' % a.conf_dir)
        if a.phase == 'pre':
            result['snapshot'] = probe_cotenants(target, cot_rows, c)
            out('  ·  %d co-tenant answers recorded; POST must find each one the same' % len(result['snapshot']))
        else:
            result['snapshot'] = probe_cotenants(target, cot_rows, c, compare=pre.get('snapshot', {}),
                                                 label='co-tenant' if a.phase == 'post' else 'co-tenant (after rollback)')
            missing = sorted(set(pre.get('snapshot', {})) - set(result['snapshot']))
            for k in missing:
                c.add('co-tenant %s' % k, False, 'not probed now', pre['snapshot'][k])
    if a.phase == 'post' and not c.failed and target.public:
        out('  -- the public route (DNS, as a visitor reaches it)')
        for h in PAGE_HOSTS:
            try:
                ip = socket.getaddrinfo(h, 443, socket.AF_INET, socket.SOCK_STREAM)[0][4][0]
            except OSError as e:
                c.add('public https://%s/' % h, False, 'DNS: %s' % e, 'the new page')
                continue
            r = fetch(target, 'https', h, '/', addr=ip, port=443)
            c.add('public https://%s/ (%s)' % (h, ip), r.get('status') == 200 and r.get('body_sha256') == sha256(index) and not from_caddy(r),
                  brief(r) + ' sha256 ' + str(r.get('body_sha256'))[:12], 'the new page\'s bytes')
            try:
                ip6 = socket.getaddrinfo(h, 443, socket.AF_INET6, socket.SOCK_STREAM)[0][4][0]
            except OSError:
                ip6 = None
            if ip6:
                r = fetch(target, 'https', h, '/', addr=ip6, port=443)
                c.add('public https://%s/ (%s)' % (h, ip6), r.get('status') == 200 and r.get('body_sha256') == sha256(index) and not from_caddy(r),
                      brief(r), 'the new page\'s bytes')
            else:
                out('  ·  %s has no AAAA record: visitors reach it over IPv4' % h)
    result['rows'] = c.rows
    result['ok'] = not c.failed
    result['finished'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    if a.out:
        with open(a.out, 'w') as f:
            json.dump(result, f, indent=1, sort_keys=True)
    n_ok = sum(1 for r in c.rows if r['ok'])
    out('  %s %s: %d of %d checks pass' % ('🟢' if not c.failed else '🔴', a.phase.upper(), n_ok, len(c.rows)))
    if a.phase == 'rollback' and c.failed:
        # 1 = the old site is NOT back on "/"; 3 = it is, but another row differs
        head = [r for r in c.rows if r['id'].startswith('https://quillmd.com/') or r['id'].startswith('https://www.quillmd.com/')]
        return 1 if any(not r['ok'] for r in head) else 3
    return 0 if not c.failed else 1


# ---------------------------------------------------------------------------
# The update act's HTTP checks (act-update.sh)
# ---------------------------------------------------------------------------
# Every request is a plain GET or HEAD carrying Host, User-Agent, Accept and Connection only (fetch's header list):
# no Origin header is ever sent, so each answer is what a visitor's own navigation gets, and a CORS header appearing
# in one would be a change the comparison with PRE reports.

VOLATILE = ('date', 'etag', 'last-modified', 'content-length', 'connection', 'keep-alive')
UPDATE_OLD_PATHS = OLD_PAGES + ('/index.html',)


def norm_headers(r):
    """Every header of an answer except those that move with any content or with the connection (date, etag,
    last-modified, content-length, connection, keep-alive): names lowered, values in order."""
    keep = {}
    for k, v in r.get('headers', []):
        if k not in VOLATILE:
            keep.setdefault(k, []).append(v)
    return keep


def header_diff(before, after):
    parts = []
    for k in sorted(set(before) | set(after)):
        if before.get(k) != after.get(k):
            parts.append('%s %r -> %r' % (k, before.get(k), after.get(k)))
    return ', '.join(parts)


def check_served(c, cid, r, want_sha, relpath):
    """A page file's answer: 200 from host nginx (no via), the release's bytes (its sha256), its type and
    cache-control, the declared security headers exactly once each."""
    if r.get('status') != 200:
        return c.add(cid, False, brief(r), '200 from host nginx')
    problems = []
    if from_caddy(r):
        problems.append('came through Caddy (via: %s)' % ', '.join(hvals(r, 'via')))
    if r.get('body_sha256') != want_sha or r.get('truncated'):
        problems.append('body sha256 %s != %s' % (str(r.get('body_sha256'))[:16], want_sha[:16]))
    ct, cc = hvals(r, 'content-type'), hvals(r, 'cache-control')
    if ct != [expected_type(relpath)]:
        problems.append('content-type %r != %r' % (ct, expected_type(relpath)))
    if cc != [expected_cache(relpath)]:
        problems.append('cache-control %r != %r' % (cc, expected_cache(relpath)))
    for name, value in c.sec:
        if hvals(r, name) != [value]:
            problems.append('%s %r != [%r]' % (name, hvals(r, name), value))
    return c.add(cid, not problems, '200, %d bytes, sha256 %s…' % (r.get('body_len', 0), str(r.get('body_sha256'))[:12]),
                 '200, sha256 %s…, the declared headers' % want_sha[:12], '; '.join(problems))


def probe_release(target, c, want, headers, v6, label):
    """"/" and every file of a release (want: {relpath: sha256}) on both hosts over IPv4, "/" over IPv6 too,
    "/" gzipped and on HEAD, and "/" on www with no Origin header: no CORS header. Every answer's headers are
    kept in `headers`, by row id."""
    out('  -- %s: every file, on both hosts' % label)
    index_len = None
    for relpath in sorted(want, key=lambda p: (p != 'index.html', p)):
        for h in PAGE_HOSTS:
            if c.out_of_time():
                return
            cid = 'https://%s%s' % (h, served_path(relpath))
            r = fetch(target, 'https', h, served_path(relpath))
            check_served(c, cid, r, want[relpath], relpath)
            headers[cid] = norm_headers(r)
            if relpath == 'index.html' and h == 'quillmd.com':
                index_len = r.get('body_len')
    if v6:
        for h in PAGE_HOSTS:
            cid = 'https://%s/ [%s]:443' % (h, v6)
            r = fetch(target, 'https', h, '/', addr=v6, port=443)
            check_served(c, cid, r, want['index.html'], 'index.html')
            headers[cid] = norm_headers(r)
    r = fetch(target, 'https', 'quillmd.com', '/', extra=[('Accept-Encoding', 'gzip')])
    body = r.get('_body') or b''
    try:
        plain = gzip.decompress(body) if hvals(r, 'content-encoding') == ['gzip'] else None
    except OSError:
        plain = None
    c.add('https://quillmd.com/ (gzip)', r.get('status') == 200 and plain is not None and sha256(plain) == want['index.html'],
          '%s %s, %s' % (r.get('status'), hvals(r, 'content-encoding'), 'unzips to sha256 %s…' % sha256(plain)[:12] if plain is not None else 'not gzip'),
          '200 gzip, unzipping to sha256 %s…' % want['index.html'][:12])
    headers['https://quillmd.com/ (gzip)'] = norm_headers(r)
    r = fetch(target, 'https', 'quillmd.com', '/', method='HEAD')
    c.add('HEAD https://quillmd.com/', r.get('status') == 200 and not from_caddy(r) and index_len is not None
          and hvals(r, 'content-length') == [str(index_len)], '%s content-length %s' % (r.get('status'), hvals(r, 'content-length')),
          '200, content-length %s, not via Caddy' % index_len)
    headers['HEAD https://quillmd.com/'] = norm_headers(r)
    r = fetch(target, 'https', 'www.quillmd.com', '/')
    cors = [k for k, _ in r.get('headers', []) if k.startswith('access-control-')]
    c.add('https://www.quillmd.com/ with no Origin header', r.get('status') == 200 and r.get('body_sha256') == want['index.html'] and not cors,
          '%s, sha256 %s…, %d access-control header(s)' % (r.get('status'), str(r.get('body_sha256'))[:12], len(cors)),
          '200, sha256 %s…, no access-control header' % want['index.html'][:12])


def probe_unchanged_rows(target, c, headers, v6):
    """The two names' other answers, which no release changes: /fonts/ nginx's 404, every old path a 301 to "/"."""
    out('  -- the two names\' other answers: /fonts/ a 404 from nginx, the old paths a 301 to "/" (D467)')
    r = fetch(target, 'https', 'quillmd.com', '/fonts/')
    c.add('https://quillmd.com/fonts/', r.get('status') == 404 and not from_caddy(r)
          and hvals(r, 'content-security-policy') == [dict(c.sec)['content-security-policy']],
          brief(r), '404 from host nginx with the page\'s headers')
    headers['https://quillmd.com/fonts/'] = norm_headers(r)
    for h in PAGE_HOSTS:
        for p in UPDATE_OLD_PATHS:
            if c.out_of_time():
                return
            cid = 'https://%s%s' % (h, p)
            r = fetch(target, 'https', h, p)
            check_redirect_home(c, cid, r, h)
            headers[cid] = norm_headers(r)
        if v6:
            cid = 'https://%s/privacy [%s]:443' % (h, v6)
            r = fetch(target, 'https', h, '/privacy', addr=v6, port=443)
            check_redirect_home(c, cid, r, h)
            headers[cid] = norm_headers(r)


def listing_shas(path):
    """{relpath: sha256} of a release listing, refused unless it is a complete release (release_problems)."""
    st = parse_release_listing(read_bytes(path).decode('utf-8', 'replace'))
    problems = release_problems(st)
    if problems:
        raise ValueError('the release listing %s: %s' % (path, '; '.join(problems)))
    return {p: f[3] for p, f in st['files'].items()}


UPDATE_PHASES = ('update-pre', 'update-post', 'update-rollback')


def rollback_verdict(rows, want, v6=None):
    """update-rollback's exit once a row failed. 1: a file of the previous release ("/" included, over IPv6 too when
    it is probed) is not served with its own bytes and headers on both hosts, or was not probed: the page is not
    confirmed back (the act's MANUAL ACTION). 3: every one of those answers is back and another row differs (the
    header comparison with PRE, a co-tenant, gzip, HEAD): the previous release serves, and the difference is THE
    FINDING."""
    own = set('https://%s%s' % (h, served_path(p)) for p in want for h in PAGE_HOSTS)
    if v6:
        own |= set('https://%s/ [%s]:443' % (h, v6) for h in PAGE_HOSTS)
    got = [r for r in rows if r['id'] in own]
    return 1 if ({r['id'] for r in got} != own or any(not r['ok'] for r in got)) else 3


def run_update_probe(a):
    """update-pre: the release current serves now (the listing --prev-listing gives) on both hosts, every file,
    its bytes and headers, recorded; the old paths, /fonts/, the QuillMD hosts and every co-tenant recorded.
    update-post: the checkout's site the same way, every header equal to PRE's for the same request, every file
    only the previous release had now a 404, every co-tenant as at PRE, and the public route (DNS).
    update-rollback: the previous release served again, its headers equal to PRE's, every co-tenant as at PRE.
    Exit 0 pass, 1 fail (rollback: a file of the previous release, "/" included, is not served with its own bytes
    on both hosts: rollback_verdict), 2 cannot tell, 3 (rollback) every file of it is back but another row
    differs."""
    target = Target()
    c = Checks(time.monotonic() + a.deadline_secs)
    problems, hashes, files, _ = check_site(a.repo, quiet=True)
    if problems:
        out('🔴 the site does not pass check-site; the probes cannot be judged: ' + '; '.join(problems))
        return 2
    delay = os.environ.get('ACT_TEST_PROBE_DELAY_' + a.phase.upper().replace('-', '_')) if target.mode == 'test' else None
    if delay:
        out('  [test] the probe sleeps %s s first (ACT_TEST_PROBE_DELAY_%s)' % (delay, a.phase.upper().replace('-', '_')))
        time.sleep(float(delay))
    c.sec = SEC_FIXED + [('content-security-policy', csp_for(hashes))]
    new = {r: sha256(read_bytes(p)) for r, p in files}
    try:
        prev = listing_shas(a.prev_listing) if a.prev_listing else None
        cot_rows, notes = derive_cotenants(a.conf_dir)
        pre = None
        if a.phase in ('update-post', 'update-rollback'):
            with open(a.pre) as f:
                pre = json.load(f)
    except (ValueError, OSError) as e:
        out('🔴 cannot tell: %s' % e)
        return 2
    if prev is None:
        out('🔴 cannot tell: --prev-listing (the previous release\'s listing) is required')
        return 2
    for n in notes:
        out('  · ' + n)
    want = new if a.phase == 'update-post' else prev
    label = {'update-pre': 'the release current serves now', 'update-post': 'the new release',
             'update-rollback': 'the previous release, served again'}[a.phase]
    result = {'phase': a.phase, 'mode': target.mode, 'started': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
              'cotenant_rows': [list(r) for r in cot_rows], 'want': want}
    v6 = target.addr6
    if not v6:
        out('  · no IPv6 rows (test mode without ACT_TEST_ADDR6)')
    headers = {}
    probe_release(target, c, want, headers, v6, label)
    if a.phase == 'update-post':
        gone = sorted(set(prev) - set(new))
        for relpath in gone:
            r = fetch(target, 'https', 'quillmd.com', served_path(relpath))
            c.add('https://quillmd.com%s (only the previous release had it)' % served_path(relpath),
                  r.get('status') == 404 and not from_caddy(r), brief(r), '404 from host nginx')
        out('  · files only in the previous release: %d%s; only in the new one: %d%s'
            % (len(gone), (' (' + ', '.join(gone) + ')') if gone else '', len(set(new) - set(prev)),
               (' (' + ', '.join(sorted(set(new) - set(prev))) + ')') if set(new) - set(prev) else ''))
    probe_unchanged_rows(target, c, headers, v6)
    result['headers'] = headers
    if pre is not None:
        ph, diffs, compared = pre.get('headers', {}), [], 0
        for cid in sorted(headers):
            if cid in ph:
                compared += 1
                if ph[cid] != headers[cid]:
                    diffs.append('%s: %s' % (cid, header_diff(ph[cid], headers[cid])))
        c.add('every answer\'s headers as PRE recorded them', compared > 0 and not diffs,
              '%d answers compared, %d differ' % (compared, len(diffs)), 'all equal (date, etag, last-modified, '
              'content-length and connection aside)', '; '.join(diffs[:6]))
    probe_quillmd_hosts(target, c)
    out('  -- every co-tenant this nginx serves (derived from %s)' % a.conf_dir)
    if pre is None:
        result['snapshot'] = probe_cotenants(target, cot_rows, c)
        out('  ·  %d co-tenant answers recorded; POST must find each one the same' % len(result['snapshot']))
    else:
        result['snapshot'] = probe_cotenants(target, cot_rows, c, compare=pre.get('snapshot', {}),
                                             label='co-tenant' if a.phase == 'update-post' else 'co-tenant (after the swap back)')
        for k in sorted(set(pre.get('snapshot', {})) - set(result['snapshot'])):
            c.add('co-tenant %s' % k, False, 'not probed now', pre['snapshot'][k])
    if target.public and not c.failed:
        out('  -- the public route (DNS, as a visitor reaches it)')
        for h in PAGE_HOSTS:
            for fam, tag in ((socket.AF_INET, 'IPv4'), (socket.AF_INET6, 'IPv6')):
                try:
                    ip = socket.getaddrinfo(h, 443, fam, socket.SOCK_STREAM)[0][4][0]
                except OSError as e:
                    if fam == socket.AF_INET:
                        c.add('public https://%s/' % h, False, 'DNS: %s' % e, 'the release\'s index.html')
                    else:
                        out('  ·  %s has no AAAA record: visitors reach it over IPv4' % h)
                    continue
                r = fetch(target, 'https', h, '/', addr=ip, port=443)
                c.add('public https://%s/ (%s)' % (h, ip), r.get('status') == 200 and r.get('body_sha256') == want['index.html']
                      and not from_caddy(r), brief(r) + ' sha256 ' + str(r.get('body_sha256'))[:12],
                      'sha256 %s… (%s)' % (want['index.html'][:12], tag))
    result['rows'] = c.rows
    result['ok'] = not c.failed
    result['finished'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    if a.out:
        with open(a.out, 'w') as f:
            json.dump(result, f, indent=1, sort_keys=True)
    n_ok = sum(1 for r in c.rows if r['ok'])
    out('  %s %s: %d of %d checks pass' % ('🟢' if not c.failed else '🔴', a.phase.upper(), n_ok, len(c.rows)))
    if a.phase == 'update-rollback' and c.failed:
        return rollback_verdict(c.rows, want, v6)
    return 0 if not c.failed else 1


def cmd_probe(a):
    return run_update_probe(a) if a.phase in UPDATE_PHASES else run_probe(a)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def cmd_check_site(a):
    problems, _, _, _ = check_site(a.repo)
    return 1 if problems else 0


def main(argv):
    ap = argparse.ArgumentParser(prog='frontdeploy.py', description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('check-site'); s.add_argument('--repo', required=True); s.set_defaults(fn=cmd_check_site)
    s = sub.add_parser('render-vhost'); s.add_argument('--repo', required=True); s.add_argument('--write', action='store_true')
    s.add_argument('--vhost-in'); s.add_argument('--expect-vhost'); s.set_defaults(fn=cmd_render_vhost)
    s = sub.add_parser('cpt-pin'); s.add_argument('--repo', required=True); s.set_defaults(fn=cmd_cpt_pin)
    s = sub.add_parser('manifest'); s.add_argument('--repo', required=True); s.add_argument('--write-declaration')
    s.add_argument('--kind', choices=sorted(MANIFEST_KINDS), default='first'); s.set_defaults(fn=cmd_manifest)
    s = sub.add_parser('check-decl'); s.add_argument('--repo', required=True); s.add_argument('--declaration', required=True)
    s.add_argument('--kind', choices=sorted(MANIFEST_KINDS), default='first'); s.set_defaults(fn=cmd_check_decl)
    s = sub.add_parser('release-check'); s.add_argument('--listing', required=True); s.set_defaults(fn=cmd_release_check)
    s = sub.add_parser('same-listing'); s.add_argument('--a', required=True); s.add_argument('--b', required=True); s.set_defaults(fn=cmd_same_listing)
    s = sub.add_parser('etc-same'); s.add_argument('--pre', required=True); s.add_argument('--now', required=True); s.set_defaults(fn=cmd_etc_same)
    s = sub.add_parser('verify-listing'); s.add_argument('--repo', required=True); s.add_argument('--listing', required=True)
    s.add_argument('--root-line', action='store_true'); s.set_defaults(fn=cmd_verify_listing)
    s = sub.add_parser('nginx-t-compare'); s.add_argument('--before', required=True); s.add_argument('--after', required=True)
    g = s.add_mutually_exclusive_group(required=True); g.add_argument('--repo'); g.add_argument('--same', action='store_true')
    s.set_defaults(fn=cmd_nginx_t_compare)
    s = sub.add_parser('etc-compare'); s.add_argument('--pre', required=True); s.add_argument('--now', required=True)
    s.add_argument('--repo', required=True); s.add_argument('--act', required=True, choices=['present', 'absent']); s.set_defaults(fn=cmd_etc_compare)
    s = sub.add_parser('freshness'); s.add_argument('--workers', required=True); s.add_argument('--etc', required=True)
    s.add_argument('--tolerance-ms', type=int, default=50); s.set_defaults(fn=cmd_freshness)
    s = sub.add_parser('routes'); s.add_argument('--conf', action='append', required=True); s.set_defaults(fn=cmd_routes)
    s = sub.add_parser('route-check'); s.add_argument('--repo', required=True); s.add_argument('--conf-dir', required=True)
    s.add_argument('--confd-dir'); s.set_defaults(fn=cmd_route_check)
    s = sub.add_parser('probe'); s.add_argument('--repo', required=True)
    s.add_argument('--phase', required=True, choices=['pre', 'post', 'rollback'] + list(UPDATE_PHASES))
    s.add_argument('--conf-dir', required=True); s.add_argument('--out'); s.add_argument('--pre'); s.add_argument('--deadline-secs', type=float, default=300)
    s.add_argument('--prev-listing'); s.set_defaults(fn=cmd_probe)
    a = ap.parse_args(argv)
    if getattr(a, 'repo', None):
        a.repo = os.path.abspath(a.repo)
    return a.fn(a)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
