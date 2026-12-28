"""CPT Studio settings.

Every value that differs between environments comes from a ``CPT_STUDIO_*``
environment variable. Nothing here reads another application's environment
file: the deployment passes this service its own variables, and the coding
step's credentials live in a separate protected file named by
``CPT_STUDIO_ANTHROPIC_CREDENTIALS_FILE`` (mounted in the worker only).
"""
from decimal import Decimal, InvalidOperation
from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent


def _env(name, default=None, *, required=False):
    value = os.getenv(f'CPT_STUDIO_{name}', default)
    if required and not value:
        raise RuntimeError(f'CPT_STUDIO_{name} must be set.')
    return value


def _flag(name, default='0'):
    return _env(name, default) == '1'


# Deliberate release gate. Synthetic-only is a constant, never a setting:
# changing it requires a recorded owner decision and real processing controls.
SYNTHETIC_ONLY = True

SECRET_KEY = _env('SECRET_KEY', required=True)
DEBUG = False
# admin.quillmd.com serves the operator console alone (owner direction 2026-11-23, D396; studio.hosts chooses its urlconf)
ADMIN_HOST = 'admin.quillmd.com'
ALLOWED_HOSTS = ['cpt.quillmd.com', ADMIN_HOST, 'localhost', '127.0.0.1', 'testserver']
CSRF_TRUSTED_ORIGINS = ['https://cpt.quillmd.com']
RELEASE_SHA = _env('RELEASE_SHA', 'development-unrecorded')

STATE_DIR = Path(_env('STATE_DIR', str(BASE_DIR / '.runtime')))
if not STATE_DIR.is_absolute():
    raise RuntimeError('CPT_STUDIO_STATE_DIR must be an absolute path.')
ORIGINALS_DIR = STATE_DIR / 'originals'

INSTALLED_APPS = [
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.staticfiles',
    'studio',
    # Dictation Studio (D446, D447; DS-2): after studio, whose models it links to; Dict-1 installed it switched off and
    # release 4.2 installs it switched on (DICTATION; DECISIONS D682), each practice still off until its own act
    'dictation',
]
# The site's own security headers wrap WhiteNoise, so static files get them too (DECISIONS D368, round 3): above all the
# PDF library's module worker, which takes its policy from its own script's response, not from the page that starts it.
# The middleware leaves a static file's caching headers to WhiteNoise.
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'studio.access.SecurityHeadersMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'studio.hosts.HostUrlconfMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    # release 1 (RELEASE-1-SPEC 3.2; B3, B4, B5, A2): the session policy, which reads the signed-in user
    'studio.sessions.SessionPolicyMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    # integrated refutation round 1, avail-0: a database that cannot be reached answers 503 (studio.db_unavailable, with
    # the urlconfs' handler500 for what another middleware raises)
    'studio.db_unavailable.DatabaseUnavailableMiddleware',
]
ROOT_URLCONF = 'cptstudio.urls'
TEMPLATES = [{
    'BACKEND': 'django.template.backends.django.DjangoTemplates',
    'DIRS': [],
    'APP_DIRS': True,
    'OPTIONS': {'context_processors': [
        'django.template.context_processors.request',
        'django.contrib.auth.context_processors.auth',
    ]},
}]
WSGI_APPLICATION = 'cptstudio.wsgi.application'

# Release 2 (R2-7, D-R2-17): the web's process. cptstudio/wsgi.py sets CPT_STUDIO_WEB before these settings are read,
# and nothing else sets it: the worker, the converter and every management command start without it.
_web_process = _flag('WEB')

DATABASES = {'default': {
    'ENGINE': 'django.db.backends.postgresql',
    'NAME': _env('DB_NAME', 'cptstudio'),
    'USER': _env('DB_USER', 'cptstudio'),
    'PASSWORD': _env('DB_PASSWORD', ''),
    'HOST': _env('DB_HOST', '127.0.0.1'),
    'PORT': _env('DB_PORT', '55451'),
    # The web keeps each process's one connection for an hour and checks it at the first query of each request, so a
    # click after a pause opens no connection inside the request, and a connection the database ended between requests
    # is replaced, never answered with an error (R2-7); one lost while a request runs, or a database that refuses
    # connections, answers 503 (studio.db_unavailable) - except a loss in Django's own write of the session's row after
    # the view, which is Django's 400 (SessionInterrupted), a recorded limit (I1-20): rare, since a request writes its
    # session only when it changed it, its activity time at most once a minute (SESSION_ACTIVITY_WRITE_SECONDS). An
    # hour, not for ever, so a changed database setting that needs a new session reaches the web within it. The worker
    # and the commands keep 60 s and no check: a worker thread's connection holds its provider slot's session lock
    # across a send (studio.jobs._take_slot).
    'CONN_MAX_AGE': 3600 if _web_process else 60,
    'CONN_HEALTH_CHECKS': _web_process,
    # The web waits at most 5 s for a new connection (refutation round 1 of R2-7), so a database that accepts and never
    # answers holds no worker past it: a worker's connection at its start, which gunicorn never times out, and a
    # request's both fail, and /health/ answers 503, inside gunicorn's and nginx's timeouts. The worker and the commands
    # keep the driver's own default.
    'OPTIONS': {'connect_timeout': 5} if _web_process else {},
    # One test database per concurrent test run: two runs sharing a name
    # destroy each other's database.
    'TEST': {'NAME': f"test_cptstudio_{_env('TEST_DB_SUFFIX', 'default')}"},
}}

AUTH_USER_MODEL = 'studio.User'
# A password's minimum length (release 1, B4; OWNER DECISION D26: NIST SP 800-63B-4's minimum for a password used
# alone). The validators run where a password is set - the console, provisioning, the installer, the account page -
# never at sign-in, so an existing shorter password still signs in until its owner changes it.
PASSWORD_MIN_LENGTH = 15
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
     'OPTIONS': {'min_length': PASSWORD_MIN_LENGTH}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]
PASSWORD_HASHERS = [
    'django.contrib.auth.hashers.Argon2PasswordHasher',
    'django.contrib.auth.hashers.PBKDF2PasswordHasher',
]
LOGIN_URL = '/login/'

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = False
USE_TZ = True
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage'},
}

# Uploads stream to a temporary file; the original store copies the bytes
# exactly once and never rewrites them.
MAX_UPLOAD_BYTES = 15 * 1024 * 1024
MAX_PASTE_CHARS = 400_000
DATA_UPLOAD_MAX_MEMORY_SIZE = 20 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 0
FILE_UPLOAD_PERMISSIONS = 0o600
FILE_UPLOAD_DIRECTORY_PERMISSIONS = 0o700

# Django's database store over the same django_session table, which also keeps which accounts each session names, so
# ending one account's sessions reads that account's own (refutation round 1 of release 1, avail-0; studio.session_store)
SESSION_ENGINE = 'studio.session_store'
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Strict'
CSRF_COOKIE_SAMESITE = 'Strict'
CSRF_COOKIE_HTTPONLY = False  # the SPA reads it to send the X-CSRFToken header
SESSION_COOKIE_AGE = 8 * 60 * 60
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
HTTPS = _flag('HTTPS')
# B6: under HTTPS the __Host- prefix makes the browser refuse a cookie of the name that is not Secure, Path=/ and
# host-only, so a sibling quillmd.com site on the shared host cannot set one that shadows CPT Studio's. The prefix
# needs Secure, so without HTTPS (tests, the loopback port) the names stay as they were. Domain stays unset, the path '/'.
SESSION_COOKIE_NAME = '__Host-cptstudio_session' if HTTPS else 'cptstudio_session'
CSRF_COOKIE_NAME = '__Host-cptstudio_csrf' if HTTPS else 'cptstudio_csrf'
SESSION_COOKIE_SECURE = HTTPS
CSRF_COOKIE_SECURE = HTTPS
# Only behind the loopback nginx proxy, which overwrites this header.
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https') if _flag('TRUST_PROXY') else None
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'same-origin'
X_FRAME_OPTIONS = 'DENY'

# --- Release 1: the security and HIPAA items (RELEASE-1-SPEC 3.2) -------------------------------------------------------
# Every policy value here is a constant of the release, like the figures above: changing one is a release, which keeps
# it reviewable. The owner decisions (RELEASE-1-SPEC section 8) stand at their recommended answers until the owner rules.

# B5, automatic sign-out (OWNER DECISION D1): a session's idle limit and its cap, by who holds it; the warning before the
# idle limit; and how often a session's last activity is written.
SESSION_IDLE_MEMBER_SECONDS = 15 * 60
SESSION_IDLE_OPERATOR_SECONDS = 10 * 60
SESSION_MAX_MEMBER_SECONDS = 8 * 60 * 60  # today's 8 hours (SESSION_COOKIE_AGE)
SESSION_MAX_OPERATOR_SECONDS = 8 * 60 * 60
SESSION_IDLE_WARNING_SECONDS = 2 * 60
SESSION_ACTIVITY_WRITE_SECONDS = 60
# Refutation round 1 (avail-0): the live sessions one account holds of each kind - signed in at the cpt door, signed in at
# the admin door (each door its own kind: repair round 2, sessions-1), a checked password waiting for its key at the admin
# door, a setup under way (studio.session_store). A new one beyond it ends that account's oldest of the same kind, so one
# account's own sign-ins cannot grow the session table without bound, a pending sign-in - made with a password alone -
# never ends a signed-in session, and one door's sign-ins never end the other door's. A pending sign-in that can still
# complete (no older than SECOND_FACTOR_PENDING_SECONDS) is never ended by it and still counts toward it (repair round 2,
# sessions-0). So at each of an account's pending sign-ins - not at all times (repair round 3, cap-0) - its live pending
# sign-ins are at most this many plus those made in the last SECOND_FACTOR_PENDING_SECONDS. Between two of them nothing
# ends the ones that can no longer complete: they stay live until their session expires (SESSION_COOKIE_AGE), the
# account's next pending sign-in ends them, or its sessions are ended. At any moment they are at most this many plus
# those made in the SECOND_FACTOR_PENDING_SECONDS before its latest pending sign-in, a number only the sign-in rate
# bounds (nginx's cpt_signin zone and the web workers' Argon2).
SESSION_LIVE_PER_ACCOUNT = 20

# B1, sign-in slows down instead of locking anyone out (OWNER DECISIONS D6, D23): the window; failures per (username,
# address) that refuse that pair; failures per username before its delay starts, the delay's base (doubled per further
# failure) and its ceiling; failed attempts per address (an IPv6 /64) that refuse the address; how long a device or an
# address that signed in before skips the delay. They replace the earlier LOGIN_THROTTLE_* lockout (removed in release 1:
# nothing reads it; an older revision reads its own settings).
SIGNIN_WINDOW_SECONDS = 15 * 60
SIGNIN_PAIR_LIMIT = 10
SIGNIN_USER_DELAY_AFTER = 5
SIGNIN_DELAY_BASE_SECONDS = 30
SIGNIN_DELAY_MAX_SECONDS = 15 * 60
SIGNIN_CLIENT_LIMIT = 50
KNOWN_DEVICE_DAYS = 90

# B4 (OWNER DECISION D31): how long a password staff set stays usable before its owner replaces it, counted from the
# must-change flag; after that it is refused exactly like a wrong password.
STAFF_PASSWORD_UNUSED_SECONDS = 72 * 60 * 60

# B2, the operator's second factor (OWNER DECISION D3): WebAuthn bound to the admin host exactly (never quillmd.com,
# which sibling sites share); how long a checked password waits for the key; how recent the key must be for an act that
# changes who can see what (the step-up); the attempts per window; how long a setup code lives; the recovery codes.
WEBAUTHN_RP_ID = ADMIN_HOST
WEBAUTHN_ORIGIN = 'https://' + ADMIN_HOST
WEBAUTHN_RP_NAME = 'CPT Studio console'
# The passkeys doctors sign documents with (V1-D-11; dictation.passkeys): bound to the doctors' own host, so none of them
# opens the console and no key of the console signs a document.
SIGNING_RP_ID = 'cpt.quillmd.com'
SIGNING_ORIGIN = 'https://' + SIGNING_RP_ID
SIGNING_RP_NAME = 'CPT Studio'
SECOND_FACTOR_PENDING_SECONDS = 5 * 60
SECOND_FACTOR_STEP_UP_SECONDS = 5 * 60
SECOND_FACTOR_ATTEMPTS = 5
ENROLMENT_CODE_SECONDS = 30 * 60
RECOVERY_CODE_COUNT = 10

# C1: a member's poll of a document writes at most one read record per session and document in this many seconds.
READ_AUDIT_DETAIL_DEDUPE_SECONDS = 60
# Refutation round 1 (avail-3), and release 2 (R2-21, D-R2-13): a list record names the documents of the page it served,
# so a member's list read that repeats one of the same session (and address, practice, count and filters) made within
# this many seconds, showing the same documents in the same order, is counted on that record (AccessRecordRepeat)
# instead of writing its own; a page that shows other documents, or the same ones in another order, is its own record.
READ_AUDIT_LIST_REPEAT_SECONDS = 60
# Release 2 (R2-21, D-R2-13): (requests, per seconds) - a member's later list pages and searches, counted in the scope
# list.member; over it the answer is 429 rate_limited and one SecurityEvent list.rate_limited, and nothing is served. A
# first page and the Overview pay no count: the repeat rule above bounds them.
LIST_PAGES_LIMIT_PER_MEMBER = (120, 60)
# C2 (OWNER DECISION D24): how long an operator's opening of one document's content lasts, in that session only.
CONTENT_GRANT_SECONDS = 15 * 60
# C5 and D2 (OWNER DECISION D8): (requests, per seconds) - report creations per member and per practice, uploads per
# member, bundles per member; over a limit the answer is 429. The largest bundle (D2) keeps every answer inside nginx's
# in-memory buffers (A3).
EXPORT_LIMIT_PER_MEMBER = (10, 10 * 60)
EXPORT_LIMIT_PER_WORKSPACE = (60, 60 * 60)
UPLOAD_LIMIT_PER_MEMBER = (30, 10 * 60)
# The bulk upload's own limits (the owner's D636, 2026-12-04, superseding the default told 2026-12-03 under D555; D8
# otherwise unchanged): a batch's files are not counted against UPLOAD_LIMIT_PER_MEMBER, which single uploads keep. A
# batch takes at most BULK_FILES_PER_BATCH files (its documents, counted under the member's membership lock as each is
# stored) - 20 to start; the owner plans 50 once bulk upload has run cleanly in real use, by this one setting - and a
# person runs one batch at a time until it finishes: a new batch's first file is refused 409 (details.bulk
# batch_running) while a batch of theirs, in any practice, still has a file being read or coded (studio.bulk.running;
# the page sends a batch's files one after another, at most one a second - nginx's upload zone, 60 a minute per client,
# stays the outer bound).
BULK_FILES_PER_BATCH = 20
BUNDLE_LIMIT_PER_MEMBER = (10, 10 * 60)
# Dictation Studio (DS-11): (requests, per seconds) - one doctor's segment uploads, counted in the scope
# dictation.segments; one segment every 15 seconds of pressed audio is 40 in ten minutes, and the 240 segments of a visit
# that waited an hour for a connection go up within one window beside them.
DICTATION_SEGMENT_LIMIT_PER_MEMBER = (300, 600)
# ... and one doctor's asks about passkeys (dictation.passkeys: a challenge to sign, a new one's steps), in the scope
# dictation.passkeys: twice the signatures of the same window (UPLOAD_LIMIT_PER_MEMBER).
DICTATION_PASSKEY_LIMIT_PER_MEMBER = (60, 600)
BUNDLE_MAX_BYTES = 24 * 1024 * 1024

# E3: the converter service's socket, which the installer mounts, and whether a Word conversion must go through it (a
# converter that cannot be reached then fails the document as busy; nothing is converted inside the worker).
CONVERTER_SOCKET = _env('CONVERTER_SOCKET', '')
CONVERTER_REQUIRED = _flag('CONVERTER_REQUIRED')

# F1 (OWNER DECISION D16): every stored file - originals, converted PDFs, reports, Dictation's own - is sealed with its
# practice's own key as it is stored. One stored before stays plain until studio/sealing.py's act seals it, and each is
# read as what it is, whatever this says. It is a constant of the release, never an environment flip: a revision without
# studio/sealing.py cannot read a sealed original or report, and the installer refuses a way back to one while any is
# sealed (ops/INSTALL.md, The key of the stored files). The key-encryption key is CPT_STUDIO_FILES_KEK, from the
# protected environment file FILES_KEK_FILE names or from the process environment, never from the database
# (studio.file_crypto).
FILES_ENCRYPTION = 'on'
FILES_KEK_FILE = _env('FILES_KEK_FILE', '')
# Without the key studio.E101 refuses every command, and a one-shot that opens no stored file is given none: the
# installer says so to it, and only that check is silenced. Whatever then needs the key fails on its own.
SILENCED_SYSTEM_CHECKS = ['studio.E101'] if _flag('FILES_KEY_NOT_GIVEN') else []
# D5 (OWNER DECISION D18): the malware scan of uploads, built for release 1b, and clamd's socket when it runs.
MALWARE_SCAN = 'off'
CLAMD_SOCKET = _env('CLAMD_SOCKET', '')
for _switch, _state in (('FILES_ENCRYPTION', FILES_ENCRYPTION), ('MALWARE_SCAN', MALWARE_SCAN)):
    if _state not in {'off', 'on'}:
        raise RuntimeError(f'{_switch} must be off or on.')

# B7: /health/ answers a request that came through nginx with the first 16 hex characters of
# sha256(HEALTH_DIGEST_PREFIX + RELEASE_SHA) in place of the release.
HEALTH_DIGEST_PREFIX = 'cpt-studio-release:'

# The live gate's recorded owner authority (ruling file path or id): a live coding send names it, and none is made
# without it (jobs._live_gate).
AUTHORIZATION_REF = _env('AUTHORIZATION_REF', '')
# The Anthropic credentials file (ANTHROPIC_API_KEY and an optional ANTHROPIC_WORKSPACE_ID, read strictly as data by
# studio.fable.credentials at send time; mounted in the worker only, since the web never sends).
ANTHROPIC_CREDENTIALS_FILE = _env('ANTHROPIC_CREDENTIALS_FILE', '')
# The coding step (studio/fable/; BUILD-SPEC 3 and 4): Claude Fable 5.2 reads the original document twice, as the reader
# and as the checker. CODING_MODE 'disabled' (the default) sends nothing; 'replay' reads recorded final messages from
# CODING_REPLAY_DIR by request sha256 and calls nothing; 'live' calls the Anthropic API with the key read at send time
# from ANTHROPIC_CREDENTIALS_FILE (above; mounted in the worker only). CODING_EFFORT is output_config.effort ('high',
# the owner's setting since release 2, R2-33; it was 'max' in release 1: the owner approved a paid test of five
# synthetic documents at both efforts, D433, and at 'high' every code, unit and modifier matched 'max', at 84% less
# cost, D434); CODING_READ_TIMEOUT_SECONDS bounds each wait for a byte of the stream (anthropic.Timeout's read).
CODING_MODE = _env('CODING_MODE', 'disabled')
if CODING_MODE not in {'disabled', 'replay', 'live'}:
    raise RuntimeError('CPT_STUDIO_CODING_MODE must be disabled, replay or live.')
CODING_REPLAY_DIR = _env('CODING_REPLAY_DIR', '')
# The efforts a coding send may run at (output_config.effort), one set for the coder's and the answer sends' (release 3,
# ANSWER_EFFORT below: "any value CODING_EFFORT allows", R3-1), so the two cannot drift apart.
CODING_EFFORTS = frozenset({'low', 'medium', 'high', 'xhigh', 'max'})
CODING_EFFORT = _env('CODING_EFFORT', 'high')
if CODING_EFFORT not in CODING_EFFORTS:
    raise RuntimeError('CPT_STUDIO_CODING_EFFORT must be low, medium, high, xhigh or max.')
_read_timeout = _env('CODING_READ_TIMEOUT_SECONDS', '900')
if not (_read_timeout.isascii() and _read_timeout.isdigit()) or int(_read_timeout) < 1:
    raise RuntimeError('CPT_STUDIO_CODING_READ_TIMEOUT_SECONDS must be a whole number of seconds, at least 1.')
CODING_READ_TIMEOUT_SECONDS = int(_read_timeout)
# The bench patch (2026-12-20; the owner's "compare multiple claude models", the lead's D1194): the model of each coding
# send, and the effort of the two coder reads, as settings - every default the request release 4.7 sends, byte for byte
# (tests/test_request_identity.py). CODER_MODELS: the models the documentation names as the latest (models/overview,
# "Latest models"), as a literal - settings cannot import the app (studio.fable.catalog.CURRENT, which
# tests/test_model_bench.py holds equal to it, as SPECIALTY_SLUGS is held to provision.SPECIALTIES). CODER_MODEL: every
# send's model unless its purpose names another - MODEL_READER, MODEL_CHECKER, MODEL_SPECIALTY (the specialty check's
# reads), MODEL_QUOTE_CHECK, MODEL_ANSWER (the document search's two sends) and MODEL_DATE (the bulk upload's date
# reads), each CODER_MODEL when not given. READER_EFFORT and CHECKER_EFFORT: the reader's and the checker's
# output_config.effort, any of CODING_EFFORTS, each CODING_EFFORT when not given (the date reads keep CODING_EFFORT; the
# specialty check, the quote check and the answer sends their own efforts, below). PROMPT_CACHE: 'off' (the default:
# no request carries a cache marker) or 'on' (each send's fixed system text carries one: studio.fable.client). A value
# outside its set is refused here, at import, so neither the web nor the worker starts with it; the worker's start also
# refuses a combination the documentation says a model does not take (studio.fable.client.check_configuration).
CODER_MODELS = ('claude-fable-5-2', 'claude-opus-5-5', 'claude-sonnet-5-5', 'claude-haiku-5-5', 'claude-opus-5-6')


def _coder_model(name, default):
    value = _env(name, default)
    if value not in CODER_MODELS:
        raise RuntimeError(f'CPT_STUDIO_{name} must be claude-fable-5-2, claude-opus-5-5, claude-sonnet-5-5, '
                           'claude-haiku-5-5 or claude-opus-5-6.')
    return value


CODER_MODEL = _coder_model('CODER_MODEL', 'claude-fable-5-2')
MODEL_READER = _coder_model('MODEL_READER', CODER_MODEL)
MODEL_CHECKER = _coder_model('MODEL_CHECKER', CODER_MODEL)
MODEL_SPECIALTY = _coder_model('MODEL_SPECIALTY', CODER_MODEL)
MODEL_QUOTE_CHECK = _coder_model('MODEL_QUOTE_CHECK', CODER_MODEL)
MODEL_ANSWER = _coder_model('MODEL_ANSWER', CODER_MODEL)
MODEL_DATE = _coder_model('MODEL_DATE', CODER_MODEL)
# The switch to Claude Opus 5.6 (the owner's order, 2026-12-21; DECISIONS D1259): two kinds of round name a model of
# their own, since a model is given a kind of round only once a paid test has shown it there - MODEL_ANESTHESIA, every
# coding send of an anesthesia round (its reader, its checker, its quote check), and MODEL_ANSWERED, the reader and the
# checker of a round made after the practice answered a question (studio.jobs.round_model). Each is CODER_MODEL when not
# given, never the reader's or the checker's: naming those alone moves neither kind of round.
MODEL_ANESTHESIA = _coder_model('MODEL_ANESTHESIA', CODER_MODEL)
MODEL_ANSWERED = _coder_model('MODEL_ANSWERED', CODER_MODEL)
READER_EFFORT = _env('READER_EFFORT', CODING_EFFORT)
if READER_EFFORT not in CODING_EFFORTS:
    raise RuntimeError('CPT_STUDIO_READER_EFFORT must be low, medium, high, xhigh or max.')
CHECKER_EFFORT = _env('CHECKER_EFFORT', CODING_EFFORT)
if CHECKER_EFFORT not in CODING_EFFORTS:
    raise RuntimeError('CPT_STUDIO_CHECKER_EFFORT must be low, medium, high, xhigh or max.')
PROMPT_CACHE_MODES = ('off', 'on')
PROMPT_CACHE = _env('PROMPT_CACHE', 'off')
if PROMPT_CACHE not in PROMPT_CACHE_MODES:
    raise RuntimeError('CPT_STUDIO_PROMPT_CACHE must be off or on.')
# Release 3 (FEATURES-SPEC R3-1; D430, D-F-8, D-F-55, D-X-45, D-X-92): the switches of its two features, the answer
# sends' effort and the features' scope. The installer writes each into every container from its own constant
# (ops/install.py ICD10, AUTO_ANSWER, ANSWER_EFFORT, FEATURE_SPECIALTIES): release 3 installs ICD-10 'on' and the answer
# step 'off' (its paid coverage cannot pass: the lead's D-X-140 (3)), at 'high', in every workspace category, 'all' (the
# lead's D-X-90 and D-X-92, on the owner's D458 and D459). A value is changed by a reviewed change of its constant and
# an app phase (9.9). The defaults here never move with the installer's values: they stay release 2's behaviour - off,
# off, high and gastroenterology - so the flags-off pins hold on every head (D-X-41).
# - ICD10: 'off' (the default; the coder is sent release 2's requests, byte for byte), 'on' (ICD-10-CM diagnoses read,
#   stored and shown) or 'checker' ('on', and the official list's facts in the checker's request, D-F-4).
# - AUTO_ANSWER: 'off' (the default), 'show' (answers found in the document are shown, and used only when a member
#   clicks) or 'auto' (also the automatic round, R3-12).
# - ANSWER_EFFORT: the answer sends' output_config.effort, any of CODING_EFFORTS, 'high' by default (D-F-21).
# - FEATURE_SPECIALTIES: the workspace categories in which the two features act. Either FEATURE_SCOPE_ALL, 'all',
#   alone: every workspace category, those there are and any added later (D459, D-X-92). Or slugs, comma-separated,
#   'gastroenterology' by default: a workspace of any other category is then coded and shown with both features off,
#   whatever ICD10 and AUTO_ANSWER say (D-F-55); each slug must be one of SPECIALTY_SLUGS, each named once. No spaces
#   and no empty member, and 'all' in no other case and never beside a slug; an empty list is refused. The value is a
#   tuple, in the order given - ('all',) for 'all'.
# Nothing but studio.features reads ICD10, AUTO_ANSWER or FEATURE_SPECIALTIES: every reader of a feature asks
# features.for_workspace for the values in force in a workspace (tests/test_features.py holds this by reading the
# source). A value outside its set is refused here, at import, so neither the web nor the worker starts with it; the two
# switches' sets are named (ICD10_MODES, AUTO_ANSWER_MODES) so that for_workspace refuses, from the same one copy, a
# value only an override in a test could give.
ICD10_MODES = frozenset({'off', 'on', 'checker'})
ICD10 = _env('ICD10', 'off')
if ICD10 not in ICD10_MODES:
    raise RuntimeError('CPT_STUDIO_ICD10 must be off, on or checker.')
AUTO_ANSWER_MODES = frozenset({'off', 'show', 'auto'})
AUTO_ANSWER = _env('AUTO_ANSWER', 'off')
if AUTO_ANSWER not in AUTO_ANSWER_MODES:
    raise RuntimeError('CPT_STUDIO_AUTO_ANSWER must be off, show or auto.')
ANSWER_EFFORT = _env('ANSWER_EFFORT', 'high')
if ANSWER_EFFORT not in CODING_EFFORTS:
    raise RuntimeError('CPT_STUDIO_ANSWER_EFFORT must be low, medium, high, xhigh or max.')
# The category slugs a workspace may be provisioned for, as a literal: provision.SPECIALTIES
# (studio/management/commands/provision.py) loads the models at import, so settings cannot read it (D-X-45).
# tests/test_features.py holds this set equal to provision.SPECIALTIES and to the installer's SPECIALTY_NAMES, and the
# installer's FEATURE_SPECIALTIES inside it or FEATURE_SCOPE_ALL alone. The sixth, ophthalmology-eyes, is the owner's
# D1120; the last, anesthesia, his D960 (docs/foundation/rulings/2026-12-17-cpt-studio-anesthesia.md: R1 to R3).
SPECIALTY_SLUGS = {'gastroenterology', 'neurosurgery', 'orthopedic-surgery', 'vascular-surgery-vein',
                   'bariatrics-weight-loss', 'ophthalmology-eyes', 'anesthesia'}
# The scope's one value that is no slug (D-X-92): every workspace category, present and future, read as ('all',) - one
# copy, which for_workspace reads too. No specialty's slug is it (tests/test_features.py), so a list of slugs never
# means it.
FEATURE_SCOPE_ALL = 'all'
_feature_specialties = _env('FEATURE_SPECIALTIES', 'gastroenterology').split(',')
if _feature_specialties != [FEATURE_SCOPE_ALL] and (
        any(slug not in SPECIALTY_SLUGS for slug in _feature_specialties)
        or len(set(_feature_specialties)) != len(_feature_specialties)):
    raise RuntimeError('CPT_STUDIO_FEATURE_SPECIALTIES must name one or more of gastroenterology, neurosurgery, '
                       'orthopedic-surgery, vascular-surgery-vein, bariatrics-weight-loss, ophthalmology-eyes and '
                       'anesthesia, comma-separated with no spaces, each once, or be all, alone.')
FEATURE_SPECIALTIES = tuple(_feature_specialties)
# Release 3.2 (D503; the owner's D499): the CMS reference facts for the second check - 'off' (the default: every request
# as before) or 'checker' (in a round coded with ICD-10 on, and only there, the checker is also told CMS's facts for
# the codes and modifiers the first coder wrote: the HCPCS Level II modifiers' descriptors and, on a Medicare claim
# alone, the NCCI practitioner PTP edits of its code pairs and its codes' practitioner MUEs, studio.reference.cms_facts;
# refutation round 1, F-r1-0-0 and F-r1-0-2). Read by studio.features alone
# (cms_facts_for), within FEATURE_SPECIALTIES' scope; a value outside its set is refused here, at import. The installer
# gave no value until release 4.1, which installs 'checker' (ops/install.py CMS_FACTS, D-R41-5); the default stays off.
CMS_FACTS_MODES = frozenset({'off', 'checker'})
CMS_FACTS = _env('CMS_FACTS', 'off')
if CMS_FACTS not in CMS_FACTS_MODES:
    raise RuntimeError('CPT_STUDIO_CMS_FACTS must be off or checker.')
# D572 (the owner's direction of 2026-12-03; the build specification DESIGN.md 9.1.1): the specialty check's switch -
# 'off' (the default: nothing is sent and every request is as before, so every pin holds on every head, D-X-41),
# 'record' (the check runs and is recorded, and never stops a document: measure before stopping) or 'on' (a document
# that looks like another specialty, or that the check cannot tell, stops before coding for the practice's choice) -
# read by studio.specialty.mode alone; the installer writes 'on' (ops/install.py SPECIALTY_CHECK, a reviewed constant).
# SPECIALTY_CHECK_EFFORT: the check's three reads' output_config.effort, any of CODING_EFFORTS - the coder's own
# (CODING_EFFORT) when not given, as the specification's requests are the coder's shape and effort; the lead's D579
# makes it a setting of its own, so the paid check can weigh cost against accuracy. The installer gives it no value, so
# every install runs the coder's effort; a test copy sets the variable itself (as CMS_FACTS'). A value outside its set
# is refused here, at import.
SPECIALTY_CHECK_MODES = ('off', 'record', 'on')
SPECIALTY_CHECK = _env('SPECIALTY_CHECK', 'off')
if SPECIALTY_CHECK not in SPECIALTY_CHECK_MODES:
    raise RuntimeError('CPT_STUDIO_SPECIALTY_CHECK must be off, record or on.')
SPECIALTY_CHECK_EFFORT = _env('SPECIALTY_CHECK_EFFORT', CODING_EFFORT)
if SPECIALTY_CHECK_EFFORT not in CODING_EFFORTS:
    raise RuntimeError('CPT_STUDIO_SPECIALTY_CHECK_EFFORT must be low, medium, high, xhigh or max.')
# Release 4.7 (the owner's D1071; R47-7): the quote check's switch - 'off' (the default: nothing is sent and every
# request and done write is as before, so every pin holds on every head, D-X-41) or 'on' (one Fable second reading, per
# coding round, of the quotes that come from pages with no text layer: studio.quotecheck) - read by studio.quotecheck.mode
# alone; the installer writes 'on' (ops/install.py QUOTE_CHECK, a reviewed constant). QUOTE_CHECK_EFFORT: its send's
# output_config.effort, any of CODING_EFFORTS - the coder's own (CODING_EFFORT) when not given; the installer gives it
# no value. A value outside its set is refused here, at import.
QUOTE_CHECK_MODES = ('off', 'on')
QUOTE_CHECK = _env('QUOTE_CHECK', 'off')
if QUOTE_CHECK not in QUOTE_CHECK_MODES:
    raise RuntimeError('CPT_STUDIO_QUOTE_CHECK must be off or on.')
QUOTE_CHECK_EFFORT = _env('QUOTE_CHECK_EFFORT', CODING_EFFORT)
if QUOTE_CHECK_EFFORT not in CODING_EFFORTS:
    raise RuntimeError('CPT_STUDIO_QUOTE_CHECK_EFFORT must be low, medium, high, xhigh or max.')
# The owner's two figures (class d), one default each here, which the installer gives every container: the most one
# document's revision may cost - every coding run already on it, priced from its usage (a run whose cost is not known
# counts at its reserved worst case), plus the next send's worst case (jobs.spent_usd, fable.pricing.worst_case_usd) -
# and the documents coded at once, which is both the worker's threads and its provider slots (jobs.work, _take_slot).
DOCUMENT_CEILING_USD = _env('DOCUMENT_CEILING_USD', '25')
try:
    _document_ceiling: Decimal | None = Decimal(DOCUMENT_CEILING_USD)
except InvalidOperation:
    _document_ceiling = None
if _document_ceiling is None or not _document_ceiling.is_finite() or _document_ceiling < 0:
    raise RuntimeError('CPT_STUDIO_DOCUMENT_CEILING_USD must be a non-negative amount of US dollars.')
_documents = _env('CONCURRENT_DOCUMENTS', '4')
if not (_documents.isascii() and _documents.isdigit()) or int(_documents) < 1:
    raise RuntimeError('CPT_STUDIO_CONCURRENT_DOCUMENTS must be a whole number of documents, at least 1.')
CONCURRENT_DOCUMENTS = int(_documents)
# A running job no worker thread runs is settled as dead after this long (jobs.mark_stale; a code job has its own
# threshold, jobs.CODE_STALE_SECONDS), and so are a send left 'sending' or 'reserved' and a round left queued or
# running by a stage that no longer runs.
STALE_RUNNING_SECONDS = 600

# --- Release 4: billing (the lead's R4-1 to R4-6, on the owner's D477-D479; lane S0's contract, lane BC's rules) -------
# One flat price a document, charged once, when its first coding review finishes (R4-2); a prepaid balance that may go
# below zero down to the practice's credit limit, or a monthly bill (R4-3, R4-4); payments recorded by an operator, no
# payment company (D478, R4-5). Nothing but studio.billing reads these settings (tests/test_r4_scaffold.py reads the
# source of studio/ and cptstudio/ to hold it), and every other module asks studio.billing.
# - BILLING: 'off' (the default; release 3's behaviour byte for byte: no billing row is written, nothing is refused for
#   money and every hook reads nothing), 'record' (every row written, nothing refused) or 'enforce' (also the refusals:
#   uploads, and retries of documents not yet charged, pause when what is available cannot pay for one more document,
#   or when a monthly bill is BILL_PAUSE_DAYS past its due date). The installer gives it to every container (lane RL).
# - DOCUMENT_PRICE_CENTS: the price of one document in US cents, an owner figure (class d) the installer gives, as it
#   gives DOCUMENT_CEILING_USD; the price in force at upload is stored on the document and is the price charged (BL R1).
# The rest are constants of the release, as every policy value above is; changing one is a release:
# - LOW_BALANCE_DOCUMENTS: the balance reads low below this many documents' price (BL R8);
# - BILLING_CREDIT_TIERS (R4-3, the lead's calculation, the owner's to change): (paid in total at least, credit limit),
#   in cents, by what the practice has paid in recorded payments (bonuses and refunds never count) - nothing yet $16,
#   $40 or more $40, $200 or more $200, $400 or more $400. An operator may set a practice's own limit instead (R4-3).
# - BILL_DUE_DAYS, BILL_PAUSE_DAYS (R4-4): a monthly bill closes at the end of its calendar month (UTC), is due this many
#   days after the month's last day, and pauses the practice's uploads this many days after its due date while unpaid.
# - FUNDS_REQUEST_MIN_CENTS, FUNDS_REQUEST_MAX_CENTS (R4-5, BL S2): what an owner's request to add funds may name, a
#   multiple of the price between the two. No sales tax (R4-4): the price is the whole amount. Amounts are in cents.
BILLING_MODES = frozenset({'off', 'record', 'enforce'})
BILLING = _env('BILLING', 'off')
if BILLING not in BILLING_MODES:
    raise RuntimeError('CPT_STUDIO_BILLING must be off, record or enforce.')
_price = _env('DOCUMENT_PRICE_CENTS', '800')
if not (_price.isascii() and _price.isdigit()) or int(_price) < 1:
    raise RuntimeError('CPT_STUDIO_DOCUMENT_PRICE_CENTS must be a whole number of US cents, at least 1.')
DOCUMENT_PRICE_CENTS = int(_price)
LOW_BALANCE_DOCUMENTS = 3
BILLING_CREDIT_TIERS = ((0, 1600), (4000, 4000), (20000, 20000), (40000, 40000))
BILL_DUE_DAYS = 15
BILL_PAUSE_DAYS = 15
FUNDS_REQUEST_MIN_CENTS = 800
FUNDS_REQUEST_MAX_CENTS = 200000
# Dictation Studio (D446, D447; DS-2 as revision 5 shrinks and widens it). Every value is read through _env and refused
# here, at import, when it is not allowed, so neither the web nor the worker starts with it; nothing else of Dictation's
# is loaded or checked at import (V1-D-11, D-DB-18: no system check). The installer writes DICTATION,
# DICTATION_PRINT_TIME_ZONE and DICTATION_VENDOR_DELETE into every container from its own constants
# (ops/install.py); the rest keep these defaults on an install unless a reviewed change sets them.
# - DICTATION: the global switch, 'off' (this default: a checkout, a test, anything run without the installer's
#   environment) or 'on' (the install's value from release 4.2, DECISIONS D682; a practice still dictates only once its
#   own ruled act has switched it on); nothing but dictation.access reads it.
# - SPEECH_MODE: 'disabled' (sends nothing), 'fake' or 'replay' (tests and the test stack; no network), 'live' (lane W;
#   an install allows only 'disabled' or 'live'). SPEECH_ENGINE: scribe_v2_medical only (V1-D-7, D454). No SPEECH_HINTS
#   (V1-D-6). The credentials file is read by path at send time, in the worker only (lane W).
# - NOTE_MODE: 'disabled', 'replay' or 'live' (lane T); there is no fake mode: tests replace the SDK's transport.
# - DICTATION_CEILING_USD: the most one dictation's speech and note sends may cost (DS-D-9), as DOCUMENT_CEILING_USD.
# - VISIT_CEILING_USD and VISIT_MAX_SECONDS: the same two bounds of a visit recorded whole (DA-21; dictation.visit). A
#   visit is sent to the speech service in parts, so its length is bounded by the pieces it may have (visit.VISIT_PIECES).
# - DICTATION_PREROLL_MS and DICTATION_POSTROLL_MS: the rolls before a press and after a release, each 300-500 ms
#   (SPEC 3.2, V1-D-24), raised only within that range from the first doctor's counts (V1-D-12 (c)).
# - DICTATION_AUDIO_KEEP_DAYS: audio deleted this many days after the note is signed; DICTATION_UNSIGNED_KEEP_DAYS: an
#   unsigned dictation deleted this many days after its last change (D448's recorded defaults, his to change; DS-7).
# - DICTATION_PRINT_TIME_ZONE: the site's time zone: of a practice that has chosen none (studio.zones, DA-27) and of a
#   dictation started before one could. Its NAME is checked here; whether the image can load its data is asked before an
#   install (studio.zones.check_zones) and where a time is made (dictation.printzone, V1-D-3), never here: a missing zone
#   stops what would print a time, not the site.
# - DICTATION_VENDOR_DELETE: 'hold' (the default: no vendor copy is deleted without the owner's go) or 'delete'
#   (V1-D-22).
DICTATION = _env('DICTATION', 'off')
if DICTATION not in {'off', 'on'}:
    raise RuntimeError('CPT_STUDIO_DICTATION must be off or on.')
SPEECH_MODE = _env('SPEECH_MODE', 'disabled')
if SPEECH_MODE not in {'disabled', 'fake', 'replay', 'live'}:
    raise RuntimeError('CPT_STUDIO_SPEECH_MODE must be disabled, fake, replay or live.')
SPEECH_ENGINE = _env('SPEECH_ENGINE', 'scribe_v2_medical')
if SPEECH_ENGINE != 'scribe_v2_medical':
    raise RuntimeError('CPT_STUDIO_SPEECH_ENGINE must be scribe_v2_medical.')
SPEECH_CREDENTIALS_FILE = _env('SPEECH_CREDENTIALS_FILE', '')
SPEECH_REPLAY_DIR = _env('SPEECH_REPLAY_DIR', '')
SPEECH_FAKE_SCRIPT = _env('SPEECH_FAKE_SCRIPT', '')
SPEECH_AUTHORIZATION_REF = _env('SPEECH_AUTHORIZATION_REF', '')
NOTE_MODE = _env('NOTE_MODE', 'disabled')
if NOTE_MODE not in {'disabled', 'replay', 'live'}:
    raise RuntimeError('CPT_STUDIO_NOTE_MODE must be disabled, replay or live.')
NOTE_REPLAY_DIR = _env('NOTE_REPLAY_DIR', '')
NOTE_AUTHORIZATION_REF = _env('NOTE_AUTHORIZATION_REF', '')


def _dictation_amount(name, default):
    """An amount of US dollars from CPT_STUDIO_<name>, as it is written there, at least 0; else RuntimeError."""
    value = _env(name, default)
    try:
        allowed = Decimal(value).is_finite() and Decimal(value) >= 0
    except InvalidOperation:
        allowed = False
    if not allowed:
        raise RuntimeError(f'CPT_STUDIO_{name} must be a non-negative amount of US dollars.')
    return value


DICTATION_CEILING_USD = _dictation_amount('DICTATION_CEILING_USD', '3')
VISIT_CEILING_USD = _dictation_amount('VISIT_CEILING_USD', '12')


def _dictation_whole(name, default, low, high=None):
    """A whole number from CPT_STUDIO_<name>, ``low`` to ``high`` (no upper bound when None), else RuntimeError."""
    value = _env(name, default)
    if not (value.isascii() and value.isdigit()) or int(value) < low or (high is not None and int(value) > high):
        bound = f'from {low} to {high}' if high is not None else f'at least {low}'
        raise RuntimeError(f'CPT_STUDIO_{name} must be a whole number {bound}.')
    return int(value)


SPEECH_READ_TIMEOUT_SECONDS = _dictation_whole('SPEECH_READ_TIMEOUT_SECONDS', '300', 1)
CONCURRENT_DICTATIONS = _dictation_whole('CONCURRENT_DICTATIONS', '4', 1)
DICTATION_MAX_SECONDS = _dictation_whole('DICTATION_MAX_SECONDS', '900', 1)
VISIT_MAX_SECONDS = _dictation_whole('VISIT_MAX_SECONDS', '3600', 60, 5400)
DICTATION_PREROLL_MS = _dictation_whole('DICTATION_PREROLL_MS', '400', 300, 500)
DICTATION_POSTROLL_MS = _dictation_whole('DICTATION_POSTROLL_MS', '300', 300, 500)
DICTATION_AUDIO_KEEP_DAYS = _dictation_whole('DICTATION_AUDIO_KEEP_DAYS', '30', 1)
DICTATION_UNSIGNED_KEEP_DAYS = _dictation_whole('DICTATION_UNSIGNED_KEEP_DAYS', '30', 1)
DICTATION_PRINT_TIME_ZONE = _env('DICTATION_PRINT_TIME_ZONE', 'America/Los_Angeles')
# An IANA name: one to three parts split by '/', each an ASCII letter then letters, digits, '_', '+' or '-' (so no
# '..', no empty part, no space), at most 64 characters. That is the import's whole check; the data is never loaded here.
_zone_parts = DICTATION_PRINT_TIME_ZONE.split('/')
if (len(DICTATION_PRINT_TIME_ZONE) > 64 or not DICTATION_PRINT_TIME_ZONE.isascii() or not 1 <= len(_zone_parts) <= 3
        or not all(part[:1].isalpha() and all(c.isalnum() or c in '_+-' for c in part) for part in _zone_parts)):
    raise RuntimeError('CPT_STUDIO_DICTATION_PRINT_TIME_ZONE must be a time zone name such as America/Los_Angeles.')
DICTATION_VENDOR_DELETE = _env('DICTATION_VENDOR_DELETE', 'hold')
if DICTATION_VENDOR_DELETE not in {'hold', 'delete'}:
    raise RuntimeError('CPT_STUDIO_DICTATION_VENDOR_DELETE must be hold or delete.')

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {'console': {'class': 'logging.StreamHandler'}},
    'root': {'handlers': ['console'], 'level': 'INFO'},
    # Request logging can carry document titles in URLs; keep it at WARNING.
    'loggers': {'django.request': {'level': 'WARNING'}},
}
