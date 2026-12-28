"""Synthetic factories for Dictation Studio's tests (lane F's contract commit; BUILD-PLAN 2.4). Named so the suite tool,
which runs tests/test_*.py, never runs it as a module. Every lane's tests build their practices, members and
dictations here; a lane that needs another factory adds it in its own test module, or asks lane F.

Synthetic data only: the patient is ZZPATIENTZZ (a canary any scan can look for), names are made up, nothing is real.
No factory reads the wall clock for a value a test asserts: each takes ``now`` (an aware datetime), defaulting to
timezone.now() only where a test does not look at the time. No factory writes a file: the store's files are each
test's own, in a tempfile.TemporaryDirectory() under TMPDIR.
"""
from __future__ import annotations

import hashlib
import itertools
import json
import uuid
from datetime import datetime
from datetime import timezone as dt_timezone

from django.test import Client
from django.utils import timezone

from dictation import library, printzone
from dictation import models as dm
from dictation import visit as visits
from dictation.agents import note as notes
from dictation.speech import fake
from studio import client_contract, models, request_meta
from tests.support import operator as ops

GI = 'gastroenterology'
OPERATOR = 'Synthetic Operator'
# One in the morning of 15 January 2027 in New York; by the site's zone it is ten in the evening before (DA-27)
NEW_YORK, NIGHT = 'America/New_York', datetime(2027, 1, 15, 6, tzinfo=dt_timezone.utc)
_counter = itertools.count(1)

# The Dictate screen's six typed fields (V1-D-3), synthetic; lane T's templates name the same six.
TYPED = {
    'patient': 'ZZPATIENTZZ Synthetic',
    'date_of_birth': '1970-01-01',
    'date_of_service': '2027-01-14',
    'place_of_service': 'Synthetic Endoscopy Center',
    'insurance': 'commercial',
    'referring_clinician': 'Dr Referring Example',
}
KIND = library.find('gastroenterology.colonoscopy')
TEMPLATE_ID, TEMPLATE_VERSION, TEMPLATE_SHA256 = KIND.id, KIND.version, KIND.sha256
# a draft's stored answer (dictation.agents.steps), as short as one can be
ANSWER = {'schema': notes.SCHEMA, 'type': {'id': KIND.id, 'name': KIND.name, 'kind': KIND.kind, 'coded': KIND.coded,
                                           'specialty': KIND.specialty},
          'note': {'title': 'Colonoscopy Report', 'sections': [
              {'id': 'T1', 'title': 'Findings', 'as': 'text', 'columns': [], 'rows': [], 'lines': [
                  {'id': 'N1', 'text': 'The colonoscope was advanced to the cecum.', 'from': ['S1'], 'by': 'agent',
                   'para': False}]}]},
          'not_said': [], 'heard': {name: '' for name in notes.HEARD}}


def answer_as(type_id) -> dict:
    """ANSWER written as the library's type ``type_id``: its type decides whether the signed note is coded, and as which
    specialty's own (dictation.handoff)."""
    kind = library.find(type_id) or library.other('Synthetic note', 'visit')
    return {**ANSWER, 'type': {'id': kind.id, 'name': kind.name, 'kind': kind.kind, 'coded': kind.coded,
                               'specialty': kind.specialty}}


EVERY_STATE = (dm.Dictation.RECORDING, dm.Dictation.TRANSCRIBING, dm.Dictation.TRANSCRIBED, dm.Dictation.WRITING,
               dm.Dictation.REVIEW, dm.Dictation.SIGNED, dm.Dictation.FAILED)
# a visit is never `transcribed`: nobody confirms its words
VISIT_STATES = (dm.Dictation.RECORDING, dm.Dictation.TRANSCRIBING, dm.Dictation.CHOOSING, dm.Dictation.WRITING,
                dm.Dictation.REVIEW, dm.Dictation.SIGNED, dm.Dictation.FAILED)
VISIT_KIND = library.find('gastroenterology.office_follow_up')
# what was said on a visit, synthetic: (its voice's number, one sentence) line by line, as the speech fake says it
TALK = tuple((speaker + 1, said) for speaker, said in json.loads(
    (fake.scripts_dir() / 'visit_short.json').read_text(encoding='utf-8'))['lines'])


def sha(text: str | bytes) -> str:
    return hashlib.sha256(text.encode('utf-8') if isinstance(text, str) else text).hexdigest()


def doctor_client(user, **extra):
    """A client signed in as ``user`` at the cpt door, naming the page's build, with the session keys the door writes (a
    sign-in reference), as the house's own read tests make one (tests/test_read_audit.py member_client)."""
    client = Client(HTTP_HOST='cpt.quillmd.com', HTTP_X_REQUEST_ID='0123456789abcdef0123456789abcdef',
                    **{f"HTTP_{client_contract.HEADER.upper().replace('-', '_')}": client_contract.VERSION, **extra})
    client.force_login(user)
    return ops.mark_signed_in(client, door=request_meta.CPT)


def category(slug=GI):
    """The specialty's category, found or made as provisioning makes it (provision.SPECIALTIES)."""
    from studio.management.commands import provision
    label, profiles_version = provision.SPECIALTIES[slug]
    found, _ = models.Category.objects.get_or_create(slug=slug, defaults={'name': label,
                                                                           'profiles_version': profiles_version})
    return found


def practice(name=None, *, slug=GI, on=True, closed=False, now=None):
    """A synthetic practice of the specialty ``slug``; Dictation switched on for it (one DictationAccess row) unless
    ``on`` is False (no row, which is off); closed (Workspace.closed_at set) when ``closed``."""
    workspace = models.Workspace.objects.create(name=name or f'Synthetic GI practice {next(_counter)}',
                                                category=category(slug))
    if on:
        set_access(workspace, True)
    if closed:
        workspace.closed_at = now or timezone.now()
        workspace.save(update_fields=['closed_at'])
    return workspace


def set_access(workspace, on: bool, *, by=OPERATOR):
    """One more DictationAccess row, as `manage.py dictation_access` writes it; the latest row decides."""
    return dm.DictationAccess.objects.create(workspace=workspace, on=on, by=by, reason_sha256=sha(f'reason {on}'))


def account(*, kind=models.User.HUMAN, username=None, display_name=None):
    username = username or f'dictator{next(_counter)}'
    return models.User.objects.create_user(username=username, password='synthetic-pass-123!', actor_kind=kind,
                                           display_name=username.title() if display_name is None else display_name)


def member(workspace, role=models.Membership.REVIEWER, *, kind=models.User.HUMAN, name_to_print='', username=None,
           display_name=None, active=True):
    """(user, membership): a member of ``workspace`` in ``role``; a PrintName row when ``name_to_print`` is given."""
    user = account(kind=kind, username=username, display_name=display_name)
    membership = models.Membership.objects.create(user=user, workspace=workspace, role=role, active=active)
    if name_to_print:
        print_name(membership, name_to_print)
    return user, membership


def owner(workspace, *, name_to_print='Dr Owner Synthetic', **kwargs):
    """A practice owner who dictates, with a name to print."""
    return member(workspace, models.Membership.OWNER, name_to_print=name_to_print, **kwargs)


def reviewer(workspace, *, name_to_print='Dr Reviewer Synthetic', **kwargs):
    """A reviewer who dictates, with a name to print."""
    return member(workspace, models.Membership.REVIEWER, name_to_print=name_to_print, **kwargs)


def agent(workspace):
    """The automated review agent as provisioning makes it (provision.py: an AGENT account, its display name its
    username, a REVIEWER membership): can_review is true for it, and it must never dictate or sign (D-DB-7)."""
    username = f'review-agent-{next(_counter)}'
    return member(workspace, models.Membership.REVIEWER, kind=models.User.AGENT, username=username,
                  display_name=username)


def viewer(workspace):
    """A viewer: a member who may not dictate."""
    return member(workspace, models.Membership.VIEWER)


def print_name(membership, name):
    """One more PrintName row (the latest is in force), stored as given: lane A's route normalises before it writes."""
    return dm.PrintName.objects.create(membership=membership, name=name)


def practice_details(membership, address='', phone='', fax=''):
    """What prints under the practice's name from now on, set by ``membership``."""
    return dm.PracticeDetails.objects.create(membership=membership, address=address, phone=phone, fax=fax)


def dictation(membership, *, state=dm.Dictation.RECORDING, template_id=TEMPLATE_ID, template_version=TEMPLATE_VERSION,
              typed=None, now=None, signed_at=None, **more):
    """A dictation of ``membership``'s doctor in its practice, in ``state``; its times at ``now``; ``more`` columns as
    given. A dictation in state `signed` gets its whole chain (signed_chain); every other state gets the rows that state
    implies, no files."""
    now = now or timezone.now()
    made = dm.Dictation.objects.create(
        workspace=membership.workspace, author=membership.user, attested_by=membership.user, client_key=uuid.uuid4(),
        attested_at=now, template_id=template_id, template_version=template_version,
        typed=dict(TYPED if typed is None else typed), state=state, last_change_at=now,
        **{'template_sha256': TEMPLATE_SHA256, **more})
    dm.Dictation.objects.filter(pk=made.pk).update(created_at=now)
    made.refresh_from_db()
    if state in (dm.Dictation.TRANSCRIBING, dm.Dictation.TRANSCRIBED, dm.Dictation.WRITING, dm.Dictation.REVIEW,
                 dm.Dictation.SIGNED, dm.Dictation.FAILED):
        made.segment_count, made.byte_total, made.finished_at = 1, 32000, now
        made.save(update_fields=['segment_count', 'byte_total', 'finished_at'])
    if state == dm.Dictation.SIGNED:
        signed_chain(made, membership, now=signed_at or now)
    return made


def talk(visit_row, said=TALK, breaks=()):
    """The machine's transcript of a visit, as the worker stores it (dictation.visit.transcript_row): ``said`` line by
    line, (voice or None, words), a second to each line; ``breaks`` as dictation.visit.breaks answers them."""
    text, segments = '', []
    for number, (voice, words) in enumerate(said, 1):
        start = len(text) + bool(text)
        text = f'{text} {words}' if text else words
        segments.append({'label': f'S{number}', 'char_start': start, 'char_end': len(text), 'start_ms': 1000 * number,
                         'end_ms': 1000 * number + 900, 'voice': voice})
    return dm.TranscriptVersion.objects.create(dictation=visit_row, **visits.transcript_row(
        text, segments, [dict(one) for one in breaks], parts=1))


def visit(membership, *, state=dm.Dictation.RECORDING, kind=VISIT_KIND, now=None, signed_at=None, said=TALK, breaks=(),
          **more):
    """A visit recorded whole of ``membership``'s doctor, who confirmed at ``now`` that everybody agreed, of ``kind`` (None:
    still to be heard) and otherwise as ``dictation`` makes one. From `choosing` on it has the machine's transcript of
    ``said`` (talk); a signed one its whole chain, written from that transcript."""
    now = now or timezone.now()
    known = {'template_id': '', 'template_version': 0, 'template_sha256': '', 'choose_mode': dm.Dictation.AUTO} \
        if kind is None else {'template_id': kind.id, 'template_version': kind.version, 'template_sha256': kind.sha256}
    signed = state == dm.Dictation.SIGNED
    made = dictation(membership, state=dm.Dictation.REVIEW if signed else state, now=now, **{
        'recorded_as': dm.Dictation.VISIT, 'agreed_at': now, 'agreed_words': visits.AGREED, **known, **more})
    if state not in (dm.Dictation.RECORDING, dm.Dictation.TRANSCRIBING, dm.Dictation.FAILED):
        talk(made, said, breaks)
    if state != dm.Dictation.RECORDING:
        made.segment_count, made.byte_total, made.finished_at = 1, 32000, now
        made.save(update_fields=['segment_count', 'byte_total', 'finished_at'])
    if signed:
        signed_chain(made, membership, now=signed_at or now)
    return made


def visit_in_each_state(membership, *, now=None):
    """{state: a visit of ``membership`` in that state}, one per state of VISIT_STATES."""
    return {state: visit(membership, state=state, now=now) for state in VISIT_STATES}


def speech_run(dictation_row, *, state=dm.DictationRun.SUCCEEDED, transcription_id=None, now=None):
    """A transcribe run of ``dictation_row``; a synthetic 20-character transcription id when it succeeded, unless
    ``transcription_id`` says otherwise ('' for a run that holds none)."""
    if transcription_id is None:
        transcription_id = f'synth{uuid.uuid4().hex[:15]}' if state == dm.DictationRun.SUCCEEDED else ''
    return dm.DictationRun.objects.create(
        dictation=dictation_row, purpose=dm.DictationRun.TRANSCRIBE, account=dm.DictationRun.ELEVENLABS, state=state,
        sent=state not in (dm.DictationRun.RESERVED, dm.DictationRun.NOT_SENT), request_sha256=sha(uuid.uuid4().hex),
        transcription_id=transcription_id, requested_by=dictation_row.author, worst_case_units=5_011_112,
        started_at=now, finished_at=now if state in dm.DictationRun.TERMINAL else None)


def signed_chain(dictation_row, membership, *, now):
    """The rows a signed dictation holds: a speech run and its machine transcript, the confirmed transcript (a visit has
    none: its note is written from the machine's, which stands already), a note run and its draft, the name to print in
    force, the signature (no NoteFile rows and no files: a test that needs them stores them through dictation.audio_store
    itself). Returns the NoteSignature."""
    author = dictation_row.author
    run = speech_run(dictation_row, now=now)
    if visits.is_visit(dictation_row):
        confirmed = dictation_row.transcripts.get()
    else:
        text = 'The colonoscope was advanced to the cecum.'
        dm.TranscriptVersion.objects.create(dictation=dictation_row, kind=dm.TranscriptVersion.MACHINE, run=run,
                                            text=text, sha256=sha(text))
        confirmed = dm.TranscriptVersion.objects.create(dictation=dictation_row, kind=dm.TranscriptVersion.DOCTOR,
                                                        text=text, sha256=sha(text + ' confirmed'), created_by=author)
    note_run = dm.DictationRun.objects.create(
        dictation=dictation_row, purpose=dm.DictationRun.WRITE_NOTE, account=dm.DictationRun.ANTHROPIC,
        state=dm.DictationRun.SUCCEEDED, sent=True, request_sha256=sha(uuid.uuid4().hex), requested_by=author,
        worst_case_units=134_000_000, started_at=now, finished_at=now)
    answer = answer_as(dictation_row.template_id)
    draft = dm.NoteDraft.objects.create(dictation=dictation_row, run=note_run, transcript=confirmed,
                                        template_id=dictation_row.template_id,
                                        template_version=dictation_row.template_version,
                                        template_sha256=dictation_row.template_sha256, answer=answer,
                                        answer_sha256=sha(json.dumps(answer, sort_keys=True)))
    name = dm.PrintName.objects.filter(membership=membership).order_by('-id').first() or print_name(
        membership, 'Dr Signer Synthetic')
    signed = 'SYNTHETIC SIGNED NOTE\nElectronically signed by Dr Signer Synthetic.'
    under_it = dm.PracticeDetails.objects.filter(membership__workspace=membership.workspace).order_by('-id').first()
    signature = dm.NoteSignature.objects.create(dictation=dictation_row, draft=draft, print_name=name, text=signed,
                                                text_sha256=sha(signed), shown_sha256=sha('shown'), signed_by=author,
                                                signed_at=now, practice_details=under_it)
    dictation_row.state, dictation_row.signed_at, dictation_row.last_change_at = dm.Dictation.SIGNED, now, now
    dictation_row.save(update_fields=['state', 'signed_at', 'last_change_at'])
    return signature


def signed_when(one) -> str:
    """When the document ``one`` was signed, as its own paper says it: in the zone it was started in."""
    return printzone.stamp(one.signed_at, one.time_zone)


def handed_over(signed, revision):
    """The link the hand-over writes beside ``revision``, the document's that the signed dictation ``signed`` became."""
    return dm.DictationLink.objects.create(dictation=signed, signature=signed.signature, revision=revision,
                                           text_sha256=signed.signature.text_sha256)


def addendum_to(first, signed_at=None):
    """An addendum to the signed dictation ``first`` by its doctor, signed at ``signed_at``; one begun and not signed when
    that is None."""
    membership = models.Membership.objects.get(user=first.author, workspace=first.workspace)
    made = dictation(membership, state=dm.Dictation.REVIEW if signed_at is None else dm.Dictation.SIGNED,
                     signed_at=signed_at)
    dm.Dictation.objects.filter(pk=made.pk).update(adds_to=first)
    return made


def dictation_in_each_state(membership, *, now=None):
    """{state: a dictation of ``membership`` in that state}, one per state of EVERY_STATE."""
    return {state: dictation(membership, state=state, now=now) for state in EVERY_STATE}
