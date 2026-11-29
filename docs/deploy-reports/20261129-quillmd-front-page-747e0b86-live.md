# QuillMD front page, live on quillmd.com: 2026-11-29 (747e0b86)

**Result: done.** The owner's new front page (D465-D469) serves `/` on quillmd.com and www.quillmd.com since
2026-11-29T10:23:25Z, through the ruled-act door, act exit 0 after 16 seconds; every other path answers 301 to `/`
(D467). Nothing else on the host changed.

| | |
|---|---|
| Revision | `747e0b86cd897d2fcba414354fa288afcf56af67` (merge of PR #1540) |
| Declaration | `docs/foundation/mutations/20261129-quillmd-front-page.md` (in that revision) |
| Door | `RULED_ACT_MAX_SECS=3240 bash scripts/run-ruled-mutation.sh --declaration <it> -- bash front/quillmd/deploy/act.sh "$PWD"`, from a clean detached checkout of the merge commit, after the dry run exited 0 (0 stops) |
| Window | door 10:23:09Z to 10:23:30Z; act 10:23:09Z to 10:23:25Z |
| Receipts | `/home/claude/quillmd-front-act/20261129T102309Z-152395` (act.log, pre.json, post.json, the /etc/nginx listings, nginx -t outputs) |
| CI on the deployed commit | `CI` success, `secrets-scan` success (main's push runs on 747e0b86); PR #1540's four checks passed on the same tree |

## What changed (as declared)

- `/var/www/quillmd-front/releases/747e0b86cd89/` (the site: index.html, site.css, site.js, fonts with their OFL
  licences), every file read back by sha256; `/var/www/quillmd-front/current` pointing at it.
- `/etc/nginx/sites-available/quillfront` and its `sites-enabled` link: nothing else under /etc/nginx (the PRE,
  pre-reload and POST listings differ by exactly those two paths).
- nginx -t added exactly the four declared warnings (`conflicting server name "quillmd.com"` and
  `"www.quillmd.com"` on 0.0.0.0:443 and [::]:443, ignored) and removed none. The reload was confirmed by the master
  running only new workers.

## What did not change

- `/etc/nginx/sites-available/quillmd`: sha256 still `b3ab66023547790e861c3d12b39d8b268de8748ba6453f830194a4df6e4a3dbb`
  (CPT Studio's QUILLMD_VHOST_AFTER, read before and after: its installer's coupling stays 'after').
- The old marketing container, its image and rollback tags, Caddy, every database, every certificate, every other
  host: POST's 123 rows all passed; `scripts/check-cotenants.sh` before and after: every judged co-tenant at its
  expected status (quillmd.com 200, www 200, app 302, admin 302 to /login/, pro 410). No database is touched by the
  act, so no clinical count can move (the declaration's stated exception).

## Checked after, from outside the act

- Both hosts answer 200 with the committed index.html byte for byte; `/privacy` answers 301 to the page; site.css,
  site.js and fonts/fonts.css answer 200 with their content types; the CSP (with the inline script's hash), HSTS,
  X-Frame-Options and Cache-Control headers are present.
- The live page in a headless browser at 1440x900, 1100x760, 800x1100, 390x844 and 360x740: 0 console errors, 0
  failed requests, no sideways scroll, "Book a demo" shows "Booking opens soon." (D466).

## Open (owner items, not blockers)

- The booking link (D466), the owner's company email: an UPDATE act is needed (this act refuses while quillfront
  exists): a new release folder, `current` swapped, POST; not written yet.
- Stopping the old marketing container (D467's later step).
- The AMA copyright line in CPT Studio's footer and PDFs before 2026-12-03 (D469).
- The page presents ICD-10-CM codes, the audit agent and Dictation Studio as available (the owner's D468, against the
  lead's advice); the lead tells the owner if release 3 installs without either feature.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
