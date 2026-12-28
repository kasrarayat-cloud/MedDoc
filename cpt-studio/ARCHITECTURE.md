# CPT Studio - architecture

Owner directive: `docs/foundation/rulings/2026-10-23-cpt-studio-gi.md`. The coding design is the owner's ruling of
2026-11-20 (DECISIONS D351-D353): no line of the earlier deterministic coding code remains; a Claude model reads the
original document and decides the codes; one reader and one independent checker per document - Claude Fable 5.2 until
2026-12-21, Claude Opus 5.6 since for the rounds a paid test has shown it on (D1259; 5.3, `client.py`). If the code
and this file disagree, one of them is wrong - fix it.

## 1. What it is

A standalone, login-protected, **synthetic-only** website at `cpt.quillmd.com`. A member uploads an original clinical
document (PDF, DOCX or pasted text) with the practice's date of service and insurance; the coding step returns CPT codes
with units, modifiers, a status, a reason, the second check's verdict and the passages of the document it cited; the
member answers questions, approves or rejects codes, and exports a draft or the approved codes.

Independent of the QuillMD rebuild: no imports from `rebuild/`, no shared database, users, files, venv, units or
environment.

Non-goals: real patient data, claims submission, licensed CPT descriptors, NCCI procedure-to-procedure edits, accuracy
claims.

Specialties (owner directions 2026-11-22, 2026-12-03, 2026-12-16 and 2026-12-18, DECISIONS D390, D558, D960 and
D1120): Gastroenterology, Neurosurgery, Orthopedic Surgery, Vascular surgery (vein), Bariatrics (weight loss),
Ophthalmology (eyes) and Anesthesia, each a workspace category provisioned the same way (`manage provision
--specialty`; ops/INSTALL.md, provision). A workspace's specialty is a label: the page names it (the upload form's
Specialty field and the review heading, rendered from the member's workspace) and so does the PDF report's Specialty
cell. The coder's requests never name it - the same reader and checker code every specialty, with no engine, code list,
routing or specialty rule (D358), so a Neurosurgery, Orthopedic Surgery, Vascular surgery (vein), Bariatrics (weight
loss) or Ophthalmology (eyes) document runs exactly the GI path. Anesthesia is the second named exception (ruling R1 on
the owner's D960, docs/foundation/rulings/2026-12-17-cpt-studio-anesthesia.md): a round made in an anesthesia workspace
with ICD-10 on is marked `anesthesia@1` and sent the anesthesia reader and checker texts, to the model of its own
setting (`CPT_STUDIO_MODEL_ANESTHESIA`, 5.3), each line carrying its anesthesia details, which the page, the reports and
the exports show (API.md, the anesthesia build's S6); the coders still code every line, with no code list. An
anesthesia practice stands alone: no specialty is added to it and it is added to no practice
(ruling R2). The specialty check
(5.3a, D572) does read it on the coding path: before a document's first coding it reads the practice's specialties, to
stop a document that is not the practice's own. "Subcategories"
(D558's "subjects") are what they are for GI: the coverage of the synthetic verification
documents, not a choice a member makes and not rules. One login serves one workspace until a workspace switcher exists:
provisioning never adds an account to a second workspace. A workspace is found by its name exactly as stored; a new
one needs a name that does not name another specialty (read by its letters and digits, case aside) and that no workspace
of another specialty has exactly (ops/INSTALL.md, provision).

## 2. Truth rules

1. **The coding model's decision is final apart from the human.** No code holds, drops, downgrades or upgrades a code
   the coding step returned. The only glue logic is the combination of the two reads (5.3) and display hygiene (5.10).
2. **No automatic resend of a paid request, with one exception: Dictation's.** The SDK client retries nothing
   (`max_retries=0`); a round reuses a read it already paid for; an outcome that may have reached the vendor is
   `unknown`, and no one may resume or retry its round until an operator has reconciled it (5.4). The one exception: a step
   of Dictation's note (5.14) whose answer could not be read, or whose vendor was busy, is asked ONCE more by itself, as a
   job of its own under every guard of a send, never a third time and never after an unknown outcome; both runs count in
   the dictation's spend. So is a part of a recorded visit's sound that met a busy vendor, twice more at most.
3. **Never fabricate.** No descriptor text (none is licensed), confidence figure or source that the system does not
   hold. A field of the wrong shape is dropped from display, never corrected.
4. **Credentials are read from the file settings names, by path**, at send time; never printed, logged, stored in a row
   or put in an exception message.
5. **The customer never sees a vendor or model name**, tokens, costs, hashes, request ids or the word provider. Operators
   see them under `/ops/`.
6. **Agent review is labelled as agent review** wherever it appears.
7. **Synthetic only.** `SYNTHETIC_ONLY = True` is a constant; every upload needs an explicit synthetic attestation; every
   export says SYNTHETIC at both ends.
8. **Old tables stay untouched.** Migrations are additive only (the installer's gate); the earlier pipeline's model
   classes stay as legacy records (5.11).

## 3. Stack and layout

Django 5.2 on PostgreSQL 17 (17 or newer since release 2: the search matches text in PostgreSQL 17's builtin
`pg_c_utf8` collation, `customer.search_page`), Python 3.12 in one image (`deploy/Dockerfile`, with LibreOffice Writer
for Word files), run as three long-running roles - web, worker and converter - and one-shot management commands
(`deploy/entrypoint.sh`); `ops/install.py` installs it.

- **The web** (`deploy/gunicorn.conf.py`; release 2, R2-5 to R2-8): gunicorn behind the host's nginx, four sync
  processes and no threads, each serving one request at a time (`timeout` 120 s, `graceful_timeout` 30 s, `keepalive`
  5 s). gunicorn's master loads the application once, before it forks a worker (`preload_app`): `cptstudio/wsgi.py`
  builds it and calls `cptstudio.warm.warm_up`, which loads both hosts' URLconfs with every view module they name,
  compiles every page template, reads the static manifest and loads the password hasher's library and the password
  rules - reading no database, starting no thread and needing no network. Before the first fork `when_ready` closes
  every database connection (a worker forked holding one would share it) and freezes the loaded objects out of the
  garbage collector (`gc.freeze`); `post_worker_init` opens each worker's own connection before its first request, and
  a database that does not answer yet stops no worker. A worker is recycled after 10,000 requests plus a jitter of up to
  1,000 (`max_requests`, `max_requests_jitter`); its replacement is a fork of the warmed master, so no request waits for
  the application to load. A web whose application cannot load writes one fixed line to stderr, never the error's text,
  and does not start: `CPT Studio web: the application could not be loaded.` The container has 1 GiB of memory and no
  swap (`no_swap`: one byte beside the memory, which the kernel counts as none), 128 pids and a 256 MiB `/tmp`
  (`ops/install.py` `WEB_LIMITS`, `hardening`).
- **No AI library in the web** (R2-4): `studio.jobs` imports the coder's sender (`studio.fable.client`, and the
  Anthropic SDK with it) only inside the three functions a worker's send runs (`_live_gate`, `_code`, `_send`); the
  worker's command imports it at its start (`studio/management/commands/run_worker.py`), and the installer's image phase
  loads both (`import cptstudio.wsgi, studio.management.commands.run_worker`, `ops/install.py` `phase_image`), so a
  release whose web or worker cannot load stops there, never at a document.
- **Kept database connections** (`cptstudio/settings.py` `DATABASES`; R2-7): only the web's entry point,
  `cptstudio/wsgi.py`, sets `CPT_STUDIO_WEB=1`, before the settings are read; the installer gives it to no container.
  In the web each connection is kept for an hour (`CONN_MAX_AGE` 3600) and checked at the first query of each request
  (`CONN_HEALTH_CHECKS`), so a click after a pause opens no connection inside the request, and a connection the
  database ended between requests is replaced, never answered with an error; a new connection waits at most 5 s
  (`connect_timeout`). The worker and every management command keep 60 s and no check: a worker thread's connection
  holds its provider slot's session lock across a send (`studio.jobs._take_slot`). A connection lost while a request
  runs answers 503 (6).
- **The worker** (`run_worker`, 5.2): one process of `CPT_STUDIO_CONCURRENT_DOCUMENTS` threads, in 2,560 MiB
  (`WORKER_LIMITS`; 1,536 MiB before release 4.6's 8 documents at once, the lead's D1097). In production it converts no Word file itself: it is given the converter's socket and told that
  the converter is required (`CPT_STUDIO_CONVERTER_SOCKET`, `CPT_STUDIO_CONVERTER_REQUIRED`; `ops/install.py`
  `service_args`).
- **The converter** (`studio/converter_server.py`; release 1, E3 and A7; 5.12): a container of its own,
  `cpt-studio-converter`, started by the installer's `converter` phase outside the blue/green switch
  (`phase_converter`, `converter_args`: no network, no environment file, no credential, its own uid, 1,536 MiB, two
  CPUs). No Django settings, secret or database in it: a Unix-socket server that converts one Word file at a time by
  the code the worker would run in-process (`docx_package.convert_in_child`). Since release 2 its refusal of a file
  whose content the PDF would not show carries that refusal's code and counts (R2-31, 5.12).
- **Static files** are collected into the image when it is built (`deploy/Dockerfile`) and served by WhiteNoise under
  content-hashed names (`CompressedManifestStaticFilesStorage`, `cptstudio/settings.py` `STORAGES`) with
  `max-age=315360000, public, immutable`; pages name them through Django's static tag. Since release 2 the console's
  four fonts are named so too (`templates/studio/ops_base.html`, R2-26; release 1 named them by plain addresses, which
  WhiteNoise serves for 60 s), so a console page needs the manifest, as every member page does; only the console's
  scripts keep their plain addresses.

| path | what |
|---|---|
| `cptstudio/` | settings (every environment value is a `CPT_STUDIO_*` variable), URLs, WSGI, the web's warm-up (`warm.py`) |
| `deploy/` | the image, its container roles (`entrypoint.sh`), gunicorn's settings (`gunicorn.conf.py`), the nginx vhosts |
| `studio/models.py`, `studio/migrations/` | the data model (4); migrations 0001-0021 (release 2's 0019-0021 add indexes only, for the paged lists, a round's runs and the sweeps: R2-23) |
| `studio/intake.py`, `studio/storage.py` | creating an encounter from an upload or a paste; the immutable original store (5.1) |
| `studio/file_crypto.py`, `studio/sealing.py` | stored files sealed (5.1): the keys and the sealed format; the act that seals what was stored before |
| `studio/jobs.py`, `studio/management/commands/run_worker.py` | the job runner, the worker and the coding stage (5.2) |
| `studio/bulk.py`, `studio/dates.py`, `studio/bulk_api.py`, `static/studio/bulk.js` | the bulk upload: a batch's files, each one's date of service read before its round 1, the person's dates (5.13) |
| `studio/fable/` | the coding step: request, send, document block, prompts, parsing, combination, citations, pricing (5.3); the specialty check's texts and, before them, the date's question (5.3a); the Word package and its conversion, `docx_package.py` (5.12) |
| `studio/pagecheck.py` | release 4.5's page check: the rules, the words, and the bounded parse the coding stage runs (5.3b) |
| `studio/converter_server.py` | the Word converter service, and the worker's side of it (5.12) |
| `studio/state.py` | the encounter's derived state (5.6) |
| `studio/decisions.py` | decisions, answers and retries (5.7) |
| `studio/exports.py` | the customer exports (5.8) |
| `studio/physician_report.py`, `studio/physician_pdf.py`, `studio/report_fonts/` | the physician PDF report (5.8): its words, its drawing, its fonts |
| `studio/customer.py`, `studio/api.py`, `studio/client_contract.py` | the customer JSON API ([`API.md`](API.md)) |
| `studio/paging.py` | pages read by position (keyset): the customer's lists and search, and the console's pages (release 2, R2-19) |
| `studio/db_unavailable.py` | a database that cannot be reached answers 503 (6) |
| `studio/operator.py`, `studio/console.py`, `templates/studio/ops_*.html`, `static/studio/fonts/` | the platform-operator console (5.9): its encounter pages, and its people, workspaces, spending and activity |
| `studio/views.py`, `studio/access.py`, `studio/audit.py` | health, sign-in, the page shell, tenancy, security headers, the audit trail |
| `studio/static/studio/`, `templates/studio/index.html` | the customer page ([`CORE-UX-DESIGN.md`](CORE-UX-DESIGN.md) 8); `session_news.js`, which the sign-in and account pages load (6) |
| `studio/reference/` | CMS reference sources and passages, and the sheets of the code years (5.5) |
| `studio/bounded.py` | work in a forked child under a wall clock and a memory allowance |
| `ops/` | installer, rollback check, sign-in verifier, customer scanner, browser walk, the browser speed gate (`test_viewer_speed.cjs`) and the bench (`bench/`) (9); none of it is in the image (`deploy/.dockerignore`) |

## 4. Data model (`studio/models.py`)

Tenancy and accounts: `Category`, `Workspace` (`synthetic_only`), `User` (`actor_kind` human or agent), `Membership`
(owner, reviewer or viewer; owners and reviewers may change things), `LoginAttempt` (the sign-in throttle),
`OperatorGrant` / `OperatorRevocation` (append-only; the only way into `/ops/`), `FileKey` (a practice's own key for its
stored files, wrapped; made when the first of them is sealed: 5.1).

The document: `Encounter` (title, `user_values` holding the practice's `service_date` and `insurance`, the derived
`state`, the member's Stop, the upload's `client_key`), `SourceFile` (the original's name, media type, size, sha256 and
storage name) and `SourceRevision` (immutable: an upload or a paste, with the synthetic attestation).

The coding path (migration 0016, additive):

- `CodingRound` - one coding of a revision: `number` (unique per encounter), `trigger` (`upload`, `answers` or `retry`),
  the `context` it was coded with (`{service_date, insurance, answers: [{question, answer}]}`), `state` (`queued`,
  `running`, `done`, `failed`, `cancelled`), its `reader_run` and `checker_run`, their parsed results, the combined
  `codes`, `questions`, `problems` and `citations`, `failure_kind` and the customer's `error` sentence, and for a Word
  document the PDF it was converted to (`view_pdf_storage_name`, `view_pdf_sha256`); release 4.5 adds `page_facts`
  (migration 0032, nullable: the page check of the PDF it sends, 5.3b).
- `CodingAnswer` (immutable) - a member's answer to a question a round asked (at most 2,000 characters).
- `CodeDecision` (immutable, append-only) - `approve`, `reject` or `revoke` on one code line of one round (its `line`,
  `L1`.. or `M1`.., and the `code` it holds), by a reviewer of a kind, with the attestation an approval carries; ordered
  by the shared `studio_decision_sequence`. The current decision for (round, line) is the latest row; `revoke` clears
  it. Two lines may hold one code and are decided apart.
- `ExportArtifact` (immutable) - one export (`draft` or `approved`; `pdf`, `xlsx`, `csv` or `txt`) stored as generated,
  with its sha256. `pdf` and `xlsx` needed no migration: the field's declared choices (`txt`, `csv`) are no database
  constraint, and `exports.makes` is what a request may name.

The runner and its record: `Job` (kind `code`, keyed `code:<round>`; a Resume adds a fresh job for the same round),
`ProviderRun` (one per send: purpose `coding_reader` or `coding_checker`, provider `anthropic`, the request with the
document's base64 replaced by `{"$original_sha256", "$original_bytes"}`, the final message, usage, latency, state
`reserved` -> `sending` -> `succeeded` / `failed` / `unknown` / `not_sent` / `cancelled`, and any reconciliation),
`InterpreterHold` / `InterpreterHoldRelease` (an account refusal and the operator's release), `WorkerBeat` (the
worker's heartbeat), `AuditEvent` (immutable).

Immutable rows refuse updates and deletes through the ORM, bulk ones included; a correction is a new row.

## 5. Modules

### 5.1 Intake and the original store

`intake.create_encounter` is the one place an encounter is made: the attestation, the original stored once, the first
revision and coding round 1, in one transaction. A repeated POST of one upload attempt (`client_key`) within 24 hours
answers with the encounter the first made. A file is a PDF, a DOCX or plain text (its name and first bytes must agree),
at most 15 MiB - from release 4.6 (R46-F; 5.12a) also an old Word, RTF or OpenDocument text file, or a photo or scan
(JPEG, PNG, HEIC/HEIF, TIFF, WebP), each taken only when its own bytes agree with its suffix
(`studio/fable/formats.py`); a paste at most 400,000 characters. `storage.store_original` writes each original once under `ORIGINALS_DIR/<workspace>/` (random name, 0600,
exclusive create) and verifies its sha256 on every read, so a changed file is refused rather than served.

**Sealed files (F1, the owner's D16).** `FILES_ENCRYPTION` (`cptstudio/settings.py`) is `'on'`: each file is stored
sealed (AES-256-GCM, `studio/file_crypto.py`) with its practice's own key and for its own name, so that it opens neither
in another practice nor in another file's place: the originals and the converted PDFs here, the reports (5.8), and
Dictation's signed files and recordings (5.14; a recording with a key of its own, itself sealed with the practice's).
The practice's key is in the database, wrapped by one that is not: the installer makes that one once, as a protected file
on the host, and mounts it into the web, the worker and its own one-shots that open stored files, and into nothing else
(`ops/INSTALL.md`, The key of the stored files). The database and the files volume together open nothing without it,
and its loss is the loss of every sealed file.

- *The stored bytes say what they are, never the switch.* A read compares the recorded sha256 first: bytes that match it
  are the file, whatever they begin with. Then it knows the sealed format, opens it, and compares what it held. So plain
  and sealed files stand side by side, and each reads with the switch on or off. The recorded sha256 and size, and the
  upload's limit, are always the file's own, never the sealed bytes'.
- *A key that cannot be had is no changed file.* It is an `OSError` (`storage.StoreKeyUnavailable`), as a disk that does
  not answer is: nothing is stored, or the file cannot be read now. A changed byte, or another file's sealed bytes, is
  `OriginalCorrupted`, as a changed plain file is.
- *A key is made once*, with the first file it seals, for a practice and for a recording. Where its row is gone from the
  database while a file it sealed lies there, or one that cannot be read now, no second is made, which would open none
  of them: nothing is stored for that practice, or of that recording, until the row is back (`sealing.key_is_lost`).
- *What was stored before* stays plain, and is read so, until a ruled act seals it (`studio/sealing.py`; the installer's
  `seal-stored-files`): one file at a time, under the lock every deletion takes and that of the row it belongs to. The
  key is committed before anything is sealed with it; the sealed copy is written beside the file, synced, read back,
  opened and compared with the recorded sha256; then it takes the file's name in one rename. So the name holds the old
  file or the new one at every moment, and both read: the act can be stopped or killed anywhere, and run again. A file
  it cannot vouch for - missing, sealed with a key that is gone or damaged, unreadable, or not the recorded bytes - is
  left and named, and nothing of a practice under a legal hold is touched.
- *A practice's disposal destroys its key last* (`studio/disposal.py`), once its rows are committed as deleted and none of
  its files is left: the wrapped key is overwritten and its row says when. What a backup of the volume still holds of the
  practice then opens only with a backup of the database from before. One document's disposal leaves the key.
- *No way leads back* to a release that reads only plain files while an original or a report is stored sealed, and while
  anything is, no pair is started without the key that opens it, nor one that seals with a file that holds no key: the
  installer asks first.

### 5.2 Jobs and the worker

upload, answers or retry -> `jobs.start_round` (round n+1, queued, with the context as it is now) -> Job `code` ->
`stage_code`: prepare the document -> READER send -> CHECKER send -> combine -> round done -> encounter state.

The worker (`run_worker`) is one process running `CPT_STUDIO_CONCURRENT_DOCUMENTS` threads (default 4; the installer
gives 8 from release 4.6, R46-C - `ops/install.py` `INSTALLED_FIGURES`), each claiming
queued jobs with `SELECT ... FOR UPDATE OF job SKIP LOCKED` on its own connection - since the bulk upload, the oldest
job of the practice with the fewest jobs running (`jobs._practice_running`), so one practice's batch of a hundred never
keeps another practice's documents waiting behind all of it, and within a practice its other work before its batch work
(`jobs._bulk_work`: a date read, or a batch document's first round), so a single upload never waits behind its own
practice's batch, and among a practice's batches the one with the fewest jobs running (5.13: REFUTE-3's Q3-W1;
otherwise the oldest first). One chain per encounter: every action that
queues a job holds the encounter row lock and refuses while one is queued or running. Each send takes one of N provider
slot locks without waiting (none free: the job is queued again after 2 s; the process also counts its own sends in
flight, so a send whose database session ended keeps the other threads out), checks a member's Stop, a standing hold
and the spending ceiling (5.4), and is reserved in the database before any network I/O. A round reuses a run it already
paid for after a crash between sends. A job that cannot start within 120 minutes expires (resumable). The stale sweep
settles what a dead thread left running as its stage would have settled it (`jobs.abandoned_outcome`): a send in
flight becomes `unknown` and fails its round, as does an earlier `unknown` no operator reconciled; a send that failed
fails the round with its own kind; only a round with nothing it sent unsettled is cancelled, for a Resume. The worker
beats every 30 s; a beat older than 120 s reads as processing paused on the page.

### 5.3 The coding step (`studio/fable/`)

- `client.py` - Anthropic's official SDK (`anthropic==2.11.0`, `max_retries=0`), one streamed send per request:
  `claude-fable-5-2` unless the send's setting names another model (below), `max_tokens` 96,000, `output_config.effort` from `CPT_STUDIO_CODING_EFFORT` (default `high` since release 2, R2-33; release 1's was `max`), the
  server-side fallbacks in their default form. Outcomes: a final message is `succeeded`, or `failed` for stop reason
  `refusal` (declined) or `max_tokens` (too long); an HTTP or stream error is `failed` with its status and type; a
  timeout or lost connection after the request started is `unknown`. A message served by a fallback is recorded as such
  (operators see it). Modes (`CPT_STUDIO_CODING_MODE`): `disabled` (default), `replay` (recorded messages by request
  sha256), `live`. The bench patch (2026-12-20, D1194): each send's model is a setting - `CPT_STUDIO_CODER_MODEL`
  (`claude-fable-5-2` by default), or its purpose's own (`CPT_STUDIO_MODEL_READER`, `_CHECKER`, `_SPECIALTY`,
  `_QUOTE_CHECK`, `_ANSWER`, `_DATE`) - one of the models the documentation names as current (`catalog.py`), and the
  reader's and checker's efforts are `CPT_STUDIO_READER_EFFORT` and `CPT_STUDIO_CHECKER_EFFORT` (each the coder's effort
  when not given); a model with no server-side fallback (`claude-haiku-5-5`) is sent none; `CPT_STUDIO_PROMPT_CACHE`
  `on` marks each send's system text for the prompt cache (`off` by default; the sheet of a code year, which stands
  before that text in a block of its own, is marked whatever the setting says: 5.5); the worker's start refuses a
  combination the documentation says a model does not take. Every default sends release 4.7's request, byte for byte, to
  every round but those told such a sheet.
  The switch to Claude Opus 5.6 (2026-12-21, D1259): the installer writes the model of every send
  (`ops/install.py` `CODING_MODELS`; the receipt's `coding_models`), and a send is moved only where a paid test has
  shown the model there. On `claude-opus-5-6`: the reader, the checker and the quote check of a document's own round,
  the specialty check, in every practice (D1269), and (D1270) the two kinds of round that name a model of their own,
  read from the round's own context by `jobs.round_model`: the reader, the checker and the quote check of an anesthesia
  round (`CPT_STUDIO_MODEL_ANESTHESIA`), and the reader and the checker of a round made after the practice answered a
  question or corrected the date of service (`CPT_STUDIO_MODEL_ANSWERED`). On `claude-fable-5-2`, release 4.8's requests
  byte for byte: the date reads and the document search. A round's reader and checker are one model's: a pass that reuses a paid reader sends its checker
  to that reader's model, whatever an install between the two passes says. A paid quote check, or a paid read of the
  specialty check, asking the same is reused whichever model made it, and one that may have been billed is never sent
  again on another (`jobs.kept_check`). `tests/test_coding_models.py` pins it.
- `catalog.py` - what Anthropic's documentation says of each model a send may name and each model its fallback may run
  on: its output limit, efforts, server-side fallbacks and their permitted targets, citations, PDFs, its thinking
  default and its cache minimum, each fact with the page it was read on (2026-12-20).
- `credentials.py` - the credentials file read strictly as data: a regular file, not a symlink, owner-only, at most
  32,000 bytes, `ANTHROPIC_API_KEY` required, `ANTHROPIC_WORKSPACE_ID` optional.
- `document.py` - the original as the API reads it: a PDF as a base64 document block with citations; a Word file
  converted to PDF (5.12: its package checked and edited, then LibreOffice in a bounded child of 70 s with a memory cap,
  a throwaway home and profile and no inherited environment, in the converter service in production), then sent as a
  PDF - or refused, with nothing sent (5.12); text and pastes as a text document block. No local PDF parsing changes
  what is sent: release 4.5's page check (5.3b) reads the same bytes in the worker, for warnings only.
- `prompts.py` - the reader's and checker's instructions; the practice's date of service, insurance and earlier answers
  travel in the user text, outside the document; the checker also gets the reader's code list and the reader's
  questions with their ids. Each question is written once, in the answer's top-level `questions`, with an id (the
  reader's `Q1`, `Q2`..., the checker's new ones `C1`, `C2`...) and the lines it concerns in `affects`; a code, a review
  and a missed code name the questions they depend on in `question_ids` instead of writing a question of their own, and
  the checker refers to a question the reader already asked instead of writing it again (D370, D372).
- `result.py` - the final JSON is the LAST fenced block of the joined text, whatever its fence (three or more backticks
  or tildes, any info string or none, any case); when it does not parse as strict JSON, the widest `{...}` span, read
  only when it reaches that block (never an earlier block); text after the last block that holds a `{` is unreadable
  too, since the code cannot tell which answer is final. Strict JSON: a repeated key, NaN, Infinity, a number too large
  to be finite, a NUL character or a lone surrogate make it unparseable. Anything unreadable fails the round
  (`unreadable`), never resent. The shape only is checked and only lossless conversions are made: modifiers are a list
  of strings (an integer item read as its decimal string, a blank item - which carries nothing - removed) or not given;
  units a whole number as written (0 included; a string of digits read as its number) or not given; a reason list
  joined; a question list one question each; a line label the reader writes on its own items must be its place in the
  list; a code line's code (a reader code or a missed code) written with the CPT book's marks before it - `+` an add-on,
  `#` a resequenced code, at most one of each - is the code they mark (`+22614` is 22614: the code itself says what the
  mark says; owner direction 2026-11-22, D390, nothing may drop a code the coder writes), and so are a review's code, the
  checker's correction and a question's target, so a marked line and a marked review of it agree (refutation
  N2-1-1..4) - a review's code, a correction and a target in any other form are kept as written and matched as before
  (white space and case aside), never unreadable; a stored round is read again whenever a page shows it, so the release
  that installs this reading checks, before its switch, that no stored round holds a marked code (refutation N3-1-1;
  cpt.quillmd.com held none); a code line's code in any other shape is unreadable, never corrected or guessed. **Lines**: every code row has one -
  `L1`..`Ln`, the
  reader's codes in its order, then `M1`..`Mk`, the checker's additions - and the checker is given each line and names
  the line of every review. **Combination**, the only glue logic: a reader line keeps the reader's status only when the
  reviews naming that line and its code all say `agree` (at least one) and no other review names the line or its code;
  otherwise `needs_review`, both reasons kept. Release 3.2 (D-R32-1), in a round coded with ICD-10 on only: a ready line
  that rule keeps also goes to `needs_review` when a review of it states another `correct_code`, `correct_units`,
  `correct_modifiers` or `correct_status` (read losslessly as the line's own field; absent, null or blank states
  nothing) or a question of the round names it - or names no line at all, no line or review naming it (the
  reader's own such question whatever review names it), so it may concern any line (the merged fix's refutation
  rounds 1 and 2; the final fix's refutation) - or it or a review of it writes a question or a
  reference to one on
  itself (refutation rounds 1 and 2: a reference naming no question too), and a `not_supported` line when an agreeing
  review gives `ready` or `needs_answer` for that very code - the coder's own hold signals reaching the line; it only
  holds, and CPT Studio's sentence says why where the check agreed. And one dispute, one hold (D-R32-6; the same rounds, their
  diagnosis sections read exactly, no diagnosis review unplaced): a ready line held only by a disagreement that changes
  none of its `correct_*` fields and whose pointers differ only by leaving out or adding diagnoses the same check
  disputes (the reader's naming only its own `D` lines, the rest in the same order, the check's list not empty, the
  primaries equal or the reader's a disputed one the check leaves out; refutation round 2) is ready again - a disputed
  diagnosis counts only while a person must still decide it (`needs_review`, and a decision can be recorded on it;
  refutation round 1), so it stays with a person; a line that asks a question itself, or any review of which does, is
  never released; and the line's second check keeps the disagreement as written. A review that names no line, an unknown
  line, or a line with another code
  is kept for the operator, shown to the customer as a note on the encounter with its reason, and sends every line it
  names, or whose code it carries, to `needs_review` - or every line of the round when it reaches none that way: the
  code never picks a line for it. A verdict that is neither exactly `agree` nor exactly `disagree` is no clear verdict,
  and the line needs review. Every code the checker found missing is a line of its own, `needs_review`. The round's
  questions come in this order: the reader's, the checker's, each line's own questions not yet asked (its question text,
  today's shape, and any question object written in its `question_ids`; the reader's lines in order, then the missed
  codes), the questions reviews define on themselves with an id, and last those of the fallback (below). Two questions
  are one only when their text is the same with case and spacing folded - nothing reads what a question means, so a
  question written again in other words is asked again, and a repeated id stays two questions. A question object
  (`{"id", "question"}`) a line or a missed code writes on itself is asked and shown on its row. One a review writes
  without an id is shown on its line's second check (when it is the review shown there) and asked only by the fallback,
  as the same text in the review's `question` field is today; with an id, it is asked as one of the checker's questions,
  naming the review's lines - a question added, never one lost. Any question object with an id also defines that id
  among its author's questions, and the id is one of those its item names. Each question names the lines it affects: its
  `affects`, the line it is written on, every line and missed code whose ids name it, and the lines of every review
  whose ids do (an id names every question carrying it, case-insensitively, among the questions its author was shown:
  the reader's for a reader line, the reader's and the checker's for the checker). An id that names no question carries
  no text and is listed on the operator console, as are the ids both answers defined (a checker reference to one reaches
  every question carrying it in either answer, which is one question where their texts are the same; the code never
  picks one); any shape of `question_ids` is read without failing the round. A string in `question_ids` is always an
  id, so question text written there as a plain string names no question and reaches only the operator console - a
  known limit (D378): it takes two departures from the instructions, since the question also belongs in `questions`,
  and telling such text from a malformed id such as `Q1, Q2` would mean guessing. A code row shows its own question
  text, then the text of the questions its own ids name, one per line; a question naming the line only by its `affects`
  is not repeated there. A question whose text is blank - nothing left once U+FEFF and white space are removed; every
  text the page's trim() empties is blank by this test, which also counts U+001C to U+001F and U+0085, characters the
  page keeps - is no question, and an id blank by the same test is no id. A `needs_answer` line no question names by
  its affects or its question text gets its agreeing reviews' own questions (as before; a question object in its
  `question_ids` names it without silencing them), or - when none, and nothing names it either - CPT Studio's own.
  Answers in the earlier shape (a question text on each line or review, questions without ids) read exactly as before,
  with one exception: a question whose whole text is U+FEFF and white space is now blank and carries nothing, and a
  `needs_answer` line then gets the fallback when nothing else names it. The merge costs in proportion to what it reads
  (sets of question numbers, each reference list resolved once). A known limit: because a reference reaches every
  question carrying its id and a row shows every question its ids name, an absurd answer with many distinct questions
  sharing one id and many lines naming it multiplies the size of the stored round. The problems are the reader's.
  **Citations**: a whole line `LINE L<n> <code>` (reader), `REVIEW L<n> <code>` or `MISSED M<k> <code>` (checker),
  the code with or without the book's marks, starts that line's section; a citation after it is filed under the line when
  the marker's code is that line's code, else under `_document`. A section also ends at a line holding exactly `END`
  (both answers are asked to end their last section with one), at the start of the final answer, at a heading, a
  thematic break, a code fence or a line that only looks like a marker; a cited block whose own text holds a section
  change is filed under `_document`. Without `END`, a plain paragraph after the last section stays in it: a known limit,
  since telling it apart would mean reading its meaning.
- `pricing.py` - each model's documented rates (input, the 5-minute and 1-hour cache writes, a cache read, output per
  million tokens; claude-fable-5-2's $8, $10, $16, $0.20 and $40; claude-haiku-5-5's by prompt length), a run's cost
  priced from its usage at read time - each attempt at its own model's rates -, and a send's worst case over every
  attempt it may make (two with the server-side fallbacks, the second also reading the first's partial answer, priced
  at the most expensive model it may run on: for claude-fable-5-2 that is claude-fable-5-1, which costs more - release
  4.7 priced it at claude-fable-5-2's rates; a request carrying a cache marker has its input at the cache write rate).

### 5.3a The specialty check (D572; `studio/specialty.py`, `studio/fable/specialty.py`)

A practice codes its first specialty (`Workspace.category`, which an earlier release reads alone) and any an operator
adds on its console page (`Workspace.added_specialties`, a nullable list column on the workspace row; the first never
moves). Before a document's first coding, the code job (`jobs._code`, right after the document is prepared) runs
`specialty.gate`: read A reads the document with citations, read B reads it page by page as printed, and a referee -
told only their verdict words, the specialty names they gave and their page numbers - reads it again when they do not
settle it. Each is the coder's request shape, sent to the model `CPT_STUDIO_MODEL_SPECIALTY` names (5.3), over the
coder's own document block titled `Document` (the file name never reaches a read), at
`CPT_STUDIO_SPECIALTY_CHECK_EFFORT` (the coder's effort when unset). Code guards each answer mechanically: one fenced
JSON object with exactly its keys, a verdict of four words, slugs the practice or CPT Studio names, and a quote that lies in the document - a text document's own text, or a passage the API itself cited.
Two agreeing reads, or a sure referee siding with one, decide; every stop that names another specialty rests on
verified words; anything else waits for a person. Every send goes through `jobs._send`; the check's runs
(`specialty_text`, `specialty_pages`, `specialty_ref`) are kept out of `jobs.PURPOSES` - they count against no coding
ceiling and never hold back a Resume, a Retry or a switch-back - but count on the Spending page. A paid read is reused
for an identical request only, whichever model it was sent to (`jobs.kept_check`); an unknown or paid-but-unusable read
is never sent again (no answer); a read refused before it answered fails the round with the coder's own sentence, never charged. The worker's stopping is read before
each send and before a pass goes on to the coder (`jobs.Requeue`), so a parked worker finishes one send or the coder's
two, never both. A stop is a failed round (failure kind `specialty`): billing's own $0 row and the hold released. The
person's choices: Code it (the guarded Retry, `jobs.retry` with `specialty.code_it`: charged once, who and when
recorded, never checked again) and Don't code it (`POST /api/encounters/<id>/not-coded`, `specialty.leave`: final,
never charged), a person at the practice alone. The check never runs again once a document was coded or a person
chose, nor on a round begun before the switch. `CPT_STUDIO_SPECIALTY_CHECK`: `off` (the default; nothing sent),
`record` (checked, never stopped; once the switch reads `on`, a decision it recorded for a document not yet coded is
applied from the reads already paid for) or `on` (the installer's). A dictated note signed on one of the practice's own
note types is recorded as that specialty (`specialty.from_template`, the hand-off's call) and not checked.

The date of service nobody typed (2026-12-27; `docs/foundation/rulings/2026-12-27-cpt-studio-date-by-agents.md`,
`studio/fable/first_reading.py`): reads A and B of a single upload with no typed date, its round coded with ICD-10 on,
are asked for it first and for the specialty after, in the same request, each question with its own JSON block; the
referee never is. A read is asked by what was typed, not by what stands there now, so every pass finds the reads paid.
Where both give one date and the bulk upload's own guards let it stand (`studio/dates.py`, 5.13: by the document's own
words for a text, by the API's citations for a PDF), `specialty._keep_date` writes it before the check's record and in
one transaction: `user_values.service_date` with the `date_read` of 5.13, and the round's context, in which everything a
date chooses is chosen again (`jobs.dated_context`: Medicare's tables and CMS's file of codes; the year's sheet after
it, by `jobs._code_year`). From there on the document is coded byte for byte as with that date typed. Anything else - no
date, two, one a guard refused, an error - leaves the document undated and codes it at once, as before; nothing is
written over a date that stands there or once the round's first coder is paid. `specialty.checked` says which it was
(`date`: `settled`, `stands`, `none`, `apart`, `refused` or `error`), of such a document alone, and never the date.

### 5.3b The page check (release 4.5, D956 row 2 and D967; `studio/pagecheck.py`)

A picture-only page reads right through the API's page picture, but a quote from it carries no citation, so nothing on
it is verified (D967's paid probes). The code job (`jobs._code`, after the document is prepared and its Word view kept,
before the specialty check and the coder) records on the round, in `CodingRound.page_facts` (migration 0032, nullable),
which pages of the PDF it sends cannot have their quotes matched to the file word for word: `picture` (a covering
picture -
images spanning 70% of the page's width or height, covering 55% of it together, so a scan inside margins counts, and on
a page with no text outside its header and footer bands but a scrap (under 20 characters) any images over a quarter of
it - beside under 200 characters outside those bands; it IS a picture of a page where its body shows a stamp at most,
and MAY be one beside more body text or beside body text under see-through images alone: soft words, never none),
`drawn_text` (words drawn as shapes), `hidden_text` (unseen text - render mode 3 or 7, alpha 0, or under an opaque
picture: a scanner's text layer - at least as much as the body shows, so bands never dilute it), `low_resolution` (the
covering picture's sharpest opaque image or stencil mask under 150 dpi), `sideways` (the page as shown does not read
upright; `/Rotate` alone never warns, nor does turned text in a band), `form_fields` (widgets), and the document's
`xfa`. Every ambiguity resolves to a warning (D983): the visitor follows clipping paths as their bounding boxes (a
picture covers and hides within that box - more than it shows under a turned or curved clip, never dropped), see-through
images (they cover, never hide) and forms pypdf never reads (it walks them itself; past pypdf's own 5,000 it skips any
further one, as pypdf does). A form that cannot be read is left out, as pypdf leaves one out with a line in its log
alone, while the boxes such forms may paint in come to under a quarter of the page together (a logo, a stamp); from
there on the page is unread. So is a page that names an object of a damaged object stream, or whose contents are no
stream: from its version 7.2.0 pypdf reads such a page as an empty one, without an error (release 5.2, R52-5). An unread
page is said to be one, never "checked". A record another release made reads as not checked. It is
computed by code, never by a model, on exactly the bytes sent (`Document.data`; nothing sent changes), in a bounded
child of the worker (dates' limits: 45 s, 768 MiB, the first 200 pages, a soft deadline of 38 s) that takes turns with
the date stage's own PDF reads (`dates._TEXT_TURN`, waited for at most `turn_wait_seconds()`: one child's 50 s turn
for each other document coded at once - 150 s at the settings default of 4, 350 s at the installer's 8, as the
converter's wait grows with the figure; repair round 2, R46C-3), with pypdf's plain extraction and an
operator visitor that keeps its own graphics state; images are measured from their dictionaries, never decoded. The web
never imports pypdf. What is stored is numbers, booleans and fixed words only - never a word of the document, a name or
a field value - with the derived warnings and the check's version; a resumed pass, or a later round of the same bytes,
reuses it. Three states every surface keeps apart: NULL (no check: a paste, a text file, a round not yet at its check, a
round coded by release 4.4), not checked (with why) and checked or partly checked (warnings possibly empty). The API
keeps NULL as it is (`document.page_check` null for a round release 4.4 coded, as it read); the document page says of a
coded PDF or Word document with none that it was coded before CPT Studio looked at pages for scans and hidden text
(`pagecheck.CODED_BEFORE_WORDS`), in its Pages to check panel and review dialog, and the PDF report prints nothing of
the check (such a report is release 4.4's, so none goes stale at the install). The words are built once, in
`pagecheck.page_check` (the API's `document.page_check`) and `pagecheck.line_note` (each code's and diagnosis's
`page_note`); the page, the PDF report (the check's sentences, and a noted quote's short words) and the console print
them as given. A failure of the check is logged by its class name and never fails, stops or holds the round past its own
limits (since release 5.1 it is also stored as not checked, and a line may wait for a person because of it: R51-6,
below). Release 4.6 (R46-6; the owner's D1070) words every sentence plainly - "a scan or photo of a page" for a picture
page, "its words are an image" for drawn text, "matched to the file" said only of what the API cited (a hidden text
layer) or could not cite - with every action and placeholder kept; the document viewer's note on a page with no text
to search reads the same check (`document.page_check`'s warnings: their kinds and pages) instead of guessing.

The page rules are heuristics with known gaps, each of which reads "checked, no warnings" (the lead's D988): a scan
covering 0.25 to 0.55 of a page beside 20 or more typed characters in its body; a scan split into bands; a full-page
scan beside a typed index block of 200 or more characters; a scan inside an annotation's appearance or a tiling pattern
(the visitor walks neither). The per-line rule covers them for a line with no citation at all - one precise rule that
reads no page: a code or diagnosis line whose quotes include none the API located (the coding review's own quotes
only) is noted on the page and in the API's `page_note`, whatever the check says and with no check at all - a paste, a
text file, a round release 4.4 coded - in one sentence worded on the server once (`pagecheck.NOTE_UNCITED`: "The quotes
for this code were not matched to the file word for word. Compare them with the document before approving." - what is
known and no more, the lead's D995: no code searches the file for a quote, and the
quotes' pages are the coding review's own). A scan with no text layer carries no citation, so a line quoted only from
such a page a rule missed is noted all the same; a line with at least one citation never takes the note, whatever its
pages (since release 5.1 a citation on a page the check calls a picture or drawn text is none: below). Where the check
flagged an uncited line's quote pages too, or names the pages with no text as where quotes naming
no page of the file may come from, the one note says both, "matched to the file word for word" once. A cited line is
noted only where every
citation page has hidden text. No line note's sentence reaches the PDF report (D983): a noted line prints as its quotes'
short words alone, from the kinds and pages a page rule named - a merged note's exactly as before the per-line rule,
never the rule's clause - and the per-line note alone (`kinds` []) prints nothing (`pagecheck.reported`; the lead's
D991): the report labels every uncited quote "Quoted by the coding review, not matched to the file word for word"
already (`physician_report.REVIEW_QUOTE`), so the sentence would only say it again, and the report's mark
(`pagecheck.report_mark`) never names it. So a round release 4.4 coded changes at the install by its uncited lines'
notes alone, on the page and in the API, and its PDF report is never made again, nor counted, for them; the Excel
file prints none of it either. Release 4.6 rewords the labels themselves, though (R46-6; the review-scope row since
the clinical lens's R46-LENS-8), so a PDF's state also marks the words it prints of quotes the API cited none of
(`customer.quote_mark`, the state's `quotes`: `physician_report.quote_words`, R46-LENS-7): a PDF stored before
release 4.6 with such a quote - printed in earlier words, its state naming none - is made again on its next request,
once; one whose every quote was cited is not.

Release 4.7's quote check (the owner's D1071; R47-1 to R47-9; `studio/quotecheck.py` and `studio/fable/quotecheck.py`).
"Computed by code, never by a model" stays true of the page facts and the warnings; the quote check is a separate,
named result: one second reading (by the model `CPT_STUDIO_MODEL_QUOTE_CHECK` names), per coding round, of the quotes that come only from pages with no text layer
(`pagecheck.reads_again`: uncited, the check ran, every quote's page a picture or drawn text - the one predicate the
step and every surface read). It runs in the code job after the combination and the official list's holds and before
the answer step's rules and both done writes; it sends one request - the coder's shape over the coder's own document
block retitled 'Document' with citations off, the quotes and their pages and nothing else - through `jobs._send` with
a refusal that ends the step and never the round; its purpose, `quote_check`, is outside `jobs.PURPOSES` (gated by the
ceiling at its own send, counted on the Spending page, never against a later coder send, never a switch-back hazard).
Code reads the reply's ids and four answer words only. Each line it covers keeps `page_reading` in its stored row (no
migration), and a ready line whose quotes were not every one read on its page - a reading refused, failed, unknown,
capped or not made included - moves to needs_review; nothing else changes, and the round is written done whatever ends
the check. The surfaces read the reading back by the quote's index (`customer.quote_reads`, built in one loop with
`quotes`): `page_note.reads` and its sentence, each quote's words on the page, in the viewer and after its locator in
the PDF report (whose mark carries them); the console's round card shows its counts and, with the content open, each
line's reading, and its runs are listed with their reconcile. Switched off (the settings' default) it sends nothing and
every request and done write is as before. A line one of whose quotes the vendor-name filter (`customer.shown`)
rewrote shows no reading on any surface, and the PDF report prints none after a quote the filter rewrote as it is
printed (`physician_report.said`): the words shown are not the words read (the lead's D1095, R47B-CLIN-1). Since the
owner's rule of 2026-12-19 (section 5.10) a quote that is the document's own text, verbatim, is never rewritten, so it
keeps its reading; a line with a quote still rewritten shows none, as before.

Release 5.1 (quotes and marks on scanned pages; R51-1 to R51-7). A scan whose file also holds one line of text - a fax
header - gave every code that line as its quote: the coder reads the page images, but the API can cite only what the
file holds. So `customer.citations_index`, the one reader of a round's citations for every surface and for the quote
check, leaves a citation on a page the round's page check calls a picture or drawn text, with fewer than `DRAWN_CHARS`
characters outside its edge bands (`pagecheck.bare_pages`), out of its line: a line with no other citation is uncited -
its own quotes shown, its pages read again - and one also cited on another page keeps that citation and stays cited (a
known limit). A picture page with more words than that in its body keeps its citations: they are typed there, as on a
note printed over a letterhead picture or a photo page with typed captions, and the API cites them rightly. The facts
cannot tell such a page from a scan with one line typed on it (an e-signature), where a line cited from that line stays
cited, as before (a known limit; the page's own warning stands). Nor can they tell a picture page with fewer - two
photos captioned in a word each, a chart whose title stands in an edge band - from a scan with a stamp or a fax line, so
its citations are left out as theirs are: a line cited there alone shows its own quotes - read again where each of them
names such a page, else noted to be compared with the document - and waits when it has none (a known limit). A citation
left out is filed under `_document`, as one no line's section holds is: no line's quote, but still words the file holds,
so a quote of them is verbatim as before (section 5.10). The stored `citations` never change, and nothing is left out
with no page check, one that did not run, or a citation with no page. A PDF's state marks a round with one left out
(`customer.LEFT_OUT_MARK`), so a PDF stored before is made again once. The quote check also asks where each quote is:
"box", whole thousandths of the page as it is shown, read by `studio.fable.quotecheck.place` - at most half the page
tall, or a tenth of it wide (a line down a page scanned sideways), else no place; where a badly written box spoils a
reply's JSON block, that block, found in the reply as it was written, is read once more with null for each box that is
nothing but numbers, commas and brackets (`_unboxed`), so its answers stand and it gives no place, and a block spoiled
by anything else is unread as before, its lines held - and kept as `page_reading.places` beside the answers (`'v'` stays
1; an earlier record has none), served as `page_note.places` for the viewer to mark (a passage merged from several
quotes has one only where the worst of their answers found it). A place decides nothing: it is read apart from the
answers and after the hold, and no status, sentence, report, report's mark or audit row changes with one; the console
counts places and prints none. The instruction's new words make the check another request, so a reading paid for before
is not reused: a later pass of its round sends it once more.
R51-6: a page the page check never looked at may be a scan, and then nothing has read its quotes again. So a ready line
with no citation, one of whose quotes comes from such a page (`pagecheck.looked_at`: no check, one that did not run, a
page unread or past the last one reached, or no page named while one was left out), moves to needs_review with
`page_reading`'s why `unlooked`: nothing is sent for it, `quotes.checked` records it with that reason, and its note says
so after its own words, whose kinds and pages stand (`pagecheck.WAITING`). A text file or a paste has no pages and is as
before. A check that left out a page it could have read does not stand for a later pass (`pagecheck.current`): that pass
looks again, and of two checks of one file the one that read more pages is kept (`pagecheck.fuller`), so a busy moment
never holds a line for good; where a look reads pages an earlier, stopped pass had not, that pass's quotes are asked
about once more with theirs (a known limit). A check that could not be made or stored is stored as not checked
('failed'), so the page never reads as a round coded before there was a check - unless an earlier pass's look ran, which
stands; when even that cannot be stored, a line waits unless an earlier look had read its page. A file in which no page
was found is not checked either, and release 5.0's record of one, which said it was, reads as a check that failed. A
line with a citation is not held, though on a scan nobody looked at the citation may be a fax line: the document's own
"not checked" sentence stands over every code (a known limit).
R51-7: a ready line with no quote of its own, cited on scanned pages alone, has nothing left to show, so it moves to
needs_review with why `no_quote` and a note that says so; nothing is sent for it. A line with neither a quote nor a
citation is as before. Both holds are the quote check's (`QUOTE_CHECK`): switched off, no line is moved.

UNCOVERED, a known limit no rule of this release notes (the lead's D995, from the final refutation): the API cites a
page's hidden text layer - a scanner's text behind its picture - as it cites the words a page shows, and a cited line
is noted only where every citation page is `hidden_text`. A layer that rule misses (under 50 hidden characters, or
fewer than the page's body shows: under half of its text outside the bands) leaves a line whose quote was cited from
it - words the page may not show - with no note; where the picture rules miss the page too (a full-page scan beside a
typed index block, an inset scan on a typed page), it takes no warning either, and a document of such pages reads
"checked, no warnings": a false all-clear. `pagecheck.record` keeps no facts of a read page it did not flag, so no
reader can tell such a page afterwards; covering it needs a new check version (hidden counts kept for every page, or a
soft kind for any hidden layer), a later release's.

### 5.4 Spend, holds and unknown outcomes

Spend: before each send, the priced cost of every run already on the revision (the checker's and billed failures
included) plus this send's worst case - from the API's own count of its input tokens - must stay within
`CPT_STUDIO_DOCUMENT_CEILING_USD` (default 25), or the round fails `ceiling` and is not offered again. When the count
fails nothing is sent and the round fails `busy`; there is no byte estimate. Holds: an authentication, permission,
billing or quota refusal records an `InterpreterHold`; while one stands nothing is sent and rounds fail fast (`hold`)
until an operator releases it. A rate limit or overload fails the round `busy`, for a member's retry. An `unknown` run
fails its round and counts against the ceiling at its reserved worst case; Resume and retry of its round wait for an
operator's reconcile (who looked, what they found): until it is recorded the page offers neither, the API refuses both
(`jobs.RECONCILE_FIRST`) and the console offers no retry.

### 5.4a Billing (release 4; `studio/billing.py`, lane S0's contract, lane BC's rules)

What a practice pays is apart from what a coding run costs (5.4): one flat price a document (`CPT_STUDIO_DOCUMENT_PRICE_CENTS`,
800), charged once, when the first of the document's rounds to be written done is (whatever its number), held while
it runs, never for a failed or stopped round, an earlier review or a document uploaded before billing; a prepaid balance may go below zero down to a credit
limit that grows with what the practice has paid, or the practice pays a monthly bill, due 15 days after its UTC month
and pausing uploads 15 days later while unpaid (the lead's R4-2 to R4-4). Money is integer cents in an append-only
ledger; billing reads a round's state, number and finished_at and nothing else, and no round write changes (D358,
D461). The hooks - `state.refresh`'s settle after the commit, the upload's check and billable row, the guard around
every restart of a document (answers, a change, a corrected date, a resume, a retry), the session's block, the worker's tick and start - each read nothing while `CPT_STUDIO_BILLING` is
off, the default (release 3.2's behaviour). **There is no payment company and no payment key** (the owner's D478, the
lead's R4-5): no card data, checkout page or webhook; an owner's "Add funds" is a request, and an operator records the
payment received in the console, with the security key. The web and the worker hold no billing secret. A payment or a
bonus recorded in error, or a payment returned unpaid, is reversed by an operator in full with correcting rows - each
part taken back from where its money now is (its bill, or the balance a refund moved it into), never an edit, at most
once (the lead's R4-19, the owner's D509); a bill it makes owe again before its pause day pauses uploads no sooner than
15 days after the reversal. A closed practice's account takes three acts only: its payment of what it still
owes, the refund of a document charged after its close, and a reversal (R4-20).

### 5.5 Reference sources (`studio/reference/`)

CMS reference data, installed by management command: `import_reference` reads the PFS RVU and practitioner MUE files
(sha256 checked before opening; code-keyed facts only, descriptors never imported) and `store.py` answers
date-applicable lookups (a source applies only inside its effective window; two covering one date are ambiguous and
neither is used); `import_passages` loads the bundled, sha256-pinned CMS policy passages (`reference/data/`), which
`passages.py` reads and stores. The retrieval that read passages for a code, with its dormant endoscopy code-family rule
set, was deleted (FIX-SPEC-2 section 8): nothing reads a passage for a code, and no code-family or code-range rule is
kept anywhere (`tests/test_no_rule_engine.py`).

Release 3.2 (D503; the owner's D499): the coding path reads this data in one place, for the second check alone.
`import_reference` also reads the Level II modifiers of a quarter's Alpha-Numeric HCPCS file (each modifier's CMS
long descriptor - its definition, as CMS wrote it, never its short descriptor, an abbreviation that can drop the
condition telling a right modifier from a wrong one, refutation round 2, F-r2-0-1 and F-r2-1-0 - and dates; a file
holding a modifier of CPT's shape is refused whole) and a quarter's NCCI practitioner
PTP edit files as one source (each part sha256-checked and named by CMS with the declared version, refutation round 2,
F-r2-1-1; every edit row of a pair kept with its dates and modifier
indicator - the rows deleted before the quarter too, the file's history - and the file's own indicator legend). With
`CPT_STUDIO_CMS_FACTS=checker` (off by default; read by `studio.features.cms_facts_for` alone), a round coded with
ICD-10 on keeps, in its context, the sources that apply to its date of service - the MUE table and the modifiers whose
window holds it (`store.applied_sources`), and the newest installed PTP version whose window does not end before it,
since CMS's newest file states each edit's history by its own dates and corrects the versions before it (refutation
round 1, F-r1-1-0) - and its checker's facts slot also holds what
`reference/cms_facts.py` reads from them for the first coder's codes and modifiers, each exactly as written: the HCPCS
Level II modifiers' descriptors and - only for a Medicare claim, since they are Medicare's NCCI tables (refutation round
1, F-r1-0-0 and F-r1-0-2) - the PTP edits of each pair of its codes in effect on the date and each code's practitioner
MUE, never one of 0 (Medicare's non-payment of the code under another column's name, which D503 cut and D504 rules
does not decide a line: refutation round 2, F-r2-0-0): CMS's values and words under this module's labels, never a
sentence of ours, never AMA content. The reader is
never told them and nothing else reads them: the combination stays the only decision logic. The PTP files sit behind
CMS's AMA click-through agreement, so none is installed until the owner decides.

CMS's entries of the codes (`hcpcs_codes.py`; HE-1 to HE-6, 2026-12-27): the same HCPCS file is also loaded once for its
Level II codes - CMS's long words and the first and last day of each, never a dental or a CPT code. Such a round keeps
the newest file begun on its date of service, whoever pays, and its checker is told that file's entry of each code the
first coder wrote, found by the code exactly as written, that is not in force on the date (with no date: that has a
last day), and the codes in force that began the day after such a last day (or, where they would take the part past
`MAX_BLOCK_CHARS`, one line with how many they are). They are chosen by their days alone: which of them took an ended
code's place is the checker's to say, and a round whose codes are all in force is asked what it was asked before.

The codes of a new year (`code_year.py`, `code_years/`): the coding models learned the procedure codes before those of
2027. So both reads of a round coded with ICD-10 on whose date of service is 2027-01-01 or later, or is not known,
are told one text, the year's sheet - what is new, what ended and what changed on January 1, in our own words and from
public sources - before role texts that name the year (`jobs._code_year`, `jobs._pair`). A pass that reuses a paid
reader tells its checker what that reader was told, from the reader's stored request. A round dated 2026-07-01 to
2026-12-31 is told a sheet of its own in the same way, of what changed during 2026, each code with its own first or last
day, and its role texts keep their year. The coders judge by the sheet:
nothing looks a code up in it, checks one against it, warns or holds (D568). Its sha256 is pinned, and a round that
would be told another file ends before anything is counted or sent - or, where the specialty check read its date (5.3a),
after the check's two reads, which a Retry uses again. Every other round is asked what it was asked before,
byte for byte. `ops/INSTALL.md` says what the sheet costs and what its next edition has to bring.

### 5.6 Encounter state (`studio/state.py`)

Written to `Encounter.state` after every job, decision and answer, from the latest round: `processing` (queued or
running), `stopped` (cancelled), `failed` - but `other_specialty` for a round the specialty check stopped (5.3a) and
`not_coded` once the practice chose Don't code it - and once done `awaiting_answer` (a line needs an answer), `needs_review` (a
needs_review line undecided), `ready` (a ready line undecided), `reviewed` (every ready and needs_review line decided)
or `no_codes`. Decisions count per line. An encounter with
no round (a record of the earlier system) reads as an earlier review; Review again codes it.

### 5.7 Decisions and answers (`studio/decisions.py`)

An owner or reviewer decides one line of the latest done round, naming the round the page shows, the line and its code:
a round that is not the latest done one, or a line that round does not hold with that code, is refused (409; the page
reloads). A `ready` or `needs_review` line may be approved or rejected, a `needs_answer` line is answered first, a
`not_supported` line is never decided, a decided line may only be revoked - and an undo names the decision it undoes
(the id the page shows), refused as changed (409) when that is no longer the line's current decision. An approval
carries the review attestation for the reviewer's kind, exactly. Answers name the round's own question ids (a page left
open on an earlier round is refused), are stored as `CodingAnswer` rows, and start a new round with every answer so far
in its context. A failed round (not one stopped at the ceiling) may be retried as a new round once no send of it awaits
a reconcile (5.4).

### 5.8 Exports (`studio/exports.py`)

`cpt-studio-customer-export@3`, from the latest round, which the request names (the round the page shows; another is
refused as changed, 409, before readiness is read). A draft lists every code with its status, units, modifiers, reason,
the second check and quotes with pages, then the questions and documentation notes; the approved report lists only the
lines whose current decision is an approval and whose status is ready or needs_review, with approver, kind and time.
Units or modifiers not given read "not given". Each export is stored once as an `ExportArtifact`; a download serves the
file as it was made; one made from an earlier round stays listed, marked earlier. Its times are in the zone its practice
had when it was made and name it (`studio/zones.py`, DA-27). The doctor's report is the PDF (owner
directions 2026-11-21), and the approved report is also made as an Excel file (owner direction D437, 2026-11-26):
`studio/physician_xlsx.py` lays it out from the report object the approved PDF is drawn from, so the two carry the same
lines and values, and refuses a shape it cannot carry exactly rather than cut or guess; a draft is never a spreadsheet
(`exports.MADE`, `exports.makes`). An Excel file's `export.created` names its writer, and only a file of the current
writer is reused. The TXT and CSV exports made before 2026-11-21 stay stored, listed and downloadable as records, and
none is made again. One sentence stays false by rule: `studio/physician_report.py`'s docstring still calls the PDF "the
only one" - the live PDF modules are left untouched by the Excel lane (EXCEL-SPEC D-X-3), and the next change to that
module (release 3's R3-17) corrects it.

Release 1 (C5): a request for a report that is still current (made from the latest round, no decision on that round
since; `customer.export_current`, the page's own rule) returns the stored copy - 200, one `export.reused` audit row -
instead of rendering another, and a new decision makes the next request render a fresh one. The lock is the document's
row alone (`select_for_update(of=('self',))`). Reports made are limited to 10 per member in 10 minutes and 60 per
practice in an hour, and uploads to 30 per member in 10 minutes (`studio.rate`; 429 `rate_limited` with `Retry-After`;
the first refusal of a window writes a `SecurityEvent`). A copy still current counts toward no limit (lead ruling
2026-11-24): `exports.create` answers it from a read without a lock, before anything is counted. It calls the API's
`charge` only when that read finds none and the request sets out to render a new report, outside any transaction, so
the counter is never held under the document's lock; the request has then been counted whatever answers it - the
report made, the copy another request made meanwhile, a report that cannot be made (EXCEL-SPEC D-X-28) or a refusal
(409) found under the lock. A refusal found by the first read (409) is never counted.

An addendum signed to the dictated note a document was made of (ruling DA-18; 5.14) is read by no coding round until a
person has the note coded again with it, and the reports say which it is. One made while it is not carries one sentence
above its codes, with when it was signed, and the state it was made from names the addenda (`customer.MADE_FROM`), which
are read once the document's lock is held. A report stored before is then no longer current: it stays listed, marked
earlier, and the next request makes it again. One of a round that read the note with its addenda says that
(`customer.addenda_coded`); those are the round's own, so no state names them. The document's record bundle, and its
folder in a practice's export, hold the files of each beside those of the note, under `addenda/`
(`record_bundle.document_files`). A report of any other document, its state and the statements that make it are what they
were.

What a second check would report (ruling HE-5) is printed in a draft PDF, never in an approved report, and that draft's
state marks the sentences it prints (`customer.would_report_mark`, the state's `would_report`): one stored without them
is made again on its next request, once. Every other report's state is what it was.

`exports.stored_bytes` is the one reader of a stored report, for the download, the record bundle and a practice's
export: each gives the file as it was made, compared with the sha256 its row records, as a stored file is. One that is
not that file any more is refused (its download answers 409), and no request is answered with it: an older whole copy
is, or the report is made again. The bytes stand sealed in the row (5.1), for that report alone, and the sha256 stays
the file's own: one that does not open is refused in the same way, and a report that cannot be sealed is not made (503,
nothing stored).

The physician PDF is made from the snapshot every customer export has been made from (`exports.snapshot`):
`studio/physician_report.py` chooses its words from that snapshot (a draft: every line with its status, decision and
evidence, then the questions, the lines with no saved decision and the notes; an approved report: only the lines with a
current approval, each with who approved it and when), and `studio/physician_pdf.py` draws them with ReportLab - a
searchable US Letter document after the owner-approved first-page design, continuation pages in the evidence-page
treatment, every dynamic string escaped before it reaches ReportLab's markup, no image and no remote resource. The fonts
are the files in `studio/report_fonts/`, embedded as subsets; their licences and `PROVENANCE.md` (source and sha256 of
each file) are beside them, and they are read from the code tree, not served as static files. The PDF is stored like
the other two - one `ExportArtifact`, fmt `pdf` - and served as it was made. Making it reads saved rows only: it writes no
decision, round or state, calls no provider, and gives the same output for the same saved state, but for the Prepared
line (when, and by whom, it was made) and the PDF's own date. A PDF that cannot be made is refused (`exports.NotMade`,
503) before anything is stored.

How the PDF prints text (refutation rounds 1 and 2, 2026-11-21): control characters print as spaces; invisible format
characters, and whatever the report's own fonts draw as nothing (measured from the fonts when they load), are deleted
before the display filter reads the text, so the filter reads what the reader sees; a character none of the fonts draws
prints as U+FFFD - never as a look-alike or a compatibility form, which could change a number in a quotation or spell a
name the filter has already read - and the report's review scope says so; right-to-left text is printed in its stored
order, also said there. Every field the coding review wrote (reasons, second checks, questions, notes, its own
quotations, modifiers) passes `customer.shown`, the filter every customer surface uses - but one of its quotations that
is the document's own text, verbatim (`customer.verbatim`, section 5.10), which is printed as a citation is: as stored,
cleaned only by the printing, never through `said`. Since release 4.7's repair (DQLE-2, the lead's D1154) the filter
itself reads a name past every character the printing deletes (section 5.10), so `said`'s second pass finds nothing
the page did not, and the PDF prints what the page shows of every text the coding review wrote. A model family's name (Opus,
Sonnet, Haiku) is replaced only where it continues a vendor's name ("Claude 3 Opus"); alone it is an ordinary or a
clinical word (the OPUS trial, a MED-EL SONNET 2 processor).

Known limits of the physician PDF (recorded, not defects; refutation rounds 1-5, 2026-11-21): text the coding review
wrote is filtered as on the page, so what the shared filter cannot read is printed as on the page - a vendor name in
look-alike letters (Cyrillic or Greek, enclosed letters a report font draws, Hebrew points or a ligature inside it), with
its version joined to it ("Claude3.5": the denylist bounds a name by digits too), a model family alone ("Opus 4.5"), in
parentheses or split by an invisible character after its vendor name, other model tiers ("Gemini 2.5 Flash"), another
company's product ("ChatGPT", "GPT4o"), and machinery words (a token count, a request id), which the customer scanner
flags except inside a line's own quotation (the page serves it as a quote, and the scanner reads every quote as the
document's words). A word the filter cannot tell from a vendor's name is replaced as on the page (the organ of Corti, a
doctor named Claude) - since the owner's rule of 2026-12-19 only where the quotation is not the document's text verbatim
(section 5.10) - and numbers of one or two digits right after it, joined by dots, dashes or underscores, are read as
its version ("Dr. Claude 2 polyps" reads "Dr. The system polyps", as on main; so does a small range after "organ of
Corti"); a longer number is left (a CPT code, a date). A model family split by an invisible character after its vendor
name, in any field (a modifier too), printed after "the system" (refutation rounds 4 and 5) until release 4.7's repair
(DQLE-2, the lead's D1154), which reads a name as a reader sees it on every surface and replaces the family with its
vendor's name; a dated model id split by an invisible character beside the dash before its family still keeps its
date after "the system" ("the system-20241022"), as before the repair - never a name. The scanner
reads the latest round's quotations as the document's words, so an earlier round's PDF quoting a passage the latest
round no longer cites fails the scan (a false failure, for a person to read), and a token the layout cuts mid-word is
read as two. A value too tall for one row (dozens of long modifiers, twenty reviewers with long names) flows as
paragraphs, and its first heading can end a page apart from its first fact; a code's evidence note can leave its last
line at the top of the next page. A page of this release left open across a switch-back still offers the PDF and shows
the earlier server's refusal (that server also offers TXT and CSV again); a page of the earlier release left open across
the install still offers TXT and CSV, and the server refuses them with its sentence until the page is reloaded. The
Excel download (D437) never shipped with release 3 (X-D4-1's merge did not run) and ships in the release after release
4 (owner D544), under a client version bump of its own (EXCEL-SPEC D-X-20), so a page that offers it, left open across
a switch-back to release 4, is asked to reload rather than shown release 4's 400 sentence ("Choose a draft or an
approved PDF report."), with nothing made or counted. A stored Excel file stays listed and downloadable on release 4
and every earlier release (served as `application/octet-stream` under its `.xlsx` name); their customer scan fails such
a document's contract check, whose report formats do not list xlsx - by design, and named by document in the
switch-back's evidence - while their walk, which reads only its own upload, does not.

### 5.9 The operator console (`studio/operator.py`)

Server-rendered pages under `/ops/` for people holding an operator grant (from `grant_operator` only; no workspace role
confers it), on admin.quillmd.com after the second factor (release 1; see the end of this section). Everyone else - signed out, any member, a revoked operator - gets exactly an unknown URL's 404 before the
method, body, CSRF token or any record is read. The console has a second address, admin.quillmd.com (owner direction
2026-11-23, D396; `studio/hosts.py`, `cptstudio/urls_admin.py`): that host's urlconf holds the console's own routes
(taken from the full urlconf, so the two cannot drift), an operator-only sign-in (any other account gets the same
sentence as a wrong password, no session, and a failed attempt on the shared throttle), and `/` and `/ops` redirects -
no doctor app and no API. There any signed-out request to a console route goes to the sign-in (a GET or HEAD back to
the page, a form sent after the session ended to the console's front page, its body never read); every signed-in request
meets the same gate, so the host is a convenience and never the security boundary. The admin host trusts only its own
origin for an unsafe request (`studio.hosts.foreign_origin`, ahead of every view): Django's global CSRF_TRUSTED_ORIGINS,
which names cpt.quillmd.com, never applies there. The host is the Host header as Django reads it (no X-Forwarded-Host),
port and trailing dot set aside. Pages: every encounter across workspaces (state, rounds, latest cost),
and one encounter's rounds, runs (models, served by a fallback, tokens, cost, latency, state), the reader's and checker's
whole answers, codes and decisions by line, the reviews tied to no line, the question ids that name no question and
those both answers defined (read from the two stored answers, so every stored round shows them), answers, audit events
and the original with its sha256. Acts (POST, CSRF):
reconcile an unknown run (a note of at least 12 characters), retry a failed round (not offered while a send of it awaits
that reconcile), release the standing holds. Views are audited.

The console's controls (owner direction 2026-11-22, DECISIONS D395; `studio/console.py`), behind the same gate and in
the console's design (the design tokens of 2026-11-22; Manrope and IBM Plex Mono served from `static/studio/fonts/`,
byte-identical copies of the report's vendored fonts):
- People (`/ops/people`): every membership with its role, access and last sign-in; the operators (read-only); acts to add
  a person to one workspace (one login, one workspace), reset a password, change a membership's role and turn the
  account's access off or on (`is_active`: sign-in refused, open sessions end). A new or reset password is generated
  (`secrets`, the site's password validators), stored as its hash and shown once in the POST's own answer - never in a
  URL, a redirect, a log or an audit row. No act changes an operator's account or records or ends a grant; nothing is
  deleted.
- Workspaces (`/ops/workspaces`): each with its specialty, people and documents; a new one for an existing category,
  its name stored exactly as typed in Latin letters (the Western European ones: Latin-1's, with Œ, Š, Ž, Ÿ and Welsh Ŵ,
  Ŷ), digits, single spaces and a few marks, and compared with case, accents, modifier letters and punctuation aside
  (`console.name_reading`): it may read alike no other workspace and no other specialty. Names in other scripts are refused (provisioning can still make such a workspace), and
  letters a font draws alike (I, l and 1; O and 0) are compared as written. A workspace's page lists its people with
  the same acts, and sets its time zone (DA-27; `studio/zones.py`, `operator.workspace_time_zone`), which may be chosen
  as the workspace is made and which an owner of the practice sets on the Team page too (`practice.time_zone`).
- Spending (`/ops/spending`): sent coding runs priced by `jobs.run_cost` (the console's own figures) by UTC day,
  workspace and document; an unpriced run is counted apart with its reserved worst case, never as zero.
- Activity (`/ops/activity`): every audit event in plain words, newest first, filtered by workspace and kind; every
  sign-in attempt under Sign-ins. The bulk upload's under Upload many (REFUTE-14's R14-MERGE-1: shown by their raw
  names): each file of a batch sent - written as it arrives, before it is read, stored or refused alike, the record the
  hold's release reads - its Stop, a date to be read, settled, needed from a person and read again, a file left out; and
  the reads of a file's date - their token counts, sends and ends, the coding path's own provider rows told apart by their
  purpose - under Date reads, in words of their own, never among the coding reviews (REFUTE-15's R15-PAGEMERGE-3).
Every act is audited in the workspace it concerns (`operator.member_added`, `operator.role_changed`,
`operator.password_reset`, `operator.access_off`, `operator.access_on`, `operator.workspace_created`); those rows name
no encounter, so the customer's activity never shows them.

**Release 1 (RELEASE-1-SPEC B3, C1-C3, C4 item 4, B1 step 8).**
- *The gate* (`operator.may_use_console`): the console answers only on admin.quillmd.com, to a session that passed the
  second factor at the admin door (`second_factor.satisfied`), of a person's account holding a grant. On
  cpt.quillmd.com every console route answers an unknown URL's 404 to everyone, a valid admin-door session included; a
  password-only session, a session from the cpt door or one from before release 1 gets the same 404 on the admin host.
- *Operators are people* (C3): `is_operator` refuses an automated account whatever grant row it has; `grant_operator`
  refuses one and requires `--authorization-ref`, `--review-by` (at most 12 months away) and `--by` (a person, never a
  role); `revoke_operator` requires `--by`, and a revocation ends every session of the account. An account whose access
  was ever revoked is granted again only with `--regrant` (`operator.grant(regrant=True)`); the installer passes it only
  when its committed declaration names the regrant, and the `operator.granted` event of a regrant says `regrant: true`.
  Each grant and revocation writes a `SecurityEvent` (`operator.granted`, `operator.revoked`). The Operators card shows
  each grant's approval and review date and flags the overdue ones. `provision` refuses an operator's account in every
  role (owner, agent, reviewer) before it writes anything. An operator's account is one named in the installer's
  `OPERATOR_ACCOUNTS_SPEC` (`operator.INSTALLER_OPERATOR_USERNAMES`; a test holds the two equal) or one holding a grant.
  So provisioning never makes an operator a member or sets an operator's password.
- *Every read is recorded first* (C1, `studio.read_audit`): the front page (`ops.list`), a document's page
  (`ops.detail`, every view), the opening of its content (`ops.content_open`), its original (`ops.original`), a
  practice's page (`ops.workspace`), spending (`ops.spending`), the activity (`ops.activity`) and the reads page
  (`ops.reads`) write their access record before the page or file is built; a read that cannot be recorded answers 503
  and nothing else. A refused act answers 303 back to its page with an error code, so no page with data is served
  unrecorded. `/ops/activity/reads` lists every recorded read - members' and operators', served and refused - by
  account, practice, kind and day.
- *Less by default* (C2): no list shows a title or a file name (a document is its short reference, the first 8
  characters of its id); a document's page opens on its metadata (state, times, failure kinds, run ids, costs, sizes,
  decision counts, holds; the tab says "Encounter <reference>"). "Open the content" asks for one of four reasons and a
  reference with a digit (a ticket or request number, never patient details) and opens that one document for
  `CONTENT_GRANT_SECONDS` in that session only; without it the original answers 403. The original downloads as
  `encounter-<reference>.<extension>`; a Word document's is its converted PDF, the Word file only with `format=original`
  (C6). Retry, reconcile and the holds work from the metadata.
- *Access acts*, Clear sign-in delay included, ask "Requested by" (the practice's contact or a ticket reference;
  stored on the act's audit row) and the
  key again within `SECOND_FACTOR_STEP_UP_SECONDS` (B2 step 5). The access switch is the membership's - this practice
  only - by default; "Turn off everywhere" (the account) stays apart. Add-person and reset set
  `password_change_required_at` (B4). Clear sign-in delay (`ops/people/<id>/unlock`) calls Lane 2's
  `throttle.clear_failures(username)` and writes `signin.delay_cleared`; sign-in rows are never deleted. The Sign-ins
  page names each attempt's door and outcome, states the rule (a slowdown, never a lock) and shows, for each account on
  it, the attempts the slowdown refused in the last hour (`throttle.refused_in(username)`).
- *Disposal* (D1, Lane 4): a destroyed document's tombstone is in no list and its routes answer 404; a closed practice
  drops out of the front page and the add form, and the Workspaces page lists it apart.

### 5.10 Display hygiene

Text the coding review wrote (reasons, questions, notes, and the evidence quotes its answer gave for a line the API
cited nothing for) is escaped and shown as written; a server-side filter (`customer.shown`) replaces vendor and model
names - the shared denylist's name rules, `ops/verification/customer-denylist.json` - with "the system" and changes
nothing else. Codes, modifiers, statuses and the document's own cited passages are never touched. A platform
operator's act reads as "CPT Studio" in the customer's activity. Release 4.7's repair (DQLE-2, the lead's D1154): a text
holding a character a reader sees as nothing (`customer.invisible`: the invisible characters `GAP` lists - the
default-ignorable code points, the interlinear annotation marks, the object replacement character and the control
characters a browser draws as nothing, all but the tab, the line feed, the form feed and the carriage return -, every
other format character, and the default-ignorable code points Unicode has not assigned, U+2065, U+FFF0-U+FFF8 and the
free ones among U+E0000-U+E0FFF) is read for names twice, as written and as a reader sees it, so a name such a
character splits ("Cla", a zero-width space, "ude") is replaced on the page, in the API and in record.json, as the
PDF's printing always replaced it; white space, a dash or the blank Braille cell is a gap a reader sees, never read
past. A name the text as written already held is replaced exactly as before, and a text with no such character is
read as before, byte for byte.

The document's own words (release 4.7; the owner's rule of 2026-12-19, "ok i jsut dont want customer or ppl knmwo
whatagent we are use", the lead's D1148): the filter is for what CPT Studio and the coding review write, never for the
document, so a quote CPT Studio has verified to be the document's own text, verbatim, is shown as stored on every
surface - the page and the API, record.json, and the physician PDF, whose second pass (`physician_report.said`) never
reads it. Verified means a line's citations (the passages the API located in the file, its `cited_text`, which no model
writes - shown exactly since release 1), or one of the coding review's own quotes that lies inside a passage the API
cited from the document in the same round (`customer.verbatim`): character for character - case, white space and
invisible characters included -, as whole words (its first or last letter, digit or combining mark never runs on into
the passage's, read past every character a reader sees as nothing - `customer.invisible`, since release 4.7's repair of
DQLE-1: "Astra", U+2065 and "Zeneca" is one word), on its own page (a text document's passages have none). Any
other quote - reworded, re-spaced, a piece of a word, of another page, or written from nothing ("Reviewed by Claude")
- passes the filter as before, and so does every reason, question, note, label, error and other text a model or CPT
Studio writes. A quote verbatim is words the customer's own document holds, so it names nothing the document does not.
Nothing else verifies a quote: not the second reading of a page image (`studio.quotecheck`, a model's reading, never a
match with the file), nor the page check's facts, which hold no word - so a quote from a page the API could cite
nothing of (a scan, drawn text) stays filtered, and a line holding such a rewritten quote keeps no reading
(R47B-CLIN-1). The line's citation status, its notes and its PDF label are unchanged ("Quoted by the coding review, not
matched to the file word for word" stays on every quote of an uncited line). A PDF stored before the rule that printed
such a quote through the filter is made again once (`customer.quote_mark`'s `VERBATIM_MARK`) - since release 4.7's
repair (R47DQ-CLIN-1) only for a quote the filter would change, the only one whose printed words differ, so a PDF of a
round whose verbatim quotes the filter leaves as they are ("the cortical margin") stays current. Which quotes are shown
as stored is decided once, by the page (`customer.quote_verbatim`, in the loop that shows them), and carried by the
export's snapshot to the PDF, which prints each quote by that decision and never makes it again (R47DQ-CLIN-3): one form
of each quote on the page, in the API, in record.json and in the PDF. Display only: the quote check chooses its lines
by their quotes' pages, and every request is built from the stored quotes.

Release 3.1 (R4-7): the AMA's line - "CPT® is a registered trademark of the American Medical Association. ..." - is one
constant, `studio/ama.py` `AMA_LINE`, printed by every surface that shows CPT® codes and copied by none: the customer
page's footer under every view and the operator console's frame (the template tag `studio/templatetags/ama_line.py`),
every page of both PDF reports under the running footer (`studio/physician_pdf.py`), record.json's "notice" and a
NOTICE.txt in the record bundle, and the practice export's manifest, record.json files and NOTICE.txt files
(`studio/record_bundle.py`). Where "CPT" names the code set those surfaces write "CPT®"; "CPT Studio" is the product's
name and carries no mark. A report stored before release 3.1 is served as stored, without the line, and is never current
again: the state a report carries names the line it was drawn with (`customer.report_state`), so the next request for
it makes it again with the line - and so does every report once the line's words change (its refutation, complete-0
and -1). The review dialog, which covers the footer while it shows a code, prints the line under its buttons
(complete-5); the record bundle's cap judges the bundle without the line, so the line costs no document its bundle
(regress-0); and the walk holds the deployed site to the line as `studio/ama.py` writes it, through the reader the dev
preview shares, `ops/ama_line.cjs` (regress-2).

### 5.11 Legacy records

The earlier pipeline's tables (contexts, routing runs, event inventories, assessments, proposals, clarifications,
decisions, member answers, report artifacts, provider holds, exchanges and tool calls) stay with their model classes,
marked in `models.py` as read by nothing in the coding path, so old rows survive and an older revision can still be
switched back to. Nothing writes them.

### 5.12 Word files (`studio/fable/docx_package.py`, `studio/converter_server.py`)

A Word file becomes the PDF that is coded and shown in one way only, `docx_package.convert_in_child`: a bounded child
(`studio.bounded.run_bounded`: `CONVERT_SECONDS`, 70 s - 10 for the package checks, 55 for LibreOffice, 5 of margin -
and `CONVERT_MEMORY_BYTES`, 2 GiB of address-space growth) runs `safe_package`, which checks the package and edits it,
then LibreOffice (`soffice_convert`: a throwaway home, profile and work folder, an environment built from nothing, its
process group killed whatever happens; where it ends by itself without a PDF it is started once more, everything new but
the file and within the same 55 s, for now and then it aborts on a file that it converts the next time). In production
the converter service runs it (section 3); the worker allows it
`converter_wait_seconds()` in all (300 s with four threads), and reads busy, an unreachable socket or a timeout as
BUSY (a member may retry) and a refusal, a failure or an answer in another form as CONVERT
(`studio/fable/document.py` `convert_docx`). Release 1's checks run first, with their reasons and the general sentence
("The Word file could not be opened."), among them: not a zip, a part encrypted or named twice, more than 10,000 parts,
a part past 32 MiB or the parts past 64 MiB once inflated, an OpenDocument package, no content types or package
relationships, a main part that is not a Word document's. Every External relationship is dropped, with the parts only it named, and the
instructions of fields LibreOffice could act on (INCLUDETEXT, INCLUDEPICTURE, INCLUDE, LINK, DDE, DDEAUTO, IMPORT,
DATABASE, and any field whose type its own text does not spell) and embedded content are removed by byte ranges,
keeping what the reader sees; a part with nothing to remove passes through byte for byte. The converter's log holds
sizes, durations and fixed words only.

Release 2 (RELEASE-2-SPEC Group F, R2-28 to R2-31; owner directions D421 and D422): the Word handling never takes
content out of a file while leaving nothing of it in the PDF. Where it would, the file is refused (`ContentNotShown`,
counting `documents`, `objects`, `controls` and `fields`), nothing of it is rebuilt or converted, and nothing is sent
(`docx_package._package`).
- *The canonical package gate* (D-R2-46; `_require_canonical_zip`, `_require_canonical_structure`): once release 1's
  checks pass, and before any part is edited, the package must be in the one form a Word package takes, where this
  module, LibreOffice and the doctor's Word read every structural reference alike: one zip archive from its first byte
  (a local header) to its last (its end record, with no comment), its parts stored or deflated, each local header
  agreeing with its directory record; entry names of `/`-separated segments of `[A-Za-z0-9._-]`, none `.` or `..`, or
  `[Content_Types].xml`; every relationships part named for a part present, an unprefixed `Relationships` holding only
  `Relationship` rows of exactly `Id`, `Type`, `Target` and at most `TargetMode` (`Internal` or `External`), each `Id`
  once in its part, a relationship a part has one of (its styles, footnotes, comments...) once, each Internal target
  naming a part present by its exact name; content types of `Default` and `Override` rows only, the main part with an
  `Override` of its own; and a preview in a `w:object` or `w:pict` naming one picture id at most. Any other form is
  refused whatever the file holds (`PackageNotCanonical`, told as an inserted document, counts `{"documents": 1}`); the
  converter's log names the form broken, in fixed words, never a part. So is a package with a zip entry that a Unicode
  Path field names otherwise than its stored name (D-R2-43, `_renamed_by_unicode_path`). A known limit: a file in any
  other form - a main part typed only by a `Default`, relationships parts copied without their parts (pandoc's
  `--reference-doc`, as the module records), an archive comment - is refused with the save-as-PDF sentence, never coded.
- *An inserted document is refused* (R2-28; `_PartReader`, `_relationship_ids`): a `w:altChunk` whose relationship
  names a part present and not empty, in any format, story or namespace form; one whose relationship is External, which
  the doctor's own Word could pull in; and every `w:subDoc`. An `altChunk` that holds nothing - no `r:id`, an `r:id`
  naming no relationship, or an empty part - is removed as release 1 removes it (counted as `chunks`); one whose
  relationship names a missing part is refused by the gate.
- *An object or a control keeps a picture in its place, or the file is refused* (R2-29; `_PartReader._end_object`,
  `_is_picture`): a preview counts only when its relationship names, as LibreOffice opens a picture, a part that is sent
  and whose bytes begin as a picture LibreOffice decodes (EMF, WMF, PNG, JPEG, GIF, TIFF, BMP, PDF, and EMZ or WMZ by
  what they inflate to; PICT and SVG stay refused). A `w:object` is refused when its pictures are fewer than its
  pointers, when it holds anything but VML, a drawing, pointers, a control or a movie, when it has both a drawing and a
  VML shape, or when it points at something with no drawing and not exactly one VML shape; a `w:pict` when its pictures
  are fewer than the pointers and controls it holds; a pointer or a control in neither. A known limit: only a preview
  part's first bytes are read, so a part that begins as a picture counts as one whatever follows.
- *A removed field inside another field's result keeps its words* (R2-30; `_PartReader._shell_field`,
  `_shell_simple_field`, `_Field.loses_its_result`): a removed field that lies in the result of a field that stays, and
  in no field's instruction, stays a field whose instruction is ` QUOTE `, a type LibreOffice shows by its stored
  result (an INCLUDEPICTURE whose stored result shows no text, symbol or mark is unwrapped as in release 1). The rule's
  fallback refuses the file (counted as `fields`) when a removed field other than INCLUDEPICTURE stood in the
  instruction of a kept field whose type is not HYPERLINK, TOC, QUOTE or STYLEREF and whose stored result shows
  something outside the fields in it - text, a symbol, a note's reference, a non-breaking hyphen, a picture, a drawing
  or an object - which LibreOffice 7.4 drops.
- *Everything else is release 1's package*: a file that needs no refusal and no QUOTE gives exactly the package release
  1 gave, but for one deviation in a part that is edited - a relationship id a kept attribute writes with a character
  reference keeps its relationship and its part, which release 1 dropped (`_still_named`).
- *The refusal's sentence and record* (R2-31; `ContentNotShown.code`, `studio/fable/document.py`
  `REFUSED_PACKAGE_TEXT` and `DocumentError.recorded`, `studio/jobs.py` `_code` and `_fail`): the code is
  `inserted_document` when an inserted document or a field is counted (the gate's refusals included), else
  `inserted_object`, and the member reads "This Word file has another document inserted in it, which cannot be read
  here. Open it in Word, save it as a PDF and upload the PDF." or "This Word file has an embedded object that cannot be
  shown here. Open it in Word, save it as a PDF and upload the PDF."; every other refusal keeps "The Word file could not
  be opened.". The round fails `convert` with that sentence before any send - no `ProviderRun`, nothing counted - and
  its `coding.round_failed` event adds the code and the four counts (`refused`, `inserted`), never a word of the file;
  the worker's log line names the code alone, a fixed word the installer's kept log keeps. A retry is still offered and
  meets the same refusal.
- *One bound on every count* (`docx_package.MAX_REFUSAL_COUNT`, 1,000,000): `ContentNotShown` carries each count at
  most at that bound. The converter adds `reason` and `counts` to a refusal only when it has a code
  (`converter_server._error`), and the worker believes them only in exactly that form - a code of `REFUSAL_CODES`,
  counts holding exactly the four kinds, each an integer, not a boolean, of 0 to `converter_server.MAX_COUNT` (which is
  that bound), not all 0, and the code agreeing with them (`converter_server._refusal`); anything else, a release-1
  converter's answer included, reads as the general refusal. So the converter's answer, the worker's own check (below)
  and a conversion in the worker give one file one sentence and one record.
- *A stored conversion is reused only for a clean original* (C8, R2-28 step 7; `studio/jobs.py` `_stored_conversion`,
  `studio/fable/document.py` `needs_fresh_conversion`, `docx_package.check_in_child`): a later round of a revision (an
  answers round, a retry) read back the PDF an earlier round stored, unchecked. The worker now first runs this
  release's package check on the stored original, in a bounded child under a conversion's limits, converting nothing
  and asking no converter. A file the check refuses ends the round as a fresh conversion of it would - the same
  sentence and record, nothing sent - a resumed round included. A file whose package this release changes (R2-30's
  QUOTE applies, or a relationship id release 1 dropped is kept) converts afresh at a later round; a round that
  recorded the stored conversion as its own view (resumed or requeued) reads it back, so its reads, its view and its
  quote pages stay on one PDF. Where the check cannot decide - it runs out of time, fails, or refuses the file for
  another reason once it opened as a zip - the converter decides, a round's own view included (an acceptance is
  remembered for that round in the worker process). A clean original's stored conversion is reused byte for byte, with
  no converter call, and so is one whose original is no zip at all (every release refused such a file, so none was
  stored). When a fresh conversion cannot be stored and an earlier round's view exists, the round fails before
  anything is sent (`_keep_view`: `storage`, or `document` past the store's 15 MiB limit), since the viewer would show
  that other conversion beside this round's codes. A release-1 worker (before the install's switch, or after a
  switch-back) reuses a stored conversion unchecked.
- *What the doctor is shown* (`studio/customer.py` `shown_view`, `view_conversion_of`): once a round ends failed on the
  Word file itself - `convert`, or `document` with no view of its own - the page shows no converted view of the
  document and its PDF download answers 409 (the Word file itself stays downloadable, with `format=original`), until a
  later round stores a view of its own; the operator console keeps serving the record's converted PDF
  (`download_content(recorded=True)`). A Word document's view names the stored conversion it serves
  (`document.view_conversion`, and `X-CPT-View-Conversion` on the view's answers): the page redraws its viewer when a
  later round converts the file again, keeps it - zoom and place included - when a round reads the same file back,
  draws held bytes only as the conversion its detail names, and keeps no copy of a document whose detail names no PDF
  view (`app.js` `dropRefused`).

### 5.12a The common upload formats (release 4.6, R46-F: `studio/fable/formats.py`, `conversion.py`, `pictures.py`)

The owner's D1075 ("i want custoemr able to uplado atleast the famous formats"). Beside a PDF, a Word package and plain
text, an upload may be an old Word file (`.doc`), an RTF or an OpenDocument text file (`.odt`), or a photo or scan
(`.jpg`/`.jpeg`, `.png`, `.heic`/`.heif`, `.tif`/`.tiff`, `.webp`). `formats.agrees` is the one test of a file's own
bytes against its suffix, in the web's upload check and again in the converter's child: a magic number, and for `.doc`
an OLE2 file whose root storage holds a WordDocument stream (its directory walked through the allocation table, each
sector and entry once), for `.odt` a zip whose first entry is the stored OpenDocument text type, for `.heic`/`.heif` an
HEVC-coded HEIF brand. A disagreement is refused with a plain sentence, never guessed.

Each is made into the PDF the coding review reads exactly where and as a Word file is (`document.convert_upload`): by
the converter service, the request naming the file's `format` (a request that names none is a Word package, so an
earlier worker and this converter meet across the switch); in-process only in tests and local runs; under the Word
conversion's limits (`CONVERT_SECONDS`, `CONVERT_MEMORY_BYTES`, `MAX_PDF_BYTES`), so the converter's stop timeout and
the worker's wait hold unchanged. `conversion.convert_in_child` runs LibreOffice on the three text formats
(`docx_package.soffice_file`: the same throwaway home, profile and environment, told the format's import filter, so it
opens the file as that format or fails) - KNOWN LIMIT: a Word package's `safe_package` (E1's limits, E2's removals,
release 2's refusals) reads OOXML and has no counterpart for these, so such a file reaches LibreOffice as uploaded,
bounded by the profile's link block, the bounded child and the sealed converter. `pictures.pdf_of` makes a picture
into PDF pages: its bytes held to the upload's 15 MiB (`MAX_BYTES`), then opened for its header only, by its own
format's decoder only, every page's size checked before it is decoded (`MAX_PIXELS` 50 million a page,
`MAX_TOTAL_PIXELS`, `MAX_PAGES` 200 - the page check's own - with Pillow's decompression-bomb guard set to the same and
its warning an error: a bomb is refused, never decoded); upright by its
EXIF orientation (each TIFF page its own); a TIFF's every page in order; a page in its file's true shape where the file
gives two different dots-an-inch figures across and down (`resolution`, `pixel_aspect`: Pillow's `info['dpi']`, a TIFF
page's own tags; a fax's standard mode, 204 x 98) - its pixels never resampled, its PDF page that shape and its picture
drawn into it, so the page check's lower dpi figure is the coarser axis's; every shape rule here reads that shape, a
turn upright that trades width and height trades the figures, and equal, near (1%), missing, unitless or implausible
(over 4 times apart) figures are square pixels, a picture that is not cut byte for byte as before (repair round 2, the
re-attack's R46C-2; a cut one's pages are this release's cut, the re-attack's R46D-ID-1) - KNOWN LIMIT: the page check
reads a picture's resolution at its drawn size, so a standard-mode fax page longer than about 16.8 inches is not
warned low-resolution (R46D-CP-2); a
page more than `MAX_RATIO` (3) times as tall as wide - a long screenshot - cut, top to bottom, into pages at least as
tall as wide (but a strip under 1.5 rows across, which may take pages of one row: over a row across wider than tall,
under half a row across more than `CUT_RATIO` times as tall as wide - the re-attack's R46E-WORDS-1) and at most
`CUT_RATIO` (2) times as tall, no more of them than `MAX_PAGES` leaves with the pages before and the fewest a TIFF's
later frames need (`_ahead`: each frame's size, figures and turn read before any frame is cut, no pixel decoded; refused
before any is cut when even the fewest would pass it - repair round 4, the re-attack's R46E-BUDGET-1, the lead's D1106;
it stops at the first frame refused before its pixels are read, for its size or shape or for a colour mode `flattened`
refuses, read from its header - `_flattens`, `flattened`'s own first check: repair round 5, the re-attack's
R46F-WORDS-2, the lead's D1110 - so that frame is refused at its turn, as round 2 refused it; KNOWN LIMIT: a frame that
fails only once its pixels are decoded is counted, so where the frames' fewest pages pass `MAX_PAGES` such a file is
refused as too many pages where round 2 refused it as unreadable):
of every such cutting, one whose least even cut is as even as any allows - a cut as even as the row its page ends with,
by that row's spread (`spreads`: how unevenly its greys spread; a row of one grey, a gap between lines on any plain
background, spreads none) - then the fewest pages that allows, then, where that cut spreads any, the least sum of the
cuts' spreads (the re-attack's R46E-CROSS-1), each cut at the most even row that keeps all three, nearest its aim on a
tie (`pieces`, `_cuts`: a row read only where it can decide the cut - only the rows a page can end at in some cutting
within the pages left, `_ends`, first only whether each is of one grey, `one_grey`, the others' spreads only where no
cutting ends every page but the last at one; one pass for the least worst - of the cuttings into the fewest pages where
the pages left are no more, else of a cutting of any count, `_least_worst` - and only where the latter's fewest pages
pass the pages left a pass a spare page or a halving search over the distinct spreads above it, `_fewest`; one more pass
for the sum, `_fewest_sum` - repair round 4, the re-attack's R46E-TIME-1, the lead's D1106; and within a file's budget,
`SPREAD_BUDGET` (`MAX_PIXELS`) pixels whose spread is read, each frame's rows read times its width (`_Record.left`,
spent frame by frame): a frame whose pixels to read would pass what is left is cut by round 2's rule, none read - the
fewest pages, each cut at the most even row of a window around its aim (`_fewest_cuts`, 2fd19efe's code) - and every
frame takes the one-grey test first, not counted; a picture has fewer rows a page can end at than rows, so every
picture within `MAX_PIXELS` keeps the exact rule alone, however narrow - repair round 5, the re-attack's R46F-TIME-1,
the lead's D1110: round 4 read every frame's, and a scan of 39 tall frames round 2 made in 43 s ran out of its time;
counted in pixels by repair round 6, the re-attack's R46G-PHONE-1, the lead's D1115: round 5's 50,000 rows sent a
750-wide phone screenshot past them to round 2's rule, through its lines; KNOWN LIMITS: a scan's frame past the budget
can be cut through a line as round 2 cut it, and a picture with no row of one grey - on a gradient across, or with a
rule down its full height - takes longer than round 2 by a time that grows with its pixels read, up to `MAX_PIXELS`,
and a few pages more, to keep its lines whole (the re-attack's R46F-TIME-2, accepted; its bound, the re-attack's
R46G-WORDS-1 and R46H-WORDS-1, measured through the bounded child: up to about 2 s for a phone screenshot on a gradient
across at the narrowest widths, at most 2.4 s for a picture built to read slowest - KNOWN LIMIT, the re-attack's
R46H-COST-3: a very narrow, very tall strip, round 4's n5_spare17.png, about 2.9 s against round 2's 0.54 s);
repair round 3, the re-attack's R46D-CP-1, the lead's D1104 - round 2 kept the fewest pages, and where they left fewer
rows to spare than a line is tall its cut crossed a line) - KNOWN LIMIT (R46E-CROSS-1): a row of little ink, a line's
ascender tips or descender tails, can be more even than a photo's row, so where a photo forces the worst up a cut can
still cross a line where keeping every line whole takes a more uneven worst, more pages or a greater sum - in order, no
row dropped or repeated, every cut page at one scale and counted toward `MAX_PAGES` (the clinical lens's R46-LENS-2),
and one more than three times as wide
as tall - a panorama - refused (`TOO_WIDE`); transparency on white, palette, CMYK and the
like as RGB, 16-bit grey as 8-bit; at most `MAX_SIDE` 3,300 pixels on a page's longer side (300 an inch on 11 inches),
a smaller page kept at its pixels and mode, a two-tone one two-tone (`scaled`, 2fd19efe's: repair round 6, the
re-attack's R46G-SCALE-1 and R46G-SCALE-2, the lead's D1115 - round 5's one pixel scale for a cut picture redrew pages
below their own pixels), so a page whose pixels are not square is read by the page check lower across than down by its
pixel's aspect where each is wider than tall, as round 2 drew it (the re-attack's R46G-WORDS-2) - KNOWN LIMIT (the
re-attack's R46H-PIXELS-1): a cut page holds up to `CUT_RATIO` times its true width in rows, so on a two-tone picture an
exact-cut page can pass `MAX_SIDE` and be drawn scaled and grey, a rare shape, about a 3% scale;
each page one picture on a page whose longer side is 11 inches, two-tone pages losslessly, others as JPEG; the PDF
written object by object with no date, producer or EXIF, and each picture its pixels alone - no comment, text
chunk, XMP or colour profile of the upload (`encode` empties the page's metadata first; the security lens's
R46-SEC-2) - so the same picture always gives the same bytes; a PDF that would pass `MAX_PDF_BYTES` is refused as too
large once its pages' pictures pass it, before any more is encoded (`_pages`, in its one build). KNOWN LIMIT (the
re-attack's R46F-WORDS-1, the lead's D1126): a cut picture's more, shorter pages, each scaled down less, can make a PDF
larger than round 2's, so a dense, wide picture whose exact pages pass `MAX_PDF_BYTES` is refused as too large where
round 2 drew such pages smaller and converted it; repair round 6's byte fallback, which built such a file again by
round 2's cut, is removed (the lead's D1126): that second build could pass `CONVERT_SECONDS` where round 2 did not.
HEIC/HEIF
needs pillow-heif (requirements.txt); a file it cannot open is refused, never decoded otherwise. The original stays
stored exactly as uploaded - under a stored name with no suffix (`storage.STORED_SUFFIXES`: release 4.5's `.pdf`,
`.docx` and `.txt` alone, so a switch-back's release 4.5 reads, checks and disposes of it; what a file is comes from
its row, never its stored name - R46-SEC-1); the PDF is the round's view (`jobs._keep_view`, read back by later rounds:
`_stored_conversion`), its pages what the page check reads - a picture page as a scan, with its warnings. A
word-processing upload (`storage.WORD_TYPES`) downloads as a Word document does (C6); a photo or scan as itself. The
bulk upload stays PDF-only: its date is read from the PDF's text before coding.

### 5.13 The bulk upload (`studio/bulk.py`, `studio/dates.py`, `studio/bulk_api.py`, `static/studio/bulk.js`)

A member uploads many PDFs at once (the owner's request of 2026-12-02). Each file is an ordinary upload through
`intake.create_encounter` with the batch's id - every rule of the one-file upload, billing's admission and billable row
included - but made with no coding round, in `bulk.READING`, and a `date` job (`jobs.DATE`) in place of round 1's code
job: its date of service picks the code-set release, so it is read first. Agents decide it - three reads by Fable,
through the coder's own request (`fable.client.build_request`: its output limit, effort and fallbacks; the model is
`CPT_STUDIO_MODEL_DATE`'s) - and code keeps only small mechanical guards on their output (the owner's D566, D567 and
D568, after the second independent refutation found the text reads blind to what a person sees; no list of labels, words
or date forms reads, settles, holds or flags a date - the strict labelled reader of D555 is gone). The worker's date stage
(`bulk.stage_date`): read A (`dates.DATE_READER`) - the PDF with citations, asked for this encounter's date and the
note's words that state it; its guard (`dates.verify`): a real date from 2000 to tomorrow UTC, its quote really the
document's text (the PDF's own text, read by pypdf in a bounded child of the worker - with every move of the text
position compared with the last one at once, and a space of 200 thousandths in a font that gives none, both as pypdf 6
read, for pypdf 7 may join two pieces the page draws apart and make a date the note never states: release 5.2, R52-6 -
or a passage the API cited), never starting or ending inside a word or a number. Read B (`dates.DATE_VIEWER`) - the same PDF as a person sees it printed
(no citations: the API renders each page, so Form XObject headers and footers, rotated and scanned pages and filled form
fields are seen), asked for the date, the words beside it, which page and where on it, the event the date belongs to and
whether it is this encounter's; its guard (`dates.check_view`): a real date, its words in the document's text or the page
it names and where on it. Every guard and the window count from the upload's day, never the day the read runs (REFUTE-3's
R3-DATE-4). The date settles with no person when A and B give the same date, B names it this encounter's, and it is
plausible (two years before the upload to the day after it: a payer's timely filing) - source `agreed`. Else, when a read
gave a plausible date, the referee C (`dates.DATE_REFEREE`): the same PDF as B, told what each read said exactly - its
date, its words as one JSON string, what its guard found, and what B said of the date's event, true, false or that it
did not say (R3-DATE-1, R3-DATE-3, R3-DATE-7) - gives one date, its words and place, whether it is sure, and why; a sure,
plausible date that A or B gave settles - source `referee`. Else the document waits in `bulk.NEEDS_DATE` for a person's
one click (`POST /api/bulk/dates`, a person's, never an automated account's, the membership read again for each item):
the referee's pick (or the date both reads gave, both guards passed and B not naming it another event's) with its words,
the first date to pick - never filled in (the lead's D799) - A's and B's dates beside it with what B said of their event,
a typed date - how the date was chosen recorded with it, beside the person and the version of the read (`chosen`: the
lead's D809 (3)) - leaving the file out
(`bulk.LEFT_OUT`, not coded unless a person brings it back on its own page - `bulk.bring_back`, the lead's D820 Q2: it
waits for its date again, billing's hold restored) - or, for a document whose reads were not made or not answered (`bulk.READ_AGAIN`: a
busy provider, a hold, a refusal, a dead worker, a Stop), Read again (`bulk.read_again`: a fresh date job; a read
answered is read as it stands, one refused sent again at the person's request, never one of unknown outcome before an
operator's reconcile - the others made around it, the row saying so (`checking`), and after the reconcile it too:
REFUTE-4's DATE4-2). A hold standing when a date is read sends the document to the person, and once no hold stands
`studio.maintenance`'s tick reads it again by itself (`bulk.read_held_again`: REFUTE-3's R3-DATE-2), the reads the hold
refused sent again - the operator's release is the act that asks for them (REFUTE-4's DATE4-1) - a tick serving the held
files the oldest first in turns, the practice least recently served and then its uploader, one batch of theirs a turn,
taking `bulk.HELD_LOOKS` looks and ending at a hold standing again (REFUTE-15's R15S-1: 30.8 s a tick at 10,001 held
files reading nothing, 110 s once a hold stood again; REFUTE-16's R16S-2: newest first across practices, one practice's
oldest file waited behind another's 2,000 newer ones), every practice with held files served within ceil(P / 4) ticks;
a look reads which of an uploader's batches run from the work queued (`bulk._running_batches`) and whether they sent a
file lately from a bounded counter (`bulk.SENT_SCOPE`, `note_sent`), never their history (R16S-1). A file still read
for its date offers its Stop (Q3-S1), and so does one held for a paused reading (`bulk.held`: its page says the release
reads and codes it by itself - REFUTE-4's R4-MONEY-1); the batch's Stop stops every file of it still read, coded or
held (`bulk.stop_batch`, its files - the person's own alone - by `bulk._reachable`: R4-QUEUE-2, R6-ACCESS-1; a batch
with none is answered for the batch, its reason named, in its own sentence - recorded all the same, it takes no more
files - R5A-4, R6-READS-3, R7-READS-3), and records the Stop for the batch itself, before it reads the batch's files - an
audit row `bulk.batch_stopped` in each practice where the person may upload, under their memberships' locks and then the
batch's lock, in the order intake takes them (`bulk.record_stop`) - so intake refuses a file of it sent afterwards,
whether or not any file of it was stored before the Stop (`batch_stopped`: D621's ninth principle, D626 (C); REFUTE-6's
R6-MONEY-1, REFUTE-7's R7-READS-1). A file the Stop reaches where the person's role no longer stops it is refused naming
that practice (R7-MONEY-4). A held file of a closed practice is never read again, so a Stop has nothing of it to reach and
its page does not say it will be (R7-MONEY-5); a file whose reading the person stopped says so on its page (R7-READS-7).
Every Stop - the document's page, the batch's,
the API's - is one function, `bulk.stop_document`, deciding under the document's row lock from the row read under it,
with one set of sentences (D612's third principle; REFUTE-5's R5-READS-2 and R5-MONEY-2: a release's re-read landing
between an unlocked look and the lock was answered "nothing to stop" and then coded and charged); a test sweeps the
code so that `jobs.stop_encounter` has no other caller. The list names the person's batches a Stop still reaches,
in every practice where they may stop them (`bulk.going`), so the page rebuilds their Stop from the server (D612's
fourth principle; R5-MONEY-1, R6-MONEY-2), each told apart by its start, its files' count and their first names (D626
(C); R7-MONEY-2). The confirm acts
on each document in its own practice (R4-ACCESS-1). Each read is a `ProviderRun` of its purpose, under
`jobs._send`'s discipline with its own primitives (`bulk._send`: the Stop, a slot, a standing hold, the count's audit row
then the ceiling over its worst case, the run reserved before any network I/O, one send, its hold recorded), never sent
twice, counted on the console's Spending page and shown on the document's console page. Settling writes
`user_values.service_date` and `user_values.date_read` (where the date came from: the reads that agreed, with the words
that state it) and starts round 1 (trigger upload) inside
`billing.restart_guard`. A batch is bound to the practice it was started in and to the person who started it
(`api._batch_membership`, the role read first; and `intake._create` under the membership's row lock, the role read again
there, and under the batch's own lock, `bulk.lock_batch`, another person's file of it read again), every lookup of a
batch scoped to its practice; a file the batch already holds (the same bytes) answers as already uploaded; a file whose
bytes the practice already holds in a document not left out answers as such, naming it, unless the person chose to
upload it again anyway (`bulk.practice_duplicate`: REFUTE-3's MONEY-1); and batch files have their own limits - the
owner's D636: `BULK_FILES_PER_BATCH` a batch (20; 50 planned, one setting, which the page reads from `GET /api/bulk`), and
one batch at a time a person until it finishes, whatever its files carry: a new batch's first file is refused while a
batch of theirs in any practice has a date stage or a coding round queued or running (`bulk.running`, read before the
file and again in `intake._create` under the person's account lock, the first row of session_store's lock order, so
two tabs' first files at once start one batch) - beside D8's 30 in 10 minutes for single uploads. A batch's work - its date jobs and its documents' first rounds - waits in the
queue up to `bulk.BULK_QUEUE_DEADLINE` (a day), behind its practice's other work, its batches taken in turn (5.2); a
switch-back's close closes every such job whichever pair queued it when the next worker reads no dates (`ops/install.py`
`CLOSE_STAGES`: a worker that reads dates is of this design and claims them fairly - REFUTE-4's R4-QUEUE-1; an earlier
revision's oldest-first claim would put every later upload behind it, REFUTE-3's Q3-SB1). No migration: the states are `Encounter.state` values of a document with no round
(`state.refresh` keeps them), shown by `customer.stored_state`; the counts, filter and sort read them as `earlier`.
Billing (`billing._held_documents`) holds a billable document with no round, not destroyed and not left out, so a
batch's uploads are admitted against what the ones before hold. `studio.maintenance`'s tick moves a document left
reading with no date job to `NEEDS_DATE`. Review again of such a document is refused (`api.retry`). The page's view
draws through the registry (`bulk.js`; `app.js`'s registry api takes its FormData, and marks its timed refreshes as
polls), sends at most one file a second (nginx's upload zone), and keeps its batch - its id, practice and person, each
file's attempt key, state and insurance under a fingerprint, never a name - in the tab's session storage through a
sign-in, under one key a person (a batch of another practice kept for when it is the person's again). A read is applied
only when it is the newest one asked, and writes words only in places whose room was set when they were drawn; the
page uploads, shows each file's progress and offers Stop, nothing else (the lead's D630). A date the readings could not
settle is given on the document's own page: `GET /api/encounters/<id>` carries `date_read` for a batch's document
(`bulk.date_read_json`: where a settled date came from, or why it waits and what the readings offer; a single upload's
that its specialty check read, 5.3a, but not while a review of it runs: its line would come in above the running card
under a press; null for any other document), `bulk.js` draws its "Needs your date" card into the
review column through the registry's part, and the card's
acts are `POST /api/bulk/dates`'s confirm, leave out and read again - and, on a left-out document's own page, Bring it
back (the lead's D820 Q2) - one document an act. `GET /api/bulk` without a batch serves no document: how many of the
practice's wait for a person's date, and the person's batches going; the documents list's status filter takes
`needs_date` (Need your date) and `left_out` (Left out).

### 5.14 Dictation Studio (`dictation/`; ruling DA-1 to DA-21, D1304, D1335)

A doctor holds a button and speaks; the speech service writes the words; the doctor confirms them; agents write the note;
the doctor reviews, corrects and signs it; the signed text is coded as if it had been pasted (`dictation/handoff.py`).
Or the doctor records the whole visit, and the agents write the note from what was said there. Synthetic patients only,
until `dictation/owed.py` is empty.

- *The recording* (`static/dictation/dictation.js`'s `Recorder`, `dictation-worklet.js`; ruling DA-20): held to talk,
  by a mouse, a finger or the Space bar, in any current browser. The audio thread keeps what was said while the button
  was down and a moment around it, at 16 kHz from whatever rate the microphone gives, and the page sends it in pieces
  as it goes. The button opens with the first sound, not with the microphone alone, which may give none, or zeros, for a
  second: what is said before it is in no take. The take lasts until the last finger on the button lets go. A microphone
  that goes meanwhile (unplugged, muted, taken by a call), or another window in front of the page, ends the take where it
  was: what was said is kept, the page says so and asks for the microphone again. One that gives no sound in ten seconds,
  or zeros or nothing for three while the button is held, is said to be silent, and nothing at the end of such a take is
  called kept. All that is said of the microphone stands in a box of its own (`sayMic`), beside whatever else the page
  says. A recorder that stopped is never started over: the next goes on after what is stored, by this page's own count or
  the server's where that has more (`storedNow`), also after a Discard the server refused, and a recording with no
  microphone can still be finished. Finish waits for a piece on its way and does not go on without one that was refused;
  a piece refused after its screen was left is said on the screen the doctor is on by then. The sound of a recording
  played back is made in the press that asks for it, for Safari starts none later.
- *A visit recorded whole* (`Dictation.recorded_as`, `dictation/visit.py`; ruling DA-21): in place of dictating, the
  doctor may record the visit itself, everybody in the room, and the note is written from the talk. It is a dictation in
  everything this section says but what stands here. A dictation's requests are what they were, but for the correcting
  agent's, which is told now what the document names as not said (below). (Since DA-23 the writer, the second reader and the
  corrector of a dictation are told as well that a dose or a measurement said without its unit has the unit it always comes
  in at such a number, and since DA-24 the second reader, as a visit's, that a doubt is asked of the doctor also where the
  writer has named it as not said. Since DA-25 the three are told the day of the recording too, a visit's as well, which
  shows the year of a schedule's dates and what of it is still to come: where the doctor dates one step, the agents reckon
  those to come, wherever there can be no doubt about the day.) Before the
  first sound the doctor confirms that everybody was told and said yes (`agreed_at`, and which wording they were shown);
  without that nothing of a visit is sent or signed. No button is held: Start, Pause, Resume, Finish, for up to an hour
  (`VISIT_MAX_SECONDS`). The pieces are sent as it goes, and wait in the page's memory while there is no connection. They
  wait there past the end of the sign-in too: the page then shows one sentence and nothing of the visit, until the same
  doctor signs in again, for twelve hours at most; where it is somebody else, all of it is wiped. A visit lives in one
  tab: the one that records or still sends it holds a lock of the browser's, and every other tab says where it is and
  offers nothing for it. What stops the sound is said at once, and stands
  in the talk as a break, with its reason and its length, also before the first piece. A page that went while it
  recorded leaves a whole piece as the last one, and one that names no release, as the end of every take does: there
  the talk ends with a break whose length nobody knows.
  The sound stays in its pieces. The worker sends it to the speech service in parts, cut where it is quiet, each a run
  of its own: a part that was answered is not paid for again, and one that cannot be written down, or the rest of one
  whose answer ends too early, is a break as well. An answer gives its words twice, as a text and as a list with voices
  and times; where the two disagree, the one that holds more words is taken and the other laid beside it, and a word
  that the list lacks has no voice and no time.
  The service tells the voices of a part apart and numbers them; they are counted on from part to part, for no rule
  joins them. Who is speaking and what they mean, no code decides: the agents are given every line with its voice's
  number and every break, answer whose voice each is, and name what they could not tell (`agents/visit_words.py`).
  Nobody confirms the talk and nobody changes it, so nothing is written by hand from it either. The review shows, under
  each line of the note, what was said and by whom, and plays it; the whole talk is there to be read
  (`GET /api/dictations/<id>/words`, each reading recorded). An earlier send whose outcome is not known holds nothing
  back here: it counts at its worst case toward `VISIT_CEILING_USD`, and the doctor may try again. The talk goes where a
  dictation's words go, to its doctor and into the export of a practice that leaves, and is called there what it is
  (`conversation-by-machine.txt`). With real patients only dictating is offered until `owed.VISIT` is empty as well; a
  visit begun before takes no more sound then, and what it holds can be finished.
  *Every place that holds what was said on a visit:* its sound in the pieces (`AudioSegment` and their files, until 30
  days after the signature); the talk in `TranscriptVersion.text`, in the speech service's stored answers
  (`DictationRun.response_bytes`) and, whole, in the stored request of every agent's send (`DictationRun.request_body`:
  five for a note, two more for each change asked for); the names of the voices, what was heard for the header, findings
  and what was not said in the agents' answers (`NoteDraft.answer`, `response_bytes`) and in `NoteEdit.op`. Of all this
  the sound alone is sealed (5.1). No address gives out a stored request or answer. All of it but the sound stays as
  long as the note, and a Discard, the sweep of an unsigned one and a disposal take all of it (`dictation/sweeps.py`,
  `studio/disposal.py`). Beside it stand the copies at the two companies (`owed.VISIT`) and the server's backups.
- *The agents judge; the code carries.* Four steps, one job and one send each (`dictation/agents/steps.py`): HEAR which
  document this is (only when the doctor chose no type), WRITE it, CHECK every line against what was said, FIX what
  the check found, then CHECK once more. FIX answers the whole document anew, what it names as not said too, and is told
  both as they stand: no code carries a line or an entry over. Their instructions are `dictation/agents/instructions.py`, their models one
  table (`steps.AGENTS`). No code reads what was said: an answer is taken as a note only in its form
  (`dictation/agents/note.py`), and one of another form is asked for once more. The name of a kind that was heard may say
  more than the doctor did: "New patient visit" is a type, and a new and a returning patient are coded differently. So the
  other three are told under such a name that it is no source (`instructions.HEARD`, `HEARD_CHECK`; of a kind the doctor
  chose, nothing): what it says of the patient, the place or the service stands in the document only where the doctor
  said it, in whatever words, and is named as not said where they did not - but for the place's name, which the header
  has.
- *The library* (`dictation/library.py`, `dictation/notetypes/*.json`): for each of 49 specialties the ten documents
  doctors make most, with ten general documents and ten schedules every practice shares - each an outline of what it
  usually holds, its tables' columns included, which the writer leaves out where nothing was said. Any doctor may
  dictate any of them, and a document no type fits is written under the name it was heard as.
- *The review* (`dictation/compose.py`, `dictation/views_note.py`): a draft never changes. Every act of the doctor's
  and every check is an appended `NoteEdit`, replayed over the draft each time it is read. A finding names a line, a
  heading or the title and what its correction does (another text, a line gone, a line added, a line under another
  heading); one that does not fit its place offers none and changes nothing. A correction that puts a line in is
  offered only until the document changes. Which line belongs beside which is a reading, and four rules that did it in
  code each put a statement behind the wrong line, so after any change the finding stays open without its correction
  and the page offers to hand all that is open to the correcting agent, which reads the document as it stands. The
  doctor answers a finding by the correction, by an edit opened from it or by keeping the line; any other edit of that
  line leaves it open. What they decided is told to every later check, what they wrote in the box for a change too, also
  where the document stayed as it was, with the lines they had typed that such a change made an agent's, and a doubt only
  they can settle goes with each new draft until they answer it. An
  act, a signature and "write it again" each name the draft and the revision the page drew; Sign also names the sha256 of
  the text, and the server signs only that.
- *A step without an answer never loses the note*: a type not heard is the doctor's to choose, a check not made is theirs
  to make and leaves what was found before open, a correction not made leaves its findings open, a note asked for again
  stays the document until the new one is kept; only a note that was never written has failed. The page says why
  (`failure_kind`, until the doctor's next act), and offers a step the dictation's limit stopped no more. A dictation's
  send whose outcome is not known waits for an operator: until they settle it the page offers nothing that would send
  (`processing.waits`), and after it what it always does.
- *What they dictated the doctor can always write themself* (`views_note.by_hand`): the words they confirmed become the
  document, each sentence a line and nothing left out (`note.own_words`), and they change lines and put headings in
  above them. Its title is the name of the kind they chose; of one that was heard, only what sort of document it is
  ("Visit note"). Nothing is sent, so neither the dictation's limit nor a send whose outcome is not known keeps them
  from it.
- *A signature is the doctor's own act* (V1-D-11; `dictation/passkeys.py`): once real patients are allowed, every Sign
  asks for a passkey (WebAuthn) that checks the person: a fingerprint, a face or a PIN. Before that it asks from the day
  the doctor has set one up, and once that one was removed the next is set up first. The question is bound to the
  drawing on the screen, its draft, revision and text, and serves once, so what a passkey approved signs that text and
  no other; the signature keeps which passkey it was. The first is set up with the account's password, each next one
  with a passkey the account has (`dictation/views_passkeys.py`). Nobody removes one there: whoever holds a lost device
  could too. The operator removes a person's passkeys on the console, or resets the whole account on the server. They
  are WebAuthn keys of the doctors' own host (`settings.SIGNING_RP_ID`), kept beside the console's and checked by the
  same code (`studio/second_factor.py`): none opens the console, and none of the console's signs a document.
- *What prints under the practice's name* (`dictation/letterhead.py`): its address, phone and fax, on page 1 of a signed
  document's two files. An owner of the account sets them. A Save changes only what they typed, whatever another window set
  since, and answers with what is in force; each change is a new `PracticeDetails` row, the latest is in force, and a
  signature keeps which row it printed, so a document already signed stays as it is. The review draws them, and the
  sha256 a Sign names covers them: a letterhead that changed since is read before anything is signed. The signed text
  holds none of it.
- *A signed note is the practice's, everything before it the doctor's* (D452): the document a signed note became offers
  every member its signed PDF and Word file (`customer.signed_file`), recorded like any download and held by the
  exports. A signed document that no coded one holds - a letter, a schedule, a few others, a note whose coding waits -
  stands on a page of its own, `/signed/` (`dictation/practice.py`): for every member and outside Dictation's gate, so it
  opens while the practice's Dictation is off. Its text is there to be copied, as it was signed (`/signed/<id>/text`):
  asked for at the press and recorded like its files, never held by the page.
  The recording, the words and an unsigned document stay with the doctor
  who dictated. When a practice leaves (D448), its export holds each signed dictation, coded or not, with its files, its
  text, the words the doctor confirmed (of a visit, the talk) and the note as data (`dictation/export.py`); no
  recording, and of what is not signed only the count.
- *An addendum* (`Dictation.adds_to`; ruling DA-18): a signed document never changes. What its doctor finds wrong in it
  or adds to it is a dictation of its own that stands beside it, begun on the signed document's page and then heard,
  written, checked, read and signed as any other. The document it adds to is that doctor's own, signed, and no addendum
  itself (`compose.first_locked`, under its row's lock at the start and again at the signature). The header is that
  document's as it was signed (`compose.signed_fields`); the title, "Addendum: <its title>", and the line that names the
  document, its reference and its signing are the page's, and neither the doctor nor an agent changes any of them. No
  kind is heard. WRITE, CHECK and FIX read the signed document and its signed addenda before the dictation, without
  their headers, and one paragraph more in their instruction (`instructions.WRITE_ADDENDUM`, `CHECK_ADDENDUM`); every
  other document's requests are byte for byte what they were. An addendum is never coded by itself: the page of the
  coded document says when one was signed and that the codes are made without it (`customer.addenda`), at its head and in
  the review dialog. So does whatever leads the person who bills to that document or away from it: its row in every
  list, the Overview for seven days from their first sign-in after it was signed (`customer.addenda_since`,
  `added_to_since`: one read of the addenda, and the rows by the ids it gives), and each report
  made from then on (5.8). None of it changes a code or refuses an act: the practice decides. Of one the codes were made
  with, by the act below, none of that is said any more (`customer.addenda_left_out`). Dictation Studio and `/signed/`
  lead from either to the other, and the page of a signed document names to its doctor alone the addenda they have begun
  and not signed, as the form of a new one does. A disposal of the document takes every addendum to it, signed or not,
  under the locks of their rows, for one may be worked on still (`disposal.dictation_ids`, `destroy`); one that a release
  before addenda coded as a document of its own is disposed of first. A leaving practice's export holds each in its
  document's folder.
- *A note coded again with its addenda* (`handoff.code_with_addenda`, `POST /api/encounters/<id>/addenda`; ruling
  DA-18): a person who may start a coding presses for it, never the app. The document gets its next revision, a paste of
  the signed texts as they stand, the note's first and then the addenda's, oldest first, each held to its signature's
  sha256, and a round of the trigger `retry` that reads it, as every later round of the document does. No agent is told
  anything new, and the document is charged once. Each addendum taken in then has a `DictationLink` of its own, to the
  revision it first came in with: wherever codes are said to be made with an addendum or without it, that link says so.
- *What is deleted, and when it is not* (`dictation/sweeps.py`): the recording 30 days after signing, an unsigned
  dictation 30 days after its last change, what a doctor discards at once, whatever step of it is under way: a send that
  is out, or just going out, goes on without it, its answer is not kept, and nothing more is sent. Only the bare record of
  its sends stays, until the last has ended and no hold stands on it (`sweeps.keep_runs`). A practice under a legal hold
  (`studio/legal_hold.py`, set and released only by a ruled act of the installer) loses nothing: not here, not a file no
  row names, not by a disposal or by its replay after a restore, not the speech vendor's copy; its doctors read that
  their records are kept, and no Discard is offered. Whatever deletes takes one lock first, shared with every other
  deletion, and the act that sets a hold takes it alone: a hold is answered once the deletions under way have ended, and
  the next one reads it. Only a request already sent for the vendor's copy is not called back.
- *Deleted, and gone* (`dictation/recording_key.py`): a recording is sealed (5.1) with a key of its own, kept wrapped by
  its practice's. The key goes in the transaction that deletes the
  recording, so what is left of the file on the disk opens no more (where the key's own bytes last longer:
  ops/INSTALL.md, Known limits). A signed document's files stay sealed with the practice's key.
- *What it costs* is on the operator's Spending page, apart from coding's figures (`console.dictation_spending`): the
  speech and the agents over the range, one dictation, one visit, and each practice since the start. A dictation
  discarded, or deleted unsigned at its window, still counts: the audit row that its deletion leaves keeps what each send
  cost, or, where that record stayed, the row written when it goes (`sweeps.sent_records`). One that a disposal destroys
  counts no more, as its coding does not.

## 6. Security

Session authentication with Argon2 password hashes and a sign-in throttle (release 1, B1: it slows a username down
instead of locking it out; Lane 2's `studio/throttle.py`); CSRF on every POST; every read of PHI recorded before it is
served, and nothing served when it cannot be (release 1, C1: `studio/read_audit.py`, the `AccessRecord` table); `Cache-Control: no-store` on everything but static files; a Content-Security-Policy with
`script-src 'self'` and no inline script (the page shell adds `frame-src 'self'` for the text viewer and for the
browser's own PDF viewer, framed where the page cannot draw a PDF itself, and only the in-page view of an original may
be framed, by CPT Studio's own pages); `X-Frame-Options: DENY` elsewhere. The PDF library the review page draws a PDF
with (the legacy build of pdfjs-dist 6.5.438, which bundles core-js 3.51.0 for the built-ins older browsers lack; the
files `studio/static/studio/lib/pdfjs-6.5.438/MANIFEST.json` lists with their npm path and sha256 and the npm integrity
of both tarballs, the licences beside them; nothing from a CDN) loads as same-origin modules and a same-origin module
worker under `script-src 'self'` (`worker-src` falls back to it), served as JavaScript by WhiteNoise under `nosniff`; the
viewer starts that worker itself and hands it to the library, so the library never parses a document on the page's own
thread (DECISIONS D368, round 5). Since release 2 one worker is made ready ahead, holding no document, and the next
document opened takes it as its own (R2-10; `app.js` `startStandby`, `takeWorker`): each document still has its own
worker, ended with its viewer, and none is made ahead on Save-Data or after two failures. It runs with no eval and no
WebAssembly - the policy has neither `'unsafe-eval'` nor `'wasm-unsafe-eval'`; core-js's one `Function("return this")`
lookup is never reached in a browser and would be refused - with no document scripting, no XFA and no layer of links or
form fields, is given only the bytes the viewer downloaded itself from the same-origin view address (or, on a re-open
the server answered 304, a copy of them the page kept: below), and puts a PDF's text in the page as text only (its
text layer). A browser that
lacks what it needs (Chrome and Edge before 119, Firefox before 125, Safari before 17.4; measured in Chromium only, the
other versions from MDN's browser-compat-data) is not given it: the browser's own viewer is framed and the note says
marking needs a newer browser; where the library itself fails, or has not answered for 20 seconds while the viewer waits
on it, the note says the marking tool did not work here, and where the download fails, that it could not be
downloaded. Every customer
query is scoped through the caller's active membership, so another workspace's records answer 404. Text the database
cannot store (NUL, a lone surrogate) is refused with a 400 rather than altered; only a title or a file name has it
replaced.

The site's security headers (`studio.access.SecurityHeadersMiddleware`) wrap WhiteNoise, so every static file carries
them too (DECISIONS D368, round 3): above all the PDF library's module worker, which parses the uploaded document and
takes its policy from its own script's response, not from the page that starts it. A static file's policy is the site's
with `base-uri 'none'` (`STATIC_CSP`: `default-src 'self'`, `script-src 'self'`, `connect-src 'self'`, `object-src
'none'`, no `'unsafe-eval'`, no `'wasm-unsafe-eval'`), so code built from a string and a fetch to another origin are
refused inside the worker too (measured in Chromium); its caching stays WhiteNoise's (immutable for the hashed names,
never `no-store`). The dev preview serves the library with exactly these headers, and `tests/test_frontend.py` holds the
two equal through the full middleware stack. The suite pins the library itself as well: one digest over every file's
sha256, the manifest included (`PDF_LIB_DIGEST`), so a changed vendored file fails until that line changes in the open.

**Release 2 (RELEASE-2-SPEC R2-9, R2-15 to R2-24 and R2-27; integrated refutation rounds 1 and 2).** The page's side is
in CORE-UX-DESIGN.md section 8 ("Release 2: the page's speed"), the answers in API.md.
- *List records name their documents* (R2-19, R2-21; `studio/api.py` `encounters` and `search_encounters`,
  `studio/read_audit.py` `_counted_list_repeat`): a list is read a page at a time - Documents and the Review queue 50
  rows, the Overview's recent 5 (`customer.list_page`) - by keyset (`studio/paging.py`: the cursor, a time and an id, is
  a position and never an authority, since every query is scoped through the caller's membership). Each page served
  writes its `member.list` record before it leaves, naming the documents it showed in order, their number, and the list
  and cursor asked (filters `list` - documents, queue, recent or search - and `before`); a page read again within 60 s
  by the same sign-in (`READ_AUDIT_LIST_REPEAT_SECONDS`) is counted on the earlier record only when it shows the same
  documents in the same order. A later page and every search first count toward the member's limit
  (`LIST_PAGES_LIMIT_PER_MEMBER`, 120 a minute, scope `list.member`): over it, 429 `rate_limited` with `Retry-After`,
  one `SecurityEvent` `list.rate_limited` at the window's first refusal, and nothing read or recorded. A first page and
  the Overview are not counted. A list or search answer names its practice (`workspace`), and the page draws no page of
  another practice than the one it shows (`app.js` `otherPractice`; I1-2).
- *Search words travel in a POST body alone* (R2-20, R2-27; `studio/api.py` `search_encounters`,
  `studio/customer.py` `search_page`): `POST /api/encounters/search` (CSRF enforced) carries the words in its JSON
  body, so they never sit in an address, a query string or an access log; the page sends it only for a Documents list
  of more than 200 documents and searches a smaller one itself (`app.js` `LOCAL_SEARCH_MAX`). Its record names the
  documents found with the filters `{"list": "search", "before": <cursor>}`, never the words, and no table, session,
  answer header or log line keeps them (the closed-world guard, 9). The words are a bound parameter of one statement
  (`strpos` over the row's text, both lower-cased in `pg_c_utf8`, so nothing in them is a wildcard): they are in the
  statement's text while it runs (`pg_stat_activity`), as any parameter is, and the database logs no statement text
  (`ops/install.py` `DB_LOG_SETTINGS`). nginx counts a search in its every-request zone alone, never in the write zone
  the decisions and answers need (`deploy/nginx/cpt-quillmd-https.conf`, `cpt_write_key`).
- *A re-open is recorded as shown from page memory* (R2-15; `studio/api.py` `original`, `view_tag`, `_held`;
  `studio/customer.py` `view_source`): a PDF view of a stored file carries `ETag: "<tag>"`, a UUID derived with the
  site's key (`salted_hmac`) from the sign-in reference, the document and the stored file's recorded sha256 - it names
  no hash, is bound to the sign-in and is made without reading the file; a text or a pasted text is never tagged, and no
  other `/api/` answer carries an ETag. A re-open naming the tag in `If-None-Match` (its weak form too, never `*`)
  writes its `member.inline` record first, with the filters `{"shown_from": "page_memory"}`, and is answered 304 with no
  body and no stored file read; a record that cannot be written answers 503 and nothing else, and the page draws
  nothing. Anything else - another tag, another sign-in, a stored file whose recorded hash changed - is a 200 with the
  bytes, recorded as before. Both answers stay `no-store`, and what answered 404 before (another practice's document,
  with its refused record, a destroyed one, a member whose access is off) still does, first. A Word document's view
  names, on its 200 and its 304, the stored conversion it serves (`X-CPT-View-Conversion`,
  `customer.view_conversion_of`: a UUID derived with the site's key from the document and the stored file's name,
  never from its bytes), and the page draws held bytes only as the conversion its detail names (I2-1; 5.12).
- *Page memory, kept and wiped* (R2-15 to R2-18; `studio/static/studio/app.js` `keepView`, `forgetMemory`): the page
  keeps the bytes of a PDF it opened, for a re-open, in its own memory alone - never a Blob, the Cache API, IndexedDB or
  Web Storage - only for a tagged view, at most six documents and 24 MiB (`KEPT_VIEWS`), the least recently viewed
  going first, and every copy that goes overwritten with zeros. At every end - the sign-out, the idle end and the cap,
  a 401 or a forced password change wherever the page meets it, another tab's sign-out, a document refused with 404,
  and `pagehide` (the back-forward cache included) - `forgetMemory` overwrites and drops every kept copy, with the view
  asked for at the click, the rows' PDF hints and the worker made ready ahead; the list itself lives in page memory only
  and goes with every route. The sign-in and account pages tell the app's tabs they were reached
  (`studio/static/studio/session_news.js`, on the tabs' own channel; I1-13), so a "Sign out everywhere" or another
  member's sign-in in the same browser is an end there too.
- *The page shell carries the session* (R2-17; `studio/views.py` `index`): `<body data-session-json>` holds, escaped,
  the payload `GET /api/session` answers (`customer.session_json`), so a page load asks for no session; it names no
  document, so nothing is recorded, and the shell stays `no-store`. It names the practice's time zone (DA-27), in
  which the page tells every time; the times in the payloads stay UTC.
- *The client version* (R2-24; `studio/client_contract.py` `VERSION`, `studio/api.py` `api_view`): this release's page
  names the build `customer-2026-12-31` on every API call, and any other build - a tab left open across the install -
  is answered 409 `client_outdated` before the view runs, every list page and the search included, so a page of release
  1, which would read one page as the whole list, is told to reload instead. After a switch-back release 1's web has no
  search route, and the page reads its HTML 404 to the search as the same notice (`app.js` `api`; I1-3).
- *A database that cannot be reached answers 503, with `Retry-After`* (integrated refutation rounds 1 and 2;
  `studio/db_unavailable.py`: `DatabaseUnavailableMiddleware` for what a view raises, `server_error` - both URLconfs'
  `handler500` - for what another middleware raises): only a lost or unusable connection (`is_database_unavailable`:
  an `InterfaceError`, or an `OperationalError` with no SQLSTATE, of class `08` or `57P01` to `57P03`) is answered so:
  503 with `Retry-After: 5` and nothing of the request - under `/api/` JSON with no exception text, a read's sentence
  (a GET or HEAD, and the search) `read_audit.NOT_RECORDED` and a change's `CHANGE_UNKNOWN`, which says neither that it
  was kept nor that it was not; elsewhere Django's plain "Service Unavailable (503)" page. A read whose own record is
  lost as it is written answers the same (`raise_if_lost`). Every other error - a deadlock, a cancelled statement, a
  full disk - stays Django's 500, as before. A recorded limit (I1-20): a loss in Django's own write of the session's row
  after the view is Django's 400 (`SessionInterrupted`), not this 503.
- *The web's kept log* (R2-9; `ops/install.py` `ids_only_lines`, `KEPT_STREAM_FORMATS`): the installer's ids-only copy
  of the web's log keeps gunicorn's access lines from stdout alone and every other kept line - gunicorn's life cycle,
  which since release 2 includes a worker killed for memory, an exit code and a failed boot, django.request's lines,
  and the web's fixed load-failure line - from stderr alone, each stream cut at line feeds only: the access log writes a
  client's decoded path unescaped, and no request can then forge a line the copy keeps (integrated refutation round 1).

## 7. JSON API

[`API.md`](API.md): session auth, the client contract header, every endpoint and payload.

## 8. The customer page

[`CORE-UX-DESIGN.md`](CORE-UX-DESIGN.md) section 8: the DOM and copy contract the browser walk checks, and the one
statement of how a chosen quote's words are marked in the document viewer ("Marking a quoted passage", DECISIONS D368:
its own characters on its page, white space ignored, NFKC and format characters dropped on both sides, exact case first,
never inside a longer word or number as the text reads (within the known limits) - two drawings that do not visibly
continue each other meet at a word edge, a Han ideograph or a hiragana character is a word of its own, a number's own
decimal point or thousands separator keeps it one word -, an overprinted copy counted once, every occurrence counted, never another page; the notes, the zoom, the
viewer's own worker and download, its watchdog on the library and the fallback to the browser's own viewer with its
reasons; the known limits). It is display only: it reads Unicode character classes, NFKC and the text's geometry, reads
no meaning and never holds or changes a code.

## 9. Verification

- The Django suite (`manage.py test tests`): the coding step with fake SDK streams and a fake converter, the job runner
  (reuse after a crash, unknown outcomes, the ceiling, holds, Stop, threads and slots), the API contract and tenancy,
  decisions, answers, exports (the physician PDF read back with pypdf, and through `ops/scan_customer.py`'s own PDF
  reading against the shared denylist), the operator console, the page's templates and node tests, and the reference
  data. Release 2 adds: the web process, in fresh interpreters (no AI library, and nothing opened or started at import;
  the warm-up; gunicorn's settings) and as a real gunicorn with the release's own settings on the test database
  (`tests/test_web_process.py`); the paged lists and the search - its row text held to the shipped page's, the letters
  it folds, its query plans - and their limits (`tests/test_lists.py`), with the records naming each page's documents
  (`tests/test_read_audit.py`); the view's tag and the recorded 304 (`tests/test_r2_viewer.py`); the Word refusals and the stored conversions, compared with release 1's own
  `docx_package.py` and `converter_server.py`, vendored as fixtures checked against their git blob ids
  (`tests/test_r2_word.py`, `tests/fixtures/release-1/`); the 503 (`tests/test_db_unavailable.py`); and what the coder
  is sent, pinned to release 1's requests at effort "high" - what the SDK is given and what it puts on the wire - with
  the coding files' blob ids (`tests/test_request_identity.py`, R2-3). Synthetic text only; nothing is sent.
- CI (`scripts/ci/verify-cpt-studio.sh`): checks, migration drift, the Django suite, the ops unit suites (the bench's
  own tests, `ops/test_bench.py`, among them), the browser walk's own tests (`ops/test_walk.cjs`) and a dependency
  audit. GitHub runs it on seven machines at the same time (`CPT_STUDIO_CI_PART`, `.github/workflows/cpt-studio.yml`):
  six share the Django suite and one does the rest; run by hand, without that variable, the script does everything.
  Each of the six finds the whole suite and runs the modules that a rule over the test files gives it
  (`tests/support/parts.py`; no list to keep: a new module has its part by itself), and prints one line: its part, how
  many tests of how many, and its modules' names. `tests/test_suite_parts.py` holds that every test found is in exactly
  one part and that the workflow runs every part, and the machine that does the rest runs those two tests by name.
  Since release 2 the request identity pin also runs on its own, and each of its named tests must run and pass
  with none skipped (R2-3); the walk's tests must show at least 59 passing, none failed or todo, and every skip's reason
  must begin `no Playwright at` (R2-1). CI installs no Playwright, so it runs none of the
  browser tests: the walk's browser subtests (every quote of the dev preview's synthetic documents chosen in Chromium and
  judged, the fallback frame, the review dialog) report as skipped there, and the PDF drawing, the text layer and the
  library's worker are exercised in CI only through `tests/frontend/app.test.cjs`'s stand-ins; the walk's own reading of
  PDFs with the library in Node, and its judge over that reading, run in CI. The release proof runs the browser tests
  on the host, where Playwright is installed (`CPT_VERIFY_PLAYWRIGHT`, else `/opt/meddoc-pro/node_modules/playwright`),
  and records the counts: there `ops/test_walk.cjs` is the local browser gate (at least 104 tests, none failed, none
  skipped).
- After an install, `ops/walk.cjs` drives the real page with a synthetic document: upload, poll, the DOM and JSON
  contract, every quote chosen and judged by the walk's own search (below), an answer, an approval through the dialog,
  both reports re-downloaded byte for byte (the PDFs' wording scanned by `ops/scan_customer.py`, not by the walk), the denylist scan of the JSON, headers and page, a 390 px viewport, and every `/ops/` path refused to the
  customer. Since release 2 the walk holds a search's answer to the list's contract and every `/api/` answer's ETag to
  a quoted UUID (`contractFor`, `etagHits`), and `ops/scan_customer.py --all` follows the list's pages
  (`Scanner.every_page`) and fails when it listed fewer documents than `GET /api/session` counts (up to `--limit`);
  both send this release's client version.
- The walk judges the viewer instead of taking its word (DECISIONS D368, rounds 3 and 5). It reads every PDF it judges
  itself, in Node, with the pinned library the page draws with (its own upload's bytes, else the view address fetched in
  the page with its own session), and runs the matching rule on that reading (CORE-UX-DESIGN.md section 8: R1 overprint
  copies, R2 word edges with R2a numbers, R2b separate drawings and R2c Han and hiragana, R3 format characters, NFKC,
  white space dropped, whole characters, exact case first, the quote's page and the next, never another): it runs R1
  itself, so a viewer that flags no copy, or flags one the rule does not make, fails (the round-4 verifier's gap 2), and
  the same words at another size are no copy on either side (its gap 1). It holds the viewer to that reading: the page
  count, each drawn page's text layer span for span, the overprint flags both ways, the occurrences marked - count, place
  and case - each marked span where its item is drawn (from the item's transform and the page's viewport), the count,
  pages and note character for character, a "not found" only where its own search finds none, no mark on another page
  or inside a character; every page it requires drawn is painted and seen as drawn (brought back into view and read
  again first, as the viewer lets far pages go; screenshots of the page against its canvas, block by block outside the
  marks), shows ink where its reading has text and ink under its marks (a pixel darker
  than the paper by a share of the page's own contrast, so faint scanned ink counts); and the last quote marked is judged
  again after Zoom in and Fit width. The tolerances are measured and stated in CORE-UX-DESIGN.md section 9. The page's
  text stays out of the evidence, which keeps counts.
- **The browser speed gate** (`ops/test_viewer_speed.cjs`, release 2): eighteen tests in headless Chromium, through the
  shipped page against `ops/dev_preview_server.cjs`'s mock - what a page load and an opening ask the server for (no
  `/api/session` on load), the one fade, the worker made ready ahead, the re-open answered 304 with no body and drawn
  with the same pixels, the view asked for with the click, the wipes (another tab's sign-out, a session ended or a
  password to change met at either viewer's frame, `pagehide`) with nothing left in Web Storage, the Cache API or
  IndexedDB, a view whose read cannot be recorded never answered with PDF bytes, the lists above 200 documents, and a
  Word document's view across a later round's conversion. The first fourteen fail on release 1's page, their control.
  Every skip's reason begins `no Playwright at`. It is not in CI (`scripts/ci/verify-cpt-studio.sh` does not run it),
  and the installer neither runs nor checks it: it is a release gate, run on the host with the walk's browser tests
  before an install (RELEASE-2-SPEC 9.1).
- **The bench** (`ops/bench/`; release 2, R2-2 and R2-32) is never shipped: `deploy/.dockerignore` leaves `ops` out of
  the image, and `ops/test_bench.py` holds that and that no file of the folder is discovered as a test.
  `bench_run.py` measures one tree through that tree's own Django (`manage.py test <folder> --pattern bench_run.py`, a
  `TransactionTestCase`) and refuses, before a test database can be made, unless the database is the throwaway server
  (`127.0.0.1`, port 55461, never live's 55451), the test database's name starts `test_cptstudio_`, `CODING_MODE` is
  `disabled` and every server listens on loopback (`refusals`). The tree's gunicorn runs with its own
  `deploy/gunicorn.conf.py` (command-line overrides only) and its own settings, only the database, the static root and
  the originals folder pointed at throwaway copies (`bench_settings.py`); the walk's worker codes with a fake coder
  (`bench_worker.py`); `proxy.cjs` stands where nginx stands - a request id on every request, the server-side log of
  every answer, the blue/green flip - and `bench.cjs` drives headless Chromium, every host but 127.0.0.1 unresolvable,
  over deterministic synthetic data (`benchdata.py`: practices of 51 to 18,000 documents, each PDF with a 12-bit barcode
  of its number on page 1). Its parts (`PARTS`): cold, pause, server, queries, open, lists, office, load, records,
  left-behind, correct, walk, bluegreen, plans and requests; one output file per tree, round and part group, never
  overwritten, and a lock against two benches at once. `bench.cjs --rehearsal` runs the open, lists and office flows
  through nginx over TLS on a test instance at a private IPv4 address. **The judge** (`judge.py`: no Django, database
  or browser) answers PASS, FAIL or INVALID for B against A from those files and **the acceptance table**
  (`acceptance.json`: the specification's section 8 as 186 rows - the opening, the lists, the cold start and the web
  process, the front door, the records, correctness, nothing left behind, plans, blue/green, the coder and the walk -
  and three external rows the bench does not measure: the coder's blob ids, the Word corpus and the suites). INVALID
  means "run again": equal trees (but for a deliberate control), a tag's files from two trees or A not the release-1
  revision the table names, an unexpected status, a console error, a request off loopback, a load average above 8,
  release 1's own value off its recorded A by more than the larger of 20%, twice the row's A/A spread and one step of
  its instrument, too few samples, a missing or failed control, or a derived value the table does not carry. Otherwise
  a gated row is judged on its pooled median: an absolute limit as the number; a limit relative to A against A measured
  in the same session, a no-worse-than-A limit never tighter than A times (1 + twice the row's recorded A/A spread);
  and a gain counted only beyond twice that spread. The values derived from A - each row's recorded A, its spread, the
  floors - were written by `judge.py floors` from a valid A/A pair of release 1 measured on this host before any B (the
  table's `derived`: release 1 at 816045c72644, measured on 2026-11-26), never at run time.
- **The search's no-leak guards are closed-world** (integrated refutation round 2, I2-3): they compare everything a
  search leaves with what it may leave, instead of looking for forms of the words. In Django
  (`tests/test_lists.py` `SearchTests.test_a_marker_searched_for_is_in_no_record_event_log_or_header`, by
  `SearchCase.assert_a_search_leaves_only_ids_counts_and_fixed_words`) every row of every table - each model's base
  manager, Django's own tables included - is read before and after a served search and a refused one, and the
  difference must be exactly the served search's `AccessRecord`, the refused one's `SecurityEvent` `list.rate_limited`
  and the member's `list.member` rate window; the session must be unchanged, each answer's headers exactly the fixed set
  with no cookie, the log exactly the 429's one `django.request` line, and nothing printed. In node
  (`tests/frontend/app.test.cjs`, the R2-22 search test above 200 documents) every request the page makes while the box
  searches is compared whole with the search's own - one POST to the search address, no query string, exactly its four
  headers, the words in its body only - every other way a page can make a request (XMLHttpRequest, sendBeacon,
  EventSource, WebSocket, a worker, an image, a dynamic import, a navigation) must stay unused, and the markup drawn
  meanwhile may hold only the list's own elements and attributes. The checks for the words' forms stay as the second
  line.

## 10. What was removed

Lane E of the Fable coding build removed the earlier pipeline (DECISIONS D351-D352): text extraction and OCR, the GI
routing and context readers, the Corti adapter, the harness participants (Astra, Fable 5.1), the Gemini and Fable 5.2
interpreter with its event engine, validation, the review overlay, the earlier reports and customer API, their commands
and their tests. They remain in git history; their tables remain as legacy records (5.11).
