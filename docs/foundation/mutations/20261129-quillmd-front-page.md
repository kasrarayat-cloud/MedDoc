# Prospective declaration: the QuillMD front page live on quillmd.com and www.quillmd.com, from a host nginx file of its own (quillfront) that serves "/" and the page's own files and answers every other path with a 301 to "/", the old site off those two names (D465, D467)

<!-- Drafted 2026-11-29 by subagents of the lead's session 799ffbc5 (they neither commit nor push) from
the owner's D465, D466, D467 and D468, the page's README (quillmd-front-page.zip), the live nginx files
read on 2026-11-29 (05:12Z to 07:40Z; the old site's pages again at 08:50Z), origin/main 0e8e92f2
(cpt-studio/ops/install.py, Caddyfile, scripts/run-ruled-mutation.sh, scripts/lib/declaration.sh,
scripts/lib/run-watched.sh, scripts/check-cotenants.sh), the adversarial review of the first draft and the
lead's rulings on it (F-1 to F-7), the check of that repair (its low finding on a signal during the
rollback fixed, its other three recorded under What is not claimed), and the act in front/quillmd/deploy/.
One block is filled at the end from the committed files and nothing else: the manifest, by
`python3 -I -B front/quillmd/deploy/frontdeploy.py manifest --repo . --write-declaration docs/foundation/mutations/20261129-quillmd-front-page.md`,
run after front/quillmd/site/ is final and after `frontdeploy.py render-vhost --repo . --write`. The act
refuses this file while a double-brace placeholder is left in it, and refuses any byte that differs from
the manifest. -->

HIPAA impact: none: a static public marketing page; no application, database, container or clinical path is touched, and the page carries no patient data (every sample on it is marked "Made-up sample").

Authority: the owner's direction D465, recorded verbatim in DECISIONS.md at **2026-11-29T04:57:22.767Z**
(session 799ffbc5):

> "got a new task for ya dude front has to be online asap put it into high priorty and run as many as much
> parrel you want it should be live today https://file.kiwi/6e7c5a1a#[the link's key, withheld from the
> repository] this is the file it hast front loading motion logos you can findout"

and his decision D466, recorded verbatim at **2026-11-29T05:19:55.401Z**:

> "for now make empty later i have to get a company email and i let you know to fix it"

(the lead's reading, told: "Book a demo" leads to the closing section, whose button says "Booking opens soon.",
until the owner sends the address).

His decision D467 (class d, removal), recorded verbatim at **2026-11-29T06:50:43.191Z**:

> "Make sure you delete old files on quillmd no n eeded for ama i will take BAA API Fable so fable its already
> ligal and updated with new brand new version of cpt and itgets udpated autoamticlly if anythign changed so idk
> if we need to do that or not"

(the lead's reading, told: the act serves the new page alone on quillmd.com and www.quillmd.com; every other path,
the old site's /about, /contact, /demo, /hipaa, /pricing, /privacy, /security, /signup, /terms and its assets,
answers a redirect to the new page instead of the old site. Nothing is deleted from disk in the act: the old
marketing container and its image (rollback tags kept, ruling #137) stay, serving no public traffic; stopping the
container is a later, separate step. The AMA question is not a blocker for the page.)

And his decision D468 (class a, product messaging), recorded verbatim at **2026-11-29T07:27:37.388Z**:

> "no dont do that dont put on coming soon please let be there and shows we have it"
> "no because no one is going to check my website  thats why im teeling you to put liek we have it and acutlly we
> have it its clsoe to be installed soon today or tommarrow"

(the lead's advice, given before it: the features are built but not yet live, release 3 in final testing and
Dictation Studio not installed, so presenting them as available is untrue until each is installed; "In final
testing" / "Pilot starting soon" offered as truthful wording. The owner decided otherwise, on his own site, for a
window he expects to be a day. The lead tells him if release 3 installs without either feature, so the page can be
corrected.)

The file is quillmd-front-page.zip (128,463 bytes, sha256
b2d920d9b18c854c96ab0e6b65bb47093c147ae15124fd11564120f83b4efc7f): a static page (index.html, site.css, site.js),
the logo files and a README. The lead's reading, recorded with D465 and told: the front page goes ahead of
release 3's remaining steps, which keep running. **The page's copy, after D468**: Fable's original copy for the
title, the meta and link-preview (og) title and descriptions, the hero sentence ("asks your coder only about what
the note leaves open."), the doctors' row ("Fewer questions, and only the ones the note doesn't already
answer."), the "What you get" cards (ICD-10-CM diagnosis codes, the audit agent, every specialty in the app; no
"Coming soon" tag), the Dictation Studio heading and introduction, and the footer ("CPT Studio and Dictation Studio
are live at cpt.quillmd.com"). Kept from D465's reading: "neurology" corrected to neurosurgery (the live category,
D390) in the hero, the specialties sentence and the sample card (63047, a neurosurgery sample); the free-credit
path removed (no offer exists, as the README directs); "Book a demo" kept, showing "Booking opens soon." until
the owner gives the booking address (D466); the fonts served from the page's own origin. D465's last line: the
repository's rules still apply to the deploy (a PR, its citation, the declaration). **And after D469** (the owner's
direction recorded at 2026-11-29T08:45:55.270Z: his AMA licence manager's rules covered before his 2026-12-03 licence meeting): no
shortened CPT description stands beside a sample code (each sample code's text is now the sample note's own words
or the coder's answer, in index.html and site.js), and the footer carries "CPT® is a registered trademark of the
American Medical Association. CPT © 2026 American Medical Association. All rights reserved." The page's copy is
the owner's (D468, D469); this act ships bytes and claims nothing about them.

The fonts are served from the page's own origin (front/quillmd/site/fonts/, the SIL Open Font License texts
beside them) instead of Google Fonts, so the page makes no outside request, and the CSP below allows none.

## What the act is

`front/quillmd/deploy/act.sh`, run through the ruled-act door from a clean, detached checkout of the merge
commit that lands this declaration (the lead creates it with the repository's worktree script):

```
cd /opt/meddoc-pro/.worktrees/quillmd-front-act-20261129        # clean, detached, at the merge commit
bash front/quillmd/deploy/act.sh --dry-run "$PWD"                # first: exit 0, writes nothing
RULED_ACT_MAX_SECS=3240 bash scripts/run-ruled-mutation.sh \
  --declaration docs/foundation/mutations/20261129-quillmd-front-page.md \
  -- bash front/quillmd/deploy/act.sh "$PWD"
```

It installs one new file of host nginx's and its link, and nothing else under /etc/nginx:
`/etc/nginx/sites-available/quillfront` and `/etc/nginx/sites-enabled/quillfront -> /etc/nginx/sites-available/quillfront`.
nginx.conf includes `sites-enabled/*` after `conf.d/*.conf` (empty here), in sorted order; `quillfront` sorts
after dealhunter, dealmason and leathererp and before quillmd, so its server block is the first one naming
quillmd.com and www.quillmd.com on 0.0.0.0:443 and [::]:443, and nginx uses it for those two names (nginx keeps
the first server naming a host on a socket and warns `conflicting server name ... ignored` for the later one;
CPT Studio's installer relies on the same rule for admin.quillmd.com). The quillmd vhost keeps every byte.
quillfront answers "/" and the page's own files from /var/www/quillmd-front/current and **every other path with a
301 to "/"** (D467): nothing on the two names is proxied to Caddy any more. The old marketing container, its image
and Caddy are not touched.

**`RULED_ACT_MAX_SECS=3240` is derived from the act's step bounds** (`bash front/quillmd/deploy/act.sh --budget`;
front/quillmd/deploy/steps.sh holds the table). Every step the act runs is bounded by `timeout -k 5` and run as a
background job the act waits for, so a trapped signal interrupts the wait at once (a foreground command holds
bash's trap until it returns). One step's worst case is its bound plus the kill-after; a root step adds its
`docker create` (10 + 5 s) and the removal the act always waits for (up to 33 s). Per phase, in seconds:

| phase | worst case | its steps (count x worst case each) |
|---|---|---|
| PRE | 1031 | image 1x20; git 7x20; helper 7x35; read-only 3x20; nginx -t 1x83; /etc/nginx listing 1x113; HTTP probe 1x245; check-cotenants 1x125 |
| STAGE | 336 | tar 1x65; stage 1x113; helper 2x35; read-only 1x20; swap 1x68 |
| VHOST | 532 | tar 1x65; install 1x83; nginx -t 1x83; helper 2x35; /etc/nginx listing 1x113; reload 1x98; read-only 1x20 |
| POST | 538 | HTTP probe 1x245; check-cotenants 1x125; read-only 1x20; /etc/nginx listing 1x113; helper 1x35 |
| rollback | 669 | stopping the running step 1x37; restore 1x83; nginx -t 1x83; helper 2x35; /etc/nginx listing 1x113; reload 1x98; HTTP probe 1x185 |

NEED = the five phases + 120 s margin = 3226 s, rounded up to the minute: 3240. The act refuses a smaller
ceiling in PRE, and starts the VHOST step only while the time left covers VHOST, POST and a full rollback
(NEED_C = 1859 s), so the door's ceiling cannot land in VHOST, POST or the rollback while every step keeps its
bound. If a signal arrives anyway (an operator's TERM, a lost terminal's HUP, the door's TERM 15 s before its
KILL), the act stops the running step's process group (TERM, KILL after 3 s) and, for a root step, removes its
container and waits until `docker ps -a --filter name=<it>` lists nothing; then: in PRE exit 1; in STAGE exit 3;
after the install began, the rollback. Within 20 s of the ceiling the rollback is the fast one (restore, nginx
-t, reload only; worst case 214 s, measured 3 s in the test, best effort inside the door's 15 s grace) and says
so; otherwise the full one, HTTP checks included. Each step's output is kept in the receipts.

Every root step is one named container through the documented route: `docker create --name <it> --rm -i
--pull=never --network none --pid=host --security-opt apparmor=unconfined -v /:/host alpine:3 chroot /host
/bin/sh -c <the step>`, then `docker start -a -i <it>` under the step's bound, then `docker rm -f <it>` until
docker lists no such container: the name exists before the bound starts, and once the step returns no part of
it can run later. A `docker ps` that cannot answer is never read as "gone": that step counts as failed (PRE
refuses; after the install, the act rolls back, and a rollback step that cannot be confirmed gone is exit 5). Every HTTP probe is
bounded (5 s connect, 10 s total). Expected wall time: one to two minutes. The act prints the door's completion
sentinel at its end.

The release directory is named after the act checkout's HEAD: `/var/www/quillmd-front/releases/<the first 12
hex digits of the merge commit>/`. The act refuses: a checkout that is not clean or not the top of its tree; an
act.sh that is not the checkout's own; a run outside the door (RULED_MUTATION_DECLARATION and
RULED_MUTATION_DECL_COMMIT unset); a declaration commit that is not an ancestor of HEAD; this file untracked or
modified; any line of the manifest below that differs from the checkout (every byte that ships and the program
that ships it); and ACT_TEST_* variables in production.

## The manifest (every byte that ships, and the program that ships it)

The act recomputes this block from the checkout and refuses on any difference, line for line. `quillmd-vhost`
is the live quillmd vhost as read for this declaration (front/quillmd/deploy/nginx/quillmd.baseline is a byte
copy), which is also cpt-studio/ops/install.py's QUILLMD_VHOST_AFTER: the act never writes it. `quillfront` is
the file the act installs (front/quillmd/deploy/nginx/quillfront, rendered from that baseline and the
locations template; the act also renders it again from the live file and compares). `csp` is the
Content-Security-Policy every new answer must carry exactly; `nginx-t-adds` are the warnings nginx -t must add,
exactly.

<!-- quillmd-front-manifest:begin -->
```text
quillmd-front manifest v2
quillmd-vhost   sha256=b3ab66023547790e861c3d12b39d8b268de8748ba6453f830194a4df6e4a3dbb bytes=7189 /etc/nginx/sites-available/quillmd, never written (= front/quillmd/deploy/nginx/quillmd.baseline = cpt-studio/ops/install.py QUILLMD_VHOST_AFTER)
quillfront      sha256=550a126db67b807c797eea83afb7edaeb0a6313766543e12916d43fdc8259fa9 bytes=8598 /etc/nginx/sites-available/quillfront (= front/quillmd/deploy/nginx/quillfront)
quillfront-link /etc/nginx/sites-enabled/quillfront -> /etc/nginx/sites-available/quillfront
template        sha256=9a941dce7ea1de2b5d654beb9d1357f63811ba666e1b7f8ada2d276afd901190 bytes=2067 front/quillmd/deploy/nginx/quillfront-locations.in
csp             default-src 'self'; script-src 'self' 'sha256-tXjxI0MNUdEZNCahvwMZoNYfKj+7j/00HTzkfgz9ALE='; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src 'self'; frame-ancestors 'self'; form-action 'self'; base-uri 'self'; object-src 'none';
nginx-t-adds    [warn] conflicting server name "quillmd.com" on 0.0.0.0:443, ignored
nginx-t-adds    [warn] conflicting server name "quillmd.com" on [::]:443, ignored
nginx-t-adds    [warn] conflicting server name "www.quillmd.com" on 0.0.0.0:443, ignored
nginx-t-adds    [warn] conflicting server name "www.quillmd.com" on [::]:443, ignored
program         sha256=a2d40f4dd7a80f4265bc25cc84feaca3e68931a00e1619c524f153ad01f4d079 bytes=39413 front/quillmd/deploy/act.sh
program         sha256=dfbcc90e8ca93de9df353c95ef40d110896e3383694402ad9a10274f27f32602 bytes=9193 front/quillmd/deploy/steps.sh
program         sha256=1507b95ab275854383485ce6caafadf61f06fede34c57170b28214d6c0fae47f bytes=94867 front/quillmd/deploy/frontdeploy.py
program         sha256=0e7c247864eb78658f5f811959889bda71515ce1161f0bc57687eaf67cca12af bytes=2476 front/quillmd/deploy/root/etc-state.sh
program         sha256=0a382e864e04d922656334f8b7ce3ca0c248d053864bb16fc73a4bc280f0e0c0 bytes=1751 front/quillmd/deploy/root/inspect.sh
program         sha256=8797406eee9ef096e949a80ff9b3d75ea293c60d91d1579269758dcac9317e35 bytes=3159 front/quillmd/deploy/root/install.sh
program         sha256=57ff66d114b9c10da0c4e070ae53e0ed61c0f97cdfd2669dd5e58a5679a244be bytes=2710 front/quillmd/deploy/root/lib.sh
program         sha256=6f78afc8e26d183c57ded08e44fb33f66c7c54f914f229c4cbc766e6b5ef062a bytes=557 front/quillmd/deploy/root/list.sh
program         sha256=4416bebdd62d6a6b7665f2b92c497a2db7c4a43488a46cbda9ea849dbd2abb06 bytes=194 front/quillmd/deploy/root/nginx-test.sh
program         sha256=498f806aacf5e2321f2418d1ec7c242de50a27f981cfb505b11d3bfe1ba28a6a bytes=1816 front/quillmd/deploy/root/reload.sh
program         sha256=94f80c8e64f8604cfe263ce2814f54e8cf6ccfb4b0e41dd48961f0dbc19c3c11 bytes=2132 front/quillmd/deploy/root/restore.sh
program         sha256=f3aa593698eb2aab42dbc08ff2905c9f57cfa5e367a51573dd7b083fe2523a36 bytes=2845 front/quillmd/deploy/root/stage.sh
program         sha256=553b770d08a54d3fea725266b3478f1c82d332b52dba26f05049a1c1766d2b0b bytes=1055 front/quillmd/deploy/root/swap.sh
program         sha256=605ccd17e0580d8096a952bcd92e1c3f0db6594ab37a570483096a075895992f bytes=114 front/quillmd/deploy/root/workers.sh
site            sha256=079b3204dc18c6e0dba3f8ea1e5e2493c887fac4ebde8d273b2d873421dbff26 bytes=14277 fonts/fonts.css
site            sha256=b393cb01867c919b44381512120dc3e4c954c7b47e2035c405f3a324799a4d29 bytes=4387 fonts/gelasio-OFL.txt
site            sha256=ba5b902e472cfe3456eba6b2d8fcf2d237988ff181d8da3cb5cf839de989ab15 bytes=34832 fonts/gelasio-latin-400-500.woff2
site            sha256=0a06efba3949d19ad4cb02d20d1d28f970fcd881183a927bffeb59f154aa1d04 bytes=21800 fonts/gelasio-latin-400-italic.woff2
site            sha256=2f3f0cd292326e19687d727f87400d91632ab2ab3a0020a187ce22db6f358961 bytes=40592 fonts/gelasio-latin-ext-400-500.woff2
site            sha256=26f380d3380520ef7c3873613a389e21db91ae1063d8ba341af28364ac6b2e03 bytes=25628 fonts/gelasio-latin-ext-400-italic.woff2
site            sha256=b3821ae0b75577df51fb3af429fdfc3e74f7947a081830551ed8d450e674ceae bytes=10700 fonts/gelasio-vietnamese-400-500.woff2
site            sha256=3a7e191adcdccb0f34d3671abb4e322ba31e8d8b3c9f2b32e8a24820cf774a72 bytes=6848 fonts/gelasio-vietnamese-400-italic.woff2
site            sha256=7e6b2818edbd8f6a01ae80641cc8f16a51080d08fb4e532be3a0b6f74adb07da bytes=4456 fonts/ibm-plex-mono-OFL.txt
site            sha256=1431edf60f08a3d3c88c83a2919cfce1b53149939375adb2ac4f587efeed80af bytes=8324 fonts/ibm-plex-mono-cyrillic-400.woff2
site            sha256=ef2d8c602770429638da4674c489da3375542ec5c9b856d0623060025831b59c bytes=8456 fonts/ibm-plex-mono-cyrillic-500.woff2
site            sha256=f8c22ec1804bd6966b70f43ac7c327025645b4c09597117fca2a5a6c750106fe bytes=6912 fonts/ibm-plex-mono-cyrillic-ext-400.woff2
site            sha256=3febe5c7f22e4b07b4552738673c3dbe8bced2dc5f48b866edf7ccd9552d109a bytes=6972 fonts/ibm-plex-mono-cyrillic-ext-500.woff2
site            sha256=7ced53420784c93cecccb7c27237594f0e41e5a7990581565f0aef8eda9e9d2f bytes=14648 fonts/ibm-plex-mono-latin-400.woff2
site            sha256=6e618344335cc436ffd25deba4f4cb5a60ca6c3a4832e67f236ca43922f74eea bytes=14904 fonts/ibm-plex-mono-latin-500.woff2
site            sha256=7ba7a2b0f611cda114878d9412ed356481ee5232c7b188ac2fad4d01dd6c4263 bytes=13356 fonts/ibm-plex-mono-latin-ext-400.woff2
site            sha256=18f641271b1393a07e1cc09e3528b1abcf4eb7294b454c8a3561d1455abb12c6 bytes=13400 fonts/ibm-plex-mono-latin-ext-500.woff2
site            sha256=afe2b708d2857614368aaa41aff592e2eac2395ca40efc101381741f141bc5be bytes=5340 fonts/ibm-plex-mono-symbols2-400.woff2
site            sha256=a0e4fc6b0fbad87effb4dcf57955b5b5112ab7c7c07c3722d47cb50b4f8f32ef bytes=5348 fonts/ibm-plex-mono-symbols2-500.woff2
site            sha256=aeaa5b49508dca08599d12f8782b5d24366418d8dfc57d391589458dbe8b0d77 bytes=5852 fonts/ibm-plex-mono-vietnamese-400.woff2
site            sha256=c634bd5a48b1b2891f1ceab494f4322229ca28a36ff2e49e75e88f0defb902be bytes=6012 fonts/ibm-plex-mono-vietnamese-500.woff2
site            sha256=5b9321a4298cfeb6b34354164a1c3afc3db114569984c502b9b35d988fd58c57 bytes=4377 fonts/inter-OFL.txt
site            sha256=71d5ee93cc1e9f1d520a3a8b66456de18c7879d8df09d57fcd2eaff75fef0075 bytes=18748 fonts/inter-cyrillic-400-500-600.woff2
site            sha256=ca157063339ac4ad418f214f3abfed119b0798ab4d377386ce5c9e5a7a435ebd bytes=25960 fonts/inter-cyrillic-ext-400-500-600.woff2
site            sha256=1be3448e292fbf05ffe176fe1e43f135013d50b1e7d324ad1a558f623d3bb6f6 bytes=18996 fonts/inter-greek-400-500-600.woff2
site            sha256=6e9e020a25f9b56d418f2c085b1d3c09725a4da23fe693a5b463064606732190 bytes=11232 fonts/inter-greek-ext-400-500-600.woff2
site            sha256=3100e775e8616cd2611beecfa23a4263d7037586789b43f035236a2e6fbd4c62 bytes=48256 fonts/inter-latin-400-500-600.woff2
site            sha256=34b9c504cab7a73e37b746343a449132e56cf7b5481af2cb81dc74dcff25c956 bytes=85068 fonts/inter-latin-ext-400-500-600.woff2
site            sha256=5c66f9e07e90c6d4ac4922cc68d60de26c17b1858e677fb5e603fce3952b3ff2 bytes=10252 fonts/inter-vietnamese-400-500-600.woff2
site            sha256=b7caf4ea843f751673d406c5ab8e7b509dd4d4c47a326f69e2466dfce089b82f bytes=31549 index.html
site            sha256=9ccb0db217331ca107e0a49131fd426b414c66768b95ef51b9acc58122b136cb bytes=36606 site.css
site            sha256=e6d1388425ea89aa958ce598134164897011a887403f05d3dd28d1b0ef19d79a bytes=78152 site.js
site-files      32
site-tree       sha256=d9fba7e748b273cfafc19f085282bd23008d42e447f10aa75ce485f9ef33b64c
```
<!-- quillmd-front-manifest:end -->

## Baseline (read-only, 2026-11-29T05:12Z to 07:40Z; PRE re-reads the file facts and the answers in the table and refuses on a difference; the co-tenant rows below are reference values)

- `/etc/nginx/sites-available/quillmd`: sha256 `b3ab66023547790e861c3d12b39d8b268de8748ba6453f830194a4df6e4a3dbb`,
  7,189 bytes, 166 lines, 644 root:root, modified 2026-11-23 19:18:32Z; `sites-enabled/quillmd` is the symlink
  `../sites-available/quillmd`. This is `QUILLMD_VHOST_AFTER` in cpt-studio/ops/install.py on origin/main
  0e8e92f2 (line 277; `QUILLMD_VHOST_BEFORE = e9aa049d...` at line 276), and CPT Studio's coupling invariant reads
  "after" today (quillmd-cpt names admin.quillmd.com on 443). Its :443 block for `quillmd.com www.quillmd.com`
  (lines 23 to 57): `listen 443 ssl http2;`, `listen [::]:443 ssl;`, the quillmd.com certificate, key and
  `ssl_protocols TLSv1.2 TLSv1.3`, `client_max_body_size 200m`, one location, `location /`, proxying to Caddy at
  https://127.0.0.1:8443.
- `/etc/nginx/sites-available/quillfront` and `/etc/nginx/sites-enabled/quillfront` do not exist. `/var/www/quillmd-front`
  does not exist.
- `/etc/nginx/`: nginx.conf (sha256 196a622c...4b5504dca), mime.types (36c77daa...bce464d), an empty conf.d and
  modules-enabled, nine files in sites-available (default, dealhunter, dealmason, leathererp, quillmd, quillmd-cpt,
  quillmd-email-preview and its password file, quillmd-staging, voice.kasitcorp.com), eight links in
  sites-enabled, four snippets (fastcgi-php.conf, founder-dashboard-callback.conf, founder-telephone-callbacks.conf,
  snakeoil.conf), two older backups in vhost-backups. The newest change under it: sites-available/quillmd-cpt and
  its directory, 2026-11-28 16:30:06.74Z (CPT Studio release 2's install).
- nginx 1.24.0-2ubuntu7.21; the master is pid 1537, running since the host booted (2026-11-26 06:47:58Z); its 40
  running workers since 2026-11-28 16:30:07.06Z, the reload that followed that install (0.32 s after its last
  write; computed from /proc/uptime and each worker's start time, sub-second).
- The sockets and their default servers (the first server on each; nobody uses `default_server`): 0.0.0.0:443
  dealmason, [::]:443 leathererp, 0.0.0.0:80 dealhunter, [::]:80 leathererp, 0.0.0.0:9443 and [::]:9443
  quillmd-email-preview. quillmd.com and www.quillmd.com on 0.0.0.0:443 and [::]:443: the quillmd vhost's block.
  No AAAA record exists for either name (visitors arrive over IPv4); [::]:443 answers locally.
- `nginx -t` passes with two warnings: `protocol options redefined for 0.0.0.0:443`, in sites-enabled/quillmd and
  in sites-enabled/voice.kasitcorp.com (measured with the live configuration set in the routing test below).
- The answers, read through this nginx (127.0.0.1 and [::1], the real name as SNI and Host) and through DNS:

| request | answer now |
|---|---|
| `https://quillmd.com/`, `https://www.quillmd.com/` (IPv4 and IPv6) | 200 `text/html; charset=utf-8` via Caddy, not the new page's bytes (the old site; `x-powered-by: Next.js` and 25,069 bytes when read, not re-checked) |
| `https://quillmd.com/privacy`, `/terms`, `/pricing`, `/hipaa`; `https://www.quillmd.com/privacy` | 200 via Caddy, text/html (the old site's pages; /about, /contact, /demo, /security and /signup too, read 08:50Z, not re-checked by PRE) |
| `https://quillmd.com/_next/static/chunks/2g4_jax_gdt_m.css` (the first stylesheet /privacy links) | 200 via Caddy, `text/css; charset=UTF-8` |
| `https://quillmd.com/site.css`, `/site.js`, `/fonts/<a font>.woff2`, `/index.html` | 404 via Caddy (the old site's 404) |
| `https://quillmd.com/fonts/` | 308 to https://quillmd.com/fonts, via Caddy |
| `https://pro.quillmd.com/` | 410, the decommission text |
| `https://app.quillmd.com/` | 302 to https://app.quillmd.com/login/?next=/ |
| `https://admin.quillmd.com/` | 302 to https://admin.quillmd.com/login/ |
| `http://` quillmd.com, www, app, admin, pro | 301 to `https://<the same host>/` |
| `bash scripts/check-cotenants.sh` (origin/main's) | exit 0 expected; PRE requires it |

- Every other name this nginx serves (derived by the act from every file in `/etc/nginx/sites-enabled`, 30 rows;
  read 2026-11-29T05:40Z): dealhunter `http://5.231.107.93/` 200; dealmason http 301 (x2), https
  "tls-verify: unable to get local issuer certificate" (x2); leathererp http 301 (x5), https the same tls-verify
  error (x5); QuillMD http 301 (x5), `https://pro.quillmd.com/` 410, `https://app.quillmd.com/` 302;
  `http://cpt.quillmd.com/` 301, `https://cpt.quillmd.com/` 302 to /login/?next=/, `https://admin.quillmd.com/`
  302 to /login/; `https://app.quillmd.com:9443/` 303 to https://app.quillmd.com/login/;
  `http://staging.quillmd.com/` 301, `https://staging.quillmd.com/` 200; `https://voice.kasitcorp.com/` 502,
  `http://voice.kasitcorp.com/` 301. **These are reference values.** The act's invariant is that POST finds every
  row exactly as its own PRE recorded it minutes earlier (status, resolved Location, or the TLS error); a co-tenant
  that changed on its own between this reading and PRE is printed by PRE and is not ours.
- **Clinical counts: not taken, and this is the stated exception to the rule that the clinical-count row is never
  omitted.** No database is touched and nothing is counted: this act opens no database, application container or
  clinical path and sends no request to a clinical route, so nothing it does can move a visit, patient or
  signature count, and there is no count to compare.

## What changes

1. **`/etc/nginx/sites-available/quillfront`**: new, 644 root:root, the manifest's `quillfront` bytes (8,598 bytes):
   a header comment, then the quillmd vhost's :443 block for `quillmd.com www.quillmd.com` **up to its upload
   limit, verbatim** (its two listen lines `listen 443 ssl http2;` and `listen [::]:443 ssl;`, its server_name, the
   same ssl_certificate and key paths and ssl_protocols), and in place of what only that block's proxy to Caddy
   needed (`client_max_body_size 200m` and its `location /`, which also read the vhost's map
   `$connection_upgrade_qmd`; D467; nginx.conf sets no body limit, so nginx's default of 1 MB applies on the two
   names: a request carrying a larger body gets 413 instead of the 301, and nothing there reads a body) five locations: `location = /` (`try_files /index.html =404; charset utf-8;`),
   `location = /site.css`, `location = /site.js` and `location ^~ /fonts/` with a nested `location ~ \.woff2$`,
   each with `root /var/www/quillmd-front/current;` and its own `Cache-Control`, and last `location /`:
   `absolute_redirect off; return 301 /;` with `Cache-Control: no-cache` (every other path a 301 to "/"). Each
   carries the six security headers written into the location (Strict-Transport-Security,
   X-Content-Type-Options, X-Frame-Options, Referrer-Policy and Permissions-Policy with Caddy's MODE B values, and
   the CSP of the manifest's `csp` line, each `add_header ... always`; written into the file rather than an
   included snippet, so the act's own paths under /etc/nginx are exactly two). Nothing is proxied and no map or
   variable of the quillmd vhost is used: nginx loads quillfront with or without that vhost (the routing test runs
   nginx -t with quillfront alone; the renderer refuses a proxy directive, an include, a variable of the vhost's
   maps, and any directive the quillmd block might gain after its upload limit). It arrives through a private folder
   `/var/www/quillmd-front/attic/.incoming-<UTC>-<pid>/` (removed once empty), is checked, and is moved into place
   after the quillmd vhost's sha256 is checked once more and both quillfront paths are confirmed absent.
2. **`/etc/nginx/sites-enabled/quillfront`**: new, the symlink `-> /etc/nginx/sites-available/quillfront`, made in
   one step after the file is in place and read back. nginx reads the file only through it.
3. **What nginx does with the two names** (the routing test, on the live configuration set): quillmd.com and
   www.quillmd.com on 0.0.0.0:443 and [::]:443 are answered by quillfront's block; the quillmd vhost's block for
   them no longer answers (it is unchanged; nginx ignores its two names). No other name on any socket moves, and
   no socket's default server moves (dealmason's and leathererp's load first). **The accepted nginx -t
   warnings**, exactly: four added, `conflicting server name "quillmd.com" on 0.0.0.0:443, ignored`, the same for
   `www.quillmd.com`, and both on `[::]:443`; and the existing `protocol options redefined for 0.0.0.0:443 in
   /etc/nginx/sites-enabled/quillmd` now names `/etc/nginx/sites-enabled/quillfront` instead (the same socket, the
   same listen line: quillfront carries it and loads first). Nothing else is added or removed; the act's
   comparison refuses any other difference. (The warnings do not say which block wins; the routes check in PRE
   and the POST probes do.)
4. **`/var/www/quillmd-front/`**: new, 755 root:root: `releases/<sha12>/` holding every file of
   front/quillmd/site/ (the manifest's `site` rows; directories 755, files 644, root:root), and the symlink
   `current -> releases/<sha12>`, made by renaming a new symlink over it. **After a failed attempt** (only while
   quillfront's file and link are absent, so nothing serves /var/www/quillmd-front; PRE checks it, and STAGE checks
   it again right before it moves anything), PRE accepts what that attempt left (`releases/` holding only
   `<12 hex>` and `.staging-<12 hex>-<UTC>-<pid>` directories, `current` pointing at a release, `.current-*` links,
   `attic/`), and STAGE **moves `releases/`, `current` and any `.current-*` aside, whole, into
   `/var/www/quillmd-front/attic/<UTC>-stage/`** (renamed, never deleted) before it stages the new release. Anything
   else there is not ours and refuses.
5. **On a rollback**: the link, then the file, moved aside into `/var/www/quillmd-front/attic/<UTC>-rollback/`
   (renamed, never deleted), each only if it is ours.
6. **nginx reloaded once** (SIGHUP to the master): the master keeps its pid; every running worker afterwards is a
   new one; old workers may finish open connections as "shutting down".
7. **On quillmd.com and www.quillmd.com only**: `/` answers the new page; `/site.css`, `/site.js` and
   `/fonts/<file>` answer 200 from nginx (were the old site's 404); `/fonts/` answers 404 from nginx (was the old
   site's 308). **Every other path on both names answers `301` with `Location: /` from nginx** (D467; were the old
   site's pages and assets through Caddy: `/privacy`, `/terms`, `/pricing`, `/hipaa`, `/about`, `/contact`,
   `/demo`, `/security`, `/signup` 200, `/_next/...` 200, `/index.html` 404): the query string is dropped, the
   answer is `no-cache` (a browser asks again instead of keeping the 301), and http:// first gets the quillmd
   vhost's unchanged 301 to https://, then this one.
8. The act's receipts: `$HOME/quillmd-front-act/<UTC>-<pid>/` (outside the repository): the log, every step's
   output, the PRE and POST observations, the stage listings, the nginx -t outputs, the three listings of
   /etc/nginx, the result.
9. **CPT Studio's installer** (`cpt-studio/ops/install.py`, origin/main 0e8e92f2): it pins the quillmd vhost at
   QUILLMD_VHOST_AFTER or QUILLMD_VHOST_BEFORE and refuses its phases otherwise. This act never writes that file, so
   the coupling keeps reading "after" and its phases (preflight, app, switch-back, cert, https-vhost, ingress,
   ingress-rollback, rollback-app, rollback-vhost) run as before; the act checks QUILLMD_VHOST_AFTER in the
   checkout equals the manifest, and the live file equals it, in PRE and POST. Two readings of the new file by
   that installer: (a) its nginx -t comparisons take their baseline at the start of each phase, so the warnings
   above are part of the next phase's baseline; an ingress intent recorded before this act and completed after it
   would compare with warnings recorded before, see these as added and refuse (fail-safe), so the two must not
   interleave; (b) its verify phase compares sites-available and sites-enabled with its newest preflight receipt:
   a preflight taken before this act lists no quillfront, so verify reports "sites-available differs from the
   baseline plus quillmd-cpt" until its preflight (read-only) is run again after this act. Its routing snapshot
   (status and certificate per name) and check-cotenants.sh's rows (status codes) do not change: quillmd.com and
   www answer 200 with the same certificate.
10. **The old site off quillmd.com** (D467): the old marketing container and Caddy get no request for quillmd.com or
   www.quillmd.com once quillfront is loaded (nothing is proxied); they are not stopped, restarted or changed, and
   every other host Caddy serves answers as before. A rollback (or taking the page down by hand) brings the old
   site back on every path of the two names, through the quillmd vhost's unchanged block.

## Expected after the act (POST; every value exact, every row required)

On `https://quillmd.com` and `https://www.quillmd.com`, through this nginx, over IPv4 (127.0.0.1) and IPv6 ([::1]):

| path | status | content-type | cache-control | body |
|---|---|---|---|---|
| `/` | 200 | `text/html; charset=utf-8` | `no-cache` | index.html's bytes (its manifest sha256) |
| `/` with `Accept-Encoding: gzip` | 200, `content-encoding: gzip` | | | unzips to index.html's bytes |
| `HEAD /` | 200 | | | `content-length` = index.html's size |
| `/site.css` | 200 | `text/css` | `no-cache` | site.css's bytes |
| `/site.js` | 200 | `application/javascript` | `no-cache` | site.js's bytes |
| `/fonts/<every .woff2>` | 200 | `font/woff2` | `public, max-age=31536000, immutable` | the file's bytes |
| `/fonts/fonts.css` and every other file under fonts/ | 200 | `text/css`, `text/plain` | `no-cache` | the file's bytes |
| `/fonts/` | 404 from nginx | | | (no listing) |
| `/privacy`, `/terms`, `/pricing`, `/hipaa`, the stylesheet PRE found on /privacy, `/index.html` (and `/privacy` over IPv6) | **301**, `location: /` (or `https://<the same host>/`) | | `no-cache` | (nginx's 301 page) |

Every one of those answers carries, exactly once each and with exactly these values:
`strict-transport-security: max-age=31536000; includeSubDomains; preload`, `x-content-type-options: nosniff`,
`x-frame-options: SAMEORIGIN`, `referrer-policy: strict-origin-when-cross-origin`,
`permissions-policy: microphone=(self), camera=(self), geolocation=()`, `content-security-policy:` the manifest's
`csp` line; and no `via` header (it did not pass through Caddy).

And: nothing on the two names answers via Caddy (the 301 rows above are D467's change; PRE recorded those paths
as the old site's 200, the stylesheet 200 text/css, `/index.html` 404, all via Caddy); unchanged: pro 410 with
its text; app 302; admin 302 to https://admin.quillmd.com/login/; the five http names 301 to https; every
co-tenant row exactly as PRE recorded it; through DNS, `https://quillmd.com/` and `https://www.quillmd.com/`
answer index.html's bytes, not via Caddy; `bash scripts/check-cotenants.sh` exits 0; the quillmd vhost's sha256
is still `QUILLMD_VHOST_AFTER` (`quillmd-vhost`); quillfront's file is the manifest's bytes, 644 root:root, and its
link points at it; the listing of /etc/nginx equals PRE's plus exactly those two paths; the nginx master is PRE's
pid and none of its running workers is one PRE read.

## Must not change

- **Every byte of `/etc/nginx/sites-available/quillmd`.** The act never writes it: PRE requires its sha256 to be
  QUILLMD_VHOST_AFTER, the install step checks it twice more right before it writes, and POST asserts it still is.
- **Every other file under `/etc/nginx`**, quillfront's two paths aside: nginx.conf, mime.types, conf.d,
  modules-enabled, every other vhost in sites-available and sites-enabled (default, dealhunter, dealmason,
  leathererp, quillmd-cpt, quillmd-email-preview and its password file, quillmd-staging, voice.kasitcorp.com),
  the four snippets, the two older backups. **Measured**: PRE takes a listing of every entry (type, mode, owner,
  size, sha256 of every regular file, every link's target; root reads it, nothing is printed but names and
  sha256s); the act takes it again right before the reload and at POST and compares: any difference refuses the
  reload and rolls back (before the reload: without reloading, so somebody else's change is not shipped by us;
  at POST: with a reload, which then loads it too, and says so).
- **Every file the loaded configuration names outside /etc/nginx** (from `nginx -T`: certbot's
  options-ssl-nginx.conf, the dhparam file, every certificate and key of every co-tenant): their size and times,
  followed and not, compared the same way. The act's own code only stat()s them; nginx itself loads the
  certificates and keys when it runs `nginx -t` and `nginx -T`, as it does at every reload.
- **Nothing pending**: PRE refuses if any entry under /etc/nginx, or any file the configuration names, changed
  (its mtime or ctime, nanoseconds) after the oldest running nginx worker started (computed from /proc/uptime,
  sub-second; 50 ms tolerance): a reload by this act would ship somebody else's pending edit or a renewed
  certificate. Today the newest change is 0.32 s older than the workers.
- `/etc/letsencrypt` (every certificate, key, renewal configuration and the ACME account), `/var/www/certbot`,
  `/var/www/quillmd-staging`, `/var/www/html`, `/var/www/Ashtech`.
- Every container, image, volume and database: none is started, stopped, restarted, pulled, pruned, read or
  written, apart from the act's own short-lived `alpine:3` root-step containers (`--rm`, no network, each removed
  and confirmed gone). Caddy, its container, the Caddyfile and its internal certificates; the marketing container;
  the doctor application; CPT Studio; the clinical counts (not reachable by this act).
- **The old marketing container, its image and its rollback tags (ruling #137), and Caddy** (its container, the
  Caddyfile, its certificates): not stopped, restarted, removed or written (D467: stopping the container is a later,
  separate step). They stop receiving quillmd.com and www.quillmd.com traffic and nothing else: every other host
  Caddy serves (app, admin, pro, cpt, staging and the rest, all read by POST's co-tenant rows) answers as before.
- Every co-tenant's answer and every other name's server; every socket's default server; the nginx master process
  (a reload, never a restart); DNS and CloudFlare (grey-cloud, DNS only); every QuillMD host other than
  quillmd.com and www.quillmd.com.
- Every CPT Studio file (`quillmd-cpt`, its certificate lineage, its containers and data) and its installer's
  coupling reading ("after").

## Validation

1. The dry-run from the act checkout exits 0 (it runs every read-only PRE check, prints every step, and writes
   nothing: no docker, no root, no receipt; its /etc/nginx listing is times only, read as the invoking user).
2. The act exits 0, its log ending `RESULT: exit 0`, and every PRE and POST row above green in the receipts.
3. Then the lead's own look at the live page in a real browser: **the page README's "Check on the live page" list,
   amended to the D465/D466 state**: checks 1 to 10 as the README writes them; check 11 now reads: "Book a demo"
   (header, hero, closing section) brings the closing section into view, and its button, pressed, shows "Booking
   opens soon." (D466: no booking address yet); there is no "Try it yourself" and no "Get free credit" (D465: no
   free-credit offer exists, so that path was removed); check 12, the console: no errors and no 404s. Also: the
   fonts load from quillmd.com/fonts/; the old pages (/privacy, /terms, /pricing, /hipaa) and an old asset path land
   on the new page (a 301 to "/", D467); the browser tab shows the Q mark; the page's title and link preview read
   "QuillMD: CPT Studio and Dictation Studio", and no "Coming soon" appears anywhere on the page (D468). Physical
   phones as the README asks.

**Open owner items, recorded here and not blockers** (the owner decides; the page goes live without them):

- a coder's check of the sample codes: 45385, 45380-59, 45384-59, 43239, **63047 (neurosurgery, which replaced
  95910 with the neurosurgery sample)**, 20610 and J3301 x 4; the README asks for it before launch;
- the AMA question: whether the AMA licence covers showing CPT codes on a public page (the footer carries "CPT is a
  registered trademark of the American Medical Association.");
- the old site's `/terms` and `/privacy` pages are **redirected to the new page** (D467): the new page has no terms
  or privacy page of its own and links to none; whether it needs them is the owner's;
- D468: the page presents ICD-10-CM codes, the audit agent and Dictation Studio as available; the lead tells the
  owner if release 3 installs without either feature (and while Dictation Studio is not installed), so the page
  can be corrected (a new release of the page: README, Afterwards);
- stopping the old marketing container (D467's later, separate step).

## Rollback, and its limits

- **Automatic, in the act**: any failure after the install step begins (the install not completing, nginx -t
  failing or not adding exactly the declared warnings, /etc/nginx not as PRE listed it, the reload not
  confirmed, any POST row, the co-tenant check, a signal) runs (e): `root/restore.sh` moves the link aside **only
  if it is ours** (a symlink to /etc/nginx/sites-available/quillfront), then the file **only if its bytes are
  ours**, both into `/var/www/quillmd-front/attic/<UTC>-rollback/`, and **refuses to touch a third state**
  (somebody else's change); then nginx -t (its warnings compared with PRE's and reported), the listing of /etc/nginx
  compared with PRE's, the reload and its confirmation, and the old site confirmed back on `/` (via Caddy) with
  every co-tenant row compared again. Exit 4. **The reload in the rollback**: always when the act's own reload was
  attempted (nginx may be running quillfront); when it was not, only if /etc/nginx is exactly as PRE read it (the
  reload then loads what PRE found loaded); otherwise not, and the difference is reported as the finding: nginx
  never loaded quillfront, and a reload would ship somebody else's change. If any of that cannot be completed:
  exit 5 with the manual commands printed.
- After a signal within 20 s of the door's ceiling the rollback is the fast one (restore, nginx -t, reload when it
  must) and skips the HTTP checks; the result says so.
- **A signal during the rollback is ignored**: `rollback()` begins with `trap '' TERM INT HUP`, so a TERM, INT or
  HUP that arrives while it runs (an operator's, the door's) is dropped and the rollback runs to its end (exit 4,
  or 5 if a step of it fails); its steps keep their bounds. Only a KILL stops it (NEED_C keeps the door's KILL out
  of it). Before this, a TERM during the restore step abandoned the rollback (exit 5) with quillfront installed and
  loaded (the check of the repair, experiment X3).
- The rollback brings the old site back on every path of the two names (the quillmd vhost's unchanged block,
  through Caddy): the rollback probe checks `/` and `/privacy` on both hosts via Caddy.
- A refusal of the install step before it writes anything under /etc/nginx (the quillmd vhost changed after PRE,
  a quillfront path appeared): exit 3, nothing nginx reads was written.
- **Later, by hand** (an incident after a successful act): through the documented root route, move
  `/etc/nginx/sites-enabled/quillfront` aside (only if it is the link to sites-available/quillfront), then
  `/etc/nginx/sites-available/quillfront` (only if its sha256 is the manifest's `quillfront`), `nginx -t`, reload,
  and check `https://quillmd.com/` answers via Caddy and `scripts/check-cotenants.sh` exits 0. Both names go back to
  the quillmd vhost's block, which was never changed. Recorded as its own act.
- Left in place by every rollback, inert (nothing reads them once the link is gone): `/var/www/quillmd-front/` and
  its attic. **A rerun after a failed attempt is safe at any commit**: PRE accepts the earlier attempt's release and
  `current`, and STAGE moves them aside (What changes, 4).

## Measured before this declaration

The act's tests (front/quillmd/deploy/tests/, `bash front/quillmd/deploy/tests/run-all.sh`), none of which changes
the live host, on the files staged for this commit (the final pass's run, 2026-11-29T09:07:04Z to 09:14:56Z, after
D467, D468 and the repair check's low finding; every program, site, quillfront, template and test file
byte-identical before and after it; one sentence of this file and of the README was added during it, and this
section after it, the manifest block untouched):

- **Unit** (`test_frontdeploy.py`): quillfront is the quillmd block's head verbatim, up to its upload limit, then
  the page's five locations and nothing of the proxy (no `proxy_*`, no `client_max_body_size`, no map variable);
  `location /` is exactly `absolute_redirect off` and `return 301 /` with the headers; the refusals (the anchor
  doubled or missing, anything else after it, the block missing or doubled, a bad template, a template that
  proxies, includes or reads `$connection_upgrade_qmd` as `$v` or `${v}`, a `location /` that is not the 301);
  POST's 301 check on made-up answers (`/` and `https://<host>/` pass; another host's, another path, 200, 302, 308,
  via Caddy, no `no-cache`, a missing or doubled header fail); the declared warnings; the nginx -t comparison; the
  routes; the /etc/nginx listing comparison; the freshness check, sub-second; CPT Studio's pin, and its own reader
  (taken from cpt-studio/ops/install.py) reading quillfront as one block for the two names with its routing targets
  unchanged; the manifest; the budget this file names. 48 of 48. Five mutants (each new refusal or check removed in
  turn) each fail the suite.
- **nginx routing, the live configuration set** (every file /etc/nginx loads mounted read-only into
  nginx:1.24.0-alpine, `--network none`, every certificate, key, dhparam and password file a dummy): nginx -t
  passes before and after; it adds exactly the four declared warnings and the quillmd vhost's protocol-options
  line names quillfront; **nginx -t passes with quillfront alone in sites-enabled** (the previous quillfront, with
  the proxy, fails that: `unknown "connection_upgrade_qmd" variable`); the routes move exactly the 4 (name, socket)
  pairs from the quillmd vhost to quillfront and no default server; at runtime, through a curl container in the
  same network namespace, those 4 answer the page from quillfront, **`/privacy` on them answers a 301 to "/"**
  (before: 502, the quillmd vhost's proxy with no Caddy in the container), and the other 59 probes (every name on
  every socket, and an unknown name on each: dealmason's certificate on 0.0.0.0:443, leathererp's on [::]:443)
  answer exactly as before; the quillmd vhost is QUILLMD_VHOST_AFTER before and after; negative controls: the same
  file sorted after quillmd wins nothing (and redirects nothing), a broken one fails nginx -t. 52 of 52. The same on
  the fixture set: 49 of 49.
- **End to end** through a copy of the door against throwaway hosts (root steps through docker create + start -a):
  the happy path (exactly two new paths under /etc/nginx, the quillmd vhost untouched, the page's bytes and
  headers, Chromium under the CSP with no refusal, error or failed request; POST 102 of 102 rows; on both hosts
  `/privacy`, `/terms`, `/pricing`, `/hipaa`, the old stylesheet, `/index.html`, `/about`, an unknown path and
  `/fonts` answer a 301 to "/" from nginx, not via Caddy, with the CSP and no-cache, and a query string is dropped;
  `/fonts/` is still the page's 404), a rerun refused, faults rolled back (after one, `/privacy` on both hosts is
  the old site's page again, via Caddy), a failed attempt then a new commit then a successful rerun (F-3), a real
  content fault, the quillmd vhost raced (exit 3), a third party's change at rollback (exit 5), a fault before any
  reload then a rerun, a pending edit refused, a change before the reload (rolled back, not reloaded: the same
  workers), a change after it, the dry-run. 103 of 103.
- **Signals** (F-2): the door's own ceiling (`timeout -k 15 60`) in the POST probe and in a root step: the step
  stopped (its container confirmed gone), the fast rollback, RESULT 3 s after the signal, nothing of the step left;
  an operator's TERM: the full rollback with its HTTP checks; **TERM, HUP and INT sent to the act while its
  rollback's restore step runs: ignored, the rollback completes** (exit 4, reloaded, the old site back, /etc/nginx as
  before, no MANUAL ACTION). 47 of 47. The same test against the act without `trap ''` in the rollback: exit 5,
  MANUAL ACTION, quillfront still installed and loaded (10 rows fail, all in that scenario).
- **The production root route against a scratch root** (F-5): real steps, a step outrunning its bound and one
  stopped by a signal (removed, confirmed gone, and 12 s later nothing of them had run), a failing `docker ps` not
  read as gone. 14 of 14.
- **The dry-run on this host**: exit 0, no docker call, nothing written, the quillmd vhost, /etc/nginx, /var/www and
  the nginx processes unchanged; PRE's HTTP rows 24 of 24 on the live hosts (`/pricing`, `/hipaa` and
  `https://www.quillmd.com/privacy` included: 200 via Caddy); quillfront rendered from the live quillmd vhost equals
  the checkout's; the freshness check's margin 325 ms. 8 of 8.
- **The page** (the site's own QA, final/tools/qa_final.cjs and qa_sideways.cjs, under the strict headers, at
  1440x900, 1100x760, 800x1100, 390x844 and 360x740, and with reduced motion): 0 console errors, 0 page errors, 0
  failed requests, 0 requests to another host, 0 CSP violations; all 42 font faces load from /fonts/; no sideways
  scroll (the detector's own control fires at 560 to 1640 px); "Book a demo" shows "Booking opens soon.". D468's
  copy in the rendered page: the title, the meta and og texts, the hero, the doctors' row, the three h3s, the
  every-specialty sentence, the Dictation Studio heading and intro and the footer as Fable wrote them; no "Coming
  soon" in the text or the HTML; neurosurgery, no free-credit path, the self-hosted fonts link kept. 20 of 20.

## What is not claimed

- That every browser runs the page under this CSP as Chromium does: it was exercised in headless Chromium only.
  `style-src` keeps `'unsafe-inline'` because site.js sets inline styles through `style.cssText` (its viewport
  probe), which MDN documents as blocked without it. Measured 2026-11-29: in headless Chromium the page also runs
  with no violation under `style-src 'self'` alone, so the keyword is kept for the browsers not exercised here
  (Firefox, Safari), not for Chromium.
- That the page's statements are true on the day: that is the copy's, the owner's (D468: ICD-10-CM codes, the
  audit agent and Dictation Studio presented as available before release 3 and Dictation Studio are installed;
  the lead's advice before that decision is recorded under Authority).
- That a visitor's cache, or a shared cache honouring the old site's `cache-control: s-maxage=31536000`, cannot
  show the old "/" or an old page for a while: CloudFlare caches nothing here (grey-cloud); browsers revalidate
  the new answers, the 301s included (`no-cache`).
- That a 301 to "/" is the right end for every old URL somebody holds (a bookmarked /privacy now lands on the new
  page, which has no privacy page): that is D467's.
- That a font changed later under the same file name reaches returning visitors: fonts are cached for a year,
  immutable; a changed font must get a new name (README).
- That the alt-svc HTTP/3 advertisement Caddy adds to the old site's answers means anything: it is unchanged and
  absent from the new answers.
- That the IPv6 rows were exercised end to end in the test hosts: the e2e hosts publish IPv4 only; the [::]:443
  socket is covered by the routing test (the live configuration set and the fixtures) and by the act's own [::1]
  rows in production.
- That the routing test's copy of the live configuration is complete in every byte: every file nginx loads is
  mounted read-only from the host, except certbot's options-ssl-nginx.conf (a stand-in with certbot's published
  defaults, the live file being unreadable from the session that measured), and every certificate, key, dhparam and
  password file, which are dummies.
- Anything about the nginx error and access logs beyond what nginx -t prints.
- That the CI citation covers these files: CI does not run front/quillmd/deploy/tests; the results above are the
  record, re-run by the lead on the committed tree.
- **Limits found by the check of the repair, recorded and not fixed in this act** (the first two demonstrated on
  throwaway hosts and kept out of the planned run; the third a standing condition once the act has run):
  - *A reload by somebody else during the act.* The rollback's reload rule reads the act's own reload attempt and
    /etc/nginx against PRE's listing, not the workers. If someone (a co-tenant, an interleaved CPT Studio phase, a
    certbot deploy hook) reloads nginx after the install and before the act's own reload while /etc/nginx also
    differs from PRE's listing, the rollback moves quillfront's two paths aside but does not reload, and says
    nginx never loaded quillfront, which is then wrong: nginx keeps serving the unjudged page from memory until
    somebody reloads. The full rollback's HTTP check catches it (exit 5); the fast one would report exit 4; and the
    printed manual commands assume both paths are still in place, when what remains is only a reload (`nginx -t`,
    then HUP the master). Kept out of the planned run by the stop condition on CPT phases and ingress intents and by
    the freshness check; after an exit 4 or 5, read the workers before believing "never loaded" (experiment X2).
  - *A rerun after a rollback that ended without a reload* (the fast rollback, or a full one whose /etc/nginx
    listing failed or differed): the next PRE's freshness check refuses it, because sites-available and
    sites-enabled (the parents of the act's own two paths) changed after the running workers started, and its
    text blames somebody else's pending edit. The refusal stays until nginx is reloaded outside this declaration
    (by the owner of the other change if there is one, else by a reload act of its own). NEED_C makes the fast
    path practically unreachable; README, Rerunning (experiment X1).
  - *quillfront does not follow later edits of the quillmd vhost's block for the two names.* It carries a copy of
    that block's listen and TLS lines (as of b3ab6602...) and loads first, so the quillmd vhost's block for
    quillmd.com and www.quillmd.com is dead configuration while quillfront is enabled: a later change there (its
    certificate paths, ssl_protocols, a location) does not reach the two names, and its only trace is the
    `conflicting server name ... ignored` warnings, which are in every nginx -t baseline from now on. Such a
    change needs quillfront re-rendered (`render-vhost` from the new vhost) and a new act (README, Afterwards).
    After D467 nothing of the proxy is copied, so a change to Caddy's address or to the proxy headers has nothing
    left to miss on these names.

## Stop conditions

- The dry-run not exiting 0, or the act exiting anything but 0 (1 refused, 3 stopped before /etc/nginx was
  written, 4 rolled back, 5 manual action).
- Any PRE row that differs from the baseline above (the act refuses), or any POST value that differs from this
  declaration (the act rolls back): a difference not declared here is THE finding, whatever its explanation.
- A co-tenant row that differs between PRE and POST, or after the rollback.
- Anything under /etc/nginx, or a file the configuration names, changed after the running workers started (PRE
  refuses: somebody's pending edit or a renewed certificate; ask its owner, do not reload around it), or changed
  during the act (rolled back).
- The door's ceiling reached; the citation of the merge commit not success in both views; a held declaration
  found in the range.
- A CPT Studio installer phase running, or an ingress intent of its pending, at the time of the act (What
  changes, 9): the two must not interleave.
- Any change found in a file listed under Must not change.
