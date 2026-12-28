"""Dictation Studio's records (lane F's contract commit; BUILD-PLAN 2.5, SPEC 3.2-3.11 as revision 5 amends them).

Every model of Dict-1 is here from lane F's first commit, so the other lanes build against one schema; a lane that needs
a field asks the lead, and lane F appends a nullable AddField migration (D-DB-8 (c)). Rules (SPEC DS-5, REV5 3):
- append-only rows sit on studio.models.ImmutableModel, which refuses an ORM update or delete; the sweeps and the
  disposal delete them with one raw SQL statement each, and nothing else deletes them;
- every foreign key is PROTECT: an ORM cascade would delete append-only rows behind ImmutableModel's back;
- a model whose id reaches a URL, a header, a file name or a client key has a UUID key (Dictation, DictationRun,
  NoteSignature, NoteFile); the rest keep DEFAULT_AUTO_FIELD, whose order is their insertion order;
- no `choices` on a set that may grow (as studio's Job.state has none): the constants below name today's values, and a
  new value needs no migration;
- a link to a house model has related_name '+', so no studio model gains an accessor;
- no field holds audio; text fields hold what the doctor dictated, typed or signed, and never reach a log, an audit row,
  a security event or an act's answer (ids and counts only).
"""
import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

from studio.models import ImmutableModel


class DictationAccess(ImmutableModel):
    """A practice's Dictation switch, one append-only row per act of `manage.py dictation_access` (SPEC 3.11, DS-4):
    the latest row of a practice decides (dictation.access.on_for); no row means off. `by` is the person the installer's
    --by named (a label, as the house's ruled acts record it); `reason_sha256` is the sha256 of the --reason-file's
    bytes (the reason itself stays in the act's folder, never in the database)."""
    workspace = models.ForeignKey('studio.Workspace', on_delete=models.PROTECT, related_name='+')
    on = models.BooleanField()
    by = models.CharField(max_length=120)
    reason_sha256 = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']


class Dictation(models.Model):
    """One dictation: started by its author in a practice, recorded in segments, transcribed, confirmed, written as a
    note draft, signed once (SPEC 3.2-3.9). Only its author reads or acts on it (DS-D-36). `typed` holds the Dictate
    screen's six typed fields as started (V1-D-3: patient, date of birth, date of service, place of service, insurance,
    referring clinician); an [Edit] of them is a NoteEdit, never a change here. `last_change_at` is the last write (a
    segment, a dictation's words confirmed or a visit's written down, an edit, a resolution; never a read): an unsigned
    dictation is deleted DICTATION_UNSIGNED_KEEP_DAYS after it (DS-7). The capture counts are V1-D-24's two numbers,
    sent at Finish.

    `choose_mode` says how the kind of document is chosen: by the doctor at the Dictate screen (DOCTOR, the database's own
    default too, so a row an older release inserts is one), or from what was said (AUTO, the page's first choice). An Auto
    dictation starts with no type (template_id '', version 0, sha256 ''), is `writing` while the hearing agent reads it
    (dictation.agents), and stops at CHOOSING only when that agent could not say; its type is stored once heard or
    chosen. A document no type of the library fits has template_id 'other'.

    `adds_to` makes it an addendum (library.ADDENDUM): a document of its own, dictated, read and signed as any other,
    that stands beside the signed document it names - the same doctor's in the same practice, never an addendum
    itself. That document never changes, and is never destroyed without its addenda (studio.disposal).

    `recorded_as` says what was recorded: the doctor's own dictation (DICTATED, the database's default too), or a whole
    visit, doctor and patient together (VISIT), which never changes after the start. Of a visit `agreed_at` is when the
    doctor confirmed that everybody in the room was asked and said yes, and `agreed_words` the name of the wording they
    confirmed; its recording stays in its segments (no WAV is built), and its transcript is the machine's alone.
    dictation.visit holds what is true of a visit and not of a dictation.

    `time_zone` is the practice's zone when it was started, by its name ('': the site's): every time and day shown,
    printed or told to an agent of this document is given in it, whatever the practice chooses later."""
    RECORDING, TRANSCRIBING, TRANSCRIBED, WRITING, REVIEW, SIGNED, FAILED = (
        'recording', 'transcribing', 'transcribed', 'writing', 'review', 'signed', 'failed')
    CHOOSING = 'choosing'  # Auto: the kind could not be heard, so the doctor chooses it
    STAND_IN = 'held'  # no dictation: what stands in for a deleted one while its runs are needed (sweeps.keep_runs)
    DOCTOR, AUTO = 'doctor', 'auto'  # choose_mode: who chooses the kind of document
    DICTATED, VISIT = 'dictation', 'visit'  # recorded_as: what was recorded
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace = models.ForeignKey('studio.Workspace', on_delete=models.PROTECT, related_name='+')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT, related_name='+')
    # the start's repeat key from the page: a repeated start answers the same dictation (lane A)
    client_key = models.UUIDField(editable=False)
    # the synthetic attestation, taken at start before any audio left the browser (SPEC 3.9)
    attested_at = models.DateTimeField()
    attested_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT, related_name='+')
    template_id = models.CharField(max_length=60)
    template_version = models.PositiveIntegerField()
    template_sha256 = models.CharField(max_length=64)
    # B2 (D777; migration 0007): NOT NULL with a DATABASE default, so an older release's insert, which names no mode, is
    # a doctor's (ops/install.py migration_verdict reads it safe)
    choose_mode = models.CharField(max_length=10, default=DOCTOR, db_default=DOCTOR)
    adds_to = models.ForeignKey('self', null=True, on_delete=models.PROTECT, related_name='addenda')
    # migration 0012, each null or with a DATABASE default, so an older release's insert is a dictation's
    recorded_as = models.CharField(max_length=10, default=DICTATED, db_default=DICTATED)
    agreed_at = models.DateTimeField(null=True)
    agreed_words = models.CharField(max_length=40, default='', db_default='')
    time_zone = models.CharField(max_length=64, default='', db_default='')  # migration 0013, likewise
    typed = models.JSONField(default=dict)
    state = models.CharField(max_length=20, default=RECORDING)
    failure_kind = models.CharField(max_length=30, blank=True)
    # getUserMedia's applied settings as the page read them back (SPEC 3.2; not PHI)
    mic_settings = models.JSONField(default=dict)
    # Finish: the segment count and byte total the page declared (lane A checks them against the rows)
    segment_count = models.PositiveIntegerField(null=True, blank=True)
    byte_total = models.BigIntegerField(null=True, blank=True)
    # V1-D-24, sent at Finish in X-Dictation-Capture: takes whose sample count is off their own clock plus their rolls
    # by more than 1%, and takes with 0.1% or more of their samples at full scale
    capture_drift_takes = models.PositiveIntegerField(null=True, blank=True)
    capture_clipped_takes = models.PositiveIntegerField(null=True, blank=True)
    # the one WAV the transcription job builds from the segments (lane W; dictation.audio_store), and its length
    wav_name = models.CharField(max_length=80, blank=True)
    wav_sha256 = models.CharField(max_length=64, blank=True)
    wav_size = models.BigIntegerField(null=True, blank=True)
    audio_ms = models.PositiveIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_change_at = models.DateTimeField(default=timezone.now)
    finished_at = models.DateTimeField(null=True, blank=True)
    signed_at = models.DateTimeField(null=True, blank=True)
    # when the audio sweep deleted the WAV of a signed dictation (DICTATION_AUDIO_KEEP_DAYS after signed_at)
    audio_deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['created_at']
        constraints = [models.UniqueConstraint(fields=['workspace', 'client_key'], name='dictation_one_client_key')]
        indexes = [
            models.Index(fields=['signed_at'], condition=Q(signed_at__isnull=False, audio_deleted_at__isnull=True),
                         name='dictation_audio_due'),
            models.Index(fields=['last_change_at'], condition=Q(signed_at__isnull=True), name='dictation_unsigned_due'),
        ]


class AudioSegment(models.Model):
    """One uploaded segment of raw 16 kHz mono PCM (SPEC 3.2-3.3): no audit row per segment (DS-D-48); the row keeps
    index, size and sha256 after a dictation's transcription job joins the segments into the WAV and removes their files
    (`removed_at`); a visit's files stay. `presses`, `prerolls` and `releases` are V1-D-24's sample offsets, digits and
    commas only, as the page sent them in X-Dictation-Presses, -Prerolls and -Releases (lane A refuses any other shape).
    `gap` stands on the first piece of each take of a visit, as the page sent it in X-Dictation-Gap: `paused:<seconds>`
    or `lost:<seconds>`, how long nothing was recorded before it and why (before the visit's first take only a loss);
    '' where nothing was missing, and on every other piece."""
    dictation = models.ForeignKey(Dictation, on_delete=models.PROTECT, related_name='segments')
    index = models.PositiveSmallIntegerField()
    client_key = models.UUIDField()
    size = models.PositiveIntegerField()
    sha256 = models.CharField(max_length=64)
    request_id = models.CharField(max_length=64, blank=True)
    stored_name = models.CharField(max_length=80)
    presses = models.TextField(blank=True)
    prerolls = models.TextField(blank=True)
    releases = models.TextField(blank=True)
    gap = models.CharField(max_length=16, default='', db_default='')
    created_at = models.DateTimeField(auto_now_add=True)
    removed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['dictation', 'index']
        constraints = [models.UniqueConstraint(fields=['dictation', 'index'], name='dictation_one_segment_index')]


class RecordingKey(ImmutableModel):
    """The key one dictation's recording - its segments and its WAV - is sealed with (dictation.recording_key), kept only
    wrapped by the practice's own key. Made at the recording's first seal, so none exists while FILES_ENCRYPTION is off;
    deleted with the recording, after which nothing left of it opens. No constraint in the database names the dictation:
    a release that does not know this table still deletes one."""
    dictation = models.OneToOneField(Dictation, on_delete=models.PROTECT, db_constraint=False, related_name='+')
    wrapped_key = models.BinaryField()
    created_at = models.DateTimeField(auto_now_add=True)


class DictationJob(models.Model):
    """A unit of the dictation loop's work: `transcribe` (join, send, parse: dictation.worker), or one step of the note's
    agents (dictation.agents.steps): `pick_type` hears which document it is, `write_note` writes it, `check_note` checks
    it against the dictation, `fix_note` corrects it. Claimed only by the dictation loop; the coder's claim never sees
    this table. `params` holds what the job needs beyond the dictation (the draft it reads, how many checks are left);
    `error` holds fixed words only; `result` a step's record (ids, kinds, booleans; for a document no type fits, the
    name the hearing agent gave that kind of document)."""
    TRANSCRIBE, PICK_TYPE, WRITE_NOTE = 'transcribe', 'pick_type', 'write_note'
    CHECK_NOTE, FIX_NOTE = 'check_note', 'fix_note'
    QUEUED, RUNNING, SUCCEEDED, FAILED, UNKNOWN, CANCELLED = (
        'queued', 'running', 'succeeded', 'failed', 'unknown', 'cancelled')
    TERMINAL = {SUCCEEDED, FAILED, UNKNOWN, CANCELLED}
    dictation = models.ForeignKey(Dictation, on_delete=models.PROTECT, related_name='jobs')
    kind = models.CharField(max_length=12)
    state = models.CharField(max_length=10, default=QUEUED)
    params = models.JSONField(default=dict)
    attempts = models.PositiveIntegerField(default=0)
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                     related_name='+')
    error = models.TextField(blank=True)
    result = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    beat_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['created_at']
        indexes = [models.Index(fields=['state', 'created_at'], name='dictation_job_claim')]


class DictationRun(models.Model):
    """One paid send, speech or note, reserved before any network traffic (SPEC 3.4's send discipline, copied from the
    coder's, studio/jobs.py `_send`). `request_body` is exactly what was (or would be) sent: a recording's bytes are named
    by their sha256 (`audio_sha256`), an agent's request stands whole, with what was said and the note in it;
    `response_bytes` is the vendor's answer as received. Money is whole units of $0.00000001 (DS-D-43): `worst_case_units`
    reserved, `cost_units` once priced. An `unknown` run blocks every new send of its dictation, though not of a recorded
    visit (ruling DA-21), until `dictation_reconcile` settles it (`reconciled_*`; `by` a label, as the installer's --by
    names a person). `purpose` is the kind of the job that sent it (DictationJob)."""
    TRANSCRIBE, PICK_TYPE, WRITE_NOTE = 'transcribe', 'pick_type', 'write_note'
    CHECK_NOTE, FIX_NOTE = 'check_note', 'fix_note'
    ELEVENLABS, ANTHROPIC = 'elevenlabs', 'anthropic'
    RESERVED, SENDING, SUCCEEDED, FAILED, UNKNOWN, NOT_SENT, CANCELLED = (
        'reserved', 'sending', 'succeeded', 'failed', 'unknown', 'not_sent', 'cancelled')
    TERMINAL = {SUCCEEDED, FAILED, UNKNOWN, NOT_SENT, CANCELLED}
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    dictation = models.ForeignKey(Dictation, on_delete=models.PROTECT, related_name='runs')
    job = models.ForeignKey(DictationJob, null=True, blank=True, on_delete=models.PROTECT, related_name='runs')
    purpose = models.CharField(max_length=12)
    account = models.CharField(max_length=20)
    state = models.CharField(max_length=10, default=RESERVED)
    sent = models.BooleanField(default=False)
    adapter_version = models.CharField(max_length=40, blank=True)
    request_sha256 = models.CharField(max_length=64)
    request_body = models.JSONField(default=dict)
    audio_sha256 = models.CharField(max_length=64, blank=True)
    text_sha256 = models.CharField(max_length=64, blank=True)
    requested_model = models.CharField(max_length=100, blank=True)
    returned_model = models.CharField(max_length=100, blank=True)
    authorization_ref = models.CharField(max_length=200, blank=True)
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                     related_name='+')
    worst_case_units = models.BigIntegerField(null=True, blank=True)
    worst_case_basis = models.CharField(max_length=200, blank=True)
    cost_units = models.BigIntegerField(null=True, blank=True)
    http_status = models.PositiveIntegerField(null=True, blank=True)
    response_sha256 = models.CharField(max_length=64, blank=True)
    response_bytes = models.BinaryField(blank=True, default=bytes)
    latency_ms = models.FloatField(null=True, blank=True)
    usage = models.JSONField(default=dict)
    usage_basis = models.CharField(max_length=200, blank=True)
    # the vendor's ids: ElevenLabs' transcription_id (what V1-D-22's queue names), a request id, a message id
    transcription_id = models.CharField(max_length=64, blank=True)
    provider_request_id = models.CharField(max_length=120, blank=True)
    response_id = models.CharField(max_length=140, blank=True)
    outcome = models.CharField(max_length=20, blank=True)
    hold_reason = models.CharField(max_length=20, blank=True)
    error = models.TextField(blank=True)
    # the vendor's duration more than 1,000 ms over ours: marked for the operator (SPEC 3.4 step 12)
    duration_mismatch = models.BooleanField(default=False)
    reused_from = models.ForeignKey('self', null=True, blank=True, on_delete=models.PROTECT, related_name='reuses')
    reconciled_by = models.CharField(max_length=120, blank=True)
    reconciled_at = models.DateTimeField(null=True, blank=True)
    reconciliation_note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['request_sha256'], name='dictation_run_request'),
            models.Index(fields=['created_at'], condition=Q(state__in=['sending', 'reserved']),
                         name='dictation_run_in_flight'),
        ]


class DictationHold(ImmutableModel):
    """A hold of one vendor account (`elevenlabs` or `anthropic`), set when a refusal means further sends would be
    refused until an operator acts (SPEC 3.4, DS-D-11; lane W): append-only, standing until a DictationHoldRelease
    names it. A speech hold stops speech sends only; an Anthropic hold stops note sends."""
    AUTH, QUOTA, PERMISSION, REFUSED = 'auth', 'quota', 'permission', 'refused'
    account = models.CharField(max_length=20)
    reason = models.CharField(max_length=20)
    http_status = models.PositiveIntegerField(null=True, blank=True)
    run = models.ForeignKey(DictationRun, on_delete=models.PROTECT, related_name='holds')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']


class DictationHoldRelease(ImmutableModel):
    """The end of one DictationHold, by `dictation_hold --release` with a note (lane W); the hold row stays."""
    hold = models.OneToOneField(DictationHold, on_delete=models.PROTECT, related_name='release')
    released_by = models.CharField(max_length=120)
    note = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)


class TranscriptVersion(ImmutableModel):
    """A transcript, stored once (SPEC 3.5): `machine` as the vendor answered (from `run`), shown character for
    character, never cleaned; `doctor` as the doctor confirmed it, canonical, segmented again. `sha256` is of its canonical
    JSON. `counts` holds counts only (words changed, plays), never text.

    A visit's is `machine` alone, made from several runs (`run` none) with no words kept: `segments` are its lines, each
    with the number of its voice, and `counts` also names where the recording broke off (dictation.visit.breaks: places,
    seconds and fixed words)."""
    MACHINE, DOCTOR = 'machine', 'doctor'
    dictation = models.ForeignKey(Dictation, on_delete=models.PROTECT, related_name='transcripts')
    kind = models.CharField(max_length=10)
    run = models.ForeignKey(DictationRun, null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    text = models.TextField()
    words = models.JSONField(default=list)
    segments = models.JSONField(default=list)
    sha256 = models.CharField(max_length=64)
    counts = models.JSONField(default=dict)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                   related_name='+')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']


class NoteDraft(models.Model):
    """A note of one transcript (a dictation's confirmed words, a visit's talk): `answer` is dictation.agents.note's
    stored form, never changed once made; what happens to it since is NoteEdit's. A newer draft replaces it
    (`replaced_at`). `run` is the send it was made from: an agent's that wrote or corrected it, or, where the doctor
    writes it themself (`answer.by_hand`), the transcription."""
    dictation = models.ForeignKey(Dictation, on_delete=models.PROTECT, related_name='drafts')
    run = models.ForeignKey(DictationRun, on_delete=models.PROTECT, related_name='+')
    transcript = models.ForeignKey(TranscriptVersion, on_delete=models.PROTECT, related_name='+')
    template_id = models.CharField(max_length=60)
    template_version = models.PositiveIntegerField()
    template_sha256 = models.CharField(max_length=64)
    answer = models.JSONField(default=dict)
    answer_sha256 = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)
    replaced_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['id']


class NoteEdit(ImmutableModel):
    """One thing that happened to a draft, appended (dictation.compose defines `op`): an act of the doctor's, or an
    agent's check of it (`created_by` none)."""
    draft = models.ForeignKey(NoteDraft, on_delete=models.PROTECT, related_name='edits')
    op = models.JSONField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                   related_name='+')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']


class NoteDecision(ImmutableModel):
    """Not written since the agents write and check the note (the owner's D1304): the table stays for the releases before
    them, which a switch-back would run."""
    PUT_BACK, LEAVE_OUT = 'put_back', 'leave_out'
    draft = models.ForeignKey(NoteDraft, on_delete=models.PROTECT, related_name='decisions')
    start = models.PositiveIntegerField()
    end = models.PositiveIntegerField()
    choice = models.CharField(max_length=24)
    data = models.JSONField(default=dict)
    decided_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                   related_name='+')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']


class PrintName(ImmutableModel):
    """The name to print of one doctor in one practice (V1-D-3): set by himself, stored normalised (NFC, white space
    runs as one space, ends stripped), append-only; the latest row of a membership is in force, and each signature
    records the row it printed. Its audit row holds ids only, never the name."""
    membership = models.ForeignKey('studio.Membership', on_delete=models.PROTECT, related_name='+')
    name = models.CharField(max_length=120)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']


class PracticeDetails(ImmutableModel):
    """What prints under a practice's name on the documents its doctors sign: the address (at most three lines, a line
    end between them), the phone and the fax, each '' where nothing prints (dictation.letterhead). Append-only;
    ``membership`` is the owner's who set them, and names the practice; the practice's latest row is in force, and each
    signature records the row it printed. Its audit row holds ids only."""
    membership = models.ForeignKey('studio.Membership', on_delete=models.PROTECT, related_name='+')
    address = models.CharField(max_length=242, blank=True)
    phone = models.CharField(max_length=80, blank=True)
    fax = models.CharField(max_length=80, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']


class NoteSignature(ImmutableModel):
    """A dictation's one signature (SPEC 3.9, DS-24): the draft signed, the PrintName row it printed, the signed text
    (note-text@1, signature line included; the text CPT Studio codes, N13) and its sha256, and the sha256 the page
    showed (N12)."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    dictation = models.OneToOneField(Dictation, on_delete=models.PROTECT, related_name='signature')
    draft = models.ForeignKey(NoteDraft, on_delete=models.PROTECT, related_name='+')
    print_name = models.ForeignKey(PrintName, on_delete=models.PROTECT, related_name='+')
    text = models.TextField(blank=True)
    text_sha256 = models.CharField(max_length=64)
    shown_sha256 = models.CharField(max_length=64)
    signed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='+')
    # the doctor's passkey that approved this drawing (dictation.passkeys); null where the signature asked for none
    passkey = models.ForeignKey('studio.SecondFactorCredential', on_delete=models.PROTECT, null=True, related_name='+')
    # the letterhead's details it printed; null where the practice had set none
    practice_details = models.ForeignKey(PracticeDetails, on_delete=models.PROTECT, null=True, related_name='+')
    signed_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)


class NoteFile(ImmutableModel):
    """One printed file of a signature, `pdf` or `docx`, made once inside the signing transaction (SPEC 3.8): its bytes
    are a file in the dictation's folder (dictation.audio_store.store_note_file, sealed while FILES_ENCRYPTION is on),
    `stored_name` its name there; `download_name` the generic name a download carries; `sha256` and `size` the
    plaintext's."""
    PDF, DOCX = 'pdf', 'docx'
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    signature = models.ForeignKey(NoteSignature, on_delete=models.PROTECT, related_name='files')
    fmt = models.CharField(max_length=4)
    stored_name = models.CharField(max_length=80)
    download_name = models.CharField(max_length=80)
    sha256 = models.CharField(max_length=64)
    size = models.PositiveIntegerField()
    renderer_version = models.CharField(max_length=40)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['signature', 'fmt'], name='dictation_one_file_per_format')]


class VendorCopyDeletion(ImmutableModel):
    """V1-D-22's queue of the vendor's copies, append-only and never deleted (a disposal keeps it, as it keeps audit
    rows): one row per speech run that holds a `transcription_id`, written in the transaction that deletes our audio
    (the sweeps, Discard, the disposal; of a send that is out at a Discard, once it has ended), or a row marked `no_id`
    for a send whose copy we cannot name (written by the worker alone). `workspace_id`, `dictation_id` and `run_id` are
    plain UUIDs, never keys: the rows they name are deleted and these stay. Done once, by a VendorCopyDeletionDone row."""
    SWEEP, DISCARD, DISPOSAL, WORKER = 'sweep', 'discard', 'disposal', 'worker'
    account = models.CharField(max_length=20)
    transcription_id = models.CharField(max_length=64, blank=True)
    no_id = models.BooleanField(default=False)
    workspace_id = models.UUIDField()
    dictation_id = models.UUIDField()
    run_id = models.UUIDField(null=True, blank=True)
    origin = models.CharField(max_length=20)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']
        constraints = [models.UniqueConstraint(fields=['run_id'], name='dictation_one_copy_row_per_run')]
        indexes = [models.Index(fields=['workspace_id'], name='dictation_copy_workspace'),
                   models.Index(fields=['dictation_id'], name='dictation_copy_dictation')]


class VendorCopyDeletionDone(ImmutableModel):
    """The vendor's answer to one queue row's delete (lane W's drain, under DICTATION_VENDOR_DELETE == 'delete')."""
    queue = models.OneToOneField(VendorCopyDeletion, on_delete=models.PROTECT, related_name='done')
    http_status = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)


class DictationLink(ImmutableModel):
    """The document a signed dictation became (SPEC 3.9 step 6): the revision intake.create_encounter made inside the
    signing transaction, whose pasted text equals the signed text (`text_sha256`). An addendum's says that the codes of
    the document its first document became are made with it: the later revision it first came in with, whose pasted text
    holds its signed text after that document's (handoff.code_with_addenda). PROTECT, so neither a disposal nor an older
    pair can remove that revision while this row names it."""
    dictation = models.OneToOneField(Dictation, on_delete=models.PROTECT, related_name='link')
    signature = models.OneToOneField(NoteSignature, on_delete=models.PROTECT, related_name='link')
    revision = models.ForeignKey('studio.SourceRevision', on_delete=models.PROTECT, related_name='+')
    text_sha256 = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)
