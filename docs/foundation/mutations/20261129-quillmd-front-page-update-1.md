# Prospective declaration: a new release of the QuillMD front page on quillmd.com and www.quillmd.com (forced dark mode on phones, the 3D field placed for phones, the loading intro on every load), with no nginx change: one releases directory added and `current` moved to it

<!-- Drafted 2026-11-29 by the builder subagent of the lead's session 799ffbc5 (it commits on its branch and does
not push) from the owner's words below, the diagnoses of the five lenses (webkit3d, forcedark, intro, mobile3d,
mobile: their patches and evidence under ~/quillmd-front-mobile-20261129/), the first act's declaration
(docs/foundation/mutations/20261129-quillmd-front-page.md) and its live receipts
(~/quillmd-front-act/20261129T102309Z-152395, read-only), and the live host read as the invoking user on
2026-11-29 (17:30Z to 18:05Z). One block is filled from the committed files and nothing else: the manifest, by
`python3 -I -B front/quillmd/deploy/frontdeploy.py manifest --repo . --kind update --write-declaration docs/foundation/mutations/20261129-quillmd-front-page-update-1.md`,
run after front/quillmd/site/ and the act are final. The act refuses this file while a double-brace placeholder is
left in it, and refuses any byte that differs from the manifest. The lead adds the DECISIONS.md numbers and times of
the owner's two messages below (they reached this builder through the lead's brief and the workflow's relay): done,
DECISIONS.md D472.
Amended 2026-11-29 by the repair subagent of the same session after the refutation pass over 90e8bb1f (twelve real
findings, ids act-0 to act-4 and intro-0 to intro-6; the record is ~/quillmd-front-mobile-20261129/REPAIR.md): the
previous-release line in the Baseline, the snapshot, the signals paragraph, the rollback's exit 5, the budget, the
release name, the intro's behaviour and the measurements; the manifest was filled again by the command above. -->

HIPAA impact: none: a static public marketing page; no application, database, container or clinical path is
touched, and the page carries no patient data (every sample on it is marked "Made-up sample").

Authority: the owner, 2026-11-29, about the live page (D465's front page, installed at 10:23Z under the first act):

> "several issue with website one is quillmd loading page is only working once and it goes very fast it should be
> fix also mobile version color and font and 3d kinda broken and shows kinda nothing it scroll good but its kinda
> you know color and fonts kidna not intalled good or not optimzied well check it up for me"

and, after checking on their phone:

> "yeah it was dark mdoe i check it out when i turn off the dark mode it shows good but i think 3d model in mobile
> version should be work or place better check it up if you can optimize much better and also loading motion it
> only shows once and its will finish so fast fix this issue as welll"

(DECISIONS.md D472, both messages verbatim, received 2026-11-29 about 15:30 to 15:45Z and recorded at
2026-11-29T15:40:25.322Z. The lead's reading: the colours and fonts were the phone browser's forced dark mode, which recolours a page that
declares no colour scheme; the 3D field should show and be placed for a phone and run lighter there; the loading
intro should play on every load, a reload too, and last longer. Fable's design stays as it is in a normal
light-mode browser apart from those changes. The page's copy is unchanged.)

## What the act is

`front/quillmd/deploy/act-update.sh`, run through the ruled-act door from a clean, detached checkout of the merge
commit that lands this declaration (the lead creates it with the repository's worktree script):

```
cd /opt/meddoc-pro/.worktrees/quillmd-front-update-1        # clean, detached, at the merge commit
bash front/quillmd/deploy/act-update.sh --dry-run "$PWD"     # first: exit 0, writes nothing
RULED_ACT_MAX_SECS=2100 bash scripts/run-ruled-mutation.sh \
  --declaration docs/foundation/mutations/20261129-quillmd-front-page-update-1.md \
  -- bash front/quillmd/deploy/act-update.sh "$PWD"
```

The first act (act.sh) refuses to run again while quillfront exists; this is the update act its README promised:
**quillfront stays as it is because the page's inline `<head>` script is unchanged byte for byte**, so its
Content-Security-Policy hash (`'sha256-tXjxI0MNUdEZNCahvwMZoNYfKj+7j/00HTzkfgz9ALE='`) is the same, and a new release
is one new directory and `current` renamed over, with POST, and **no nginx change at all: no file under /etc/nginx
is written and nginx is not reloaded**. nginx resolves `root /var/www/quillmd-front/current` on every request (no
`open_file_cache` in nginx.conf), so the swap takes effect at once. The act refuses (exit 1, nothing changed) if the
installed `/etc/nginx/sites-available/quillfront` is not the checkout's `nginx/quillfront` byte for byte, which is
also what a changed inline script produces (its quillfront re-renders with a new CSP): such a page needs a vhost act.

**The release is named by its content**: `/var/www/quillmd-front/releases/<the first 12 hex digits of the
site-tree sha256>`, the manifest's `release` row, so this declaration names the directory before the act:
`releases/07c80ed38e69`. The act refuses a manifest whose release row is not its site-tree's first 12 digits.

**`RULED_ACT_MAX_SECS=2100` is derived from the act's step bounds** (`bash front/quillmd/deploy/act-update.sh
--budget`; the step bounds are steps.sh's, the act's own table is in act-update.sh). Every step is bounded by
`timeout -k 5` and run as a background job the act waits for, so a trapped signal interrupts the wait at once. One
step's worst case is its bound plus the kill-after; a root step adds its `docker create` (10 + 5 s) and the removal
the act always waits for (up to 33 s). Per phase, in seconds:

| phase | worst case | its steps (count x worst case each) |
|---|---|---|
| PRE | 805 | image 1x20; git 8x20 (the snapshot is the eighth); helper 5x35; read-only 4x20; HTTP probe 1x245; check-cotenants 1x125 |
| STAGE | 268 | tar 1x65; stage 1x113; helper 2x35; read-only 1x20 |
| SWAP | 68 | swap 1x68 |
| POST | 520 | HTTP probe 1x245; check-cotenants 1x125; read-only 4x20; helper 2x35 |
| rollback | 310 | stopping the running step 1x37; swap back 1x68; read-only 1x20; HTTP probe 1x185 |

NEED = the five phases + 120 s margin = 2091 s, rounded up to the minute: 2100. The act refuses a smaller ceiling in
PRE, and starts the SWAP only while the time left covers SWAP, POST and a full rollback (NEED_C = 1018 s).

**Signals.** A TERM, INT or HUP that reaches the act itself (the door's ceiling, TERM 15 s before its KILL, or an
operator's `kill -TERM <the act's pid>`, the pid in its receipts directory's name `<UTC>-<pid>-update`) stops the
running step's process group (TERM, KILL after 3 s) and, for a root step, removes its container and waits until
`docker ps -a --filter name=<it>` lists nothing; then: in PRE exit 1; in STAGE exit 3 (current untouched); after the
swap began, the rollback. Within 20 s of the ceiling the rollback is the fast one (the swap back only; worst case
95 s) and says so; otherwise the full one, HTTP checks included. **A signal during the rollback is ignored**
(`trap '' TERM INT HUP` from its first line); its steps keep their bounds. **The door runs the act in timeout's own
process group, so a Ctrl-C or a hangup of the door's terminal, or a TERM sent to the door, ends the door alone**
(no FINISHED line): the act runs on to its own end, done or its own rollback on a failed check, and its receipts
(`act.log`, `result.txt`, which name this declaration and its commit) are the record. So the lead runs the door
inside tmux, and stops the act by signalling the act's pid, **never timeout or its group** (timeout then KILLs the
act 15 s later, mid-rollback). Measured on the repaired tree in the repair lab (below): a HUP to the door's process
group 2 s into POST: the door exits 129 with no FINISHED line, the act ends `exit=0` on its own; a TERM to the act's
pid there: the full rollback, exit 4.

The three root steps (stage, swap, and the swap back if it comes to that) each run as one named container through
the documented route, as in the first act: `docker create --name <it> --rm -i --pull=never --network none
--pid=host --security-opt apparmor=unconfined -v /:/host alpine:3 chroot /host /bin/sh -c <the step>`, then `docker
start -a -i <it>` under the step's bound, then `docker rm -f <it>` until docker lists no such container. Every other
step reads as the invoking user (inspect.sh, list.sh, etc-state.sh nosha, workers.sh: world-readable files only).
Every HTTP probe is a GET or HEAD, bounded (5 s connect, 10 s total), and carries no Origin header. Expected wall
time: under a minute. The act prints the door's completion sentinel at its end.

**The act reads the checkout once.** Right after its checkout checks it copies the commit it runs from (`git archive`
of HEAD: the act, steps.sh, the helper, the root steps, nginx/, the site, scripts/check-cotenants.sh, CPT Studio's
installer and this file; git's objects, not the working tree) into its private receipts (`checkout/`), and from there
on every helper call, root step's script, tar of the site, expected byte of the listings and the probes, co-tenant
check and this file's previous-release line is read from that copy, which check-decl judges against the manifest. The
act-update.sh that runs is one `{ }` group, read whole before any of it runs, and PRE refuses unless it and the
steps.sh it sourced are HEAD's. So a write to the checkout during the act (another session, an editor) ships nothing
and runs nothing: measured in the repair lab, site.js, index.html, root/lib.sh, root/swap-from.sh and act-update.sh
itself rewritten in the checkout right after the manifest check, the act served the declared bytes and ran only the
declared scripts (and check-decl refused the rewritten checkout afterwards).

The act refuses: a checkout that is not clean or not the top of its tree; an act-update.sh that is not the
checkout's own, or not HEAD's (it or its steps.sh changed as it started); a run outside the door; a declaration
commit that is not an ancestor of HEAD; this file untracked or modified; any line of the manifest below that differs
from its copy of HEAD (the programs it runs, scripts/check-cotenants.sh included, and every byte of the site);
ACT_TEST_* variables in production; the quillmd vhost not QUILLMD_VHOST_AFTER; the installed quillfront file or link
not the declared ones; `current` not a link to a release directory; the new release already current; anything in
/var/www/quillmd-front that is not a release, the attic, `current` or an act's own `.current-*` / `.staging-*`; a
previous release that is not complete and root-owned (the rollback's target); **`current` not on the previous release
this declaration names, by name and site-tree (the Baseline's line)**; the previous release not served on both hosts
with its own bytes and the declared headers; `scripts/check-cotenants.sh` not exiting 0.

## The manifest (what must be found, what ships, and the program that ships it)

The act recomputes this block from its copy of the checkout's commit and refuses on any difference, line for line.
`quillmd-vhost` is the live quillmd vhost (= front/quillmd/deploy/nginx/quillmd.baseline = cpt-studio/ops/install.py's
QUILLMD_VHOST_AFTER): never written. `quillfront` and `quillfront-link` are the installed file and link (the first
act's): the live file must be these bytes, and the act never writes either. `csp` is the Content-Security-Policy
every answer on the two names must carry, exactly, before and after. `release` is the directory the act creates.
`program` is every file the act runs, `scripts/check-cotenants.sh` (a PRE refusal and a POST rollback trigger)
included.

<!-- quillmd-front-manifest:begin -->
```text
quillmd-front update manifest v1
quillmd-vhost   sha256=b3ab66023547790e861c3d12b39d8b268de8748ba6453f830194a4df6e4a3dbb bytes=7189 /etc/nginx/sites-available/quillmd, never written (= front/quillmd/deploy/nginx/quillmd.baseline = cpt-studio/ops/install.py QUILLMD_VHOST_AFTER)
quillfront      sha256=550a126db67b807c797eea83afb7edaeb0a6313766543e12916d43fdc8259fa9 bytes=8598 /etc/nginx/sites-available/quillfront, installed, never written: the live file must be these bytes (= front/quillmd/deploy/nginx/quillfront)
quillfront-link /etc/nginx/sites-enabled/quillfront -> /etc/nginx/sites-available/quillfront, never written
template        sha256=9a941dce7ea1de2b5d654beb9d1357f63811ba666e1b7f8ada2d276afd901190 bytes=2067 front/quillmd/deploy/nginx/quillfront-locations.in
csp             default-src 'self'; script-src 'self' 'sha256-tXjxI0MNUdEZNCahvwMZoNYfKj+7j/00HTzkfgz9ALE='; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src 'self'; frame-ancestors 'self'; form-action 'self'; base-uri 'self'; object-src 'none';
release         /var/www/quillmd-front/releases/07c80ed38e69 (new; named by the first 12 hex digits of the site-tree sha256 below)
program         sha256=bd454979638b767e2bb327f24d8cbc9b0bfcb61334681c365b5ad4e8151c9590 bytes=42691 front/quillmd/deploy/act-update.sh
program         sha256=dfbcc90e8ca93de9df353c95ef40d110896e3383694402ad9a10274f27f32602 bytes=9193 front/quillmd/deploy/steps.sh
program         sha256=bf9c3aa70349a5cd997d778ee4873cdd0698d84f4efc803bc8583d4dda6ae5ee bytes=121991 front/quillmd/deploy/frontdeploy.py
program         sha256=0e7c247864eb78658f5f811959889bda71515ce1161f0bc57687eaf67cca12af bytes=2476 front/quillmd/deploy/root/etc-state.sh
program         sha256=0a382e864e04d922656334f8b7ce3ca0c248d053864bb16fc73a4bc280f0e0c0 bytes=1751 front/quillmd/deploy/root/inspect.sh
program         sha256=8797406eee9ef096e949a80ff9b3d75ea293c60d91d1579269758dcac9317e35 bytes=3159 front/quillmd/deploy/root/install.sh
program         sha256=57ff66d114b9c10da0c4e070ae53e0ed61c0f97cdfd2669dd5e58a5679a244be bytes=2710 front/quillmd/deploy/root/lib.sh
program         sha256=6f78afc8e26d183c57ded08e44fb33f66c7c54f914f229c4cbc766e6b5ef062a bytes=557 front/quillmd/deploy/root/list.sh
program         sha256=4416bebdd62d6a6b7665f2b92c497a2db7c4a43488a46cbda9ea849dbd2abb06 bytes=194 front/quillmd/deploy/root/nginx-test.sh
program         sha256=498f806aacf5e2321f2418d1ec7c242de50a27f981cfb505b11d3bfe1ba28a6a bytes=1816 front/quillmd/deploy/root/reload.sh
program         sha256=94f80c8e64f8604cfe263ce2814f54e8cf6ccfb4b0e41dd48961f0dbc19c3c11 bytes=2132 front/quillmd/deploy/root/restore.sh
program         sha256=bc495765d21585438aa6c9f4092194c3d385b27e22501bdceb78e2783db53b79 bytes=3430 front/quillmd/deploy/root/stage-update.sh
program         sha256=f3aa593698eb2aab42dbc08ff2905c9f57cfa5e367a51573dd7b083fe2523a36 bytes=2845 front/quillmd/deploy/root/stage.sh
program         sha256=badb5027fafef5a2411d859ad43015a22255a55e2ae84b1c694d7253e686be45 bytes=1698 front/quillmd/deploy/root/swap-from.sh
program         sha256=553b770d08a54d3fea725266b3478f1c82d332b52dba26f05049a1c1766d2b0b bytes=1055 front/quillmd/deploy/root/swap.sh
program         sha256=605ccd17e0580d8096a952bcd92e1c3f0db6594ab37a570483096a075895992f bytes=114 front/quillmd/deploy/root/workers.sh
program         sha256=3bc5bf03e35061a9fbd1ccf732edefb8a977f967826620a58fbeb94c9c0661f7 bytes=11456 scripts/check-cotenants.sh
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
site            sha256=a9947544e7705d159c373e96a140b9c6099ec02d4b9352d8d9ac8627f5421832 bytes=32180 index.html
site            sha256=ec55a5cf328f8c0b74c0ac04795dcafd15b48dfe41ade1678b211c3de04a5826 bytes=37173 site.css
site            sha256=ddcc9af328ab7de289b2fcdaac4e2f095f0860691e40376160c47929a135305b bytes=92395 site.js
site-files      32
site-tree       sha256=07c80ed38e690045a364ac2ddcc5a72b02202ecd9fffb4c4a057e12cab66ee70
```
<!-- quillmd-front-manifest:end -->

## Baseline (read-only, 2026-11-29T17:30Z to 18:05Z, as the invoking user)

**What PRE holds the host to, and refuses on**: the two nginx files and the quillfront link (the manifest's rows), the
previous release (the line below: its name and site-tree) and that release's answers on both hosts (its own bytes,
the declared types, cache-control and headers). **What is a reference value**, the state on the day this was
written, which the act does not hold the host to but records in PRE and requires unchanged at POST: the number of
entries under /etc/nginx and their times, the nginx master's pid and its running workers, and the co-tenant rows (a
certbot reload or a co-tenant's own edit before the act moves them legitimately; during the act it is a stop).

- `/etc/nginx/sites-available/quillmd`: sha256 `b3ab66023547790e861c3d12b39d8b268de8748ba6453f830194a4df6e4a3dbb`,
  7,189 bytes, 644 root:root; `sites-enabled/quillmd` is the symlink `../sites-available/quillmd`. QUILLMD_VHOST_AFTER
  in cpt-studio/ops/install.py.
- `/etc/nginx/sites-available/quillfront`: sha256 `550a126db67b807c797eea83afb7edaeb0a6313766543e12916d43fdc8259fa9`,
  8,598 bytes, 644 root:root, written 2026-11-29 10:23:16Z by the first act; `sites-enabled/quillfront` is the symlink
  `/etc/nginx/sites-available/quillfront`. Byte-equal to the checkout's front/quillmd/deploy/nginx/quillfront.
- `/var/www/quillmd-front/`: 755 root:root, holding `attic/` (empty), `releases/747e0b86cd89/` (32 files, 755/644
  root:root; its site-tree sha256 `d9fba7e748b273cfafc19f085282bd23008d42e447f10aa75ce485f9ef33b64c`, the first
  declaration's manifest's site-tree: the first act's bytes, untouched) and `current -> releases/747e0b86cd89`.
  **PRE refuses unless `current` links to exactly this release, with exactly this site-tree** (every file name and
  every byte), as the line below names it; the act reads that line (and a unit test holds its site-tree to the
  first declaration's manifest):

<!-- quillmd-front-previous: releases/747e0b86cd89 site-tree=d9fba7e748b273cfafc19f085282bd23008d42e447f10aa75ce485f9ef33b64c -->

- `/etc/nginx` (a reference value): 44 entries (types, modes, owners, sizes, times read as the invoking user; the
  first act's listing with every sha256 is in its receipts). Nothing under it has changed since the first act's
  reload. POST compares every entry with PRE's own listing, field for field.
- nginx 1.24.0 (a reference value): the master is pid 1537; its 40 running workers started with the first act's
  reload at 2026-11-29 10:23:18Z (its receipt 8-reload.txt). POST requires PRE's master and exactly PRE's workers.
- The answers (the update act's own PRE probe, read-only, run against the live host at 17:57Z: 92 of 92 rows):
  on quillmd.com and www.quillmd.com, over 127.0.0.1 and [::1], `/` and every file of releases/747e0b86cd89 answer
  200 from nginx with that release's bytes, the declared type and cache-control, and the six security headers
  (the CSP of the manifest's `csp` line); `/` gzipped unzips to index.html; `HEAD /` gives its length; `/fonts/` is
  nginx's 404; `/privacy`, `/terms`, `/pricing`, `/hipaa` and `/index.html` answer 301 to `/` on both hosts (and
  `/privacy` over IPv6); pro 410 with its text; app 302; admin 302 to https://admin.quillmd.com/login/; the five
  http names 301 to https; through DNS, `https://quillmd.com/` and `https://www.quillmd.com/` answer the
  release's index.html (147.189.172.8; no AAAA record).
- Every other name this nginx serves (30 rows, derived from /etc/nginx/sites-enabled; reference values, the act
  compares POST with its own PRE): dealhunter `http://5.231.107.93/` 200; dealmason http 301 (x2), https the
  tls-verify error (x2); leathererp http 301 (x5), https the tls-verify error (x5); QuillMD http 301 (x5),
  `https://pro.quillmd.com/` 410, `https://app.quillmd.com/` 302; `http://cpt.quillmd.com/` 301,
  `https://cpt.quillmd.com/` 302 to /login/?next=/, `https://admin.quillmd.com/` 302 to /login/;
  `https://app.quillmd.com:9443/` 303; `http://staging.quillmd.com/` 301, `https://staging.quillmd.com/` 200;
  `https://voice.kasitcorp.com/` 502, `http://voice.kasitcorp.com/` 301.
- **Clinical counts: not taken, the first act's stated exception, for the same reason**: this act opens no
  database, application container or clinical path and sends no request to a clinical route.

## What changes

1. **`/var/www/quillmd-front/releases/07c80ed38e69/`**: new, 755 root:root, holding every file of
   front/quillmd/site/ (the manifest's `site` rows: 32 files, directories 755, files 644, root:root). It arrives as a
   tar on stdin, is extracted into `releases/.staging-07c80ed38e69-<UTC>-<pid>/` and renamed into place whole, then
   listed file by file as root and again as the invoking user (what the nginx workers read). An earlier attempt's
   `releases/07c80ed38e69` or `.staging-*` (never served: current is the previous release) is moved aside, whole,
   into `/var/www/quillmd-front/attic/<UTC>-update/` first: renamed, never deleted.
2. **`/var/www/quillmd-front/current`**: `releases/747e0b86cd89` -> `releases/07c80ed38e69`, by renaming a new symlink
   (`.current-<UTC>-<pid>`) over it (rename(2)), and only from `releases/747e0b86cd89`.
3. **What the two names answer**: `/` (index.html), `/site.css` and `/site.js` answer the new release's bytes; the
   29 other files (fonts/fonts.css, the fonts, the licence texts) are byte-identical to the previous release's. What
   the page then does: under a phone browser's forced dark mode the page keeps its light design (`color-scheme: only
   light` in a meta tag and on :root); on phones and windows below 1040 px the hero's camera rises over the stack of
   pages and frames the shards to the screen instead of flying into a tunnel of outlines; the phone draws less (the
   slow sway every other frame at rest, nothing before the note turns into dots, the progress mark's variable set on
   the mark instead of the whole page); the scroll easing catches up after a slow frame; the loading intro plays on
   every load, a reload too, about 3.1 s on a fast connection, at least 2.6 s on screen after its first paint on a
   slow one whose script arrives inside the intro's 5.2 s ceiling (over Slow 3G, where it arrives later, the intro shows
   for about 1.4 s: measured, the refutation check's low), and sooner than 5.2 s when what was missing at 4 s arrives; a page Chrome
   prerendered or opened in a background tab plays it when it is first shown; a key (not a modifier alone), a wheel
   turn or a swipe lets the visitor in at once, so nothing moves or takes the focus under it (a tap does not, and
   the touch that ends it cannot click through to the page); back from the back/forward cache the logo glides into
   the header (no moment without it); a logo-scan pass that a stall has left too late to finish whole does not
   start (no part-formed logo swapped for the whole one); a section link clears the fixed header below 960 px; a tap
   outside the open menu closes it in WebKit. In a normal light-mode browser at desktop width the page looks and
   moves as it did, the intro aside.
4. The act's receipts: `$HOME/quillmd-front-act/<UTC>-<pid>-update/` (outside the repository, mode 700): the log,
   every step's output, the PRE and POST observations (every answer's headers included), the listings of both
   releases and of /etc/nginx, the nginx workers before and after, `checkout/` (the act's own copy of the commit it
   ran from: what it ran and shipped, read by nothing else), and `result.txt` (the exit, HEAD, this declaration and
   the commit that carries it).

## Expected after the act (POST; every value exact, every row required)

On `https://quillmd.com` and `https://www.quillmd.com`, through this nginx, over IPv4 (127.0.0.1) and IPv6 ([::1]):

| path | status | content-type | cache-control | body |
|---|---|---|---|---|
| `/` (both hosts; IPv4 and IPv6) | 200 | `text/html; charset=utf-8` | `no-cache` | the manifest's index.html |
| `/` with `Accept-Encoding: gzip` | 200, `content-encoding: gzip` | | | unzips to the manifest's index.html |
| `HEAD /` | 200 | | | `content-length` = the GET's length |
| `/site.css`, `/site.js` | 200 | `text/css`, `application/javascript` | `no-cache` | the manifest's bytes |
| `/fonts/<every .woff2>` | 200 | `font/woff2` | `public, max-age=31536000, immutable` | the manifest's bytes |
| `/fonts/fonts.css` and the licence texts | 200 | `text/css`, `text/plain` | `no-cache` | the manifest's bytes |
| `/fonts/` | 404 from nginx, with the page's CSP | | | |
| `/privacy`, `/terms`, `/pricing`, `/hipaa`, `/index.html` (and `/privacy` over IPv6) | 301, `location: /` | | `no-cache` | |

Every one of those answers carries, exactly once each and with exactly these values,
`strict-transport-security: max-age=31536000; includeSubDomains; preload`, `x-content-type-options: nosniff`,
`x-frame-options: SAMEORIGIN`, `referrer-policy: strict-origin-when-cross-origin`,
`permissions-policy: microphone=(self), camera=(self), geolocation=()` and `content-security-policy:` the manifest's
`csp` line; no `via` header; and **every header of every answer equals PRE's for the same request**, date, etag,
last-modified, content-length and connection aside (no Origin header is sent, and no access-control header comes
back). Every file only the previous release had answers 404 (none: both releases hold the same 32 names).

And: pro 410 with its text; app 302; admin 302 to https://admin.quillmd.com/login/; the five http names 301 to https;
every co-tenant row exactly as PRE recorded it (a mismatch retried three times, 3 s apart); through DNS, both hosts'
`/` answer the new index.html; `bash scripts/check-cotenants.sh` exits 0; the quillmd vhost's sha256 is still
QUILLMD_VHOST_AFTER; quillfront's file is still the manifest's bytes, 644 root:root, and its link the same;
`current -> releases/07c80ed38e69`; `releases/747e0b86cd89` still there and unchanged, file for file (listed again);
the nginx master is PRE's pid with exactly PRE's running workers (no reload); every entry under /etc/nginx exactly
as PRE listed it, every field and time included.

## Must not change

- **Both nginx files, byte for byte**: `/etc/nginx/sites-available/quillmd` (`b3ab6602...`, QUILLMD_VHOST_AFTER, the
  sha256 CPT Studio's installer pins: its coupling keeps reading "after") and `/etc/nginx/sites-available/quillfront`
  (`550a126d...`) with its link. The act has no step that writes under /etc/nginx; PRE and POST read both files.
- **Every entry under /etc/nginx**: its type, mode, owner, size and both times, every link's target: PRE lists them
  as the invoking user and POST compares the listing field for field (etc-same).
- **No reload**: the act never signals nginx. PRE and POST read the master and its running workers (on the day the
  Baseline was read: pid 1537, 40 workers); POST requires PRE's master and exactly PRE's workers. **No reload unless the CSP moved, and the
  CSP did not move**: had the inline script changed, PRE would refuse rather than reload.
- **`/var/www/quillmd-front/releases/747e0b86cd89/`**: every file and directory, mode and owner (listed at PRE and at
  POST, compared file for file): the rollback target, kept, so a rollback is one swap.
- `/var/www/quillmd-front/attic/` and anything in it; every other path under /var/www.
- **The co-tenants**: app.quillmd.com, admin.quillmd.com and pro.quillmd.com as scripts/check-cotenants.sh reads them
  (302; 302 to https://admin.quillmd.com/login/; 410), every other name this nginx serves exactly as PRE recorded it,
  every socket's default server, DNS and CloudFlare.
- Every container, image, volume and database: none is started, stopped, restarted, pulled, pruned, read or written,
  apart from the act's own short-lived `alpine:3` root-step containers (`--rm`, no network, each removed and
  confirmed gone). Caddy and the old marketing container (not on these names since the first act); CPT Studio and
  its files; the doctor application; the clinical counts (not reachable by this act).

## Validation

1. The dry-run from the act checkout exits 0 (every read-only PRE check, the PRE probe included; every step printed;
   no docker, no root, no receipt).
2. The act exits 0, its log ending `RESULT: exit 0`, every PRE and POST row above green in the receipts.
3. Then the lead's own look at the live page, and the owner's on their phone: with the phone's dark mode on, the page
   in its light colours and fonts; the loading intro on a first visit and again on a reload (about three seconds),
   and a swipe or a key during it lets the visitor in at once;
   the 3D on the phone: the note rising into the stack of pages and the shards, the stack of sheets under "How it
   works", the page and its seal under "Coding that asks before it guesses", the sound wave under Dictation Studio.
   A phone tab that already showed the old intro skips it once more (the old flag), then plays it on every load.

## Rollback, and its limits

- **Automatic, in the act**: any failure after the swap began (the swap not confirmed, any POST row, the co-tenant
  check, the listings, the workers, a signal) runs (e): `root/swap-from.sh <new> <prev>` points `current` back at
  `releases/747e0b86cd89` **only if it reads `releases/07c80ed38e69`** (already `releases/747e0b86cd89`: nothing to
  undo; anything else is somebody else's state and is not touched: exit 5), then current read back, then the
  previous release confirmed served on both hosts, **every file of it** (`/`, site.css, site.js, the fonts and texts;
  `/` over IPv6 too) with its own bytes, then PRE's headers and every co-tenant compared again. Exit 4 (a header or
  co-tenant row that differs is printed as THE FINDING). The new release directory stays, inert (nothing points at
  it). **Exit 5, with the manual commands printed**, if the swap back cannot be completed, or if a file of the
  previous release is not served with its own bytes after it (somebody changed releases/747e0b86cd89 during the act:
  POST's second listing of it fails first, the swap back runs, and its own check names the file): the manual text
  reads `current` first, and when it is already releases/747e0b86cd89 it says stop and ask (the page that release
  serves is not the one PRE found). Measured in the repair lab: its site.js removed, a byte added to its site.css or
  its index.html right after the swap: exit 5, MANUAL ACTION, the file named on both hosts (before the repair:
  exit 4 "swapped back" with site.js answering 404); a header added after the swap: exit 4, the row named.
- After a signal within 20 s of the door's ceiling the rollback is the fast one (the swap back only) and says so.
- A failure in STAGE (exit 3) leaves `current` untouched; a partly staged directory is inert.
- **Later, by hand** (an incident after a successful act): through the documented root route, only if `current`
  reads `releases/07c80ed38e69`: `ln -s releases/747e0b86cd89 /var/www/quillmd-front/.current-manual-<UTC> && mv -T
  /var/www/quillmd-front/.current-manual-<UTC> /var/www/quillmd-front/current`; then check `https://quillmd.com/`
  answers releases/747e0b86cd89's index.html (sha256 `b7caf4ea843f...`) and `scripts/check-cotenants.sh` exits 0. No
  nginx step. Recorded as its own act.
- **A rerun after a failed attempt is safe**: PRE accepts the earlier attempt's `releases/07c80ed38e69` while
  `current` still reads the previous release, and STAGE moves it aside into attic/ before staging again.

## Measured before this declaration

### The lead's run of the whole test set on the repaired tree (859cc2b1f)

`bash front/quillmd/deploy/tests/run-all.sh`, by the lead on 2026-11-29 (its timed steps 22:28:27Z to 22:32:38Z), on
this branch at 859cc2b1f7905091da7790c66f88e8e3e84974c4: **ALL PASSED** - the unit tests (64 of 64), the update declaration's
manifest against the tree, nginx routing on the fixture set (49 of 49) and on the live set (52 of 52), the first
act end to end (103 of 103), the update act end to end on throwaway hosts (104 of 104), signals (47 of 47), the
production root route against a scratch root (27 of 27), and the dry-runs on this host (15 of 15: the first act
refuses, the update act's PRE 92 of 92, 0 checks that would stop it). The edits after it change only this
declaration's prose (the owner's DECISIONS number, the intro's slow-connection sentence, the limits below), and
check-decl still reads the manifest equal to the tree, 58 lines. The Stop condition's run on the merge commit
stands.

### After the refutation pass: the repair (the commits after 90e8bb1f on this branch)

A refutation pass over 90e8bb1f found twelve real defects (five in the act, seven in the intro); the repair and its
record are in ~/quillmd-front-mobile-20261129/REPAIR.md. **The repair session was not permitted to run docker beyond
the Playwright image, so the docker-backed parts of `tests/run-all.sh` (nginx-routing.sh, e2e.sh, e2e-update.sh,
signals.sh, route-chroot.sh) were NOT run on the repaired tree, and neither was the update act's dry-run against the
live host (dry-run.sh)**: the lead runs `bash front/quillmd/deploy/tests/run-all.sh` in full on the merge commit
before the act (a Stop condition below). What was run on the repaired tree:

- **Unit** (`test_frontdeploy.py`): 64 of 64: the 61 above, the rollback's verdict (every file of the previous release
  on both hosts, `/` over IPv6 too, or MANUAL), and update-1's previous-release line (once, at column 0, the first
  declaration's site-tree, and the site of the commit it is named after: 747e0b86cd89's front/quillmd/site is that
  site-tree); scripts/check-cotenants.sh among the program rows, a changed byte of it refused.
- **The staged update declaration's manifest equals the tree**: 58 lines (scripts/check-cotenants.sh's row added).
- **The repair lab** (~/quillmd-front-mobile-20261129/rep/lab: the act-0, act-1 and act-3 verifiers' labs adapted:
  a throwaway `docker run --rm --network none` Playwright-image container playing the host after the first act, its
  previous release main's site, site-tree d9fba7e7...; a docker stand-in for the root route and a vhost stand-in that
  reads the installed quillfront; the act through the real door from a clean detached checkout, the dry-run first;
  the act runs as root there, the read-only steps as another uid). The control: dry-run 0, door 0, the declared
  bytes served. current on another release, the declared name holding other bytes, or the declared release kept but
  current on another: dry-run 1 and door 1, "not the declared host", nothing changed (on 90e8bb1f: exit 0 from the
  undeclared release). A second writer rewriting site.js and index.html, root/lib.sh, act-update.sh in place, or
  root/swap-from.sh (with a fault after the swap) once PRE passed its manifest check: exit 0 (4 with the fault)
  serving the declared bytes, no line of the writer's run (on 90e8bb1f: the rewritten title served). Its previous
  release's site.js removed, or a byte added to its site.css or its index.html, after the swap: exit 5, MANUAL
  ACTION (on 90e8bb1f: exit 4). A fault after the swap, a header added after it, a TERM to the act during POST: exit
  4. A later commit replacing scripts/check-cotenants.sh: refused at the manifest (on 90e8bb1f: exit 0). A HUP to the
  door's process group during POST: the door ends (129, no FINISHED line), the act ends `exit=0` on its own.
- **The page, in browsers** (the repaired site.js; index.html and site.css unchanged, so the CSP and quillfront are
  the same; each probe the builder's or a verifier's, copied, against a copy of the site served with this vhost's
  headers; ~/quillmd-front-mobile-20261129/rep/matrix and rep/out): the builder's matrix (Chromium 1440x900, Pixel 7,
  the iPhone 13 shape, Chromium forced dark on Pixel 7, WebKit iPhone 13): 0 CSP violations, 0 page or console errors
  (SwiftShader's notices aside), 0 failed or foreign requests, the three font families; `is-intro` off at 3113 to
  3137 ms on a first load and on a reload in Chromium (WebKit 3870 on a fresh container's first load, 3119 on the
  reload), the glide done 0.9 s later; the 3D field's pixels at the seven positions as before; forced dark still
  frames 0 pixels from a light browser's; with a frozen clock, 0 pixels apart from 90e8bb1f's site at desktop and on
  the iPhone shape (the 21 faint pixels at desktop are there between two loads of 90e8bb1f itself). Prerendered
  (Chrome for Testing 147, speculation rules, a lead of 1, 3, 5 and 8 s): the intro on screen 3124 to 3137 ms after
  activation, on a phone 3131 (90e8bb1f: 1706 ms at 3 s, none at 8 s); a background tab shown at 2.5 s and 12 s:
  3127 and 3113 ms (90e8bb1f at 12 s: none); a plain navigation 3157. A Tab 1.24 s in: the intro gone 22 ms later
  (WebKit 4 ms), focus on "How it works" and visible; Space: gone in 7 ms, then the page scrolls in view
  (90e8bb1f: focus and the scroll under the intro until 3.1 s). A swipe on Pixel 7: gone at its first move past 10 px
  (1440 ms, the page still at the top, so the 3D reveal runs), the scroll in view (90e8bb1f: 488 px under the intro,
  no reveal); a wheel turn: gone at once (WebKit at the wheel's dispatch); a tap and a 3 px drift: nothing, the click
  on the intro; a 20 px drift and a click 60 ms after it: the click on the intro (the guard removed in a copy: on
  "Book a demo", #demo). A font held 3.95 s: planned again once in, off 4814 to 4851 ms (90e8bb1f: 5230 to 5257).
  DevTools Slow 4G reloads: the intro on screen 2552 to 2624 ms after the first paint (90e8bb1f: 1749 to 1903); WebKit
  over 562 ms / 1440 kbit/s reloads 2605 to 2629; on localhost unchanged (off 3123 to 3136). Back from the
  back/forward cache after 9 s away: 0 ms without a logo (90e8bb1f: 916 ms); 3 s away and the back/forward flow: 0.
  A 700 ms stall as the logo scan's clock starts (fonts at about 3.5 s): no part-formed logo swapped (2 of 2;
  90e8bb1f: pops of 0.10 and 0.17); without the stall the pass ends whole.
- **e2e-update.sh**, written for the repaired act and not run (above): release 1 named as the previous release in
  its update checkouts; new scenarios `prev-changed` (exit 5), `another-prev` (refused, nothing changed) and
  `written` (the declared bytes served after the checkout is rewritten); the happy path's rows for the previous
  release, the snapshot and result.txt naming the declaration; the stopped step's process looked for under the act's
  own copy too.

### The builder's record at 264e4435, before the refutation pass (it does not certify the repaired tree)

The act's tests (front/quillmd/deploy/tests/, `bash front/quillmd/deploy/tests/run-all.sh`), none of which changes
the live host, on the committed tree: branch fix/quillmd-front-mobile-20261129 at
`264e4435b231aae091f01ca3af9763c0f75ac4ec`, the full run 2026-11-29T18:47:28Z to 18:59:23Z, **ALL PASSED** (the
commit that adds this section changes nothing but this file's prose; the manifest block is untouched, and
`check-decl --kind update` passes on it):

- **Unit** (`test_frontdeploy.py`): 61 of 61, the first act's 48 and the update act's 13: its manifest (the release
  named by the site-tree's first 12 digits, act-update.sh and the root steps among the program rows, no nginx -t
  rows, the two kinds kept apart, a changed byte of the site, of the act, of a root step or of the locations
  template refused, a changed site byte moving the release name, a changed inline script refused), the release
  listings (a complete one, its site-tree equal to the manifest's; an incomplete, failed, wrongly owned or moded,
  linked or index-less one refused; two listings compared), /etc/nginx compared field for field (a ctime alone, a
  size, a link and a new entry caught; an incomplete or mixed pair cannot be judged), a served file and the header
  comparison on made-up answers, the budget this file names (2100), the staged declaration equal to the tree.
- **The staged update declaration's manifest equals the tree**: 57 lines.
- **nginx routing**: the fixture set 49 of 49; **the live set 52 of 52**: the live quillfront is the repository's
  file and link; without it the live set routes as before the first act, with it exactly the 4 (name, socket) pairs
  move to it and no default server does; the quillmd vhost is QUILLMD_VHOST_AFTER before and after.
- **End to end, the first act** (`e2e.sh`, on the new site): 103 of 103.
- **End to end, the update act** (`e2e-update.sh`): 81 of 81, each scenario on a throwaway host the first act has
  installed first (release 1: the repository's site with a comment more in index.html and site.css, the same
  quillfront): the happy path (exit 0 through the door; current on the release the manifest names; the previous
  release kept file for file; quillfront, its link, the quillmd vhost and every file and link under /etc/nginx
  unchanged; the same nginx workers; the new bytes on both hosts and the same CSP; the old paths still a 301;
  UPDATE-PRE 86 of 86, UPDATE-POST 102 of 102 with 77 answers' headers compared and 0 different; Chromium under the
  CSP with no refusal, no failed request, its fonts from /fonts/; the whole act 5 s), a rerun refused, a fault after
  the swap swapped back and served again then a rerun that moves the earlier attempt's directory aside, a real
  content fault caught by POST, a header added by somebody else after the swap caught by the comparison with PRE, a
  checkout whose inline script changed refused in PRE (nothing changed), a third party's `current` left alone
  (exit 5, MANUAL), an operator's TERM during POST (the full rollback), TERM, HUP and INT while the swap back runs
  (ignored; exit 4, no MANUAL), a TERM during STAGE (exit 3, current untouched, the step's container gone), the
  door's own ceiling during POST (the fast rollback, RESULT 1 s after the signal), the dry-run.
- **Signals, the first act** (`signals.sh`): 47 of 47.
- **The production root route against a scratch root** (`route-chroot.sh`): 27 of 27, 13 of them the update's root
  steps (a release staged while current stays; the swap, "unchanged" when asked again, the swap back; a third state
  refused and left alone; a wrong previous release, a new release that is the current one and a host without
  quillfront refused; an earlier attempt's release moved aside into the attic; every container gone).
- **The dry-runs on this host** (`dry-run.sh`): 14 of 14: the first act's dry-run refuses (quillfront is installed);
  **the update act's dry-run exits 0**: the installed quillfront is the checkout's, `releases/747e0b86cd89` is a
  complete root-owned release (its site-tree the first declaration's), UPDATE-PRE 92 of 92 on the live hosts, every
  step printed; no docker call, nothing under HOME, the quillmd vhost, /etc/nginx, quillfront, /var/www,
  /var/www/quillmd-front and the nginx processes unchanged.
- **Mutation proofs** (each on a copy of the tree, the edit asserting it applied once before the test ran; the
  worktree never edited): the comparison of /etc/nginx made to ignore times: the unit suite fails; swap-from.sh's
  third-state refusal removed: route-chroot fails; stage-update.sh's check of `current` removed: route-chroot fails;
  the header comparison with PRE disabled: e2e-update's header-moved fails; the check that the installed quillfront
  is the checkout's removed: the drift scenario is **still refused in PRE, by the PRE probe** (the CSP served is not
  the checkout's), and the suite fails on the row naming the removed guard: a second guard stands behind the first.
- **The page, in browsers** (the builder's matrix: /home/claude/quillmd-front-mobile-20261129/build/MATRIX.md, with
  every screenshot's path; the new site served with this vhost's headers): Chromium 1440x900, Pixel 7 and the
  iPhone 13 shape, Chromium forced dark on Pixel 7 and the iPhone shape, WebKit iPhone 13 light and dark: 0 CSP
  violations, 0 page or console errors (Chromium's only console lines are SwiftShader's "GPU stall due to ReadPixels"
  performance notices, the same before and after), 0 failed requests, 0 requests to another origin, the three font
  families loaded; the intro on the first load and on a reload in both engines, `is-intro` off at about 3.1 s (3.6 s
  on WebKit's first load) and the glide done about 0.9 s later (before: about 1.4 s, and none on a reload); the 3D
  field drawn on phones in both engines at 12, 25, 40 and 85 % of the page; forced dark: still frames 0 pixels apart
  from a light browser's (before: 96 to 98 % of the screen); with a frozen clock, the desktop frames of this release
  and of the live one are identical to the pixel at all seven positions, and the phone frames differ where the hero
  and the stage were placed anew.

## What is not claimed

- That Samsung Internet's own dark mode, or Chrome on Android's "darken websites", honours `only light` as headless
  Chromium's force-dark flags do: they are Chromium's mechanism and were exercised through Chromium's flags only.
- That a real iPhone draws the 3D field as WebKit in the Playwright image does: the image renders WebGL in software
  and drops to one or two frames a second after a jump, which is what the lead's "draws nothing" was; real Safari
  was not exercised.
- That a tab which already holds the old intro's sessionStorage flag shows the intro on its next load: the inline
  script that reads the flag is pinned by the CSP and is unchanged; site.js clears the flag, so that tab skips the
  intro once more, then plays it on every load.
- That a visitor's cache cannot show the previous page for a moment: `/`, site.css and site.js are `no-cache` (a
  browser revalidates them); the fonts did not change.
- That the CI citation covers these files: CI does not run front/quillmd/deploy/tests; the results above are the
  record, to be re-run by the lead on the committed tree.
- That a real iPhone handles a touch during the intro as Chromium's touch emulation does: no real touch device was
  used. A tap does not end the intro; a finger that moves more than 10 px does, and the intro still takes that
  touch's click (for 0.4 s after the finger lifts), so a tap Safari still counts as one cannot land on the page
  under it: measured with a 20 px drift and a click 60 ms after it in Chromium (the click on the intro; with that
  guard removed in a copy, on "Book a demo").
- That the intro waits for a prerendered page in every browser: it waits when `document.prerendering` is true or the
  page starts hidden (Chrome's prerender, a background tab), measured in Chrome for Testing 147; Safari and Firefox
  do not prerender.
- That a terminal signal stops the act: it stops the door alone (Signals, above); the act's own receipts are then
  the record of how it ended.
- That a key, a wheel turn or a swipe that ends the intro lets a running logo-scan pass finish: it cuts the pass, and
  the part-formed logo gives way to the whole one gliding into the header (the refutation check's low; a still
  frame of at most one scan cycle).
- That the rollback names a security header that moved after the swap as such: it exits 5 with "not served with its
  own bytes" (a manual action either way, never a silent pass: the check's low).
- That e2e-update's "written" scenario tells a write inside the same second as STAGE from one before it: it compares
  whole seconds (the check's low; the act itself reads its copy of the checkout, act-1's repair).

## Stop conditions

- `bash front/quillmd/deploy/tests/run-all.sh` on the merge commit not ending `ALL PASSED` (its docker-backed parts
  were not run on the repaired tree: Measured, above).
- The dry-run not exiting 0, or the act exiting anything but 0 (1 refused, 3 stopped before the swap, 4 swapped back,
  5 manual action).
- A refusal in PRE (the act holds the host to the Baseline's files, link, previous release and its answers), or any
  POST value that differs from this declaration (the act swaps back): a difference not declared here is THE finding,
  whatever its explanation. A reference value of the Baseline that reads otherwise in the dry-run (the /etc/nginx
  entries, the nginx master and workers, a co-tenant row) is not a stop by itself (a certificate renewal reloads
  nginx; a co-tenant changes its own answers): it is read, and named in the act's report.
- A co-tenant row that differs between PRE and POST, or after the rollback.
- Anything under /etc/nginx changed, or nginx reloaded, during the act (the act swaps back and reports it: not ours).
- The door's ceiling reached; the citation of the merge commit not success in both views; a held declaration found
  in the range.
- A CPT Studio installer phase running, or an ingress intent of its pending, at the time of the act.
- Any change found in a file listed under Must not change.
