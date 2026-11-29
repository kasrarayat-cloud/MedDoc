# The QuillMD front page: how it goes live

The front page (`front/quillmd/site/`: `index.html`, `site.css`, `site.js`, `fonts/`) is a static page with no
build step. Host nginx serves it itself for exactly `/` and the page's own files on `quillmd.com` and
`www.quillmd.com`, from a file of its own, `/etc/nginx/sites-available/quillfront` (enabled by the link
`sites-enabled/quillfront`). Every other path on those two names answers a `301` to `/`: the old site comes off
quillmd.com (D467), and nothing is proxied to Caddy from them any more. The old marketing container, its image and
Caddy are not touched (they keep running and serve no public traffic on these names). The quillmd vhost is never
written. The owner's direction is D465 (2026-11-29T04:57:22.767Z), the booking link's state D466
(05:19:55.401Z), the old site's removal D467 (06:50:43.191Z), the page's copy D468 (07:27:37.388Z: ICD-10, the
audit agent and Dictation Studio shown as available); the declaration is
`docs/foundation/mutations/20261129-quillmd-front-page.md`.

## What is here

| path | what it is |
|---|---|
| `act.sh` | the act: PRE, STAGE, VHOST, POST, and the rollback. Runs only through the ruled-act door. `act.sh --budget` prints its time budget |
| `act-update.sh` | the UPDATE act (below): a new release of the page while quillfront is installed, and nothing nginx reads changed. `act-update.sh --budget` prints its budget |
| `steps.sh` | how the act runs a step (in the background, waited for, so a signal stops it at once) and a root step (one named container, removed and confirmed gone), and the budget table |
| `frontdeploy.py` | the helper (standard library only): renders quillfront, the site and CSP checks, the manifest, the routes, the nginx -t comparison, the /etc/nginx listings and the freshness check, the HTTP probes |
| `root/*.sh` | the steps that run as root (POSIX sh), each in one bounded `alpine:3` container through the documented route; `inspect.sh`, `workers.sh`, `list.sh` (and `etc-state.sh nosha` in the dry-run, and in the update act) are read-only and run as the invoking user. `stage-update.sh` and `swap-from.sh` are the update act's |
| `nginx/quillfront` | the file the act installs. Generated (`frontdeploy.py render-vhost`), never edited by hand |
| `nginx/quillfront-locations.in` | the page's four locations and its `location /` (the 301 to `/`), the template quillfront is rendered with (`@@HEADERS@@` becomes the six security headers) |
| `nginx/quillmd.baseline` | a byte copy of the live quillmd vhost (sha256 `b3ab6602…`, CPT Studio's `QUILLMD_VHOST_AFTER`): quillfront's block is copied from it |
| `tests/` | the act's tests; none of them changes the live host |

## quillfront, and why it wins the two names

`nginx/quillfront` is the quillmd vhost's :443 server block for `quillmd.com www.quillmd.com` up to its upload
limit, verbatim (its listen lines, server_name, certificate, key and ssl_protocols, byte for byte), and then, in
place of what only its proxy to Caddy needed (`client_max_body_size 200m` and its `location /`), the page's four
locations and a `location /` of its own that answers every other path with `301` and `Location: /`
(`absolute_redirect off`, `no-cache`, the page's headers). With the upload limit gone, nginx's default of 1 MB
applies on the two names (nginx.conf sets none): a request carrying a larger body gets 413; nothing there reads one. The renderer refuses anything else after that limit (a
directive the quillmd block gained there would otherwise be dropped silently), any proxy directive, an include, and
any variable of the quillmd vhost's maps: quillfront loads with or without the quillmd vhost enabled (the routing
test runs nginx -t with quillfront alone; the previous quillfront, with the proxy, failed that with `unknown
"connection_upgrade_qmd" variable`). nginx.conf includes `sites-enabled/*` in sorted order, and `quillfront` sorts
before `quillmd`, so its block is the first naming the two hosts on 0.0.0.0:443 and [::]:443 and nginx uses it (it
keeps the first and warns `conflicting server name ... ignored` for the later block). The default servers of those
sockets are earlier files' (dealmason, leathererp) and do not move. nginx -t then adds exactly four warnings (the
two names on the two sockets), and its existing `protocol options redefined for 0.0.0.0:443` line names quillfront
instead of quillmd; the act checks exactly that.

| request (both hosts) | served by | cache-control |
|---|---|---|
| `/` | nginx: `index.html` (`try_files /index.html =404`, `charset utf-8`) | `no-cache` |
| `/site.css`, `/site.js` | nginx | `no-cache` |
| `/fonts/*.woff2` | nginx | `public, max-age=31536000, immutable` (not on a 404) |
| `/fonts/` anything else (`fonts.css`, the licence texts) | nginx | `no-cache` |
| everything else (`/privacy`, `/terms`, `/pricing`, `/hipaa`, `/_next/...`, `/index.html`, `/fonts`, ...) | nginx: `301`, `Location: /` (the query string dropped) | `no-cache` |

Every answer from quillfront (the 301s included) carries Caddy's MODE B headers, re-stated (no answer on these two
names passes through Caddy now): `Strict-Transport-Security`, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy` and
`Permissions-Policy` with the same values, and a Content-Security-Policy tightened to what the page loads:

    default-src 'self'; script-src 'self' 'sha256-<the inline <head> script>'; style-src 'self' 'unsafe-inline';
    img-src 'self' data:; font-src 'self'; connect-src 'self'; frame-ancestors 'self'; form-action 'self';
    base-uri 'self'; object-src 'none';

They are written into each location (a location with its own add_header inherits none), not in an included
snippet, so the act's own paths under /etc/nginx are exactly two. No `'unsafe-eval'`, no other inline script, no
remote host. `style-src` keeps `'unsafe-inline'` because `site.js` sets inline styles through `style.cssText`.
`img-src data:` is for the tab icon.

## Before committing: two commands, after the site is final

```
python3 -I -B front/quillmd/deploy/frontdeploy.py render-vhost --repo . --write
python3 -I -B front/quillmd/deploy/frontdeploy.py manifest --repo . \
  --write-declaration docs/foundation/mutations/20261129-quillmd-front-page.md
```

The first renders `nginx/quillfront` (the CSP hash of the inline script in `index.html` included). The second fills
the declaration's manifest: the sha256 of every byte that ships and of this program, the quillmd vhost's
(checked against cpt-studio/ops/install.py's `QUILLMD_VHOST_AFTER`), and the nginx -t warnings the act will accept.
The act refuses a declaration whose manifest differs from its checkout by one line, and refuses a declaration that
still carries a placeholder. `frontdeploy.py check-site --repo .` says whether the site, its references and
quillfront agree. If `steps.sh` changes, `act.sh --budget` prints the new `RULED_ACT_MAX_SECS`; the declaration
must name that number (a unit test compares them).

Then the tests (from the repository root; nothing touches the live host):

```
QF_PLAYWRIGHT=/opt/meddoc-pro/node_modules/playwright bash front/quillmd/deploy/tests/run-all.sh
```

## Running it

From a clean, detached checkout of the merge commit that lands the declaration:

```
bash front/quillmd/deploy/act.sh --dry-run "$PWD"          # exit 0 expected; writes nothing
RULED_ACT_MAX_SECS=3240 bash scripts/run-ruled-mutation.sh \
  --declaration docs/foundation/mutations/20261129-quillmd-front-page.md \
  -- bash front/quillmd/deploy/act.sh "$PWD"
```

`3240` is `act.sh --budget`: every step's bound plus timeout's kill-after (and, for a root step, its create and
the removal it waits for), summed per phase, a full rollback and a 120 s margin, rounded up to the minute. The
act refuses a smaller ceiling, and starts (c) only while what is left covers (c), (d) and a full rollback.

The dry-run runs every read-only PRE check (file reads as you, `/proc`, GET/HEAD probes, the routes, the
freshness check on the times of /etc/nginx's entries) and prints every step with its exact arguments. It runs no
docker, no root step and no `check-cotenants.sh` (that script writes a temporary file), and writes no receipt and
no file.

### The steps

- **(a) PRE**: the tools; a clean checkout inside the door, its own act.sh; the ceiling covers the budget; the
  declaration's manifest equals the checkout; cpt-studio/ops/install.py's `QUILLMD_VHOST_AFTER` is the manifest's
  quillmd vhost; the routes (nginx's own rule, on the enabled files): with quillfront, exactly quillmd.com and
  www.quillmd.com on 0.0.0.0:443 and [::]:443 move to it from the quillmd vhost, no default server moves; the live
  quillmd vhost is that sha256, 644 root:root, enabled by `../sites-available/quillmd`; quillfront's file and link
  do not exist; `/var/www/quillmd-front` is absent or holds only an earlier attempt's leftovers; quillfront rendered
  from the live quillmd vhost equals the checkout's; `nginx -t` passes; every entry under /etc/nginx listed
  (sha256, mode, owner, link targets) with every file the configuration names (size and times only); the nginx
  master and workers recorded; **nothing under /etc/nginx and no named file changed after the oldest running
  worker started** (a reload now would ship it); the hosts answer as the declaration says (IPv4 and IPv6); every
  co-tenant recorded; `scripts/check-cotenants.sh` exits 0.
- **(b) STAGE**: an earlier attempt's `releases/`, `current` and `.current-*` moved aside, whole, into
  `/var/www/quillmd-front/attic/<UTC>-stage/` (only while quillfront is absent: checked again here); the site goes
  in as a tar on stdin, is extracted into a private staging directory, given root:root, 755/644, and renamed whole
  to `releases/<sha12>`; its listing is verified file by file, and read back again as the invoking user; then
  `current` is pointed at it by renaming a new symlink over it.
- **(c) VHOST**: only if the time left covers this step, POST and a full rollback. quillfront arrives in
  `/var/www/quillmd-front/attic/.incoming-<UTC>-<pid>/`, is checked and moved to `sites-available/quillfront`; the
  link `sites-enabled/quillfront` is made; `nginx -t` must pass and add exactly the declared warnings; /etc/nginx is
  listed again and must be PRE's listing plus those two paths (else: rolled back **without** a reload); SIGHUP to
  the master, confirmed when the master (same pid) runs as many workers as before and none of them is an old one.
- **(d) POST**: on both hosts, over IPv4 and IPv6, `/` answers `index.html`'s exact bytes (also gzipped, and on
  HEAD) with the declared headers and no `via`; every other site file answers its bytes, type and cache-control;
  `/fonts/` answers 404 from nginx; on both hosts `/privacy`, `/terms`, `/pricing`, `/hipaa`, the old stylesheet
  PRE found on /privacy and `/index.html` answer `301` with `Location: /` (or `https://<host>/`), no-cache, the
  declared headers and no `via` (D467; /privacy over IPv6 too); pro, app, admin and the http redirects as before; every co-tenant exactly as PRE recorded it (a
  mismatch is retried three times, 3 s apart, before it counts); through DNS, both hosts answer the new page;
  `check-cotenants.sh` exits 0; the quillmd vhost is still `QUILLMD_VHOST_AFTER`; /etc/nginx is PRE's listing plus
  quillfront's two paths.
- **(e) rollback**, on any failure or signal after (c) began: `root/restore.sh` moves the link aside only if it is
  ours, then the file only if it is ours, into `/var/www/quillmd-front/attic/<UTC>-rollback/`, and refuses to touch
  anything else; `nginx -t`; /etc/nginx compared with PRE's listing; a reload (when the act's own reload was
  attempted, or when /etc/nginx is exactly as PRE read it; otherwise not, and the difference is the finding),
  confirmed; the old site confirmed back on `/` and its pages (`/privacy` on both hosts) back through Caddy. From
  its first line the rollback ignores TERM, INT and HUP (below).

### Signals

Every step runs in the background and the act waits for it, so a TERM, INT or HUP is handled at once: the running
step's process group gets TERM and, 3 s later, KILL; a root step's container is removed and the act waits until
docker lists no such name. Then: PRE exit 1, STAGE exit 3, after the install the rollback. Within 20 s of the
door's ceiling the rollback is the fast one (restore, nginx -t, reload; no HTTP checks), which fits the door's 15 s
between its TERM and its KILL in the measured case. The door runs the act in its own process group, so a Ctrl-C at
the door's terminal reaches the door, not the act: to stop the act, send it TERM.

**A signal during the rollback is ignored.** `rollback()` starts with `trap '' TERM INT HUP`, so a TERM, INT or HUP
that arrives while it runs (an operator's second TERM, the door's TERM) is dropped and the rollback runs to its end:
quillfront is never left half-removed, or removed but still loaded. Its steps keep their bounds (each step's own
`timeout` still stops it). Only a KILL can stop it, and NEED_C keeps the door's ceiling (TERM, KILL 15 s later) out
of the rollback while every step keeps its bound.

### Exit codes

| exit | meaning |
|---|---|
| 0 | done |
| 1 | refused in PRE: nothing changed |
| 3 | stopped in STAGE, or the install refused before writing anything under /etc/nginx: nothing serves `/var/www/quillmd-front` |
| 4 | failed after the install began; rolled back; the old site serves `/` again (confirmed, unless the fast rollback says it could not check) |
| 5 | the rollback did not complete: MANUAL ACTION, the commands printed |
| 64 | usage |

The receipts (the log, each step's output, PRE/POST observations, listings, nginx -t outputs, the result) go to
`$HOME/quillmd-front-act/<UTC>-<pid>/`, or `$ACT_RECEIPTS_DIR`.

### Rerunning

After exit 0, a rerun refuses in PRE (quillfront exists). After exit 1, 3 or 4 a rerun is safe at any commit: PRE
accepts the earlier attempt's release and `current` (nothing serves them while quillfront is absent) and STAGE moves
them aside into `attic/<UTC>-stage/`. After exit 5, read both quillfront paths and the quillmd vhost's sha256
before doing anything.

A rerun can also be refused by the freshness check: if a failed attempt ended without any reload (exit 4 with "NOT
reloading"), sites-available and sites-enabled changed after the running workers started; that refusal is right
(the reload that would follow is somebody else's to decide) and stays until nginx is reloaded by whoever owns the
pending change.

After a hard kill with no exit line (SIGKILL, the host going down), no rollback ran. Read the receipts and the live
files: if `sites-available/quillfront` exists without its link, PRE refuses a rerun until that file is moved aside
by hand (it is inert: nginx reads it only through the link). If both exist, the act got past the install: run the
POST checks by reading the page, or take it down by hand as below.

## Afterwards

- **CPT Studio's installer** keeps reading the quillmd vhost as coupled ("after"): the act never writes it. Its
  verify phase compares sites-available and sites-enabled with its newest preflight, so run its preflight again
  (read-only) after this act before its verify; and do not run this act while one of its phases or an ingress
  intent is in flight (its nginx -t baselines would see the new warnings as added and refuse).
- **A new release of the page** (the booking link, D466; the 2026-11-29 phone fixes) is the update act below:
  quillfront stays as it is when the inline script does not change (the CSP hash is the same), so it is a new
  release directory and `current` renamed over, with POST, and no nginx change at all. This act (act.sh) refuses
  while quillfront exists.
- **Fonts are immutable for a year.** A changed font needs a new file name (and `fonts.css` updated, which is
  `no-cache`). `site.css` and `site.js` are `no-cache`: browsers revalidate them.
- **To take the page down by hand**: through the documented root route, move `sites-enabled/quillfront` aside
  (only if it links to `sites-available/quillfront`), then `sites-available/quillfront` (only if its sha256 is the
  manifest's), `nginx -t`, reload; then `/` and every old path answer via Caddy again (the old site, from the
  quillmd vhost that was never changed). `/var/www/quillmd-front` can stay: nothing reads it.
- **The quillmd vhost's block for the two names is dead configuration while quillfront is enabled** (nginx keeps
  quillfront's, the first). A change made there later (its certificate paths, ssl_protocols, a location) does not
  reach quillmd.com or www.quillmd.com: such a change needs quillfront re-rendered (`render-vhost` from the new
  vhost) and a new act. The only trace at runtime is the `conflicting server name ... ignored` warnings, which are
  in every nginx -t baseline from now on.
- **Stopping the old marketing container** (it serves no public traffic on these names after this act) is a later,
  separate step (D467); this act does not touch it, its image or its rollback tags.

## The update act: a new release of the page (`act-update.sh`)

Once the first act has run, quillfront serves the two names from `/var/www/quillmd-front/current`, a symlink to a
release directory, and nginx resolves that link on every request (nginx.conf sets no `open_file_cache`). A new
release of the page is therefore one new directory and `current` renamed over it: **nothing under /etc/nginx is
written and nginx is not reloaded.** That holds only while the page's inline `<head>` script is unchanged byte for
byte: its sha256 is in quillfront's CSP. A changed inline script makes `check-site` refuse the stale quillfront, and
once quillfront is re-rendered for the new CSP the checkout's quillfront is no longer the installed one, which the
update act refuses (exit 1): that page needs a vhost act (a new quillfront, nginx -t, a reload, a rollback), which is
not written. Keep the inline script as it is.

**The release is named by its content**: `releases/<the first 12 hex digits of the site-tree sha256>` (the update
manifest's `release` row), not by a commit: the merge commit does not exist when the declaration is written, so a
declaration committed in the same PR names the directory the act creates, and the act refuses a manifest whose
release row is not its own site-tree's.

### Before committing an update

```
python3 -I -B front/quillmd/deploy/frontdeploy.py check-site --repo .     # the CSP did not move: quillfront unchanged
python3 -I -B front/quillmd/deploy/frontdeploy.py manifest --repo . --kind update \
  --write-declaration docs/foundation/mutations/<date>-quillmd-front-page-update-<n>.md
```

`git diff front/quillmd/deploy/nginx/quillfront` must be empty. The declaration is written on the model of
`docs/foundation/mutations/20261129-quillmd-front-page-update-1.md` (the first update): what must change (one
releases directory added, `current` moved) and what must not (both nginx files byte-identical, no reload, every entry
under /etc/nginx, the previous release, the co-tenants). If act-update.sh's budget table changes,
`act-update.sh --budget` prints the new `RULED_ACT_MAX_SECS`, which the declaration must name (a unit test compares
them for update-1).

### Running it

From a clean, detached checkout of the merge commit that lands the update declaration:

```
bash front/quillmd/deploy/act-update.sh --dry-run "$PWD"          # exit 0 expected; writes nothing
RULED_ACT_MAX_SECS=2100 bash scripts/run-ruled-mutation.sh \
  --declaration docs/foundation/mutations/20261129-quillmd-front-page-update-1.md \
  -- bash front/quillmd/deploy/act-update.sh "$PWD"
```

`2100` is `act-update.sh --budget` (PRE 805, STAGE 268, SWAP 68, POST 520, rollback 310, margin 120: 2091 s, rounded
up to the minute); the act refuses a smaller ceiling and starts the swap only while what is left covers the swap,
POST and a full rollback (1018 s). The dry-run runs every read-only PRE check, the HTTP probe of the release being
served included, and prints every step; no docker, no root, no receipt.

- **(a) PRE**: the tools; a clean checkout inside the door; **a private copy of HEAD's files (`git archive` of the
  commit, not the working tree) into the receipts' `checkout/`, from which every later step reads** (the helper,
  the root steps' scripts, the site it tars, the bytes the listings and probes expect, check-cotenants.sh, the
  declaration), and the act-update.sh that runs (one `{ }` group, read whole as it starts) and its steps.sh are
  HEAD's; the ceiling; the declaration's update manifest equals that copy; CPT Studio's pin; as the invoking user:
  the quillmd vhost is QUILLMD_VHOST_AFTER, **the installed quillfront is the checkout's byte for byte** and its link
  the declared one, `current` links to `releases/<prev>` (a directory), the new release is not current, nothing
  else in `/var/www/quillmd-front` but releases, the attic, `current` and an act's own `.current-*` / `.staging-*`;
  `releases/<prev>` listed: complete, root-owned, dirs 755, files 644 (the rollback's target), and **it is the
  release the declaration names** (`<!-- quillmd-front-previous: releases/<12 hex> site-tree=<sha256> -->`, once,
  in its Baseline: the same name and the same site-tree, so every file and byte); every entry under /etc/nginx
  listed (types, modes, owners, sizes, times); the
  nginx master and its workers read; on both hosts over IPv4 and IPv6, `releases/<prev>` served file by file with
  its own bytes, types, cache-control and the declared headers, every answer's headers recorded, the old paths'
  301s, `/fonts/`, the QuillMD hosts and every co-tenant recorded; `check-cotenants.sh` exits 0.
- **(b) STAGE**: the site as a tar on stdin into `releases/.staging-<new>-<UTC>-<pid>/`, root:root, 755/644, renamed
  whole to `releases/<new>`, verified file by file and read back as the invoking user; an earlier attempt's
  `releases/<new>` or `.staging-*` (never served) is first moved aside into `attic/<UTC>-update/`. `current` is
  read again at the end: still `releases/<prev>`.
- **(c) SWAP**: `root/swap-from.sh <prev> <new>`: `current -> releases/<new>` by renaming a new symlink over it, only
  from `releases/<prev>` (already `releases/<new>`: nothing written; anything else: refused, not touched).
- **(d) POST**: every file of the new release on both hosts (IPv4, IPv6) with its bytes and the declared headers,
  **every answer's headers equal to PRE's for the same request** (date, etag, last-modified, content-length and
  connection aside), `/` gzipped and on HEAD, `/` on www with no Origin header and no access-control header back,
  every file only the previous release had now a 404, the old paths' 301s, `/fonts/`, the QuillMD hosts and every
  co-tenant as at PRE, the public route (DNS); `check-cotenants.sh`; both nginx files byte-identical; current read
  back; `releases/<prev>` listed again, unchanged; the same nginx master and running workers as PRE (no reload);
  /etc/nginx exactly as PRE listed it, every field and time.
- **(e) rollback**, on any failure or signal after the swap began: `root/swap-from.sh <new> <prev>` (only from
  `releases/<new>`; a third state is not touched: exit 5), current read back, **every file of the previous release
  confirmed served again with its own bytes on both hosts** (`/` over IPv6 too; else exit 5, MANUAL), then PRE's
  headers and every co-tenant compared again (a difference there: exit 4, named as THE FINDING); exit 4. From its
  first line the rollback ignores TERM, INT and HUP. Within 20 s of the door's ceiling it is the swap back alone.
- **Signals**: as for the first act (above), the door runs the act in timeout's own process group: a Ctrl-C or a
  hangup of the door's terminal, or a TERM to the door, ends the door alone, and the act runs on to its own end
  (its receipts say how). Run the door in tmux; stop the act with `kill -TERM <its pid>` (its receipts directory is
  `<UTC>-<pid>-update`), never by signalling timeout or its group (timeout then KILLs the act 15 s later).

| exit | meaning |
|---|---|
| 0 | done: current -> releases/<new>; releases/<prev> kept |
| 1 | refused in PRE: nothing changed |
| 3 | stopped in STAGE: current untouched (a staged directory is inert) |
| 4 | failed after the swap began; swapped back: the previous release serves again (confirmed, unless the fast rollback says it could not check) |
| 5 | the swap back did not complete, or a file of the previous release is not served with its own bytes after it: MANUAL ACTION, the commands printed |
| 64 | usage |

The receipts go to `$HOME/quillmd-front-act/<UTC>-<pid>-update/` (or `$ACT_RECEIPTS_DIR`): the log, every step's
output, `pre.json` and `post.json` (every answer's headers in them), the listings of both releases and of
/etc/nginx, the nginx workers before and after, `checkout/` (the act's own copy of HEAD: what it ran and shipped),
`result.txt` (the exit, HEAD, the declaration and its commit).

**Rerunning**: after exit 0 a rerun refuses (the release is already current). After exit 1, 3 or 4 a rerun is safe:
PRE accepts the earlier attempt's `releases/<new>` while `current` reads the previous release, and STAGE moves it
aside. **A rollback by hand** (an incident after a successful act), through the documented root route and only if
`current` reads `releases/<new>`: `ln -s releases/<prev> /var/www/quillmd-front/.current-manual-<UTC> && mv -T
/var/www/quillmd-front/.current-manual-<UTC> /var/www/quillmd-front/current`; no nginx step. The previous release
stays until somebody removes it in an act of its own (the act never deletes).

## The tests

| test | what it proves |
|---|---|
| `test_frontdeploy.py` | quillfront is the quillmd block's head verbatim (up to its upload limit) with the page's locations and the 301 `location /` after it, and nothing of the proxy (no `proxy_*`, no `client_max_body_size`, no map variable); refusals (anchor doubled or missing, anything else after the anchor, the block missing or doubled, a bad template, a template that proxies, includes or reads the vhost's map, a `location /` that is not exactly `absolute_redirect off` + `return 301 /`); POST's 301 check on made-up answers (`/` and `https://<host>/` pass; another host, another path, 200/302/308, via Caddy, no `no-cache`, a missing or doubled header fail); the declared warnings; the nginx -t comparison (the measured change accepted; a second protocol line, a new warning, a missing conflict, a removed line caught); the routes (the 4 moves; a late name wins nothing; quillfront as a default server refused); the /etc/nginx listing comparison and the freshness check (sub-second: the live 0.33 s case); CPT's pin; the site checks; the manifest; the listing check; the budget the declaration names; and for the update act: its manifest (the release named by the site-tree, the program rows, the kinds kept apart, a changed byte of the site, the act or its root steps refused, a changed inline script refused), the release listings (complete and root-owned; every unusable shape refused; two listings compared), /etc/nginx compared field for field (a time alone caught), a served file and the header comparison on made-up answers, the rollback's verdict (every file of the previous release back on both hosts, or MANUAL), scripts/check-cotenants.sh a program row, update-1's previous-release line (once; the first declaration's site-tree; the site of the commit it is named after), the budget update-1 names |
| `nginx-routing.sh` | quillfront beside a whole configuration in `nginx:1.24.0-alpine`, `--network none`: nginx -t before and after (exactly the declared warnings), and with quillfront **alone** in sites-enabled (it needs no other vhost); the routes, and at runtime through a curl container in the same network namespace: the 4 (name, socket) pairs answer from quillfront, `/privacy` on them a 301 to `/`, every other name on every socket and an unknown name on each answer exactly as before; negative controls (a late name wins nothing; a broken file fails). `--live` does it with **the live set**, every file mounted read-only, every certificate, key, dhparam and password file a dummy, and checks the quillmd vhost is QUILLMD_VHOST_AFTER before and after; once the first act has run, the live quillfront must be the repository's file and link, and the live set is planned without it (before) and with it (after) |
| `e2e.sh` | the whole act through a copy of the door against throwaway hosts, root steps through docker create + start -a on the hosts' volumes: the happy path (bytes, headers, the two paths and nothing else new under /etc/nginx, the old site's paths a 301 to `/` on both hosts, the browser check), after a rollback the old site's pages back through Caddy, a rerun refused, faults rolled back, a failed attempt then a new commit then a successful rerun, a real content fault, the quillmd vhost raced (exit 3), a third party's change at rollback (exit 5), a pending edit refused, a change before the reload (rolled back, not reloaded), a change after it (rolled back), the dry-run |
| `signals.sh` | the door's own ceiling (`timeout -k 15 60`) landing in the POST probe and in a root step: the step stopped, its container gone, the fast rollback, RESULT inside the 15 s; an operator's TERM: the full rollback; TERM, HUP and INT sent while the rollback runs: ignored, the rollback completes (exit 4, no MANUAL ACTION) |
| `route-chroot.sh` | the production root route itself (alpine:3, chroot /host) against a scratch root: real steps, a step outrunning its bound and one stopped by a signal (removed, confirmed gone, and nothing of them runs later), a failing `docker ps` not read as gone; and the update act's root steps on a scratch root laid out as after the first act: a release staged while `current` stays, the swap, "unchanged" when asked again, the swap back, a third state refused and left alone, a wrong previous release, a new release that is the current one and a host without quillfront refused, an earlier attempt's release moved aside into the attic |
| `e2e-update.sh` | the update act through a copy of the door against throwaway hosts on which the first act has run (release 1 installed): the happy path (current on the new release, the previous one kept file for file, quillfront, its link, the quillmd vhost and every file and link under /etc/nginx unchanged, the same nginx workers: no reload, the new bytes and the same CSP over HTTPS, the old paths still a 301, the browser check), a rerun refused, a fault after the swap swapped back and then a rerun that moves the earlier attempt aside, a real content fault, a page whose CSP moved refused in PRE, a third party's `current` left alone (exit 5), an operator's TERM during POST, TERM/HUP/INT while the swap back runs (ignored), a TERM during STAGE (exit 3), the door's ceiling during POST (the fast rollback inside 15 s), the dry-run; release 1 named as the previous release in its checkouts; a declaration naming another previous release refused (nothing changed); a file of release 1 removed after the swap (exit 5, MANUAL); the checkout rewritten once PRE checked it (the declared bytes served, none of the writer's lines run) |
| `dry-run.sh` | on this host: the first act's dry-run refuses (quillfront is installed); the update act's dry-run exits 0 (current is the declared previous release, by name and site-tree; the live hosts serve it as declared); for each, no docker run (a shim on PATH records any), nothing under HOME, and the quillmd vhost, /etc/nginx's directories, quillfront, `/var/www`, `/var/www/quillmd-front` and the nginx processes unchanged |

The harness drives the act with `ACT_MODE=test` and `ACT_TEST_*` variables (the test host, its ports, its CA, fault,
hook, delay and slow-step points, and `ACT_TEST_IGNORE_BUDGET` for the ceiling tests). The act refuses those
variables in production. CI does not run these tests.
