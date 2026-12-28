"""Persistent state for CPT Studio. See ARCHITECTURE.md section 4.

Immutable rows refuse updates and deletes through the ORM; a correction is a
new row. Bulk ``QuerySet.update()``/``delete()`` on immutable models is refused
by their manager, so the guard cannot be bypassed by accident.
"""
import uuid

from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q
from django.db.models.functions import Upper


DECISION_SEQUENCE = 'studio_decision_sequence'


class ImmutableQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise ValidationError(f'{self.model.__name__} rows are immutable; write a new row instead.')

    def delete(self):
        raise ValidationError(f'{self.model.__name__} rows are immutable and cannot be deleted.')


class ImmutableModel(models.Model):
    objects = ImmutableQuerySet.as_manager()

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError(f'{type(self).__name__} rows are immutable; write a new row instead.')
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError(f'{type(self).__name__} rows are immutable and cannot be deleted.')


class UniqueIndex(models.Index):
    """A UNIQUE index, added by AddIndex (P5 FLOW, 2026-11-03). Django's Index has no unique form and a UniqueConstraint
    is an AddConstraint, which the installer's migration gate refuses on an existing table (ops/install.py
    migration_verdict: it can refuse an older revision's rows). Used only as a partial index over a column no older
    revision writes (its rows hold NULL there, and NULL is outside the index), so no older revision's insert or update is
    ever refused by it."""
    UNIQUE_SQL = 'CREATE UNIQUE INDEX %(name)s ON %(table)s (%(columns)s)%(include)s%(condition)s'

    def create_sql(self, model, schema_editor, using='', **kwargs):
        kwargs['sql'] = self.UNIQUE_SQL
        return super().create_sql(model, schema_editor, using=using, **kwargs)


class User(AbstractUser):
    HUMAN, AGENT = 'human', 'agent'
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    actor_kind = models.CharField(max_length=8, choices=[(HUMAN, 'Human'), (AGENT, 'Automated agent')], default=HUMAN)
    display_name = models.CharField(max_length=120, blank=True)
    # Release 1, B4: when a password staff set (the console's add-person and reset, provisioning, the ruled act) must
    # be replaced by its owner - the clock of STAFF_PASSWORD_UNUSED_SECONDS starts here - and when the owner last chose
    # one. Both nullable with no database default (migration 0017), so an older release's rows leave them NULL.
    password_change_required_at = models.DateTimeField(null=True, blank=True)
    password_changed_at = models.DateTimeField(null=True, blank=True)

    def label(self):
        name = self.display_name or self.get_username()
        if self.actor_kind == self.AGENT:
            return f'{name} (automated agent)'
        return name


class Category(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=80)
    profiles_version = models.CharField(max_length=40)

    def __str__(self):
        return self.name


class Workspace(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=120)
    category = models.ForeignKey(Category, on_delete=models.PROTECT)
    synthetic_only = models.BooleanField(default=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    # Release 1, D1: when the practice was closed (dispose --close): no new upload or coding, reading stays on. Nullable
    # with no database default (migration 0017), so an older release's rows leave it NULL.
    closed_at = models.DateTimeField(null=True, blank=True)
    # D572 (migration 0030): the specialties this practice codes beside its first (``category``, which stays: an
    # earlier release reads only it). A list of category slugs (settings.SPECIALTY_SLUGS), in the order added, never
    # the first's, never twice; NULL: the first only. Written by studio.specialty.change alone (the console's act); read
    # with the workspace row, so no statement reads it (customer.session_json's three, tests/test_r2_viewer.py).
    # Nullable with no database default, so release 4.1's inserts (console.create_workspace, provision) leave it NULL.
    added_specialties = models.JSONField(null=True, blank=True)
    # DA-27 (migration 0034): the time zone the practice chose, by its name (studio.zones.ZONES); NULL: the site's
    # (settings.DICTATION_PRINT_TIME_ZONE). Read with the workspace row (zones.name_of), as added_specialties is, and
    # nullable with no database default for the same reason.
    time_zone = models.CharField(max_length=64, null=True, blank=True)

    def __str__(self):
        return self.name


class Membership(models.Model):
    OWNER, REVIEWER, VIEWER = 'owner', 'reviewer', 'viewer'
    ROLES = [(OWNER, 'Owner'), (REVIEWER, 'Reviewer'), (VIEWER, 'Viewer')]
    user = models.ForeignKey(User, on_delete=models.PROTECT, related_name='memberships')
    workspace = models.ForeignKey(Workspace, on_delete=models.PROTECT, related_name='memberships')
    role = models.CharField(max_length=10, choices=ROLES)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['user', 'workspace'], name='one_membership_per_workspace')]

    @property
    def can_review(self):
        return self.active and self.role in {self.OWNER, self.REVIEWER}


class Encounter(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace = models.ForeignKey(Workspace, on_delete=models.PROTECT, related_name='encounters')
    title = models.CharField(max_length=160)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='+')
    created_at = models.DateTimeField(auto_now_add=True)
    current_revision = models.ForeignKey('SourceRevision', null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    current_context = models.ForeignKey('EncounterContext', null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    current_assessment = models.ForeignKey('Assessment', null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    # Encounter metadata supplied by members (service date, setting, billing
    # context). Copied into every EncounterContext snapshot; never clinical facts.
    user_values = models.JSONField(default=dict)
    # A member's Stop. While set, no stage of this encounter starts and nothing is
    # sent; a member action that asks for processing again clears it.
    stopped_at = models.DateTimeField(null=True, blank=True)
    stopped_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    # Derived list state, recomputed by review.refresh_state(); never authoritative.
    state = models.CharField(max_length=32, default='processing')
    updated_at = models.DateTimeField(auto_now=True)
    # The upload attempt's key the page generated (P5 FLOW, 2026-11-03): a repeated POST of the same attempt by the same
    # member answers with this encounter instead of making a second one (intake.find_upload). Null for rows made before
    # it existed and for uploads that sent none; unique per member where set.
    client_key = models.UUIDField(null=True, blank=True, editable=False)
    # Release 1, D1: when the document's PHI was destroyed; the row stays as the tombstone the audit rows still name.
    # Nullable with no database default (migration 0017), so an older release's rows leave it NULL.
    destroyed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [UniqueIndex(fields=['created_by', 'client_key'], condition=Q(client_key__isnull=False),
                               name='studio_enc_upload_key_uniq'),
                   # release 2 (R2-19, R2-23; migration 0019): a practice's live documents newest first, all of them and
                   # those waiting on a member (studio.customer.QUEUE_STATES, which tests/test_models.py pins this to)
                   models.Index(fields=['workspace', 'created_at', 'id'], condition=Q(destroyed_at__isnull=True),
                                name='studio_enc_ws_time'),
                   models.Index(fields=['workspace', 'created_at', 'id'],
                                condition=Q(destroyed_at__isnull=True,
                                            state__in=['awaiting_answer', 'needs_review', 'ready']),
                                name='studio_enc_ws_queue')]


class SourceFile(ImmutableModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    encounter = models.ForeignKey(Encounter, on_delete=models.PROTECT, related_name='files')
    original_name = models.CharField(max_length=255)
    media_type = models.CharField(max_length=100)
    size = models.PositiveIntegerField()
    sha256 = models.CharField(max_length=64)
    storage_name = models.CharField(max_length=200, unique=True)
    uploaded_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='+')
    uploaded_at = models.DateTimeField(auto_now_add=True)


class SourceRevision(models.Model):
    UPLOAD, PASTE, ADDENDUM = 'upload', 'paste', 'addendum'
    PENDING, OK, PARTIAL, FAILED = 'pending', 'ok', 'partial', 'failed'
    EXTRACTION_FIELDS = ('extraction_status', 'extraction_method', 'text', 'text_sha256', 'pages',
                         'messages', 'ocr_pages', 'engine', 'extracted_at')
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    encounter = models.ForeignKey(Encounter, on_delete=models.PROTECT, related_name='revisions')
    number = models.PositiveIntegerField()
    kind = models.CharField(max_length=10, choices=[(UPLOAD, 'Upload'), (PASTE, 'Pasted text'), (ADDENDUM, 'Addendum')])
    source_file = models.ForeignKey(SourceFile, null=True, blank=True, on_delete=models.PROTECT, related_name='revisions')
    parent = models.ForeignKey('self', null=True, blank=True, on_delete=models.PROTECT, related_name='children')
    pasted_text = models.TextField(blank=True)  # PASTE: the text exactly as submitted
    addendum_text = models.TextField(blank=True)  # ADDENDUM: the appended documentation as submitted
    answers_clarification = models.ForeignKey('Clarification', null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    synthetic_attested_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='+')
    synthetic_attested_at = models.DateTimeField()
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='+')
    created_at = models.DateTimeField(auto_now_add=True)
    # Write-once extraction result: 'pending' until the extract stage records it.
    extraction_status = models.CharField(max_length=10, default=PENDING)
    extraction_method = models.CharField(max_length=20, blank=True)
    text = models.TextField(blank=True)
    text_sha256 = models.CharField(max_length=64, blank=True)
    pages = models.JSONField(default=list)
    messages = models.JSONField(default=list)
    ocr_pages = models.JSONField(default=list)
    engine = models.JSONField(default=dict)
    extracted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['encounter', 'number'], name='one_revision_number')]
        ordering = ['number']

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError('Source revisions are immutable; extraction is recorded once via record_extraction().')
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError('Source revisions cannot be deleted.')

    @classmethod
    def record_extraction(cls, revision_id, **fields):
        """Record the extraction result exactly once (pending -> final)."""
        unknown = set(fields) - set(cls.EXTRACTION_FIELDS)
        if unknown:
            raise ValidationError(f'Not extraction fields: {sorted(unknown)}')
        if fields.get('extraction_status') not in {cls.OK, cls.PARTIAL, cls.FAILED}:
            raise ValidationError('An extraction must finish as ok, partial or failed.')
        changed = models.QuerySet(cls).filter(pk=revision_id, extraction_status=cls.PENDING).update(**fields)
        if changed != 1:
            raise ValidationError('Extraction for this revision was already recorded.')


# legacy records; read by nothing in the coding path
class EncounterContext(ImmutableModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    encounter = models.ForeignKey(Encounter, on_delete=models.PROTECT, related_name='contexts')
    revision = models.ForeignKey(SourceRevision, on_delete=models.PROTECT, related_name='contexts')
    facts = models.JSONField()  # name -> {value, origin, evidence, note}
    user_values = models.JSONField(default=dict)  # metadata supplied by a member, never clinical facts
    version = models.CharField(max_length=40)
    sha256 = models.CharField(max_length=64)
    created_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    created_at = models.DateTimeField(auto_now_add=True)
    # The document's own service date fact BEFORE a member's value is merged in (gi.context.document_service_date_fact,
    # P5 FLOW), recorded when the context is made, so a screen can show the document's date beside the one a member
    # entered without reading the note's prose. Outside ``sha256``. Null for contexts made before it existed.
    document_date = models.JSONField(null=True, blank=True)
    # Gemini migration (FINAL 4.2, D6): the EventInventory a 'gemini-context@1' context was derived from, so which
    # inventory a stage reads is a stored fact of the context it carries (Job.context), never a lookup of the newest
    # inventory. Null on every legacy context. Nullable with no database default (migration 0014), so a context an older
    # release inserts leaves it NULL (ops/install.py migration_verdict: "nullable").
    event_inventory = models.ForeignKey('EventInventory', null=True, blank=True, on_delete=models.PROTECT,
                                        related_name='+')
    # FINAL-V2 amendment 1 (docs/gemini-migration/AMENDMENT-1.md 4.5, A5; adopted as DECISIONS D208): the earlier codes,
    # the Assessment the member was shown before the save or addendum this context was made for. It names them while
    # the update runs and is the base of "what changed" afterwards. Set at insert (jobs.record_derived_context's
    # ``earlier``, from analyze and from a context save), never after (the row is immutable), and outside ``sha256``.
    # NULL for an upload, for a first processing with nothing shown yet, for every context made before it existed, and
    # for any context an older release writes after a switch-back (it knows no such column). Nullable with no default of
    # any kind (migration 0015), so a context an older release inserts leaves it NULL (ops/install.py
    # migration_verdict: "nullable"). No reverse accessor ('+'): Assessment gains no attribute for it.
    earlier_assessment = models.ForeignKey('Assessment', null=True, blank=True, on_delete=models.PROTECT,
                                           related_name='+')


# legacy records; read by nothing in the coding path
class RoutingRun(ImmutableModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    revision = models.ForeignKey(SourceRevision, on_delete=models.PROTECT, related_name='routings')
    version = models.CharField(max_length=40)
    result = models.JSONField()
    sha256 = models.CharField(max_length=64)
    # The effective service date the revision was routed for (round 6 pipeline:0): nothing is sent to a provider for a
    # date its revision was never routed for. Null for rows recorded before the field existed.
    service_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class ProviderRun(models.Model):
    RESERVED, SENDING, SUCCEEDED, FAILED, UNKNOWN, NOT_SENT, CANCELLED = (
        'reserved', 'sending', 'succeeded', 'failed', 'unknown', 'not_sent', 'cancelled')
    TERMINAL = {SUCCEEDED, FAILED, UNKNOWN, NOT_SENT, CANCELLED}
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    encounter = models.ForeignKey(Encounter, on_delete=models.PROTECT, related_name='provider_runs')
    revision = models.ForeignKey(SourceRevision, on_delete=models.PROTECT, related_name='provider_runs')
    provider = models.CharField(max_length=20)
    adapter_version = models.CharField(max_length=40)
    request_sha256 = models.CharField(max_length=64)
    request_body = models.JSONField()  # exactly what was (or would be) sent; contains no credentials
    contexts = models.JSONField()
    state = models.CharField(max_length=10, default=RESERVED)
    sent = models.BooleanField(default=False)
    http_status = models.PositiveIntegerField(null=True, blank=True)
    provider_request_id = models.CharField(max_length=120, blank=True)
    response_sha256 = models.CharField(max_length=64, blank=True)  # of the original raw bytes
    response_bytes = models.BinaryField(blank=True, default=bytes)  # the provider's raw bytes, exactly as received
    latency_ms = models.FloatField(null=True, blank=True)
    usage = models.JSONField(default=dict)
    usage_basis = models.CharField(max_length=60, blank=True)
    error = models.TextField(blank=True)
    run_identity = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    authorization_ref = models.CharField(max_length=200, blank=True)
    requested_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    reused_from = models.ForeignKey('self', null=True, blank=True, on_delete=models.PROTECT, related_name='reuses')
    reconciled_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    reconciled_at = models.DateTimeField(null=True, blank=True)
    reconciliation_note = models.TextField(blank=True)
    # The service date the request was built with (null: none was sent). An
    # assessment pairs a run only with a context carrying this same date.
    service_date = models.DateField(null=True, blank=True)
    # 'primary': the revision's whole text; 'second_review': one bounded second request about documented services that
    # had no supported proposal, sent once per revision and service date (ARCHITECTURE 5.11). ``scope`` records what it
    # was for: the excerpt's offsets in the revision text and the unresolved items.
    # 'independent': a harness participant's (Astra, Fable) own reading of the revision (HARNESS.md 2), never Corti's.
    # 'peer_review': its phase-2 run, made after every first assessment was frozen (HARNESS.md 11.1)
    PRIMARY, SECOND_REVIEW, INDEPENDENT, PEER_REVIEW = 'primary', 'second_review', 'independent', 'peer_review'
    # scope['held'] of a run deliberately not sent: the service date is a member-vs-document conflict (jobs.stage_predict)
    HELD_MEMBER_DATE_CONFLICT = 'member_date_conflict'
    purpose = models.CharField(max_length=16, default=PRIMARY)
    scope = models.JSONField(default=dict, blank=True)
    # What was actually called and what answered (HARNESS.md 6); '' on rows recorded before the harness, and the models
    # are '' for Corti, whose API names none. response_id is the vendor's own object id (resp_..., msg_...).
    endpoint = models.CharField(max_length=200, blank=True, default='')
    requested_model = models.CharField(max_length=100, blank=True, default='')
    returned_model = models.CharField(max_length=100, blank=True, default='')
    response_id = models.CharField(max_length=140, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['created_at']
        indexes = [models.Index(fields=['provider', 'adapter_version', 'request_sha256']),
                   # release 2 (R2-23; migration 0020): a coding round's runs (scope -> 'round', the purposes of
                   # studio.jobs.PURPOSES), and the runs the sweep settles (SENDING, RESERVED); tests/test_models.py pins
                   # both literals to those names
                   models.Index(F('scope__round'), condition=Q(purpose__in=['coding_reader', 'coding_checker']),
                                name='studio_run_round'),
                   # release 3 (FEATURES-SPEC R3-11, R3-13; D-F-14; migration 0028): a round's runs of all four coding
                   # purposes - the reader's, the checker's, the document search's and its check's - while
                   # studio_run_round stays (the installer's gate refuses removing an index) and serves the lookups of
                   # the two that decide how a round ends; tests/test_models.py pins this literal too
                   models.Index(F('scope__round'), condition=Q(purpose__in=['coding_reader', 'coding_checker',
                                                                             'answer_finder', 'answer_checker']),
                                name='studio_run_round3'),
                   models.Index(fields=['created_at'], condition=Q(state__in=['sending', 'reserved']),
                                name='studio_run_in_flight')]


# legacy records; read by nothing in the coding path
class EventInventory(ImmutableModel):
    """Gemini migration (FINAL 4.1, D6): the one persisted reading of a revision's documented clinical events - Gemini's
    stored answer, read under ``interpretation_version`` and normalized and verified under ``inventory_version`` - that
    every new-path consumer reads (P6). Bound to its revision and to the Gemini ProviderRun whose stored bytes were
    read. A stored answer the reader refused keeps a row in state ``refused``, with empty events and the reason in
    ``verification`` (contract 4.5). A new ``inventory_version`` re-reads the same stored bytes into a new row beside
    the first, with no new request, which is why both versions and the run are in the unique key. Append-only."""
    READ, REFUSED = 'read', 'refused'
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    # tenancy: scoped by encounter__workspace, as every reuse lookup is
    encounter = models.ForeignKey(Encounter, on_delete=models.PROTECT, related_name='event_inventories')
    revision = models.ForeignKey(SourceRevision, on_delete=models.PROTECT, related_name='event_inventories')
    provider_run = models.ForeignKey(ProviderRun, on_delete=models.PROTECT, related_name='event_inventories')
    # Design v2 (docs/gemini-migration/FINAL-V2.md 6.3, migration 0015): the appraisal ProviderRun (pass 2, purpose
    # 'appraisal') whose verdicts a gemini-events@2 inventory settled; provider_run stays pass 1's. NULL on every v1 row
    # and on a v2 row that records a refused pass-1 answer (no pass 2 ran); a refused or unhealthy pass-2 answer is
    # recorded on its ProviderRun and the stage, never as a row, so the unique key below is unchanged. Nullable with no
    # default of any kind, so a row an older release inserts leaves it NULL (ops/install.py migration_verdict:
    # "nullable"). interpretation.store.BINDINGS_V2 names it, so a v2 row's sha256 binds both runs.
    appraisal_run = models.ForeignKey(ProviderRun, on_delete=models.PROTECT, null=True, related_name='+')
    interpretation_version = models.CharField(max_length=40)  # gemini-events@1: the prompt, schema and read rules
    inventory_version = models.CharField(max_length=40)  # gemini-inventory@1: normalization, verification, lexicons
    text_sha256 = models.CharField(max_length=64)  # the revision text the request was built from (checked on read)
    request_sha256 = models.CharField(max_length=64)  # copied from the run
    response_sha256 = models.CharField(max_length=64)  # copied from the run; re-checked against its stored bytes
    state = models.CharField(max_length=12)  # read | refused
    events = models.JSONField()  # {passages, lesions, events, relations} (contract 4.3, as FINAL 5 corrects it)
    encounter_facts = models.JSONField()
    open_questions = models.JSONField()
    verification = models.JSONField()  # the D22 evidence of this reading: counts, reasons, discarded items, problems
    sha256 = models.CharField(max_length=64)  # types.sha256_json over everything above but id and created_at
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']
        constraints = [models.UniqueConstraint(
            fields=['revision', 'interpretation_version', 'inventory_version', 'provider_run'],
            name='one_inventory_per_revision_versions_run')]
        indexes = [models.Index(fields=['revision', 'interpretation_version', 'inventory_version'],
                                name='studio_inventory_versions')]


# legacy records; read by nothing in the coding path
class Assessment(ImmutableModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    encounter = models.ForeignKey(Encounter, on_delete=models.PROTECT, related_name='assessments')
    revision = models.ForeignKey(SourceRevision, on_delete=models.PROTECT, related_name='assessments')
    context = models.ForeignKey(EncounterContext, on_delete=models.PROTECT, related_name='assessments')
    routing = models.ForeignKey(RoutingRun, on_delete=models.PROTECT, related_name='assessments')
    provider_run = models.ForeignKey(ProviderRun, null=True, blank=True, on_delete=models.PROTECT, related_name='assessments')
    # The bounded second review whose proposals this assessment also read (null: none).
    second_run = models.ForeignKey(ProviderRun, null=True, blank=True, on_delete=models.PROTECT,
                                   related_name='second_assessments')
    profiles_version = models.CharField(max_length=40)
    engine_version = models.CharField(max_length=40)
    reference_sources = models.JSONField(default=list)
    encounter_checks = models.JSONField(default=list)
    unsupported = models.JSONField(default=list)
    summary = models.JSONField(default=dict)
    services = models.JSONField(default=dict)  # the documented-service inventory (gi/services.py)
    completeness = models.JSONField(default=dict)  # coding completeness, unresolved and bundled items (reconcile.py)
    # HARNESS.md 6: one entry per harness participant (state, run, models, refusal reason, unverified quotes) and the
    # reference retrieval traces. Both are recorded beside the engine's result, outside its sha256, so an assessment with
    # no participant configured is the engine's result exactly (I1). Neither decides whether an identical re-assessment
    # is the recorded one: _same_assessment reads only the participant runs the entries name (HARNESS.md 9, I1).
    participants = models.JSONField(default=list)
    retrieval = models.JSONField(default=list)
    sha256 = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)
    # Gemini migration (FINAL 4.2, D6, D22): the EventInventory a new-path assessment was made from, set at insert; and
    # ``interpretation``, the operator record of how it was made (the engine and both interpretation versions, the
    # inventory id and sha256, the Gemini run, the context, member_date_state, the sentinel's count), which is outside
    # ``sha256`` like ``participants`` and ``retrieval``. Both are null on every legacy assessment. Nullable with no
    # database default (migration 0014), so a row an older release inserts leaves them NULL (ops/install.py
    # migration_verdict: "nullable").
    event_inventory = models.ForeignKey(EventInventory, null=True, blank=True, on_delete=models.PROTECT,
                                        related_name='+')
    interpretation = models.JSONField(null=True, blank=True)

    class Meta:
        ordering = ['created_at']


# legacy records; read by nothing in the coding path
class Proposal(ImmutableModel):
    SELECTED, ALTERNATIVE, EXCLUDED = 'selected', 'alternative', 'excluded'
    READY, NEEDS_CLARIFICATION, STATUS_EXCLUDED, INFORMATIONAL = 'ready', 'needs_clarification', 'excluded', 'informational'
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    assessment = models.ForeignKey(Assessment, on_delete=models.PROTECT, related_name='proposals')
    key = models.CharField(max_length=40)
    bucket = models.CharField(max_length=12)  # selected | alternative | excluded
    code = models.CharField(max_length=10)
    code_kind = models.CharField(max_length=12)
    family = models.CharField(max_length=40)
    profile_version = models.CharField(max_length=40)
    status = models.CharField(max_length=24)
    exclusion_reason = models.TextField(blank=True)
    reinstatable = models.BooleanField(default=False)
    provider_display = models.TextField(blank=True)  # untrusted; diagnostics only
    evidence = models.JSONField(default=list)
    rationale = models.TextField(blank=True)
    checks = models.JSONField(default=list)
    modifier_considerations = models.JSONField(default=list)
    units = models.PositiveIntegerField(default=1)
    fingerprint = models.CharField(max_length=64)
    position = models.PositiveIntegerField(default=0)
    support = models.JSONField(default=dict)  # the documented service and act it was matched to, and passage support

    class Meta:
        ordering = ['position']
        constraints = [models.UniqueConstraint(fields=['assessment', 'key'], name='one_proposal_key_per_assessment')]


# legacy records; read by nothing in the coding path
class Clarification(models.Model):
    OPEN, ANSWERED, WITHDRAWN = 'open', 'answered', 'withdrawn'
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    encounter = models.ForeignKey(Encounter, on_delete=models.PROTECT, related_name='clarifications')
    assessment = models.ForeignKey(Assessment, on_delete=models.PROTECT, related_name='clarifications')
    proposal = models.ForeignKey(Proposal, null=True, blank=True, on_delete=models.PROTECT, related_name='clarifications')
    scope = models.CharField(max_length=10)  # encounter | service | proposal
    family = models.CharField(max_length=40, blank=True)
    fact = models.CharField(max_length=40)
    question = models.TextField()
    reason = models.TextField()
    state = models.CharField(max_length=10, default=OPEN)
    answered_by_revision = models.ForeignKey(SourceRevision, null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    # Completion repair (2026-11-06, U11): the member's answer this question was closed with (state ANSWERED) - by the
    # assessment that read the answer (engine._MemberAnswers), and on the assessment whose question the member answered.
    # Null for any other state, and for a question an addendum answered (answered_by_revision). Nullable, so a row an
    # older release inserts leaves it NULL (ops/install.py migration_verdict).
    answer = models.ForeignKey('MemberAnswer', null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']


# legacy records; read by nothing in the coding path
class FindingConfirmation(ImmutableModel):
    """A reviewer-confirmed answer to an open question (HARNESS.md 11.3): the passage a participant located, accepted by
    an owner or reviewer with an attestation. Append-only and bound to its revision: a new revision's assessment never
    reads it. The service date never comes this way (it enters through the context as the member's date)."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    encounter = models.ForeignKey(Encounter, on_delete=models.PROTECT, related_name='finding_confirmations')
    revision = models.ForeignKey(SourceRevision, on_delete=models.PROTECT, related_name='finding_confirmations')
    clarification = models.ForeignKey(Clarification, on_delete=models.PROTECT, related_name='confirmations')
    scope = models.CharField(max_length=12)  # service | proposal
    fact = models.CharField(max_length=40)
    family = models.CharField(max_length=40)
    proposal_key = models.CharField(max_length=40, blank=True)
    value = models.CharField(max_length=200)
    spans = models.JSONField()  # [{start, end, text, page}]: exact slices of the revision text
    located_by = models.JSONField(default=list)  # the participants whose quote it was
    runs = models.JSONField(default=list)  # their run ids
    confirmed_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='+')
    attestation = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']


# legacy records; read by nothing in the coding path
class Decision(ImmutableModel):
    APPROVE, REJECT, REINSTATE, REVOKE, CONFIRM = 'approve', 'reject', 'reinstate', 'revoke', 'confirm'
    ACTIONS = [(APPROVE, 'Approve'), (REJECT, 'Reject'), (REINSTATE, 'Reinstate for review'), (REVOKE, 'Revoke decision'),
               (CONFIRM, 'Confirm exclusion')]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    encounter = models.ForeignKey(Encounter, on_delete=models.PROTECT, related_name='decisions')
    assessment = models.ForeignKey(Assessment, on_delete=models.PROTECT, related_name='decisions')
    revision = models.ForeignKey(SourceRevision, on_delete=models.PROTECT, related_name='decisions')
    proposal = models.ForeignKey(Proposal, on_delete=models.PROTECT, related_name='decisions')
    action = models.CharField(max_length=10, choices=ACTIONS)
    note = models.TextField(blank=True)
    reviewer = models.ForeignKey(User, on_delete=models.PROTECT, related_name='+')
    reviewer_kind = models.CharField(max_length=8)
    acknowledgement = models.TextField(blank=True)
    # CORE-UX-DESIGN.md 4 (P3): the reviewer's ONE chosen modifier on an approval ('59' or 'XS'), only where the review
    # overlay offers a separate-lesion modifier review (review.record_decision); [] otherwise. Never prefilled, never
    # both, never a free list. Carried with the decision (review._carry_decisions).
    modifiers = models.JSONField(default=list)
    profile_version = models.CharField(max_length=40)
    proposal_fingerprint = models.CharField(max_length=64)
    carried_from = models.ForeignKey('self', null=True, blank=True, on_delete=models.PROTECT, related_name='carries')
    # Recording order, assigned by a database sequence at insert. Every writer
    # holds the encounter row lock, so for one encounter a later decision always
    # has a larger number, whatever the wall clock says. created_at is display only.
    sequence = models.BigIntegerField(
        db_default=models.Func(models.Value(DECISION_SEQUENCE), function='nextval'), unique=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['sequence']


# legacy records; read by nothing in the coding path
class DecisionInvalidation(ImmutableModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    decision = models.OneToOneField(Decision, on_delete=models.PROTECT, related_name='invalidation')
    reason = models.TextField()
    by_revision = models.ForeignKey(SourceRevision, null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    by_context = models.ForeignKey(EncounterContext, null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    created_at = models.DateTimeField(auto_now_add=True)


# legacy records; read by nothing in the coding path
class MemberAnswer(ImmutableModel):
    """A member's answer to a detail CPT Studio asked (directive section 4; P5 FLOW, 2026-11-03): that it is not
    documented, or that the member cannot confirm it. Bound to its revision and to the question it answered - the code,
    family and fact it was asked of and that question's fingerprint (``question``; studio.validation.questions) - never to
    a clarification row or a proposal key, which every re-assessment makes anew. A later assessment applies it only
    where it asks the same question (completion repair 2026-11-06, U11); otherwise it is kept and shown as an earlier
    answer. It is what a member said, never clinical documentation: it never enters the document text, a provider request
    or an addendum, and it approves nothing. Append-only; a MemberAnswerRevocation withdraws it."""
    NOT_DOCUMENTED, CANNOT_CONFIRM = 'not_documented', 'cannot_confirm'
    VALUES = [(NOT_DOCUMENTED, 'Not documented'), (CANNOT_CONFIRM, 'Cannot confirm')]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    encounter = models.ForeignKey(Encounter, on_delete=models.PROTECT, related_name='member_answers')
    revision = models.ForeignKey(SourceRevision, on_delete=models.PROTECT, related_name='member_answers')
    # the assessment whose question the member answered (provenance: the answer binds to the question it answered)
    assessment = models.ForeignKey('Assessment', on_delete=models.PROTECT, related_name='+')
    fact = models.CharField(max_length=40)
    family = models.CharField(max_length=40, blank=True)
    code = models.CharField(max_length=10, blank=True)
    value = models.CharField(max_length=20, choices=VALUES)
    # Completion repair (2026-11-06, U11): the fingerprint of the question answered (questions.fingerprint, 64 hex). ''
    # for an answer recorded before answers carried one - given to the installed release's fixed prompt for its (code,
    # family, fact), which showed no passage - which binds by that key, as that release bound it (questions.bind;
    # refutation cycle 2). The database default keeps a row an older release inserts valid (ops/install.py
    # migration_verdict).
    question = models.CharField(max_length=64, blank=True, default='', db_default='')
    answered_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='+')
    answered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['answered_at']


# legacy records; read by nothing in the coding path
class MemberAnswerRevocation(ImmutableModel):
    """A member's answer withdrawn: by the member ('withdrawn'), or by a later answer to the same detail
    ('superseded'), so at most one answer to a detail ever stands and a withdrawn one is never resurrected."""
    WITHDRAWN, SUPERSEDED = 'withdrawn', 'superseded'
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    answer = models.OneToOneField(MemberAnswer, on_delete=models.PROTECT, related_name='revocation')
    reason = models.CharField(max_length=12, choices=[(WITHDRAWN, 'Withdrawn'), (SUPERSEDED, 'Superseded')])
    revoked_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='+')
    revoked_at = models.DateTimeField(auto_now_add=True)


class Job(models.Model):
    EXTRACT, ANALYZE, PREDICT, ASSESS, REVIEW2 = 'extract', 'analyze', 'predict', 'assess', 'review2'
    ASTRA, FABLE = 'astra', 'fable'  # the harness participants' stages (HARNESS.md 2), run after predict
    PARTICIPANT_KINDS = (ASTRA, FABLE)
    # harness@2 (HARNESS.md 11.1): each participant's peer review, after every first assessment is frozen
    ASTRA_PEER, FABLE_PEER = 'astra_peer', 'fable_peer'
    PEER_KINDS = (ASTRA_PEER, FABLE_PEER)
    QUEUED, RUNNING, SUCCEEDED, FAILED, UNKNOWN, CANCELLED = 'queued', 'running', 'succeeded', 'failed', 'unknown', 'cancelled'
    TERMINAL = {SUCCEEDED, FAILED, UNKNOWN, CANCELLED}
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    encounter = models.ForeignKey(Encounter, on_delete=models.PROTECT, related_name='jobs')
    revision = models.ForeignKey(SourceRevision, on_delete=models.PROTECT, related_name='jobs')
    context = models.ForeignKey(EncounterContext, null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    # The provider run an 'assess' job consumes (null: provider disabled or not run).
    provider_run = models.ForeignKey(ProviderRun, null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    kind = models.CharField(max_length=10)
    idempotency_key = models.CharField(max_length=200, unique=True)
    state = models.CharField(max_length=10, default=QUEUED)
    attempts = models.PositiveIntegerField(default=0)
    max_attempts = models.PositiveIntegerField(default=1)
    deadline_at = models.DateTimeField()
    requested_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    stop_requested_at = models.DateTimeField(null=True, blank=True)
    stop_requested_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    error = models.TextField(blank=True)
    result = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['created_at']
        indexes = [models.Index(fields=['state', 'created_at'])]


# legacy records; read by nothing in the coding path
class ReportArtifact(ImmutableModel):
    DRAFT, REVIEWED = 'draft', 'reviewed'
    # A customer report's approved export (cpt-studio-customer-report@1): approved items only (CORE-UX-DESIGN.md 5).
    APPROVED = 'approved'
    # Who an artifact is for. Every row recorded before this column existed names the review participants, so the
    # database default makes it an operator artifact without an ORM update (ImmutableModel is never involved), and a row
    # an older release inserts during a rollback is an operator artifact too (the safe direction). Customers download
    # only customer artifacts; operators download any, as stored.
    OPERATOR, CUSTOMER = 'operator', 'customer'
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    encounter = models.ForeignKey(Encounter, on_delete=models.PROTECT, related_name='reports')
    assessment = models.ForeignKey(Assessment, on_delete=models.PROTECT, related_name='reports')
    kind = models.CharField(max_length=10)
    fmt = models.CharField(max_length=4)
    filename = models.CharField(max_length=200)
    content = models.BinaryField()
    sha256 = models.CharField(max_length=64)
    snapshot_sha256 = models.CharField(max_length=64)
    generated_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='+')
    generated_at = models.DateTimeField(auto_now_add=True)
    audience = models.CharField(max_length=10, default=OPERATOR, db_default=OPERATOR)


class OperatorGrant(ImmutableModel):
    """A platform-operator grant (CORE-UX-DESIGN.md 5): the only thing that opens the operator diagnostics at /ops/. Held
    by a user, never conferred by a workspace role - a practice owner gains nothing from it. Append-only: recorded by
    the ``grant_operator`` management command (never over HTTP), ended by an OperatorRevocation row."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.PROTECT, related_name='operator_grants')
    reason = models.TextField()
    granted_by = models.CharField(max_length=120)  # the label of whoever ran the command (its own words)
    created_at = models.DateTimeField(auto_now_add=True)
    # Release 1, C3: the approval the grant rests on (for example a committed ruling's path) and the date it must be
    # reviewed by. Nullable with no database default (migration 0017): an older release's grants leave them NULL.
    authorization_ref = models.CharField(max_length=200, null=True, blank=True)
    review_by = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ['created_at']


class OperatorRevocation(ImmutableModel):
    """The end of one OperatorGrant, recorded by the ``revoke_operator`` management command; the grant row stays."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    grant = models.OneToOneField(OperatorGrant, on_delete=models.PROTECT, related_name='revocation')
    reason = models.TextField()
    revoked_by = models.CharField(max_length=120)
    created_at = models.DateTimeField(auto_now_add=True)


class InterpreterHold(ImmutableModel):
    """Gemini migration (FINAL 4.1 and 11, D11): the installation-wide interpreter hold, set when a Gemini answer means
    further requests would be refused or misread until an operator acts - an authentication or permission refusal, an
    exhausted daily or billing quota, a substituted model (FINAL 11.1; ADJUDICATION P-3 to P-5). While a hold stands no
    Gemini request is sent. Installation-wide, so it names no workspace. Shaped like OperatorGrant: append-only, and
    active until an InterpreterHoldRelease names it. ``reason`` is a plain column with no choices: the classification
    (interpretation.holds) owns its values, so a new one needs no migration (the installer's gate refuses
    AlterField)."""
    AUTH, PERMISSION, QUOTA, MODEL = 'auth', 'permission', 'quota', 'model'
    # AMENDMENT-2 1.5: a request of the version refused as invalid; the model declined to answer (request-bound)
    REFUSED, DECLINED = 'refused', 'declined'
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reason = models.CharField(max_length=20)
    http_status = models.PositiveIntegerField(null=True, blank=True)
    vendor_status = models.CharField(max_length=40, blank=True)  # the error body's error.status, as received
    violations = models.JSONField(default=list, blank=True)  # the google.rpc.QuotaFailure violations, as recorded
    # the Gemini run whose answer set the hold
    run = models.ForeignKey(ProviderRun, on_delete=models.PROTECT, related_name='interpreter_holds')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']


class InterpreterHoldRelease(ImmutableModel):
    """The end of one InterpreterHold, recorded by the ``interpreter_hold --release`` management command (FINAL 11.2);
    the hold row stays. Members then Resume."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hold = models.OneToOneField(InterpreterHold, on_delete=models.PROTECT, related_name='release')
    released_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='+')
    note = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)


# legacy records; read by nothing in the coding path
class ProviderHold(ImmutableModel):
    """FINAL-V2 amendment 1 (docs/gemini-migration/AMENDMENT-1.md 7.3, A16 and A20; adopted as DECISIONS D208): the
    installation-wide hold of one provider - Corti, Astra or Fable - set when a refusal of that provider means further
    requests would be refused until an operator acts: an authentication, permission, payment or quota refusal, by A20's
    one classification (studio.provider_holds reads the run's recorded HTTP status and ``sent``, never its error text).
    While a hold of a provider stands no request of that provider is sent by any encounter; a stored answer is still
    reused. Installation-wide, so it names no workspace and no encounter. Shaped like InterpreterHold: append-only, and
    standing until a ProviderHoldRelease names it. ``provider`` and ``reason`` are plain columns with no choices: the
    classification owns their values, so a new one needs no migration (the installer's gate refuses AlterField). One run
    sets at most one hold and a reuse of a run sets none; the classification's ``record`` keeps both, as
    interpretation.holds.record does for InterpreterHold."""
    AUTH, PERMISSION, QUOTA, REFUSED = 'auth', 'permission', 'quota', 'refused'  # REFUSED: a participant's other 4xx
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    provider = models.CharField(max_length=20)  # the ProviderRun.provider of the run that set it
    reason = models.CharField(max_length=20)
    http_status = models.PositiveIntegerField(null=True, blank=True)  # the refusal's status, as the run recorded it
    # the run whose recorded refusal set the hold (for Corti's token endpoint, the run recorded not sent)
    run = models.ForeignKey(ProviderRun, on_delete=models.PROTECT, related_name='provider_holds')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']


# legacy records; read by nothing in the coding path
class ProviderHoldRelease(ImmutableModel):
    """The end of one ProviderHold, recorded by the ``provider_hold --release <provider>`` management command
    (AMENDMENT-1.md 7.3: an operator, holding an operator grant, as for ``interpreter_hold``); the hold row stays.
    Shaped like InterpreterHoldRelease. After it the next member act sends the held request once."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hold = models.OneToOneField(ProviderHold, on_delete=models.PROTECT, related_name='release')
    released_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='+')
    note = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)


class AuditEvent(ImmutableModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace = models.ForeignKey(Workspace, on_delete=models.PROTECT, related_name='audit_events')
    encounter = models.ForeignKey(Encounter, null=True, blank=True, on_delete=models.PROTECT, related_name='audit_events')
    actor = models.ForeignKey(User, null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    actor_kind = models.CharField(max_length=8)  # human | agent | system
    event = models.CharField(max_length=60)
    data = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    # Release 1, C1: the request that caused the event - the client's address, the sign-in reference and nginx's
    # request id (studio.request_meta.request_fields). Rows the worker writes, and an older release's, leave them NULL
    # (migration 0017: nullable with no database default).
    client = models.CharField(max_length=64, null=True, blank=True)
    sign_in_ref = models.UUIDField(null=True, blank=True)
    request_id = models.CharField(max_length=64, null=True, blank=True)

    class Meta:
        ordering = ['created_at']


# CMS reference sources (ARCHITECTURE 5.5): read by the coding path only for the second check's CMS facts - release 3.2,
# D503: studio.reference.cms_facts and, ruling HE-1, hcpcs_codes, in a round coded with ICD-10 on and made with
# CMS_FACTS 'checker'
class ReferenceSource(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    key = models.CharField(max_length=60, unique=True)
    # cms-pfs | cms-mue-practitioner | cms-ptp-practitioner | cms-hcpcs-modifiers | cms-hcpcs-codes |
    # cms-anesthesia-base-units
    kind = models.CharField(max_length=40)
    publisher = models.CharField(max_length=120)
    title = models.CharField(max_length=200)
    release = models.CharField(max_length=60)
    url = models.URLField(max_length=400)
    sha256 = models.CharField(max_length=64)
    retrieved_at = models.DateTimeField()
    effective_start = models.DateField()
    effective_end = models.DateField()
    license_note = models.TextField()
    scope_note = models.TextField()
    row_count = models.PositiveIntegerField(default=0)
    loaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(effective_start__lte=models.F('effective_end')), name='reference_window_ordered')]


# CMS reference facts, keyed by code (a HCPCS Level II modifier's by the modifier; a PTP source's legend by a key no
# code has): read by the coding path only for the second check's CMS facts (release 3.2, D503:
# studio.reference.cms_facts; ruling HE-1: studio.reference.hcpcs_codes)
class ReferenceCodeFact(models.Model):
    id = models.BigAutoField(primary_key=True)
    source = models.ForeignKey(ReferenceSource, on_delete=models.PROTECT, related_name='facts')
    code = models.CharField(max_length=10)
    modifier = models.CharField(max_length=4, blank=True)
    facts = models.JSONField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=['source', 'code', 'modifier'], name='one_fact_row_per_code_modifier')]
        indexes = [models.Index(fields=['code'])]


# Release 3 (RELEASE-3 R3-2; D430, D-F-2, D-F-3): the official ICD-10-CM code lists, copied from the same CDC and CMS
# archives QuillMD verified, with the same pins, by CPT Studio's own importer (studio.reference.icd10cm_import) and read
# by studio.reference.icd10cm. Reference data: no PHI, and no path to an encounter, so neither disposal list holds them.
# An archive's URL is https on a cdc.gov or cms.gov host, as written (lower-case host; the constraint below and the
# importer read this one pattern).
ICD10CM_OFFICIAL_URL = r'^https://([a-z0-9-]+[.])*(cdc|cms)[.]gov/'


class DiagnosisRelease(ImmutableModel):
    """One installed ICD-10-CM release (R3-2): the official archive it came from (its URL, name, size and sha256), its two
    members - the codes file and the order file, each by its path in the archive and its sha256 -, its counts, and the
    days it can be in force: [effective_start, fiscal_year_end]. The release for a date of service is the one with the
    latest effective_start among those whose window holds the date (studio.reference.icd10cm.release_for), so an April
    update is a row of its own and the October row of its year ends the day before it without being rewritten. Written
    once, by the importer, never changed (ImmutableModel refuses an update and a delete)."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    version = models.CharField(max_length=60, unique=True)  # 'FY2026-October', 'FY2026-April', 'FY2027' (QuillMD's)
    fiscal_year = models.SmallIntegerField()
    effective_start = models.DateField()
    fiscal_year_end = models.DateField()  # 30 September of fiscal_year
    archive_url = models.CharField(max_length=400)
    archive_name = models.CharField(max_length=200)
    archive_size = models.PositiveIntegerField()
    archive_sha256 = models.CharField(max_length=64)
    codes_member = models.CharField(max_length=200)
    codes_sha256 = models.CharField(max_length=64)
    order_member = models.CharField(max_length=200)
    order_sha256 = models.CharField(max_length=64)
    valid_count = models.PositiveIntegerField()
    header_count = models.PositiveIntegerField()
    retrieved_at = models.DateTimeField()
    loaded_at = models.DateTimeField(auto_now_add=True)
    source_note = models.TextField()  # facts only: the publisher, and the page that states the dates; no permission

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(fiscal_year_end__year=F('fiscal_year'), fiscal_year_end__month=9,
                                               fiscal_year_end__day=30), name='icd10cm_release_fy_end'),
            models.CheckConstraint(condition=Q(effective_start__lte=F('fiscal_year_end')) & (
                Q(effective_start__year=F('fiscal_year') - 1, effective_start__month__gte=10)
                | Q(effective_start__year=F('fiscal_year'))), name='icd10cm_release_window'),
            models.CheckConstraint(condition=Q(archive_url__regex=ICD10CM_OFFICIAL_URL), name='icd10cm_release_host'),
            models.UniqueConstraint(fields=['fiscal_year', 'effective_start'], name='icd10cm_release_start'),
        ]


class DiagnosisCode(ImmutableModel):
    """One line of an installed release's order file (R3-2): the code dotted ('K21.00', the dot after the third
    character), whether it is valid for submission (the order file's flag 1) or a category header (flag 0), its order
    number and its two official titles. Bulk-created with its release by the importer; never updated or deleted
    (ImmutableModel), and its release is PROTECTed by it. UNIQUE (release, code) serves the lookup of written codes
    (its index leads with the release, so the foreign key needs none of its own); icd10cm_code_prefix serves the codes
    under a header by prefix (varchar_pattern_ops: the database's collation is not C)."""
    id = models.BigAutoField(primary_key=True)
    release = models.ForeignKey(DiagnosisRelease, on_delete=models.PROTECT, related_name='codes', db_index=False)
    code = models.CharField(max_length=8)
    valid = models.BooleanField()
    order_number = models.PositiveIntegerField()
    short_title = models.CharField(max_length=60)
    title = models.CharField(max_length=400)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['release', 'code'], name='icd10cm_code_once')]
        indexes = [models.Index(fields=['release', 'code'], opclasses=['uuid_ops', 'varchar_pattern_ops'],
                                name='icd10cm_code_prefix')]


# legacy records; read by nothing in the coding path
class ProviderExchange(models.Model):
    """One HTTP exchange of a participant run's tool loop (HARNESS.md 11.2): what was sent (stored form; a PDF original
    is named by sha256, never its bytes), what came back, exactly. A run's own request and response fields hold its first
    request and its final response; every turn is here."""
    id = models.BigAutoField(primary_key=True)
    run = models.ForeignKey(ProviderRun, on_delete=models.PROTECT, related_name='exchanges')
    turn = models.PositiveSmallIntegerField()  # 1-based
    request_body = models.JSONField()
    request_sha256 = models.CharField(max_length=64)
    state = models.CharField(max_length=10)  # succeeded | failed | unknown | not_sent
    http_status = models.PositiveIntegerField(null=True, blank=True)
    response_bytes = models.BinaryField(blank=True, default=bytes)
    response_sha256 = models.CharField(max_length=64, blank=True)
    latency_ms = models.FloatField(null=True, blank=True)
    usage = models.JSONField(default=dict)
    provider_request_id = models.CharField(max_length=120, blank=True)
    response_id = models.CharField(max_length=140, blank=True)
    error = models.TextField(blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['run', 'turn']
        constraints = [models.UniqueConstraint(fields=['run', 'turn'], name='one_exchange_per_run_turn')]


# legacy records; read by nothing in the coding path
class ToolCall(models.Model):
    """A reference tool call a participant made, as CPT Studio executed it (HARNESS.md 11.2): the tool trace. ``refs``
    lists every reference the result returned (passage keys and 'fact:<source>:<code>:<field>' refs), each dated by its
    source in ``result``; a participant's references_used is checked against these."""
    id = models.BigAutoField(primary_key=True)
    exchange = models.ForeignKey(ProviderExchange, on_delete=models.PROTECT, related_name='tool_calls')
    call_id = models.CharField(max_length=120)
    tool = models.CharField(max_length=40)
    arguments = models.JSONField()
    result = models.JSONField()
    result_sha256 = models.CharField(max_length=64)
    refs = models.JSONField(default=list)
    executed_at = models.DateTimeField()

    class Meta:
        ordering = ['exchange', 'id']
        constraints = [models.UniqueConstraint(fields=['exchange', 'call_id'], name='one_tool_call_per_exchange_id')]


# legacy records; read by nothing in the coding path
class PassageSource(models.Model):
    """A CMS document whose verbatim passages the harness retrieves (HARNESS.md 5). Kept apart from ReferenceSource,
    whose rows every lookup lists, so importing passages never changes an assessment's reference-source entries."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    key = models.CharField(max_length=60, unique=True)
    kind = models.CharField(max_length=40)  # cms-pfs-documentation | cms-ncci-policy-manual | cms-claims-manual
    publisher = models.CharField(max_length=120)
    title = models.CharField(max_length=200)
    release = models.CharField(max_length=60)
    url = models.URLField(max_length=400)
    sha256 = models.CharField(max_length=64)  # of the publisher's file the passages were read from
    retrieved_at = models.DateTimeField()
    effective_start = models.DateField()
    effective_end = models.DateField()
    license_note = models.TextField()
    scope_note = models.TextField()
    passage_count = models.PositiveIntegerField(default=0)
    loaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(effective_start__lte=models.F('effective_end')),
                                              name='passage_window_ordered')]


# legacy records; read by nothing in the coding path
class ReferencePassage(models.Model):
    """One verbatim passage of a PassageSource, with where it is (page, section) and the rule it states, keyed by what
    retrieval matches it on (topic, e.g. 'pfs.mult_proc' with value '3')."""
    id = models.BigAutoField(primary_key=True)
    source = models.ForeignKey(PassageSource, on_delete=models.PROTECT, related_name='passages')
    passage_key = models.CharField(max_length=80)
    section = models.CharField(max_length=200)
    page = models.CharField(max_length=20, blank=True)
    topic = models.CharField(max_length=60)
    topic_value = models.CharField(max_length=20, blank=True)
    text = models.TextField()
    sha256 = models.CharField(max_length=64)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['source', 'passage_key'], name='one_passage_key_per_source')]
        indexes = [models.Index(fields=['topic', 'topic_value'])]


class LoginAttemptQuerySet(models.QuerySet):
    """The bounded reads of sign-in rows (refutation round 1 of release 1, avail-5; B1 item 6: every read stops at its
    limit), each served by an index of migration 0018 however many rows one name holds.

    Each is a LIMIT 1 statement ORDER BY its index's own columns, in an order only that index - or only indexes that
    lead with the name - gives (refutation round 3 of release 1, rows-0): the planner multiplies a name's share of the
    table by an address's as if they were independent (or, for a name it is given row by row, takes the table's rows
    over the names' count), so where one name holds most rows a lookup looked like thousands of matches, and a scan that
    stops at the first - of the whole table, or of an index read by time - looked cheaper than the index; when nothing
    matched, that scan read every row. A plan that does not read the index in its order must now sort every matching
    row before its first, so the index serves the read whatever the rows' distribution. A value the order must not be
    a constant for is written as a one-value array (= ANY), which the planner does not fold into a constant. These
    statements read the table, not ``self``'s filters."""

    def latest_sign_ins(self, usernames) -> dict:
        """{username: the time of its latest successful sign-in} for each name in ``usernames`` that has one: its newest
        succeeded row alone, one index lookup a name (studio_login_name_signed_in) - what customer.last_sign_ins answers
        by aggregating every succeeded row of each name. Every name in ONE statement (refutation round 2 of release 1,
        phi-0: a query a name cost a round trip each), so the read costs one statement whatever the number of names
        and whatever the rows one name holds. Each name's lookup is ORDER BY the name, then the time (rows-0: ordered by
        time alone, a backward scan of studio_login_time read every row for a member who never signed in where one name
        held the rows), an order only an index that leads with the name gives."""
        from django.db import connections  # here: the one read in this module that names its connection
        names = sorted({str(name) for name in usernames})
        if not names:
            return {}
        database = connections[self.db]
        quote, meta = database.ops.quote_name, self.model._meta
        table = quote(meta.db_table)
        username, created_at, succeeded = (quote(meta.get_field(field).column)
                                           for field in ('username', 'created_at', 'succeeded'))
        with database.cursor() as cursor:
            cursor.execute(f'SELECT wanted.name, (SELECT attempt.{created_at} FROM {table} AS attempt '
                           f'WHERE attempt.{succeeded} AND attempt.{username} = ANY(ARRAY[wanted.name]) '
                           f'ORDER BY attempt.{username} DESC, attempt.{created_at} DESC LIMIT 1) '
                           f'FROM unnest(%s::text[]) AS wanted(name)', [names])
            return {name: last for name, last in cursor.fetchall() if last is not None}

    def signed_in_from(self, username, client_key, since, *, client='') -> bool:
        """Whether ``username`` signed in successfully from the client key ``client_key`` - an IPv4 address, or an IPv6
        address's /64 (studio.request_meta.client_key) - at or after ``since`` (``client``: the address the key was read
        from). However many times the name signed in (refutation round 2 of release 1, regression-1: a read of the
        name's newest 1,000 sign-ins left an older address out), each read is one LIMIT 1 statement whose first row in
        its partial index's order answers, so neither its cost nor its answer depends on how many rows the name holds or
        how the table's rows are spread (refutation round 3, rows-0: see the class):
        - a row release 1 writes carries its client's key (LoginAttempt.client_key): any address of the key - every
          address of an IPv6 /64 - is found (studio_login_name_key_ok). The name is one value and the key an array,
          ORDER BY the key, then the time: no other index gives that order;
        - a row an older revision wrote carries none, and is found by the texts the key is stored as (spellings_of):
          ``client`` itself, and an IPv4 key as nginx writes it, plain or IPv4-mapped - all of an IPv4 key's texts
          (studio_login_name_keyless, which holds those rows alone: no row release 1 writes enters it). The name is an
          array too, ORDER BY the name, the address, the time: an index that leads with the address
          (studio_login_client_time) gives no part of that order, and each that does leads with the name and holds every
          row studio_login_name_keyless holds. An IPv6 /64's other addresses are no list of texts, so an older
          revision's row is found by its own address only."""
        if not client_key:
            return False
        from django.db import connections  # here: as latest_sign_ins
        database = connections[self.db]
        quote, meta = database.ops.quote_name, self.model._meta
        table = quote(meta.db_table)
        column = {field: quote(meta.get_field(field).column)
                  for field in ('username', 'client', 'client_key', 'succeeded', 'created_at')}
        with database.cursor() as cursor:
            cursor.execute(f'SELECT 1 FROM {table} WHERE {column["username"]} = %s AND {column["client_key"]} = '
                           f'ANY(%s::text[]) AND {column["client_key"]} IS NOT NULL AND {column["succeeded"]} AND '
                           f'{column["created_at"]} >= %s ORDER BY {column["client_key"]}, {column["created_at"]} '
                           f'LIMIT 1', [str(username), [str(client_key)], since])
            if cursor.fetchone() is not None:
                return True
        spellings = [text for text in dict.fromkeys(self.model.spellings_of(client_key, client))
                     if self.model.key_of(text) == client_key]
        if not spellings:
            return False
        with database.cursor() as cursor:
            cursor.execute(f'SELECT 1 FROM {table} WHERE {column["username"]} = ANY(%s::text[]) AND {column["client"]} '
                           f'= ANY(%s::text[]) AND {column["client_key"]} IS NULL AND {column["succeeded"]} AND '
                           f'{column["created_at"]} >= %s ORDER BY {column["username"]}, {column["client"]}, '
                           f'{column["created_at"]} LIMIT 1', [[str(username)], spellings, since])
            return cursor.fetchone() is not None


class LoginAttempt(models.Model):
    # Release 1, B1: the door an attempt was made at (studio.request_meta.CPT or ADMIN) and its outcome. ``outcome`` is
    # a plain column with no choices, so a new outcome needs no migration (the installer's gate refuses AlterField).
    # ``succeeded`` stays, because the older release reads it: true only for SIGNED_IN.
    SIGNED_IN, SECOND_FACTOR_PENDING, SECOND_FACTOR_FAILED = 'signed_in', 'second_factor_pending', 'second_factor_failed'
    WRONG_PASSWORD, UNKNOWN_ACCOUNT, NO_ACCESS, PASSWORD_EXPIRED = (
        'wrong_password', 'unknown_account', 'no_access', 'password_expired')
    OUTCOMES = (SIGNED_IN, SECOND_FACTOR_PENDING, WRONG_PASSWORD, UNKNOWN_ACCOUNT, NO_ACCESS, PASSWORD_EXPIRED,
                SECOND_FACTOR_FAILED)
    id = models.BigAutoField(primary_key=True)
    username = models.CharField(max_length=150)
    client = models.CharField(max_length=64)
    succeeded = models.BooleanField()
    created_at = models.DateTimeField(auto_now_add=True)
    # Nullable with no database default (migration 0017): the rows an older release inserts leave them NULL, which the
    # new code reads as an attempt of unknown door and outcome.
    door = models.CharField(max_length=8, null=True, blank=True)
    outcome = models.CharField(max_length=24, null=True, blank=True)
    sign_in_ref = models.UUIDField(null=True, blank=True)  # the session's reference (request_meta.sign_in_ref)
    # The client's key (key_of: an IPv4 address, an IPv6 address's /64, an IPv4-mapped address as its IPv4 address,
    # anything else its keyed hash), written with every row by save(), so a name's sign-ins from one client key are one
    # index lookup however many the name made (refutation round 2 of release 1, regression-1). Nullable with no database
    # default (migration 0018): the rows an older revision inserts leave it NULL, and are read by their client
    # (LoginAttemptQuerySet.signed_in_from).
    client_key = models.CharField(max_length=64, null=True, blank=True)

    objects = LoginAttemptQuerySet.as_manager()

    @staticmethod
    def key_of(client) -> str:
        """The client key of a stored ``client``: studio.request_meta.client_key's reading of it, as
        throttle.key_of_address reads one."""
        from types import SimpleNamespace

        from . import request_meta  # here: request_meta needs no model, and this module loads first
        return request_meta.client_key(SimpleNamespace(META={'REMOTE_ADDR': str(client or '')}))

    @staticmethod
    def spellings_of(client_key, client='') -> list:
        """Texts a stored client is read from for ``client_key``: ``client`` itself and its canonical spelling, and for
        an IPv4 key the address as nginx's $remote_addr writes it - plain, or IPv4-mapped on a dual-stack listener
        (::ffff:a.b.c.d) - and as Python's ipaddress writes the mapped address. The caller keeps those whose key is
        ``client_key``."""
        import ipaddress
        texts = [str(client or '')]
        try:
            texts.append(str(ipaddress.ip_address(texts[0])))
        except ValueError:
            pass
        try:
            address = ipaddress.IPv4Address(str(client_key or ''))
        except ValueError:
            return texts
        return texts + [str(address), f'::ffff:{address}', str(ipaddress.IPv6Address(f'::ffff:{address}'))]

    def save(self, *args, **kwargs):
        if self.client_key is None:  # every row release 1 writes carries its client's key
            self.client_key = self.key_of(self.client)
        super().save(*args, **kwargs)

    class Meta:
        indexes = [models.Index(fields=['username', 'client', 'created_at']),
                   # release 1 (AUTH-6): the per-address count reads this, not the whole table
                   models.Index(fields=['client', 'created_at'], name='studio_login_client_time'),
                   # refutation round 1 (avail-5), however many rows one name holds: the console's sign-ins page newest
                   # first and page by page, and by result; clear_failures' case-insensitive name (username__iexact is
                   # UPPER(username)); and a name's newest successful sign-ins (LoginAttemptQuerySet)
                   models.Index(fields=['created_at', 'id'], name='studio_login_time'),
                   models.Index(fields=['succeeded', 'created_at', 'id'], name='studio_login_result_time'),
                   models.Index(Upper('username'), F('created_at'), name='studio_login_upper_name_time'),
                   models.Index(fields=['username', 'created_at'], condition=Q(succeeded=True),
                                name='studio_login_name_signed_in'),
                   # refutation round 2 (phi-1): the admin door's key step reads and settles its attempt by the sign-in
                   # reference while it is second_factor_pending (throttle.settle_second_factor); only pending rows are
                   # held, so no other attempt's insert writes to it
                   models.Index(fields=['sign_in_ref'], condition=Q(outcome='second_factor_pending'),
                                name='studio_login_pending_ref'),
                   # refutation round 2 (regression-1): a name's sign-ins from one client key, one lookup however many
                   # the name made; and those an older revision wrote, which carry no key, by their address
                   # (LoginAttemptQuerySet.signed_in_from). No row release 1 writes is held by the second.
                   models.Index(fields=['username', 'client_key', 'created_at'],
                                condition=Q(succeeded=True, client_key__isnull=False), name='studio_login_name_key_ok'),
                   models.Index(fields=['username', 'client', 'created_at'],
                                condition=Q(succeeded=True, client_key__isnull=True), name='studio_login_name_keyless')]


class WorkerBeat(models.Model):
    """Decision (j) of the core repair (2026-11-03): the worker process's heartbeat - one row per worker name, written
    every jobs.HEARTBEAT_SECONDS by a thread of the worker process (jobs.start_heartbeat), so it says whether a worker
    is alive, not whether its loop is between stages. The progress panel reads it (jobs.worker_responding): while a
    document waits on processing and the newest beat is older than jobs.WORKER_SILENT_SECONDS, it says processing is
    paused and does not animate. No row at all is never read as a dead worker (nothing is known)."""
    name = models.CharField(primary_key=True, max_length=20)
    beat_at = models.DateTimeField()
    revision = models.CharField(max_length=64, blank=True)
    pid = models.PositiveIntegerField(null=True, blank=True)


# --- the coding path (BUILD-SPEC section 2; migration 0016, new tables only) --------------------------------------------

class CodingRound(models.Model):
    """One coding of an encounter's document by the Fable reader and checker (studio.jobs.stage_code): the context it
    was coded with (the practice's service date and insurance, and every answer so far), its two runs, their parsed
    results as written, and the combined codes, questions, problems and citations (studio.fable.result). A new upload,
    a set of answers or a retry makes a new round; the latest round is the encounter's codes."""
    UPLOAD, ANSWERS, RETRY = 'upload', 'answers', 'retry'
    TRIGGERS = [(UPLOAD, 'Upload'), (ANSWERS, 'Answers'), (RETRY, 'Retry')]
    QUEUED, RUNNING, DONE, FAILED, CANCELLED = 'queued', 'running', 'done', 'failed', 'cancelled'
    STATES = [(QUEUED, 'Queued'), (RUNNING, 'Running'), (DONE, 'Done'), (FAILED, 'Failed'), (CANCELLED, 'Cancelled')]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    encounter = models.ForeignKey(Encounter, on_delete=models.PROTECT, related_name='rounds')
    revision = models.ForeignKey(SourceRevision, on_delete=models.PROTECT, related_name='coding_rounds')
    number = models.PositiveIntegerField()
    trigger = models.CharField(max_length=10, choices=TRIGGERS)
    # {"service_date": str|null, "insurance": "medicare"|"medicaid"|"commercial"|"unknown",
    #  "answers": [{"question": str, "answer": str}]}
    # release 3 (D-X-54): and "icd10": "on"|"checker" - the ICD-10 mode the round is coded with, fixed when it is made
    # (studio.jobs.context_snapshot) - only when that mode is not off, so a round coded with ICD-10 off keeps release 2's
    # context exactly
    context = models.JSONField()
    state = models.CharField(max_length=10, choices=STATES, default=QUEUED)
    reader_run = models.ForeignKey(ProviderRun, null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    checker_run = models.ForeignKey(ProviderRun, null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    reader_result = models.JSONField(null=True, blank=True)
    checker_result = models.JSONField(null=True, blank=True)
    codes = models.JSONField(default=list)
    questions = models.JSONField(default=list)
    problems = models.JSONField(default=list)
    citations = models.JSONField(default=dict)  # line -> [{"text", "page", "source"}]; "_document": filed under no line
    error = models.TextField(blank=True)  # the customer's sentence for a failed round
    # studio.fable.FAILURE_KINDS, or studio.state's two specialty kinds (D572)
    failure_kind = models.CharField(max_length=24, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    # A Word document's PDF conversion, as this round read it (jobs._keep_view), stored once like an original (storage):
    # the customer's viewer shows these pages, so the pages the quotes name are the pages shown. Null for a PDF, a text
    # file or a paste, and while nothing was converted.
    view_pdf_storage_name = models.CharField(max_length=200, null=True, blank=True)
    view_pdf_sha256 = models.CharField(max_length=64, null=True, blank=True)
    # Release 3 (R3-8, D430; migration 0023): a round coded with ICD-10 on keeps its diagnoses here, never inside
    # ``codes``, which release 2 reads as procedures - after a switch-back they are simply not shown, never shown as
    # procedures. diagnoses: the reader's D rows and the checker's E rows (studio.fable.result.combine), each with its
    # ``reference``, the official list's fact for the round's date of service (R3-5); diagnosis_reference: the round's
    # lookups of the official lists, nested per lookup (D-X-81) - {service_date_used, lookups: [{lines, result}, the
    # first also {installed} when the reader listed a diagnosis], cpt_lines: {line: {code, dotted, state}}} for the code
    # lines whose code reads as an ICD-10-CM code (D-X-74 (b); studio.jobs._diagnosis_fields). Both null for a round
    # coded with ICD-10 off.
    diagnoses = models.JSONField(null=True, blank=True)
    diagnosis_reference = models.JSONField(null=True, blank=True)
    # Release 3 (FEATURES-SPEC R3-11 to R3-13; D-F-22; migration 0024): what the answer step recorded of the document
    # search - both replies as read, each question's reason and why it did not run or ended early
    # (studio.fable.answers.result_record) - which is content, read by an operator only through the console's content
    # opening; and the round an automatic round was started from (policy P1, R3-12: its trigger is 'answers'), null for
    # a round a member started. Both nullable with no database default, so release 2's web and worker, which never name
    # them, leave them NULL (ops/install.py migration_verdict: "nullable"). No foreign key to the answer runs: they are
    # found by scope -> 'round' and purpose, as the coder's runs are.
    answer_result = models.JSONField(null=True, blank=True)
    automatic_from = models.ForeignKey('self', null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    # D572 (migration 0031): the specialty check's record of this round (studio.specialty.gate) - content (it holds the
    # verified words of the document), read by an operator only through the console's content opening; null for a round
    # the check never decided. Nullable with no database default, so release 4.1's worker leaves it NULL.
    specialty_check = models.JSONField(null=True, blank=True)
    # Release 4.5 (D956 row 2, D967; migration 0032): the page check of the PDF this round sends (studio.pagecheck,
    # computed in the worker by studio.jobs._page_check before the specialty check and the coder) - numbers, booleans and
    # fixed words only, never a word of the document, a name or a field value: {version, pdf_sha256, ok, error, pages,
    # checked, form, warnings, page}. NULL when there is no check: a paste, a text file, a round not yet at its check, or
    # a round coded by release 4.4 - which never names the column and leaves it NULL on this schema. Not content, so the
    # console shows it with content closed.
    page_facts = models.JSONField(null=True, blank=True)

    class Meta:
        ordering = ['number']
        constraints = [models.UniqueConstraint(fields=['encounter', 'number'], name='one_coding_round_number')]
        # release 2 (R2-23; migration 0021): the open rounds the sweep settles (QUEUED, RUNNING; pinned in
        # tests/test_models.py)
        indexes = [models.Index(fields=['created_at'], condition=Q(state__in=['queued', 'running']),
                                name='studio_round_open')]


class CodingAnswer(ImmutableModel):
    """A member's answer to a question a round asked; every answer so far goes into the next round's context."""
    MAX_CHARS = 2000
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    encounter = models.ForeignKey(Encounter, on_delete=models.PROTECT, related_name='coding_answers')
    round = models.ForeignKey(CodingRound, on_delete=models.PROTECT, related_name='answers')
    question = models.TextField()
    answer = models.TextField()
    answered_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='+')
    answered_at = models.DateTimeField(auto_now_add=True)
    # Release 3 (FEATURES-SPEC R3-14; D-F-33, D-F-35; migration 0027): the found answer this member's answer replaces (his
    # Change of it), and the found answer whose passage he chose in a conflict (his answer is then that passage's fixed
    # rendering, studio.fable.answers.chosen_rendering). Nullable foreign keys with no database default, so release 2's
    # inserts leave them NULL; both on this one table, with no reverse accessor on FoundAnswer.
    replaces_found = models.ForeignKey('FoundAnswer', null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    chosen_from = models.ForeignKey('FoundAnswer', null=True, blank=True, on_delete=models.PROTECT, related_name='+')

    class Meta:
        ordering = ['answered_at']

    def save(self, *args, **kwargs):
        if len(self.answer or '') > self.MAX_CHARS:
            raise ValidationError(f'An answer can be at most {self.MAX_CHARS:,} characters.')
        super().save(*args, **kwargs)


class FoundAnswer(ImmutableModel):
    """Release 3 (FEATURES-SPEC R3-13; D-F-18; migration 0025): what the document search made of one askable question of
    a searched round, accepted or not - one immutable row per question, UNIQUE (round, question_key), so a Resume that
    reads the search again can never write a second (ruling D-X-58). The answer step writes the rows
    (studio.fable.answers.found_rows) in the transaction that writes the round DONE. ``answer`` is the finder's sentence,
    its reading, never shown as the document's words; ``quotes`` are the API's located passages ({text, page, start,
    end}), the only text shown as the document's words (D-F-33); ``checker_citations`` every passage the checker's VERIFY
    section cites, whatever its verdict, none of it read as contrary; ``reason`` the word the acceptance gave
    (studio.fable.answers.REASONS). A field the finder wrote longer than its column is stored empty, never truncated
    (D-X-61), so a row is always written. ``outcome``, ``verdict`` and ``reason`` are plain columns whose values live in
    code, so a new value needs no migration (the installer's gate refuses AlterField)."""
    ANSWER_CHARS = CodingAnswer.MAX_CHARS  # 2,000, as a member's answer (studio.fable.answers.ANSWER_CHARS)
    VALUE_CHARS, REASON_CHARS = 200, 500
    ACCEPTED_REASON = 'accepted'  # studio.fable.answers.ACCEPTED (tests/test_answers.py holds the two equal)
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    round = models.ForeignKey(CodingRound, on_delete=models.PROTECT, related_name='found_answers')
    question_key = models.CharField(max_length=16)  # the round's id of the question: q1, q2, ...
    question = models.TextField()  # the question as asked
    outcome = models.CharField(max_length=16, blank=True)
    answer = models.TextField(blank=True)
    value = models.CharField(max_length=200, blank=True)
    quotes = models.JSONField(default=list)
    checker_citations = models.JSONField(default=list)
    verdict = models.CharField(max_length=16, blank=True)
    alone = models.BooleanField(null=True, blank=True)
    accepted = models.BooleanField(default=False)
    reason = models.CharField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']
        constraints = [models.UniqueConstraint(fields=['round', 'question_key'], name='one_found_answer_per_question')]

    def save(self, *args, **kwargs):
        if len(self.answer or '') > self.ANSWER_CHARS:
            raise ValidationError(f'A found answer can be at most {self.ANSWER_CHARS:,} characters.')
        if not self.reason or bool(self.accepted) != (self.reason == self.ACCEPTED_REASON):
            raise ValidationError('A found answer records why it was or was not used, and only an accepted one says so.')
        super().save(*args, **kwargs)


class FoundAnswerAction(ImmutableModel):
    """Release 3 (FEATURES-SPEC R3-12 to R3-14; D-F-18, D-F-35, D-F-36, D-F-44; migration 0026): one act on a found
    answer, append-only - USED_AUTO by the automatic round of mode auto, with no actor; USED by a member's click ("Use",
    "Use all found answers"); REJECTED by his "Not right"; CHANGED when his own answer replaces it
    (CodingAnswer.replaces_found); WITHDRAWN by an operator's hold, the operator its actor. Nothing is used for a member
    by default: a found answer no act names is neither used nor rejected. The key is a sequence, so the acts on one found
    answer read back in the order they were recorded, and its latest act is never a tie. ``action`` is a plain column
    whose values live in code (ACTIONS), as ExportArtifact's formats do, so a new value needs no migration (the
    installer's gate refuses AlterField); save() refuses any other, and an actor on an automatic use or none on any
    other act."""
    USED_AUTO, USED, REJECTED, CHANGED, WITHDRAWN = 'used_auto', 'used', 'rejected', 'changed', 'withdrawn'
    ACTIONS = (USED_AUTO, USED, REJECTED, CHANGED, WITHDRAWN)
    USES = (USED_AUTO, USED)
    id = models.BigAutoField(primary_key=True)
    found_answer = models.ForeignKey(FoundAnswer, on_delete=models.PROTECT, related_name='actions')
    action = models.CharField(max_length=12)
    actor = models.ForeignKey(User, null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']

    def save(self, *args, **kwargs):
        if self.action not in self.ACTIONS:
            raise ValidationError(f'{self.action!r} is not an act on a found answer.')
        if (self.action == self.USED_AUTO) != (self.actor_id is None):
            raise ValidationError('An automatic use names no actor, and every other act names who made it.')
        super().save(*args, **kwargs)


class AnswerHold(ImmutableModel):
    """Release 3, the kill switch (FEATURES-SPEC R3-13; D-F-19, D-F-36; migration 0026): an operator's hold of the
    document search, set on the admin host. While one stands - no AnswerHoldRelease names it - no answer step starts, no
    found answer is accepted, no automatic round is queued and a member's "Use" is refused. A hold given
    ``withdraw_since`` (a date) gives every found answer in force whose use was recorded on or after it a WITHDRAWN act
    when it is set - in a transaction of its own after the hold's: if that fails, the hold stands, the holds page names
    the found answers still in force and runs the withdrawal again under the same hold (studio.operator.run_withdrawal)
    -; a release never reinstates one. Installation-wide, so it names no workspace and has no path to an
    encounter (no disposal reaches it). Shaped like InterpreterHold: append-only, standing until its release."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    note = models.TextField()
    set_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='+')
    withdraw_since = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']


class AnswerHoldRelease(ImmutableModel):
    """The end of one AnswerHold (FEATURES-SPEC R3-13), set on the admin host; the hold row stays. A release never
    reinstates a withdrawn found answer."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hold = models.OneToOneField(AnswerHold, on_delete=models.PROTECT, related_name='release')
    released_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='+')
    note = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)


class CodeDecision(ImmutableModel):
    """A reviewer's decision on one code line of one round (FIX-SPEC 1: the line, L1.. or M1.., and the code it holds).
    Append-only: the current decision for (round, line) is the latest row by sequence, and ``revoke`` clears it."""
    APPROVE, REJECT, REVOKE = 'approve', 'reject', 'revoke'
    ACTIONS = [(APPROVE, 'Approve'), (REJECT, 'Reject'), (REVOKE, 'Revoke decision')]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    encounter = models.ForeignKey(Encounter, on_delete=models.PROTECT, related_name='code_decisions')
    round = models.ForeignKey(CodingRound, on_delete=models.PROTECT, related_name='decisions')
    line = models.CharField(max_length=4)
    code = models.CharField(max_length=8)
    action = models.CharField(max_length=8, choices=ACTIONS)
    reviewer = models.ForeignKey(User, on_delete=models.PROTECT, related_name='+')
    reviewer_kind = models.CharField(max_length=8)  # human | agent
    acknowledgement = models.TextField(blank=True)
    note = models.TextField(blank=True)
    # Recording order from the decisions' existing sequence (as Decision.sequence): unique across both tables.
    sequence = models.BigIntegerField(
        db_default=models.Func(models.Value(DECISION_SEQUENCE), function='nextval'), unique=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['sequence']


class ExportArtifact(ImmutableModel):
    """An export of one round (draft or approved; pdf, xlsx, csv or txt), stored as generated; downloads serve these
    bytes.

    fmt also holds 'pdf' (exports.PDF, the physician report of 2026-11-21) and 'xlsx' (exports.XLSX, the approved
    report's Excel file, D437). The choices below are the column's original declaration and are not a database
    constraint; widening them would be a field migration the installer refuses, so exports.makes is what a request may
    name."""
    DRAFT, APPROVED = 'draft', 'approved'
    TXT, CSV = 'txt', 'csv'
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    encounter = models.ForeignKey(Encounter, on_delete=models.PROTECT, related_name='exports')
    round = models.ForeignKey(CodingRound, on_delete=models.PROTECT, related_name='exports')
    kind = models.CharField(max_length=10, choices=[(DRAFT, 'Draft'), (APPROVED, 'Approved')])
    fmt = models.CharField(max_length=4, choices=[(TXT, 'Text'), (CSV, 'CSV')])
    filename = models.CharField(max_length=200)
    content = models.BinaryField()
    sha256 = models.CharField(max_length=64)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='+')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']


# --- release 1: the security and HIPAA records (RELEASE-1-SPEC 3.1; migration 0017, new tables and nullable columns) ---
# The three record tables (AccessRecord, SecurityEvent, DisposalEvent) are append-only, and every id in them is a plain
# value, never a foreign key: the trail outlives the destruction of a practice's PHI and never holds it hostage
# (FLOW-11 (5)). They carry ids, counts, hashes and fixed words, never document text, titles, file names, answers or
# passwords (studio/audit.py).

class AccessRecord(ImmutableModel):
    """One read of PHI (release 1, C1): who read it (the account, its kind and role), where (the host and the kind of
    view, studio.read_audit.VIEW_KINDS), what (the practice, the documents or the report, a count, the time of a list,
    its filters and cursor), why (an operator's reason), whether it was served or refused, and from which address,
    sign-in and request. Written by studio.read_audit.record BEFORE any byte of PHI is produced; a read whose row cannot
    be written serves nothing."""
    SERVED, REFUSED = 'served', 'refused'
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    host = models.CharField(max_length=8)  # studio.request_meta.CPT or ADMIN
    view = models.CharField(max_length=40)  # one of studio.read_audit.VIEW_KINDS
    actor_id = models.UUIDField()
    actor_kind = models.CharField(max_length=8)  # human | agent
    actor_role = models.CharField(max_length=16, blank=True)  # owner | reviewer | viewer | operator, or ''
    workspace_id = models.UUIDField(null=True, blank=True)
    encounter_ids = models.JSONField(default=list)  # document ids, as UUID strings
    export_id = models.UUIDField(null=True, blank=True)
    count = models.PositiveIntegerField(null=True, blank=True)
    as_of = models.DateTimeField(null=True, blank=True)
    filters = models.JSONField(default=dict)  # filter names, ids and cursors only, never typed text
    reason = models.TextField(blank=True)
    outcome = models.CharField(max_length=8)  # SERVED | REFUSED
    client = models.CharField(max_length=64, blank=True)
    sign_in_ref = models.UUIDField(null=True, blank=True)
    request_id = models.CharField(max_length=64, blank=True)

    class Meta:
        ordering = ['created_at']
        indexes = [models.Index(fields=['workspace_id', 'created_at'], name='studio_access_ws_time'),
                   models.Index(fields=['actor_id', 'created_at'], name='studio_access_actor_time'),
                   # refutation round 1 (avail-3): the console's reads page, newest first - unfiltered, by day and by
                   # page (studio_access_time), and by kind, a rare kind included (studio_access_view_time)
                   models.Index(fields=['created_at', 'id'], name='studio_access_time'),
                   models.Index(fields=['view', 'created_at', 'id'], name='studio_access_view_time')]


class AccessRecordRepeat(models.Model):
    """How many more times one member's list read was made again (refutation round 1 of release 1, avail-3; migration
    0018): a served member.list read that repeats one of the same sign-in, account, address, practice, count, filters and
    documents - since release 2 (R2-21) a list record names the documents of the page it served, so a repeat shows the
    same documents in the same order - written within READ_AUDIT_LIST_REPEAT_SECONDS, writes no AccessRecord of its own:
    it adds one to ``repeats`` here and moves ``last_at`` (studio.read_audit.record), so one session listing the same page
    again and again grows the trail by at most one record a window. AccessRecord stays append-only: its count of repeats
    lives here, keyed by the record's id - a plain value, as every id of the record tables is. Counts and times only."""
    id = models.BigAutoField(primary_key=True)
    record_id = models.UUIDField(unique=True)  # the member.list AccessRecord this counts for
    repeats = models.PositiveIntegerField(default=0)
    last_at = models.DateTimeField()  # the latest repeat


class SecurityEvent(ImmutableModel):
    """A security act that belongs to no workspace (release 1; AuditEvent requires one, ORG-4 (d)): an operator granted
    or revoked, a second factor enrolled, reset or failed, a sign-in delay cleared, holds released. Written by
    studio.security_events.record; ``data`` holds ids and counts only."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    event = models.CharField(max_length=60)
    actor_id = models.UUIDField(null=True, blank=True)
    actor_label = models.CharField(max_length=120, blank=True)  # a named person for a server act (--by), else ''
    subject_id = models.UUIDField(null=True, blank=True)
    workspace_id = models.UUIDField(null=True, blank=True)
    data = models.JSONField(default=dict)
    client = models.CharField(max_length=64, blank=True)
    sign_in_ref = models.UUIDField(null=True, blank=True)
    request_id = models.CharField(max_length=64, blank=True)

    class Meta:
        ordering = ['created_at']
        indexes = [models.Index(fields=['event', 'created_at'], name='studio_security_event_time')]


class RateWindow(models.Model):
    """A bounded counter (release 1): the hits of one (scope, key) in one fixed window, counted by studio.rate.hit's
    atomic upsert - refused sign-in attempts per minute, report, upload and bundle limits, wrong current passwords and
    second-factor attempts. ``key`` is a keyed hash, an address or prefix, or an account's or practice's id, never a
    typed name (studio.rate refuses anything else). Rows older than a day are pruned by the daily maintenance (D3)."""
    id = models.BigAutoField(primary_key=True)
    scope = models.CharField(max_length=40)
    key = models.CharField(max_length=128)
    window_start = models.DateTimeField()
    count = models.PositiveIntegerField(default=0)
    last_at = models.DateTimeField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=['scope', 'key', 'window_start'], name='one_rate_window')]


class SecondFactorCredential(models.Model):
    """A WebAuthn credential - a security key or a passkey - of an account (release 1, B2). ``rp_id`` records the
    relying party it was made for: the admin host exactly for an operator's (settings.WEBAUTHN_RP_ID), the doctors' for a
    passkey they sign documents with (settings.SIGNING_RP_ID). A removed key keeps its row (``removed_at``)."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.PROTECT, related_name='second_factor_credentials')
    rp_id = models.CharField(max_length=253)
    label = models.CharField(max_length=60)
    credential_id = models.CharField(max_length=1400, unique=True)  # base64url; a credential id is at most 1023 bytes
    public_key = models.BinaryField()
    sign_count = models.PositiveBigIntegerField(default=0)  # WebAuthn's counter is 32-bit unsigned
    transports = models.JSONField(default=list)
    aaguid = models.CharField(max_length=36, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_used_at = models.DateTimeField(null=True, blank=True)
    removed_at = models.DateTimeField(null=True, blank=True)
    removed_reason = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ['created_at']


class SecondFactorRecoveryCode(models.Model):
    """One recovery code of an account (release 1, B2): stored as Django's make_password hash, used once."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.PROTECT, related_name='second_factor_recovery_codes')
    code_hash = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)
    used_at = models.DateTimeField(null=True, blank=True)


class OneTimeToken(models.Model):
    """A single-use code issued on the server (release 1): an operator's setup code now (B2, OPERATOR_SETUP), set-password
    links later (D13). Stored as its sha256 only; used, revoked or expired, it opens nothing. ``purpose`` is a plain
    column with no choices, so a new purpose needs no migration."""
    OPERATOR_SETUP = 'operator_setup'
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.PROTECT, related_name='one_time_tokens')
    purpose = models.CharField(max_length=32)
    token_sha256 = models.CharField(max_length=64, unique=True)
    created_by = models.CharField(max_length=120)  # the named person who issued it (a server act's --by)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)


class DisposalEvent(ImmutableModel):
    """One stage of returning or destroying a document's or a whole practice's data (release 1, D1 and D2): planned,
    completed, failed, closed or exported, with counts per table, file counts, the manifest's digest, who ran and who
    approved it, and the authorization. The ledger that is re-applied after a restore (D1, item 10)."""
    PLANNED, COMPLETED, FAILED, CLOSED, EXPORTED = 'planned', 'completed', 'failed', 'closed', 'exported'
    # written inside a destruction's own transaction, before its commit (Lane 4, round 3): the commit proves both or
    # neither, and a replay treats the run as destroyed whatever follows it
    COMMITTED = 'committed'
    STAGES = (PLANNED, COMPLETED, FAILED, CLOSED, EXPORTED, COMMITTED)
    DOCUMENT, WORKSPACE = 'document', 'workspace'  # its scope: one document, or a whole practice
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    stage = models.CharField(max_length=12)
    scope = models.CharField(max_length=12)
    workspace_id = models.UUIDField()
    encounter_ids = models.JSONField(default=list)
    counts = models.JSONField(default=dict)  # table -> rows
    files = models.JSONField(default=dict)  # file counts
    manifest_digest = models.CharField(max_length=64, blank=True)
    reason = models.TextField(blank=True)
    run_by = models.CharField(max_length=120, blank=True)
    approved_by = models.CharField(max_length=120, blank=True)
    authorization_ref = models.CharField(max_length=200, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['created_at']


class FileKey(models.Model):
    """A practice's data key for its stored files (release 1, F1): 32 random bytes, kept only wrapped by the
    key-encryption key (studio.file_crypto), which never enters the database. Destroying it (``destroyed_at``, the
    wrapped key overwritten) crypto-erases the practice's sealed files."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace_id = models.UUIDField(unique=True)
    key_version = models.PositiveIntegerField(default=1)
    wrapped_key = models.BinaryField()
    created_at = models.DateTimeField(auto_now_add=True)
    destroyed_at = models.DateTimeField(null=True, blank=True)


class LegalHold(ImmutableModel):
    """A practice's legal hold, one append-only row per act of `manage.py legal_hold`: its latest row decides
    (studio.legal_hold), no row means none. `by` is the person who ran the act; the reason stays with the act, its
    sha256 here. A plain practice id, as FileKey's: adding this table locks no table a running pair writes."""
    workspace_id = models.UUIDField(db_index=True)
    on = models.BooleanField()
    by = models.CharField(max_length=120)
    reason_sha256 = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']


class SessionAccountLink(models.Model):
    """One way a session names an account (refutation round 1 of release 1, avail-0; migration 0018): signed in as it, or
    waiting on it - a checked password waiting for its key at the admin door, a setup under way. Written by the site's
    session store (studio.session_store) in the transaction that saves the session, and removed in the one that deletes
    it, so ending one account's sessions reads that account's rows and never the whole django_session table. The session
    key and the account are plain values, never foreign keys: the revision before release 1 deletes django_session rows
    and the installer deletes all of them at a forward, and neither may be refused or need to know of this table; a row
    either leaves behind names a session that is gone, which every reader re-checks, and the daily maintenance removes.
    A signed-in session's kind names the door it was opened at (repair round 2 of release 1, sessions-1): SIGNED_IN at the
    cpt door (or at none), SIGNED_IN_ADMIN at the admin door, so the cap of one door's sign-ins never ends the other's."""
    SIGNED_IN, SIGNED_IN_ADMIN, PENDING, SETUP = 'signed_in', 'signed_admin', 'pending', 'setup'
    id = models.BigAutoField(primary_key=True)
    session_key = models.CharField(max_length=40)  # django_session.session_key
    account_id = models.UUIDField()
    kind = models.CharField(max_length=12)  # SIGNED_IN | SIGNED_IN_ADMIN | PENDING | SETUP (no choices: no migration)
    created_at = models.DateTimeField()  # when the session first named the account this way: the cap ends the oldest

    class Meta:
        constraints = [models.UniqueConstraint(fields=['session_key', 'account_id', 'kind'],
                                               name='one_session_account_kind')]
        indexes = [models.Index(fields=['account_id', 'kind', 'created_at'], name='studio_session_link_account')]


# --- release 4: billing (lane BC; migration 0029_r4_billing; studio.billing is the one writer) -------------------------
# New tables only, so release 3 serving beside them reads and writes none of them (ops/install.py migration_verdict:
# CreateModel and constraints on the tables it creates). Every amount is integer US cents. No row holds a title, a file
# name or a document's text: ids, cents, fixed keys and dates, and three fields an operator types (LedgerEntry's note,
# requested_by and reference; never patient details) - so studio.disposal keeps every one of these tables
# (KEPT_MODELS) and names them in every certificate (CANNOT_REACH; round 1, INT-r1-5-4), and a destroyed document's
# rows read "A destroyed document". No card, payment company
# or provider field anywhere (the lead's R4-5, D478).

BILLING_METHODS = [('prepaid', 'Prepaid balance'), ('monthly', 'Pay as you go')]


class BillingAccount(models.Model):
    """A practice's billing (one per workspace), made lazily under its own lock the first time billing needs it (a data
    migration is refused). Its money is the ledger's (LedgerEntry): this row holds only how the practice pays and the
    credit limit an operator set for it (null = the limit its recorded payments give, studio.billing.credit_limit_for).
    Changed only by studio.billing's writers, under this row's lock."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    # the practice and the operator are plain ids, never foreign keys, as FileKey's workspace_id: migration 0029 then
    # locks one table a running release-3 pair writes - studio_encounter, the only existing table its keys reference
    # (ruling D-X-51's rule, ops/test_install_fk_targets.py) - and a workspace's or a user's row is never deleted
    workspace_id = models.UUIDField(unique=True)
    method = models.CharField(max_length=8, choices=BILLING_METHODS, default='prepaid')
    method_changed_at = models.DateTimeField(null=True, blank=True)
    credit_limit_cents = models.BigIntegerField(null=True, blank=True)
    credit_limit_set_at = models.DateTimeField(null=True, blank=True)
    credit_limit_set_by_id = models.UUIDField(null=True, blank=True)  # the operator (a User's id)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(method__in=['prepaid', 'monthly']), name='billing_account_method'),
            models.CheckConstraint(condition=Q(credit_limit_cents__isnull=True) | Q(credit_limit_cents__gte=0),
                                   name='billing_account_credit_limit')]


class BillableDocument(ImmutableModel):
    """One chargeable document: written in its upload's own transaction while billing is on (studio.intake._create ->
    studio.billing.record_billable). A document without one - an earlier review, an upload before billing started or
    under release 3 during a switch-back - is never held and never charged. The price in force at upload is the price
    charged; the method at upload decides how it is paid (BL S1)."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    encounter = models.OneToOneField(Encounter, on_delete=models.PROTECT, related_name='billable')
    account = models.ForeignKey(BillingAccount, on_delete=models.PROTECT, related_name='billable_documents')
    price_cents = models.BigIntegerField()
    method_at_upload = models.CharField(max_length=8, choices=BILLING_METHODS)
    mode = models.CharField(max_length=8)  # record | enforce: the billing mode it was admitted under
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(price_cents__gte=1), name='billable_document_price'),
            models.CheckConstraint(condition=Q(method_at_upload__in=['prepaid', 'monthly']),
                                   name='billable_document_method'),
            models.CheckConstraint(condition=Q(mode__in=['record', 'enforce']), name='billable_document_mode')]


class FundsRequest(ImmutableModel):
    """An owner's request to add funds (R4-5): CPT Studio sends the payment details; nothing is paid on this site. One
    per (member, client key), so a repeated POST of one request answers the same row. Answered by a payment an operator
    records naming it (LedgerEntry.funds_request)."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    account = models.ForeignKey(BillingAccount, on_delete=models.PROTECT, related_name='funds_requests')
    amount_cents = models.BigIntegerField()
    requested_by_id = models.UUIDField()  # the owner who asked (a User's id: no foreign key, as BillingAccount's)
    client_key = models.UUIDField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['requested_by_id', 'client_key'], name='one_funds_request_per_key'),
            models.CheckConstraint(condition=Q(amount_cents__gte=1), name='funds_request_amount')]
        indexes = [models.Index(fields=['account', 'created_at'], name='studio_funds_request_account')]


LEDGER_KINDS = ('document_charge', 'not_charged', 'payment', 'bonus', 'refund', 'method_changed', 'funds_requested',
                'credit_limit_changed')


class LedgerEntry(ImmutableModel):
    """One row of a practice's account activity, append-only: a correction is a new row - an operator's reversal of a
    recorded payment or a bonus (the lead's R4-19, the owner's D509) takes each part of the act it reverses back whole,
    in rows of the act's own kind below zero naming the part in ``reverses`` - on the part's bill, from the balance, or
    both (round 1, INT-r1-0-0: from where its money now is), each part reversed at most once by one act (one row a part
    a place: ledger_entry_reversed_once). balance = the sum of the amounts not on a bill; a bill = the sum of the amounts on
    it (its charges negative, its refunds and the payments against it positive, a payment's reversal negative again).
    ``idem_key`` makes every writer idempotent: charge:<encounter>, nocharge:<encounter>:<round>[:failed] (a failed
    round's row beside its first stop's or interruption's), refund:<charge row>[:balance], request:<funds request>,
    nonce:<form nonce>[:<n>] (a payment's, a bonus's, a credit limit's, a method change's and a reversal's) - one row per
    key, ever. The round is its number, never a foreign key (a destroyed document's rounds are deleted; its rows stay)."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    account = models.ForeignKey(BillingAccount, on_delete=models.PROTECT, related_name='ledger')
    kind = models.CharField(max_length=24)  # LEDGER_KINDS
    amount_cents = models.BigIntegerField()  # signed: a charge is negative
    on_bill = models.BooleanField(default=False)
    bill_period = models.DateField(null=True, blank=True)  # the bill's month (its first day) while on_bill
    encounter = models.ForeignKey(Encounter, null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    round_number = models.PositiveIntegerField(null=True, blank=True)
    refund_of = models.ForeignKey('self', null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    # a reversal's row (R4-19): the payment's or bonus's row it reverses - the database holds each row
    # reversed at most once by one act - one row taking it back from its bill and one from the balance at most (round 1,
    # INT-r1-0-0: a part is taken back from where its money now is; ledger_entry_reversed_once); null for every other
    # row
    reverses = models.ForeignKey('self', null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    # a reversal's row that made a bill it was on owe again - after it had been paid, or before its pause day while it
    # owed (R4-19, the owner's D509 9; round 1, INT-r1-1-3): that bill pauses uploads no sooner than this row's date
    # plus the pause days. False for every other row - a reversal of a payment on a bill on or past its pause day while
    # it owed moves no pause day (a pause it reached stands)
    reopens = models.BooleanField(default=False)
    # a fixed key ('' for none): a bonus's, a refund's, a credit limit's or a reversal's reason; a not-charged row's
    # ending (failed, stopped, interrupted); a method change's new method
    reason = models.CharField(max_length=32, blank=True)
    note = models.CharField(max_length=200, blank=True)  # a bonus's note, which the practice reads
    requested_by = models.CharField(max_length=120, blank=True)  # who at the practice asked: the console's alone
    paid_by = models.CharField(max_length=16, blank=True)  # a payment's: studio.billing.PAID_BY
    received_on = models.DateField(null=True, blank=True)  # a payment's
    reference = models.CharField(max_length=60, blank=True)  # a payment's: never patient details
    funds_request = models.ForeignKey(FundsRequest, null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    # a credit limit change's new limit; null with that kind = back to the limit the practice's payments give
    limit_cents = models.BigIntegerField(null=True, blank=True)
    actor_id = models.UUIDField(null=True, blank=True)  # who acted (a User's id; none for the system)
    actor_kind = models.CharField(max_length=8)  # system | human | agent
    idem_key = models.CharField(max_length=120, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=['account', 'created_at'], name='studio_ledger_account_time'),
                   models.Index(fields=['account', 'bill_period'], condition=Q(on_bill=True),
                                name='studio_ledger_account_bill')]
        constraints = [
            models.CheckConstraint(condition=Q(kind__in=list(LEDGER_KINDS)), name='ledger_entry_kind'),
            models.CheckConstraint(
                condition=(Q(kind='document_charge', amount_cents__lt=0)
                           | Q(kind__in=['payment', 'bonus', 'refund'], amount_cents__gt=0)
                           # a reversal (R4-19): a payment or a bonus below zero only as the reversal of a row
                           | Q(kind__in=['payment', 'bonus'], amount_cents__lt=0, reverses__isnull=False)
                           | Q(kind__in=['not_charged', 'method_changed', 'funds_requested', 'credit_limit_changed'],
                               amount_cents=0)),
                name='ledger_entry_amount_sign'),
            # ... and a row names one it reverses only as a payment or a bonus below zero
            models.CheckConstraint(condition=Q(reverses__isnull=True) | Q(kind__in=['payment', 'bonus'],
                                                                         amount_cents__lt=0),
                                   name='ledger_entry_reversal'),
            # ... and only a reversal's row on a bill reopens it
            models.CheckConstraint(condition=Q(reopens=False) | Q(reverses__isnull=False, on_bill=True),
                                   name='ledger_entry_reopens'),
            # ... and each part is reversed by at most one row on its bill and one in the balance (round 1, INT-r1-0-0;
            # NULLs are distinct, so every row that reverses nothing passes)
            models.UniqueConstraint(fields=['reverses', 'on_bill'], name='ledger_entry_reversed_once'),
            models.CheckConstraint(condition=Q(on_bill=False, bill_period__isnull=True)
                                   | Q(on_bill=True, bill_period__isnull=False), name='ledger_entry_bill_period'),
            models.CheckConstraint(condition=Q(actor_kind__in=['system', 'human', 'agent']),
                                   name='ledger_entry_actor_kind')]


class MonthlyBill(ImmutableModel):
    """A monthly bill's close (R4-4): written once by the billing sweep when its UTC month has ended, with what was on it
    then. What is owed and paid on it is the ledger's, always; a charge written once its month has ended - or after this
    row exists, whatever a clock says - goes on the bill of the month it is written in, so a closed bill never grows."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    account = models.ForeignKey(BillingAccount, on_delete=models.PROTECT, related_name='monthly_bills')
    period = models.DateField()  # the month's first day
    documents = models.PositiveIntegerField()
    amount_cents = models.BigIntegerField()
    closed_at = models.DateTimeField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=['account', 'period'], name='one_monthly_bill_per_period'),
                       models.CheckConstraint(condition=Q(amount_cents__gte=0), name='monthly_bill_amount')]
