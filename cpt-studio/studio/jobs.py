"""The coding pipeline's jobs (BUILD-SPEC sections 1 and 3) and the worker machinery they run on.

upload, answers or retry -> start_round -> Job kind 'code' -> stage_code: prepare the document -> the READER send ->
the CHECKER send -> combine (studio.fable.result) -> the round done -> the encounter state (studio.state).

The worker is one process running CPT_STUDIO_CONCURRENT_DOCUMENTS threads, each claiming queued jobs with
SELECT ... FOR UPDATE SKIP LOCKED on its own database connection. One chain per encounter: every member action that
queues a job holds the encounter row lock and refuses while one is queued or running. Every send is checked against
the document's spending ceiling - its worst case counts every attempt it may make, its server-side fallback's included,
from the API's free token count, and with no count nothing is sent -, takes one of N provider slots without waiting
(none free: the job is queued again) and is reserved in the database before any network I/O; a member's Stop is
observed before each send. Nothing is ever sent again automatically: a round reuses a read it already paid for; an
outcome that may have reached the vendor is recorded unknown, and Resume and Retry of its round wait for an operator's
reconcile; a stage that died is settled as it would have settled itself, never cancelled past a send it made.

A count the account refused (release 4.6, R46-7; the owner's D1062 finding). With no count nothing is sent, as ever;
a count the API refused for the ACCOUNT - by its status and type (401, 402, 403, 404, the account error types, a 429
whose type is not a rate limit's - one with no type is no evidence, R46-LENS-5), a documented spend limit's code
(R46-LENS-4: every one the pinned SDK lists), or, for a 400 invalid_request_error only, a free control
count of a request with no document in it refused as well (account_refusal) - is held (held_count): a run of its own
purpose, COUNT_REFUSED, never sent and costing nothing, and the InterpreterHold naming it, so every practice's coding
pauses until an operator releases it with a note (D39's precedent), and the member reads that coding is paused, never
that the service is busy. A send the API refused with that 400 is the account's too when its control is refused
(account_outcome): held, never "This PDF could not be read". The API's prose is never read, and a document's own 400
never holds anything.

ICD-10-CM diagnoses (release 3, R3-8; D430). A round's ICD-10 mode is fixed when the round is made (context_snapshot,
D-X-54: studio.features.for_workspace's value, kept in the context only when it is 'on' or 'checker') and the round is
coded by it, never by the live setting, so a Resume after the flag moved never pairs a release-2 reader with a DX
checker. A round with no mode is coded exactly as release 2 codes it. A round with one is sent the DX texts; its
reader's diagnoses - and every reader line whose code reads as an ICD-10-CM code (D-X-74 (b)) - are looked up in the
official lists before the checker is asked, and the checker's additions after the combination: two lookups, each in a
savepoint of its own that catches DatabaseError only, so a failed lookup records 'not_checked' and the round goes on
(D-X-53). The official facts enter the checker's text only for a round coded with ICD10=checker (D-F-4), and only when
its first lookup found the lists holding a release: with none installed, or a lookup that failed, the checker is sent
exactly what a round coded with ICD10=on is sent - the DX texts with no facts block, never release 2's checker beside
a DX reader (D-X-54) -, and the lists' staleness warning tells the operator (decisions-2 C-Q8, read so by decisions-3
C-Q1). The round stores its diagnoses beside its codes, never inside them (CodingRound.diagnoses), and its lookups one
entry each, as they were made (CodingRound.diagnosis_reference: D-X-81's nested shape, _diagnosis_fields). The lists'
facts are shown and, with 'checker', given to the checker (D358; the owner's D435); and - release 3.2, D-R32-5 (D-F-4
as amended by the owner's D461: code around Fable checks its output against the official list and fails closed; D497)
- a D line both reads keep ready stays ready only when the list confirms its code for the date, else it goes to a person
with the list's sentence, and a D line the list rejects takes the second check's own code, still for a person, when
every review of it names that code, the round asks nothing about the line (fable_result.asked_about; the lead's D519)
and the list confirms it (fable_result.checked_diagnoses). Nothing else here holds,
drops or changes a code or a status, and no approval is refused for what the list says - but release 4.7's quote check
(studio.quotecheck, R47-4): a ready line whose quotes come from pages with no text layer moves to needs_review unless a
second reading of the page images read every one of them on its page; it changes no code, unit, modifier or quote and
no other status, and never fails, cancels or queues a round; and the answer step is told each line's status as it
stood before the check (_code), so its requests are the same with the check off or on.

The answer step (release 3, R3-11 and R3-12; lane A). With AUTO_ANSWER on, after the combination the round is written
running with its codes and questions, the finder and the answer checker read its own document for the answers to its
own questions (studio.fable.answers), and the round is written done with one found-answer row per askable question -
each send under the same discipline, a paid answer read never sent again, and nothing that ends the step early ever
failing, cancelling or queuing the round again. In mode auto, a round whose every question was found starts the
automatic round, which never searches. PURPOSES counts the four coding sends; DECIDING_PURPOSES the two that decide
how a round ends. The next round's context names the found answers in force (context_snapshot's found).

The CMS reference facts (release 3.2, D503; the owner's D499). A round coded with ICD-10 on and made while
studio.features.cms_facts_for gives 'checker' keeps, in its context under CMS_FACTS_KEY, the CMS sources that apply to
its date of service (studio.reference.cms_facts.context_entry), so every pass of it reads the same ones; its checker's
facts slot (prompts.checker_instruction_dx's facts, after the ICD-10-CM facts when there are any, a blank line between)
then also holds the facts cms_facts reads from them for the first coder's codes and modifiers, exactly as written:
the HCPCS Level II modifiers' descriptors and - for a Medicare claim alone, Medicare's NCCI tables - the NCCI
practitioner PTP edits of its code pairs and its codes' practitioner MUEs (_with_cms_facts; refutation round 1,
F-r1-0-0 and F-r1-0-2) - and, the anesthesia build's S4, for an anesthesia round of a Medicare claim alone, CMS's
anesthesia base units of its codes (rulings R3 (c), (d)): whether a round is an anesthesia round is passed to
cms_facts from the mark the round is made with (context_snapshot) and reads back (round_anesthesia), so every other
round keeps and is told exactly what it was before. A round coded with ICD-10 off never carries the key, so its context
and both its requests stay release 2's; nor does one made with the switch off, whose requests are as before. The
reader is never told them, and nothing here reads them: they are the checker's facts alone, never a rule (D358, D497).
CMS's own entries of the HCPCS Level II codes go the same way (rulings HE-1 to HE-4, 2026-12-27), whoever pays the
claim: such a round also keeps, under HCPCS_CODES_KEY, the newest file of them begun on its date of service, and its
checker is told that file's words and days of each code the first coder wrote that is not in force on the date, with
the codes that began the day after its last one (studio.reference.hcpcs_codes, _with_hcpcs_codes) - a round whose
codes are all in force exactly what it was told before.

The anesthesia mode (ruling R1, the owner's D960; the anesthesia build's S1). A round made in an anesthesia workspace
(studio.features.anesthesia_for, asked in modes_for from the one read of the workspace with its category) with ICD-10
on keeps ANESTHESIA_MODE ('anesthesia@1') in its context under ANESTHESIA_KEY, fixed when the round is made, as its
ICD-10 mode is (context_snapshot); round_anesthesia reads it back from the round alone, never from the live workspace or
the settings, so what reads it treats a round as it was made. A round made with ICD-10 off, or in any other workspace,
never carries the key, so its context and both its requests are as before. The anesthesia build's S2: a round marked
with a mode of ANESTHESIA_PAIRS is sent that mode's two texts in place of the DX pair (_pair), wherever a round is
coded - the first round, the answered round, a Resume, a Retry, Code it, the automatic round all code in _code, by the
round's own mark (S2's third clinical re-attack, R3-CLIN-2: no automatic round is made in an anesthesia workspace,
whose answer step studio.features.for_workspace always gives 'off', so _answer_plan's rule 1 skips it there) - and
its reader and checker always come from the same mode: a pass that reuses the round's paid reader
pairs it with the checker of the round's own mode, and a paid reader sent another mode's text fails the round before its
checker is sent (_same_mode; D-X-54's mixed pair). Its checker's listing carries each reader line's anesthesia block,
and its combination reads the blocks (studio.fable.result, ``anesthesia``) and is told whether the office had answered
anything when the round was made (``answered``: its context's answers; S2's third clinical re-attack, R3-CLIN-4);
every other round's requests and rows are as before - ``answered`` is read for every round, so a stored context that is
not an object is read as {}, as prompts.practice_context reads it, and such a round is coded as main codes it (S2's
fifth repair, R5BI-1). S2's eighth repair (the lead's D1096, the rulings' Clarification 7): in an anesthesia round a
final answer that lacks a key its form requires in the diagnosis part leaves the round's diagnoses unread exactly as
unread sections do (studio.fable.result.form_reads) - for its corrections and its citations as for its combination,
which also holds the round's ready lines for any gap. S2's tenth repair (R10-1; the lead's D1105, the rulings'
Clarification 9): in an anesthesia round whether the diagnosis sections (and the reader's own) were read exactly is
read past the gaps - a marker naming a line a named gap took away is the gap's, never an unplaced marker - and the
combination, the corrections and the citations all take that one reading (studio.fable.result.round_reads, gap_lines);
every other round's reading is as before. A change to the anesthesia texts makes 'anesthesia@2' (ruling R1).

The codes of a new year (the sheet of 2027, and the one of late 2026; studio.reference.code_year). A round coded with
ICD-10 on whose date of service lies in a time whose codes the models did not learn, or is not known, has both its reads
told that time's sheet, before role texts that name its year and say what the sheet is for (_code_year, _pair). The date
alone chooses, so the context keeps nothing of it and an anesthesia round keeps its mode; a round dated before
2026-07-01 is sent what it was sent before. A pass that reuses the round's paid reader tells its checker the sheet and
the year that reader was told, from the reader's own stored request. Nothing here reads the sheet: the agents judge by it
(the owner's D568).
"""
from __future__ import annotations

import contextlib
import dataclasses
import functools
import hashlib
import json
import logging
import re
import string
import threading
import time
import uuid
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from types import SimpleNamespace
from typing import NamedTuple, Optional

from django.conf import settings
from django.db import DatabaseError, IntegrityError, close_old_connections, connection, transaction
from django.db.models import Case, Count, Exists, F, IntegerField, OuterRef, Q, Subquery, Value, When
from django.db.models.functions import Coalesce
from django.utils import timezone

from . import audit, features, models, pagecheck, state
from .storage import OriginalCorrupted, StoreKeyUnavailable, in_practice_folder, read_own_original, store_original
from .fable import (BUSY, CEILING, CONVERT, DECLINED, DOCUMENT, FAILED, HOLD, STORAGE, TOO_LONG, UNAVAILABLE,
                    UNKNOWN, UNREADABLE)
# The sender (studio.fable.client, and the Anthropic SDK it loads) is imported where a worker's send needs it - in
# _live_gate, _code and _send - never here: the web imports this module and never sends (release 2, R2-4); the worker
# loads it at its start (studio/management/commands/run_worker.py). tests/test_web_process.py holds both.
from .fable import answers as fable_answers
from .fable import document as fable_document
from .fable import pricing, prompts
from .fable import result as fable_result
from .reference import code_year

log = logging.getLogger(__name__)

Job, Round, Run = models.Job, models.CodingRound, models.ProviderRun
CODE = 'code'  # Job.kind of the coding stage
DATE = 'date'  # Job.kind of the bulk upload's date stage (studio.bulk.stage_date): before a document's round 1
BATCH_KEY = 'batch'  # Encounter.user_values key naming a bulk upload's batch (studio.bulk.BATCH_KEY is this one)
# Encounter.user_values key of a batch document a person acted on from its own card (its date given, or its reads made
# again): its work since is that document's own, not its batch's (the lead's D652 (2); studio.bulk.CARD_KEY is this one)
CARD_KEY = 'card'
READER, CHECKER = 'coding_reader', 'coding_checker'  # ProviderRun.purpose of its two sends
# Release 3 (FEATURES-SPEC R3-11; D-F-14): ProviderRun.purpose of the document search's two sends, the finder's and the
# answer checker's (13 and 14 of the column's 16 characters; studio_run_round3 names both, migration 0028)
ANSWER_FINDER, ANSWER_CHECKER = 'answer_finder', 'answer_checker'
ANSWER_PURPOSES = (ANSWER_FINDER, ANSWER_CHECKER)
# Release 3, the purposes split (R3-11): PURPOSES is every coding send of a round - the reader's first (ops/bench reads
# PURPOSES[0] as the reader's), the checker's, then the document search's two - so spend (spent_usd), the stale sweep
# (mark_stale), the operator's round card, the console and the installer's close and undo hazards count and settle the
# answer runs with no change to their code. DECIDING_PURPOSES are the two sends that decide how a round ends: an answer
# run never decides it (abandoned_outcome) and never holds back a Resume, a Retry or a member's act on the answers
# endpoint (awaiting_reconcile). studio_run_round serves lookups of the deciding two, studio_run_round3 of all four
# (migration 0028; tests/test_models.py pins both conditions to these two names).
PURPOSES = (READER, CHECKER, ANSWER_FINDER, ANSWER_CHECKER)
DECIDING_PURPOSES = (READER, CHECKER)
# Release 3 (ruling D-X-68): what the console calls each coding send - the round card's runs (studio.operator.run_view)
# and the standing holds' runs (templates/studio/ops_index.html) - and D431's tab once it merges
PURPOSE_LABELS = {READER: 'Coding review', CHECKER: 'Second check', ANSWER_FINDER: 'Document search',
                  ANSWER_CHECKER: 'Document search check'}
PROVIDER = 'anthropic'
ADAPTER_VERSION = 'cptstudio-fable-coder@2'  # release 3 (R3-8): a label on every coding run, never part of a request
# Release 4.6 (R46-7): ProviderRun.purpose of the run a token count the account refused leaves - never sent, costing
# nothing, in no purpose tuple (so no spend, sweep, round card or installer close meets it): the standing hold's run
# (held_count) - 13 of the column's 16 characters; and the purpose a control count's provider.counting row names (it
# makes no run)
COUNT_REFUSED = 'count_refused'
COUNT_CONTROL = 'count_control'
# Release 3 (D-X-54): the ICD-10 modes a round can be coded with - studio.features.for_workspace's value for its
# workspace when the round is made, kept in its context under ICD10_KEY only when it is one of these
ICD10_ON, ICD10_CHECKER = 'on', 'checker'
ICD10_MODES = (ICD10_ON, ICD10_CHECKER)
ICD10_KEY = 'icd10'
# Release 3.2 (D503): the CMS reference facts' mode that puts them in a round, and the round's context key that keeps
# the sources it reads (studio.reference.cms_facts.CHECKER and CONTEXT_KEY; held equal by tests/test_cms_facts.py) -
# kept only in a round coded with ICD-10 on, and only when the mode is 'checker'
CMS_FACTS_CHECKER = 'checker'
CMS_FACTS_KEY = 'cms_facts'
# Ruling HE-1 (2026-12-27): beside it, the key that keeps the round's file of CMS's HCPCS Level II codes
# (studio.reference.hcpcs_codes.CONTEXT_KEY; held equal by the same test), only when one had begun on its date
HCPCS_CODES_KEY = 'hcpcs_codes'
# Ruling R1 (the owner's D960): the anesthesia mode a new round is made with, the modes a round can be coded with, and
# the round's context key that keeps the mode - only in a round made in an anesthesia workspace with ICD-10 on
# (context_snapshot; round_anesthesia). A later change to the anesthesia texts makes 'anesthesia@2' (ruling R1). The key
# is not the category's slug (S1's refutation, F2): no constant here equals it, so none can stand in for
# studio.features.anesthesia_for (tests/test_features.py reads the source)
ANESTHESIA_MODE = 'anesthesia@1'
ANESTHESIA_MODES = (ANESTHESIA_MODE,)
ANESTHESIA_KEY = 'anesthesia_mode'
# The anesthesia build's S2: each mode a round can be marked with, and the (reader, checker) texts it is sent - read by
# _pair, and by an undo's close in the image a switch-back hands the rows to (ops/install.py UNRUNNABLE_STAGES'
# 'anesthesia_modes': a pair whose image codes no round of a mode gets every such round failed, never resumable)
ANESTHESIA_PAIRS = {ANESTHESIA_MODE: (prompts.READER_SYSTEM_ANES, prompts.CHECKER_SYSTEM_ANES)}
# Release 3 (D-X-65, R3-14; lane A): the date of service a member corrected, the key of Encounter.user_values the answers
# endpoint writes and of a round's context (context_snapshot) - only in a round coded with an ICD-10 mode
CORRECTED_DATE_KEY = 'service_date_corrected'
# R3-5's state of a code the official lists could not be read for when its round was coded (a database error,
# D-X-53); a stored one is checked again when the round is read (studio.reference.icd10cm, lane R)
DX_NOT_CHECKED = 'not_checked'
# D-X-74 (b): the states of the lists' fact that put a code line whose code reads as an ICD-10-CM code into
# diagnosis_reference['cpt_lines'] - its code is in an installed release (valid, header, not_in_release, date_unknown),
# or its lookup could not tell (not_checked, not_installed: checked again when the round is read); with any other
# (not_icd10cm, no_release_for_date) the line shows no fact
DX_CPT_LINE_STATES = ('valid', 'header', 'not_in_release', 'date_unknown', 'not_checked', 'not_installed')
# decisions-2 C-Q8: the key under which a round's first lookup records, when its reader listed a diagnosis, whether the
# lists held any release when it read them (None: the lookup failed); a round coded with ICD10=checker gives its checker
# the official facts only when it is True
DX_LISTS_INSTALLED = 'installed'
# Release 4.1 (D-R41-6 as amended, the refutation's ID-1): the states of the first lookup's fact under which a
# diagnosis's code is one the release in force's list holds - the only codes that enter the checker's official
# ICD-10-CM block (_official_rows)
DX_LISTED_STATES = ('valid', 'header')
# Release 4.1 (D-R41-6 as amended (d); the refutation's ID-2 and INST-3): the key of diagnosis_reference under which a
# round coded with ICD10=checker keeps, while it is coded, what its official ICD-10-CM block was first built with -
# {'tables': the Table-and-Index archive's sha256 when the block was given its Tabular notes, else None; 'index' (the
# ICD-10-CM Index, D1118): the compiled Index's sha256 when the block was given its Index parts, else None} - written on
# the pass that first builds it, so every later pass that can send its checker (a Resume, a requeue: each comes before
# the round's final record) rebuilds the request first built whatever was installed since (R3-6): a kept entry with no
# 'index' (a round first built before the Index was given) is rebuilt without it. The final record
# (_diagnosis_fields) keeps D-X-81's shape, as pinned; what the checker was sent stays in its own stored request.
DX_OFFICIAL = 'official'


class KeptTablesChanged(ValueError):
    """The Table-and-Index archive a round's official block was first built with is not installed as the round keeps it:
    the coding stage fails the round before its checker is sent (fail closed, as cms_facts.KeptSourcesChanged and
    _told_release are), so no checker is sent a block other than the one first built."""
# a date of service as the lists and the page read it (YYYY-MM-DD: studio.reference.icd10cm, studio.customer)
_DX_DATE_SHAPE = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}')
PROVIDER_LOCK_KEY = 0x435054535455  # 'CPTSTU': slot n is the advisory lock PROVIDER_LOCK_KEY + n
INSURANCE = ('medicare', 'medicaid', 'commercial', 'unknown')
# A job that cannot start within this window expires (cancelled, resumable).
QUEUE_DEADLINE = timedelta(minutes=120)
REQUEUE_SECONDS = 2  # a job queued again (no free slot) waits this long in its thread
STALE_SWEEP_SECONDS = 60  # how often the running worker settles stages a dead thread or process left 'running'
# A running code job no thread of this process runs is taken for dead after this long: a round's seven sends of up to
# 96,000 output tokens each - the specialty check's three (D572: its two reads and its referee, studio.specialty), the
# reader's, the checker's and, from release 3, the document search's two (R3-11) - at 960 s each at the slowest rate
# measured (100 tokens a second, whatever the effort: the bound is max_tokens at that rate), and the document's
# preparation: 7 x 960 + 70 = 6,790 s (D-F-20: 3,600 s before release 3, which covered the coder's two sends; 5,400 s
# for release 3's four); release 4.5's page check adds at most its wait for the date stage's PDF turn and its bounded
# parse (pagecheck.turn_wait_seconds(), one child's 50 s turn for each other document coded at once - 150 s at the
# settings default of 4, 350 s at the installer's 8 (release 4.6's repair round 2, R46C-3) - + pagecheck.SECONDS
# 45): 6,985 s at 4 and 7,185 s at 8, still under this threshold (tests hold both sums). The sum counts the document's
# conversion as docx_package.CONVERT_SECONDS (70 s, a conversion's own bound), not the worker's wait for the
# converter's queue (fable.document.converter_wait_seconds(): 300 s at 4, 580 s at 8 - with it the sums are 7,215 s
# and 7,695 s, past this threshold): a known limit (release 4.6's re-attack R46D-MEM-1, the lead's D1104) with no
# practical effect - mark_stale never sweeps a job one of this process's threads runs (_live), and the worker's
# startup sweep settles every other running one.
# Release 4.7 (R47-1; the refutation's R47-ID-4): with settings.QUOTE_CHECK on, a round makes one more send - the quote
# check's (studio.quotecheck), after the coder's two -: 8 x 960 + 70 = 7,750 s; with the page check's wait and parse
# 7,945 s at 4 and 8,145 s at 8 (the merge of release 4.6, whose wait grows with the figure), so while the switch is
# on a code job's threshold is CODE_STALE_SECONDS_QUOTE_CHECK; with it off a round makes the seven and the threshold
# is CODE_STALE_SECONDS, exactly as before the check (stale_threshold reads the switch, and every sweep reads the
# threshold there). With the converter's queue wait in place of CONVERT_SECONDS those sums are 8,175 s and
# 8,655 s, the second past CODE_STALE_SECONDS_QUOTE_CHECK: release 4.6's known limit above, with the same reason it
# has no practical effect.
# Release 4.7's assembly (the ICD-10-CM Index, D1118's slices 1 and 2; D1149): the Index adds no send and no purpose,
# so every sum above is a round's sends as it was; what it adds is the checker's archive read, its Index compiled with
# its Tabular List (studio.reference.icd10cm_official.tables: once a process and release, under one lock), measured
# 2026-12-20 at 7.6 to 8.4 s a release on the three pinned archives (the Tabular List alone 1.2 to 1.4 s), so a thread
# queued behind all three reads waits about 25 s, once in a worker's life - counted in no sum here, as the Tabular
# read's second never was. Added to them: 8,170 s at 8 with the switch on, under CODE_STALE_SECONDS_QUOTE_CHECK (the
# installer writes it on); 7,210 s at 8 with it off, 10 s past CODE_STALE_SECONDS - a known limit with release 4.6's
# reason above, and no practical effect; and the stop timeout's coder stage, 2 x 960 + 70 + 25 s, inside STOP_SECONDS.
# A date job's own threshold (settings.STALE_RUNNING_SECONDS) is unchanged: its PDF read may now wait one page check's
# child (at most 45 s) for the turn, and a job a thread of this process runs is never swept anyway (_live). Never below
# the worker's stop timeout (ops/install.py STOP_SECONDS; ops/test_install_coding.py
# StopBoundTests holds the rule): a worker asked to stop sends neither a check's read, an answer send nor the quote
# check's (worker_stopping), so a parked worker can still finish only one send in flight, or the coder's two. The worker's
# own threads are never swept (_live).
CODE_STALE_SECONDS = 7200
CODE_STALE_SECONDS_QUOTE_CHECK = 8400
RECONCILE_NOTE_CHARS = 12
STOPPED_MESSAGE = 'Stopped by a workspace member; nothing more was sent.'
BUSY_MESSAGE = 'Wait for processing to finish (or stop it) first.'
RETRY_NOTHING = 'There is no failed coding to try again.'
# Resume or Retry of a round with a send whose outcome is not known and no operator's reconcile yet (FIX-SPEC 4).
RECONCILE_FIRST = 'Whether the last coding finished is not known yet. It can run again once it has been checked.'
# Release 1, D1: a practice closed by `dispose --close` (Workspace.closed_at) starts no new coding; reading stays on.
CLOSED_MESSAGE = 'This practice is closed, so no coding can be started. Its documents can still be read.'
CLOSED_JOB_ERROR = 'The practice was closed before this stage started; nothing was sent.'
DESTROYED_MESSAGE = 'This document was destroyed; nothing of it can be coded.'
FAILURE_TEXT = {
    UNREADABLE: 'The coding result could not be read. Try again.',
    CEILING: 'This document reached its spending limit.',
    # release 4.6 (R46-7): a hold stops every practice until an operator releases it - said plainly, never "credit"
    # or "tokens" (the customer denylist), and never that the document is at fault
    HOLD: ("Coding is paused for every practice on this installation until CPT Studio's team resumes it. Nothing is "
           "wrong with this document, and your answers are kept. Try again later."),
    BUSY: 'The coding service is busy. Try again in a few minutes.',
    CONVERT: fable_document.CONVERT_TEXT,
    DOCUMENT: 'This document could not be read.',
    DECLINED: 'This document could not be coded.',
    TOO_LONG: 'The coding result was too long to finish. Try again, or split the document.',
    UNKNOWN: 'Coding was interrupted, and whether it finished is not known. It can be tried again once it has been '
             'checked.',
    FAILED: 'Coding did not finish. Try again.',
    UNAVAILABLE: 'Coding is not available right now.',
    STORAGE: fable_document.STORAGE_TEXT,
}


# The specialty check's refusals (the owner's D572; studio.specialty), each read by name in
# studio.api.JOB_REFUSAL_NAMES: a choice only a person at the practice may make (never an automated agent, an operator
# or a viewer); a round a stopped document starts only through Code it; a document the practice chose not to code,
# which is never coded again; and a choice made for a document that is no longer waiting for it.
SPECIALTY_PRACTICE_ONLY = 'Only a person at the practice can choose this. Sign in as yourself to choose.'
SPECIALTY_CHOOSE_FIRST = "This document was stopped before coding. Choose Code it or Don't code it first."
NOT_CODED_MESSAGE = "This document was not coded, by your practice's choice. To code it, upload it again."
SPECIALTY_NOT_WAITING = 'This document is not waiting for that choice.'


class StageFailure(Exception):
    """A stage failed for a reason the member should read."""


class StageCancelled(Exception):
    """The stage observed a Stop and ended without sending anything more."""


class Requeue(Exception):
    """The stage could not start its send now (every provider slot is in use); it is queued again."""


class Refused(Exception):
    """A member action was refused; the message says why (the API answers 409)."""


def failure_text(kind: str, document=None) -> str:
    """The customer's sentence for a round that failed with ``kind`` (the document's own wording for DOCUMENT)."""
    if kind == DOCUMENT and document is not None:
        return fable_document.REFUSED_TEXT.get(document.kind, FAILURE_TEXT[DOCUMENT])
    return FAILURE_TEXT.get(kind, FAILURE_TEXT[FAILED])


# --- enqueueing and member actions -------------------------------------------------------------------------------------

def enqueue(kind, *, encounter, revision, key, requested_by=None):
    """Create the job for ``key`` once. A repeated key returns the existing job."""
    job, _ = Job.objects.get_or_create(
        idempotency_key=key,
        defaults={'encounter': encounter, 'revision': revision, 'kind': kind, 'requested_by': requested_by,
                  'deadline_at': timezone.now() + QUEUE_DEADLINE})
    return job


def clear_stop(encounter):
    """A member asked for processing again: lift the encounter's Stop."""
    models.Encounter.objects.filter(pk=encounter.pk).update(stopped_at=None, stopped_by=None)


def is_stopped(encounter_id):
    return models.Encounter.objects.filter(pk=encounter_id, stopped_at__isnull=False).exists()


def busy(encounter):
    return encounter.jobs.filter(state__in=[Job.QUEUED, Job.RUNNING]).exists()


def practice_closed(workspace_id) -> bool:
    """Whether the practice was closed (release 1, D1: dispose --close sets Workspace.closed_at): read from the database
    each time, so a close takes effect on the next upload, coding request or claimed job of any process."""
    return models.Workspace.objects.filter(pk=workspace_id, closed_at__isnull=False).exists()


def _closed_for(encounter_id) -> bool:
    return models.Workspace.objects.filter(encounters__pk=encounter_id, closed_at__isnull=False).exists()


def _locked(encounter):
    return models.Encounter.objects.select_for_update().get(pk=encounter.pk)


def latest_round(encounter):
    return Round.objects.filter(encounter_id=encounter.pk).order_by('-number').first()


def context_snapshot(encounter) -> dict:
    """A round's context (BUILD-SPEC 2): the date of service and the insurance the document carries
    (Encounter.user_values: a member typed them, or the date was read from the note), and every answer so far, oldest
    first; all that the date chooses is _date_chosen's, so a date read later chooses it again (dated_context).
    Release 3 (D-X-54): and, under ICD10_KEY, the ICD-10 mode in force for the
    encounter's workspace (icd10_mode_for) only when it is 'on' or 'checker' - so a round made with ICD-10 off keeps
    release 2's context exactly, and a round is coded by the mode it was made with (round_icd10), never the live
    setting. With that mode, and only when a member corrected the date of service (user_values.service_date_corrected,
    the answers endpoint's: studio.decisions.record_changes), the correction under CORRECTED_DATE_KEY (D-X-65, R3-14,
    D-F-31; refutation round 1, A-r1-idempotent-1): the round's coder is told it (prompts.practice_context) and the
    official lists are read for it (_lists_date), as its page reads it (studio.customer.round_service_date); the
    document's first date stays under service_date. Release 3 (R3-12; D-X-65, D-F-33): under FOUND_KEY, every found
    answer in force on the encounter (found_answers_in_force: accepted, its latest act a use - not changed, rejected or
    withdrawn), oldest first, each {'found_answer': its id, 'question': as asked, 'reading': the finder's sentence,
    'quotes': [{'text', 'page'}] - the API's located passages} - only when at least one is in force: its coder is shown
    the passages apart from the coding review's readings (prompts.practice_context), and a withdrawal, the holds list,
    Resume and the agent refusal read the ids (found_named). A round with none of the three keys stores release 2's
    context exactly. Release 3 (lane A2's refutation round 1, the class of guess-3 and compliance-1): an answer that is a
    passage he chose in a conflict (chosen_from: its text the passage's fixed rendering, document text) is stored on
    one line (prompts._one_line), as the found block writes its values, so no document text starts a line of release
    2's answers block, and so is every question, a model's text (ruling TW-3); every other answer - release 2's, his own
    words - exactly as typed. Ruling R1 (the owner's D960):
    with an ICD-10 mode, and only in an anesthesia workspace (modes_for: studio.features.anesthesia_for),
    ANESTHESIA_MODE under ANESTHESIA_KEY, read back by round_anesthesia from the round, never from the live workspace;
    no other round carries the key."""
    values = encounter.user_values if isinstance(encounter.user_values, dict) else {}
    service_date = values.get('service_date')
    insurance = values.get('insurance')
    answers = models.CodingAnswer.objects.filter(encounter_id=encounter.pk).order_by('answered_at', 'pk')
    context = {'service_date': service_date if isinstance(service_date, str) and service_date.strip() else None,
               'insurance': insurance if insurance in INSURANCE else 'unknown',
               'answers': [{'question': prompts._one_line(answer.question),
                            'answer': answer.answer if answer.chosen_from_id is None else prompts._one_line(answer.answer)}
                           for answer in answers]}
    icd10, cms_facts, anesthesia = modes_for(encounter)
    if icd10 in ICD10_MODES:
        context[ICD10_KEY] = icd10
        corrected = values.get(CORRECTED_DATE_KEY)
        if isinstance(corrected, str) and corrected.strip():
            context[CORRECTED_DATE_KEY] = corrected
        if cms_facts == CMS_FACTS_CHECKER:  # release 3.2 (D503): only with ICD-10 on, so release 2's context holds
            context.update(_date_chosen(context, anesthesia))  # S4: the mark set just below
        if anesthesia:  # ruling R1 (D960): only with ICD-10 on, as the CMS facts, so every other round's context holds
            context[ANESTHESIA_KEY] = ANESTHESIA_MODE
    found = found_answers_in_force(encounter.pk)
    if found:  # D-X-65: the key only when one is in force, so a round with none keeps release 2's context
        context[FOUND_KEY] = [{'found_answer': str(row.pk), 'question': row.question, 'reading': row.answer,
                               'quotes': [{'text': quote['text'], 'page': quote.get('page')} for quote in row.quotes
                                          if isinstance(quote, dict) and isinstance(quote.get('text'), str)]}
                              for row in found]
    return context


def dated_context(round_, value: str) -> dict:
    """The context of ``round_``, made with no date of service, with the date ``value`` its specialty check's two reads
    agreed on (studio.specialty): what context_snapshot makes of the document with that date typed, all that a date
    chooses chosen again, by the round's own modes and never the live settings."""
    context = {**round_.context, 'service_date': value}
    if CMS_FACTS_KEY in context:
        context.pop(HCPCS_CODES_KEY, None)  # the newest file's, which may not have begun on that day
        context.update(_date_chosen(context, round_anesthesia(round_) is not None))
    return context


def same_context(one: dict, other: dict) -> bool:
    """Whether two rounds' contexts are the same whatever file of CMS's HCPCS codes each keeps (HCPCS_CODES_KEY): no
    member sent it, so a file installed since does not make what he sends again another correction (ruling HE-4). And
    whatever line breaks a question of it holds: a round made before ruling TW-3 keeps them, one made since does not."""
    def told(context):
        return {**context, HCPCS_CODES_KEY: None, 'answers': [
            {**item, 'question': prompts._one_line(item['question'])} for item in context.get('answers') or ()]}
    return told(one) == told(other)


# Release 3 (R3-12): the key of a round's context naming the found answers in force when it was made (context_snapshot)
FOUND_KEY = 'found'


def found_answers_in_force(encounter_id) -> list:
    """Every found answer in force on the encounter (studio.decisions.found_in_force, the one rule: accepted, and its
    latest act a use - used or used_auto), oldest first: its round's number, then its question's place in the round
    (q1, q2, ..., read as numbers), never a random id's order. Two statements, the second only when the encounter has an
    accepted found answer; none when it has none (every release-2 encounter)."""
    from . import decisions  # here: studio.decisions imports this module

    Found, Action = models.FoundAnswer, models.FoundAnswerAction
    rows = list(Found.objects.filter(round__encounter_id=encounter_id, accepted=True)
                .annotate(round_number=F('round__number')))
    if not rows:
        return []
    last = {key: action for key, action in (
        Action.objects.filter(found_answer_id__in=[row.pk for row in rows]).order_by('found_answer_id', '-pk')
        .distinct('found_answer_id').values_list('found_answer_id', 'action'))}
    kept = [row for row in rows if decisions.found_in_force(row, last.get(row.pk))]
    return sorted(kept, key=lambda row: (row.round_number, _question_place(row.question_key), row.created_at))


def _question_place(key) -> int:
    """A round's question id ('q12') as its place among the round's questions (12); one that is no such id last."""
    text = key[1:] if isinstance(key, str) and key[:1] == 'q' else ''
    return int(text) if text.isascii() and text.isdigit() else 10 ** 18


def icd10_mode_for(encounter) -> str:
    """The ICD-10 mode in force now for ``encounter``'s workspace: studio.features.for_workspace's (lane F; D-F-55: the
    setting within the features' scope, 'off' outside it), its workspace read with its category in one statement.
    Read when a round is made; a round is coded by the mode it stored (round_icd10)."""
    return modes_for(encounter)[0]


def modes_for(encounter) -> tuple:
    """(the ICD-10 mode, the CMS reference facts' mode, whether it is an anesthesia workspace) in force now for
    ``encounter``'s workspace: icd10_mode_for's, - release 3.2, D503 - studio.features.cms_facts_for's ('off' or
    'checker', within the same scope), and - ruling R1, the owner's D960 - studio.features.anesthesia_for's (True or
    False, whatever the switches say: context_snapshot keeps it only with ICD-10 on), from the one read of the workspace
    with its category, so a round's snapshot costs no statement more for either."""
    workspace = models.Workspace.objects.select_related('category').get(pk=encounter.workspace_id)
    icd10, _auto_answer = features.for_workspace(workspace)
    return icd10, features.cms_facts_for(workspace), features.anesthesia_for(workspace)


def round_icd10(round_) -> Optional[str]:
    """The ICD-10 mode ``round_`` is coded with (D-X-54): its context's ICD10_KEY when that is 'on' or 'checker'; None
    for a round made with ICD-10 off, or before release 3, which is coded exactly as release 2 codes it."""
    context = round_.context if isinstance(round_.context, dict) else {}
    icd10 = context.get(ICD10_KEY)
    return icd10 if isinstance(icd10, str) and icd10 in ICD10_MODES else None


def round_anesthesia(round_) -> Optional[str]:
    """The anesthesia mode ``round_`` is coded with (ruling R1, the owner's D960): its context's ANESTHESIA_KEY when
    that is one of ANESTHESIA_MODES and the round has an ICD-10 mode (round_icd10) - context_snapshot keeps the mode
    only with ICD-10 on, and a round without one is coded as release 2 codes it -; None for every other round. Read
    from the round's own context, never the live workspace or the settings."""
    context = round_.context if isinstance(round_.context, dict) else {}
    mode = context.get(ANESTHESIA_KEY)
    if not isinstance(mode, str) or mode not in ANESTHESIA_MODES or round_icd10(round_) is None:
        return None
    return mode


def round_model(round_, setting: str) -> str:
    """The model one coding send of ``round_`` goes to: settings' ``setting`` (MODEL_READER, MODEL_CHECKER or
    MODEL_QUOTE_CHECK), but in the two kinds of round that name their own (the switch to Claude Opus 5.6, D1259) - an
    anesthesia round (round_anesthesia), whose every coding send goes to MODEL_ANESTHESIA, and a round that is told
    something no document's first round is - the practice's answers, found ones in force, or a date of service it
    corrected (the three things prompts.practice_context adds; D1260) -, whose reader and checker go to MODEL_ANSWERED.
    Read from the round's own context, never the live workspace, so every pass of a round is sent alike under one set of
    settings. Such a round's quote check keeps MODEL_QUOTE_CHECK: it is told none of the three, only quotes and pages,
    and a paid reading of the same ones is reused whichever model made it (kept_check)."""
    if round_anesthesia(round_):
        return settings.MODEL_ANESTHESIA
    context = round_.context if isinstance(round_.context, dict) else {}
    if setting != 'MODEL_QUOTE_CHECK' and any(context.get(key) for key in ('answers', FOUND_KEY, CORRECTED_DATE_KEY)):
        return settings.MODEL_ANSWERED
    return getattr(settings, setting)


def _pair(icd10, anesthesia, year=None) -> tuple:
    """(the reader's system text, the checker's) of a round coded with ``icd10`` (round_icd10) and ``anesthesia``
    (round_anesthesia): release 2's pair with no ICD-10 mode, the DX pair with one, and - ruling R1, the anesthesia
    build's S2 - the pair of the round's anesthesia mode in place of the DX pair. One pair, from the round's own modes,
    for both sends of every pass (D-X-54: never a reader of one mode with a checker of another). ``year`` (_code_year):
    that pair's texts of the code year both reads are told the sheet of."""
    if year:
        return code_year.role_texts(year, _pair(icd10, anesthesia))
    if anesthesia:
        return ANESTHESIA_PAIRS[anesthesia]
    if icd10:
        return prompts.READER_SYSTEM_DX, prompts.CHECKER_SYSTEM_DX
    return prompts.READER_SYSTEM, prompts.CHECKER_SYSTEM


def _system_text(body):
    """The role's text of a stored request's ``body``: the same words whether it was sent as they are, marked for the
    prompt cache (studio.fable.client.build_request: one text block) or after a code year's sheet (the last of two)."""
    system = body.get('system') if isinstance(body, dict) else None
    if isinstance(system, list) and len(system) in (1, 2) and isinstance(system[-1], dict):
        return system[-1].get('text')
    return system


def _code_year(round_, kept_reader) -> tuple:
    """(the code year's sheet, the year its role texts name) both reads of ``round_`` are told
    (studio.reference.code_year), or ('', None): with ICD-10 off, as every request is release 2's then; for a date of
    service (_lists_date) before the first sheet's; and in a later pass of a round whose paid reader ``kept_reader``
    was told none. A pass that reuses that reader tells its checker the very sheet and year its reader was told, read
    from the reader's own stored request, whatever sheet the installed release has by then (as _told_release does), so
    no round is ever read by one with the sheet and one without, or with another."""
    if round_icd10(round_) is None:
        return '', None
    if kept_reader is None:
        year = code_year.for_date(_lists_date(round_))
        return ('', None) if year is None else (code_year.sheet(year), year.year)
    system = kept_reader.request_body.get('system')
    if not isinstance(system, list) or len(system) != 2:
        return '', None
    return system[0]['text'], code_year.named_in(system[1]['text'])


def _same_mode(run, reader_system: str, anesthesia) -> None:
    """Ruling R1 (the anesthesia build's S2; D-X-54's mixed pair): a paid reader ``run`` a pass reuses was sent the
    reader text of the round's own mode, wherever an anesthesia text is concerned - in an anesthesia round, its mode's;
    in any other, none of the anesthesia ones. ValueError otherwise: the coding stage's unexpected error fails the round
    before its checker is sent, so no checker of one mode is ever sent beside a reader answer of another (a Retry codes a
    new round). Any other round's reused reader is not read here, so its passes are as before."""
    sent = _system_text(run.request_body)
    pairs = list(ANESTHESIA_PAIRS.values())
    texts = {reader for reader, _checker in
             pairs + [code_year.role_texts(row.year, pair) for row in code_year.YEARS for pair in pairs]}
    if sent != reader_system and (anesthesia or sent in texts):
        raise ValueError("the paid reader of this round was sent another mode's reader text than the round's")


def _judge_unjudged(locked):
    """The lead's D-X-103: the typed answers release 2's web recorded after a switch-back take the found answers they
    answer out of force (studio.decisions.replace_unjudged) before a round's context is snapshotted, so its coder
    request never carries one beside the practice's contrary answer. ``locked``: the encounter, its row locked."""
    from . import decisions  # here: studio.decisions imports this module

    decisions.replace_unjudged(locked)


def start_round(encounter, revision, trigger, by):
    """A new coding round of ``revision`` (number = last + 1, queued, with the context as it is now) and its job
    ('code:<round>'). Upload, answers and retry call it; refused while a job of the encounter is queued or running.
    Lifts the encounter's Stop."""
    if trigger not in (Round.UPLOAD, Round.ANSWERS, Round.RETRY):
        raise ValueError(f'{trigger!r} is not a coding round trigger.')
    with transaction.atomic():
        locked = _locked(encounter)
        if locked.destroyed_at is not None:  # a tombstone (D1): no revision is left to code
            raise Refused(DESTROYED_MESSAGE)
        if revision.encounter_id != locked.pk:
            raise ValueError('The revision belongs to another encounter.')
        if practice_closed(locked.workspace_id):
            raise Refused(CLOSED_MESSAGE)
        if busy(locked):
            raise Refused(BUSY_MESSAGE)
        last = latest_round(locked)
        # D572 (D5): a document the practice chose not to code is never coded again; one the specialty check stopped
        # waits for Code it - a person's Retry (retry, specialty.code_it) - and nothing else starts its next round
        if last is not None and last.state == Round.FAILED and last.failure_kind == state.SPECIALTY_NOT_CODED:
            raise Refused(NOT_CODED_MESSAGE)
        if (last is not None and last.state == Round.FAILED and last.failure_kind == state.SPECIALTY_STOP
                and trigger != Round.RETRY):
            raise Refused(SPECIALTY_CHOOSE_FIRST)
        _judge_unjudged(locked)  # D-X-103: before the context is snapshotted
        round_ = Round.objects.create(encounter=locked, revision=revision, number=last.number + 1 if last else 1,
                                      trigger=trigger, context=context_snapshot(locked))
        clear_stop(locked)
        enqueue(CODE, encounter=locked, revision=revision, key=f'{CODE}:{round_.pk}', requested_by=by)
        audit.record(locked.workspace, 'coding.round_queued', encounter=locked, actor=by, round=str(round_.pk),
                     number=round_.number, trigger=trigger)
        state.refresh(locked)
    return round_


def stop_encounter(encounter, user):
    """A member's Stop: queued jobs are cancelled (their rounds with them); a running one stops before its next send."""
    now = timezone.now()
    with transaction.atomic():
        models.Encounter.objects.filter(pk=encounter.pk).update(stopped_at=now, stopped_by=user)
        stopped = 0
        for job in encounter.jobs.select_for_update().filter(state__in=[Job.QUEUED, Job.RUNNING]):
            job.stop_requested_at, job.stop_requested_by = now, user
            if job.state == Job.QUEUED:
                job.state, job.error, job.finished_at = Job.CANCELLED, 'Stopped by a workspace member.', now
                _cancel_queued_round(job)
            job.save(update_fields=['stop_requested_at', 'stop_requested_by', 'state', 'error', 'finished_at'])
            stopped += 1
    audit.record(encounter.workspace, 'pipeline.stopped', encounter=encounter, actor=user, jobs=stopped)
    state.refresh(encounter)
    return stopped


def awaiting_reconcile(round_) -> bool:
    """Whether a send of ``round_`` may have reached the vendor with no outcome known and no operator's reconcile yet: an
    UNKNOWN run not reconciled, or a run still marked sending whose stage no longer records it. Resume and Retry of the
    round wait for the reconcile (FIX-SPEC 4), so that read is not sent again, by anyone, before someone has looked.
    Release 3 (R3-11): the deciding sends only (DECIDING_PURPOSES) - an answer send of the round is never sent again
    either way (the answer step's rule 6), so its unknown outcome holds nothing back."""
    return Run.objects.filter(purpose__in=DECIDING_PURPOSES, scope__round=str(round_.pk)).filter(
        Q(state=Run.SENDING) | Q(state=Run.UNKNOWN, reconciled_at__isnull=True)).exists()


def resume(encounter, user):
    """Queue the latest round again when it was cancelled (a Stop, an expired queue, a worker that stopped): a fresh
    job for the same round, which reuses any read the round already has. None when there is nothing to resume - and
    when a send of the round failed though the round was closed as stopped (by an earlier close, say): the round then
    ends failed with that send's kind, and its read is not sent again. Refused while a send of the round awaits an
    operator's reconcile (awaiting_reconcile). None, too, for a round carrying a found answer an operator withdrew
    (release 3, automatic_carries_withdrawn): a withdrawal's cancellation is never undone by a Resume; such a round is
    retried (retryable)."""
    with transaction.atomic():
        locked = _locked(encounter)
        if practice_closed(locked.workspace_id):
            raise Refused(CLOSED_MESSAGE)
        if busy(locked):
            raise Refused(BUSY_MESSAGE)
        round_ = latest_round(locked)
        if round_ is None or round_.state not in (Round.CANCELLED, Round.QUEUED):
            return None
        if awaiting_reconcile(round_):
            raise Refused(RECONCILE_FIRST)
        failed = abandoned_outcome(round_)
        if failed:
            _update_round(round_, **_abandoned_fields(round_, failed))
            state.refresh(locked)
            return None
        if automatic_carries_withdrawn(round_):  # decisions A-Q4, A-Q1: never coded on with a withdrawn answer
            return None
        clear_stop(locked)
        Round.objects.filter(pk=round_.pk).update(state=Round.QUEUED, error='', failure_kind='', finished_at=None)
        job = enqueue(CODE, encounter=locked, revision=round_.revision,
                      key=f'{CODE}:{round_.pk}:resume:{uuid.uuid4()}', requested_by=user)
        audit.record(locked.workspace, 'pipeline.resumed', encounter=locked, actor=user, round=str(round_.pk))
        state.refresh(locked)
    return job


def retryable(round_) -> bool:
    """Whether a human retry may code the latest round ``round_`` again, as a new round: it failed - or (release 3) it
    was cancelled carrying a found answer an operator withdrew (automatic_carries_withdrawn), which no Resume continues:
    the page shows it as it shows a failed round, with release 2's Retry (the lead's decision A-Q3 of 2026-11-28, and
    decisions-5), and the new round's context leaves the withdrawn answer out. The one rule of retry and of
    studio.decisions.retry_offered. D572: never a document its practice chose not to code (state.SPECIALTY_NOT_CODED,
    final); a document the specialty check stopped is retried - its Retry is "Code it", a person's choice alone."""
    return ((round_.state == Round.FAILED and round_.failure_kind != state.SPECIALTY_NOT_CODED)
            or (round_.state == Round.CANCELLED and automatic_carries_withdrawn(round_)))


def retry(encounter, user):
    """A human retry of a failed round (retryable: or of a cancelled one carrying a withdrawn found answer): a new round
    of the current revision (trigger retry), read afresh. Refused while a send of the round awaits an operator's
    reconcile (awaiting_reconcile). D572: refused for a document its practice chose not to code; and the retry of a
    document the specialty check stopped is "Code it" - a person at the practice alone (specialty.practice_person: never
    an automated agent or an operator), whose choice is recorded on the new round in this transaction
    (specialty.code_it), so the new round is never checked."""
    from . import specialty  # here: studio.specialty imports this module

    with transaction.atomic():
        locked = _locked(encounter)
        if busy(locked):
            raise Refused(BUSY_MESSAGE)
        round_ = latest_round(locked)
        if round_ is not None and round_.state == Round.FAILED and round_.failure_kind == state.SPECIALTY_NOT_CODED:
            raise Refused(NOT_CODED_MESSAGE)
        if round_ is None or not retryable(round_):
            raise Refused(RETRY_NOTHING)
        if awaiting_reconcile(round_):
            raise Refused(RECONCILE_FIRST)
        stopped = round_.state == Round.FAILED and round_.failure_kind == state.SPECIALTY_STOP
        if stopped and not specialty.practice_person(locked, user):
            raise Refused(SPECIALTY_PRACTICE_ONLY)
        new = start_round(locked, locked.current_revision or round_.revision, Round.RETRY, user)
        if stopped:
            specialty.code_it(locked, round_, new, user)
        return new


def reconcile(encounter, run, user, note):
    """An operator's reconciliation of an UNKNOWN run: who looked, when and what they found. It queues nothing; once it
    is recorded, a Resume or a human retry of the run's round may send again. True when recorded, None when ``run`` is
    not an unreconciled unknown outcome."""
    note = (note or '').strip()
    if len(note) < RECONCILE_NOTE_CHARS:
        raise Refused(f'Write a note of at least {RECONCILE_NOTE_CHARS} characters saying what was found.')
    with transaction.atomic():
        run = Run.objects.select_for_update().get(pk=run.pk, encounter_id=encounter.pk)
        if run.state != Run.UNKNOWN or run.reconciled_at is not None:
            return None
        run.reconciled_by, run.reconciled_at, run.reconciliation_note = user, timezone.now(), note
        run.save(update_fields=['reconciled_by', 'reconciled_at', 'reconciliation_note'])
        # the run's purpose with it, so a date read's reconciliation is listed with the date reads (the bulk upload;
        # REFUTE-16's R16-PAGEMERGE-4) and a coding run's with the coding reviews
        audit.record(encounter.workspace, 'provider.reconciled', encounter=encounter, actor=user, run=str(run.pk),
                     purpose=run.purpose)
    return True


# --- holds (BUILD-SPEC 3.3) ----------------------------------------------------------------------------------------------

def standing_holds():
    """Every InterpreterHold no release names, oldest first: while one stands, nothing is sent."""
    return models.InterpreterHold.objects.filter(release__isnull=True).order_by('created_at', 'pk')


def release_holds(*, user, note):
    """End every standing hold with an InterpreterHoldRelease naming ``user`` and ``note`` (the operator console gates
    who may). Returns the releases recorded; a hold released concurrently is skipped."""
    note = (note or '').strip()
    if not note:
        raise Refused('A release needs a note saying why the hold may end.')
    released = []
    for hold in list(standing_holds()):
        try:
            with transaction.atomic():
                released.append(models.InterpreterHoldRelease.objects.create(hold=hold, released_by=user, note=note))
        except IntegrityError:
            continue
    return released


def _record_hold(run, outcome):
    """The hold an account refusal sets (one per run), recorded with the run's outcome."""
    if not outcome.hold or not run.sent:
        return None
    existing = models.InterpreterHold.objects.filter(run=run).first()
    return existing or models.InterpreterHold.objects.create(
        reason=outcome.hold, http_status=outcome.http_status, vendor_status=outcome.error_type[:40], violations=[],
        run=run)


# --- a refusal of the account (release 4.6, R46-7; the plan's section 5) ----------------------------------------------

class AccountRefusal(NamedTuple):
    """What account_refusal decided: ``reason``, the InterpreterHold reason, or '' (not the account's: today's busy, or
    the document's refusal on a send); ``refusal``, the answer that decided it (the refusal asked about, or the control
    count's); ``control``, the control count's refusal when it decided, else None."""
    reason: str
    refusal: object
    control: object


def account_refusal(coder, refusal, *, encounter, round_, purpose, effort, model=None) -> AccountRefusal:
    """Whether ``refusal`` - the API's refusal of ``purpose``'s token count or send (a client.CountRefusal) - was the
    ACCOUNT's, from its status, type and stable code alone, never the API's prose: client.count_hold_reason's (401,
    402, 403, 404, the account error types, a 429 whose type is not a rate limit's - never one with no type, an edge's
    page: R46-LENS-5 - and the documented spend limits, R46-LENS-4) - or, for a 400 invalid_request_error only,
    which a document's own refusal shares, the coder's free control count of a request with no document in it
    (client.LiveCoder.count_control) refused as well: its own count_hold_reason, or ACCOUNT where it is refused with
    that 400 too. The control's provider.counting row is written before it is asked, as every count's
    (D4), and nothing is asked when that row cannot be written. A control that counts, cannot tell or is refused for
    the moment (a rate limit, an overload, a server error), and a coder with no control count, decide nothing (''):
    a hold stops every practice until an operator acts, so a document's own 400 must never set one. ``round_`` is None
    for a read that has no round (the bulk upload's date reads). The bench patch: the control is asked with the refused
    request's ``model`` (the coder's own, client.MODEL, when None), so a refusal of that model is read as that
    model's."""
    from .fable import client as fable_client  # here, not at the top: the web never loads the SDK (R2-4)
    model = model or fable_client.MODEL
    status = getattr(refusal, 'http_status', None)
    error_type = getattr(refusal, 'error_type', '') or ''
    reason = fable_client.count_hold_reason(status, error_type, getattr(refusal, 'error_code', '') or '')
    if reason:
        return AccountRefusal(reason, refusal, None)
    control_count = getattr(coder, 'count_control', None)
    if status != 400 or error_type != fable_client.INVALID_REQUEST_TYPE or not callable(control_count):
        return AccountRefusal('', refusal, None)
    try:
        audit.record(encounter.workspace, 'provider.counting', encounter=encounter,
                     **({'round': str(round_.pk)} if round_ is not None else {}), purpose=COUNT_CONTROL,
                     request_sha256=fable_client.control_sha256(effort, model))
        # the coder's own model is asked as release 4.6 asked it: a coder of that shape takes the effort alone
        control = control_count(effort) if model == fable_client.MODEL else control_count(effort, model)
    except Exception as exc:  # noqa: BLE001 - logged by class: nothing asked, or no answer read - it cannot tell
        log.warning('the control count after a refused %s request was not made (%s)', purpose, type(exc).__name__)
        return AccountRefusal('', refusal, None)
    if not isinstance(control, fable_client.CountRefusal):
        return AccountRefusal('', refusal, None)
    held = fable_client.count_hold_reason(control.http_status, control.error_type, control.error_code)
    if not held and control.http_status == 400 and control.error_type == fable_client.INVALID_REQUEST_TYPE:
        held = fable_client.ACCOUNT
    return AccountRefusal(held, control, control) if held else AccountRefusal('', refusal, None)


def held_count(coder, request, *, encounter, revision, purpose, round_=None, scope=None, requested_by=None,
               service_date=None, adapter_version=ADAPTER_VERSION) -> bool:
    """Whether a token count of ``request`` that gave no number was refused by the ACCOUNT (the coder's
    refused_count, by account_refusal) - and is then held: one transaction writes a run of its own purpose
    (COUNT_REFUSED: never sent, it counts nothing against a ceiling and is in no purpose tuple) holding the counted
    request, the deciding status and the deciding answer's operator words (``scope`` and the count's purpose with
    them), and the InterpreterHold naming it; provider.count_failed then names the hold, its status and its type.
    False - today's busy - when the coder recorded no refusal (a fake, a timeout, the credentials refused), the
    refusal is not the account's, or the rows could not be written (logged by class)."""
    from .fable import client as fable_client  # here, not at the top: the web never loads the SDK (R2-4)
    refused = getattr(coder, 'refused_count', None)
    if not isinstance(refused, fable_client.CountRefusal):
        return False
    decided = account_refusal(coder, refused, encounter=encounter, round_=round_, purpose=purpose,
                              effort=request.params['output_config']['effort'], model=request.params['model'])
    if not decided.reason:
        return False
    deciding, control = decided.refusal, decided.control
    try:
        with transaction.atomic():
            run = Run.objects.create(
                encounter=encounter, revision=revision, provider=PROVIDER, adapter_version=adapter_version,
                request_sha256=request.sha256, request_body=request.stored, contexts=[], state=Run.NOT_SENT,
                sent=False, http_status=deciding.http_status, authorization_ref=settings.AUTHORIZATION_REF,
                requested_by=requested_by, service_date=service_date, purpose=COUNT_REFUSED,
                endpoint=coder.endpoint, requested_model=request.params['model'],
                scope={**(scope or {}), 'counted_for': purpose, 'failure_kind': HOLD, 'error_type': refused.error_type,
                       'control': ({'http_status': control.http_status, 'error_type': control.error_type}
                                   if control is not None else None)},
                error=deciding.detail, finished_at=timezone.now())
            models.InterpreterHold.objects.create(reason=decided.reason, http_status=deciding.http_status,
                                                  vendor_status=deciding.error_type[:40], violations=[], run=run)
    except Exception as exc:  # noqa: BLE001 - logged by class: today's busy stands
        log.warning('the hold of a %s count the account refused could not be recorded (%s)', purpose,
                    type(exc).__name__)
        return False
    audit.record(encounter.workspace, 'provider.count_failed', encounter=encounter,
                 **({'round': str(round_.pk)} if round_ is not None else {}), purpose=purpose, hold=decided.reason,
                 http_status=deciding.http_status, error_type=deciding.error_type)
    return True


def account_outcome(coder, outcome, *, encounter, round_, purpose, effort, model=None):
    """``outcome`` as the account check reads it (the plan's section 5.3; MC finding 2). The send path reads a send the
    API refused with 400 invalid_request_error as the document's refusal (DOCUMENT), and the account refuses so too
    (D1062: no credit left): when the coder's free control count is refused as well (account_refusal), the outcome is
    a HOLD of its reason instead, so the hold is recorded with the run (_record_hold) and the member is told coding is
    paused, never that the PDF could not be read. Any other outcome, a control that counts or cannot tell, a coder with
    none, or an error here (logged by class): ``outcome`` as it was."""
    from .fable import client as fable_client  # here, not at the top: the web never loads the SDK (R2-4)
    if not (outcome.failure_kind == DOCUMENT and outcome.http_status == 400
            and outcome.error_type == fable_client.INVALID_REQUEST_TYPE):
        return outcome
    try:
        refused = fable_client.CountRefusal(http_status=400, error_type=outcome.error_type, error_code='',
                                            detail=outcome.error)
        decided = account_refusal(coder, refused, encounter=encounter, round_=round_, purpose=purpose, effort=effort,
                                  model=model)
    except Exception as exc:  # noqa: BLE001 - logged by class: the document's refusal stands
        log.warning('the account check of a refused %s send failed (%s)', purpose, type(exc).__name__)
        return outcome
    return dataclasses.replace(outcome, failure_kind=HOLD, hold=decided.reason) if decided.reason else outcome


# --- the answer hold (release 3, the kill switch: FEATURES-SPEC R3-13; D-F-19, D-F-36) ---------------------------------
# An operator's AnswerHold, set and released on the admin host (studio.operator), stands until its release. While one
# stands no answer step starts, no found answer is accepted, no automatic round is queued and a member's "Use" is refused
# (studio.decisions.record_changes); rounds finish as in release 2. It is read from the database at each of those
# moments, so a hold takes effect at once, with no deploy.
#
# The hold's transaction lock closes the gap between a read of "no hold" and the act it allows. Every act that records
# acts on found answers - a member's use, "Not right" or change, and the automatic round's automatic uses - takes the
# lock SHARED in its transaction before it locks the encounter or reads the hold; setting a hold takes it EXCLUSIVE, so it
# waits for every such act in flight to commit and holds new ones until the hold is committed. Every act after that
# reads the hold, and the hold's withdrawal, made once the hold is committed and under the same exclusive lock, sees
# every use recorded before it (studio.operator.set_answer_hold). Acts never wait for each other (the shared mode). The
# order - this lock first, then the encounter's row - is the same everywhere: an act waiting for this lock holds no row
# yet, so the rows a hold's transaction touches (its audit rows name encounters) are never held by an act it waits for,
# and the two cannot deadlock.

ANSWER_HOLD_LOCK_KEY = 0x435054414E53  # 'CPTANS': apart from PROVIDER_LOCK_KEY's slots and maintenance's key


def answer_hold_lock(*, exclusive=False):
    """Take the answer hold's transaction lock (above): shared for an act on found answers, exclusive for setting a hold.
    Released when the transaction ends; outside one it would end with its own statement, so that is refused."""
    if not connection.in_atomic_block:
        raise RuntimeError('The answer hold lock is taken inside a transaction.')
    function = 'pg_advisory_xact_lock' if exclusive else 'pg_advisory_xact_lock_shared'
    with connection.cursor() as cursor:
        cursor.execute(f'SELECT {function}(%s)', [ANSWER_HOLD_LOCK_KEY])


def standing_answer_holds():
    """Every AnswerHold no release names, oldest first."""
    return models.AnswerHold.objects.filter(release__isnull=True).order_by('created_at', 'pk')


def answer_hold_stands() -> bool:
    """Whether an answer hold stands now: one statement, read again at every moment that needs it (above)."""
    return standing_answer_holds().exists()


# A withdrawal and the rounds already made (the lead's decisions A-Q4 of 2026-11-28 and, widening it to the rounds a
# member's own "Use" started, A-Q1 of decisions-4). A round's context names the found answers it is coded with - its
# "found" entries (context_snapshot, phase A2) - and nothing changes them, so a round made before a
# withdrawal still carries the answer withdrawn. Every such round is settled here, whoever started it: an automatic one
# (automatic_from: no person chose to code it), one a member's own "Use" of the answer started, and any other round
# started while the answer was in force, whose context carries it the same way. The withdrawal cancels a QUEUED one with
# its job (cancel_withdrawn_rounds). A
# RUNNING one finishes - a stage is never stopped past a send it may have made - and the holds page names it for a
# person (studio.operator.resting_on_found). A round carrying a withdrawn answer is never resumed (resume) but may be
# retried as a new round (retryable; A-Q3), and no agent ever approves one of its lines, whatever SYNTHETIC_ONLY says:
# studio.decisions.allowed_actions never offers an agent the approval, and record refuses it (decisions-5). Approvals an agent recorded before the withdrawal stand - nothing revokes them - and the
# holds page counts them for a person (studio.operator.standing_agent_approvals; A-Q2). A found answer once withdrawn
# stays withdrawn: a release reinstates none, and only a member's change can follow it, which ends its latest act's
# being "withdrawn" - so the rule reads whether a WITHDRAWN act exists, never only the latest act.

WITHDRAWN_JOB_ERROR = 'Cancelled: a found answer its round carried was withdrawn.'


def _found_ids(idents) -> set:
    """The canonical ids (str) of the UUIDs in ``idents``; anything else names no found answer."""
    out = set()
    for ident in idents:
        try:
            out.add(str(uuid.UUID(ident)))
        except (TypeError, ValueError, AttributeError):
            continue
    return out


def found_named(round_) -> set:
    """The found answers ``round_``'s context was made with: the found_answer ids of its context's "found" entries, in
    canonical form; none for a round made without one, as every release-2 round was."""
    context = round_.context if isinstance(round_.context, dict) else {}
    entries = context.get('found') if isinstance(context.get('found'), list) else []
    return _found_ids(entry.get('found_answer') for entry in entries if isinstance(entry, dict))


def ever_withdrawn(idents) -> set:
    """Of the found answers ``idents`` names, those an operator has withdrawn: a WITHDRAWN act exists (canonical ids).
    One statement; none when nothing is named."""
    keys = _found_ids(idents)
    if not keys:
        return set()
    Action = models.FoundAnswerAction
    return {str(key) for key in Action.objects.filter(found_answer_id__in=sorted(keys), action=Action.WITHDRAWN)
            .values_list('found_answer_id', flat=True)}


def automatic_carries_withdrawn(round_, withdrawn=None) -> bool:
    """Whether ``round_``'s context carries a found answer an operator has withdrawn (found_named, ever_withdrawn),
    whoever started the round: it is never resumed, it may be retried, no agent approves its lines, and the holds page
    names it (above). One rule, one name (the lead's decisions-5): resume, retryable (retry and
    studio.decisions.retry_offered), studio.decisions' approvals (allowed_actions and record), the holds list and the
    customer page (studio.customer.withdrawn_stop) all call it by this name, so a double of it is a double for every
    reader; the name is decisions-3's, from when the rule covered automatic rounds only, and A-Q1's wider scope (any
    round carrying the answer, whoever started it) is the one decisions-5 accepted. ``withdrawn``: the withdrawn ids
    already read for many rounds at once (the holds page, the customer page); read here otherwise. Nothing is read for
    a round whose context names no found answer - no release-2 round's does."""
    named = found_named(round_)
    if not named:
        return False
    return bool(named & (ever_withdrawn(named) if withdrawn is None else withdrawn))


def cancel_withdrawn_rounds(withdrawn) -> dict:
    """The withdrawal's cancellation (above): each QUEUED code job whose round carries a found answer withdrawn now,
    whoever started the round, is cancelled, its round with it. ``withdrawn``: {encounter id: the ids
    (str) of its found answers withdrawn now}. Called inside the withdrawal's transaction, under the hold's exclusive lock
    (studio.operator.withdraw_found_answers). Every one of those encounters' rows is locked first, in id order, and the
    queue is read only then, in a statement of its own (refutation round 1, A-r1-withdraw-1): every member act that
    queues or snapshots a round - start_round, resume, retry, his answers and changes, a Stop - takes its encounter's row
    first, so one in flight has committed before the queue is read (its queued round is seen, and cancelled) and one
    after waits for the withdrawal and reads it (resume and retry see the round carry a withdrawn answer). Without it, a
    Resume that read "not withdrawn" could commit its queued round after the scan, and nothing would cancel it. The
    encounter's row is locked before its job's - the order a member's Stop, start_round and resume take, so neither waits
    for the other in a cycle - and the job is read again under its lock: one the worker claimed meanwhile is running, and
    finishes; one a Stop cancelled is left as it is. The job ends cancelled with WITHDRAWN_JOB_ERROR, its round cancelled
    (_cancel_queued_round), the encounter's state refreshed. {encounter id: the round cancelled}."""
    cancelled = {}
    if not withdrawn:
        return cancelled
    # the encounters' rows first, then the queue in a new statement (READ COMMITTED: it sees every act committed while
    # this waited); the worker's claim takes no encounter row, and an act holding one waits on nothing this holds
    list(models.Encounter.objects.select_for_update().filter(pk__in=list(withdrawn)).order_by('pk')
         .values_list('pk', flat=True))
    queued = (Job.objects.filter(encounter_id__in=list(withdrawn), kind=CODE, state=Job.QUEUED)
              .order_by('encounter_id', 'created_at', 'pk'))
    for job in queued:
        round_ = _job_round(job)
        if round_ is None:
            continue
        if not (found_named(round_) & _found_ids(withdrawn[job.encounter_id])):
            continue
        encounter = models.Encounter.objects.select_for_update().get(pk=job.encounter_id)
        job = Job.objects.select_for_update().get(pk=job.pk)
        if job.state != Job.QUEUED:
            continue
        job.state, job.error, job.finished_at = Job.CANCELLED, WITHDRAWN_JOB_ERROR, timezone.now()
        job.save(update_fields=['state', 'error', 'finished_at'])
        _cancel_queued_round(job)
        state.refresh(encounter)
        cancelled[job.encounter_id] = round_
    return cancelled


# --- spend (BUILD-SPEC 3.2) ----------------------------------------------------------------------------------------------

def ceiling_usd() -> Decimal:
    return Decimal(str(settings.DOCUMENT_CEILING_USD))


def run_cost(run):
    """The priced cost of a coding run from its stored usage, or None when it cannot be priced (the operator's) - at
    its requested model's rates (the bench patch; release 4.7's runs all name claude-fable-5-2)."""
    return pricing.cost_usd(run.usage, run.requested_model or pricing.MODEL) if run.usage else None


def _held_cost(run) -> Decimal:
    """What ``run`` counts against its revision's ceiling: nothing for a run that sent nothing, a replay, or one the API
    refused before answering (an error status, no usage); its priced usage when it answered; otherwise - unknown, still
    in flight, unpriceable - the worst case it was reserved at."""
    if run.state in (Run.NOT_SENT, Run.CANCELLED) or (run.state in (Run.SUCCEEDED, Run.FAILED) and not run.sent):
        return Decimal(0)
    if run.state in (Run.SUCCEEDED, Run.FAILED):
        priced = run_cost(run)
        if priced is not None:
            return priced
        if run.state == Run.FAILED and (run.http_status or 0) >= 400 and not run.usage:
            return Decimal(0)
    try:
        return Decimal(str((run.scope or {})['worst_usd']))
    except (KeyError, InvalidOperation):
        return ceiling_usd()  # nothing says what it could cost: it counts as the whole ceiling


def spent_usd(revision) -> Decimal:
    """Every coding run already on ``revision``, as it counts against the ceiling."""
    return sum((_held_cost(run) for run in Run.objects.filter(revision_id=revision.pk, purpose__in=PURPOSES)),
               Decimal(0))


# --- the coding stage (BUILD-SPEC 3) -------------------------------------------------------------------------------------

def _job_round(job):
    """The round a code job names ('code:<round>' and an optional ':resume:<uuid>')."""
    parts = job.idempotency_key.split(':')
    if len(parts) < 2 or parts[0] != CODE:
        return None
    try:
        return Round.objects.filter(pk=uuid.UUID(parts[1]), encounter_id=job.encounter_id).first()
    except ValueError:
        return None


def _update_round(round_, **fields):
    Round.objects.filter(pk=round_.pk).update(**fields)
    for name, value in fields.items():
        setattr(round_, name, value)


def _fail(round_, kind, *, text=None, document=None, data=None):
    """End ``round_`` failed with ``kind`` and the customer's sentence, and fail the stage. ``data``: what its
    coding.round_failed event adds - a refused Word file's code and counts (DocumentError.recorded, R2-31), never
    text."""
    text = text or failure_text(kind, document)
    _update_round(round_, state=Round.FAILED, failure_kind=kind, error=text, finished_at=timezone.now())
    audit.record(round_.encounter.workspace, 'coding.round_failed', encounter=round_.encounter,
                 round=str(round_.pk), failure_kind=kind, **(data or {}))
    raise StageFailure(text)


def _stop_requested(job, encounter):
    """Whether a member's Stop was recorded for ``job`` or its encounter, read again from the database."""
    job.refresh_from_db(fields=['stop_requested_at'])
    return bool(job.stop_requested_at) or is_stopped(encounter.pk)


def _live_gate(job, coder, revision, round_):
    """A live send needs a synthetic-attested document, the recorded authority and an owner or reviewer's request
    (unchanged from the earlier pipeline)."""
    from .fable import client as fable_client  # here, not at the top: the web never loads the SDK (R2-4)

    if coder.mode != fable_client.LIVE:
        return
    if not settings.SYNTHETIC_ONLY or revision.synthetic_attested_at is None:
        _fail(round_, UNAVAILABLE, text='Coding needs a document attested as synthetic.')
    if not settings.AUTHORIZATION_REF:
        _fail(round_, UNAVAILABLE, text='Coding is not authorized on this installation.')
    membership = models.Membership.objects.filter(user=job.requested_by, workspace_id=job.encounter.workspace_id,
                                                  active=True).first()
    if membership is None or not membership.can_review:
        _fail(round_, UNAVAILABLE, text='Only an owner or reviewer of this workspace can start coding.')


def stage_code(job):
    """Code one round (BUILD-SPEC 3): (1) refuse when stopped; the round runs. (2) Prepare the document. (3) Before each
    send, the spend check and a provider slot. (4) The READER, unless this round already has a succeeded reader run.
    (5) Parse; an unreadable answer fails the round. (6) The CHECKER, by the same rules. (7) Combine and write the
    round - release 3: done, or, when the answer step runs, running and then done with its found answers
    (_answer_step), which never fails the round (AnswerStepUnsettled leaves it to the stale sweep). (8) run_job
    refreshes the encounter state."""
    round_ = _job_round(job)
    if round_ is None:
        raise StageFailure('This job names no coding round.')
    if round_.state in (Round.DONE, Round.FAILED):
        return {'skipped': f'the round is already {round_.state}', 'round': str(round_.pk)}
    try:
        return _code(job, round_)
    except Requeue:
        _update_round(round_, state=Round.QUEUED)
        raise
    except StageCancelled:
        _update_round(round_, state=Round.CANCELLED, finished_at=timezone.now())
        raise
    except StageFailure:
        raise
    except AnswerStepUnsettled:
        # release 3 (D-X-60): the round's coding is finished and written, and even the answer step's guard could not
        # write it done (a lost connection): the stale sweep settles it - cancelled, resumable at no cost - never this
        raise
    except Exception:
        log.exception('the coding stage failed unexpectedly for round %s', round_.pk)
        # a send of the round may have ended before the error: the round fails as that send would have failed it
        _fail(round_, abandoned_outcome(round_) or FAILED)


def _code(job, round_):
    from .fable import client as fable_client  # here, not at the top: the web never loads the SDK (R2-4)

    encounter = job.encounter
    if _stop_requested(job, encounter):
        raise StageCancelled(STOPPED_MESSAGE)
    _update_round(round_, state=Round.RUNNING, started_at=round_.started_at or timezone.now(), error='',
                  failure_kind='', finished_at=None)
    if standing_holds().exists():
        _fail(round_, HOLD)
    coder = fable_client.coder()
    if coder is None:
        _fail(round_, UNAVAILABLE)
    _live_gate(job, coder, round_.revision, round_)
    # every file read for this document lies in its own practice's folder (storage.read_own_original): a row naming
    # another practice's file fails the round 'storage', as an unreadable original does, before anything is counted or sent
    own = functools.partial(read_own_original, encounter.workspace_id)
    try:
        document = fable_document.prepare(round_.revision, converter=_stored_conversion(round_), reader=own)
    except fable_document.DocumentError as exc:
        # a refused Word file's code is one fixed word, which the installer's kept log keeps (R2-31)
        log.info('round %s: the document was not sent (%s)', round_.pk, exc.code or exc.detail or exc.failure_kind)
        _fail(round_, exc.failure_kind, text=exc.text, data=exc.recorded())
    _keep_view(round_, document, encounter)
    _page_check(round_, document)  # release 4.5: the pages' facts, before the specialty check and the coder
    # the codes of 2027: what both reads are told of the round's code year, known before anything is counted or sent - a
    # sheet that is not the pinned file ends the round here, or below, where the specialty check read the round's date,
    # after the check's two reads, which a Retry uses again
    kept_reader = _reused(round_, READER)
    sheet, year = _code_year(round_, kept_reader)
    from . import specialty  # here: studio.specialty imports this module
    specialty.gate(job, round_, document, coder)  # D572: the specialty check, before the coder's first request
    sheet, year = _code_year(round_, kept_reader)  # once more: the check may have read the date nobody typed
    context = round_.context or {}
    icd10 = round_icd10(round_)  # release 3 (D-X-54): the round's own mode, never the live setting; None: release 2's
    # ruling R1 (the anesthesia build's S2): the round's own anesthesia mark, never the live workspace; its two texts in
    # place of the DX pair, both from the round's modes (_pair)
    anesthesia = round_anesthesia(round_)
    reader_system, checker_system = _pair(icd10, anesthesia, year)
    # the lead's D-X-123: with ICD-10 on, both reads are told the codes the release in force added - read from the lists
    # and the round's date alone on the pass that sends the reader; never read with ICD-10 off, whose requests stay
    # release 2's. A later pass that reuses this round's paid reader (a Resume, a requeue) tells its checker the block
    # that reader was told, taken from the reader's own stored request, never the lists read again: a release installed
    # between two passes never gives the checker another release in force than its reader (lane DX repair, request-0;
    # R3-6, D-X-54)
    if kept_reader is not None:
        _same_mode(kept_reader, reader_system, anesthesia)  # D-X-54: never a reader of one mode beside another's checker
    if not icd10:
        release = ''
    elif kept_reader is not None:
        release = _told_release(kept_reader, context)
    else:
        release = _icd10_release(_lists_date(round_))
    reader_request = fable_client.build_request(
        system=reader_system, document=document,
        instruction=prompts.reader_instruction_dx(context, release) if icd10 else prompts.reader_instruction(context),
        effort=settings.READER_EFFORT, model=round_model(round_, 'MODEL_READER'), reference=sheet)
    # the switch to Claude Opus 5.6 (D1259): a round's reader and checker are one model's. A later pass that reuses a
    # paid reader sent to another model than this pass would send it to - an install between the two passes moved it -
    # sends its checker to that reader's model, so no install pairs a reader of one with a checker of another
    checker_model = round_model(round_, 'MODEL_CHECKER')
    if (kept_reader is not None and kept_reader.requested_model != reader_request.params['model']
            and kept_reader.requested_model in settings.CODER_MODELS):
        checker_model = kept_reader.requested_model
    reader_run = kept_reader or _send(job, round_, READER, reader_request, coder)
    _update_round(round_, reader_run=reader_run)
    reader_message = _settled(round_, reader_run, document)
    try:
        reader = fable_result.read_reader(reader_message)
    except fable_result.Unreadable as exc:
        log.info('round %s: the reader answer was not readable (%s)', round_.pk, exc)
        _fail(round_, UNREADABLE)
    _update_round(round_, reader_result=reader)
    first = _first_lookup(round_, reader) if icd10 else None  # release 3 (R3-8, D-X-53): before the checker is asked
    # release 4.1 (REPAIR-2, BLK-R2-1): a pass that reuses the round's paid checker sends it nothing, so it builds
    # nothing for it - no block is read, kept or refused: the fail-closed rules (KeptTablesChanged,
    # cms_facts.KeptSourcesChanged) guard what a checker is sent, and a Resume that sends nothing keeps its paid answers
    checker_run = _reused(round_, CHECKER)
    if checker_run is None:
        if icd10:  # release 3 (R3-6): the DX checker - or the anesthesia one (R1) -, its facts only with 'checker' (D-F-4)
            facts = _checker_facts(reader, first) if icd10 == ICD10_CHECKER else ''
            # ruling R1: an anesthesia round's listing carries each reader line's block (the plan's section 5)
            checker_instruction = prompts.checker_instruction_dx(
                context, fable_result.listing(reader, diagnoses=True, anesthesia=bool(anesthesia)),
                _with_official(_with_hcpcs_codes(_with_cms_facts(facts, round_, reader), round_, reader), round_,
                               reader, icd10, first), release)
        else:
            checker_instruction = prompts.checker_instruction(context, fable_result.listing(reader))
        checker_request = fable_client.build_request(system=checker_system, document=document,
                                                     instruction=checker_instruction, effort=settings.CHECKER_EFFORT,
                                                     model=checker_model, reference=sheet)
        checker_run = _send(job, round_, CHECKER, checker_request, coder)
    _update_round(round_, checker_run=checker_run)
    checker_message = _settled(round_, checker_run, document)
    try:
        checker = fable_result.read_checker(checker_message)
    except fable_result.Unreadable as exc:
        log.info('round %s: the checker answer was not readable (%s)', round_.pk, exc)
        _fail(round_, UNREADABLE)
    # release 3 (D-X-83, as the lead's D-X-134 refines it): a round whose diagnosis sections cannot be read exactly
    # sends every D and E line to a person but a D line the reader itself ruled not_supported, which stays so when the
    # reader's own reply read exactly and is otherwise what an exact read makes it (fable_result.combine; refutation
    # clinical-0: so combine is told whose reply could be read). S2's eighth repair (the lead's D1096, the rulings'
    # Clarification 7): in an anesthesia round a final answer that lacks a key its form requires in the diagnosis part
    # leaves the round's diagnoses unread exactly as unread sections do (form_reads) - for the corrections and the
    # citations below as for the combination, which reads the same gaps itself. S2's tenth repair (R10-1; the lead's
    # D1105, the rulings' Clarification 9): in an anesthesia round the sections are read past the gaps - a marker naming
    # a line a named gap took away is the gap's, never an unplaced marker - and the combination, the corrections and the
    # citations all take that one reading (fable_result.round_reads; gap_lines for the citations); every other round's
    # reading is as before
    sections_read, reader_read = (fable_result.round_reads(reader_message, checker_message, reader, checker,
                                                           anesthesia=bool(anesthesia)) if icd10 else (True, True))
    # S2's third clinical re-attack (R3-CLIN-4; the lead's D1057): an anesthesia round's never-asked hold applies only
    # in a round made before the office answered anything - its own context's answers, never the live encounter's. S2's
    # fifth repair, R5BI-1: read for every round, so a stored context that is not an object is read as {}, as
    # prompts.practice_context reads it - such a round is coded as main codes it, never failed here
    answered = bool((context if isinstance(context, dict) else {}).get('answers'))
    # the anesthesia build's S5, item 1 (the plan's section 6): an anesthesia round's blocks are checked against the
    # round's own date of service - the date a member corrected, else the document's first (_lists_date, as its
    # page reads it) -, read by combine only with ``anesthesia``, so every other round is combined as before. S8's
    # repair (L1-CLIN-1, L4-2; the lead's D1176, the rulings' Clarification 11): an answered anesthesia round is given
    # its previous round as read from the database (_prior_round), so its floor releases only what the office's answers
    # answer; every other round reads nothing more, and is combined as before
    combined = fable_result.combine(reader, checker, diagnoses=bool(icd10), sections_read=sections_read,
                                    reader_read=reader_read, anesthesia=bool(anesthesia), answered=answered,
                                    service_date=_lists_date(round_),
                                    prior=_prior_round(round_) if anesthesia and answered else None)
    # release 3 (R3-8): the second lookup; release 3.2 (D-R32-5): the official list read on the D lines
    found = _diagnosis_fields(round_, first, combined, checker, sections_read,
                              fable_result.asked_about(reader, checker)) if icd10 else {}
    # the anesthesia build's S2 (the lead's D1096, D1105): an anesthesia round's citations read past its named gaps,
    # as its combination does (form_read, gap_lines); every other round's are main's, read as before - and the quote
    # check below reads these very citations, the ones the done write stores
    citations = fable_result.citations(reader_message, checker_message, diagnoses=bool(icd10),
                                       form_read=not anesthesia or sections_read,
                                       taken=fable_result.gap_lines(reader, checker) if anesthesia else None)
    # release 4.7 (R47-1 to R47-4): the quote check - one second reading of the quotes that come from pages with
    # no text layer - after the combination and the official list's holds and before the answer step's rules and both
    # done writes: it may only move a ready line to needs_review, and nothing it meets ends the round (studio.quotecheck;
    # with the switch off it returns the very rows it was given, so the done write is release 4.6's). The answer step is
    # told the round as the combination and the official list's holds left it - each line's status before the check
    # (release 4.7's repair; the refutation's R47-ID-1 and R47-ID-2) - so what the finder and the answer checker are
    # sent is byte for byte the same with the check off or on, and a Resume reuses their paid reads exactly as before,
    # whatever the check read on either pass; the check's holds reach the rows written below (the page, the doctor) and
    # nothing the step sends (quotecheck.step never changes the rows it is given in place)
    coded, coded_found = combined, found
    from . import quotecheck  # here: studio.quotecheck imports this module
    combined, found = quotecheck.step(job, round_, document, coder, combined, found, citations)
    written = dict(checker_result=checker, codes=combined['codes'], questions=combined['questions'],
                   problems=combined['problems'], citations=citations, **found)
    round_done = {'codes': len(combined['codes']), 'questions': len(combined['questions']),
                  **({'diagnoses': len(found['diagnoses'])} if icd10 else {})}  # coding.round_done's counts
    done = {'round': str(round_.pk), 'reader_run': str(reader_run.pk), 'checker_run': str(checker_run.pk),
            'codes': len(combined['codes'])}
    done = {**done, 'diagnoses': len(found['diagnoses'])} if icd10 else done
    # release 3 (R3-11; D-X-60): the answer step's rules, read before any write - a round that skips the step is
    # written once, done, exactly as release 2 writes it; rules that cannot be read skip it too (fail closed: no search)
    try:
        plan = _answer_plan(job, round_, coded['questions'],
                            list(coded['codes']) + list(coded_found.get('diagnoses') or []))
    except Exception as exc:  # noqa: BLE001 - logged; the step is skipped, never the round failed for it
        log.error('the answer step\'s rules could not be read for round %s (%s); it is not searched', round_.pk,
                  type(exc).__name__)
        plan = None
    if plan is None:
        _update_round(round_, **written, state=Round.DONE, error='', failure_kind='', finished_at=timezone.now())
        audit.record(encounter.workspace, 'coding.round_done', encounter=encounter, round=str(round_.pk), **round_done)
        return done
    # a round that runs it is written running with its codes, questions and diagnoses ("Looking for answers in the
    # document"), then done in one transaction with its found answers (_answer_step)
    _update_round(round_, **written)
    return {**done, **_answer_step(job, round_, document, coder, plan, round_done)}


# --- release 3: the answer step, the document search inside the code job (FEATURES-SPEC R3-11 and R3-12; D-F-9 to ----
# D-F-22, D-F-34, D-F-36, D-F-44, D-F-49; rulings D-X-57, D-X-58, D-X-60, D-X-61, D-X-62) ---------------------------------
# After the combination and before the doctor is asked, the finder reads the round's own document for the answers to
# the round's own questions, and the answer checker reads each proposal against it (studio.fable.answers: the requests,
# the strict reading of both replies, V0 and the agree rule, the rows). The step lives inside the code job (D-F-9),
# never as a job of its own, and it never fails, cancels or queues its round again: whatever ends it - a hold, the
# ceiling, a failed count, no free provider slot, a Stop, the worker stopping, an unknown, failed or too-long answer,
# an unreadable or malformed reply, an exception - the round is written done with its codes and questions, the reason
# kept in its answer_result and in its answers.searched audit row. Every send it makes is a send of _send's discipline
# (the Stop, the holds, the free count audited first, the ceiling, a slot, the run reserved before any network I/O),
# with _answer_refused for its refusals; a paid answer read is never sent again (D-X-58). What the step logs of an error
# is the round's id and the exception's class, never its message or traceback: a database error's message can quote the
# row it refused, a passage of the document among its values (ids and counts only).

AUTO_ANSWER_SEARCHES = ('show', 'auto')  # AUTO_ANSWER's modes that run the step (rule 1); 'off' runs none
AUTO_ANSWER_AUTOMATIC = 'auto'  # the mode in which a fully answered round starts the automatic round (policy P1)
# Why the step ended early - answer_result's 'skipped' and answers.searched's 'reason' - when it is none of the kinds a
# refusal or a run gives (studio.fable's hold, ceiling, busy, unknown, failed, too_long, declined, unavailable,
# unreadable) nor studio.fable.answers.MALFORMED: fixed words, never text of the document or of a reply
STEP_STOPPED = 'stopped'  # a member's Stop, seen before an answer send
STEP_STOPPING = 'stopping'  # the worker was asked to stop (D-X-57)
STEP_CHANGED = 'changed'  # a succeeded answer run kept from an earlier pass was made for another request than this one
STEP_ERROR = 'error'  # an exception inside the step (logged)


class AnswerSkipped(Exception):
    """The document search ends early for ``kind`` (a fixed word): a refusal inside an answer send (_send's and
    _worst_case's ``refused``: a hold, the ceiling, a failed count, an outcome that could not be recorded), the worker
    stopping, or a kept run made for another request. The round is written done with its questions, never failed."""

    def __init__(self, kind: str):
        super().__init__(kind)
        self.kind = kind


class AnswerStepUnsettled(Exception):
    """Even the answer step's guard could not write its round done (a lost connection, say): the round is left running
    for the stale sweep - cancelled, and resumable at no cost, its paid reads reused - and stage_code never fails it
    (D-X-60)."""


def _answer_refused(round_, kind, **_unused):
    """The answer step's ``refused`` (R3-11; D-F-49, D-X-60): in place of _fail - never around it - a refusal inside an
    answer send ends the step, never the round."""
    raise AnswerSkipped(kind)


class AnswerPlan(NamedTuple):
    """A round that runs the step (_answer_plan): ``mode`` AUTO_ANSWER in force ('show' or 'auto'); ``questions`` the
    askable questions (studio.fable.answers.askable), in order; ``rows`` the round's lines the questions may name (its
    codes, and its diagnoses with ICD-10 on); ``finder_run`` and ``checker_run`` a succeeded run of each answer purpose
    an earlier pass of the round made, reused (D-X-58), None for one never made."""
    mode: str
    questions: list
    rows: list
    finder_run: Optional[object]
    checker_run: Optional[object]


def _answer_plan(job, round_, questions, rows) -> Optional[AnswerPlan]:
    """R3-11's rules, read in their order before anything of the step is written (D-X-60); None as soon as one fails -
    the step is skipped, and the round is written once, done, exactly as release 2 writes it:
      1. AUTO_ANSWER is 'show' or 'auto' in the encounter's workspace (studio.features.for_workspace, read live: D-X-54);
      2. no answer hold stands (read again before the acceptance and before an automatic round, D-F-36);
      3. a member started the round (automatic_from is null): an automatic round never searches - no chain;
      4. no member has spoken on the round's revision (_practice_spoke): once the practice has, its later questions go
         to the doctor, and a question worded again after his answer is never answered against it (D-F-34);
      5. askable questions exist (studio.fable.answers.askable: not CPT Studio's own, and none whose text equals a
         question the practice answered on this encounter, one with a found answer in force there, one this
         revision's search already read, or one whose found answer an operator withdrew there - _searched_again:
         a question asked again goes to the doctor, never to a second search);
      6. no answer run of the round exists that did not succeed - a Resume never sends one again (D-X-58) - and a
         succeeded one is reused, per purpose;
      7. the worker is not stopping (worker_stopping; read again before each answer send, D-X-57)."""
    workspace = models.Workspace.objects.select_related('category').get(pk=job.encounter.workspace_id)
    _icd10, mode = features.for_workspace(workspace)
    if mode not in AUTO_ANSWER_SEARCHES:
        return None
    if answer_hold_stands():
        return None
    if round_.automatic_from_id is not None:
        return None
    if _practice_spoke(round_):
        return None
    answered = list(models.CodingAnswer.objects.filter(encounter_id=round_.encounter_id)
                    .values_list('question', flat=True))
    in_force = [row.question for row in found_answers_in_force(round_.encounter_id)]
    askable = fable_answers.askable(questions, answered=answered, in_force=[*in_force, *_searched_again(round_)])
    if not askable:
        return None
    runs = answer_runs(round_)
    if any(run.state != Run.SUCCEEDED for run in runs):
        return None
    if worker_stopping():
        return None
    kept = {purpose: next((run for run in runs if run.purpose == purpose), None) for purpose in ANSWER_PURPOSES}
    return AnswerPlan(mode, askable, list(rows), kept[ANSWER_FINDER], kept[ANSWER_CHECKER])


def _searched_again(round_) -> list:
    """Rule 5's other questions taken (lane A2's refutation round 1: money-0, guess-2): the question of every found
    answer of another round of ``round_``'s revision - its search already read this document for it, accepted or not
    (FoundAnswer rows exist only for a finder reply read exactly) - and of every found answer of the encounter an
    operator withdrew, whatever came after (R3-13: a withdrawn answer leaves every later context and a release never
    reinstates it; a search would only find it again under another id). Asked again, each goes to the doctor, never to
    a second search. A new revision is searched again for a question none of these takes (D4's addendum). One
    statement."""
    Action = models.FoundAnswerAction
    return list(models.FoundAnswer.objects.filter(
        (Q(round__revision_id=round_.revision_id) & ~Q(round_id=round_.pk))
        | Q(round__encounter_id=round_.encounter_id, actions__action=Action.WITHDRAWN))
        .order_by().values_list('question', flat=True))


def answer_runs(round_) -> list:
    """Every answer run of ``round_`` (the finder's and the answer checker's: ANSWER_PURPOSES), oldest first - one
    statement, on studio_run_round3 (tests/test_models.py reads its plan)."""
    return list(Run.objects.filter(purpose__in=ANSWER_PURPOSES, scope__round=str(round_.pk)).order_by('created_at', 'pk'))


def _practice_spoke(round_) -> bool:
    """Rule 4 (R3-11; D-F-34; AHIMA 2026 IX, XI.II): whether a member has spoken on ``round_``'s revision - typed an
    answer (a CodingAnswer: his chosen passage and his change of a found answer are typed answers too), or rejected or
    changed a found answer - on a round of that revision, or at any time since that revision was made. The second clause
    fails closed: an act on an earlier revision's found answer made while this revision is the document's (a "Not
    right" on an answer still in force) is spoken on this revision too, so a question just refused is never searched
    again in the same document. Two statements at most."""
    since = models.SourceRevision.objects.filter(pk=round_.revision_id).values_list('created_at', flat=True).first()
    here = Q(round__revision_id=round_.revision_id) | Q(answered_at__gte=since)
    if models.CodingAnswer.objects.filter(encounter_id=round_.encounter_id).filter(here).exists():
        return True
    Action = models.FoundAnswerAction
    return Action.objects.filter(found_answer__round__encounter_id=round_.encounter_id,
                                 action__in=(Action.REJECTED, Action.CHANGED)).filter(
        Q(found_answer__round__revision_id=round_.revision_id) | Q(created_at__gte=since)).exists()


class _Search:
    """What the step's sends gave (_search), for the write that ends the step (_end_search)."""
    __slots__ = ('finder', 'checker', 'skipped')

    def __init__(self):
        self.finder = None  # the finder's reply as read (studio.fable.answers.Reply), None when none was read
        self.checker = None  # the answer checker's, likewise
        self.skipped = ''  # why the step ended early; '' when it ran to the end


def _answer_step(job, round_, document, coder, plan, round_done) -> dict:
    """The document search of ``round_``, written running with its codes, questions and diagnoses (R3-11): the sends
    (_search), then the write that ends the step (_end_search). Whatever ends the sends - a refusal (AnswerSkipped), a
    Stop (StageCancelled, which would otherwise cancel the round), no free slot (Requeue, which would otherwise queue a
    round whose coding is finished until its deadline cancels it: D-F-49), an exception - only ends the search; the
    round is written done. If that write fails, the guard writes the round done with its questions and no row; if the
    guard's write fails too, AnswerStepUnsettled leaves the round to the stale sweep (D-X-60). The job's result for the
    step: {'answers': {...}}."""
    search = _Search()
    try:
        _search(job, round_, document, coder, plan, search)
    except AnswerSkipped as exc:
        search.skipped = exc.kind
    except StageCancelled:
        search.skipped = STEP_STOPPED
    except Requeue:
        search.skipped = BUSY
    except Exception as exc:  # noqa: BLE001 - logged; the step never fails its round (D-X-60)
        log.error('the answer step failed unexpectedly for round %s (%s)', round_.pk, type(exc).__name__)
        search.skipped = STEP_ERROR
    try:
        return _end_search(job, round_, document, plan, search, round_done)
    except Exception as exc:  # noqa: BLE001 - logged; the guard below writes the round done with its questions
        log.error('the answer step could not record the search of round %s (%s)', round_.pk, type(exc).__name__)
    try:
        return _end_search(job, round_, document, plan, search, round_done, guard=True)
    except Exception as exc:  # noqa: BLE001 - logged; the stale sweep settles the round (D-X-60)
        log.error('the answer step could not write round %s done (%s)', round_.pk, type(exc).__name__)
        # from None (lane A2's refutation round 1, falsegreen-5): run_job logs this exception's traceback, which would
        # carry the guard's error and its message - a database error's can quote the row it refused - as its cause
        raise AnswerStepUnsettled(str(round_.pk)) from None


def _search(job, round_, document, coder, plan, search):
    """The step's sends (R3-10, R3-11): the finder, then - only when a proposal passed V0's structural part - the
    answer checker. Each is a succeeded run of the round kept from an earlier pass when there is one (D-X-58: reused
    only for the very request this pass builds, its sha256 equal - else nothing is read from it and nothing is sent,
    STEP_CHANGED), else sent through _send with _answer_refused, the worker's stopping flag read again just before it
    (D-X-57). Each run's outcome is read here, never through _settled, which would fail the round: a run that did not
    succeed, or whose stored answer cannot be read, ends the search with its kind; so do an unreadable and a malformed
    finder reply, which give no row (D-X-61, D-X-83), and no checker is sent for them."""
    context = round_.context if isinstance(round_.context, dict) else {}
    effort = settings.ANSWER_EFFORT
    request = fable_answers.finder_request(document=document, questions=plan.questions, rows=plan.rows,
                                           context=context, effort=effort, model=settings.MODEL_ANSWER)
    run = _answer_run(job, round_, ANSWER_FINDER, request, coder, plan.finder_run)
    message = _answer_message(run, search)
    if message is None:
        return
    search.finder = fable_answers.read_finder(message, plan.questions)
    if search.finder.entries is None:
        search.skipped = UNREADABLE
        return
    if search.finder.malformed:
        search.skipped = fable_answers.MALFORMED
        return
    proposed = fable_answers.proposals(fable_answers.structural(plan.questions, search.finder, document))
    if not proposed:
        return
    request = fable_answers.checker_request(document=document, proposed=proposed, questions=plan.questions,
                                            rows=plan.rows, context=context, effort=effort,
                                            model=settings.MODEL_ANSWER)
    run = _answer_run(job, round_, ANSWER_CHECKER, request, coder, plan.checker_run)
    message = _answer_message(run, search)
    if message is None:
        return
    search.checker = fable_answers.read_checker(message, proposed)


def _answer_run(job, round_, purpose, request, coder, kept):
    """The run of one answer send: ``kept`` - a succeeded run of the purpose an earlier pass made - when it was made for
    this very request (AnswerSkipped STEP_CHANGED otherwise: a paid read is never sent again, and never read against
    another request), else a new send, unless the worker was asked to stop (AnswerSkipped STEP_STOPPING; D-X-57)."""
    if kept is not None:
        if kept.request_sha256 != request.sha256:
            raise AnswerSkipped(STEP_CHANGED)
        return kept
    if worker_stopping():
        raise AnswerSkipped(STEP_STOPPING)
    return _send(job, round_, purpose, request, coder, refused=_answer_refused)


def _answer_message(run, search) -> Optional[dict]:
    """The final message of a succeeded answer run, read here - never through _settled (R3-11) -; None, with the
    search's reason set to the run's own kind, for any other outcome or a stored answer that cannot be read."""
    if run.state != Run.SUCCEEDED:
        search.skipped = (run.scope or {}).get('failure_kind') or {
            Run.UNKNOWN: UNKNOWN, Run.NOT_SENT: UNAVAILABLE, Run.CANCELLED: STEP_STOPPED}.get(run.state, FAILED)
        return None
    try:
        return stored_message(run)
    except ValueError:
        search.skipped = UNREADABLE
        return None


def _end_search(job, round_, document, plan, search, round_done, *, guard=False) -> dict:
    """The write that ends the step (R3-11, R3-13; D-X-58, D-X-61), in one transaction: the answer hold's lock (shared)
    and then the encounter's row - the order studio.jobs' answer hold gives every act on found answers -, the round's
    row, and nothing at all when the round is no longer running (it was settled meanwhile: no write over another's);
    the hold read again right before the acceptance (D-F-36: a hold set while the checker was sending leaves nothing
    accepted); one FoundAnswer row per askable question, accepted or not (studio.fable.answers.found_rows: none when no
    finder reply was read, for an unreadable one and for a malformed reply of either); the round's answer_result
    (studio.fable.answers.result_record); the round done; answers.searched - ids and counts only: the askable questions
    the search reached its result for (_reached: each whose row reached an outcome and, when proposed, a verdict; 0 for
    a search that reached none, so the member's activity never claims a result the search did not reach), the found
    answers accepted, the rows written, the reason ('' when the search ran to its end) -; coding.round_done as release
    2 writes it; and with
    AUTO_ANSWER=auto, when policy P1 holds (automatic_due), the automatic round (_queue_automatic_round). ``guard``: the
    write after that one failed (D-X-60) - no row, the round done with its questions, the reason STEP_ERROR, no
    automatic round."""
    _fresh_connection()
    encounter = job.encounter
    with transaction.atomic():
        answer_hold_lock()
        locked = _locked(encounter)
        current = Round.objects.select_for_update().filter(pk=round_.pk).values_list('state', flat=True).first()
        if current != Round.RUNNING:
            log.warning('round %s was settled (%s) while its answer step ran; nothing of the step is written',
                        round_.pk, current)
            return {'answers': {'skipped': 'settled', 'rows': 0}}
        if guard:
            rows, record = [], fable_answers.result_record(skipped=STEP_ERROR)
        else:
            held = answer_hold_stands()
            rows = [] if search.finder is None else fable_answers.found_rows(
                plan.questions, search.finder, search.checker, document=document, held=held)
            record = fable_answers.result_record(finder=search.finder, checker=search.checker, rows=rows,
                                                 skipped=search.skipped)
            rows = rows if record['rows'] else []
        for row in rows:
            models.FoundAnswer.objects.create(round_id=round_.pk, **row)
        accepted = sum(1 for row in rows if row['accepted'] is True)
        asked = 0 if guard else _reached(search, rows)
        _update_round(round_, answer_result=record, state=Round.DONE, error='', failure_kind='',
                      finished_at=timezone.now())
        audit.record(encounter.workspace, 'answers.searched', encounter=encounter, round=str(round_.pk),
                     number=round_.number, questions=asked, accepted=accepted, rows=len(rows),
                     reason=record['skipped'])
        audit.record(encounter.workspace, 'coding.round_done', encounter=encounter, round=str(round_.pk), **round_done)
        automatic = None
        if not guard and plan.mode == AUTO_ANSWER_AUTOMATIC and automatic_due(round_, rows):
            try:
                with transaction.atomic():  # a savepoint: a failure starts no automatic round and keeps the rows
                    automatic = _queue_automatic_round(job, round_, locked)
            except Exception as exc:  # noqa: BLE001 - logged; the member's next act starts the next round
                log.error('the automatic round after round %s could not be queued (%s); none was', round_.pk,
                          type(exc).__name__)
                automatic = None
    return {'answers': {'questions': asked, 'accepted': accepted, 'rows': len(rows), 'skipped': record['skipped'],
                        'automatic_round': str(automatic.pk) if automatic is not None else None}}


def _reached(search, rows) -> int:
    """How many askable questions the search reached its result for (lane A2's refutation round 1: compliance-0,
    guess-4, stop-1; repair round 2: a reply read exactly is judged per question, never as a whole) - what
    answers.searched's questions says, and so what the member's activity says (studio.customer: "found answers to n of
    m questions", or "looked for the answers in the document and found none"). 0 unless the finder's reply was read
    exactly (its entries read, nothing malformed), when it proposed an answer the answer checker's reply too, the search
    was not ended early and no proposal was held back by an answer hold at the acceptance - a send never made, refused,
    unanswered, of unknown outcome, cut short, declined, unreadable or malformed, a check never made or never read, a
    hold reached no result about the document. Then the rows that reached an outcome and, when put to the answer
    checker, a verdict (_reached_row); a question the finder gave no outcome, or two, and a proposal the checker gave no
    verdict, or two, reached none, so no sentence may claim one. One rule, read from what the step itself read, never
    from how far a send got."""
    finder, checker = search.finder, search.checker
    if search.skipped or finder is None or finder.entries is None or finder.malformed:
        return 0
    if checker is not None and (checker.entries is None or checker.malformed):
        return 0
    if any(isinstance(row, dict) and row.get('reason') == fable_answers.HOLD for row in rows):
        return 0
    return sum(1 for row in rows if _reached_row(row))


def _reached_row(row) -> bool:
    """Whether a row (studio.fable.answers.found_rows) reached its question's result (lane A2's repair round 2), read from
    the fields the row stores, never from how many entries there were: its outcome is one of OUTCOMES - a row stores
    the finder's outcome only from its one entry for the question, and only when it is one of them (so MISSING,
    ANSWERED_TWICE and a word that is none of them store none) -, and a proposal V0's structure let through to the
    answer checker (its reason none of STRUCTURAL_REASONS) stores a verdict that is one of VERDICTS - only from the
    checker's one verdict for it, so NO_VERDICT, VERDICT_TWICE, a check never made or never read and a word that is none
    of them store none. Fail closed: what stores neither reached nothing."""
    if not isinstance(row, dict) or row.get('outcome') not in fable_answers.OUTCOMES:
        return False
    return row.get('reason') in fable_answers.STRUCTURAL_REASONS or row.get('verdict') in fable_answers.VERDICTS


def automatic_due(round_, rows) -> bool:
    """Policy P1's condition (R3-12; D-F-34, D-X-62): at least one found answer accepted, and every question of the round
    - of every source, CPT Studio's own included (studio.decisions.round_questions: each whose text is not blank) - has
    an accepted one among ``rows`` (the search's rows). Never vacuous: a round with no question, or a search that wrote
    no accepted row (an unreadable or malformed reply, a hold), starts nothing; and one question that was not searched
    (CPT Studio's own, or one already answered) goes to the doctor beside the found answers."""
    from . import decisions  # here: studio.decisions imports this module

    accepted = {row['question_key'] for row in rows if isinstance(row, dict) and row.get('accepted') is True}
    asked = [question.get('id') for _, question in decisions.round_questions(round_)]
    return bool(accepted) and bool(asked) and all(ident in accepted for ident in asked)


def _queue_automatic_round(job, round_, locked):
    """Policy P1 (R3-12; D-F-34, D-F-44, D-X-62): round N+1 of ``round_``'s revision - trigger answers, automatic_from
    round N - and its code job, made inside the transaction that writes round N done, after the answer hold's shared
    lock and the encounter's row (``locked``). It makes start_round's checks but "busy" (its own job is the one running)
    and never lifts a Stop: it starts nothing when the encounter is stopped (its Stop, or this job's), the practice
    closed, the document destroyed, another round made meanwhile, an answer hold standing (read again, D-F-36), or when
    what the revision has spent plus twice one send's worst case - the reader's, from its counted input - passes the
    ceiling (_automatic_over_ceiling). Then, in this order (D-X-62): one used_auto act per accepted found answer of
    round N, with no actor, so the new round's context - snapshotted as it is made - names them in force; round N+1;
    its job, requested by the member whose job codes round N (kept only for the live gate's owner-or-reviewer rule,
    _live_gate); coding.round_queued {round, number, trigger, automatic: true, automatic_from}, written with no actor
    (actor_kind system, D-F-44). The new round, or None."""
    if locked.destroyed_at is not None or practice_closed(locked.workspace_id):
        return None
    if locked.stopped_at is not None or _stop_requested(job, locked):
        return None
    last = latest_round(locked)
    if last is None or last.pk != round_.pk:
        return None
    if answer_hold_stands():
        return None
    if _automatic_over_ceiling(round_):
        return None
    Action = models.FoundAnswerAction
    accepted = sorted(models.FoundAnswer.objects.filter(round_id=round_.pk, accepted=True),
                      key=lambda row: (_question_place(row.question_key), row.created_at))
    _judge_unjudged(locked)  # D-X-103: before its acts and its context
    for row in accepted:
        Action.objects.create(found_answer=row, action=Action.USED_AUTO, actor=None)
    automatic = Round.objects.create(encounter=locked, revision_id=round_.revision_id, number=round_.number + 1,
                                     trigger=Round.ANSWERS, context=context_snapshot(locked), automatic_from=round_)
    enqueue(CODE, encounter=locked, revision=round_.revision, key=f'{CODE}:{automatic.pk}', requested_by=job.requested_by)
    audit.record(locked.workspace, 'coding.round_queued', encounter=locked, round=str(automatic.pk),
                 number=automatic.number, trigger=Round.ANSWERS, automatic=True, automatic_from=str(round_.pk))
    state.refresh(locked)
    return automatic


def _automatic_over_ceiling(round_) -> bool:
    """Whether the automatic round would pass the document's ceiling (R3-12): what the revision has spent (spent_usd: the
    answer runs included) plus twice the worst case of one send - the reader's, as its run was reserved from its counted
    input (scope worst_usd) - over ceiling_usd. A worst case that cannot be read counts as over (fail closed).
    Before AUTO_ANSWER is turned on: the automatic round's two sends go to MODEL_ANSWERED (round_model), so while that
    is a dearer model than this reader's, its worst case is not this one (the refutation's B-5, D1260)."""
    run = Run.objects.filter(pk=round_.reader_run_id).only('scope').first() if round_.reader_run_id else None
    try:
        worst = Decimal(str((run.scope or {})['worst_usd']))
    except (AttributeError, KeyError, TypeError, InvalidOperation):
        return True
    if not worst.is_finite() or worst < 0:
        return True
    return spent_usd(round_.revision) + 2 * worst > ceiling_usd()


# Release 3 (ruling D-X-57; R3-11): the worker's own "asked to stop" - the should_stop of each jobs.work and jobs.drain
# running in this process (studio/management/commands/run_worker.py's, untouched: its SIGTERM handler sets it) - held
# here while it runs, so the answer step reads it before EACH answer send, not only at its start: a worker asked to
# stop starts neither the finder's send nor its checker's, and a parked worker can still run only the coder's stage
# (ops/install.py STOP_SECONDS; ops/test_install_coding.py StopBoundTests).
_WORKER_STOP_SIGNALS: list = []
_WORKER_STOP_SIGNALS_LOCK = threading.Lock()


@contextlib.contextmanager
def worker_stop_signal(should_stop):
    """While the block runs, ``should_stop`` is one of this process's stop signals (worker_stopping): jobs.work and
    jobs.drain hold theirs for as long as they run."""
    with _WORKER_STOP_SIGNALS_LOCK:
        _WORKER_STOP_SIGNALS.append(should_stop)
    try:
        yield
    finally:
        with _WORKER_STOP_SIGNALS_LOCK:
            for index, held in enumerate(_WORKER_STOP_SIGNALS):
                if held is should_stop:
                    del _WORKER_STOP_SIGNALS[index]
                    break


def worker_stopping() -> bool:
    """Whether this process's worker was asked to stop: a held stop signal answers true - or raises, which is read as a
    stop (fail closed: the step skipped, never a send made). False when none is held."""
    with _WORKER_STOP_SIGNALS_LOCK:
        held = list(_WORKER_STOP_SIGNALS)
    for should_stop in held:
        try:
            if should_stop():
                return True
        except Exception as exc:  # noqa: BLE001 - logged; a stop signal that cannot answer is read as a stop
            log.error('the worker stop signal could not be read (%s); the answer step reads it as a stop',
                      type(exc).__name__)
            return True
    return False


# --- release 3: the official lists' lookups of a round coded with ICD-10 on (R3-5, R3-8; D-X-53, D-X-74 (b)) ---------

def _icd10_check(codes: list, service_date):
    """studio.reference.icd10cm.check_codes (lane R, R3-5), imported here: {each code as given: its fact} - the official
    lists' state of the code on ``service_date`` (a date, or None when the round has none), its sentence and the other
    keys of icd10cm.FACT_KEYS - in one statement, none when no code has the diagnosis shape. It reads the lists and
    changes nothing (D-F-4); a database error is left to the caller's savepoint (D-X-53)."""
    from .reference import icd10cm
    return icd10cm.check_codes(codes, service_date)


def _icd10_not_checked(codes: list, service_date) -> dict:
    """studio.reference.icd10cm.not_checked (lane R), imported here: {each code as given: its fact} for codes the lists
    could not be read for - state not_checked, its sentence and the code as written, so the round's page checks them
    again when it is read (R3-5, D-F-40). It reads nothing."""
    from .reference import icd10cm
    return icd10cm.not_checked(codes, service_date)


def _icd10_installed() -> bool:
    """Whether the official lists hold any release now (lane R's DiagnosisRelease, R3-2): one statement, asked only by
    the first lookup of a round whose reader listed a diagnosis, before its codes are looked up (decisions-2 C-Q8). A
    release is never deleted (ImmutableModel), so one seen here is seen by that lookup too."""
    return models.DiagnosisRelease.objects.exists()


def _icd10_facts(labelled: list) -> str:
    """studio.reference.icd10cm.checker_facts (lane R; in the blob gate, D-F-42), imported here: the official facts'
    text for the checker of a round coded with ICD10=checker, from [(line, its fact)] in the order to tell them - its
    words are R's, so a change to them is a request change with new pins."""
    from .reference import icd10cm
    return icd10cm.checker_facts(labelled)


def _icd10_release(service_date) -> str:
    """studio.reference.icd10cm.release_added (the lead's D-X-123; in the blob gate, D-F-42), imported here: what both
    reads of a round coded with ICD-10 on are told of the release in force - the codes it added against the installed
    release before it, with their official titles - from the installed lists and ``service_date`` alone (the round's
    _lists_date: the corrected date when there is one), never the note; '' when there is none to tell. Its words are
    R's, so a change to them is a request change with new pins. A database error is not caught: it fails the round
    before the send it would have joined, so no read is ever sent without the block its round should carry."""
    from .reference import icd10cm
    return icd10cm.release_added(service_date)


def _told_release(run, context) -> str:
    """The release block (D-X-123) this round's paid reader ``run`` was told, read from that reader's own stored request
    (lane DX repair, request-0): its user text after release 2's reader text for the round's context and the blank line
    before the block; '' when it was told none. A later pass of the round - a Resume, a requeue - that reuses the read
    gives its checker exactly this block, so the checker is never told another release in force than its reader, and
    the request rebuilt is the one first built (R3-6; D-X-54: inputs from the round, never the live state).

    A stored text that is not this round's reader text - neither release 2's reader text for the context alone, nor
    that text, a blank line and a block whose first line is release_added's heading (RELEASE_HEADING's words) with at
    least one code after it - raises ValueError: the coding stage's unexpected error fails the round before its checker
    is sent, so no checker is ever told a block its reader was not (fail closed; a Retry codes a new round)."""
    from .reference import icd10cm

    try:
        text = run.request_body['messages'][0]['content'][1]['text']
    except (KeyError, IndexError, TypeError):
        text = None
    base = prompts.reader_instruction(context)
    if isinstance(text, str) and text == base:
        return ''
    if not isinstance(text, str) or not text.startswith(f'{base}\n\n'):
        raise ValueError("the paid reader of this round was sent another reader text than the round's")
    block = text[len(base) + 2:]
    heading = re.compile(''.join(re.escape(literal) + (r'\S+' if field is not None else '')
                                 for literal, field, _spec, _conversion
                                 in string.Formatter().parse(icd10cm.RELEASE_HEADING)))
    lines = block.split('\n')
    if len(lines) < 2 or heading.fullmatch(lines[0]) is None:
        raise ValueError("the paid reader of this round was told a block that is not the release in force's")
    return block


def _prior_round(round_) -> fable_result.PriorRound:
    """S8's repair, L1-CLIN-1 and L4-2 (the lead's D1176 (1), the rulings' Clarification 11), read only for an answered
    anesthesia round: its previous round as fable_result.prior_round reads it - the last round of its encounter coded
    before it (the DONE round of the highest lower number: past a round that failed or was stopped between them, the
    round whose questions the office last answered), that round's stored questions and code rows, and for each answer
    recorded on it (CodingAnswer.round) the question it was given for, as recorded (CodingAnswer.question). With no such
    round, a round that cannot be read, so every line the floor holds waits (fail closed). Read when the round is coded,
    every time it is (a Resume reads the same rows: an answer is recorded only on the latest done round, and a round of
    a later number exists once it is). Two statements."""
    previous = (Round.objects.filter(encounter_id=round_.encounter_id, number__lt=round_.number, state=Round.DONE)
                .order_by('-number').only('pk', 'questions', 'codes').first())
    if previous is None:
        return fable_result.prior_round(None, None, ())
    answers = models.CodingAnswer.objects.filter(round_id=previous.pk).values_list('question', flat=True)
    return fable_result.prior_round(previous.questions, previous.codes, list(answers))


def _lists_date(round_) -> Optional[date]:
    """The round's date of service for the official lists (R3-5, D-F-31): the date a member corrected - its context's
    service_date_corrected (lane A, R3-14) - when there is one, else its first date, typed at upload or read from the
    note; None when the date chosen is not a calendar date written YYYY-MM-DD, a corrected one included (the lists then
    answer for every installed release; the first date never stands in for a corrected one). The page reads the same
    date (studio.customer.round_service_date, lane U), so what a round stores and what its page checks again are facts
    of one date."""
    context = round_.context if isinstance(round_.context, dict) else {}
    chosen = context.get('service_date_corrected') or context.get('service_date')
    if not isinstance(chosen, str) or not _DX_DATE_SHAPE.fullmatch(chosen):
        return None
    try:
        return date.fromisoformat(chosen)
    except ValueError:
        return None


def _date_chosen(context: dict, anesthesia=False) -> dict:
    """What the date of service of a round's ``context`` chooses, its CMS facts' mode 'checker': Medicare's sources
    (_cms_facts_entry) and, whoever pays the claim, CMS's file of drug and supply codes (ruling HE-1) - no key where
    none has begun by that day. Any such key added later belongs here: a date read after the round was made chooses
    them all again (dated_context)."""
    from .reference import hcpcs_codes
    chosen = {CMS_FACTS_KEY: _cms_facts_entry(context, anesthesia)}
    file = hcpcs_codes.context_entry(_lists_date(SimpleNamespace(context=context)))
    if file is not None:
        chosen[HCPCS_CODES_KEY] = file
    return chosen


def _cms_facts_entry(context: dict, anesthesia=False) -> dict:
    """Release 3.2 (D503): what a round made with the CMS facts' mode 'checker' keeps under CMS_FACTS_KEY -
    studio.reference.cms_facts.context_entry for the date of service its ``context`` gives as _lists_date reads it (the
    corrected date first) and the insurance it keeps (Medicare's NCCI tables only for a Medicare claim: refutation
    round 1, F-r1-0-0 and F-r1-0-2), so the sources it reads are chosen when it is made - and once more where its date
    is read after that, before its coder is asked anything (dated_context). The anesthesia build's S4: and
    ``anesthesia``, whether the round is marked an anesthesia round (context_snapshot gives the mark exactly when this
    is true), so CMS's anesthesia base units are kept for an anesthesia round of a Medicare claim alone."""
    from .reference import cms_facts
    return cms_facts.context_entry(_lists_date(SimpleNamespace(context=context)), context.get('insurance'),
                                   anesthesia=bool(anesthesia))


def _with_cms_facts(facts: str, round_, reader) -> str:
    """The checker's facts slot (prompts.checker_instruction_dx's ``facts``) for a round coded with ICD-10 on: ``facts``
    - the official ICD-10-CM facts, '' unless ICD10=checker - then, release 3.2 (D503), a blank line and the CMS
    reference facts studio.reference.cms_facts renders for the first coder's lines as the checker is given them, from
    the sources the round kept; either alone when the other is ''. A round made without them, or for which nothing was
    found, gives ``facts`` exactly, so its request is as before, byte for byte. A database error leaves the block out
    (cms_facts.checker_block logs it); a kept entry or source that is not as it was made fails the round before its
    checker is sent (cms_facts.KeptSourcesChanged, fail closed) - built only for a checker that is sent (_code;
    REPAIR-2, BLK-R2-1). The anesthesia build's S4: whether the round is an anesthesia round is read from its own mark
    (round_anesthesia), never the live workspace, so only an anesthesia round of a Medicare claim is told CMS's
    anesthesia base units, and any other round keeping them fails closed."""
    from .reference import cms_facts
    block = cms_facts.checker_block(round_.context, fable_result.listing(reader, diagnoses=True)['lines'],
                                    _lists_date(round_), anesthesia=round_anesthesia(round_) is not None)
    return '\n\n'.join(part for part in (facts, block) if part)


def _with_hcpcs_codes(facts: str, round_, reader) -> str:
    """The same slot, then what the file the round kept says of each HCPCS Level II code the first coder wrote that is
    not in force on its date of service (studio.reference.hcpcs_codes.checker_block; ruling HE-1): ``facts`` exactly
    when none is told."""
    from .reference import hcpcs_codes
    block = hcpcs_codes.checker_block(round_.context, fable_result.listing(reader, diagnoses=True)['lines'],
                                      _lists_date(round_))
    return '\n\n'.join(part for part in (facts, block) if part)


def _with_official(facts: str, round_, reader, icd10, lookup: dict) -> str:
    """Release 4.1 (D569; the owner's D568; D-R41-6 as amended by the lead's D592): the checker's facts slot for a round
    coded with ICD10=checker ends with the official ICD-10-CM text studio.reference.icd10cm_official retrieves - the
    Official Guidelines' sections, and for each of the reader's diagnoses whose code the release's list holds the
    Tabular List's notes on its code (_official_rows) - after a blank line. Its release and date are the ones the round
    keeps: the release its first lookup (``lookup``, kept on the round: _first_lookup) found in force, and the date
    that lookup used - so a later pass of the round, after a release was installed between them (the April update),
    rebuilds the request first built (R3-6). ``facts`` exactly for a round coded with 'on', one whose first lookup
    found no release or more than one, or one whose release has no guidelines file. Retrieved, never ruled: nothing
    here reads the note or touches a line, and a file error leaves the block out (logged), as _lookup does for the
    lists. A pass that reuses the round's paid checker never builds it: _code builds nothing for a checker it does not
    send (REPAIR-2, BLK-R2-1: a Resume after the checker answered once failed on an archive it would never send)."""
    if icd10 != ICD10_CHECKER or not isinstance(lookup, dict) or lookup.get(DX_LISTS_INSTALLED) is not True:
        return facts
    releases = {fact.get('release') for fact in _references(lookup).values() if isinstance(fact, dict)}
    releases.discard(None)
    stored = round_.diagnosis_reference if isinstance(round_.diagnosis_reference, dict) else {}
    day = stored.get('service_date_used')
    if len(releases) != 1 or not isinstance(day, str) or not _DX_DATE_SHAPE.fullmatch(day):
        return facts
    release = releases.pop()
    rows = _official_rows(reader, lookup, release)
    kept = stored.get(DX_OFFICIAL)
    if isinstance(kept, dict):  # a later pass: the archive the block was first built with, or none (ID-2, INST-3)
        found = _kept_tables(kept, release) if rows else None
    else:
        found = _icd10_tables(release) if rows else None
        index = found.get('index') if found is not None else None
        _update_round(round_, diagnosis_reference={
            **stored, DX_OFFICIAL: {'tables': found['sha256'] if found is not None else None,
                                    'index': index.sha256 if index is not None else None}})
    block = _icd10_official(rows, release, date.fromisoformat(day), found)
    return '\n\n'.join(part for part in (facts, block) if part)


def _kept_tables(kept: dict, release: str):
    """The archive a round's official block was first built with (``kept``, its DX_OFFICIAL entry): None when it was
    built without one, whatever is installed now; else the archive of ``release`` - the release the round's kept first
    lookup found in force, the same on every pass - as read now, which must be that one: KeptTablesChanged when it is
    not installed as kept (fail closed). Its compiled Index (the ICD-10-CM Index, D1118) as kept too: left out when the
    block was first built without it (its 'index' None, or no 'index' - a round first built before the Index was given),
    else the one compiled now, which must be that one (KeptTablesChanged when it is not)."""
    sha256 = kept.get('tables')
    if sha256 is None:
        return None
    found = _icd10_tables(release)
    if found is None or found.get('sha256') != sha256:
        raise KeptTablesChanged(f'the Table-and-Index archive of {release} this round was first built with is not '
                                'installed as it was')
    index = kept.get('index')
    if index is None:
        return {**found, 'index': None}
    if found.get('index') is None or found['index'].sha256 != index:
        raise KeptTablesChanged(f'the ICD-10-CM Index of {release} this round was first built with is not compiled as '
                                'it was')
    return found


def _official_rows(reader, lookup: dict, release: str) -> list:
    """[(D<n>, its code as the reader wrote it, the code's dotted reading)] of the reader's diagnosis lines as
    studio.fable.result reads them (reader_diagnoses: an item that is no object with a code left out, a single object
    read as a list of one) whose code the list of ``release`` holds, by the round's first lookup (``lookup``): the
    fact of the line's code valid or a header (DX_LISTED_STATES) in that release. Nothing else the reader wrote enters
    the official block (D-R41-6 as amended; the refutation's ID-1: a code written with line breaks was laid out as
    lines of the block headed as CMS's own words) - a diagnosis whose code the list does not hold, another release's,
    none, no code shape or not checked, is left out, and the list's facts before the block say what the list says of
    it; the code itself is written as the lists' facts write a written code (icd10cm._shown, in checker_block)."""
    references = _references(lookup)
    rows = []
    for row in fable_result.reader_diagnoses(reader):
        fact = references.get(row['line'])
        if (isinstance(fact, dict) and fact.get('state') in DX_LISTED_STATES and fact.get('release') == release
                and fact.get('written') == row['code'] and isinstance(fact.get('dotted'), str)):
            rows.append((row['line'], row['code'], fact['dotted']))
    return rows


def _icd10_tables(version: str):
    """The Table-and-Index archive of the release ``version`` as studio.reference.icd10cm_official.tables reads it -
    the Tabular List's chains and the archive's sha256 - or None: none installed or not the pinned file (it logs
    which), or an error reading it (logged here)."""
    import xml.etree.ElementTree as ET
    import zipfile

    from .reference import icd10cm_official
    try:
        return icd10cm_official.tables(version)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, ET.ParseError) as exc:
        log.warning('the ICD-10-CM Table-and-Index archive of %s was not read (%s)', version, type(exc).__name__)
        return None


def _icd10_official(rows: list, version: str, service_date, found=None) -> str:
    """studio.reference.icd10cm_official.checker_block for ``rows`` under the release ``version`` on ``service_date``,
    with the release's archive ``found`` (_icd10_tables) or none: '' on an error reading the guidelines (logged)."""
    from .reference import icd10cm_official
    try:
        return icd10cm_official.checker_block(rows, version, service_date, found)
    except (OSError, ValueError, KeyError) as exc:
        log.warning('the official ICD-10-CM text was not given (%s)', type(exc).__name__)
        return ''


def _icd_lines(rows) -> dict:
    """{line: its code read dotted} of the code ``rows`` whose code reads as an ICD-10-CM code (result.icd_reading: a
    code line of HCPCS shape, "Z1211" as "Z12.11"): asked about with the diagnoses, never changed (D-X-74 (b),
    D-F-41)."""
    found = {}
    for row in rows:
        reading = fable_result.icd_reading(row.get('code')) if isinstance(row, dict) else None
        if reading is not None and isinstance(row.get('line'), str):
            found[row['line']] = reading
    return found


def _lookup(lines: dict, service_date, *, lists: bool = False) -> dict:
    """One lookup of the official lists (D-X-53): {'lines': {line: the code asked about}, 'result': {each code asked
    about: its fact}} - check_codes' answer, with lane R's not_checked fact for every code it gave none for, every code
    of a lookup that failed among them (the round goes on, and its page checks them again, R3-5). With ``lists`` (the
    first lookup of a round whose reader listed a diagnosis) also, under DX_LISTS_INSTALLED, whether the lists held any
    release - None when the lookup failed (decisions-2 C-Q8). It runs in a savepoint of its own and catches
    DatabaseError only, so a failed lookup never aborts a transaction around it (the read path's, or the automatic
    round's) and never fails a paid round; any other error is a defect, and propagates. Its codes, each once, in one
    call: one indexed query a lookup (and with ``lists`` one more, before it)."""
    codes = list(dict.fromkeys(lines.values()))
    installed = None
    try:
        with transaction.atomic():  # a savepoint inside a transaction, a transaction of its own outside one
            if lists:
                installed = _icd10_installed()
            result = _icd10_check(codes, service_date)
    except DatabaseError:
        log.warning('the ICD-10-CM lists could not be read for %d codes; they are kept as not checked', len(codes))
        installed, result = None, {}
    result = dict(result) if isinstance(result, dict) else {}
    missing = [code for code in codes if not isinstance(result.get(code), dict)]
    if missing:  # the lists did not answer for every code: a lookup that failed, whatever else it saw
        installed = None
        result.update(_icd10_not_checked(missing, service_date))
    lookup = {'lines': dict(lines), 'result': result}
    if lists:
        lookup[DX_LISTS_INSTALLED] = installed
    return lookup


def _references(lookup: dict) -> dict:
    """{line: the official list's fact of the code asked about for it} of one lookup: its result's fact for that code
    (_lookup gives every code one); for a stored lookup missing it, a not_checked one naming the code (checked again
    when the round is read)."""
    result = lookup.get('result') if isinstance(lookup.get('result'), dict) else {}
    return {line: result[code] if isinstance(result.get(code), dict) else {'state': DX_NOT_CHECKED, 'written': code}
            for line, code in (lookup.get('lines') or {}).items()}


def _first_lookup(round_, reader) -> dict:
    """The round's first lookup (D-X-53): its reader's diagnosis lines and every reader line whose code reads as an
    ICD-10-CM code (D-X-74 (b)), before the checker is asked - when the reader listed a diagnosis, with whether the
    lists held a release (decisions-2 C-Q8: read by _checker_facts for a round coded with ICD10=checker, kept for the
    record by one coded with ICD10=on, so both keep one shape). Made once per round and stored on it at once, so a
    later pass of the same round (a Resume, which reuses the reader's paid read) reuses it too: the facts a checker is
    given, or not given, are always the ones the round keeps, and a request rebuilt on a Resume is the one first built
    (R3-6)."""
    stored = round_.diagnosis_reference
    if isinstance(stored, dict) and isinstance(stored.get('lookups'), list) and stored['lookups']:
        return stored['lookups'][0]
    rows = fable_result.reader_diagnoses(reader)
    lines = {row['line']: row['code'] for row in rows}
    lines.update(_icd_lines(fable_result.listing(reader)['lines']))
    service_date = _lists_date(round_)
    lookup = _lookup(lines, service_date, lists=bool(rows))
    _update_round(round_, diagnosis_reference={'service_date_used': service_date.isoformat() if service_date else None,
                                               'lookups': [lookup]})
    return lookup


def _checker_facts(reader, lookup: dict) -> str:
    """The official facts for the checker's text, given only for a round coded with ICD10=checker (D-F-4, the owner's
    yes D435): rendered by lane R's icd10cm from the first lookup's fact of each of the reader's diagnosis lines, and
    only when that lookup found the lists holding a release (decisions-2 C-Q8). '' - the checker then being sent what a
    round coded with ICD10=on is sent, byte for byte - when none was installed, when the lookup failed (its facts say
    only that nothing was checked), or when the reader listed no diagnosis."""
    rows = fable_result.reader_diagnoses(reader)
    if not rows or lookup.get(DX_LISTS_INSTALLED) is not True:
        return ''
    references = _references(lookup)
    return _icd10_facts([(row['line'], references.get(row['line'], {'state': DX_NOT_CHECKED, 'written': row['code']}))
                         for row in rows])


def _diagnosis_fields(round_, first: dict, combined: dict, checker: Optional[dict] = None,
                      sections_read: bool = False, asked_about: Optional[list] = None) -> dict:
    """The round row's release-3 fields (R3-8). ``diagnoses``: combine's D and E rows, each with its ``reference``, the
    lists' fact of its code (lane R's icd10cm.FACT_KEYS: state, text, title, ...), and - release 3.2, D-R32-5 (D-F-4 as
    amended by the owner's D461 and D497) - the official list read on the D lines (fable_result.checked_diagnoses): a
    line both reads keep ready stays ready only when the list confirms its code, and a line the list rejects takes the
    second check's own code, which the second lookup also asks about (under fable_result.CORRECTION_LABEL, a label no
    line carries) when fable_result.diagnosis_corrections names it from ``checker`` and ``sections_read`` (without
    them, none is named: no correction is ever taken on no word of the checker's) - never on a line the round asks
    about, ``asked_about`` (fable_result.asked_about of the round's two answers; D-R32-5 (b) as amended by the final
    fix's refutation, the lead's D519; without it, none is named either).
    ``diagnosis_reference``, nested per lookup (D-X-81, decisions-2 C-Q3: a round makes two lookups, so no one release
    or state stands for it):
      {'service_date_used': the date the lists were asked for (ISO), or None,
       'lookups': [the first lookup, then the second when there was anything to ask - each {'lines': {line: the code
                   asked about}, 'result': {each code asked about: its fact}}; the first, when the reader listed a
                   diagnosis, also {'installed': whether the lists held a release, None when it failed}],
       'cpt_lines': {each code line, L or M, whose code reads as an ICD-10-CM code and whose fact says it is in an
                     installed release or that its lookup could not tell (DX_CPT_LINE_STATES): {'code' as written,
                     'dotted', 'state'}}}
    (While the round is coded, release 4.1's DX_OFFICIAL entry sits beside them - what its checker's official block
    was first built with - and this record, written once its checker has answered, leaves it out.)
    (D-X-74 (b) as the lead's D-X-101 amends it: lane U shows "{code} also reads as ICD-10-CM {dotted}; if it was
    meant as a diagnosis, it belongs with the diagnoses." beside such a line, its status unchanged). The second lookup: the checker's missed diagnoses and every code line it added whose code reads as one,
    after the combination (D-X-53), and each candidate correction (release 3.2, D-R32-5)."""
    service_date = _lists_date(round_)
    known = _references(first)  # the D lines' facts, from the first lookup: what a candidate correction is read from
    candidates = fable_result.diagnosis_corrections(
        [{**row, 'reference': known.get(row['line'], {'state': DX_NOT_CHECKED, 'written': row['code']})}
         for row in combined['diagnoses']], checker, sections_read=sections_read, asked_about=asked_about)
    second = {row['line']: row['code'] for row in combined['diagnoses'] if row.get('listed_by') == 'checker'}
    second.update(_icd_lines(row for row in combined['codes'] if row.get('listed_by') == 'checker'))
    second.update({fable_result.CORRECTION_LABEL.format(line=line): code for line, code in candidates.items()})
    lookups = [first] + ([_lookup(second, service_date)] if second else [])
    references = {}
    for lookup in lookups:
        references.update(_references(lookup))
    rows = [{**row, 'reference': references.get(row['line'], {'state': DX_NOT_CHECKED, 'written': row['code']})}
            for row in combined['diagnoses']]
    rows = fable_result.checked_diagnoses(
        rows, checker, {line: references.get(fable_result.CORRECTION_LABEL.format(line=line)) for line in candidates},
        sections_read=sections_read, asked_about=asked_about)
    cpt_lines = {}
    for row in combined['codes']:
        dotted = fable_result.icd_reading(row.get('code'))
        fact = references.get(row.get('line')) if dotted is not None else None
        if isinstance(fact, dict) and fact.get('state') in DX_CPT_LINE_STATES:
            cpt_lines[row['line']] = {'code': row['code'], 'dotted': dotted, 'state': fact['state']}
    return {'diagnoses': rows,
            'diagnosis_reference': {'service_date_used': service_date.isoformat() if service_date else None,
                                    'lookups': lookups, 'cpt_lines': cpt_lines}}


# The Word originals the converter accepted for a round's own view while the check could not decide, in this process:
# (round id, the original's sha256). A requeued or resumed pass of that round reads its own view without asking the
# converter again (refutation round 3, rounds[3]: one decision per round, not one full conversion per pass). Only an
# acceptance is kept - a refusal or BUSY ends the round first -; bounded, and cleared when full.
OWN_VIEW_ACCEPTED_LIMIT = 10_000
_OWN_VIEW_ACCEPTED: set = set()
_OWN_VIEW_LOCK = threading.Lock()


def _stored_conversion(round_):
    """For a Word document: a converter answering with the PDF a round of this revision already read and stored (the
    newest), so a resumed round, and every later round of the revision, reads - and the customer's viewer shows - the
    same pages; it converts afresh when that file can no longer be read back unchanged, or lies outside the document's
    own practice's folder (storage.read_own_original: never read). While only its key cannot be had it is still there,
    so nothing is converted in its place and the round ends as one whose original cannot be opened. None (convert) when
    no round of the revision stored one.

    Release 2, R2-28 step 7 (C8): before the stored PDF is read again, release 2's package check runs on the stored
    original's bytes (fable_document.needs_fresh_conversion, in this worker, with no converter call), so a conversion
    stored before a refusal existed is never reused for it: a file the check refuses ends the round as a fresh
    conversion of it would - the same sentence and record, nothing counted or sent, nothing converted -, a resumed round
    included. A file whose package is not release 1's (R2-30's QUOTE applies to it, or a name or an id release 1 lost
    is kept: refutation round 2, rounds[1]), or that the check could not decide, converts afresh, so the edit applies -
    at a later round only: a round that recorded this conversion as its own view (resumed, or requeued, its reads paid
    or not; one begun on release 1's worker too) reads it back as release 1 does, so its reads, its view and its quote
    pages stay on one PDF (refutation round 1, view[0] and loss[3]); the edit reaches its revision at the next round.
    When the check could not decide, the converter decides first, its own view included: a file it refuses ends the
    round as a fresh conversion would, and a round's own view is read back only once the converter has accepted the
    file - the PDF made to decide is neither read nor stored (round 2, rounds[0]: a view release 1's worker recorded
    unchecked was otherwise coded with an import or an object missing); the acceptance is remembered for the round in
    this worker process, so a requeued pass does not convert again (round 3, rounds[3]).

    Release 4.6 (R46-F): every other converted kind - an old Word, RTF or OpenDocument text file, a photo or scan - reads
    the stored PDF back in the same way, so its pages stay one PDF across the revision's rounds; release 2's package
    check reads a Word package's own structure and is never run on one (none was ever made of it); a stored PDF that can
    no longer be read back unchanged, or lies outside the practice's folder, is made afresh
    (fable_document.convert_upload, by the file's own media type)."""
    stored = (Round.objects.filter(revision_id=round_.revision_id, view_pdf_storage_name__isnull=False)
              .exclude(view_pdf_storage_name='').order_by('-number').first())
    if stored is None:
        return None
    workspace_id = round_.encounter.workspace_id

    def kept():
        """The stored conversion; None when another is to be made in its place."""
        try:
            return read_own_original(workspace_id, SimpleNamespace(storage_name=stored.view_pdf_storage_name,
                                                                   sha256=stored.view_pdf_sha256))
        except StoreKeyUnavailable as exc:
            raise fable_document.DocumentError(STORAGE, fable_document.NOT_THIS_TIME_TEXT, type(exc).__name__) from None
        except (OriginalCorrupted, OSError):
            log.warning('round %s: the stored conversion of round %s could not be read back; converting again',
                        round_.pk, stored.pk)

    def reuse(data):
        media_type = getattr(round_.revision.source_file, 'media_type', None)  # prepare read it: no statement
        if media_type in fable_document.OTHER_CONVERTED_TYPES:
            return kept() or fable_document.convert_upload(data, media_type)
        # the check runs first: a file it refuses ends the round, resumed or not
        fresh = fable_document.needs_fresh_conversion(data)
        if fresh and stored.pk != round_.pk:
            return fable_document.convert_docx(data)
        if fresh == fable_document.docx_package.CHECK_UNDECIDED:
            accepted = (round_.pk, hashlib.sha256(data).hexdigest())
            with _OWN_VIEW_LOCK:
                decided = accepted in _OWN_VIEW_ACCEPTED
            if not decided:
                fable_document.convert_docx(data)  # its own view: the converter decides; refused or BUSY ends it
                with _OWN_VIEW_LOCK:
                    if len(_OWN_VIEW_ACCEPTED) >= OWN_VIEW_ACCEPTED_LIMIT:
                        _OWN_VIEW_ACCEPTED.clear()
                    _OWN_VIEW_ACCEPTED.add(accepted)
        return kept() or fable_document.convert_docx(data)
    return reuse


def _keep_view(round_, document, encounter):
    """Record on ``round_`` the PDF a Word document was converted to - and from release 4.6 (R46-F) any other converted
    kind (fable_document.CONVERTED_KINDS: an old Word, RTF or OpenDocument file, a photo or scan), whose original stays
    stored as uploaded - as it is sent (CodingRound.view_pdf_*): the file
    an earlier round of the revision stored when the bytes are the same - only one of the practice's own stored files
    (storage.in_practice_folder), so a crafted row's name is never copied onto a new round - else stored now
    (storage.store_original). A failure to store is logged. With no earlier round's view in the encounter, coding goes
    on and the viewer shows no page of a Word document; with one, the viewer would show that other conversion beside
    this round's codes, so the round fails before anything is sent (refutation round 1, view[2]: C8 converts afresh
    where an earlier round stored a view): a conversion past the store's limit (settings.MAX_UPLOAD_BYTES; prepare keeps
    one up to MAX_PDF_BYTES) fails as a document too large to send does, DOCUMENT with the Word file's sentence, since
    every retry meets the same refusal (refutation round 2, rounds[4]); any other store failure fails 'storage', and a
    retry codes it again. While only the key of the stored files cannot be had the round fails so in either case: a
    document is not coded without its page."""
    if document.kind not in fable_document.CONVERTED_KINDS or round_.view_pdf_sha256 == document.sha256:
        return
    earlier = (Round.objects.filter(revision_id=round_.revision_id, view_pdf_sha256=document.sha256,
                                    view_pdf_storage_name__isnull=False).exclude(view_pdf_storage_name='')
               .order_by('-number'))
    same = next((row for row in earlier if in_practice_folder(encounter.workspace_id, row.view_pdf_storage_name)),
                None)
    if same is not None:
        name = same.view_pdf_storage_name
    else:
        try:
            name, _digest, _size = store_original(encounter.workspace_id, document.data, 'converted.pdf')
        except Exception as unkept:  # noqa: BLE001 - logged; the coding does not depend on the viewer's copy
            log.exception('round %s: the converted PDF could not be stored for the viewer', round_.pk)
            if isinstance(unkept, StoreKeyUnavailable):
                _fail(round_, STORAGE, text=fable_document.NOT_THIS_TIME_TEXT)
            shown = (Round.objects.filter(encounter_id=round_.encounter_id, view_pdf_storage_name__isnull=False)
                     .exclude(view_pdf_storage_name='').order_by('-number').first())
            if shown is not None and shown.pk != round_.pk:
                # customer.converted_view would serve an earlier round's other conversion beside this round's codes; one
                # past the store's limit is refused at every round, so it fails as one too large to send (rounds[4])
                too_large = len(document.data) > settings.MAX_UPLOAD_BYTES
                _fail(round_, DOCUMENT if too_large else STORAGE, document=document)
            return
    _update_round(round_, view_pdf_storage_name=name, view_pdf_sha256=document.sha256)


# Release 4.5 (D956 row 2, D967): the page check. Only two worker stages exist (STAGES), so this one call in _code
# covers every round - an upload's, a batch's, an answers round, a retry, an automatic round and a resumed one; both
# places that write a round done come after it.
# a text file and a paste have no pages to check; every PDF a round sends is checked - a PDF, or the one made of a Word
# file or (release 4.6, R46-F) of an old Word, RTF or OpenDocument file or a photo or scan: a picture page is read as a
# picture, so its warnings stand as a scan's
PAGE_CHECKED_KINDS = ('pdf',) + fable_document.CONVERTED_KINDS
PAGE_REUSE_LIMIT = 20  # earlier rounds of the revision looked at for a record to reuse


def _page_check(round_, document):
    """Record on ``round_`` the page check of the PDF it sends (CodingRound.page_facts; studio.pagecheck): computed
    here, in the worker, on exactly the bytes the round sends (``document.data``, a frozen Document, so nothing the coder
    is sent changes), never in the web. A text file or a paste is not checked (NULL). The round's own record stands when
    it was made for these bytes by this version and can stand (pagecheck.current: a resumed or requeued pass parses
    nothing); else an earlier round's of the same revision, bytes and version is reused; else the PDF is parsed in a
    bounded child (pagecheck.facts: dates' limits, the date stage's turn - at most pagecheck.turn_wait_seconds() of
    waiting, then not checked 'busy'). Release 5.1 (R51-6): a check that left pages out does not stand, so a later pass
    looks again, and the look that read more pages is kept (pagecheck.fuller: a busy moment never undoes one). A Word
    file's conversion is the round's own, so its facts are this round's. The write goes through _update_round inside a
    savepoint; whatever fails - the parse, the database - is logged by its class name alone and the round goes on, with
    the look it had, if one ran: the check never fails, stops or holds a round past its own limits."""
    if document.kind not in PAGE_CHECKED_KINDS:
        return
    try:
        if pagecheck.current(round_.page_facts, document.sha256):
            return
        found = _reused_page_facts(round_, document.sha256)
        if not pagecheck.current(found, document.sha256):
            found = pagecheck.fuller(pagecheck.record(pagecheck.facts(document.data), document.sha256), found)
        with transaction.atomic():
            _update_round(round_, page_facts=found)
    except Exception as exc:  # noqa: BLE001 - never the round's failure: its class only (a message can quote a row)
        log.error('round %s: its pages were not checked (%s)', round_.pk, type(exc).__name__)
        try:  # release 5.1 (R51-6): said, so the page never reads as a round coded before there was a check
            with transaction.atomic():  # an earlier look that ran stands: this pass's failure undoes nothing
                _update_round(round_, page_facts=pagecheck.ran(round_.page_facts, document.sha256)
                              or pagecheck.record({'ok': False, 'error': pagecheck.FAILED}, document.sha256))
        except Exception as again:  # noqa: BLE001 - the same rule
            log.error('round %s: nor could that be recorded (%s)', round_.pk, type(again).__name__)


def _reused_page_facts(round_, sha256):
    """The newest page check another round of ``round_``'s revision made of the PDF of ``sha256`` with this version,
    which can stand (pagecheck.current); else, release 5.1, the fullest of those that left pages out, this round's own
    among them (pagecheck.fuller); or None - one statement."""
    stored = (Round.objects.filter(revision_id=round_.revision_id, page_facts__version=pagecheck.VERSION,
                                   page_facts__pdf_sha256=sha256)
              .exclude(pk=round_.pk).order_by('-number').values_list('page_facts', flat=True)[:PAGE_REUSE_LIMIT])
    best = pagecheck.ran(round_.page_facts, sha256)
    for item in stored:
        if pagecheck.current(item, sha256):
            return item
        best = pagecheck.fuller(best, pagecheck.ran(item, sha256))
    return best


def _reused(round_, purpose):
    """This round's succeeded run of ``purpose``, if it has one (a read already paid for is never sent again)."""
    return (Run.objects.filter(purpose=purpose, scope__round=str(round_.pk), state=Run.SUCCEEDED)
            .order_by('created_at').first())


def request_identity(request, model: str) -> str:
    """The sha256 ``request`` has when it is sent to ``model``: the output limit and the fallback parameters are the
    model's own (studio.fable.client.build_request; claude-haiku-5-5 has no fallbacks), everything else is as it is."""
    from .fable import catalog, client as fable_client  # here, not at the top: the web never loads the SDK (R2-4)
    own = {'model', 'max_tokens', *fable_client.fallback_params(request.stored['model'])}
    body = {**{key: value for key, value in request.stored.items() if key not in own}, 'model': model,
            'max_tokens': min(fable_client.MAX_TOKENS, catalog.current(model).max_output),
            **fable_client.fallback_params(model)}
    return hashlib.sha256(fable_client.canonical(body)).hexdigest()


def never_again(run) -> bool:
    """Whether ``run``, one of a check's, may have been billed with no usable answer, so it is never sent again: an
    unknown outcome no operator reconciled, one still marked sending, or a failure that answered with usage (declined,
    too long)."""
    if run.state == Run.UNKNOWN:
        return run.reconciled_at is None
    if run.state == Run.SENDING:
        return True
    return run.state == Run.FAILED and bool(run.sent) and bool(run.usage)


def kept_check(round_, purpose, request):
    """The run a check's step goes by instead of sending ``request`` (the specialty check's reads and the quote check;
    the reader's and the checker's is _reused): of the revision's runs of ``purpose`` made for exactly this request,
    whichever model each was sent to (request_identity under every model a send may name), the newest that answered,
    else the newest that may have been billed (never_again), else the newest; None when there is none. A Resume, a
    requeue, a Retry and a later round asking the same reuse it, and an install - or a switch-back - between two passes
    that moves the check to another model buys no second reading and sends none again that may have been billed (D1260,
    D1265, D1269): neither is hidden by a later free failure of the same request. One statement, on the revision's
    foreign-key index."""
    same = [request_identity(request, model) for model in settings.CODER_MODELS]
    runs = Run.objects.filter(revision_id=round_.revision_id, purpose=purpose, request_sha256__in=same)
    return min(runs.order_by('-created_at', '-pk'), default=None,  # min: the first, so the newest, of the least
               key=lambda run: 0 if run.state == Run.SUCCEEDED else 1 if never_again(run) else 2)


def _settled(round_, run, document) -> dict:
    """The final message of a succeeded ``run``; any other outcome fails the round with its own kind."""
    if run.state != Run.SUCCEEDED:
        kind = (run.scope or {}).get('failure_kind') or {Run.UNKNOWN: UNKNOWN, Run.NOT_SENT: UNAVAILABLE}.get(
            run.state, FAILED)
        _fail(round_, kind, document=document)
    try:
        return stored_message(run)
    except ValueError:
        _fail(round_, UNREADABLE)


def stored_message(run) -> dict:
    """The final message a coding run stored (its response bytes are the message's JSON); ValueError otherwise."""
    message = json.loads(bytes(run.response_bytes or b''))
    if not isinstance(message, dict):
        raise ValueError('the stored answer is not a message')
    return message


def _service_date(round_):
    try:
        return date.fromisoformat((round_.context or {}).get('service_date') or '')
    except (TypeError, ValueError):
        return None


def _send(job, round_, purpose, request, coder, *, refused=None):
    """One send under the discipline: the Stop, a standing hold and the spend ceiling checked - the send's worst case,
    every attempt it may make, from the API's count of the request (_worst_case) -, a provider slot taken without
    waiting, the run reserved before any network I/O, then sent once and its outcome recorded - an unknown one included
    - with any hold it sets, and the slot's lock if the send outlived the database session that held it.

    ``refused`` (release 3, R3-11; D-F-49, D-X-60): what a refusal inside the send calls - a hold, the ceiling, a failed
    count (through _worst_case) or an outcome that could not be recorded - in place of _fail, the coder's default, which
    ends the round failed. The answer step passes _answer_refused, which ends the step and never the round: it replaces
    _fail, never wraps it. One discipline for every send, never a copy."""
    refused = refused or _fail
    from .fable import client as fable_client  # here, not at the top: the web never loads the SDK (R2-4)

    encounter = job.encounter
    if _stop_requested(job, encounter):
        raise StageCancelled(STOPPED_MESSAGE)
    slot = _take_slot()
    held = False
    try:
        if standing_holds().exists():
            refused(round_, HOLD)
        counted, worst = _worst_case(round_, purpose, request, coder, refused=refused)
        spent = spent_usd(round_.revision)
        if spent + worst > ceiling_usd():
            log.info('round %s: %s refused at the ceiling (spent %s, worst case %s)', round_.pk, purpose, spent, worst)
            refused(round_, CEILING)
        run = Run.objects.create(
            encounter=encounter, revision=round_.revision, provider=PROVIDER, adapter_version=ADAPTER_VERSION,
            request_sha256=request.sha256, request_body=request.stored, contexts=[], state=Run.RESERVED,
            authorization_ref=settings.AUTHORIZATION_REF, requested_by=job.requested_by,
            service_date=_service_date(round_), purpose=purpose, endpoint=coder.endpoint,
            requested_model=request.params['model'],
            scope={'round': str(round_.pk), 'mode': coder.mode, 'effort': request.params['output_config']['effort'],
                   'worst_usd': pricing.usd(worst), 'worst_basis': 'count' if counted else 'replay',
                   'input_tokens_counted': counted, 'attempts': request.attempts, 'slot': slot})
        try:
            if _stop_requested(job, encounter):
                run.state, run.error, run.finished_at = (Run.CANCELLED, 'Stopped before sending; nothing was sent.',
                                                         timezone.now())
                run.save(update_fields=['state', 'error', 'finished_at'])
                raise StageCancelled(STOPPED_MESSAGE)
            run.state, run.started_at = Run.SENDING, timezone.now()
            run.save(update_fields=['state', 'started_at'])
        except StageCancelled:
            raise
        except Exception:
            _settle_reservation(run)
            raise
        audit.record(encounter.workspace, 'provider.sending', encounter=encounter, run=str(run.pk), purpose=purpose,
                     mode=coder.mode, request_sha256=request.sha256, run_identity=str(run.run_identity))
        try:
            outcome = coder.send(request)
        except Exception as exc:  # noqa: BLE001 - a coder that raised may have sent: its outcome is unknown
            log.exception('the coder raised while sending coding run %s', run.pk)
            outcome = fable_client.unknown_outcome(exc, sent=bool(coder.endpoint))
    finally:
        held = _release_slot(slot)
    _fresh_connection()
    # release 4.6 (R46-7): a 400 the account's control count shares is the account's refusal, held with the run
    outcome = account_outcome(coder, outcome, encounter=encounter, round_=round_, purpose=purpose,
                              effort=request.params['output_config']['effort'], model=request.params['model'])
    try:
        with transaction.atomic():
            _finish_run(run, outcome, slot_held=held)
            _record_hold(run, outcome)
    except Exception:
        log.exception('the outcome of coding run %s could not be recorded', run.pk)
        _settle_unrecorded(run, outcome)
        refused(round_, UNKNOWN)
    audit.record(encounter.workspace, 'provider.finished', encounter=encounter, run=str(run.pk), state=run.state,
                 http_status=run.http_status, usage=run.usage, latency_ms=run.latency_ms, purpose=purpose,
                 fallback=outcome.fallback)
    return run


def _worst_case(round_, purpose, request, coder, *, refused=None):
    """The spend check's figures for one send (BUILD-SPEC 3.2, FIX-SPEC 4): (the request's input tokens as the coder's
    free token count counted them, the send's worst case - every attempt the request may make, its server-side
    fallback's included). A coder that calls the API must count the request: when the count cannot be had, nothing is
    sent and the round fails busy, for a human retry; no estimate stands in (a PDF is billed by its pages, which its
    bytes do not bound). A coder that calls nothing (a replay, endpoint '') bills nothing: (None, 0).

    The count is itself a disclosure: it hands the whole request, the document included, to the provider's token-count
    endpoint (release 1, D4; ORG-9 (6), ORG-13 (7)). So the AuditEvent provider.counting - the document, the round, the
    purpose and the request's sha256, never its content - is written BEFORE the count is asked for, for every coder that
    has an endpoint; a record that cannot be written raises, and nothing is counted or sent. Nothing about the request
    changes: the count is handed the same object as before. ``refused``: _send's (release 3, R3-11): what a failed count
    calls in place of _fail - the answer step's ends the step, never the round. Release 4.6 (R46-7): a count the
    ACCOUNT refused (held_count) calls it with HOLD, its run and hold recorded first; any other failed count, BUSY."""
    refused = refused or _fail
    if not coder.endpoint:
        return None, Decimal(0)
    audit.record(round_.encounter.workspace, 'provider.counting', encounter=round_.encounter, round=str(round_.pk),
                 purpose=purpose, request_sha256=request.sha256)
    counted = _counted_input(coder, request)
    if counted is None:
        log.warning('round %s: the %s request could not be counted; nothing was sent', round_.pk, purpose)
        if held_count(coder, request, encounter=round_.encounter, revision=round_.revision, purpose=purpose,
                      round_=round_, scope={'round': str(round_.pk)}, service_date=_service_date(round_)):
            refused(round_, HOLD)
        else:
            audit.record(round_.encounter.workspace, 'provider.count_failed', encounter=round_.encounter,
                         round=str(round_.pk), purpose=purpose)
            refused(round_, BUSY)
    return counted, pricing.send_worst_case_usd(counted, request)


def _counted_input(coder, request):
    """The request's input tokens by the coder's free token count (the live coder's, BUILD-SPEC 3.2), or None when it
    cannot be had: the coder has no count, the count raised, or it answered no whole positive number."""
    count = getattr(coder, 'count_input_tokens', None)
    if not callable(count):
        return None
    try:
        tokens = count(request)
    except Exception:  # noqa: BLE001 - logged; nothing is sent
        log.exception('the token count of a coding request raised; nothing is sent')
        return None
    return tokens if type(tokens) is int and tokens > 0 else None


def _finish_run(run, outcome, *, slot_held=True):
    run.state = {'succeeded': Run.SUCCEEDED, 'failed': Run.FAILED, 'unknown': Run.UNKNOWN,
                 'not_sent': Run.NOT_SENT}[outcome.state]
    run.sent = bool(outcome.sent)
    run.http_status = outcome.http_status
    run.response_bytes = outcome.response_bytes or b''
    run.response_sha256 = hashlib.sha256(outcome.response_bytes).hexdigest() if outcome.response_bytes else ''
    run.latency_ms = outcome.latency_ms
    run.usage = dict(outcome.usage or {})
    run.usage_basis = pricing.USAGE_BASIS if outcome.usage else ''
    run.provider_request_id = outcome.request_id[:120]
    run.returned_model = outcome.returned_model[:100]
    run.response_id = outcome.response_id[:140]
    run.error = outcome.error
    run.scope = {**(run.scope or {}), 'fallback': outcome.fallback, 'stop_reason': outcome.stop_reason,
                 **({'failure_kind': outcome.failure_kind} if outcome.failure_kind else {}),
                 **({'error_type': outcome.error_type} if outcome.error_type else {}),
                 **({} if slot_held else {'slot_lost': True})}
    run.finished_at = timezone.now()
    run.save()


UNRECORDED_MESSAGE = ('The answer arrived but its outcome could not be recorded (logged). The request may have reached '
                      'the vendor and been billed: it is recorded with an unknown outcome.')
ORPHANED_SENDING_MESSAGE = ('The stage that sent this request ended without recording its outcome. The request may have '
                            'reached the vendor and been billed: it is recorded with an unknown outcome.')
UNSENT_RESERVATION_MESSAGE = ('Nothing was sent: the stage stopped with an unexpected error (logged) after reserving this '
                              'request and before sending it.')
ORPHANED_RESERVATION_MESSAGE = 'Nothing was sent: the stage that reserved this request ended before sending it.'


def _settle_reservation(run):
    """A reservation never marked sending, once its stage failed: recorded not sent. The stale sweep settles it if
    this write fails too."""
    try:
        Run.objects.filter(pk=run.pk, state=Run.RESERVED).update(
            state=Run.NOT_SENT, sent=False, error=UNSENT_RESERVATION_MESSAGE, finished_at=timezone.now())
    except Exception:  # noqa: BLE001 - logged; the sweep settles a reservation whose stage no longer runs
        log.exception('coding run %s could not be settled as not sent after its stage failed', run.pk)


def _settle_unrecorded(run, outcome):
    """A run still 'sending' whose outcome could not be written: unknown (or not sent, when nothing was sent), with
    only small fields; left 'sending' for the stale sweep when even that fails."""
    unsent = outcome.state == 'not_sent' and not outcome.sent
    try:
        Run.objects.filter(pk=run.pk, state=Run.SENDING).update(
            state=Run.NOT_SENT if unsent else Run.UNKNOWN, sent=bool(outcome.sent),
            http_status=outcome.http_status, finished_at=timezone.now(),
            error='Nothing was sent; its record could not be written (logged).' if unsent else UNRECORDED_MESSAGE)
    except Exception:  # noqa: BLE001 - logged
        log.exception('coding run %s could not be settled after its outcome failed to record', run.pk)


# This process's sends holding a provider slot (MONEY-4): never more than CONCURRENT_DOCUMENTS, whatever happens to the
# database sessions that hold the slots' locks.
_SENDS_LOCK = threading.Lock()
_sends_in_flight = 0


def _take_slot() -> int:
    """One of the N provider slots, taken without waiting; Requeue when none is free. A slot is held twice: in this
    process's count of its sends in flight, and as a session lock of this thread's database connection
    (PROVIDER_LOCK_KEY + 0 .. N-1), which keeps another worker process out while the session lives.

    MONEY-4 (fixed within the process, bounded across processes): when a session ends mid-send - a database restart, a
    terminated backend - its lock goes with it while the send goes on. The count still holds the slot, so no other send
    of this process takes it until the send ends, and the run records the lost lock (scope.slot_lost). Another process
    could take the lock meanwhile; one worker process runs (the installer's invariant), and every process's own count
    keeps its sends at N whatever the locks do."""
    global _sends_in_flight
    limit = int(settings.CONCURRENT_DOCUMENTS)
    with _SENDS_LOCK:
        if _sends_in_flight >= limit:
            raise Requeue('every provider slot is in use')
        _sends_in_flight += 1
    try:
        with connection.cursor() as cursor:
            for index in range(limit):
                cursor.execute('SELECT pg_try_advisory_lock(%s)', [PROVIDER_LOCK_KEY + index])
                if cursor.fetchone()[0]:
                    return index
    except BaseException:
        _uncount_send()
        raise
    _uncount_send()
    raise Requeue('every provider slot is in use')


def _uncount_send():
    global _sends_in_flight
    with _SENDS_LOCK:
        _sends_in_flight = max(_sends_in_flight - 1, 0)


def _release_slot(index: int) -> bool:
    """Give slot ``index`` back - its session lock, then this process's count - and say whether the lock was still
    held: False when the database session that held it ended during the send (logged; the run records it)."""
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT pg_advisory_unlock(%s)', [PROVIDER_LOCK_KEY + index])
            held = bool(cursor.fetchone()[0])
    except Exception:  # noqa: BLE001 - the session that held the lock ended, and the lock with it
        log.exception('provider slot %s could not be released: the database session that held it ended during the '
                      'send', index)
        held = False
    else:
        if not held:
            log.error('provider slot %s was no longer held when its send ended: the database session that held it '
                      'ended during the send', index)
    finally:
        _uncount_send()
    return held


def _fresh_connection():
    """After a send of up to many minutes, a connection that broke or outlived its age is replaced before the outcome
    is written (never inside a transaction, where Django keeps the connection)."""
    if not connection.in_atomic_block:
        connection.close_if_unusable_or_obsolete()


def stage_date(job):
    """The bulk upload's date stage (studio.bulk.stage_date): a document's date of service read before its round 1 is
    made. Nothing of the coding stage is used or changed."""
    from . import bulk  # here: studio.bulk imports this module

    return bulk.stage_date(job)


STAGES = {CODE: stage_code, DATE: stage_date}


# --- the worker --------------------------------------------------------------------------------------------------------

# The jobs this process's threads are running now, never swept: job id -> how many threads are inside a _live block for
# it. A count, not a set (money-live-handoff-double-checker, FIX-SPEC-2 section 6): a job queued again (no free provider
# slot) is saved QUEUED while the thread that queued it is still inside its block (it sleeps REQUEUE_SECONDS there), so
# another thread can claim and run the job meanwhile; the first thread leaving must not unmark the job the second still
# runs, or the stale sweep would take it for dead, cancel its round and offer a Resume that pays for the checker again.
_LIVE: dict = {}
_LIVE_LOCK = threading.Lock()


@contextlib.contextmanager
def _live(job_id):
    with _LIVE_LOCK:
        _LIVE[job_id] = _LIVE.get(job_id, 0) + 1
    try:
        yield
    finally:
        with _LIVE_LOCK:
            left = _LIVE.get(job_id, 0) - 1
            if left > 0:
                _LIVE[job_id] = left
            else:
                _LIVE.pop(job_id, None)


def _live_ids() -> set:
    with _LIVE_LOCK:
        return set(_LIVE)


def _cancel_queued_round(job):
    """A code job cancelled before it ran leaves its round cancelled (resumable), never queued with nothing to run."""
    if job.kind != CODE:
        return
    round_ = _job_round(job)
    if round_ is not None and round_.state in (Round.QUEUED, Round.RUNNING):
        _update_round(round_, state=Round.CANCELLED, finished_at=timezone.now())


def _practice_running():
    """How many jobs of the outer job's practice are running now (0 for none): the claim's first key (the bulk
    upload's queue rule), so a practice with many queued documents - a batch of a hundred - never keeps another
    practice's documents waiting behind all of them: the next free thread takes the oldest job of the practice with
    the fewest running, and within one practice the order stays the oldest first."""
    running = (Job.objects.filter(state=Job.RUNNING, encounter__workspace_id=OuterRef('encounter__workspace_id'))
               .order_by().values('encounter__workspace_id').annotate(count=Count('pk')).values('count')[:1])
    return Coalesce(Subquery(running), 0)


def _bulk_work():
    """1 for a job of the bulk upload's own work - a date read, or the first round of a document of a batch (one with
    no round after its first, and no Resume: a later round, or a Resume, is a person's own request; so is what a person
    asked from a document's own card, CARD_KEY - the lead's D652 (2)) - else 0: the
    claim's second key (REFUTE-2's Q1: a colleague's single upload waited 95 minutes behind its own practice's
    confirmed batch of 200), so within one practice a single upload, and any round a person asks for, is taken before
    the practice's batch work, which keeps its own order, the oldest first."""
    later = Round.objects.filter(encounter_id=OuterRef('encounter_id'), number__gt=1)
    own = ~Q(encounter__user_values__has_key=CARD_KEY)
    return Case(When(Q(kind=DATE) & own, then=Value(1)),
                When(Q(encounter__user_values__has_key=BATCH_KEY) & ~Exists(later)
                     & ~Q(idempotency_key__contains=':resume:') & own, then=Value(1)),
                default=Value(0), output_field=IntegerField())


def _batch_running():
    """How many jobs of the outer job's batch are running now (0 for a job of no batch): the claim's third key (REFUTE-3's
    Q3-W1: within one practice every person's batch work was one line, oldest first, so a colleague's one-file batch
    waited behind another colleague's batch of 200 - 142 minutes for its round), so within a practice's batch work the
    batch with the fewest jobs running is taken first, and within one batch the order stays the oldest first."""
    running = (Job.objects.filter(state=Job.RUNNING, **{f'encounter__user_values__{BATCH_KEY}': OuterRef(
        f'encounter__user_values__{BATCH_KEY}')}).order_by().values('state').annotate(count=Count('pk'))
               .values('count')[:1])
    return Coalesce(Subquery(running), 0)


def claim_next():
    """Claim the next runnable job of a kind this worker runs - the oldest job of the practice with the fewest jobs
    running (_practice_running), a practice's batch work after its other work (_bulk_work), and among its batches the
    one with the fewest running (_batch_running) - expiring or cancelling as needed. Only the job's own row is locked."""
    with transaction.atomic():
        job = (Job.objects.select_for_update(skip_locked=True, of=('self',))
               .filter(state=Job.QUEUED, kind__in=list(STAGES))
               .annotate(practice_running=_practice_running(), bulk_work=_bulk_work(), batch_running=_batch_running())
               .order_by('practice_running', 'bulk_work', 'batch_running', 'created_at').first())
        if job is None:
            return None
        now = timezone.now()
        if job.stop_requested_at or is_stopped(job.encounter_id):
            job.state, job.error, job.finished_at = Job.CANCELLED, 'Stopped before it started.', now
            _cancel_queued_round(job)
        elif _closed_for(job.encounter_id):  # release 1, D1: a closed practice's queued coding never starts
            job.state, job.error, job.finished_at = Job.CANCELLED, CLOSED_JOB_ERROR, now
            _cancel_queued_round(job)
        elif job.deadline_at < now:
            job.state, job.error, job.finished_at = (Job.CANCELLED, 'The stage expired before it could start; resume '
                                                     'to run it.', now)
            _cancel_queued_round(job)
        else:
            job.state, job.started_at = Job.RUNNING, now
            job.attempts += 1
        job.save(update_fields=['state', 'error', 'started_at', 'finished_at', 'attempts'])
        return job


def run_job(job):
    if job.state != Job.RUNNING:
        state.refresh(job.encounter)
        return job
    handler = STAGES[job.kind]
    try:
        job.result = handler(job) or {}
        job.state = Job.SUCCEEDED
    except Requeue as exc:
        job.state, job.started_at = Job.QUEUED, None
        job.attempts = max(job.attempts - 1, 0)
        job.result = {'requeued': str(exc)}
    except StageCancelled as exc:
        job.state, job.error = Job.CANCELLED, str(exc)
    except StageFailure as exc:
        job.state, job.error = Job.FAILED, str(exc)
    except Exception:  # noqa: BLE001 - recorded, never shown with internals
        log.exception('stage %s failed for job %s', job.kind, job.pk)
        job.state, job.error = Job.FAILED, f'The {job.kind} stage failed unexpectedly; the error was logged.'
    if job.state != Job.QUEUED:
        job.finished_at = timezone.now()
    # Only the columns the worker owns: a Stop recorded on this row meanwhile must survive.
    job.save(update_fields=['state', 'started_at', 'attempts', 'result', 'error', 'finished_at'])
    if job.state == Job.QUEUED:
        time.sleep(REQUEUE_SECONDS)
    state.refresh(job.encounter)
    return job


def may_have_reached_vendor(runs):
    """The runs of ``runs`` (a ProviderRun queryset) that may have reached the vendor if left sending: those that call
    one (a replay's endpoint is '')."""
    return runs.exclude(endpoint='')


def stale_threshold(kind) -> int:
    """How long a running job of ``kind`` no thread of this process runs is given before a sweep (mark_stale: the
    periodic one and every startup sweep that reads an age) takes it for dead: a code job's CODE_STALE_SECONDS - or,
    while settings.QUOTE_CHECK is on, CODE_STALE_SECONDS_QUOTE_CHECK (release 4.7; the refutation's R47-ID-4: the quote
    check's one more send counted only when a round can make it; the switch read through studio.quotecheck.mode, its
    one reader) -; any other kind's settings.STALE_RUNNING_SECONDS_BY_KIND, else settings.STALE_RUNNING_SECONDS."""
    if kind == CODE:
        from . import quotecheck  # here: studio.quotecheck imports this module

        return CODE_STALE_SECONDS_QUOTE_CHECK if quotecheck.mode() == quotecheck.ON else CODE_STALE_SECONDS
    return int(getattr(settings, 'STALE_RUNNING_SECONDS_BY_KIND', {}).get(kind, settings.STALE_RUNNING_SECONDS))


def _settle_in_flight(runs) -> int:
    """Settle the sends of ``runs`` whose stage no longer runs: one still sending becomes UNKNOWN (it may have reached
    the vendor: sent when it called one); a reservation never marked sending - nothing of it was sent, the mark is
    written before any network I/O - becomes NOT_SENT. Returns how many were sending."""
    sending = list(runs.filter(state=Run.SENDING))
    for run in sending:
        run.state, run.error, run.finished_at = (Run.UNKNOWN, 'The worker stopped while the request was in flight.',
                                                 timezone.now())
        run.sent = run.sent or bool(run.endpoint)
        run.save(update_fields=['state', 'error', 'finished_at', 'sent'])
    runs.filter(state=Run.RESERVED).update(state=Run.NOT_SENT, error='The worker stopped before sending.',
                                           finished_at=timezone.now())
    return len(sending)


def abandoned_outcome(round_) -> str:
    """How ``round_`` ends when its stage ended without settling it (a dead worker, a lost database session, a close):
    the failure kind the stage itself would have ended it with, or '' when nothing it sent is unsettled (MONEY-2). For
    each send in turn - the reader, then the checker - one that succeeded is reused by a Resume; otherwise the send's
    newest run decides: still sending, or unknown with no operator's reconcile, is UNKNOWN (it may have reached the
    vendor and is never sent again by itself); failed - answered and billed, or refused - is that run's own kind;
    not sent, cancelled, or an unknown an operator reconciled leaves nothing unsettled. Settle the sends in flight first
    (_settle_in_flight). Release 3 (R3-11): the deciding sends only (DECIDING_PURPOSES) - the round's codes and questions
    are the reader's and the checker's, so an answer run never decides how the round ends: a round whose two coder
    reads succeeded is cancelled for a Resume that reuses them, whatever its answer runs' outcomes (rule 6 then skips the
    search, and the Resume sends nothing again)."""
    runs = list(Run.objects.filter(purpose__in=DECIDING_PURPOSES, scope__round=str(round_.pk))
                .order_by('created_at', 'pk'))
    for purpose in DECIDING_PURPOSES:
        sent = [run for run in runs if run.purpose == purpose]
        if any(run.state == Run.SUCCEEDED for run in sent):
            continue
        if not sent:
            return ''
        newest = sent[-1]
        if newest.state == Run.SENDING or (newest.state == Run.UNKNOWN and newest.reconciled_at is None):
            return UNKNOWN
        if newest.state == Run.FAILED:
            return (newest.scope or {}).get('failure_kind') or FAILED
        return ''
    return ''


def _document_of(revision):
    """What the API refusal's sentence needs of ``revision``'s document (failure_text): its kind."""
    if revision.kind == models.SourceRevision.PASTE:
        return SimpleNamespace(kind='paste')
    media_type = getattr(revision.source_file, 'media_type', None)
    return SimpleNamespace(kind=fable_document.KINDS.get(media_type, ''))  # release 4.6: every kind (KINDS)


def _abandoned_fields(round_, kind) -> dict:
    """``round_``'s columns once its stage ended without settling it: failed with ``kind`` and the sentence the stage
    would have written, or - no kind - cancelled, for a Resume that reuses its paid reads."""
    if kind:
        return {'state': Round.FAILED, 'failure_kind': kind, 'error': failure_text(kind, _document_of(round_.revision)),
                'finished_at': timezone.now()}
    return {'state': Round.CANCELLED, 'finished_at': timezone.now()}


def mark_stale(*, startup=False):
    """Settle jobs a dead thread or process left 'running'; a send in flight becomes UNKNOWN, never resent.

    A job one of this process's threads runs is never swept. ``startup``: the worker's own first sweep, which settles
    every other RUNNING job whatever its age (one worker process runs: the installer stops the old one first);
    otherwise a job is swept once older than its kind's threshold. A code job's round is settled as its stage would
    have settled it (abandoned_outcome): failed as unknown while a send of it may have reached the vendor with no
    outcome known, failed with a send's own kind when a send of it failed, and only when nothing it sent is unsettled
    cancelled, for a Resume, which reuses the round's paid reads."""
    now = timezone.now()
    live = _live_ids()
    for job in Job.objects.filter(state=Job.RUNNING).order_by('started_at', 'pk'):
        if job.pk in live:
            continue
        if not startup and (job.started_at is None
                            or job.started_at >= now - timedelta(seconds=stale_threshold(job.kind))):
            continue
        with transaction.atomic():
            round_ = _job_round(job) if job.kind == CODE else None
            if round_ is not None:
                runs = Run.objects.filter(purpose__in=PURPOSES, scope__round=str(round_.pk))
            else:
                runs = Run.objects.filter(revision_id=job.revision_id, created_at__gte=job.started_at or now)
            sending = _settle_in_flight(runs)
            kind = abandoned_outcome(round_) if round_ is not None else (UNKNOWN if sending else '')
            if kind == UNKNOWN:
                job.state, job.error = Job.UNKNOWN, (
                    'The worker stopped while this stage was sending.' if sending else
                    'The worker stopped after a send of this stage ended with an unknown outcome, before its round was '
                    'written.')
            elif kind:
                job.state, job.error = Job.FAILED, (f'The worker stopped after a send of this stage failed ({kind}), '
                                                    'before its round was written.')
            else:
                job.state, job.error = (Job.CANCELLED, 'The worker stopped while this stage was running; resume to run '
                                        'it again.')
            if round_ is not None and round_.state in (Round.QUEUED, Round.RUNNING):
                _update_round(round_, **_abandoned_fields(round_, kind))
            job.finished_at = timezone.now()
            job.save(update_fields=['state', 'error', 'finished_at'])
        state.refresh(job.encounter)
    # A run left 'sending' or 'reserved' by a stage that no longer runs - its outcome never recorded - is settled like a
    # dead worker's. Its own stage, were it running, started before it.
    cutoff = now - timedelta(seconds=settings.STALE_RUNNING_SECONDS)
    for found, settled_state, message in ((Run.SENDING, Run.UNKNOWN, ORPHANED_SENDING_MESSAGE),
                                          (Run.RESERVED, Run.NOT_SENT, ORPHANED_RESERVATION_MESSAGE)):
        for run in Run.objects.filter(state=found, created_at__lt=cutoff):
            if Job.objects.filter(encounter_id=run.encounter_id, state=Job.RUNNING,
                                  started_at__lte=run.created_at).exists():
                continue
            changed = Run.objects.filter(pk=run.pk, state=found).update(
                state=settled_state, error=message, finished_at=timezone.now(),
                sent=run.sent or (found == Run.SENDING and bool(run.endpoint)))
            if changed:
                state.refresh(run.encounter)
    # A round left queued or running with no job of its encounter queued or running - its stage ended without settling
    # it, on a database error say - is settled as that stage would have settled it (abandoned_outcome), under the
    # encounter's lock: failed when a send of it is unsettled, else cancelled so a Resume can continue it (never left
    # processing for good).
    for round_ in Round.objects.filter(state__in=(Round.QUEUED, Round.RUNNING), created_at__lt=cutoff):
        with transaction.atomic():
            if busy(_locked(round_.encounter)):
                continue
            _settle_in_flight(Run.objects.filter(purpose__in=PURPOSES, scope__round=str(round_.pk)))
            changed = Round.objects.filter(pk=round_.pk, state__in=(Round.QUEUED, Round.RUNNING)).update(
                **_abandoned_fields(round_, abandoned_outcome(round_)))
        if changed:
            state.refresh(round_.encounter)


def remove_stale_work_dirs(*, older_than=None, root=None) -> int:
    """A worker killed mid-conversion (or mid-extraction, before this pipeline) can leave its child's work directory,
    and so can a conversion whose child was killed at its time limit. ``older_than`` (seconds): only directories whose
    last change is at least that old - the hourly clean-up beside running conversions (release 1, D3), each of which
    lasts at most fable.document.CONVERT_SECONDS; None removes every one, as at the worker's start, when nothing
    converts. ``root``: the folder holding them (the system's temporary folder by default). A symbolic link is never
    followed or removed. The number of directories removed."""
    import shutil
    import tempfile
    from pathlib import Path

    cutoff = None if older_than is None else time.time() - older_than
    removed = 0
    for prefix in (fable_document.WORK_PREFIX, 'cpt-ingest-'):
        for path in Path(root or tempfile.gettempdir()).glob(f'{prefix}*'):
            if not path.is_dir() or path.is_symlink():
                continue
            if cutoff is not None:
                try:
                    if path.lstat().st_mtime > cutoff:
                        continue
                except FileNotFoundError:
                    continue
            shutil.rmtree(path, ignore_errors=True)
            removed += not path.exists()
    return removed


# The worker process beats every HEARTBEAT_SECONDS from a thread of its own; a beat older than WORKER_SILENT_SECONDS,
# while a document waits on processing, reads as processing paused.
HEARTBEAT_SECONDS = 30
WORKER_SILENT_SECONDS = 120
WORKER_NAME = 'worker'


def beat(*, name=WORKER_NAME, now=None):
    """Record one heartbeat of this worker process (models.WorkerBeat). Never raises."""
    import os

    try:
        models.WorkerBeat.objects.update_or_create(name=name, defaults={
            'beat_at': now or timezone.now(), 'revision': str(settings.RELEASE_SHA)[:64], 'pid': os.getpid()})
    except Exception:  # noqa: BLE001 - logged; the next beat tries again
        log.exception('the worker heartbeat could not be recorded')


def start_heartbeat(should_stop, *, interval=HEARTBEAT_SECONDS):
    """A daemon thread that beats every ``interval`` seconds until ``should_stop()``; its database connection is
    closed when it ends. Returns the thread."""
    def loop():
        try:
            while not should_stop():
                beat()
                for _ in range(int(interval * 10)):
                    if should_stop():
                        break
                    time.sleep(0.1)
        finally:
            connection.close()
    thread = threading.Thread(target=loop, name='cpt-studio-heartbeat', daemon=True)
    thread.start()
    return thread


def worker_responding(*, now=None, name=WORKER_NAME):
    """True when the worker beat within WORKER_SILENT_SECONDS, False when its newest beat is older, None when no beat
    was ever recorded."""
    row = models.WorkerBeat.objects.filter(name=name).first()
    if row is None:
        return None
    return (now or timezone.now()) - row.beat_at <= timedelta(seconds=WORKER_SILENT_SECONDS)


def _thread_count(threads=None) -> int:
    return max(1, int(threads or settings.CONCURRENT_DOCUMENTS))


def _worker_thread(should_stop, poll_seconds, *, drain=False):
    """One worker thread: claim and run jobs on its own database connection until ``should_stop()`` (or, draining,
    until nothing is queued)."""
    try:
        while not should_stop():
            try:
                close_old_connections()
                job = claim_next()
                if job is None:
                    if drain:
                        return
                    time.sleep(poll_seconds)
                    continue
                with _live(job.pk):
                    run_job(job)
            except Exception:  # noqa: BLE001 - logged; the thread goes on with a new connection
                log.exception('a worker thread met an unexpected error')
                connection.close()
                time.sleep(poll_seconds)
    finally:
        connection.close()


def _run_threads(target, count, *, while_waiting=None, should_stop=None):
    pool = [threading.Thread(target=target, name=f'cpt-studio-coder-{index}') for index in range(count)]
    for thread in pool:
        thread.start()
    try:
        for thread in pool:
            while thread.is_alive():
                thread.join(timeout=1.0)
                if while_waiting is not None and not should_stop():
                    while_waiting()
    finally:
        for thread in pool:
            thread.join()


def _maintain(state, clock):
    """The maintenance part of the worker's tick (release 1, D3; studio.maintenance.tick): the hourly clean-up of stale
    conversion folders, and the daily maintenance and the weekly check of stored originals when they are due, under a
    Postgres advisory lock. A failure is logged and never stops the worker; the next tick tries again."""
    from . import maintenance  # here, not at the top: maintenance reads this module

    try:
        maintenance.tick(state, clock=clock)
    except Exception:  # noqa: BLE001 - logged; the next tick tries again
        log.exception('the maintenance tick failed')
        connection.close()


def work(should_stop, *, poll_seconds=1.0, threads=None, clock=time.monotonic):
    """The worker: the startup sweep, then CPT_STUDIO_CONCURRENT_DOCUMENTS threads claiming and running jobs until
    ``should_stop()`` (each finishes its current job first); the main thread sweeps every STALE_SWEEP_SECONDS, and then
    runs the maintenance that is due (_maintain). Release 3 (D-X-57): ``should_stop`` is held as this process's stop
    signal while it runs (worker_stop_signal), so a job running when the worker is asked to stop sends no answer send."""
    with worker_stop_signal(should_stop):
        remove_stale_work_dirs()
        mark_stale(startup=True)
        swept = {'at': clock()}
        maintained = {}

        def sweep():
            if clock() - swept['at'] >= STALE_SWEEP_SECONDS:
                try:
                    mark_stale()
                except Exception:  # noqa: BLE001 - logged; the next sweep tries again
                    log.exception('the stale sweep failed')
                    connection.close()
                _maintain(maintained, clock)
                swept['at'] = clock()
        try:
            _run_threads(lambda: _worker_thread(should_stop, poll_seconds), _thread_count(threads),
                         while_waiting=sweep, should_stop=should_stop)
        finally:
            connection.close()


def drain(should_stop, *, threads=None, poll_seconds=1.0):
    """Process queued jobs with the worker's threads until none is left (``run_worker --once``); ``should_stop`` is held
    as this process's stop signal meanwhile (release 3, D-X-57: worker_stop_signal)."""
    with worker_stop_signal(should_stop):
        _run_threads(lambda: _worker_thread(should_stop, poll_seconds, drain=True), _thread_count(threads))
