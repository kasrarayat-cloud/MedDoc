"""Destroying one document or a whole practice's data (release 1, D1; PHY-9, ORG-18 and FLOW-19 blockers; REG-27).

A management command only (dispose), never an HTTP route, run through the installer's --phase manage as a ruled act with
a committed declaration (A6):

    close(workspace_id)   Workspace.closed_at set: no new upload and no coding (studio.intake, studio.jobs), and the
                          practice leaves the console's routine lists. Reading stays on: the practice keeps its access
                          until it confirms in writing that it received its data or chose destruction (ORG-18 (4)).
                          DisposalEvent 'closed'.
    plan(scope)           a dry run: the rows per table, the file counts and the sha256 manifest of the files in scope,
                          as a DisposalEvent 'planned'. Nothing else changes.
    execute(plan)         the plan carried out by two different people, one who runs it and one who approves it
                          (FLOW-19 (3); OWNER DECISION D14). Refused (Refused) during an install or a switch-back
                          (switch_in_progress), while a job, a round or a send in scope is open or a hold its runs set
                          still stands, for a practice that was not closed first, with a stale plan (older than
                          PLAN_MAX_AGE, or rows or files that changed since), and when a row outside the scope refers to
                          the scope (ORG-18 (1)). Then, in ONE transaction: raw SQL deletes every table that holds PHI
                          (DISPOSAL_TABLES), children first - the database's foreign keys are deferred, so no schema change
                          is needed, and they are checked before the commit (SET CONSTRAINTS ALL IMMEDIATE); the Encounter
                          rows stay as tombstones (title and values blanked, pointers null, destroyed_at set), beside the
                          audit rows, which hold no PHI (OWNER DECISION D25, recommended: kept); for a whole practice the
                          memberships are turned off, every account with no membership in another practice not yet
                          destroyed (open, or closed with no completed disposal of the whole practice) and no operator
                          grant gets an unusable password, is made inactive and has its sessions ended, and the names on
                          its sign-in rows become keyed hashes (user rows stay: audit rows name them). In the same
                          transaction, before the commit, a DisposalEvent 'committed' (COMMITTED) records the deletion -
                          its plan, scope, rows per table and files - so the commit proves both or neither, and no
                          interrupt afterwards can leave a destruction unrecorded. After the
                          commit the files in scope are deleted, their folder synced and checked empty; a whole practice's
                          file key, when it has one, is destroyed (below); VACUUM (ANALYZE)
                          runs on the tables touched (never VACUUM FULL on this host: it locks each table); the counts
                          prove nothing in scope remains; and a DisposalEvent 'completed' (or 'failed') is written. The
                          certificate (certificate()) holds ids, counts, digests and names of people only, and says what
                          the command cannot reach.
                          'failed' is written only once the transaction's commit was attempted: its counts say
                          rows_destroyed 'yes' (committed; a file, the folder or a count afterwards failed - every error
                          after the commit ends here, never as an escape) or 'unknown' (the commit's own answer was lost),
                          and files['remaining_names'] lists what was left. An interrupt after the commit (Ctrl-C, or a
                          stop signal) ends the same way - recorded 'failed' and its certificate printed - and then goes
                          on as an interrupt: one guard holds the transaction and every step after its commit, and an
                          interrupt before the final event is sent is kept the same way. Under the dispose command a
                          stop signal or Ctrl-C is never raised from the commit on (STOP_SIGNAL_HOLD, refutation round
                          2): the commit and the run's record go to their end, the steps after the commit stop at their
                          next file or statement (refutation round 3: the statement in flight cancelled, none sent after
                          the signal, the step's problem recorded), and the command then ends with the signal's status;
                          each certificate and ledger line names only what committed.
                          Where an interrupt still comes while the final event is written (raised by anything but those
                          signals) the certificate says so as far as it can, and the 'committed' row is the record. A
                          transaction that rolled back writes nothing (NotDestroyed: nothing was destroyed). To finish a
                          failed or interrupted disposal, remove what stopped it and plan the same scope again: the new
                          plan takes in the files a run of the document
                          left (leftover_names: those its failed run recorded, and those its plan named), and a destroyed
                          document may be planned again while any of its files remains or its last run did not complete.
    replay(ledger)        after a restore from a backup older than a disposal - run BEFORE the site is opened - the
                          ledger's disposals whose rows were destroyed - 'committed' (whatever followed it),
                          'completed', and 'failed' with rows_destroyed 'yes' - carried out again and its missing rows
                          written back (needed on the new server; PHY-9). A whole practice is destroyed again as a
                          whole, with any document added to the restored copy after the disposal (counted in the
                          report). A 'failed' one whose commit's answer was lost ('unknown') may have destroyed nothing,
                          so it is never carried out again: unless its own 'committed' entry is in the ledger (its
                          commit did happen), the report lists it as a person's decision, and the person who decides to
                          destroy the scope plans it again and carries the plan out - that later entry, which a replay
                          does carry out, is what marks the first decided. Every entry's refusals - its files read too -
                          are checked before
                          anything is destroyed, so a replay either refuses having changed nothing or goes on; one that
                          stops partway reports, entry by entry, what it destroyed. The ledger is what
                          ledger_lines() prints: one signed line per DisposalEvent, so a line that was changed, or not
                          written by this installation, is refused before anything is touched; it is read line by line
                          on the newline alone. A ledger line - so a certificate, which ends with one, and a receipt -
                          holds a reason only as its digest (reason_digest), never its words: the DisposalEvent rows
                          keep the text, a replay's own events and the rows it writes back hold the digest.

What a disposal keeps (OWNER DECISION D25, a question for counsel, and named in every certificate): the audit trail
(AuditEvent) of each destroyed document still holds its decisions' code and line values and the sha256 of its original
and of the requests sent; the read records (AccessRecord) name its id, who read it and when; and a practice export made
before the destruction links each document's id to its title, until that copy is destroyed under the termination
runbook. Values and hashes, never the document's text - but a trace, not none. Release 4's billing tables stay
too (KEPT_MODELS; named in every certificate): they name each billed document's id beside its price, its charge
and their days, and keep what an operator typed - a bonus's note, Requested by and a payment's reference.

The practice's file key (F1's crypto-erase; studio.file_crypto, FileKey). A practice whose files were ever sealed has one
data key, kept wrapped in the database. A whole practice's disposal destroys it last - its rows committed as deleted and
none of its files left: the wrapped bytes overwritten and destroyed_at set, in a transaction of its own under the lock
every deletion takes (_destroy_file_key), the row kept to say so. A legal hold set since the rows went keeps the key, and
a key still alive is something left: the run is recorded 'failed', its certificate says so, a new plan of the practice
finishes it, and a replay of the ledger after a restore destroys the key the restore brought back. A document's disposal
leaves the key, which the practice's other files need. A dictation's recording keys (dictation.recording_key) are rows of
Dictation's tables, deleted with them. A practice that never sealed a file has no key, and nothing here mentions one.

What is deliberately not here: shred (it cannot be verified on this kind of disk; ORG-18 (2)) - the real purge is a
cryptographic erase.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
import re
import stat
import threading
import time
import unicodedata
import uuid
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone as dt_timezone

from django.apps import apps
from django.db import IntegrityError, connection, transaction
from django.db.models import Exists, F, OuterRef, Q
from django.utils import timezone
from django.utils.crypto import salted_hmac
from psycopg import pq

from . import console, jobs, legal_hold, models, session_store, sessions, storage
from .maintenance import hashed_signin_name
from dictation import audio_store as dictation_store  # Dictation Studio (DS-8): its files, its tables, its queue
from dictation import models as dictation_models
from dictation import sweeps as dictation_sweeps

log = logging.getLogger(__name__)

DisposalEvent, Encounter = models.DisposalEvent, models.Encounter
DOCUMENT, WORKSPACE = DisposalEvent.DOCUMENT, DisposalEvent.WORKSPACE
PLAN_MAX_AGE = timedelta(hours=24)
NAME_CHARS, REASON_CHARS, AUTHORIZATION_CHARS = 120, 2000, 200
TOMBSTONE_STATE = 'destroyed'  # Encounter.state of a tombstone: a fixed word, never a list state the page draws
# What the installer's --phase manage passes when it found no cpt-studio-web-next, -previous (or worker) container, so no
# install and no switch-back is under way (A6; Lane 6). Anything else, or nothing, refuses: the installer assumes no row
# is ever deleted while it runs (INSTALL.md 222-225; PHY-9).
SWITCH_STATE_VARIABLE, SWITCH_IDLE = 'CPT_STUDIO_SWITCH_STATE', 'idle'
LEDGER_SALT = 'studio.disposal.ledger'
UNSTORABLE = re.compile('[\x00\ud800-\udfff]')

# Every table that holds PHI (ORG-18's list), children first, each with its path to the encounter it belongs to. A row is
# in scope when that path leads to an encounter in scope. Cycles (SourceRevision and Clarification, EncounterContext and
# Assessment, Encounter's own pointers) are why the order is "children first as far as there is one" and why the deferred
# foreign keys matter: they are checked once, after the last delete and before the commit.
DISPOSAL_TABLES = (
    (models.ToolCall, 'exchange__run__encounter'),
    (models.ProviderExchange, 'run__encounter'),
    (models.InterpreterHoldRelease, 'hold__run__encounter'),
    (models.InterpreterHold, 'run__encounter'),
    (models.ProviderHoldRelease, 'hold__run__encounter'),
    (models.ProviderHold, 'run__encounter'),
    (models.DecisionInvalidation, 'decision__encounter'),
    (models.Decision, 'encounter'),
    (models.MemberAnswerRevocation, 'answer__encounter'),
    (models.FindingConfirmation, 'encounter'),
    (models.Clarification, 'encounter'),
    (models.MemberAnswer, 'encounter'),
    (models.CodeDecision, 'encounter'),
    # release 3 (FEATURES-SPEC R3-13, 2.6): the acts on found answers first, then the members' answers (which may name a
    # found answer), then the found answers, all before their round; AnswerHold and its release have no path to an
    # encounter
    (models.FoundAnswerAction, 'found_answer__round__encounter'),
    (models.CodingAnswer, 'encounter'),
    (models.FoundAnswer, 'round__encounter'),
    (models.ExportArtifact, 'encounter'),
    (models.ReportArtifact, 'encounter'),
    (models.Proposal, 'assessment__encounter'),
    (models.Job, 'encounter'),
    (models.Assessment, 'encounter'),
    (models.EncounterContext, 'encounter'),
    (models.EventInventory, 'encounter'),
    (models.RoutingRun, 'revision__encounter'),
    (models.CodingRound, 'encounter'),
    (models.ProviderRun, 'encounter'),
    (models.SourceRevision, 'encounter'),
    (models.SourceFile, 'encounter'),
)
# The models with a path to Encounter, SourceRevision or ProviderRun that a disposal keeps, and why. A model in neither
# list fails tests/test_disposal.py's model-graph test, so a new table cannot be forgotten.
KEPT_MODELS = {
    models.Encounter: 'the tombstone: title and values blanked, pointers null, destroyed_at set',
    models.AuditEvent: 'OWNER DECISION D25 (recommended): the audit rows hold no PHI and stay beside the tombstone',
    # release 4 (lane BC): billing's rows hold ids, cents, fixed keys and dates, and three fields an operator types -
    # a bonus's note (which the practice reads), Requested by and a payment's reference, never patient details - and
    # never a title, a file name or a document's text; they stay (a closed practice's money, R4-20), named in every
    # certificate (CANNOT_REACH; round 1 of the integration's refutation, INT-r1-5-4), and a destroyed document's rows
    # read "A destroyed document"
    models.BillableDocument: 'release 4 billing: ids and cents, no PHI; a charged document stays charged, and one '
                             'destroyed before its charge was written is charged from its kept coding.round_done '
                             'audit row (studio.billing._destroyed_done)',
    models.LedgerEntry: 'release 4 billing: the practice\'s money - ids, cents and dates, and an operator\'s typed '
                        'note, Requested by and payment reference (never patient details); append-only',
    models.BillingAccount: 'release 4 billing: how the practice pays and its credit limit, no PHI',
    models.MonthlyBill: 'release 4 billing: a monthly bill\'s close, counts and cents, no PHI',
    models.FundsRequest: 'release 4 billing: an owner\'s request to add funds, cents and ids, no PHI',
    # Dictation Studio (DS-8; V1-D-22): every model with a path to Workspace is in a disposal list or here too
    models.Membership: "a whole practice's memberships are turned off, never deleted: audit rows name the people (D1)",
    dictation_models.DictationAccess: "the practice's Dictation switch, an operator's append-only acts holding ids, a "
                                      "person's name and the reason's sha256: kept as the audit rows are",
    dictation_models.VendorCopyDeletion: "V1-D-22: the queue of the speech vendor's copies holds ids only and is never "
                                         'deleted; the certificate counts its rows',
    dictation_models.VendorCopyDeletionDone: "V1-D-22: each queue row's done mark, kept with its row",
    models.LegalHold: "the practice's legal holds, an operator's append-only acts holding ids, a person's name and the "
                      "reason's sha256: kept as the audit rows are",
    models.FileKey: "the practice's file key: a whole practice's is destroyed - its wrapped bytes overwritten, "
                    'destroyed_at set - and its row kept to say so (_destroy_file_key)',
}
CANNOT_REACH = (
    "Anthropic's copies of what was sent for coding, until its 30-day retention ends, unless zero data retention was "
    'expressly authorized.',
    "Deleted rows and the write-ahead log on the database's disk, until that volume is cryptographically erased. This "
    "host's disk is not encrypted, which is one reason it must never hold real PHI (PHY-13).",
    'Backups: any copy of the database or of the stored files that was taken before this destruction still holds this '
    'data, until that copy is destroyed or expires. No scheduled backup is taken on this host today (INSTALL.md).',
    'The audit trail it keeps (OWNER DECISION D25, for counsel): the destroyed documents\' audit rows still hold their '
    'decisions\' code and line values and the sha256 of each original and of every request sent, and the read records '
    'name the document ids, who read them and when. Values and hashes, not the documents\' text, but not "no trace".',
    'The billing records it keeps (release 4; a closed practice may still owe or be owed money, R4-20): the '
    'practice\'s account, bills and requests to add funds, and its ledger, which names each billed document\'s id '
    'beside its price, its charge and their days, and keeps what an operator typed - a bonus\'s note, who at the '
    'practice asked and a payment\'s reference. Ids, cents, dates and those words; never a title, a file name or a '
    'document\'s text.',
    'A practice export made before the destruction (export_workspace) links each document id to its title, until that '
    'copy is destroyed under the termination runbook.',
    # Dictation Studio (V1-D-22), verbatim; ELEVENLABS_COPIES and ANTHROPIC_NOTE_COPIES below name them
    "ElevenLabs' copies of this practice's dictations, each recording and its transcript in the account's "
    'speech-to-text history: each transcript we can name is deleted by us after our audio is deleted, where the '
    "vendor-copy setting allows it, and kept until the owner's go where it does not; whether that delete also "
    "removes the vendor's recording is not confirmed; those of the dictations this certificate covers that were not "
    'yet deleted when it was made are counted on it; a send whose outcome was never known, that ended in a server '
    'error, or whose answer could not be read may have left copies we cannot name; its debugging and moderation '
    'logs may still keep related data, and deleted items stay in its backups up to 30 days.',
    "Anthropic's copies of what was sent to write a note (each transcript, every Write again and Try "
    'again included, whether the note was signed, discarded or never finished), until its 30-day retention ends, '
    'unless zero data retention was expressly authorized.',
)
ELEVENLABS_COPIES, ANTHROPIC_NOTE_COPIES = CANNOT_REACH[-2:]
MISFILED_REMINDER = ('A single misfiled document also starts the incident procedure and the breach assessment (ORG-18 '
                     "(3)): record it in the incident log and tell the practice whose document it was.")


class Refused(Exception):
    """The command declines; ``reasons`` are the sentences the operator reads (ids, counts and fixed words only)."""

    def __init__(self, *reasons):
        super().__init__(' '.join(reasons))
        self.reasons = list(reasons)


# --- a stop signal held while a commit runs (release 1 refutation round 2, disposal-0 to disposal-4) ----------------------

STOP_CANCEL_SECONDS = 5.0  # how long the cancel request for a statement in flight may take (psycopg's own, on Ctrl-C)
STOP_WATCH_SECONDS = 0.0005  # how often a statement a stop signal came just before is looked at until it is in flight


class StopSignalHold:
    """The dispose command's stop signals - SIGTERM, SIGHUP and Ctrl-C (studio.management.commands.dispose) - held where
    raising one left a record naming what never committed, or none: raised inside Django's Atomic.__exit__ or psycopg's
    commit, an interrupt became another error, left the transaction open under the records written next, or left libpq
    busy for every later statement (refutation round 2, disposal-0 to disposal-4).

        hold()          a transaction that destroys or records begins to commit - destroy's, close's, a plan's row, a
                        replay's ledger rows: from here the first stop signal is kept, not raised, so the commit and the
                        run's record go to their end, until the command's next safe point. Once a run committed, nothing
                        releases it before the command has recorded and printed what the run did.
        cancelling()    after a destruction's commit, while its files are removed, its VACUUM (ANALYZE) runs and its
                        counts are taken: the steps stop at the next safe point - the next file (_remove_files), the next
                        statement (before_statement: once a stop signal was kept no statement is sent, refutation round 3,
                        disposal-1) - and the steps left are skipped (``pending``); a stop signal also cancels the
                        statement in flight - a cancel request, so the statement ends on an error the step records and the
                        connection answers again - and one it came just before, as it was handed to psycopg, once it is in
                        flight (_cancel_once_sent). Never around a statement that writes: writing() is around the one
                        step that does.
        writing()       inside cancelling(), while the practice's file key is destroyed (_destroy_file_key): a stop signal
                        is kept, and keeps the next statement from being sent, as in every step - the key's transaction
                        then rolls back whole -, but no statement in flight is cancelled, nor the commit.
        safe_point()    one of the command's own: a kept stop signal is raised there - before a replay's next ledger
                        entry, once a plan's row is printed (before its manifest is read again: refutation round 3,
                        disposal-0) and once the command printed everything; with none, a signal raises where the command
                        is again, until the next hold().
        keep()          the command's handler asks it first: whether the signal was kept.

    The longest a stop signal is held (refutation round 3): close's commit, or a plan's row (its INSERT), and the lines
    that print it - a plan's manifest is read and printed again unheld, so a signal then ends the command between two
    chunks of a file; a destruction's commit, then the step after it under way up to its next safe point - one file's
    deletion, STOP_CANCEL_SECONDS for the cancel of its statement in flight, or, once the file key's step waits for the
    lock of the deletions (legal_hold), its statement under way and its commit - and then the run's record, whose count of
    the audit rows kept and whose INSERT run to their end (the record is what the hold is for), and its certificate's
    print; a replay, its ledger rows' commit, then each entry as a destruction, acted on before the next entry.

    Armed by the command alone (reset): a caller of this module that is not the command holds nothing."""

    def __init__(self):
        self.reset(armed=False)

    def reset(self, *, armed):
        self.armed, self.holding, self.cancels, self.pending, self._cancelling = armed, False, False, None, False
        # the connection a statement of the steps after a commit is being handed to (before_statement), and the thread
        # that cancels it once it is in flight when a stop signal came just before (_cancel_once_sent)
        self.sending, self._watcher = None, None

    def hold(self) -> bool:
        """From here a stop signal is kept (see the class); True, so a commit's mark can be this very call."""
        if self.armed:
            self.holding = True
        return True

    @contextmanager
    def cancelling(self):
        """While the body runs, a stop signal also cancels the statement in flight, and - armed - no statement is sent
        once one was kept (before_statement; see the class)."""
        before, self.cancels = self.cancels, True
        try:
            if self.armed:
                with connection.execute_wrapper(self.before_statement):
                    yield
            else:
                yield
        finally:
            self.cancels = before

    @contextmanager
    def writing(self):
        """Around the one step after a commit that writes (see the class): nothing in flight is cancelled."""
        before, self.cancels = self.cancels, False
        try:
            yield
        finally:
            self.cancels = before

    def before_statement(self, execute, sql, params, many, context):
        """cancelling()'s execute wrapper, around each statement of the steps after a commit: a safe point - a stop
        signal kept already ends the step here (raised), and the statement is never sent (refutation round 3,
        disposal-1: one landing between two statements no longer lets the next run, a VACUUM or a count waiting on
        another session's lock with it). While the statement is handed to psycopg, ``sending`` names the connection, so a
        stop that comes before it is in flight has it cancelled once it is (keep); that thread is waited for before this
        returns, so no cancel request outlives its statement to reach the next one."""
        self.sending = connection.connection
        try:
            if self.pending is not None:
                raise self.pending
            return execute(sql, params, many, context)
        finally:
            self.sending = None
            watcher, self._watcher = self._watcher, None
            if watcher is not None:
                watcher.join(STOP_CANCEL_SECONDS + 1)

    def keep(self, interrupt) -> bool:
        """The command's handler: True when ``interrupt`` (the stop signal's) is kept - the first one, acted on at the
        command's next safe point - and, where cancelling() says so, the statement in flight cancelled, or the one
        being handed to psycopg cancelled once it is in flight; False when the handler raises it where the command is."""
        if not (self.armed and self.holding):
            return False
        if self.pending is None:
            self.pending = interrupt
        if self.cancels and not self._cancelling:
            self._cancelling = True
            try:
                if not _cancel_statement_in_flight() and self.sending is not None and self._watcher is None:
                    self._watcher = _cancel_once_sent(self, self.sending)
            finally:
                self._cancelling = False
        return True

    def safe_point(self) -> None:
        """One of the command's safe points: a stop signal kept since the last hold() is raised here; with none, from here
        a signal raises where the command is."""
        self.holding = False
        interrupt, self.pending = self.pending, None
        if interrupt is not None:
            raise interrupt


STOP_SIGNAL_HOLD = StopSignalHold()


def _cancel_statement_in_flight() -> bool:
    """A cancel request for the statement this thread's connection has in flight, if one is (as psycopg sends on
    Ctrl-C): the statement ends on an error result, read as one, so the connection answers again - nothing is raised
    through psycopg. Whether a cancel was sent. Never raises: a statement that is not cancelled runs to its end, and the
    stop waits for it."""
    try:
        raw = connection.connection
        if raw is not None and raw.pgconn.transaction_status == pq.TransactionStatus.ACTIVE:
            raw.cancel_safe(timeout=STOP_CANCEL_SECONDS)
            return True
    except Exception:  # noqa: BLE001 - see above
        pass
    return False


def _cancel_once_sent(hold, raw):
    """A thread cancelling the statement the connection ``raw`` was being handed as a stop signal came (keep: not in
    flight yet, so no cancel could reach it) once it is in flight - as psycopg's cancel requests are made to be sent
    while the connection is busy - for as long as hold.before_statement still hands that statement over, and
    STOP_CANCEL_SECONDS at most, its cancel request included; None when no thread could be started. before_statement
    waits for the thread longer than that, so no other statement is sent meanwhile and no cancel request outlives it.
    Never raises (it runs in the signal handler): a statement that is not cancelled runs to its end, and the stop waits
    for it."""
    def watch():
        deadline = time.monotonic() + STOP_CANCEL_SECONDS
        try:
            while hold.sending is raw:
                left = deadline - time.monotonic()
                if left <= 0:
                    return
                if raw.pgconn.transaction_status == pq.TransactionStatus.ACTIVE:
                    raw.cancel_safe(timeout=left)
                    return
                time.sleep(STOP_WATCH_SECONDS)
        except Exception:  # noqa: BLE001 - see above
            pass
    try:
        thread = threading.Thread(target=watch, name='dispose-stop-cancel', daemon=True)
        thread.start()
    except Exception:  # noqa: BLE001 - see above
        return None
    return thread


# --- who, why and under which authority ------------------------------------------------------------------------------------

def _clean(value, label, limit, *, required=True) -> str:
    text = ' '.join(str(value or '').split())
    if required and not text:
        raise Refused(f'{label} is required.')
    if len(text) > limit:
        raise Refused(f'{label} can be at most {limit} characters.')
    if UNSTORABLE.search(text):
        raise Refused(f'{label} contains a NUL character or an invalid Unicode code point.')
    return text


def name_as_recorded(value) -> str:
    """A person's name as it is recorded and compared: Unicode NFKC (a composed and a decomposed accent, a no-break and an
    ordinary space, a full-width and an ordinary letter are one spelling), every character no one can see or type removed
    (studio.console.hidden: format characters such as zero-width spaces and direction marks, controls, the
    default-ignorable ranges, blank glyphs) - then NFKC again, since a removed character can have stood between a letter
    and its accent - and runs of white space made one space."""
    text = unicodedata.normalize('NFKC', str(value or ''))
    text = ''.join(ch for ch in text if ch.isspace() or not console.hidden(ch))
    return ' '.join(unicodedata.normalize('NFKC', text).split())


SCRIPTS = ('LATIN', 'CYRILLIC', 'GREEK')  # their look-alike letters: one name never mixes two of them
# what a reader takes for an apostrophe or a dash, made ASCII's when two names are compared - and every dash of Unicode
# category Pd, and a space followed by combining marks: what NFKC makes of a spacing accent used as an apostrophe
# (U+00B4, U+0384, U+1FBF, U+1FFD: 'O\u00b4Brien' is 'O \u0301Brien' once normalized)
APOSTROPHES = frozenset('\u0060\u00b4\u02b9\u02bb\u02bc\u02bd\u02c8\u02ca\u055a\u05f3\u2018\u2019\u201b\u2032'
                        '\ua78b\ua78c\uff07\u0384\u1fbd\u1fbf\u1ffd\u1ffe')
DASHES = frozenset('\u2212\u02d7\u2043')
LETTER_WITH = re.compile(r'LATIN (CAPITAL|SMALL) LETTER ([A-Z]) WITH ')  # a stroke, a bar, a hook, ...
DRAWN_AS = {'\u00d0': 'D', '\u00f0': 'd'}  # the eth, drawn as a D with stroke


def scripts_of(name) -> set:
    """The scripts of SCRIPTS that ``name``'s letters are written in (by each letter's Unicode name)."""
    return {word for word in (unicodedata.name(ch, '').split(' ', 1)[0] for ch in name if ch.isalpha())
            if word in SCRIPTS}


def _plain_marks(text) -> str:
    """``text`` - already NFKC - with every apostrophe and dash variant made ASCII's ' and -: those of APOSTROPHES and
    DASHES, every dash of category Pd, and a space followed by combining marks (a spacing accent NFKC split)."""
    out, index = [], 0
    while index < len(text):
        ch = text[index]
        if ch == ' ' and index + 1 < len(text) and unicodedata.category(text[index + 1]).startswith('M'):
            index += 1
            while index < len(text) and unicodedata.category(text[index]).startswith('M'):
                index += 1
            out.append("'")
            continue
        out.append("'" if ch in APOSTROPHES else '-' if ch in DASHES or unicodedata.category(ch) == 'Pd' else ch)
        index += 1
    return ''.join(out)


def _base_letter(ch) -> str:
    """A Latin letter with a stroke, a bar, a hook or the like that NFKD does not decompose (Ł ø đ ħ ŧ ƀ ...) as its
    base letter, read from its Unicode name (LETTER_WITH); the eth, drawn as a D with stroke, as D (DRAWN_AS)."""
    if ch in DRAWN_AS:
        return DRAWN_AS[ch]
    match = LETTER_WITH.match(unicodedata.name(ch, ''))
    if match is None or unicodedata.decomposition(ch):
        return ch
    return match.group(2) if match.group(1) == 'CAPITAL' else match.group(2).lower()


def comparison_key(value) -> str:
    """How two given names are compared (two_people), in this order: as recorded (name_as_recorded: NFKC first, nothing
    invisible); apostrophe and dash variants made ASCII's (_plain_marks); accents and every other combining mark dropped
    (NFKD); a letter with a stroke read as its base letter (_base_letter: Ł/L, ø/o, đ/d, ħ/h); case folded, the dotless
    i read as i (Turkish capitals and small letters match); white space collapsed. Generous on purpose: two people
    refused as one write fuller names; one person accepted as two defeats the rule."""
    text = _plain_marks(name_as_recorded(value))
    text = ''.join(ch for ch in unicodedata.normalize('NFKD', text) if not unicodedata.category(ch).startswith('M'))
    text = ''.join(_base_letter(ch) for ch in text)
    return ' '.join(text.casefold().replace('\u0131', 'i').split())


def breaks_a_line(ch) -> bool:
    """Whether Python reads ``ch`` as the end of a line, as str.splitlines does: the newline and carriage return, the
    vertical tab and form feed, the file, group and record separators, U+0085, U+2028 and U+2029."""
    return len(f'x{ch}x'.splitlines()) > 1


def person(value, label='--by') -> str:
    """A named person (a ruled act's --by or --approved-by) as recorded (name_as_recorded): refused when it holds a line
    break (breaks_a_line: a name is one line - recorded, a break would only have become a space), when nothing visible
    is left of it, when it is longer than NAME_CHARS, or when its letters mix two of the Latin, Cyrillic and Greek
    scripts, whose look-alike letters let one name read as another."""
    given = str(value or '')
    if any(breaks_a_line(ch) for ch in {*given, *unicodedata.normalize('NFKC', given)}):
        raise Refused(f'{label} is one line: it holds a line break (a newline, U+0085, U+2028, U+2029 or the like).')
    name = name_as_recorded(value)
    if not name:
        raise Refused(f'{label} is required: a person\'s name, with at least one visible character.')
    if len(name) > NAME_CHARS:
        raise Refused(f'{label} can be at most {NAME_CHARS} characters.')
    if len(scripts_of(name)) > 1:
        raise Refused(f'{label} mixes Latin, Cyrillic or Greek letters, which can make one name read as another; write '
                      'it in one script.')
    return name


def reason_text(value) -> str:
    """The reason, as read from its file (never argv): required, at most REASON_CHARS."""
    text = str(value or '').strip()
    if not text:
        raise Refused('The reason file is empty.')
    if len(text) > REASON_CHARS or UNSTORABLE.search(text):
        raise Refused(f'The reason can be at most {REASON_CHARS} characters, with no NUL character.')
    return text


REASON_DIGEST_FORM = re.compile(r'sha256:[0-9a-f]{64}')


def reason_digest(reason) -> str:
    """How a disposal's reason leaves the database (release 1 refutation phileak-0): 'sha256:<hex>' of the text a
    DisposalEvent row holds (reason_text: the reason file's text, its leading and trailing white space removed - so not
    the sha256 of the file's bytes that a receipt records). Every ledger entry and certificate carries this, never the
    words: an operator writes the reason freely (a misfiled document's reason can name its patient), and a certificate
    and the ledger go into receipts and logs and beside the backups. A reason that is such a digest already - the reason
    of a replay's own events, and of a ledger row the replay wrote back: neither knows the text - is kept as it is, so a
    row's ledger line is the same before and after a restore; no reason is ''."""
    text = str(reason or '')
    if not text or REASON_DIGEST_FORM.fullmatch(text):
        return text
    return 'sha256:' + hashlib.sha256(text.encode('utf-8', 'surrogatepass')).hexdigest()


def authorization(value, *, required) -> str:
    return _clean(value, '--authorization-ref', AUTHORIZATION_CHARS, required=required)


def two_people(by, approved_by):
    """(runner, approver), as recorded: two different named people (FLOW-19 (3)), compared by comparison_key - so two
    spellings of one name that read the same are one person - and neither name mixing scripts (person)."""
    runner, approver = person(by, '--by'), person(approved_by, '--approved-by')
    if comparison_key(by) == comparison_key(approved_by):
        raise Refused('The person who runs a destruction and the person who approves it must be two different people.')
    return runner, approver


def switch_in_progress() -> str:
    """'' when the installer said no install and no switch-back is under way, else the refusal's sentence. The answer
    comes from the installer (SWITCH_STATE_VARIABLE, which its --phase manage sets to SWITCH_IDLE only after finding no
    -next or -previous container): a command started any other way refuses (fail closed). The tests patch this."""
    state = os.environ.get(SWITCH_STATE_VARIABLE, '')
    if state == SWITCH_IDLE:
        return ''
    if not state:
        return ('The installer did not say that no install or switch-back is under way; a destruction runs only through '
                "the installer's --phase manage.")
    return 'An install or a switch-back is under way; a destruction waits until it has finished.'


# --- the scope ---------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Scope:
    """What a disposal covers: one document, or a whole practice (every document of it)."""
    kind: str
    workspace_id: uuid.UUID
    encounter_ids: tuple = field(default=())

    def encounters(self):
        """The scope's encounters as a subquery: the document's, or every one of the practice."""
        if self.kind == WORKSPACE:
            return Encounter._base_manager.filter(workspace_id=self.workspace_id).values('pk')
        return Encounter._base_manager.filter(pk__in=list(self.encounter_ids)).values('pk')

    def label(self) -> str:
        return f'practice {self.workspace_id}' if self.kind == WORKSPACE else f'document {self.encounter_ids[0]}'


def _uuid(value, label):
    try:
        return uuid.UUID(str(value))
    except (TypeError, ValueError, AttributeError):
        raise Refused(f'{label} is not an id.') from None


def document_scope(encounter_id) -> Scope:
    encounter = Encounter._base_manager.filter(pk=_uuid(encounter_id, 'The document')).first()
    if encounter is None:
        raise Refused(f'No document has the id {encounter_id}.')
    return Scope(DOCUMENT, encounter.workspace_id, (encounter.pk,))


def workspace_scope(workspace_id) -> Scope:
    workspace = models.Workspace.objects.filter(pk=_uuid(workspace_id, 'The practice')).first()
    if workspace is None:
        raise Refused(f'No practice has the id {workspace_id}.')
    ids = tuple(sorted(Encounter._base_manager.filter(workspace_id=workspace.pk).values_list('pk', flat=True)))
    return Scope(WORKSPACE, workspace.pk, ids)


def scope_rows(model, scope):
    """The rows of ``model`` (one of DISPOSAL_TABLES) in ``scope``."""
    path = dict(DISPOSAL_TABLES)[model]
    return model._base_manager.filter(**{f'{path}__in': scope.encounters()})


def row_counts(scope) -> dict:
    """{table: rows in scope} for every table of DISPOSAL_TABLES, and of Dictation's (DICTATION_TABLES, DS-8)."""
    counts = {model._meta.db_table: scope_rows(model, scope).count() for model, _ in DISPOSAL_TABLES}
    counts.update({model._meta.db_table: dictation_rows(model, scope).count() for model in dictation_models_listed()})
    return counts


def named_in_scope(scope) -> set:
    """The storage names the scope's rows name: its originals and its converted PDFs."""
    names = set(scope_rows(models.SourceFile, scope).values_list('storage_name', flat=True))
    names.update(scope_rows(models.CodingRound, scope).filter(view_pdf_storage_name__isnull=False)
                 .exclude(view_pdf_storage_name='').values_list('view_pdf_storage_name', flat=True))
    return names


def leftover_names(scope) -> set:
    """The files of a document a run of it left that are still on the disk: those a failed run recorded as left
    (files['remaining_names']), and those its plans and its 'committed' event named (files['names']) - for a run
    interrupted, or unrecorded, before it could say what it left. What a new plan of the document finishes; their rows
    are gone, so no row names them any more. A whole practice's left-overs lie in its folder, which its plan reads
    anyway: none here."""
    if scope.kind != DOCUMENT:
        return set()
    events = DisposalEvent.objects.filter(stage__in=(DisposalEvent.FAILED, DisposalEvent.PLANNED, COMMITTED),
                                          scope=DOCUMENT, workspace_id=scope.workspace_id,
                                          encounter_ids__contains=[str(pk) for pk in scope.encounter_ids])
    found = set()
    for files in events.values_list('files', flat=True):
        for name in [*((files or {}).get('remaining_names') or ()), *((files or {}).get('names') or ())]:
            try:
                os.lstat(disk_path(name))
            except FileNotFoundError:
                continue
            except storage.StoreRefused:
                pass  # refused below with every other name outside the practice's folder
            found.add(name)
    return found


def sealing_copies(names) -> set:
    """The sealed copies a run of seal_stored_files that died left beside the originals of ``names``
    (storage.sealing_copy), which no row names: a document's disposal takes them with their files. A practice's lie in
    its folder, which its plan reads anyway, and a dictation's in its own (dictation_file_names)."""
    found = set()
    for name in names:
        copy = storage.sealing_copy(name)
        try:
            os.lstat(disk_path(copy))
        except (OSError, storage.StoreRefused):
            continue  # none there, or none to be seen: where that is wrong, its file's own check refuses (scope_files)
        found.add(copy)
    return found


def scope_files(scope) -> list:
    """Every file in scope, by storage name, sorted: the files its rows name, those a failed run of this scope left
    (leftover_names), a sealing run's copy of any of them (sealing_copies), and for a whole practice every entry of its
    folder (an upload that failed before release 1 can have left one no row names). Refused - nothing is destroyed that
    the command does not understand - for an entry of the folder that is not a regular file, and for any name outside
    the practice's own folder: a row of one practice that names another's file is a corrupted or crafted row, and the
    other practice's file is never destroyed for it."""
    names = named_in_scope(scope) | leftover_names(scope)
    names |= sealing_copies(names)
    foreign = [name for name in names if not own_file(scope.workspace_id, name)]
    if foreign:
        raise Refused(f'{len(foreign)} file name(s) in scope lie outside the practice\'s own folder, or are no stored '
                      'file\'s name; nothing was destroyed.')
    if scope.kind == WORKSPACE:
        folder = storage.workspace_folder(scope.workspace_id)
        for name, kind in storage.folder_entries(folder):
            if kind != storage.FILE:
                raise Refused(f"The practice's folder holds an entry that is not a stored file ({kind}); it was left "
                              'as it is, and nothing was destroyed.')
            names.add(f'{scope.workspace_id}/{name}')
    names.update(dictation_file_names(scope))  # DS-8: the dictations' files, by 'dictation/...' name
    return sorted(names)


def manifest(names) -> list:
    """[{name, bytes, sha256}] of every file in ``names``, read from the disk ('' and None for one that is missing)."""
    entries = []
    for name in names:
        try:
            path = disk_path(name)
            size, digest = storage.file_digest(path)
        except FileNotFoundError:
            size, digest = None, ''
        except storage.StoreRefused:
            raise Refused('A file in scope is named outside the original store; nothing was destroyed.') from None
        except OSError as exc:
            raise Refused(f'A file in scope cannot be read ({type(exc).__name__}); nothing was destroyed.') from None
        entries.append({'name': name, 'bytes': size, 'sha256': digest})
    return entries


COMMITTED_NOTE = re.compile(r'(?:^|; )committed=([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})(?:;|$)')


def committed_of(entry) -> str:
    """The id of the 'committed' DisposalEvent a run's final event names in its notes (committed=<id>), or ''."""
    match = COMMITTED_NOTE.search(str((entry or {}).get('notes') or ''))
    return match.group(1) if match else ''


def canonical(value) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')


def manifest_digest(entries) -> str:
    return hashlib.sha256(canonical(entries)).hexdigest()


def file_counts(entries) -> dict:
    present = [entry for entry in entries if entry['bytes'] is not None]
    return {'files': len(present), 'bytes': sum(entry['bytes'] for entry in present),
            'missing': len(entries) - len(present)}


# --- Dictation Studio's rows and files (DS-8; revision 5's V1-D-22) -------------------------------------------------------
# A practice's scope covers every dictation of it; a document's, the dictations it became (DictationLink, to a revision
# of the document) and every addendum to those, signed or not (Dictation.adds_to), found before anything is deleted.
# Their tables (dictation.sweeps.TABLES: children first, each with
# its path to its Dictation) and, for a whole practice only, the names to print (DICTATION_PRACTICE_TABLES) are deleted
# in the disposal's transaction; one VendorCopyDeletion row is written there for each speech run that holds a
# transcription_id; their files - every entry under STATE_DIR/dictation/<practice>/ for a practice, each of its
# dictations' folders for a document - join the manifest as 'dictation/<practice>/<dictation>/<file>' and are deleted
# after the commit beside the originals, the practice's dictation folder proved empty and removed.
DICTATION_TABLES = dictation_sweeps.TABLES
# the names to print, and what prints under the practice's own
DICTATION_PRACTICE_TABLES = ((dictation_models.PrintName, 'membership__workspace'),
                             (dictation_models.PracticeDetails, 'membership__workspace'))
DICTATION_FILE_PREFIX = 'dictation/'


def dictation_models_listed() -> list:
    """Every Dictation model a disposal deletes, in its order: the dictations' tables, then the practice's."""
    return [model for model, _ in DICTATION_TABLES] + [model for model, _ in DICTATION_PRACTICE_TABLES]


def dictation_ids(scope):
    """The dictations ``scope`` covers, as a query of their ids: a practice's every one, a document's those it became
    and the addenda to them."""
    found = dictation_models.Dictation.objects
    if scope.kind == WORKSPACE:
        return found.filter(workspace_id=scope.workspace_id).values('pk')
    own = found.filter(link__revision__encounter__in=scope.encounters()).values('pk')
    return found.filter(Q(pk__in=own) | Q(adds_to__in=own)).values('pk')


def dictation_rows(model, scope, ids=None):
    """The rows of ``model`` (a Dictation model a disposal deletes) in ``scope``; ``ids``: the dictations, as found
    before the deletes (the links that lead a document to its dictations are deleted with them)."""
    practice = dict(DICTATION_PRACTICE_TABLES)
    if model in practice:
        if scope.kind != WORKSPACE:
            return model._base_manager.none()
        return model._base_manager.filter(**{practice[model]: scope.workspace_id})
    path = dict(DICTATION_TABLES)[model]
    ids = dictation_ids(scope) if ids is None else ids
    return model._base_manager.filter(**({f'{path}__in': ids} if path else {'pk__in': ids}))


def _delete_dictation_rows(scope, ids) -> dict:
    """In the disposal's transaction: the queue rows of the speech runs that hold a transcription_id (V1-D-22), then
    every Dictation table's rows in scope, one raw statement each; {table: rows deleted}."""
    dictation_sweeps.queue_vendor_copies(ids, dictation_models.VendorCopyDeletion.DISPOSAL)
    deleted = dictation_sweeps.delete_dictations(ids, DICTATION_TABLES)
    for model, _ in DICTATION_PRACTICE_TABLES:
        deleted[model._meta.db_table] = 0
        if scope.kind == WORKSPACE:
            query = dictation_rows(model, scope).values('pk').query
            subquery, params = query.sql_with_params()
            quote = connection.ops.quote_name
            with connection.cursor() as cursor:
                cursor.execute(f'DELETE FROM {quote(model._meta.db_table)} WHERE {quote(model._meta.pk.column)} IN '
                               f'({subquery})', params)
                deleted[model._meta.db_table] = cursor.rowcount
    return deleted


def _dictation_left(scope, ids) -> dict:
    """{table: rows still there} of the Dictation tables, by the dictations found before the deletes."""
    return {model._meta.db_table: dictation_rows(model, scope, ids).count() for model in dictation_models_listed()}


def _dictation_parts(name):
    """(practice, dictation, file) of a 'dictation/<practice>/<dictation>/<file>' name, the ids canonical; else
    storage.StoreRefused (the refusal every reader of a name already handles)."""
    parts = name.split('/') if isinstance(name, str) and '\x00' not in name else []
    if len(parts) != 4 or parts[0] != 'dictation' or parts[3] in ('', '.', '..'):
        raise storage.StoreRefused('not a dictation file name')
    for part in parts[1:3]:
        try:
            if str(uuid.UUID(part)) != part:
                raise ValueError
        except ValueError:
            raise storage.StoreRefused('not a dictation file name') from None
    return parts[1], parts[2], parts[3]


def is_dictation_file(name) -> bool:
    return isinstance(name, str) and name.startswith(DICTATION_FILE_PREFIX)


def disk_path(name):
    """The path of a file a disposal names: an original's (storage.stored_path), or a dictation file's, inside
    STATE_DIR/dictation, its practice's and its dictation's folders checked never to be links (storage.StoreRefused)."""
    if not is_dictation_file(name):
        return storage.stored_path(name)
    practice, dictation, file_name = _dictation_parts(name)
    folder = dictation_store.root_path() / practice / dictation
    for part in (folder.parent.parent, folder.parent, folder):  # the store's root, the practice's, the dictation's
        try:
            if os.path.islink(part):
                raise storage.StoreRefused('a symbolic link')
        except OSError:
            raise storage.StoreRefused('a folder that cannot be looked at') from None
    return folder / file_name


def own_file(workspace_id, name) -> bool:
    """Whether ``name`` is one of practice ``workspace_id``'s own files: an original in its folder
    (storage.in_practice_folder; a sealing run's copy is judged by the file it is of), or a dictation file under its own
    dictation folder."""
    if not is_dictation_file(name):
        return storage.in_practice_folder(workspace_id, storage.sealing_copy_of(name))
    try:
        practice, _, _ = _dictation_parts(name)
        disk_path(name)
    except storage.StoreRefused:
        return False
    return practice == str(workspace_id)


def _delete_disk_file(name) -> bool:
    """Remove the file ``name`` names, as storage.delete_stored does an original: True when one was removed, False when none
    was there (once its row is gone the orphan sweep may take it first)."""
    if not is_dictation_file(name):
        return storage.delete_stored(name)
    path = disk_path(name)
    try:
        if not stat.S_ISREG(os.lstat(path).st_mode):
            raise storage.StoreRefused('not a stored file')
        os.unlink(path)
    except FileNotFoundError:
        return False
    return True


def dictation_file_names(scope) -> set:
    """Every Dictation file in scope, by its 'dictation/...' name: each entry of a practice's dictation folder, or of a
    document's dictations' folders, and each file a row names. Refused - nothing is destroyed that the command does not
    understand - for an entry that is not a regular file in a dictation's folder, or that is not a dictation's folder in
    the practice's."""
    ids = sorted(str(pk) for pk in dictation_ids(scope).values_list('pk', flat=True))
    practice = str(scope.workspace_id)
    names = set()
    for entry in dictation_store.stored_entries(scope.workspace_id):
        if scope.kind != WORKSPACE and entry.dictation not in ids:
            continue  # a document's disposal reads its own dictations' folders only
        if entry.dictation is None or entry.kind != 'file':
            raise Refused("The practice's dictation folder holds an entry that is not a stored file; it was left as it "
                          'is, and nothing was destroyed.')
        names.add(f'dictation/{practice}/{entry.dictation}/{entry.name}')
    folder = dictation_store.root_path() / practice
    if scope.kind == WORKSPACE and folder.is_dir() and not folder.is_symlink():
        for dictation in folder.iterdir():
            try:
                if str(uuid.UUID(dictation.name)) != dictation.name:
                    raise ValueError
            except ValueError:
                raise Refused("The practice's dictation folder holds a folder that is no dictation's; it was left as it "
                              'is, and nothing was destroyed.') from None
    named = dictation_sweeps.named_files([uuid.UUID(pk) for pk in ids])
    names.update(f'dictation/{practice}/{dictation}/{name}' for dictation, name in named if name)
    return names


def _dictation_folders_left(scope, names) -> list:
    """After the files are deleted: each dictation folder of the scope emptied is removed (a whole practice's own
    folder too, once empty), and every file still in them is named as left."""
    practice = str(scope.workspace_id)
    folder = dictation_store.root_path() / practice
    if scope.kind == WORKSPACE:
        dictations = sorted(path.name for path in folder.iterdir()) if folder.is_dir() and not folder.is_symlink() else []
    else:
        dictations = sorted({_dictation_parts(name)[1] for name in names if is_dictation_file(name)})
    left = []
    for dictation in dictations:
        path = folder / dictation
        entries = storage.folder_entries(path)
        left += [f'dictation/{practice}/{dictation}/{name}' for name, _ in entries]
        if not entries and path.is_dir() and not path.is_symlink():
            storage.remove_empty_folder(path)
    if scope.kind == WORKSPACE and not storage.folder_entries(folder) and folder.is_dir() and not folder.is_symlink():
        storage.remove_empty_folder(folder)
    return left


def vendor_copy_counts(scope, dictation_ids_removed=()) -> dict:
    """V1-D-22's certificate counts, in the disposal's scope (a practice's by its id; a document's by the dictations it
    removed, read before its commit): the deletes confirmed (a row with its done row) and the copies left, by the kinds a
    row can record - 'no_id' (may be at the vendor), 'waiting' under DICTATION_VENDOR_DELETE 'hold', 'not_confirmed'
    under 'delete'. A zero left only when every row has its done row."""
    from django.conf import settings
    rows = dictation_models.VendorCopyDeletion.objects.all()
    if scope.kind == WORKSPACE:
        rows = rows.filter(workspace_id=scope.workspace_id)
    else:
        rows = rows.filter(dictation_id__in=list(dictation_ids_removed))
    confirmed = rows.filter(done__isnull=False).count()
    left = rows.filter(done__isnull=True)
    no_id, named = left.filter(no_id=True).count(), left.filter(no_id=False).count()
    hold = settings.DICTATION_VENDOR_DELETE == 'hold'
    return {'confirmed': confirmed, 'left': no_id + named, 'no_id': no_id, 'waiting': named if hold else 0,
            'not_confirmed': 0 if hold else named}


# --- the refusals ----------------------------------------------------------------------------------------------------------

def open_work(scope, *, holds_only=False) -> list:
    """Sentences for whatever in scope is still under way: a queued or running job or round, a send reserved or in
    flight, or a hold one of its runs set that no release ended (deleting it would lift an installation-wide hold).
    ``holds_only``: the holds alone - a replay, which runs only while the worker is stopped, so a queued or running row of
    a restored database is no work in progress and is destroyed with the rest."""
    found = []
    jobs_, runs_, holds_ = (dictation_models.DictationJob, dictation_models.DictationRun, dictation_models.DictationHold)
    dictation_checks = (  # Dictation Studio (DS-8): its work and holds in scope, refused the same way
        (dictation_rows(jobs_, scope).filter(state__in=(jobs_.QUEUED, jobs_.RUNNING)),
         'dictation job(s) are queued or running'),
        (dictation_rows(runs_, scope).filter(state__in=(runs_.RESERVED, runs_.SENDING)),
         'dictation send(s) are reserved or in flight'),
        (dictation_rows(holds_, scope).filter(release__isnull=True),
         'dictation hold(s) set by its runs still stand; release them first'),
    )
    checks = (
        (scope_rows(models.Job, scope).filter(state__in=(models.Job.QUEUED, models.Job.RUNNING)),
         'job(s) are queued or running'),
        (scope_rows(models.CodingRound, scope).filter(state__in=(models.CodingRound.QUEUED, models.CodingRound.RUNNING)),
         'coding round(s) are queued or running'),
        (scope_rows(models.ProviderRun, scope).filter(state__in=(models.ProviderRun.RESERVED, models.ProviderRun.SENDING)),
         'send(s) are reserved or in flight'),
        (scope_rows(models.InterpreterHold, scope).filter(release__isnull=True),
         'coding hold(s) set by its runs still stand; release them first'),
        (scope_rows(models.ProviderHold, scope).filter(release__isnull=True),
         'provider hold(s) set by its runs still stand; release them first'),
    )
    for rows, words in (checks[3:] + dictation_checks[2:]) if holds_only else (checks + dictation_checks):
        count = rows.count()
        if count:
            found.append(f'{count} {words}.')
    return found


def outside_references(scope) -> list:
    """Every foreign key of any model whose rows outside the scope point at a row the disposal would delete (ORG-18
    (1)), as (table, column, rows). The tombstones are in scope: their pointers are nulled in the same transaction."""
    deleted = {model: scope_rows(model, scope).values('pk') for model, _ in DISPOSAL_TABLES}
    deleted.update({model: dictation_rows(model, scope).values('pk') for model in dictation_models_listed()})  # DS-8
    found = []
    for model in apps.get_models():
        for fk in model._meta.concrete_fields:
            if not (fk.many_to_one or fk.one_to_one) or fk.related_model not in deleted:
                continue
            referring = model._base_manager.filter(**{f'{fk.name}__in': deleted[fk.related_model]})
            if model in deleted:
                referring = referring.exclude(pk__in=deleted[model])
            elif model is Encounter:
                referring = referring.exclude(pk__in=scope.encounters())
            count = referring.count()
            if count:
                found.append((model._meta.db_table, fk.column, count))
    return found


def files_named_outside(scope, names) -> int:
    """How many rows outside the scope name a file in scope (it would be deleted under them)."""
    names = list(names)
    sources = models.SourceFile._base_manager.filter(storage_name__in=names).exclude(
        pk__in=scope_rows(models.SourceFile, scope).values('pk')).count()
    views = models.CodingRound._base_manager.filter(view_pdf_storage_name__in=names).exclude(
        pk__in=scope_rows(models.CodingRound, scope).values('pk')).count()
    return sources + views


def coded_addenda(scope) -> list:
    """The documents outside a document's scope that an addendum to it became: only a release before addenda coded one, as
    a document of its own. The addendum goes with the document it adds to, and what was coded from it would stand without
    its signed record. A practice's scope holds every document an addendum in it became."""
    return list(dictation_models.DictationLink.objects.filter(dictation__in=dictation_ids(scope))
                .exclude(revision__encounter__in=scope.encounters())
                .order_by('revision__encounter').values_list('revision__encounter', flat=True))


def refusals(scope, names=None, *, holds_only=False, closed_required=True, going=()) -> list:
    """Every reason ``scope`` cannot be destroyed now (the install check and the plan's age are the caller's).
    ``closed_required`` False: a replay's check before it starts, whose destruction closes the practice itself.
    ``going``: the documents that same replay destroys before this scope."""
    reasons = []
    if legal_hold.is_held(scope.workspace_id):
        reasons.append('The practice is under a legal hold: nothing of it is destroyed until the hold is released '
                       '(legal-hold).')
    if closed_required and scope.kind == WORKSPACE and not models.Workspace.objects.filter(
            pk=scope.workspace_id, closed_at__isnull=False).exists():
        reasons.append('The practice was not closed first (dispose --close); its whole data is destroyed only after '
                       'that.')
    reasons += open_work(scope, holds_only=holds_only)
    reasons += [f'An addendum to this document was coded as a document of its own ({pk}): dispose of that one first.'
                for pk in coded_addenda(scope) if pk not in going]
    for table, column, count in outside_references(scope):
        reasons.append(f'{count} row(s) of {table} outside the scope refer to it through {column}.')
    if names is not None and files_named_outside(scope, names):
        reasons.append('A file in scope is also named by a row outside the scope.')
    return reasons


# --- close and plan --------------------------------------------------------------------------------------------------------

def close(workspace_id, *, by, reason, authorization_ref='') -> DisposalEvent:
    """Close the practice (module docstring): Workspace.closed_at and a DisposalEvent 'closed', in one transaction."""
    by, reason = person(by), reason_text(reason)
    authorization_ref = authorization(authorization_ref, required=False)
    with transaction.atomic():
        workspace = models.Workspace.objects.select_for_update().filter(pk=_uuid(workspace_id, 'The practice')).first()
        if workspace is None:
            raise Refused(f'No practice has the id {workspace_id}.')
        if workspace.closed_at is not None:
            raise Refused(f'The practice was already closed at {iso_time(workspace.closed_at)}; nothing was recorded.')
        now = timezone.now()
        models.Workspace.objects.filter(pk=workspace.pk).update(closed_at=now)
        event = DisposalEvent.objects.create(
            stage=DisposalEvent.CLOSED, scope=WORKSPACE, workspace_id=workspace.pk, reason=reason, run_by=by,
            authorization_ref=authorization_ref,
            counts={'documents': Encounter._base_manager.filter(workspace_id=workspace.pk).count()})
        STOP_SIGNAL_HOLD.hold()  # it begins to commit: a stop signal from here waits until the command printed it
    return event


def plan(scope, *, by, reason, authorization_ref='') -> DisposalEvent:
    """The dry run (module docstring): refused for whatever execute would refuse but the install and the plan's age; else
    one DisposalEvent 'planned' holding the rows, the file counts and the manifest's digest. The manifest itself is
    plan_manifest(event)."""
    by, reason = person(by), reason_text(reason)
    authorization_ref = authorization(authorization_ref, required=False)
    names = scope_files(scope)
    reasons = refusals(scope, names)
    rows = row_counts(scope)
    if scope.kind == DOCUMENT and Encounter._base_manager.filter(pk__in=scope.encounter_ids,
                                                                 destroyed_at__isnull=False).exists():
        if not names and not any(rows.values()) and not last_run_unfinished(scope):
            reasons.insert(0, 'This document was already destroyed, and nothing of it remains.')
    if reasons:
        raise Refused(*reasons)
    entries = manifest(names)
    STOP_SIGNAL_HOLD.hold()  # its row is written (and commits): a stop signal from here waits until the command printed it
    return DisposalEvent.objects.create(
        stage=DisposalEvent.PLANNED, scope=scope.kind, workspace_id=scope.workspace_id,
        encounter_ids=[str(pk) for pk in scope.encounter_ids],
        counts={'rows': rows, 'documents': len(scope.encounter_ids),
                **({'file_key': KEY_LEFT} if live_file_key(scope) else {})},
        files={**file_counts(entries), **({'names': names} if scope.kind == DOCUMENT else {})},
        manifest_digest=manifest_digest(entries), reason=reason, run_by=by, authorization_ref=authorization_ref)


def last_run_unfinished(scope) -> bool:
    """Whether the scope's latest plan or run event is not a completed run: a failed run, a run whose final event is
    missing after its 'committed' one, or a plan whose run left no event - so a destroyed document may be planned again,
    and every run can end in a record."""
    stages = (DisposalEvent.PLANNED, COMMITTED, DisposalEvent.COMPLETED, DisposalEvent.FAILED)
    runs = DisposalEvent.objects.filter(stage__in=stages, workspace_id=scope.workspace_id, scope=scope.kind)
    if scope.kind == DOCUMENT:
        runs = runs.filter(encounter_ids__contains=[str(pk) for pk in scope.encounter_ids])
    latest = runs.order_by('-created_at', '-pk').values_list('stage', flat=True).first()
    return latest in (DisposalEvent.PLANNED, COMMITTED, DisposalEvent.FAILED)


def plan_manifest(event) -> list:
    """The manifest a plan's digest is of, read again (the files as they are now)."""
    return manifest(scope_files(_scope_of(event)))


def _scope_of(event) -> Scope:
    if event.scope == WORKSPACE:
        return workspace_scope(event.workspace_id)
    return Scope(DOCUMENT, event.workspace_id, tuple(uuid.UUID(pk) for pk in event.encounter_ids))


# --- the destruction --------------------------------------------------------------------------------------------------------

YES, UNKNOWN = 'yes', 'unknown'  # counts['rows_destroyed'] of a run whose commit was attempted (see the module)
# a replay item's status besides a stage: an 'unknown' entry a person must decide, or one decided or with nothing left;
# a run stopped by an interrupt; an entry whose practice is under a legal hold, left for a replay after its release
DECIDE, DECIDED, INTERRUPTED = 'needs a person\'s decision', 'decided', 'interrupted'
HELD = 'kept: the practice is under a legal hold'
# the DisposalEvent each destruction writes INSIDE its own transaction, before the commit: the commit proves the
# deletion and its record together, or neither. 'completed' and 'failed' describe the file phase after it.
COMMITTED = DisposalEvent.COMMITTED
LEDGER_STAGES = DisposalEvent.STAGES  # every stage, the committed one included


@dataclass
class Outcome:
    """What one destruction did: rows deleted per table, tombstones, the practice's accounts, the files, the vacuum - and
    whether its rows were destroyed ('yes' once committed, 'unknown' when the commit's own answer was lost) and what
    failed after the commit (``problems``: fixed words, the step and the error's type)."""
    deleted: dict
    tombstones: int
    accounts: dict
    entries: list
    rows_destroyed: str = YES
    files_deleted: int = 0
    files_remaining: int = 0
    remaining_names: list = field(default_factory=list)
    vacuum: str = ''
    remaining_rows: dict = field(default_factory=dict)
    problems: list = field(default_factory=list)
    interrupted: BaseException | None = None  # what stopped the run after the commit (Ctrl-C, a stop signal): raised again
    committed: str = ''  # the id of the run's 'committed' DisposalEvent, written with the deletion
    step: str = 'files'  # the step after the commit under way
    encounter_ids: tuple = ()  # the documents the transaction destroyed (a whole practice: those it locked)
    dictation_ids: tuple = ()  # the dictations it destroyed (DS-8), read before its commit: a document's certificate counts
    file_key_destroyed: bool = False  # this run destroyed the practice's file key (_destroy_file_key)
    # the run's final DisposalEvent was sent to be written (_record): whether it was is then not known, and _run never
    # sends it twice
    recording: bool = False

    @property
    def complete(self) -> bool:
        return (self.rows_destroyed == YES and not self.problems and not self.files_remaining
                and not any(self.remaining_rows.values()) and self.interrupted is None)


class CommitUnknown(Exception):
    """The destruction's commit failed: whether its rows were destroyed is not known (``outcome`` says 'unknown'). Its
    files were not touched. It is recorded 'failed', and a replay carries it out again."""

    def __init__(self, outcome):
        super().__init__('the commit of the destruction failed')
        self.outcome = outcome


class NotDestroyed(Exception):
    """The destruction stopped before its commit, on an error that is no refusal: the transaction rolled back, and
    nothing was destroyed (the sentence says so, with the error's type)."""


class Unrecorded(Exception):
    """A destruction ran, but its DisposalEvent could not be written: ``text`` is its certificate, the only record."""

    def __init__(self, text):
        super().__init__('the DisposalEvent of a destruction could not be written')
        self.text = text


def _delete_rows(model, scope) -> int:
    """Delete the rows of ``model`` in scope with one raw SQL statement (the ORM's own guard refuses deletes of the
    immutable tables, and SourceRevision refuses them on its own): DELETE ... WHERE pk IN (the scope's rows)."""
    query = scope_rows(model, scope).values('pk').query
    subquery, params = query.sql_with_params()
    quote = connection.ops.quote_name
    sql = f'DELETE FROM {quote(model._meta.db_table)} WHERE {quote(model._meta.pk.column)} IN ({subquery})'
    with connection.cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.rowcount


def _tombstone(scope, now) -> int:
    """The scope's encounters kept as tombstones: no title, no values, no pointers, destroyed_at set (once)."""
    rows = Encounter._base_manager.filter(pk__in=scope.encounters())
    first = rows.filter(destroyed_at__isnull=True).update(destroyed_at=now)
    rows.update(title='', user_values={}, current_revision=None, current_context=None, current_assessment=None,
                state=TOMBSTONE_STATE, updated_at=now)
    return first


def _close_accounts(workspace_id) -> dict:
    """A whole practice's people (module docstring): memberships off; every account that holds no membership - active or
    turned off: a practice turns a person's access off by its membership alone (C4), and turning it on again must still
    work - in another practice not yet destroyed, and no operator grant, is made unusable and inactive, its sessions
    ended and the names on its sign-in rows hashed. Destroyed: closed, with a completed disposal of the whole practice
    (a DisposalEvent 'completed' of scope 'workspace'). An open practice, or a closed one not yet destroyed - whose
    reading stays on until then (D1 step 1) - keeps the account, and so does one under a legal hold, whose records a
    replay leaves; the disposal of the last of them ends it."""
    memberships = models.Membership.objects.filter(workspace_id=workspace_id)
    users = list(models.User.objects.filter(memberships__workspace_id=workspace_id).distinct().order_by('pk'))
    off = memberships.filter(active=True).update(active=False)
    destroyed = DisposalEvent.objects.filter(stage=DisposalEvent.COMPLETED, scope=WORKSPACE,
                                             workspace_id=OuterRef('workspace_id'))
    standing = (Q(workspace__closed_at__isnull=True) | ~Exists(destroyed)  # another practice not yet destroyed
                | Q(workspace_id__in=legal_hold.practices()))
    closed, kept, ended = [], 0, 0
    for user in users:
        elsewhere = models.Membership.objects.filter(standing, user_id=user.pk).exclude(
            workspace_id=workspace_id).exists()
        operator = models.OperatorGrant.objects.filter(user_id=user.pk, revocation__isnull=True).exists()
        if elsewhere or operator:
            kept += 1
            continue
        user.set_unusable_password()
        user.is_active = False
        user.save(update_fields=['password', 'is_active'])
        try:
            ended += sessions.end_sessions(user)
        except sessions.Refused as exc:  # a session store the console cannot end: nothing is destroyed
            raise Refused(str(exc)) from None
        closed.append(user)
    closed_ids = [user.pk for user in closed]
    hashed = 0
    for user in closed:
        shared = models.User.objects.filter(username__iexact=user.username).exclude(pk__in=closed_ids).exists()
        rows = models.LoginAttempt.objects.filter(
            **({'username': user.username} if shared else {'username__iexact': user.username}))
        hashed += rows.update(username=hashed_signin_name(user.username))
    return {'memberships_off': off, 'accounts_off': len(closed), 'accounts_kept': kept, 'sessions_ended': ended,
            'signin_names_hashed': hashed}


def _vacuum(tables) -> str:
    """VACUUM (ANALYZE) of the tables touched: 'done', 'failed' (logged by type), or 'skipped' inside a transaction
    (VACUUM cannot run in one; the command never runs in one, a test case does)."""
    if connection.in_atomic_block:
        return 'skipped'
    quote = connection.ops.quote_name
    try:
        with connection.cursor() as cursor:
            cursor.execute('VACUUM (ANALYZE) ' + ', '.join(quote(table) for table in sorted(set(tables))))
    except Exception as exc:  # noqa: BLE001 - the rows are gone; the dead tuples wait for autovacuum
        log.error('VACUUM (ANALYZE) failed (%s)', type(exc).__name__)
        return 'failed'
    return 'done'


def touched_tables(scope) -> list:
    tables = [model._meta.db_table for model, _ in DISPOSAL_TABLES] + [Encounter._meta.db_table]
    tables += [model._meta.db_table for model in dictation_models_listed()]  # DS-8
    if scope.kind == WORKSPACE:
        tables += [models.Membership._meta.db_table, models.User._meta.db_table, models.LoginAttempt._meta.db_table,
                   'django_session']
    return tables


def _problem(outcome, step, exc):
    """Record what failed after the commit - the step and the error's type, fixed words - and log it the same way."""
    word = f'{step}: {type(exc).__name__}'
    if word not in outcome.problems:
        outcome.problems.append(word)
        log.error('a disposal step after the commit failed (%s)', word)


def _remove_files(scope, outcome) -> None:
    """After the commit: delete every file of the manifest - each on its own, so one that cannot be removed never keeps
    the others - sync each folder, check that none remains, and for a whole practice that its folder is empty, then
    remove it. What is left is counted and named in ``outcome``. An error of any step but a file's own deletion goes on
    to the one guard in _after_commit. A stop signal held (STOP_SIGNAL_HOLD) stops the deletions at the next file: the
    files not deleted are counted as left, for a new plan of the scope to take in."""
    names = [entry['name'] for entry in outcome.entries]
    folders = set()
    for name in names:
        if STOP_SIGNAL_HOLD.pending is not None:
            break
        folders.add(disk_path(name).parent)
        try:
            if _delete_disk_file(name):
                outcome.files_deleted += 1
        except (OSError, storage.StoreRefused) as exc:
            _problem(outcome, 'delete', exc)  # counted below as left
    for folder in folders:
        storage.sync_folder(folder)
    left = []
    for name in names:
        try:
            os.lstat(disk_path(name))
        except FileNotFoundError:
            continue
        left.append(name)
    if scope.kind == WORKSPACE:
        folder = storage.workspace_folder(scope.workspace_id)
        entries = storage.folder_entries(folder)
        left += [f'{scope.workspace_id}/{name}' for name, _ in entries if f'{scope.workspace_id}/{name}' not in names]
        if not entries:
            storage.remove_empty_folder(folder)
    left += _dictation_folders_left(scope, names)  # DS-8: the dictations' folders, emptied and removed
    outcome.remaining_names = sorted(set(left))
    outcome.files_remaining = len(outcome.remaining_names)


FILE_KEY_TABLE = models.FileKey._meta.db_table
KEY_DESTROYED, KEY_LEFT = 'destroyed', 'left'  # counts['file_key'], when the practice has one (UNKNOWN: a failed read)
FILE_KEY_LINES = {
    KEY_DESTROYED: "The practice's file key: destroyed (its wrapped bytes overwritten); nothing sealed with it opens by "
                   'this database any more. A backup of the database made before still holds it, until that backup '
                   'expires',
    KEY_LEFT: "The practice's file key: NOT destroyed; what was sealed with it still opens",
    UNKNOWN: "The practice's file key: whether it was destroyed is not known (the read failed)"}


class UnderLegalHold(Exception):
    """The practice's file key was kept: a legal hold was set after the practice's rows were gone (_destroy_file_key)."""


def live_file_key(scope) -> bool:
    """Whether a whole practice in scope still has a file key that opens something: never for a document's disposal,
    which leaves the practice's key to its other files."""
    return scope.kind == WORKSPACE and models.FileKey.objects.filter(workspace_id=scope.workspace_id,
                                                                     destroyed_at__isnull=True).exists()


def file_key_state(scope) -> str:
    """KEY_DESTROYED or KEY_LEFT for a whole practice that has, or had, a file key; '' for one that never sealed a file,
    and for a document's disposal."""
    if scope.kind != WORKSPACE:
        return ''
    row = models.FileKey.objects.filter(workspace_id=scope.workspace_id).values_list('destroyed_at').first()
    return '' if row is None else KEY_LEFT if row[0] is None else KEY_DESTROYED


def _destroy_file_key(scope, outcome) -> None:
    """After the files: a whole practice's file key destroyed (module docstring) - while any of its files is left it stays,
    since that run did not complete and a new plan destroys the files first. The lock every deletion takes, and the hold
    read under it, stand for the key as for the rows: a legal hold set since the commit keeps it (UnderLegalHold, recorded
    as this step's problem). One transaction, so the key is whole or gone, whatever stops it."""
    if outcome.files_remaining or not live_file_key(scope):
        return
    with STOP_SIGNAL_HOLD.writing(), legal_hold.deleting():
        if legal_hold.is_held(scope.workspace_id):
            raise UnderLegalHold()
        key = models.FileKey.objects.select_for_update().get(workspace_id=scope.workspace_id)
        key.wrapped_key, key.destroyed_at = bytes(len(key.wrapped_key)), timezone.now()
        key.save(update_fields=['wrapped_key', 'destroyed_at'])
    outcome.file_key_destroyed = True


def _left_on_disk(scope, outcome) -> list:
    """What is left of the manifest when the file steps stopped on an error, as far as it can be told: a file that cannot
    be checked counts as left. Never raises."""
    left = set(outcome.remaining_names)
    for entry in outcome.entries:
        try:
            os.lstat(disk_path(entry['name']))
        except FileNotFoundError:
            continue
        except Exception:  # noqa: BLE001 - what cannot be checked counts as left
            pass
        left.add(entry['name'])
    if scope.kind == WORKSPACE:
        try:
            left.update(f'{scope.workspace_id}/{name}'
                        for name, _ in storage.folder_entries(storage.workspace_folder(scope.workspace_id)))
        except Exception:  # noqa: BLE001 - the folder cannot be read: its problem is recorded already
            pass
        try:  # DS-8: whatever is still in the practice's dictation folder
            left.update(f'dictation/{entry.practice}/{entry.dictation}/{entry.name}' if entry.dictation
                        else f'dictation/{scope.workspace_id}/{entry.name}'
                        for entry in dictation_store.stored_entries(scope.workspace_id))
        except Exception:  # noqa: BLE001 - as above
            pass
    return sorted(left)


def _count_left(scope, outcome) -> None:
    """What is left of the manifest (_left_on_disk), into ``outcome``. When the count itself fails or is interrupted,
    every file the manifest found counts as left - what cannot be checked is left - and an interrupt is kept for _run:
    the run is still recorded."""
    try:
        outcome.remaining_names = _left_on_disk(scope, outcome)
    except BaseException as exc:  # noqa: BLE001 - a second interrupt, or an error, while counting
        found = (entry['name'] for entry in outcome.entries if entry['bytes'] is not None)
        outcome.remaining_names = sorted({*outcome.remaining_names, *found})
        _problem(outcome, 'counts', exc)
        if not isinstance(exc, Exception) and outcome.interrupted is None:
            outcome.interrupted = exc
    outcome.files_remaining = len(outcome.remaining_names)


def _after_commit(scope, outcome) -> None:
    """Everything after the commit - the files, a whole practice's file key, the vacuum, the counts that prove nothing
    remains, that key among it - step by step. The rows are gone, so nothing here escapes the record: an error is
    recorded in ``outcome`` and the next step goes on; an
    interrupt (Ctrl-C, a stop signal: any BaseException) is not caught here but by destroy's guard, which records it and
    keeps it in ``outcome.interrupted`` for _run to raise again once the run is recorded; one kept already (by
    _count_left) skips the steps left. Either way the run ends 'failed', with what is known. A stop signal destroy holds
    from its commit on (STOP_SIGNAL_HOLD) is one too, recorded as the problem of the step it came in: the step stopped at
    its next file, or at its next statement, which is then never sent (raised there, it reaches destroy's guard as an
    interrupt does), or its statement in flight was cancelled."""
    def files():
        _remove_files(scope, outcome)

    def file_key():
        _destroy_file_key(scope, outcome)

    def vacuum():
        outcome.vacuum = _vacuum(touched_tables(scope) + ([FILE_KEY_TABLE] if outcome.file_key_destroyed else []))

    def counts():
        outcome.remaining_rows = {table: count for table, count in row_counts(scope).items() if count}
        if live_file_key(scope):
            outcome.remaining_rows[FILE_KEY_TABLE] = 1

    for step, action in (('files', files), ('file key', file_key), ('vacuum', vacuum), ('counts', counts)):
        if outcome.interrupted is not None:
            return  # interrupted: the steps left are skipped
        outcome.step = step
        try:
            action()
        except Exception as exc:  # noqa: BLE001 - the one guard: an error after the commit never escapes the record
            _problem(outcome, step, exc)
            if step == 'files':
                _count_left(scope, outcome)
        stop = STOP_SIGNAL_HOLD.pending
        if stop is not None and outcome.interrupted is None:
            outcome.interrupted = stop
            _problem(outcome, step, stop)


def _committed_fields(scope, deleted, tombstones, accounts, entries, record) -> dict:
    """The 'committed' DisposalEvent of a destruction (COMMITTED), written in its transaction: the plan (or the ledger
    entry a replay carries out) in its notes, the scope, the rows deleted per table and the files it goes on to
    delete."""
    return dict(stage=COMMITTED, scope=scope.kind, workspace_id=scope.workspace_id,
                encounter_ids=[str(pk) for pk in scope.encounter_ids],
                counts={'rows_destroyed': YES, 'deleted': deleted, 'tombstones': tombstones,
                        'documents': len(scope.encounter_ids), **accounts},
                files={**file_counts(entries), 'names': [entry['name'] for entry in entries]},
                manifest_digest=manifest_digest(entries), reason=record.get('reason', ''), run_by=record.get('by', ''),
                approved_by=record.get('approved_by', ''), authorization_ref=record.get('authorization_ref', ''),
                notes=f"{record.get('notes', '')}; rows committed")


def destroy(scope, *, expected=None, holds_only=False, close=False, record=None) -> Outcome:
    """Destroy ``scope`` (module docstring). ``expected``: the plan's {'rows', 'documents', 'digest'}, checked again
    under the locks; Refused (nothing changed) when it differs, or for any refusal (``holds_only``: open_work's).
    ``close``: close the practice in the same transaction first (a replay). ``record``: the run's reason, by,
    approved_by, authorization_ref and notes, for its 'committed' DisposalEvent - written in the same transaction, so
    nothing is destroyed without it. The caller checks the install. Once the commit is attempted: an Outcome (whatever
    failed afterwards is in it, an interrupt included), or CommitUnknown when the commit's own answer was lost; an error
    before it rolls the transaction back and goes on as it is. One guard holds the transaction, its commit and every
    step after it, and the Outcome is made inside the transaction: from the commit's return to the guard nothing runs
    (refutation dataloss-4), while an interrupt before the commit still rolls back and destroys nothing - one at the
    very start of the block's __exit__ too, before its body began the commit: the guard closes the block itself. Under
    the dispose command no stop signal comes there: the block's last statement holds them (STOP_SIGNAL_HOLD, refutation
    round 2), so the commit, its Outcome and the run's record go to their end, and the steps after the commit stop at
    the next one, the statement in flight cancelled."""
    marks = {'committing': False, 'committed': False}
    block, depth = transaction.atomic(), len(connection.atomic_blocks)
    try:
        with block:
            legal_hold.lock_for_deleting()  # before any lock of a row: a hold being set waits for this, or is read below
            with connection.cursor() as cursor:  # whatever this session set before: the deletes rely on deferral
                cursor.execute('SET CONSTRAINTS ALL DEFERRED')
            if scope.kind == WORKSPACE:
                session_store.lock_accounts(  # the practice's accounts first: the session store's lock order
                    models.Membership.objects.filter(workspace_id=scope.workspace_id).values_list('user_id', flat=True))
                models.Workspace.objects.select_for_update().filter(pk=scope.workspace_id).first()
                if close:
                    models.Workspace.objects.filter(pk=scope.workspace_id, closed_at__isnull=True).update(
                        closed_at=timezone.now())
            locked = list(Encounter._base_manager.select_for_update().filter(pk__in=scope.encounters())
                          .order_by('pk').values_list('pk', flat=True))
            if scope.kind == WORKSPACE:
                scope = Scope(WORKSPACE, scope.workspace_id, tuple(sorted(locked)))
            else:  # and its dictations: an addendum may be worked on still. An addendum before its document, as Sign locks them
                list(dictation_models.Dictation.objects.select_for_update(of=('self',)).filter(pk__in=dictation_ids(scope))
                     .order_by(F('adds_to').asc(nulls_last=True), 'pk').values_list('pk', flat=True))
            names = scope_files(scope)
            reasons = refusals(scope, names, holds_only=holds_only)
            if reasons:
                raise Refused(*reasons)
            rows, entries = row_counts(scope), manifest(names)
            dictations = list(dictation_ids(scope).values_list('pk', flat=True))  # DS-8: fixed before any delete
            if expected is not None and (rows != expected['rows'] or len(locked) != expected['documents']
                                         or manifest_digest(entries) != expected['digest']):
                raise Refused('The plan is stale: rows or files in scope changed since it was made. Make a new plan.')
            now = timezone.now()
            tombstones = _tombstone(scope, now)  # first: the encounter rows stop pointing at what is deleted next
            deleted = {model._meta.db_table: _delete_rows(model, scope) for model, _ in DISPOSAL_TABLES}
            deleted.update(_delete_dictation_rows(scope, dictations))  # DS-8, with the vendor copies' queue rows
            accounts = _close_accounts(scope.workspace_id) if scope.kind == WORKSPACE else {}
            with connection.cursor() as cursor:
                cursor.execute('SET CONSTRAINTS ALL IMMEDIATE')  # every deferred check now, before the commit
                cursor.execute('SET CONSTRAINTS ALL DEFERRED')  # and the default again for the rest of the transaction
            left = {table: count for table, count in row_counts(scope).items() if count}
            left.update({table: count for table, count in _dictation_left(scope, dictations).items() if count})
            current = set(Encounter._base_manager.filter(pk__in=scope.encounters()).values_list('pk', flat=True))
            if left or current != set(locked):
                raise Refused('Rows in scope remained after the deletes; nothing was destroyed.')
            committed = DisposalEvent.objects.create(**_committed_fields(scope, deleted, tombstones, accounts, entries,
                                                                         record or {}))
            outcome = Outcome(deleted=deleted, tombstones=tombstones, accounts=accounts, entries=entries,
                              committed=str(committed.pk), encounter_ids=scope.encounter_ids,
                              dictation_ids=tuple(dictations))
            # the block's last statement: whatever raises from here on is the commit, and no stop signal does
            marks['committing'] = STOP_SIGNAL_HOLD.hold()
        marks['committed'] = True  # the commit returned: the rows are destroyed
        with STOP_SIGNAL_HOLD.cancelling():
            _after_commit(scope, outcome)
        return outcome
    except BaseException as exc:  # noqa: BLE001 - one guard: before the commit, at it, and after it
        if len(connection.atomic_blocks) > depth:
            # the block is still open: its __exit__ never ran - a stop signal or Ctrl-C handled as it was entered,
            # before its first line - so nothing was committed. It rolls back now, as the with statement would have,
            # and the run ends as before the commit (otherwise the records written next would land in that open
            # transaction and vanish with the connection, and the certificate would name them)
            block.__exit__(type(exc), exc, exc.__traceback__)
            raise
        if not marks['committing'] or (not marks['committed'] and isinstance(exc, (Refused, IntegrityError))):
            # before the commit, or refused by the database at it: rolled back, nothing destroyed - a refusal, an error
            # or an interrupt goes on as it is
            raise
        if marks['committed']:  # after the commit: _after_commit keeps every error, so an interrupt - kept for _run
            if outcome.interrupted is None:
                outcome.interrupted = exc
            _problem(outcome, outcome.step, exc)
            _count_left(scope, outcome)
            return outcome
        # an error or an interrupt at the commit: its answer was lost
        log.error('the commit of a disposal failed (%s): whether its rows were destroyed is not known',
                  type(exc).__name__)
        left = sorted(entry['name'] for entry in entries if entry['bytes'] is not None)  # no file was touched
        raise CommitUnknown(Outcome(deleted=deleted, tombstones=tombstones, accounts=accounts, entries=entries,
                                    rows_destroyed=UNKNOWN, problems=[f'commit: {type(exc).__name__}'],
                                    remaining_names=left, files_remaining=len(left),
                                    interrupted=None if isinstance(exc, Exception) else exc,
                                    committed=str(committed.pk), encounter_ids=scope.encounter_ids,
                                    dictation_ids=tuple(dictations))) from exc


def _attempt(scope, **options) -> Outcome:
    """destroy(), with the two ways it can end besides an Outcome made plain: CommitUnknown gives its Outcome ('unknown',
    recorded 'failed'); any other error but a refusal rolled the transaction back, and becomes NotDestroyed."""
    try:
        return destroy(scope, **options)
    except CommitUnknown as exc:
        return exc.outcome
    except Refused:
        raise
    except Exception as exc:
        raise NotDestroyed(f'The destruction stopped before its commit ({type(exc).__name__}); the transaction was '
                           'rolled back, and nothing was destroyed.') from exc


def _run(scope, record, **options):
    """One destruction and its DisposalEvent: _attempt(scope, **options), then _record - 'completed' when the Outcome is
    complete, else 'failed' - with ``record``'s fields: (event, outcome). Unrecorded when the event cannot be written.
    An interrupt after the commit (outcome.interrupted) is raised again once the run is recorded, carrying the run's
    certificate as ``disposal_certificate`` - the event's, or Unrecorded's text - for the command to print first.
    ``record`` goes to destroy too, for the 'committed' DisposalEvent it writes with the deletion: the record that
    stands when the final event cannot be. An interrupt that comes after the commit and before the final event was sent
    to be written (refutation dataloss-4: _record's own first lines, outside its guard) is kept the same way, and the
    event written then; one while it is written goes on with its certificate, never written twice (outcome.recording).
    However the run ends, stop signals are held again (STOP_SIGNAL_HOLD, refutation round 2) - destroy holds them from
    its commit on - so the record's certificate and a replay's report are printed whole; a signal that came after the
    run's steps changes nothing in its record and is acted on at the command's next safe point."""
    outcome = None
    try:
        try:
            try:
                outcome = _attempt(scope, record=record, **options)
                event = _record(scope, outcome, **record)
            except BaseException as exc:  # noqa: BLE001 - an interrupt between the commit and the final event is kept
                if outcome is None or isinstance(exc, Exception) or outcome.recording:
                    raise  # nothing committed; Unrecorded or an error; or an interrupt while the event was written
                if outcome.interrupted is None:
                    outcome.interrupted = exc
                _problem(outcome, 'record', exc)
                event = _record(scope, outcome, **record)
        except Unrecorded as exc:
            if outcome.interrupted is not None:
                outcome.interrupted.disposal_certificate = exc.text
                raise outcome.interrupted
            raise
        if outcome.interrupted is not None:
            outcome.interrupted.disposal_certificate = certificate(event)
            raise outcome.interrupted
        return event, outcome
    finally:
        STOP_SIGNAL_HOLD.hold()


def _event_fields(scope, outcome, *, reason, by, approved_by, authorization_ref, notes) -> dict:
    """The run's final DisposalEvent: 'completed' when the Outcome is complete, else 'failed' - decided after the count
    of the audit rows kept, which can itself fail or be interrupted: either is recorded as a problem (an interrupt kept
    for _run), and the record is still written."""
    ids = outcome.encounter_ids or scope.encounter_ids
    try:
        audit = (models.AuditEvent.objects.filter(workspace_id=scope.workspace_id) if scope.kind == WORKSPACE
                 else models.AuditEvent.objects.filter(encounter_id__in=ids))
        kept = audit.count()
    except BaseException as exc:  # noqa: BLE001 - after the commit nothing may stop the record: an interrupt is kept
        _problem(outcome, 'counts', exc)
        kept = None
        if not isinstance(exc, Exception) and outcome.interrupted is None:
            outcome.interrupted = exc
    try:  # V1-D-22: the vendor copies' counts, beside the audit rows', failing the same way
        copies = vendor_copy_counts(scope, outcome.dictation_ids)
    except BaseException as exc:  # noqa: BLE001 - as the audit count: recorded, never a number, an interrupt kept
        _problem(outcome, 'counts', exc)
        copies = None
        if not isinstance(exc, Exception) and outcome.interrupted is None:
            outcome.interrupted = exc
    try:  # the practice's file key, read as the record is made: nothing for a practice that never sealed a file
        file_key = file_key_state(scope)
    except BaseException as exc:  # noqa: BLE001 - as the counts above
        _problem(outcome, 'counts', exc)
        file_key = UNKNOWN
        if not isinstance(exc, Exception) and outcome.interrupted is None:
            outcome.interrupted = exc
    stage = DisposalEvent.COMPLETED if outcome.complete else DisposalEvent.FAILED
    counts = {'rows_destroyed': outcome.rows_destroyed, 'deleted': outcome.deleted, 'tombstones': outcome.tombstones,
              'documents': len(ids), 'audit_rows_kept': kept, 'vendor_copies': copies, **outcome.accounts}
    if file_key:
        counts['file_key'] = file_key
    if outcome.remaining_rows:
        counts['remaining'] = outcome.remaining_rows
    if outcome.problems:
        counts['problems'] = list(outcome.problems)
    files = {**file_counts(outcome.entries), 'deleted': outcome.files_deleted, 'remaining': outcome.files_remaining}
    if outcome.remaining_names:
        files['remaining_names'] = list(outcome.remaining_names)
    return dict(stage=stage, scope=scope.kind, workspace_id=scope.workspace_id,
                encounter_ids=[str(pk) for pk in ids], counts=counts, files=files,
                manifest_digest=manifest_digest(outcome.entries), reason=reason, run_by=by, approved_by=approved_by,
                authorization_ref=authorization_ref,
                notes=f'{notes}; committed={outcome.committed or "none"}; vacuum={outcome.vacuum or "not run"}')


def _record(scope, outcome, **fields) -> DisposalEvent:
    """Write the run's final DisposalEvent; when it cannot be written, Unrecorded carries the certificate it would have
    had. An interrupt while it is written goes on carrying that certificate (``disposal_certificate``). Either way the
    run's 'committed' DisposalEvent, written with the deletion, records the destruction. An interrupt before the event
    is sent (outcome.recording) is _run's to keep."""
    values = _event_fields(scope, outcome, **fields)
    try:
        outcome.recording = True  # from here whether the event is written is not known: _run never sends it twice
        return DisposalEvent.objects.create(**values)
    except Exception as exc:  # noqa: BLE001 - the destruction ran: its certificate is printed instead of lost
        log.error('the DisposalEvent of a disposal could not be written (%s)', type(exc).__name__)
        raise Unrecorded(certificate_text({**values, 'id': None, 'created_at': timezone.now()})) from exc
    except BaseException as exc:  # noqa: BLE001 - an interrupt while it was written: whether it was is not known
        exc.disposal_certificate = certificate_text({**values, 'id': None, 'created_at': timezone.now()},
                                                    unrecorded='may not have been written: the command was interrupted '
                                                               'while it was written')
        raise


def execute(plan_id, *, by, approved_by, authorization_ref):
    """Carry out a plan (module docstring): (the DisposalEvent 'completed' or 'failed', the Outcome). Refused or
    NotDestroyed when nothing was destroyed; Unrecorded when the destruction ran and its event could not be written."""
    runner, approver = two_people(by, approved_by)
    authorization_ref = authorization(authorization_ref, required=True)
    switching = switch_in_progress()
    if switching:
        raise Refused(switching)
    event = DisposalEvent.objects.filter(pk=_uuid(plan_id, 'The plan'), stage=DisposalEvent.PLANNED).first()
    if event is None:
        raise Refused(f'No plan has the id {plan_id}.')
    if event.created_at < timezone.now() - PLAN_MAX_AGE:
        raise Refused(f'The plan is stale: it is older than {int(PLAN_MAX_AGE.total_seconds() // 3600)} hours. Make a '
                      'new plan.')
    if DisposalEvent.objects.filter(stage__in=(DisposalEvent.COMPLETED, COMMITTED),
                                    notes__startswith=f'plan={event.pk};').exists():
        raise Refused('This plan was already carried out. To finish what its run left, plan the same scope again.')
    scope = _scope_of(event)
    expected = {'rows': event.counts.get('rows'), 'documents': event.counts.get('documents'),
                'digest': event.manifest_digest}
    if scope.kind == WORKSPACE and sorted(str(pk) for pk in scope.encounter_ids) != sorted(event.encounter_ids):
        raise Refused('The plan is stale: the practice\'s documents changed since it was made. Make a new plan.')
    return _run(scope, dict(reason=event.reason, by=runner, approved_by=approver, authorization_ref=authorization_ref,
                            notes=f'plan={event.pk}'), expected=expected)


# --- the certificate ----------------------------------------------------------------------------------------------------

def iso_time(moment) -> str:
    return moment.astimezone(dt_timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')


def certificate(event) -> str:
    """The certificate of a completed or failed DisposalEvent, for the receipt (certificate_text)."""
    values = {name: getattr(event, name) for name in LEDGER_FIELDS if name != 'id'}
    return certificate_text({**values, 'id': event.pk}, ledger=ledger_line(event))


def certificate_text(values, *, ledger='', unrecorded='could not be written') -> str:
    """A destruction certificate (FLOW-19 (f)) from a DisposalEvent's fields - ``id`` None for one that could not be
    written: ids, counts, digests, who ran and approved it, the authorization, the reason's digest (reason_digest: never
    its words), whether its rows were destroyed, what is left and how to finish, and what the command cannot reach. It
    holds no PHI: no title, no file's own name, no document text, no answer, no reason text (a storage name is a random
    id)."""
    counts, files = values.get('counts') or {}, values.get('files') or {}
    stage, destroyed = values['stage'], counts.get('rows_destroyed', YES)
    if stage == DisposalEvent.COMPLETED:
        title = 'CPT Studio destruction certificate'
    elif destroyed == UNKNOWN:
        title = ('CPT Studio destruction: NOT COMPLETE - the commit failed, so whether the rows were destroyed is not '
                 'known; no file was touched')
    else:
        title = 'CPT Studio destruction: NOT COMPLETE - the rows were destroyed; see what remains'
    if values.get('id') is None:
        title = f'NOT RECORDED (its DisposalEvent {unrecorded}; keep this with the receipt) - ' + title
    scope_word = 'a whole practice' if values['scope'] == WORKSPACE else 'one document'
    ids, committed = values.get('encounter_ids') or [], committed_of(values)
    lines = [title, f'Disposal {values.get("id") or "(not recorded)"} ({stage}) at {iso_time(values["created_at"])}; '
                    f'{values.get("notes", "")}',
             f'Scope: {scope_word}, practice {values["workspace_id"]}',
             *([f'Recorded with the deletion, in its own transaction: DisposalEvent {committed} (committed)']
               if committed else []),
             f'Documents ({len(ids)}): ' + (', '.join(ids) or 'none'),
             f'Rows destroyed: {destroyed}',
             'Rows deleted: ' + (', '.join(f'{table} {count}' for table, count in
                                           sorted((counts.get('deleted') or {}).items())) or 'none'),
             f'Tombstones kept: {len(ids)} document row(s), title and values blanked; audit rows kept: '
             f'{counts.get("audit_rows_kept", 0)} (OWNER DECISION D25)',
             *vendor_copy_lines(counts),
             f'Files deleted: {files.get("deleted", 0)} of {files.get("files", 0)} ({files.get("bytes", 0)} bytes; '
             f'{files.get("missing", 0)} already missing); remaining: {files.get("remaining", 0)}; manifest sha256 '
             f'{values.get("manifest_digest", "")}']
    if values['scope'] == WORKSPACE:
        lines.append(f'People: {counts.get("memberships_off", 0)} membership(s) turned off, {counts.get("accounts_off", 0)} '
                     f'account(s) made unusable and inactive ({counts.get("sessions_ended", 0)} session(s) ended, '
                     f'{counts.get("signin_names_hashed", 0)} sign-in name(s) hashed), {counts.get("accounts_kept", 0)} '
                     'kept for their other access')
    if counts.get('file_key'):
        lines.append(FILE_KEY_LINES[counts['file_key']])
    if files.get('remaining_names'):
        lines.append('Files remaining, by storage name: ' + ', '.join(files['remaining_names']))
    if counts.get('remaining'):
        lines.append('Rows remaining: ' + ', '.join(f'{table} {count}' for table, count in
                                                     sorted(counts['remaining'].items())))
    if counts.get('problems'):
        lines.append('What failed after the commit: ' + '; '.join(counts['problems']))
    if stage != DisposalEvent.COMPLETED:
        target = f'--workspace {values["workspace_id"]}' if values['scope'] == WORKSPACE else f'--encounter {ids[0]}'
        lines.append(f'To finish it: remove what stopped it, then plan the same scope again (dispose --plan {target}) and '
                     'carry that plan out; the new plan takes in what this run left.')
    lines += [f'Run by: {values.get("run_by", "")}; approved by: {values.get("approved_by", "")}; authorization: '
              f'{values.get("authorization_ref", "")}',
              f'Reason: {reason_digest(values.get("reason")) or "none recorded"} (the sha256 of its text, which no '
              'certificate, ledger or receipt holds)', 'What this command cannot reach:']
    lines += [f'- {text}' for text in CANNOT_REACH]
    if values['scope'] == DOCUMENT:
        lines.append(MISFILED_REMINDER)
    lines.append('Ledger line (dispose --replay-ledger): ' + (ledger or 'none: the event could not be written'))
    return '\n'.join(lines)


def vendor_copy_lines(counts) -> list:
    """V1-D-22: the certificate's line of the speech vendor's copies (none for an event written before Dictation, which
    has no such count): the deletes confirmed and the copies left, by kind; 'not known' for both when the count failed
    (stored null), never a number."""
    if 'vendor_copies' not in counts:
        return []
    copies = counts['vendor_copies']
    if not isinstance(copies, dict):
        return ['ElevenLabs transcripts of the dictations this covers: deletes confirmed not known; copies left not '
                'known (the count failed)']
    return [f'ElevenLabs transcripts of the dictations this covers: {copies.get("confirmed", 0)} delete(s) confirmed; '
            f'{copies.get("left", 0)} copy or copies left ({copies.get("no_id", 0)} may be at the vendor, no id to '
            f'delete them by; {copies.get("waiting", 0)} waiting for the owner\'s go to delete; '
            f'{copies.get("not_confirmed", 0)} not yet confirmed deleted)']


# --- the ledger ----------------------------------------------------------------------------------------------------------

LEDGER_FIELDS = ('id', 'created_at', 'stage', 'scope', 'workspace_id', 'encounter_ids', 'counts', 'files',
                 'manifest_digest', 'reason', 'run_by', 'approved_by', 'authorization_ref', 'notes')


def _entry(event) -> dict:
    """A DisposalEvent's ledger entry: its fields as the row holds them, but its reason, which goes as its digest
    (reason_digest) - a ledger, and so a certificate, a receipt or a log, never holds the reason's words."""
    return {'id': str(event.pk), 'created_at': event.created_at.astimezone(dt_timezone.utc).isoformat(),
            'stage': event.stage, 'scope': event.scope, 'workspace_id': str(event.workspace_id),
            'encounter_ids': list(event.encounter_ids), 'counts': event.counts, 'files': event.files,
            'manifest_digest': event.manifest_digest, 'reason': reason_digest(event.reason), 'run_by': event.run_by,
            'approved_by': event.approved_by, 'authorization_ref': event.authorization_ref, 'notes': event.notes}


def _mac(entry) -> str:
    return salted_hmac(LEDGER_SALT, canonical(entry).decode('utf-8'), algorithm='sha256').hexdigest()


def ledger_line(event) -> str:
    """One DisposalEvent as a ledger line: the row's fields and a keyed MAC over them (SECRET_KEY, which lives in the
    installation's environment, never in the database), so a changed or foreign line is refused on replay."""
    entry = _entry(event)
    return json.dumps({'entry': entry, 'mac': _mac(entry)}, sort_keys=True, separators=(',', ':'), ensure_ascii=False)


def ledger_lines() -> list:
    """The whole ledger, oldest first (dispose --ledger): to keep beside the backups, and to replay after a restore."""
    return [ledger_line(event) for event in DisposalEvent.objects.order_by('created_at', 'pk')]


def read_ledger(lines) -> list:
    """The entries of a ledger, each checked: a line that is not exactly {'entry', 'mac'}, has another field set or a
    MAC that does not verify refuses the whole ledger (Refused), before anything is touched."""
    entries = []
    for number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except ValueError:
            raise Refused(f'Ledger line {number} is not a ledger line; nothing was replayed.') from None
        if not isinstance(item, dict) or set(item) != {'entry', 'mac'} or not isinstance(item['entry'], dict) \
                or set(item['entry']) != set(LEDGER_FIELDS) or not isinstance(item['mac'], str):
            raise Refused(f'Ledger line {number} is not a ledger line; nothing was replayed.')
        if not hmac.compare_digest(_mac(item['entry']), item['mac']):
            raise Refused(f'Ledger line {number} was changed or written by another installation; nothing was '
                          'replayed.')
        entry = item['entry']
        if entry['stage'] not in LEDGER_STAGES or entry['scope'] not in (DOCUMENT, WORKSPACE):
            raise Refused(f'Ledger line {number} names an unknown stage or scope; nothing was replayed.')
        entries.append(entry)
    return entries


def _insert_entry(entry) -> bool:
    """Write a ledger row the database lacks back exactly as the ledger holds it (its own id and time) - an insert,
    never an update: the ledger stays append-only. True when it was missing. Its reason is the ledger's: the digest
    (reason_digest), since no ledger holds a reason's words - so a row written back after a restore holds the sha256
    of the text its original held, and its ledger line, MAC included, is the original's (a ledger written before
    release 1's refutation repair holds the text itself, and its rows are written back with it)."""
    if DisposalEvent.objects.filter(pk=entry['id']).exists():
        return False
    quote = connection.ops.quote_name
    columns = [DisposalEvent._meta.get_field(name).column for name in LEDGER_FIELDS]
    values = [uuid.UUID(entry['id']), datetime.fromisoformat(entry['created_at']), entry['stage'], entry['scope'],
              uuid.UUID(entry['workspace_id']), json.dumps(entry['encounter_ids']), json.dumps(entry['counts']),
              json.dumps(entry['files']), entry['manifest_digest'], entry['reason'], entry['run_by'],
              entry['approved_by'], entry['authorization_ref'], entry['notes']]
    placeholders = ['%s::jsonb' if name in ('encounter_ids', 'counts', 'files') else '%s' for name in LEDGER_FIELDS]
    sql = (f'INSERT INTO {quote(DisposalEvent._meta.db_table)} ({", ".join(quote(column) for column in columns)}) '
           f'VALUES ({", ".join(placeholders)})')
    with connection.cursor() as cursor:
        cursor.execute(sql, values)
    return True


def replayable(entry) -> bool:
    """Whether a ledger entry's rows were destroyed, so a replay carries it out again: every 'committed' one - written
    with the deletion, so its run destroyed them whatever follows it - every 'completed' one, and a 'failed' one whose
    commit was answered (rows_destroyed 'yes')."""
    if entry['stage'] in (COMMITTED, DisposalEvent.COMPLETED):
        return True
    return entry['stage'] == DisposalEvent.FAILED and (entry['counts'] or {}).get('rows_destroyed', YES) == YES


def undecided(entry) -> bool:
    """Whether a ledger entry is a 'failed' run whose commit's answer was lost (rows_destroyed 'unknown'): its rows may
    never have been destroyed, so no replay carries it out. A person decides; to destroy the scope they plan it again
    and carry the plan out, and that run's entry is the one a replay carries out (decided_by)."""
    return entry['stage'] == DisposalEvent.FAILED and (entry['counts'] or {}).get('rows_destroyed') == UNKNOWN


def represented_runs(entries) -> set:
    """The ids of the 'committed' entries of ``entries`` whose run's own 'completed' or 'failed' entry (replayable) is
    there too and names them: that entry stands for the run, and the 'committed' one is carried out only without it."""
    named = {committed_of(entry) for entry in entries if entry['stage'] != COMMITTED and replayable(entry)}
    return {entry['id'] for entry in entries if entry['stage'] == COMMITTED and entry['id'] in named}


def decided_by(entry, entries) -> str:
    """What decided an undecided ``entry``, by id, or '': its own run's 'committed' entry, when it is in ``entries`` -
    the commit whose answer was lost did happen - or a later entry that destroyed the same scope (replayable): the
    decision a person made by planning it again - for a document, a run that covered it; for a practice, a run of the
    whole practice."""
    own = committed_of(entry)
    if own and any(other['id'] == own and other['stage'] == COMMITTED for other in entries):
        return own
    made, represented = datetime.fromisoformat(entry['created_at']), represented_runs(entries)
    for other in entries:
        if (not replayable(other) or other['workspace_id'] != entry['workspace_id'] or other['id'] in represented
                or datetime.fromisoformat(other['created_at']) <= made):
            continue
        if other['scope'] == WORKSPACE or (entry['scope'] == DOCUMENT
                                           and set(entry['encounter_ids']) <= set(other['encounter_ids'])):
            return other['id']
    return ''


def added_documents(covered, ids) -> int:
    """How many of ``ids`` - the documents a whole-practice replay destroys - its ledger entry did not cover
    (``covered``): documents added after the disposal, to a restored copy opened before the replay ran."""
    return len({str(pk) for pk in ids} - set(covered))


def _replay_scope(entry):
    """The scope a ledger entry covers in this database, or None when none of it exists here."""
    workspace = uuid.UUID(entry['workspace_id'])
    if entry['scope'] == WORKSPACE:
        if not models.Workspace.objects.filter(pk=workspace).exists():
            return None
        return workspace_scope(workspace)
    present = tuple(sorted(Encounter._base_manager.filter(pk__in=entry['encounter_ids']).values_list('pk', flat=True)))
    return Scope(DOCUMENT, workspace, present) if present else None


def _what_remains(scope) -> dict:
    rows = {table: count for table, count in row_counts(scope).items() if count}
    alive = Encounter._base_manager.filter(pk__in=scope.encounters(), destroyed_at__isnull=True).count()
    try:
        files = len(scope_files(scope))
    except Refused:
        files = None  # its files cannot be listed (a refusal): counted as something left, and refused before a replay
    access = 0
    if scope.kind == WORKSPACE:
        access = models.Membership.objects.filter(workspace_id=scope.workspace_id, active=True).count()
    return {'rows': rows, 'documents_alive': alive, 'files': files, 'memberships_on': access,
            **({'file_key': KEY_LEFT} if live_file_key(scope) else {})}


def _needed(remains) -> bool:
    return remains is not None and bool(remains['rows'] or remains['documents_alive'] or remains['files'] is None
                                        or remains['files'] or remains['memberships_on'] or remains.get('file_key'))


def replay(lines, *, execute_it=False, by='', approved_by='', authorization_ref=''):
    """Carry out again the ledger's disposals whose rows were destroyed (replayable; module docstring). Without
    ``execute_it``, a dry run: what each would destroy, nothing written. With it: refused during an install or a
    switch-back, and while the worker beats (a restored database's queued coding would send what was destroyed); two
    different people; then every entry's refusals are checked BEFORE anything is written, so a refused replay changed
    nothing; then every ledger row the database lacks is written back, and each entry whose scope holds anything again
    is destroyed again (a practice closed in the same transaction), with a DisposalEvent naming the entry it replays
    (notes replay=<id>) and the entry's reason as its digest (reason_digest: a ledger holds no reason's words).
    An error on one entry stops the replay there - the entries before it stay done, each with its event - and the
    report says so entry by entry: {'ledger_rows_restored' or 'ledger_rows_missing', 'items', 'stopped'}, each item
    {entry, scope, remains, status, event, outcome, error, certificate, decided_by, covered, added}. A run's
    'committed' entry stands for it when its 'completed' or 'failed' entry is missing (the final event was never
    written), so a destruction that committed is carried out again whatever followed its commit. An undecided entry
    ('unknown') is listed and never carried out: status DECIDE, or DECIDED by its own run's 'committed' entry (its
    commit did happen), by a later entry that carried out its scope, or when nothing of it remains. An entry whose
    practice is under a legal hold is listed and left (HELD): what the restore brought back of it stays until the hold is
    released and the ledger is replayed again, while the other practices' entries are carried out. A whole-practice
    entry destroys the practice again AS A WHOLE - any document added to the restored copy after the disposal too,
    counted as ``added`` - so after a restore the replay must run before the site is opened. An interrupt stops the
    replay too, and goes on carrying the report as ``disposal_report``: under the dispose command a stop signal is held
    from the commit of the ledger's rows and of each entry's destruction (STOP_SIGNAL_HOLD, refutation round 2) and acted
    on before the next entry begins, which is then 'interrupted' with nothing of it destroyed."""
    entries = read_ledger(lines)
    if execute_it:
        runner, approver = two_people(by, approved_by)
        authorization_ref = authorization(authorization_ref, required=True)
        switching = switch_in_progress()
        if switching:
            raise Refused(switching)
        if jobs.worker_responding():
            raise Refused('The worker is running, or stopped less than two minutes ago. Stop it and wait before '
                          'replaying: after a restore, its queued coding would send documents that were destroyed.')
    represented = represented_runs(entries)
    items = []
    for entry in entries:
        if not (replayable(entry) or undecided(entry)) or entry['id'] in represented:
            continue
        scope = _replay_scope(entry)
        remains = _what_remains(scope) if scope is not None else None
        item = {'entry': entry['id'], 'reason': reason_digest(entry['reason']), 'scope': scope, 'remains': remains,
                'needed': _needed(remains), 'status': 'nothing to do', 'event': None, 'outcome': None, 'error': '',
                'certificate': '', 'decided_by': '', 'covered': list(entry['encounter_ids']), 'added': 0}
        if scope is not None and entry['scope'] == WORKSPACE:
            item['added'] = added_documents(item['covered'], scope.encounter_ids)
        if undecided(entry):  # never carried out by a replay: a person decides (undecided)
            item['decided_by'] = decided_by(entry, entries)
            item['own_commit'] = bool(item['decided_by']) and item['decided_by'] == committed_of(entry)
            item['status'] = DECIDED if item['decided_by'] or not item['needed'] else DECIDE
            item['needed'] = False
        elif item['needed'] and legal_hold.is_held(scope.workspace_id):
            item['status'], item['needed'] = HELD, False
        items.append(item)
    missing = sum(not DisposalEvent.objects.filter(pk=entry['id']).exists() for entry in entries)
    if not execute_it:
        return {'ledger_rows_missing': missing, 'items': items, 'stopped': None}
    reasons, going = [], set()  # every entry's refusals first: a replay refuses having changed nothing, or it goes on
    for item in items:
        if not item['needed']:
            continue
        try:
            names = scope_files(item['scope'])
            manifest(names)  # a file that cannot be read refuses here, before any entry is destroyed
            found = refusals(item['scope'], names, holds_only=True, closed_required=False, going=going)
        except Refused as exc:
            found = exc.reasons
        reasons += [f'Ledger entry {item["entry"]}: {reason}' for reason in found]
        going.update(item['scope'].encounter_ids)
    if reasons:
        raise Refused(*reasons)
    with transaction.atomic():
        restored = sum(_insert_entry(entry) for entry in entries)
        STOP_SIGNAL_HOLD.hold()  # the ledger's rows begin to commit: a stop signal from here waits for the next entry
    report = {'ledger_rows_restored': restored, 'items': items, 'stopped': None}
    for index, item in enumerate(items):
        if not item['needed']:
            continue
        try:
            STOP_SIGNAL_HOLD.safe_point()  # a stop signal held since the last commit stops the replay here
            item['event'], item['outcome'] = _run(item['scope'], dict(
                reason=item['reason'], by=runner, approved_by=approver, authorization_ref=authorization_ref,
                notes=f'replay={item["entry"]}'), holds_only=True, close=True)
            item['status'] = item['event'].stage
            if item['scope'].kind == WORKSPACE:  # what the transaction itself destroyed
                item['added'] = added_documents(item['covered'], item['outcome'].encounter_ids)
        except Unrecorded as exc:  # it ran: its certificate is the record
            item['status'], item['certificate'] = 'unrecorded', exc.text
            report['stopped'] = item['entry']
        except (Refused, NotDestroyed) as exc:  # rolled back: nothing of this entry was destroyed
            item['status'] = 'refused' if isinstance(exc, Refused) else 'not destroyed'
            item['error'] = ' '.join(exc.reasons) if isinstance(exc, Refused) else str(exc)
            report['stopped'] = item['entry']
        except Exception as exc:  # noqa: BLE001 - reported, never mistaken for nothing having been destroyed
            item['status'], item['error'] = 'error', f'{type(exc).__name__} (logged)'
            log.exception('a ledger replay stopped on an error')
            report['stopped'] = item['entry']
        except BaseException as exc:  # noqa: BLE001 - an interrupt: the replay stops, its report goes with it
            item['status'], item['certificate'] = INTERRUPTED, getattr(exc, 'disposal_certificate', '')
            report['stopped'] = item['entry']
            for later in items[index + 1:]:
                if later['needed']:
                    later['status'] = 'not attempted'
            exc.disposal_report = report
            raise
        if report['stopped']:
            for later in items[index + 1:]:
                if later['needed']:
                    later['status'] = 'not attempted'
            break
    return report
