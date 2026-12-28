"""The bulk upload (owner's request of 2026-12-02; the lead's design, STATE.md 2026-12-02T06:55Z): a practice's member
uploads many PDFs at once, and each file's date of service is read BEFORE it is coded - the date picks the code-set
release - by agents, so that a batch of a hundred needs no person for its dates (the owner's decision D566 of
2026-12-03: "if a person uplaod like 100 files how could he or she apply all the dates i want all being autoamted with
agents").

Every file is an ordinary upload: POST /api/encounters with the batch's id (studio.api.encounters), through every rule
of the one-file upload - an owner's or reviewer's, the synthetic attestation, a PDF at most MAX_UPLOAD_BYTES whose name
and first bytes agree, the practice open, the attempt's key, and billing's admission and billable row
(studio.intake.create_encounter: under enforce a refused upload stores nothing, and the page stops the batch there and
names every file not uploaded). What differs is its first step: it is made without a coding round, in state READING,
with a date job (DATE_JOB) in place of round 1's code job, and its insurance as the batch gave it ("the same for all",
or per file; 'unknown' for not sure).

The worker's date stage (stage_date, studio.jobs.STAGES; the rule is studio.dates', the owner's D566, D567 and D568):
three reads by Fable, the coder's own model, through the coder's own provider path and request shape - A, the text read
(its quote checked against the PDF's own text); B, the page read (the same PDF as a person sees it printed: what the
text leaves out); C, the referee, only when A and B do not settle it - each under studio.jobs' send discipline (a
member's Stop, a standing hold, the document's spending ceiling from the API's token count with the count's own audit
row first, a provider slot, the run reserved before any network I/O), each a ProviderRun of its own purpose
(dates.PURPOSES), counted on the console's Spending page, audited and never sent twice. The date settles with no person
when A and B agree on a plausible date B names this encounter's (source AGREED), or when C is sure of a plausible date A
or B gave (source REFEREE); else the document waits in NEEDS_DATE for a person's one click (confirm): C's pick the
first date to pick (never filled in: the lead's D799), A's and B's beside it, a typed date always, Don't code it - on
the document's own page, one document at a
time (the lead's D630: its "Needs your date" card; bulk.js).
Settling writes Encounter.user_values' service_date (the upload's own key: every round's context reads it) and
DATE_READ_KEY (where it came from: the source, the reads that agreed, the words that state the date, never shown to
anyone but the practice), then starts round 1 (trigger upload) inside billing.restart_guard - the account first, then
the document - so a document billing would refuse to start waits with its date found, for the person. A settled date
is corrected later on its document (release 3's date correction, a free later round under billing: R4-2).

The batch (the lead's ruling D555, X1 and X3; the owner's default of 2026-12-03 for its limit; REFUTE-2's K1 and
P-PERSON): a batch is bound to the practice it was started in and to the person who started it - each file names the
practice, and is stored there under the member's active membership of it, as an owner or a reviewer, or refused
(studio.api._batch_membership; intake reads that membership again under its row lock), never in another practice, and
never into another person's batch; a file a batch already holds (the same bytes) is answered as already uploaded, with
no second document, hold, coding or charge (intake); and batch files have their own limits (the owner's D636,
superseding the default told under D555) - at most settings.BULK_FILES_PER_BATCH files a batch (20 to start; 50 planned,
by the one setting), and one batch at a time a person until it finishes: any file of a batch is refused while another
batch of theirs, in any practice, still has its own work running (running: read in intake under the person's account
lock, whatever the files carry - REFUTE-10's R10S-2, REFUTE-11's R11S-4) - while a single upload keeps D8's 30 per 10
minutes. A batch held for a paused reading is read again in its turn once reading resumes: while no other batch of its
person's runs, and no newer one of theirs may still be sent (read_held_again, sending: REFUTE-12's R12S-1). The
batch's own work - its date reads, and its documents' first rounds - waits in the queue up to BULK_QUEUE_DEADLINE,
behind a practice's other work (studio.jobs.claim_next: REFUTE-2's Q1); what a person asks of one document since -
from its card, a later round, a Resume - is that document's own (CARD_KEY; the lead's D652 (2)).

A person's acts (confirm): a date for a document in NEEDS_DATE (settled, source 'person', round 1 started under the
guard), or leaving it out (LEFT_OUT: never coded unless brought back; its LEFT_OUT_EVENT audit row ends its billing hold
- billing holds a billable document with no round from its upload while its latest such row is not a leave-out), or
bringing a left-out one back (bring_back, the lead's D820: NEEDS_DATE again, its card reopened empty, never read or coded
by itself after it; its BROUGHT_BACK_EVENT row restores the hold). A person, never an automated account (REFUTE-2's A1:
studio.bulk_api refuses one). A document in READING with no date job left to run it (a Stop, an expired
queue, a closed practice, a dead worker) is moved to NEEDS_DATE by the sweep (studio.maintenance's tick) and by the next
read of the list.

Every act and reading writes an audit row of ids and fixed words - never a date or a word of the note. Nothing here
reads a code, changes a round or touches the coding path's own rules (studio.jobs' coding and studio.fable are
unchanged: the reads use their primitives as they are).
"""
from __future__ import annotations

import logging
import uuid
from datetime import date as dt_date, datetime, timedelta, timezone as dt_timezone
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.db.models import BooleanField, Count, Exists, ExpressionWrapper, Max, Min, OuterRef, Q
from django.db.models.fields.json import KT
from django.utils import timezone

from dictation import printzone

from . import audit, billing, dates, jobs, models, rate, state, zones
from .fable import BUSY, DECLINED, DOCUMENT, FAILED, HOLD, STORAGE, TOO_LONG, UNAVAILABLE, UNKNOWN
from .storage import OriginalCorrupted, StoreKeyUnavailable, read_own_original

log = logging.getLogger(__name__)

Encounter, Job, Run, Round = models.Encounter, models.Job, models.ProviderRun, models.CodingRound

# The states of a bulk document before its round 1 (Encounter.state of a document with no coding round; studio.state
# keeps a no-round document's stored state). Labels as the customer reads them.
READING, NEEDS_DATE, LEFT_OUT = 'reading_date', 'needs_date', 'left_out'
STATES = (READING, NEEDS_DATE, LEFT_OUT)
WAITING = (READING, NEEDS_DATE)  # what the practice's list of bulk documents shows (pending)
LABELS = {READING: 'Reading the date of service', NEEDS_DATE: 'Date of service needed', LEFT_OUT: 'Left out: not coded'}
MESSAGES = {
    READING: 'The date of service is being read from the note. Coding starts as soon as it is known.',
    # the lead's D630: a date the readings could not settle is given on the document's own page, never in a list
    NEEDS_DATE: ('The date of service could not be read from this note for certain. A person who reviews in this '
                 'practice gives it on this page, under Needs your date; coding starts once they do.'),
    # the lead's D820 (5): Bring it back on its page is the way to code it, beside uploading it again (BRK-4)
    LEFT_OUT: ('This file was left out when its date of service was asked for, so it is not coded. A person who reviews '
               'in this practice can bring it back on this page to code it, or upload it again.'),
}
BLOCKERS = {READING: 'The coding review has not started: the date of service is being read.',
            NEEDS_DATE: 'The coding review has not started: the date of service must be confirmed first.',
            LEFT_OUT: 'This file was left out, so it is not coded: bring it back on this page to code it, or upload it again.'}
# ... the left-out one said of whoever does it to every reader but a person who reviews in the practice: neither act is a
# viewer's, and an automated account's bring-back is refused (the lead's D836 (C), R19S-2; R13-PAGE-5's rule)
LEFT_OUT_OTHERS_BLOCKER = ('This file was left out, so it is not coded: a person who reviews in this practice can bring it '
                           'back on its page to code it, or upload it again.')
# ... and a waiting or held file's in a closed practice: the closed practice's own sentence - its date is refused there
# (the lead's D836 (C), R19S-1: "must be confirmed first" was served while confirming it was refused)
NEEDS_DATE_CLOSED_BLOCKER = 'The coding review has not started: this practice is closed, so no coding can be started.'
# ... and in a closed practice, where a bring-back and an upload are refused (the lead's D827 (E), R18S-1 and
# R18-PAGEMERGE-2: the page told the person to do both): what is true there - it was left out, the practice is closed
LEFT_OUT_CLOSED_MESSAGE = ('This file was left out when its date of service was asked for, so it is not coded. '
                           + jobs.CLOSED_MESSAGE)
LEFT_OUT_CLOSED_BLOCKER = 'This file was left out, so it is not coded. This practice is closed.'
# ... and while a live document of its bytes stands, where a bring-back is refused 'duplicate' (my own attack on repair 18,
# R18S-1's class): the file is there again, that document the one to open
LEFT_OUT_COPY_MESSAGE = ('This file was left out when its date of service was asked for, so it is not coded. It is among '
                         'this practice\'s documents again, as another document: open that document to see where it stands.')
LEFT_OUT_COPY_BLOCKER = ('This file was left out, so it is not coded: it is among this practice\'s documents again, as '
                         'another document.')
# a document held for a paused reading (held): read again by itself once reading resumes, and coded if the readings
# settle it - said so, and its Stop offered (REFUTE-4's R4-MONEY-1: it said coding waited for the person, and nothing
# could stop it)
# (read again by itself once reading dates resumes, in its turn - a batch's own file while no other batch of its
# uploader's runs or may still be sent, the newest batch first; one a person took over from its card at once
# (read_held_again): REFUTE-12's R12-PAGE-4, the turn true of both; the card's Don't code it is its stop: the page
# offers no other act beside the card, the lead's D652 (1)) - said of whoever does it, as every waiting document's
# words are: a viewer and an automated account read it too, and have no card (REFUTE-13's R13-PAGE-5)
HELD_MESSAGE = ('The date of service of this document is read again by itself, in its turn, once reading dates resumes '
                'on this installation, and its coding starts if the readings settle it. To keep that from happening, '
                'a person who reviews in this practice gives its date, or chooses Don\'t code it, under Needs your '
                'date.')
HELD_BLOCKER = 'The coding review has not started: the date of service waits to be read again.'
# a file whose date reading the person stopped (REFUTE-7's R7-READS-7)
# a date the readings settled whose coding could not start (billing refused it, or it did not start): never said not
# read (REFUTE-9's R9-CARD-7)
NOT_STARTED_MESSAGE = ('The date of service was read from this note, but its coding could not start. A person who reviews '
                       'in this practice starts it on this page, under Needs your date.')
# (said of whoever does it: REFUTE-13's R13-PAGE-5)
STOPPED_MESSAGE = ('Reading the date of service of this note was stopped. A person who reviews in this practice has it '
                   'read again, or gives its date, under Needs your date; coding starts once a date is given.')
DATE_JOB = jobs.DATE  # Job.kind of the date stage (studio.jobs.STAGES)
# a retry (Review again) of a bulk upload with no round is refused: it is coded once its date is known
RETRY_REFUSED = {READING: 'The date of service of this document is still being read. Coding starts once it is known.',
                 NEEDS_DATE: 'Give the date of service of this document first, under Needs your date.',
                 LEFT_OUT: 'This file was left out, so it is not coded. Bring it back on its page to code it, or upload it again.'}
# ... said to an automated account (one holding the reviewer role reaches the retry) of whoever does it: it can neither
# give a date nor bring a file back (the lead's D836 (C), R19S-2 - and my own attack: "give the date" was told to it too)
RETRY_OTHERS = {**RETRY_REFUSED,
                NEEDS_DATE: 'A person who reviews in this practice gives the date of service of this document first, under Needs your date.',
                LEFT_OUT: ('This file was left out, so it is not coded. A person who reviews in this practice can bring it back on '
                           'its page to code it, or upload it again.')}
# ... and a file held for a paused reading (held), to every reader: what the server then does - it is read again by itself
# once reading resumes, never waiting for a person's date "first" (the lead's D840 (C), REFUTE-20's R20S-1)
RETRY_HELD = ('The date of service of this document is read again by itself once reading dates resumes, and its coding '
              'starts if the readings settle it.')
DATE_READER, DATE_VIEWER, DATE_REFEREE = dates.DATE_READER, dates.DATE_VIEWER, dates.DATE_REFEREE  # the three reads
DATE_PURPOSES = dates.PURPOSES
READS = {'a': DATE_READER, 'b': DATE_VIEWER, 'c': DATE_REFEREE}
BATCH_KEY, DATE_READ_KEY = jobs.BATCH_KEY, 'date_read'  # Encounter.user_values keys of a bulk document - the second
# of a single upload's too, where its specialty check's reads settled the date nobody typed (studio.specialty)
CARD_KEY = jobs.CARD_KEY  # ... and of one a person acted on from its own card: its work since is its own (D652 (2))
# the largest page a browser's JSON holds exactly (Number.MAX_SAFE_INTEGER): a page above it is served as none, so the
# card's seen comes back as it went (REFUTE-11's R11-CARD-3: every press of its card was refused 'changed', for good)
MAX_PAGE = 2 ** 53 - 1
# where a settled date came from: reads A and B agreeing, the referee siding with one of them, or a person
AGREED, REFEREE, PERSON = 'agreed', 'referee', 'person'
SOURCES = (AGREED, REFEREE, PERSON)
# How a person's date was chosen on the document's card, as its page sends it (the lead's D809 (3), D802): typed in
# the box, their own typed date picked again (the card's "Your date"), the readings' suggestion, a reading's date -
# recorded with the date beside the person and the version of the read it was chosen against (settle)
CHOSEN = ('typed', 'own', 'suggested', 'reading')
# The record of the press that sends a person's date, which the card sends beside it (the lead's D813 (4)): the draw of
# the card it was sent from and the draw the date entered the box in - a draw is one drawing of the card into the
# document page, numbered by the page from 1 in each page load: every card it draws, anew or again, takes the next number
# (bulk.js cardPart, the card's data-draw) - the milliseconds since the page last drew the card anew where it was shown
# (a page-made redraw; null: a route drew the card) and since a chip last filled the box (null: none did), the input that
# pressed (PRESS_EVENTS: a pointer's pointerup, Enter's keydown, Space's keyup, or a click with
# none of them - an assistive technology's or a script's), the pointer's kind, the key's repeat flag, and Code it's own
# text. Recorded beside how the date was chosen (settle); a send whose Code it did not name the date sent, whose date
# entered the box in another draw than the one it was sent from, or which came without its record (or how the date was
# chosen) is refused - UNCHECKED_ANSWERS, a sentence a cause (the lead's D820 Q1 (4)), nothing settled - and recorded
# (CHECK_EVENT: the record's numbers and words,
# never the date nor Code it's text, which names it), listed and counted by the operator console. Don't code it and
# Read again send the same record of their press (the lead's D817 (G): the quiet time's evidence sees them too), its
# shape held to press_shape and its numbers recorded on their own rows (LEFT_OUT_EVENT, AGAIN_EVENT) - never refused by
# press_check, which judges a date's send alone
PRESS_KEYS = ('drawn', 'entered', 'since_redraw_ms', 'since_fill_ms', 'event', 'pointer', 'repeat', 'text')
PRESS_EVENTS = ('pointerup', 'keydown', 'keyup', 'click')
PRESS_POINTERS = ('mouse', 'touch', 'pen', '')
PRESS_LIMIT = 2 ** 31 - 1  # the largest number a press's record holds
PRESS_TEXT_CHARS = 120
CHECK_EVENT = 'bulk.date_send_refused'
MONTHS = ('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec')
LEFT_OUT_EVENT = billing.LEFT_OUT_EVENT  # read by studio.billing's hold (_held_documents): it ends the hold
# a left-out document brought back by a person (bring_back, the lead's D820 Q2): its row - the press's numbers and the
# milliseconds since the leave-out, never a date nor the button's words - restores the hold (the latest of the two decides)
BROUGHT_BACK_EVENT = billing.BROUGHT_BACK_EVENT
# Encounter.user_values: how many times a person left the document out or brought it back - never reset (a read again, a
# settle, a wait replace the date record alone) and served in its date_read as ``turns``, so a card or a left-out page
# drawn before either act shows it no more: refused 'changed' (drawn_from; the lead's D820 (3), BRK-2)
TURNS_KEY = 'left_out_turns'
READ_EVENT, NEEDED_EVENT, QUEUED_EVENT = 'encounter.service_date_read', 'encounter.service_date_needed', 'bulk.date_queued'
AGAIN_EVENT = 'bulk.date_read_again'  # a document's date read again: a person's request, or a hold released
# (one read of a batch names every file it takes, and one confirm takes as many items: settings.BULK_FILES_PER_BATCH -
# the one setting, which nothing copies)
# How long the batch's own work - a date job, and a document's first round started from its date - may wait in the
# queue before it expires (studio.jobs.QUEUE_DEADLINE, 120 minutes, is a single upload's): a document's date stage of up
# to three reads and its round of coding are about 1 + 1.9 thread-minutes, so a batch of 20 is some 15 minutes on four
# threads and one of 50 some 36 - but many practices' batches share the threads (REFUTE-2's Q1: the rounds of two
# batches of 200 expired, each to be resumed by hand), so a batch's work keeps its place for a day.
BULK_QUEUE_DEADLINE = timedelta(hours=24)
# why a document waits for a person (date_read.reason): studio.dates' (dates.WAIT_REASONS: the referee unsure, or no
# read found a date), or why a read was not made or the date settled did not start - each a fixed word the page words
SEND_REASONS = ('stopped', 'hold', 'busy', 'ceiling', 'unavailable', 'unknown', 'failed', 'declined', 'too_long',
                'document', 'storage', 'not_run', 'billing', 'not_started', 'sent_before')
WAIT_REASONS = dates.WAIT_REASONS + SEND_REASONS
# a read refused for one of these sends nothing more: the next would be refused the same way
STOPPING = ('stopped', 'hold', 'unavailable', 'ceiling', 'document', 'storage')
# REFUTE-3's R3-DATE-2, Q3-T1 and Q3-R1: a document whose reads were not made, or not answered, for one of these may
# have them made again - a person's request (Read again, on the document's own page), or, for a standing hold, by itself once the
# hold is released (read_held_again, at every tick) - so a hold, an outage, a busy provider or a dead worker never hands
# a batch's dates to a person for good. A read already answered is read again as it stands (never sent again); a send
# refused before (busy, a hold's refusal, failed, declined) is sent again by that request - a person's Read again, or the
# operator's release of the hold that refused it (REFUTE-4's DATE4-1: the held re-read sent nothing, and ended its
# document for good) - never by itself (truth rule 2); a send that may have reached the vendor with no outcome known
# ('unknown') is never sent again before an operator's reconcile, as the coding path's is, the other reads made around
# it, and after the reconcile it may be read again too (REFUTE-4's DATE4-2: a Read again before the reconcile closed the
# way for good). The others - the document itself, the ceiling, an answer given - would end the same way.
READ_AGAIN = ('hold', 'busy', 'unavailable', 'failed', 'declined', 'not_run', 'stopped', 'unknown', 'sent_before')
AGAIN_KEY, HELD_KEY = 'again', 'held'  # a read-again date job's key: date:<encounter>:again|held:<uuid>
# what a Stop did (stop_document): nothing more runs for it, or a coding step already sending finishes and nothing after
# it starts - the document page's own words for its Stop (REFUTE-5's R5-READS-1: "stopped" was said of a review that
# then finished, was coded and charged)
STOP_STOPPED, STOP_STOPPING = 'stopped', 'stopping'  # never STOPPING: that name is the refusals that end a stage
STOPPING_TEXT = 'Stopping. A step that is already running finishes; nothing after it starts.'  # = app.js's toast
ERRORS = {
    # (said on the document's own card, D630: its page read again shows where it stands)
    'not_waiting': 'This document is not waiting for its date of service any more. Reload the page.',
    # a press on a card the document has changed under since it was drawn (R10A-2; the page then draws it as it stands)
    'changed': 'It changed since this card was drawn, so nothing was done. Check it again before you act.',
    # a date sent by a press its card's record cannot show as the person's choice of it on that card (D813 (4)) - one
    # sentence a cause, each beginning "Nothing was done", none saying what the card showed (the lead's D820 Q1 (4); C13)
    'unchecked_record': ('Nothing was done: this date came without the record of how it was chosen and pressed on its '
                         'card. Reload the page, then give the date again.'),
    'unchecked_text': 'Nothing was done: the words sent from Code it did not name this date. Check the date, then press Code it again.',
    'unchecked_draw': ('Nothing was done: this date was sent from another drawing of the card than the one it was entered '
                       'on. Check the date, then press Code it again.'),
    # a Bring it back of a document left out no more - another tab brought it back - in its own words (D820 (6), BRK-6)
    'not_left_out': 'This document is not left out any more, so it was not brought back. Reload the page.',
    # ... and of one whose bytes are a live document of the practice's again - one live document a file (D820 (5), BRK-4):
    # true whatever that document's state - waiting, being coded or coded - and naming no title, which a file uploaded
    # again shares with this page's own heading; the answer carries its id, which the page links (D827 (E),
    # R18-PAGEMERGE-3 (b))
    'duplicate': ('This file is among this practice\'s documents again, as another document, so this one was not brought '
                  'back.'),
    # billing's refusal of a bring-back, naming the bring-back - its own sentences speak of uploads and of retries, which
    # no left-out page offers (the lead's D827 (E), R18-MONEY-1, R18-PAGEMERGE-3 (a)) - each promise true at the file's
    # STORED price, which billing judges it at (the lead's D836 (C), R19-MONEY-1: "once uploads start again" was untrue
    # after a price cut - uploads start again at today's price): back_words
    # (each within the late words' room at no minimum font and at 16 and 18 px - measured: REPAIR-19.md)
    'back_funds': ('It was not brought back: the prepaid balance has less available than the price it was uploaded at. It '
                   'can be brought back once that much is available.'),
    'back_bill': ('It was not brought back: a monthly bill is unpaid past its due date. It can be brought back once CPT '
                  'Studio records its payment.'),
    'back_bill_prepaid': ('It was not brought back: a monthly bill is unpaid past its due date. It can be brought back once '
                          'the bill is paid and this file\'s price is available.'),
    # ... short of funds in a practice now on the monthly bill: it has no prepaid balance and is shown no available figure,
    # so neither is named - the way on one it sees happen (the lead's D840 (C), REFUTE-20's R20-PAGEMERGE-1)
    'back_funds_monthly': ('It was not brought back: the price it was uploaded at cannot be held now. It can be brought back '
                           'once CPT Studio records a payment that allows it.'),
    'date': 'Enter the date of service as a date (YYYY-MM-DD).',
    'future': 'A date of service cannot be later than today.',
    'early': 'A date of service before 2000 is not one this service codes. Check the date.',
    'shape': 'Send each item as {"id", "service_date"} or {"id", "leave_out": true}.',
    'closed': jobs.CLOSED_MESSAGE,
    'not_again': 'This date cannot be read again: enter it, or choose Don\'t code it.',
    # (one batch of a person's at a time, the newest first: read_held_again)
    'paused': ('Reading dates is paused on this installation. They are read again by themselves once it resumes, one batch '
               'of a person\'s at a time.'),
    # Read again while a hold stands, of a document the release does not read (stopped, busy, any reason but a hold):
    # nothing reads it by itself (REFUTE-6's R6-READS-1, R6-MONEY-3: the sentence above was said of them)
    'paused_again': ('Reading dates is paused on this installation, so this date was not read again. Press Read again '
                     'once reading resumes, or enter the date.'),
    'not_reading': 'This document\'s date is not being read any more. Reload the page.',
    # a Stop with nothing to stop, at every door - the document's, the batch's, the API's - in the same words (D612's
    # third principle; REFUTE-4's R4-QUEUE-2, REFUTE-5's R5-READS-5)
    'waits_for_person': ('Nothing runs for this document: it waits for its date of service. Choose Don\'t code it on its '
                         'page to end it.'),
    'nothing_to_stop': 'Nothing is running to stop.',
    'access': 'Your role in this practice no longer confirms dates, so nothing more was done.',
    # a batch's Stop whose files run where the person is no longer a member (REFUTE-6's R6-READS-3: "this practice" read
    # as the session's) - what becomes of them is not this Stop's to say (REFUTE-7's R7-READS-4: "Its files go on there"
    # was untrue where reading needs the uploader's access)
    'batch_access': ('This batch is in a practice where you are no longer a member, so it could not be stopped from '
                     'here.'),
    # a batch's Stop that reached no file: recorded all the same, so the batch takes no more files (REFUTE-7's R7-READS-3:
    # "Nothing is running to stop." was said of a Stop that ended the batch's uploads)
    'batch_nothing_running': 'Nothing of this batch was being read or coded, and it takes no more files.',
    # a batch's Stop that reached none of its files while some are read or coded at a person's request on their own
    # pages (own_work_text; REFUTE-12's R12S-3: the sentence above was said of files coded beside it)
    'batch_own_work': 'Nothing of this batch was stopped, and it takes no more files.',
    # a batch whose files are all another person's: a Stop is the person's own batch's alone (stop_batch), so it stops
    # nothing of it - said so (REFUTE-8's R8-READS-6: "nothing ... was being read" was said while its files were read)
    'batch_person': 'This batch is another person\'s, so nothing of it was stopped.',
    # a file of the batch in a practice where the person's role no longer stops it - that practice named (REFUTE-7's
    # R7-MONEY-4: "this practice" read as the session's)
    'batch_role': 'Your role in {practice} no longer lets you stop this file, so nothing more was done.',
}
CHANGED_ANSWER = {'outcome': 'refused', 'reason': 'changed', 'error': ERRORS['changed']}  # (R10A-2)
# a press on a card whose document waits for no date any more - its reading resumed, its date given or it left out
# elsewhere: named by its reason, so the card's page reads the document again and draws it as it stands, its reading
# and that reading's Stop with it (REFUTE-13's R13-CARD-3: the page read nothing, and the file was coded after its
# person chose Don't code it)
NOT_WAITING_ANSWER = {'outcome': 'refused', 'reason': 'not_waiting', 'error': ERRORS['not_waiting']}
UNCHECKED_ANSWERS = {check: {'outcome': 'refused', 'reason': 'unchecked', 'error': ERRORS[f'unchecked_{check}']}
                     for check in ('record', 'text', 'draw')}  # D813 (4), one sentence a cause (D820 Q1 (4))
NOT_LEFT_OUT_ANSWER = {'outcome': 'refused', 'reason': 'not_left_out', 'error': ERRORS['not_left_out']}  # D820 (6)


def back_words(code, encounter) -> str:
    """Billing's refusal of a bring-back of ``encounter`` (its code, billing.PAUSE_REASONS) in the bring-back's own words,
    its promise true at the file's stored price (the lead's D836 (C), R19-MONEY-1): short of funds for that price - paused
    or not - once that much is available (billing._restart_pause's prepaid rule), and in a practice now on the monthly
    bill, which has no prepaid balance, once CPT Studio records a payment that allows it (the lead's D840 (C),
    R20-PAGEMERGE-1); a bill overdue, once CPT Studio records its payment - and for a file uploaded on a prepaid balance,
    its stored price available too, the prepaid rule judging it after that."""
    document = models.BillableDocument.objects.filter(encounter_id=encounter.pk).select_related('account').first()
    if code != billing.BILL_OVERDUE:
        monthly = getattr(getattr(document, 'account', None), 'method', None) == billing.MONTHLY
        return ERRORS['back_funds_monthly' if monthly else 'back_funds']
    return ERRORS['back_bill_prepaid' if getattr(document, 'method_at_upload', None) == billing.PREPAID else 'back_bill']
# the files of a batch its Stop does not reach because a person asked for them on their own pages since - a card's act,
# a colleague's round, a Resume (the lead's D652 (2)) - and still read or coded: said, with how many, beside what the
# Stop did (REFUTE-12's R12S-3 and R12-PAGE-2: "Nothing of this batch was being read or coded" was said while they
# were, and a Stop that stopped others named none of them)
OWN_WORK_TEXT = '{files} still being read or coded, at a person\'s request on {pages}: stop {each} there.'
OWN_WORK_ROLE = ('{files} still being read or coded, at a person\'s request on {pages}; your role in {practice} no '
                 'longer lets you stop {them}.')  # (REFUTE-13's R13S-3: "stop it there" was refused 403 there)
# ... and those held for a paused reading once a person took them over from their cards: neither read nor coded, their
# pages drawing no Stop beside the card - its Don't code it ends them (the lead's D652 (1); REFUTE-14's R14-PAGE-4: they
# were said "still being read or coded ... stop it there")
OWN_HELD_TEXT = '{files} held for a paused reading, at a person\'s request on {pages}: choose Don\'t code it there to end {it}.'
# ... said to an automated account: its page draws no card - a person gives these dates - but the file's own Stop, which it
# may press (REFUTE-15's R15S-2: it was told to choose Don't code it, an act refused to it)
OWN_HELD_AGENT = '{files} held for a paused reading, at a person\'s request on {pages}: stop {each} there.'
OWN_HELD_ROLE = ('{files} held for a paused reading, at a person\'s request on {pages}; your role in {practice} no longer '
                 'lets you end {it}.')
# REFUTE-2's A1: the dates the reads could not settle are a person's to give - an automated account's confirm is refused
PERSON_CONFIRMS_TEXT = ('A person confirms these dates: they are the ones the readings could not settle. Sign in as '
                        'yourself to confirm them.')
# (each short enough to be shown whole in a file's row on a phone: the lead's D629 (10), (11))
# release 4.6 (R46-F): a batch still takes PDF files only - every file's date is read from its PDF before it is coded -
# while the one-file upload takes the other formats too (studio.storage.ALLOWED_SUFFIXES), each on its own
REFUSED_TEXT = 'Upload many takes PDF files only: upload any other file on its own.'
# the batch's own sentences (studio.api answers them): its practice, its person, its size, one at a time
BATCH_PRACTICE_TEXT = 'Upload many could not tell this batch\'s practice. Reload the page and upload again.'
BATCH_ACCESS_TEXT = ('You no longer have access to the practice this batch was started in, so no more of its files are '
                     'uploaded. The files not uploaded are listed.')
BATCH_OTHER_PRACTICE_TEXT = 'This batch was started in another practice. Choose the files again.'
BATCH_PERSON_TEXT = ('This batch was started by another person, so no file of it is uploaded under your name. Reload '
                     'the page and choose the files again to start your own batch.')
BATCH_FULL_TEXT = 'A batch takes at most {limit} files. Upload the rest as the next batch, once this one has finished.'
# one batch at a time a person until it finishes (the owner's D636): any file of another batch while a batch of theirs -
# named by its start, its practice and its files - is still being read or coded (REFUTE-10's R10S-2: every file)
BATCH_RUNNING_TEXT = ('Your batch{started} in {practice} ({files}) is still being read or coded, so no file of '
                      'another batch can be uploaded until it has finished.')
# a file the practice already holds (MONEY-1): not uploaded again unless the person chooses to (the page's "Upload these
# again anyway" sends it with again=yes)
# true whatever became of the earlier document - coded, waiting, held, stopped (REFUTE-5's R5-MONEY-3: "code it once
# more" was said of a document never coded)
UPLOADED_EARLIER_TEXT = ('This file is already among this practice\'s documents (uploaded earlier), so it was not '
                         'uploaded again - open that document to see where it stands. Upload it again anyway to have it '
                         'read and coded as a new document.')
UPLOADED_EARLIER = 'uploaded_earlier'  # details.bulk of such a file, with details.document: the document it is
BATCH_FULL = 'batch_full'  # details.bulk of a file refused because its batch holds the most files a batch takes
# details.bulk of a new batch's first file while a batch of the person's still runs (the owner's D636), with that batch:
# details.batch, since, workspace, practice, total
BATCH_RUNNING = 'batch_running'
BATCH_PERSON = 'batch_person'  # details.bulk of a file of another person's batch (REFUTE-2's P-PERSON)
BATCH_CLOSED = 'closed'  # details.bulk of a file refused because its practice is closed (REFUTE-2's L1: the page stops)
# a file of a batch the person stopped (record_stop): refused at intake, the uploading page stops on it (D621's ninth
# principle; REFUTE-6's R6-MONEY-1 - a Stop from another tab stopped only the files stored so far)
BATCH_STOPPED = 'batch_stopped'  # details.bulk of such a file
# the batch's Stop, recorded for the batch itself - an audit row in each practice where the person may upload, whether or
# not a file of it is stored yet (D626 (C); REFUTE-7's R7-READS-1: a Stop before the first file was stored recorded
# nothing, so every file after it was read, coded and charged)
STOP_EVENT = 'bulk.batch_stopped'
# every file of a batch its person sends, noted as it comes - before anything of it is read, whether it is then stored
# or refused on its own (note_sent): what the hold's release reads of a batch whose page may still be sending it
# though nothing of it is stored yet (sending; REFUTE-13's R13S-1: its files each refused - one the practice already
# holds, one not a PDF - or its "Upload these again anyway" still to choose, it was invisible, and the release cut it)
SENT_EVENT = 'bulk.file_sent'
BATCH_STOPPED_TEXT = ('This batch was stopped, so this file was not uploaded. Choose the files again to upload them as a '
                      'new batch.')


class NotRead(Exception):
    """A read was not made: ``reason`` (a fixed word) says why; nothing more is sent for it."""

    def __init__(self, reason: str, run=None):
        super().__init__(reason)
        self.reason, self.run = reason, run


def is_bulk(encounter) -> bool:
    """Whether ``encounter`` was uploaded in a batch (its user_values name one)."""
    values = encounter.user_values if isinstance(encounter.user_values, dict) else {}
    return isinstance(values.get(BATCH_KEY), str)


def first_words(encounter):
    """Where a document's first date of service came from, in the page's own words (app.js datePanel) - entered by a
    person on a batch file's card, else read from the note: a batch file's, which carries none at upload (studio.api's
    BATCH_DATE), or a single upload's whose specialty check read it (studio.specialty) - or None for any other
    document, whose date, if any, was entered at upload. The page's date_read is served by the same rule; the reports
    (REFUTE-12's R12-MERGE-3) and the operator console (REFUTE-13's R13-MERGE-2) say these words."""
    values = getattr(encounter, 'user_values', None)
    values = values if isinstance(values, dict) else {}
    read = values.get(DATE_READ_KEY)
    if not (isinstance(read, dict) or isinstance(values.get(BATCH_KEY), str)):
        return None
    return 'entered by a person' if isinstance(read, dict) and read.get('source') == PERSON else 'read from the note'


def pending_state(encounter):
    """The bulk state ``encounter`` shows while it has no coding round (one of STATES), else None - read from its
    stored state alone (no statement), and only for a document of a batch."""
    return encounter.state if encounter.state in STATES and is_bulk(encounter) else None


def upload_values(insurance: str, batch) -> dict:
    """Encounter.user_values of a bulk upload: its insurance and its batch (a UUID's text); no date until one is read."""
    return {'insurance': insurance, BATCH_KEY: str(batch)}


def _keep_in_queue(encounter_id):
    """The batch's own queued work of a document waits up to BULK_QUEUE_DEADLINE (in the caller's transaction)."""
    Job.objects.filter(encounter_id=encounter_id, state=Job.QUEUED).update(
        deadline_at=timezone.now() + BULK_QUEUE_DEADLINE)


def queue_read(encounter, revision, user):
    """studio.intake's step for a bulk upload, in the upload's transaction: the date job in place of round 1's code
    job (one per document: 'date:<encounter>'), kept in the queue up to BULK_QUEUE_DEADLINE, and its audit row."""
    jobs.enqueue(DATE_JOB, encounter=encounter, revision=revision, key=f'{DATE_JOB}:{encounter.pk}', requested_by=user)
    _keep_in_queue(encounter.pk)
    audit.record(encounter.workspace, QUEUED_EVENT, encounter=encounter, actor=user)


# --- the worker's date stage -----------------------------------------------------------------------------------------

class _Reads:
    """The reads of one date stage: each sent once (or its earlier run read again), checked by its guard, its run
    kept; ``stopped`` names the first refusal that sends nothing more (STOPPING)."""

    def __init__(self, job, encounter, revision):
        self.job, self.encounter, self.revision = job, encounter, revision
        self.runs, self.stopped, self.document = {}, None, None
        self.not_made = []  # every read's reason for not being made, whatever reason the document waits for
        # a person's Read again, or a hold's release (its job's key): a read refused before is sent again (_ai_read;
        # REFUTE-4's DATE4-1 - the release is an operator's act, and the refusal it lifts was its own)
        self.again = job.idempotency_key.split(':')[2:3] in ([AGAIN_KEY], [HELD_KEY])
        self.automatic = job.idempotency_key.split(':')[2:3] == [HELD_KEY]

    def check(self, name, build, guard) -> dict:
        """Read ``name`` ('a', 'b' or 'c'): ``build`` makes its request of the document, ``guard`` checks its answer's
        message. Its guard's verdict, or {'not_made': why} when it was not made (and ``stopped`` set for STOPPING)."""
        try:
            run, message = _ai_read(self, READS[name], build)
        except NotRead as refused:
            self.not_made.append(refused.reason)
            if refused.run is not None:
                self.runs[name] = str(refused.run.pk)
            if refused.reason in STOPPING:
                self.stopped = refused.reason
            return {'checked': False, 'reason': None, 'answered': None, 'not_made': refused.reason}
        self.runs[name] = str(run.pk)
        return guard(message)


def stage_date(job):
    """Read the date of service of one bulk document (module docstring, the stage; studio.dates, the rule). Returns the
    job's result: what became of the document, as fixed words. Raises studio.jobs.Requeue (from the provider slot) to
    be queued again: the reads already made are then read again, never sent again."""
    encounter = Encounter.objects.select_related('workspace').get(pk=job.encounter_id)
    if encounter.state != READING or encounter.destroyed_at is not None:
        return {'date': 'not_reading'}
    revision = models.SourceRevision.objects.select_related('source_file').get(pk=job.revision_id)
    if _stop_asked(job, encounter):
        return _needs(encounter, 'stopped')
    try:
        data = read_own_original(encounter.workspace_id, revision.source_file)
    except StoreKeyUnavailable:  # not now: nothing is wrong with the file, so its date can be read again
        return _needs(encounter, 'unavailable')
    except (OriginalCorrupted, OSError, AttributeError):
        return _needs(encounter, 'storage')
    # one clock for every guard and the window: the upload's day, never the day the read runs - a batch's queue may put
    # it a day later (REFUTE-3's R3-DATE-4)
    today = uploaded = dates.today_utc(encounter.created_at)
    texts = dates.pdf_texts(data)  # read A's guard: its quote is the document's own text
    reads = _Reads(job, encounter, revision)
    a = reads.check('a', dates.build_read_request,
                    lambda message: dates.verify(dates.read_answer(message), message, texts, today=today))
    if reads.stopped:
        return _needs(encounter, reads.stopped, runs=reads.runs, not_made=reads.not_made)
    b = reads.check('b', dates.build_view_request,
                    lambda message: dates.check_view(dates.read_view(message), texts, today=today))
    if reads.stopped:
        return _needs(encounter, reads.stopped, offered=dates.offer(a, b), runs=reads.runs, not_made=reads.not_made)
    value = dates.agreed(a, b, today=today, uploaded=uploaded)
    if value:  # A and B agree (D566): settled, no person
        return _settle_or_wait(job, encounter, value, {'source': AGREED, 'reads': ['a', 'b'], 'quote': a['quote'],
                                                       'page': a['page'], 'runs': reads.runs}, dates.offer(a, b))
    if not dates.any_date(a, b):  # no read found a date: a person, with no referee
        missing = [read['not_made'] for read in (a, b) if read.get('not_made')]
        return _needs(encounter, missing[0] if missing else 'no_date', offered=dates.offer(a, b), runs=reads.runs,
                      not_made=reads.not_made)
    if not dates.any_plausible(a, b, today=today, uploaded=uploaded):  # no referee could settle any (R3-DATE-6)
        return _needs(encounter, 'old', offered=dates.offer(a, b, reason='old'), runs=reads.runs,
                      not_made=reads.not_made)
    c = reads.check('c', lambda document: dates.build_referee_request(document, a, b),
                    lambda message: dates.check_referee(dates.read_referee(message), texts, today=today))
    if c.get('not_made'):
        return _needs(encounter, c['not_made'], offered=dates.offer(a, b), runs=reads.runs, not_made=reads.not_made)
    value = dates.refereed(c, a, b, today=today, uploaded=uploaded)
    if value:  # the referee sides with A or B (D566): settled, no person
        # the reads that agree, named only where their guard passed (REFUTE-3's R3-DATE-3)
        named = ['c'] + [name for name, read in (('a', a), ('b', b)) if read.get('checked') and read['date'] == value]
        return _settle_or_wait(job, encounter, value, {'source': REFEREE, 'reads': named, 'quote': c['words'],
                                                       'page': c['page'], 'why': c['why'], 'runs': reads.runs},
                               dates.offer(a, b, c))
    offered = dates.offer(a, b, c)
    return _needs(encounter, offered['reason'], offered=offered, runs=reads.runs, not_made=reads.not_made)


def _stop_asked(job, encounter) -> bool:
    """A member's Stop, recorded for ``job`` or its document, read again from the database (studio.jobs' own rule)."""
    job.refresh_from_db(fields=['stop_requested_at'])
    return bool(job.stop_requested_at) or jobs.is_stopped(encounter.pk)


def _settle_or_wait(job, encounter, value: str, source: dict, offered: dict) -> dict:
    """Settle the document with ``value`` (the date the reads settled) and start its round 1; when billing or the
    coding path refuses the start, or a member's Stop came first, it waits for the person instead, that date offered
    with its words (never started)."""
    waiting = {**offered, 'suggested': {'date': value, 'quote': source.get('quote'), 'page': source.get('page'),
                                        'read': 'ab' if source['source'] == AGREED else 'c'},
               'found': [item for item in offered.get('found') or [] if item['date'] != value]}
    runs = source.get('runs')
    try:
        settle(encounter, value, source, by=job.requested_by, job=job)
    except StopKept:  # the refutation's R5: a member's Stop asked for while the date was read is kept
        return _needs(encounter, 'stopped', offered=waiting, runs=runs)
    except (billing.Refused, jobs.Refused) as exc:
        # a Stop asked for meanwhile is said, whoever refused the start first (REFUTE-8's R8-MONEY-2: billing's guard
        # refuses on entry, before settle's own look at the Stop, and the file was said to wait for billing alone)
        refused = 'billing' if isinstance(exc, billing.Refused) else 'not_started'
        reason = 'stopped' if _stop_asked(job, encounter) else refused
        return _needs(encounter, reason, offered=waiting, runs=runs)
    except NotWaiting:
        return {'date': 'not_reading'}
    return {'date': 'settled', 'source': source['source']}


class NotWaiting(Exception):
    """The document is not in the state the act needs (another act settled it first)."""


class Changed(Exception):
    """The document waits still, but not as the card that asked was drawn (``seen``: its date_read as served): a read's
    end, a Stop, a hold, the practice closed - since (the lead's D643: refused truthfully on the next press)."""


def drawn_from(locked, seen) -> bool:
    """Whether a card drawn from ``seen`` (a document's date_read as served, or None: no card's) still shows ``locked``
    - read under the document's own lock, as the act is."""
    return seen is None or date_read_json(locked) == seen


class StopKept(Exception):
    """A member's Stop was asked for while the worker read the date: the read's start of round 1 would lift it
    (studio.jobs.start_round clears a Stop), so the worker starts nothing; a person's own date still may."""


def settle(encounter, value: str, source: dict, *, by, job=None, expect=READING, membership=None, seen=None,
           chosen=None, press=None):
    """Write the document's date of service and where it came from, and start its round 1 (trigger upload), in one
    transaction inside billing.restart_guard: the account first (while billing is on), then the document. ``job``: the
    date job doing it, marked succeeded first - its work ends where the round begins, so studio.jobs.start_round finds
    no job of the document running (one chain per document). ``expect``: the state the document must still be in
    (READING for the worker, NEEDS_DATE for a person), else NotWaiting and nothing is written. ``membership``: a
    person's, read again under its row lock before anything else (AccessEnded: REFUTE-3's R3-ACCESS-2) - the same
    order as an upload's (the membership, then the account, then the document). The round's code job keeps its place in
    the queue up to BULK_QUEUE_DEADLINE (a batch's work). Raises billing.Refused or studio.jobs.Refused (nothing
    written) when the start is refused, Changed when the person's card no longer shows the document (``seen``).
    ``chosen``: how a person chose the date on the card (CHOSEN) - recorded with it, beside the person, the reading
    a picked date came from and the version of the read it was chosen against (its waiting record's time); a pick the
    read does not offer is Changed, nothing written (the lead's D809 (3)). ``press``: the record of the press that sent it
    (PRESS_KEYS, D813 (4)) - kept beside how it was chosen, its numbers on the audit row."""
    with transaction.atomic():
        if membership is not None and not _reviewer_now(membership.pk):
            raise AccessEnded()
        with billing.restart_guard(encounter):
            with transaction.atomic():
                locked = Encounter.objects.select_for_update().get(pk=encounter.pk)
                if locked.state != expect or locked.destroyed_at is not None or Round.objects.filter(
                        encounter_id=locked.pk).exists():
                    raise NotWaiting()
                if not drawn_from(locked, seen):
                    raise Changed()
                if job is not None and (locked.stopped_at is not None or _stop_asked(job, locked)):
                    raise StopKept()  # read under the document's lock: a Stop committed before it is never lifted
                values = dict(locked.user_values) if isinstance(locked.user_values, dict) else {}
                how = {}
                if chosen is not None and job is None:  # a person's, from the card: how, against which read
                    waited = values.get(DATE_READ_KEY) if isinstance(values.get(DATE_READ_KEY), dict) else {}
                    how = {'chosen': chosen, 'read': _chosen_read(waited, value, chosen),
                           'version': waited.get('at') if isinstance(waited.get('at'), str) else None,
                           'press': press if isinstance(press, dict) else None}
                values['service_date'] = value
                values[DATE_READ_KEY] = {**{key: item for key, item in {**source, **how}.items()
                                            if item not in (None, '', [], {})},
                                         'at': timezone.now().isoformat(timespec='seconds')}
                if job is None:  # a person's date, from the document's card: its coding is its own (D652 (2))
                    values[CARD_KEY] = {'act': 'date', 'by': str(by.pk) if by is not None else None,
                                        'at': timezone.now().isoformat(timespec='seconds')}
                Encounter.objects.filter(pk=locked.pk).update(user_values=values, updated_at=timezone.now())
                if job is not None:
                    Job.objects.filter(pk=job.pk).update(state=Job.SUCCEEDED, finished_at=timezone.now())
                audit.record(locked.workspace, READ_EVENT, encounter=locked, actor=by, source=source['source'],
                             reads=source.get('reads') or [], runs=sorted((source.get('runs') or {}).values()),
                             **({'chosen': chosen, **press_numbers(press)} if how else {}))  # never the date
                jobs.start_round(locked, locked.current_revision, Round.UPLOAD, by)
                _keep_in_queue(locked.pk)


def code_text(value: str) -> str:
    """What the card's Code it says for the date ``value`` (YYYY-MM-DD), as bulk.js writes it (codeText(dayText(day))):
    'Code it for Nov 14, 2026'."""
    day = dt_date.fromisoformat(value)
    return f'Code it for {MONTHS[day.month - 1]} {day.day}, {day.year}'


def press_shape(value) -> bool:
    """Whether ``value`` is a press's record as the card sends it (PRESS_KEYS, each of its own type and range) - else the
    body's shape is refused before anything is read or written (D813 (4))."""
    def number(item, least=0, empty=False):
        return (empty and item is None) or (type(item) is int and least <= item <= PRESS_LIMIT)
    return (isinstance(value, dict) and sorted(value) == sorted(PRESS_KEYS) and number(value['drawn'], 1)
            and number(value['entered'], 1, True) and number(value['since_redraw_ms'], 0, True) and number(value['since_fill_ms'], 0, True)
            and isinstance(value['event'], str) and value['event'] in PRESS_EVENTS and isinstance(value['pointer'], str)
            and value['pointer'] in PRESS_POINTERS and type(value['repeat']) is bool and isinstance(value['text'], str)
            and len(value['text']) <= PRESS_TEXT_CHARS)


def press_check(item, value):
    """Why a person's date ``value`` (a real one) cannot be taken as chosen on the card that sent it (D813 (4)): 'record'
    - sent without how it was chosen or its press's record; 'text' - Code it did not name it; 'draw' - it entered the box
    in another draw of the card than the one it was sent from; else None."""
    press = item.get('press')
    if not isinstance(press, dict) or item.get('chosen') is None:
        return 'record'
    if press['text'] != code_text(value):
        return 'text'
    if press['entered'] != press['drawn']:
        return 'draw'
    return None


def press_numbers(press) -> dict:
    """A press's record as an audit row holds it: its numbers and fixed words (the input as 'input'), never Code it's
    text, which names the date."""
    if not isinstance(press, dict):
        return {}
    return {'drawn': press['drawn'], 'entered': press['entered'], 'since_redraw_ms': press['since_redraw_ms'],
            'since_fill_ms': press['since_fill_ms'], 'input': press['event'], 'pointer': press['pointer'],
            'repeat': press['repeat']}


def _chosen_read(waited, value, chosen):
    """The reading a person's picked date came from - the suggestion's (``chosen`` 'suggested') or one of the readings'
    own dates ('reading'): its letter, from the read the card was drawn from (``waited``: the waiting record, under the
    document's lock) - or Changed when that read offers no such date: a card that does not show the document as it
    stands (the lead's D809 (3)). None for a date typed or the person's own picked again."""
    if chosen == 'suggested':
        offered = [waited.get('suggested')] if isinstance(waited.get('suggested'), dict) else []
    elif chosen == 'reading':
        offered = [item for item in waited.get('found') or [] if isinstance(item, dict)]
    else:
        return None
    for item in offered:
        if item.get('date') == value:
            return item.get('read') if isinstance(item.get('read'), str) else None
    raise Changed()


def _needs(encounter, reason: str, *, offered=None, runs=None, not_made=None) -> dict:
    """Move the document to NEEDS_DATE (from READING), keeping what studio.dates.offer gives the person: the referee's
    pick (``suggested``: the first date to pick, one click) and the reads' own dates with their words (``found``); every read's
    reason for not being made (``not_made``: a refusal beside another reason is still offered again - REFUTE-5's
    R5-READS-3). A member's Stop kept on the document turns a hold's refusal into 'stopped': a stopped document is never
    read again by a hold's release (REFUTE-5's R5-READS-4)."""
    info = {'source': None, 'reason': reason, 'at': timezone.now().isoformat(timespec='seconds')}
    if not_made:
        info['not_made'] = sorted({item for item in not_made if isinstance(item, str)})
    if offered:
        info['found'] = [{'date': item['date'], 'quote': item.get('quote') or '', 'read': item.get('read'),
                          **{key: item[key] for key in ('event', 'this_encounter') if item.get(key) is not None}}
                         for item in offered.get('found') or []][:10]
        if offered.get('suggested'):
            info['suggested'] = {key: item for key, item in offered['suggested'].items() if item not in (None, '')}
    if runs:
        info['runs'] = dict(runs)
    with transaction.atomic():
        locked = Encounter.objects.select_for_update().get(pk=encounter.pk)
        if locked.state != READING:
            return {'date': 'not_reading'}
        if reason == 'hold' and locked.stopped_at is not None:
            reason = info['reason'] = 'stopped'
        values = dict(locked.user_values) if isinstance(locked.user_values, dict) else {}
        values[DATE_READ_KEY] = info
        Encounter.objects.filter(pk=locked.pk).update(state=NEEDS_DATE, user_values=values, updated_at=timezone.now())
        audit.record(locked.workspace, NEEDED_EVENT, encounter=locked, reason=reason)
    return {'date': 'needs_person', 'reason': reason}


# --- the reads, under studio.jobs' send discipline ------------------------------------------------------------------

def _ai_read(reads, purpose, build):
    """(the run, its answer's message) of one read (``purpose``) of the document, or NotRead. ``build``: the document
    (studio.fable.document.Document) -> its Request. A read the document already has - any run of ``purpose`` on its
    revision that may have reached the vendor - is never sent again by itself: a succeeded one is read as it stands, one
    of unknown outcome not reconciled is NotRead('unknown') (an operator's reconcile first: REFUTE-4's DATE4-2), any
    other NotRead('sent_before') (truth rule 2). A person's Read again or a hold's release (``reads.again``) sends again
    a read that was refused or failed under an earlier job (REFUTE-3's R3-DATE-2 and Q3-T1, as the coding path's Review
    again sends a failed round's reads again; REFUTE-4's DATE4-1) - never one sending, nor one whose outcome is unknown
    until an operator reconciled it."""
    from .fable import client as fable_client  # here: the web never loads the SDK (R2-4)
    from .fable import document as fable_document

    job, encounter, revision = reads.job, reads.encounter, reads.revision
    earlier = (Run.objects.filter(revision_id=revision.pk, purpose=purpose)
               .exclude(state__in=(Run.NOT_SENT, Run.CANCELLED)).order_by('-created_at').first())
    # sent again: by a person's Read again, a read that failed or one of unknown outcome an operator reconciled; by a
    # hold's release (automatic), only a read the API refused before answering it (studio.jobs._held_cost's rule: an
    # error status, no usage - it cost nothing, and its outcome is known), never one answered (a declined read is paid)
    unanswered = (earlier is not None and earlier.state == Run.FAILED and (earlier.http_status or 0) >= 400
                  and not earlier.usage)
    resend = (earlier is not None and reads.again and (earlier.scope or {}).get('job') != str(job.pk)
              and (unanswered if reads.automatic else
                   earlier.state == Run.FAILED or (earlier.state == Run.UNKNOWN and earlier.reconciled_at is not None)))
    if earlier is not None and not resend:
        if earlier.state in (Run.UNKNOWN, Run.SENDING, Run.RESERVED) and earlier.reconciled_at is None:
            raise NotRead('unknown', earlier)  # sent, its outcome not known: read again once an operator reconciled it
        if earlier.state != Run.SUCCEEDED:
            raise NotRead('sent_before', earlier)
        try:
            message = jobs.stored_message(earlier)
        except ValueError:
            raise NotRead('sent_before', earlier)
        return earlier, message if isinstance(message, dict) else {}
    coder = fable_client.coder()
    if coder is None:
        raise NotRead('unavailable')
    _live_gate(job, coder, encounter, revision)
    if reads.document is None:
        try:
            reads.document = fable_document.prepare(revision)
        except fable_document.DocumentError as exc:
            raise NotRead('storage' if exc.failure_kind == STORAGE else 'document')
    request = build(reads.document)
    run, outcome = _send(job, encounter, revision, request, coder, purpose)
    if outcome.state != fable_client.SUCCEEDED_STATE:
        kind = outcome.failure_kind or FAILED
        raise NotRead({UNKNOWN: 'unknown', HOLD: 'hold', BUSY: 'busy', DECLINED: 'declined', TOO_LONG: 'too_long',
                       DOCUMENT: 'document', UNAVAILABLE: 'unavailable'}.get(kind, 'failed'), run)
    return run, outcome.message if isinstance(outcome.message, dict) else {}


def _live_gate(job, coder, encounter, revision):
    """A live send needs a synthetic-attested document, the recorded authority and an owner's or reviewer's request
    (studio.jobs._live_gate's rules, for a read that has no round)."""
    from .fable import client as fable_client

    if coder.mode != fable_client.LIVE:
        return
    if not settings.SYNTHETIC_ONLY or revision.synthetic_attested_at is None or not settings.AUTHORIZATION_REF:
        raise NotRead('unavailable')
    membership = models.Membership.objects.filter(user=job.requested_by, workspace_id=encounter.workspace_id,
                                                  active=True).first()
    if membership is None or not membership.can_review:
        raise NotRead('unavailable')


def spent_on(revision):
    """What the revision's runs count against its ceiling before a read: its coding runs (studio.jobs.spent_usd) and
    its date reads of every purpose, each as studio.jobs counts a run (an unknown or unpriced one at its reserved worst
    case)."""
    reads = Run.objects.filter(revision_id=revision.pk, purpose__in=DATE_PURPOSES)
    return jobs.spent_usd(revision) + sum((jobs._held_cost(run) for run in reads), Decimal(0))


def _send(job, encounter, revision, request, coder, purpose):
    """One send of a read (``purpose``) under studio.jobs._send's discipline, with its primitives (the coding path's
    own code, unchanged): the Stop, a provider slot taken without waiting (Requeue when none is free), a standing hold,
    the count's audit row before the count and the ceiling over the count's worst case, the run reserved before any
    network I/O and marked sending, one send, its outcome and any hold it sets recorded, the slot's loss noted.
    (the run, the outcome), or NotRead before anything is sent. Release 4.6 (R46-7): a count the ACCOUNT refused is held
    as the coding path holds it (studio.jobs.held_count: its run and hold recorded, NotRead('hold'), so the hold's
    release reads it again and nothing loops while it stands), and a send's 400 the account's control count shares is
    the account's refusal too (studio.jobs.account_outcome)."""
    from .fable import client as fable_client
    from .fable import pricing

    if _stop_asked(job, encounter):
        raise NotRead('stopped')
    slot = jobs._take_slot()
    try:
        if jobs.standing_holds().exists():
            raise NotRead('hold')
        counted, worst = None, Decimal(0)
        if coder.endpoint:
            audit.record(encounter.workspace, 'provider.counting', encounter=encounter, purpose=purpose,
                         request_sha256=request.sha256)
            counted = jobs._counted_input(coder, request)
            if counted is None:
                if jobs.held_count(coder, request, encounter=encounter, revision=revision, purpose=purpose,
                                   scope={'date_read': str(encounter.pk), 'job': str(job.pk)},
                                   requested_by=job.requested_by, adapter_version=dates.ADAPTER_VERSIONS[purpose]):
                    raise NotRead('hold')
                audit.record(encounter.workspace, 'provider.count_failed', encounter=encounter, purpose=purpose)
                raise NotRead('busy')
            worst = pricing.send_worst_case_usd(counted, request)
        if spent_on(revision) + worst > jobs.ceiling_usd():
            raise NotRead('ceiling')
        run = Run.objects.create(
            encounter=encounter, revision=revision, provider=jobs.PROVIDER,
            adapter_version=dates.ADAPTER_VERSIONS[purpose], request_sha256=request.sha256,
            request_body=request.stored, contexts=[], state=Run.RESERVED, authorization_ref=settings.AUTHORIZATION_REF,
            requested_by=job.requested_by, purpose=purpose, endpoint=coder.endpoint,
            requested_model=request.params['model'],
            scope={'date_read': str(encounter.pk), 'job': str(job.pk), 'mode': coder.mode,
                   'effort': request.params['output_config']['effort'], 'worst_usd': pricing.usd(worst),
                   'worst_basis': 'count' if counted else 'replay', 'input_tokens_counted': counted,
                   'attempts': request.attempts, 'slot': slot})
        try:
            if _stop_asked(job, encounter):
                run.state, run.error, run.finished_at = (Run.CANCELLED, 'Stopped before sending; nothing was sent.',
                                                         timezone.now())
                run.save(update_fields=['state', 'error', 'finished_at'])
                raise NotRead('stopped', run)
            run.state, run.started_at = Run.SENDING, timezone.now()
            run.save(update_fields=['state', 'started_at'])
        except NotRead:
            raise
        except Exception:
            jobs._settle_reservation(run)
            raise
        audit.record(encounter.workspace, 'provider.sending', encounter=encounter, run=str(run.pk), purpose=purpose,
                     mode=coder.mode, request_sha256=request.sha256, run_identity=str(run.run_identity))
        try:
            outcome = coder.send(request)
        except Exception as exc:  # noqa: BLE001 - a coder that raised may have sent: its outcome is unknown
            log.exception('the coder raised while sending date read %s', run.pk)
            outcome = fable_client.unknown_outcome(exc, sent=bool(coder.endpoint))
    finally:
        held = jobs._release_slot(slot)
    jobs._fresh_connection()
    outcome = jobs.account_outcome(coder, outcome, encounter=encounter, round_=None, purpose=purpose,
                                   effort=request.params['output_config']['effort'], model=request.params['model'])
    try:
        with transaction.atomic():
            jobs._finish_run(run, outcome, slot_held=held)
            jobs._record_hold(run, outcome)
    except Exception:  # noqa: BLE001 - logged; the run is settled unknown (or not sent), never sent again
        log.exception('the outcome of date read %s could not be recorded', run.pk)
        jobs._settle_unrecorded(run, outcome)
        raise NotRead('unknown', run)
    audit.record(encounter.workspace, 'provider.finished', encounter=encounter, run=str(run.pk), state=run.state,
                 http_status=run.http_status, usage=run.usage, latency_ms=run.latency_ms, purpose=purpose,
                 fallback=outcome.fallback)
    return run, outcome


# --- the person's acts ---------------------------------------------------------------------------------------------

def _person_date(value):
    """(the date of service a person entered, as YYYY-MM-DD, None) or (None, the ERRORS key)."""
    if not isinstance(value, str) or len(value) != 10 or not value[:4].isdigit():
        return None, 'date'
    try:
        day = dt_date.fromisoformat(value)
    except ValueError:
        return None, 'date'
    if day.isoformat() != value:
        return None, 'date'
    first, last = dates.window()
    if day > last:
        return None, 'future'
    if day < first:
        return None, 'early'
    return value, None


def _reviewer_now(membership_id) -> bool:
    """Whether the membership is still an active owner's or reviewer's - read under its row lock (FOR NO KEY UPDATE), in
    the caller's transaction, as an upload reads it (intake: X1R): an owner turning the access off, or the role to
    viewer, waits for this item, or this item for the change (REFUTE-3's R3-ACCESS-2: a confirm of 200 items read the
    role once, so items after the change were still a viewer's)."""
    held = (models.Membership.objects.select_for_update(no_key=True).filter(pk=membership_id)
            .values_list('active', 'role').first())
    return held is not None and held[0] and held[1] in (models.Membership.OWNER, models.Membership.REVIEWER)


def confirm(membership, user, items) -> list:
    """A person's answers for the practice's documents, in order, each on its own: {'id', 'service_date'} settles a
    document in NEEDS_DATE (source 'person') and starts its round 1 inside billing.restart_guard; {'id', 'leave_out':
    true} leaves it out (LEFT_OUT, not coded unless a person brings it back; its billing hold ends until then); {'id',
    'bring_back': true} brings it back (bring_back); {'id', 'read_again': true} has its date read again
    (read_again); {'id', 'stop': true} stops whatever still runs for it, or would by itself (stop_item: REFUTE-3's Q3-S1,
    REFUTE-4's R4-QUEUE-2 and R4-MONEY-1). Answers [{'id', 'outcome': 'started' | 'left_out' | 'reading' | 'stopped' |
    'refused', 'error'?, 'billing'?}]: a document of no practice of the person's, or one no longer in the state the act
    needs, is refused by itself and the others go on; a billing refusal names its code. Each document is acted on in its
    own practice, as every other act on a document is (studio.access.scoped_encounter; REFUTE-4's R4-ACCESS-1: a person
    whose session's practice moved could not confirm their own batch's waiting document, told it waited no more), and
    only while the person is still an active owner or reviewer of that practice, read again for each item under the
    membership's row lock (``membership``: the session's, for a document of its practice). A date's item says how it
    was chosen on the card (``chosen``, CHOSEN) and the record of the press that sent it (``press``): recorded with it
    (settle; the lead's D809 (3)) - a send that record cannot show as chosen on its card (press_check) is refused
    (UNCHECKED_ANSWERS: its cause's own sentence, the lead's D820 Q1 (4)), nothing settled, and recorded (CHECK_EVENT;
    the lead's D813 (4)). A leave out's and a read again's ``press`` - the record of the press that sent it, as a date's -
    is recorded on its row, never judged (the lead's D817 (G)). {'id', 'bring_back': true, 'press', 'seen'} brings a
    left-out document back (bring_back, the lead's D820 Q2): its press recorded on its row, never judged."""
    practices = list(models.Membership.objects.filter(user=user, active=True).values_list('workspace_id', flat=True))
    out = []
    for item in items:
        if 'batch' in item:  # the batch's Stop, wherever the page that sends it came from (D612's fourth principle)
            out.extend(stop_batch(item['batch'], user, practices))
            continue
        ident, outcome = item['id'], {'id': str(item['id'])}
        encounter = (Encounter.objects.select_related('workspace')
                     .filter(pk=ident, workspace_id__in=practices, destroyed_at__isnull=True).first())
        member = (membership if encounter is None or encounter.workspace_id == membership.workspace_id else
                  models.Membership.objects.filter(user=user, workspace_id=encounter.workspace_id, active=True).first())
        with transaction.atomic():
            allowed = member is not None and _reviewer_now(member.pk)
        if not allowed:
            out.append({**outcome, 'outcome': 'refused', 'error': ERRORS['access']})
            continue
        if item.get('stop'):
            out.append({**outcome, **(_answer(stop_document(encounter, user, membership=member)) if encounter is not None
                                      else {'outcome': 'refused', 'error': ERRORS['nothing_to_stop']})})
            continue
        if item.get('bring_back'):  # a left-out document's own act, in its own words (D820 Q2)
            out.append({**outcome, **(bring_back(encounter, user, membership=member, seen=item.get('seen'), press=item.get('press'))
                                      if encounter is not None else NOT_LEFT_OUT_ANSWER)})
            continue
        if encounter is None or pending_state(encounter) != NEEDS_DATE:
            out.append({**outcome, **NOT_WAITING_ANSWER})
            continue
        if item.get('leave_out'):  # its press's record (the lead's D817 (G)) on its row
            out.append({**outcome, **leave_out(encounter, user, membership=member, seen=item.get('seen'), press=item.get('press'))})
            continue
        if item.get('read_again'):
            out.append({**outcome, **read_again(encounter, user, membership=member, seen=item.get('seen'), press=item.get('press'))})
            continue
        value, error = _person_date(item.get('service_date'))
        if error:
            out.append({**outcome, 'outcome': 'refused', 'error': ERRORS[error]})
            continue
        if jobs.practice_closed(encounter.workspace_id):
            out.append({**outcome, 'outcome': 'refused', 'error': ERRORS['closed']})
            continue
        check = press_check(item, value)  # D813 (4): taken only as the person's choice on the card that sent it
        if check:
            audit.record(encounter.workspace, CHECK_EVENT, encounter=encounter, actor=user, check=check,
                         **({'chosen': item['chosen']} if isinstance(item.get('chosen'), str) else {}),
                         **press_numbers(item.get('press')))
            out.append({**outcome, **UNCHECKED_ANSWERS[check]})
            continue
        try:
            settle(encounter, value, {'source': PERSON, 'by': str(user.pk)}, by=user, expect=NEEDS_DATE,
                   membership=member, seen=item.get('seen'), chosen=item.get('chosen'), press=item.get('press'))
        except Changed:
            out.append({**outcome, **CHANGED_ANSWER})
        except NotWaiting:
            out.append({**outcome, **NOT_WAITING_ANSWER})
        except AccessEnded:
            out.append({**outcome, 'outcome': 'refused', 'error': ERRORS['access']})
        except billing.Refused as exc:
            out.append({**outcome, 'outcome': 'refused', 'error': exc.message, 'billing': exc.code})
        except jobs.Refused as exc:
            out.append({**outcome, **({'outcome': 'refused', 'error': str(exc)} if str(exc) in (
                jobs.CLOSED_MESSAGE, jobs.BUSY_MESSAGE, jobs.DESTROYED_MESSAGE) else NOT_WAITING_ANSWER)})
        else:
            out.append({**outcome, 'outcome': 'started'})
    return out


def stop_batch(batch, user, practices) -> list:
    """The batch's Stop ({batch, stop}): the person's own batch (its files theirs alone - REFUTE-6's R6-ACCESS-1: a
    namesake batch of another person was stopped with it), its Stop recorded on its documents (record_stop: a file of it
    sent afterwards is refused at intake), then stop_document for each of its files a Stop still reaches (_reachable),
    oldest first, in the batch's own practice (one of the person's), each with the person's membership there - one
    answer a file, each decided under its own lock (a file that ended meanwhile is told so); a batch with no such file,
    one answer for the batch ({batch, outcome: 'refused', reason, error}). A page rebuilt after a reload has the batch
    from the server (going), not from the tab (REFUTE-5's R5-MONEY-1)."""
    record_stop(batch, user)  # for the batch itself, before its files are read: a file stored meanwhile is among them
    mine = Encounter.objects.select_related('workspace').filter(
        created_by_id=getattr(user, 'pk', None), workspace_id__in=practices, destroyed_at__isnull=True,
        **{f'user_values__{BATCH_KEY}': str(batch)})
    members = {}

    def member_of(workspace_id):
        if workspace_id not in members:
            members[workspace_id] = models.Membership.objects.filter(user=user, workspace_id=workspace_id,
                                                                     active=True).first()
        return members[workspace_id]
    files = list(_reachable(mine).order_by('created_at', 'pk')[:settings.BULK_FILES_PER_BATCH])  # all a batch takes (R5A-5)
    # its files read or coded at a person's request on their own pages - or held, taken over from their cards, read
    # again by themselves once reading resumes (REFUTE-13's R13S-2) -: never this Stop's (D652 (2)), always said; and
    # where the person's role no longer lets them stop such a file, said so - never "stop it there" (R13S-3)
    held_own = Q(user_values__has_key=CARD_KEY, state=NEEDS_DATE, stopped_at__isnull=True, reason='hold',
                 workspace__closed_at__isnull=True)
    own_work = Q(Exists(Job.objects.filter(encounter_id=OuterRef('pk'), state__in=(Job.QUEUED, Job.RUNNING)))) | held_own
    own_files = list(mine.annotate(reason=KT(f'user_values__{DATE_READ_KEY}__reason')).filter(own_work)
                     .exclude(pk__in=[encounter.pk for encounter in files]).select_related('workspace'))
    # those of them held, neither read nor coded: said held (REFUTE-14's R14-PAGE-4)
    held = sum(encounter.state == NEEDS_DATE and encounter.reason == 'hold' for encounter in own_files)
    own = len(own_files) - held
    barred = next((encounter.workspace.name for encounter in own_files if (member_of(encounter.workspace_id) is None or
                   member_of(encounter.workspace_id).role not in (models.Membership.OWNER, models.Membership.REVIEWER))),
                  None)
    agent = getattr(user, 'actor_kind', None) == models.User.AGENT  # its words name what its page offers (R15S-2)
    if not files and (own or held):
        return [{'batch': str(batch), 'outcome': 'refused', 'reason': 'own_work',
                 'error': own_work_text(own, role=barred, held=held, agent=agent)}]
    if not files:
        # a Stop that reaches no file is answered for the batch, in the one Stop's words (my own attack on repair 5,
        # R5A-4): nothing of it runs - or what runs of it is in a practice where the person is no longer a member: its
        # batch's own work or a person's request on a file's own page alike (REFUTE-14's R14S-2: a colleague's round
        # there was "Nothing of this batch was being read or coded")
        away = Encounter.objects.filter(created_by_id=getattr(user, 'pk', None), destroyed_at__isnull=True,
                                        **{f'user_values__{BATCH_KEY}': str(batch)}).exclude(workspace_id__in=practices)
        elsewhere = (_reachable(away).exists()
                     or away.annotate(reason=KT(f'user_values__{DATE_READ_KEY}__reason')).filter(own_work).exists())
        theirs = not elsewhere and not mine.exists() and Encounter.objects.filter(
            workspace_id__in=practices, **{f'user_values__{BATCH_KEY}': str(batch)}).exists()
        reason = 'batch_access' if elsewhere else 'batch_person' if theirs else 'nothing_to_stop'
        return [{'batch': str(batch), 'outcome': 'refused', 'reason': reason,
                 'error': ERRORS['batch_nothing_running' if reason == 'nothing_to_stop' else reason]}]
    out = []
    for encounter in files:
        member = member_of(encounter.workspace_id)
        result = (_answer(stop_document(encounter, user, membership=member)) if member is not None
                  else {'outcome': 'refused', 'error': ERRORS['access']})
        if result.get('error') == ERRORS['access']:  # the practice named: the session's may be another
            result = {**result, 'error': ERRORS['batch_role'].format(practice=encounter.workspace.name)}
        out.append({'id': str(encounter.pk), **result})
    if own or held:  # beside what it stopped, what it did not reach
        out.append({'batch': str(batch), 'outcome': 'refused', 'reason': 'own_work',
                    'error': own_work_text(own, more=True, role=barred, held=held, agent=agent)})
    return out


def own_work_text(count, more=False, role=None, held=0, agent=False) -> str:
    """OWN_WORK_TEXT of ``count`` files of a batch whose Stop did not reach them, still read or coded, and OWN_HELD_TEXT of
    ``held`` more, held for a paused reading (REFUTE-14's R14-PAGE-4): the whole answer when it reached none of the
    batch, else - ``more`` - the sentences beside the ones it stopped; OWN_WORK_ROLE and OWN_HELD_ROLE where the
    person's role in their practice (``role``: its name) no longer lets them stop or end them there (REFUTE-13's
    R13S-3); OWN_HELD_AGENT to an automated account (``agent``: REFUTE-15's R15S-2)."""
    def files(number, after):
        return (('One more of its files is' if after else 'One of its files is') if number == 1
                else f'{number} more of its files are' if after else f'{number} of its files are')

    def pages(number):
        return 'its own page' if number == 1 else 'their own pages'

    said = []
    if count:
        one = count == 1
        said.append(OWN_WORK_ROLE.format(files=files(count, more), pages=pages(count), practice=role,
                                         them='it' if one else 'them') if role else
                    OWN_WORK_TEXT.format(files=files(count, more), pages=pages(count), each='it' if one else 'each'))
    if held:
        it = 'it' if held == 1 else 'them'
        said.append(OWN_HELD_ROLE.format(files=files(held, more or bool(count)), pages=pages(held), practice=role, it=it)
                    if role else OWN_HELD_AGENT.format(files=files(held, more or bool(count)), pages=pages(held),
                                                       each='it' if held == 1 else 'each')
                    if agent else OWN_HELD_TEXT.format(files=files(held, more or bool(count)), pages=pages(held), it=it))
    words = ' '.join(said)
    return words if more else f'{ERRORS["batch_own_work"]} {words}'


def record_stop(batch, user) -> None:
    """The person's Stop of their batch, recorded for the batch itself - an audit row (STOP_EVENT, the batch's id) in
    each practice where they are still an active owner or reviewer, whether or not a file of it is stored yet - read
    under their memberships' row locks and then the batch's lock, in the order intake takes them: a file inside intake
    meanwhile is stored first (and stopped by this Stop's own read of its files), every file after it refused (D621's
    ninth principle, D626 (C); REFUTE-6's R6-MONEY-1, REFUTE-7's R7-READS-1) - in the practices of its files once one is
    stored (a batch is bound to its practice), never in one that holds none of it (REFUTE-8's R8-READS-7: every practice
    of the person's trail carried the act). A person who no longer reviews anywhere records nothing, nor does a Stop of
    another person's batch, which stops nothing of it (REFUTE-9's R9S-5: it was recorded in every practice where the
    stopper reviews, none of which held the batch)."""
    memberships = list(models.Membership.objects.select_related('workspace').filter(
        user=user, active=True, role__in=(models.Membership.OWNER, models.Membership.REVIEWER)).order_by('pk'))
    with transaction.atomic():
        still = [membership for membership in memberships if _reviewer_now(membership.pk)]
        if not still:
            return
        lock_batch(batch)
        stored = set(Encounter.objects.filter(created_by_id=getattr(user, 'pk', None),
                                              **{f'user_values__{BATCH_KEY}': str(batch)})
                     .values_list('workspace_id', flat=True))
        if not stored and batch_documents(batch).exclude(created_by_id=getattr(user, 'pk', None)).exists():
            return  # another person's batch: its Stop is refused (batch_person) and records nothing
        for membership in still:
            if stored and membership.workspace_id not in stored:
                continue
            if not batch_stopped(membership.workspace_id, batch, user):
                audit.record(membership.workspace, STOP_EVENT, actor=user, batch=str(batch))


def note_sent(user, workspace, batch) -> None:
    """A file of ``batch`` sent by ``user`` to ``workspace`` (studio.api's upload, before the file is read): an audit row
    (SENT_EVENT) written outside any transaction the file's own refusal rolls back - the batch and its person, nothing
    of the file - and a hit of the person's counter of files sent (SENT_SCOPE: what the hold's release reads to know
    whether they sent any lately, never reading their history - REFUTE-16's R16S-1)."""
    audit.record(workspace, SENT_EVENT, actor=user, batch=str(batch))
    rate.hit(SENT_SCOPE, user.pk, window_seconds=SENT_WINDOW)


def batch_stopped(workspace_id, batch, user) -> bool:
    """Whether ``user``'s Stop of the batch was recorded in the practice (record_stop): its later files are refused at
    intake."""
    return models.AuditEvent.objects.filter(workspace_id=workspace_id, event=STOP_EVENT, actor=user,
                                            data__batch=str(batch)).exists()


def _answer(result) -> dict:
    """A Stop's result as the batch answers it: its outcome and sentence, not the count of studio.jobs' jobs."""
    return {key: value for key, value in result.items() if key != 'jobs'}


def _own(found):
    """Of ``found`` (bulk documents), those whose work is still their batch's - never one a person acted on from its own
    card since (CARD_KEY: its date given, or its reads made again there) - each with ``coding``: its first round queued
    or running, not a Resume and with no round after it. What a person asks of one document - from its card, a later
    round (a colleague's answers, a corrected date), a Resume - is that document's own work, not its batch's (the lead's
    D652 (2); REFUTE-11's R11-PAGE-1, R11S-1, R11S-3: a card's Code it, a colleague's answers or a date's correction
    made a finished batch run again - a new batch refused, the next batch's upload cut part-way, and its batch Stop
    cancelled the colleague's round)."""
    code = (Job.objects.filter(encounter_id=OuterRef('pk'), kind=jobs.CODE, state__in=(Job.QUEUED, Job.RUNNING))
            .exclude(idempotency_key__contains=':resume:'))
    later = Round.objects.filter(encounter_id=OuterRef('pk'), number__gt=1)
    return (found.exclude(user_values__has_key=CARD_KEY)
            .annotate(coding=ExpressionWrapper(Q(Exists(code)) & ~Q(Exists(later)), output_field=BooleanField())))


def _reachable(found):
    """Of ``found`` (bulk documents), those a batch's Stop still reaches - its own work (_own): its date being read, its
    first round queued or running (``coding``), or held for a paused reading and not stopped (the batch's Stop and going
    share it)."""
    # (a held file of a closed practice is never read again - read_held_again skips it - so nothing of it runs: REFUTE-7's
    # R7-MONEY-5)
    return (_own(found).annotate(reason=KT(f'user_values__{DATE_READ_KEY}__reason'))
            .filter(Q(state=READING) | Q(coding=True) | Q(state=NEEDS_DATE, stopped_at__isnull=True, reason='hold',
                                                           workspace__closed_at__isnull=True)))


def _running(found):
    """Of ``found`` (bulk documents), those whose batch's own work still runs (_own): a date read queued or running, or
    its first round (the owner's D636; the lead's D652 (2)). A file waiting for a person's date - held for a paused
    reading or not -, stopped, left out, coded or failed is not, nor what a person asked of it since."""
    date = Job.objects.filter(encounter_id=OuterRef('pk'), kind=jobs.DATE, state__in=(Job.QUEUED, Job.RUNNING))
    return _own(found).filter(Q(Exists(date)) | Q(coding=True))


def _batches(user, practices=None) -> list:
    """``user``'s own batches that still run (_running) - in any practice, or in ``practices`` alone - the newest first by
    its start (its first file, read or not). Each told apart (D626 (C); REFUTE-7's R7-MONEY-2): its start to the second,
    its practice and every file of it ('total') - never a file's title (REFUTE-8's R8-MONEY-1); with its files a Stop
    still reaches ('files'), by what they do ('reading', 'coding', 'held'). [{'batch', 'since', 'files', 'reading',
    'coding', 'held', 'total', 'workspace', 'practice'}]"""
    mine = Encounter.objects.filter(created_by_id=getattr(user, 'pk', None), user_values__has_key=BATCH_KEY,
                                    destroyed_at__isnull=True)
    if practices is not None:
        mine = mine.filter(workspace_id__in=practices)
    mine = mine.annotate(batch=KT(f'user_values__{BATCH_KEY}'))
    ids = {value for value in _running(mine).order_by().values_list('batch', flat=True).distinct() if batch_id(value)}
    if not ids:
        return []
    groups = {}
    for batch, state, coded, workspace_id in (_reachable(mine.filter(batch__in=ids)).order_by()
                                              .values_list('batch', 'state', 'coding', 'workspace_id')):
        group = groups.setdefault(batch, {'batch': batch, 'files': 0, 'reading': 0, 'coding': 0, 'held': 0,
                                          'workspace': str(workspace_id)})
        group['files'] += 1
        group['coding' if coded else 'reading' if state == READING else 'held'] += 1
    for batch, total, since in (mine.filter(batch__in=list(groups)).values('batch').order_by()
                                .annotate(total=Count('pk'), since=Min('created_at')).values_list('batch', 'total', 'since')):
        groups[batch].update(total=total, since=since)
    names = dict(models.Workspace.objects.filter(pk__in={group['workspace'] for group in groups.values()})
                 .values_list('pk', 'name'))
    found = sorted(groups.values(), key=lambda group: group['since'], reverse=True)
    return [{**group, 'since': _iso(group['since']), 'practice': names.get(uuid.UUID(group['workspace'])) or ''}
            for group in found]


def running(user, besides=None):
    """``user``'s batch whose own work still runs (_running), in any practice, other than ``besides`` - the newest, should
    more than one run (a race; what a person asks of one document is its own work, never its batch's: the lead's D652
    (2)) - or None: the one reader of the owner's one batch at a time a person until it finishes (D636). intake refuses
    EVERY file of a batch while another batch of the person's runs (REFUTE-10's R10S-2: judged on a new batch's first
    file alone, a first batch's later files were taken while a second ran - two batches read at once, the first with no
    Stop offered), read under the person's account lock (two tabs' files of two batches at once: one taken), after a
    repeat of an attempt and a file the batch already holds are answered (REFUTE-11's R11S-4); the hold's release reads
    it under the same lock (read_held_again); GET /api/bulk tells the page, which takes no file of another batch
    meanwhile; a Stop that leaves nothing running frees the person at once. (The release reads it again for every held
    file, with sending: REFUTE-12's R12S-2.)"""
    found = [item for item in _batches(user) if besides is None or item['batch'] != str(besides)]
    return found[0] if found else None


def going(user) -> list:
    """``user``'s batch that still runs, in a practice where the person may stop it (an active owner or reviewer:
    stop_batch's rule) - the session's practice or another (REFUTE-6's R6-MONEY-2: once the session moved to another
    practice, a batch still read in the first had no Stop anywhere) - so a page that holds no batch of its own (a reload,
    another tab, a sign-in, Choose other files) offers its Stop from the server, never from the tab's record alone (D612's
    fourth principle; REFUTE-5's R5-MONEY-1): one batch at most, the person's one batch at a time (the owner's D636).
    [] or [{'batch', 'since', 'files', 'reading', 'coding', 'held', 'total', 'workspace', 'practice'}]"""
    practices = list(models.Membership.objects.filter(
        user_id=getattr(user, 'pk', None), active=True, role__in=(models.Membership.OWNER, models.Membership.REVIEWER))
        .values_list('workspace_id', flat=True))
    return _batches(user, practices)[:1]


def running_text(found) -> str:
    """BATCH_RUNNING_TEXT of the running batch ``found`` (running): its start in the time zone of its own practice,
    which may not be the one that is open (DA-27) - left out where that zone cannot be loaded, never told in another -,
    its practice and its files."""
    practice = models.Workspace.objects.only('time_zone').get(pk=found['workspace'])
    try:
        started = f" started {printzone.stamp(datetime.fromisoformat(found['since']), zones.name_of(practice))}"
    except printzone.ZoneUnavailable:
        started = ''
    files = found.get('total') or found.get('files') or 0
    return BATCH_RUNNING_TEXT.format(started=started, practice=found.get('practice') or 'a practice of yours',
                                     files=f'{files} file{"" if files == 1 else "s"}')


def running_details(found) -> dict:
    """The running batch as an answer's details carry it (beside details.bulk batch_running): the page names it."""
    return {key: found.get(key) for key in ('batch', 'since', 'workspace', 'practice', 'total')}


class AccessEnded(Exception):
    """The person is no longer an active owner or reviewer of the practice (_reviewer_now, under the membership's row
    lock): nothing of the act is written."""


def leave_out(encounter, user, *, membership=None, seen=None, press=None) -> dict:
    """Leave a document in NEEDS_DATE out: LEFT_OUT, not coded unless a person brings it back (bring_back), and
    LEFT_OUT_EVENT - the row that ends its billing hold, carrying its turn (next_turn) - in the same transaction
    (``membership``: the person's, read again under its lock first; ``seen``: what the
    person's card was drawn from, refused 'changed' if it shows the document no more; ``press``: the record of the press
    that sent it, its numbers on the row - the lead's D817 (G))."""
    with transaction.atomic():
        if membership is not None and not _reviewer_now(membership.pk):
            return {'outcome': 'refused', 'error': ERRORS['access']}
        locked = Encounter.objects.select_for_update().get(pk=encounter.pk)
        if locked.state != NEEDS_DATE or Round.objects.filter(encounter_id=locked.pk).exists():
            return dict(NOT_WAITING_ANSWER)
        if not drawn_from(locked, seen):
            return CHANGED_ANSWER
        values = dict(locked.user_values) if isinstance(locked.user_values, dict) else {}
        read = dict(values.get(DATE_READ_KEY)) if isinstance(values.get(DATE_READ_KEY), dict) else {}
        values[DATE_READ_KEY] = {**read, 'left_out_by': str(user.pk), 'left_out_at': timezone.now().isoformat(
            timespec='seconds')}
        values[TURNS_KEY] = turns(values) + 1  # a new drawing: every card drawn before it is refused 'changed' (D820 (3))
        Encounter.objects.filter(pk=locked.pk).update(state=LEFT_OUT, user_values=values, updated_at=timezone.now())
        audit.record(locked.workspace, LEFT_OUT_EVENT, encounter=locked, actor=user, **press_numbers(press),
                     turn=next_turn(locked.pk))
    return {'outcome': 'left_out'}


def next_turn(encounter_id) -> int:
    """The place of a document's next leave-out or bring-back row among its rows of the two (1 for its first): counted
    from the rows themselves under the document's lock, so it is the order they were written in - never the clock's
    (the lead's D827 (C), R18-MONEY-2: a host clock stepped back, or two rows stamped alike, reordered them; the latest
    leave-out a bring-back measures its time from is read by it, and billing's hold counts the rows, which alternate)."""
    rows = models.AuditEvent.objects.filter(encounter_id=encounter_id, event__in=(LEFT_OUT_EVENT, BROUGHT_BACK_EVENT))
    return rows.count() + 1


def row_turn(row) -> int:
    """A leave-out or bring-back row's turn (next_turn's), 0 for a row written before repair 18 carried one."""
    turn = row.data.get('turn') if isinstance(row.data, dict) else None
    return turn if type(turn) is int else 0


def turns(values) -> int:
    """How many times a person left the document out or brought it back (TURNS_KEY of its user_values ``values``)."""
    count = values.get(TURNS_KEY) if isinstance(values, dict) else None
    return count if type(count) is int and count > 0 else 0


def _left_out(encounter) -> bool:
    """Whether ``encounter`` is a batch's file left out by a person, before any round, not destroyed."""
    return (encounter.state == LEFT_OUT and encounter.destroyed_at is None and is_bulk(encounter)
            and not Round.objects.filter(encounter_id=encounter.pk).exists())


def _back_refused(enc, seen, digest):
    """Why a bring-back of ``enc`` is refused for what no payment changes, or None: left out no more, a closed practice,
    a left-out page that no longer shows it, a live document of the same bytes (one live document a file: named)."""
    if not _left_out(enc):
        return dict(NOT_LEFT_OUT_ANSWER)
    if jobs.practice_closed(enc.workspace_id):
        return {'outcome': 'refused', 'error': ERRORS['closed']}
    if not drawn_from(enc, seen):
        return CHANGED_ANSWER
    live = practice_duplicate(enc.workspace_id, digest) if digest else None
    if live is not None:
        return {'outcome': 'refused', 'reason': 'duplicate', 'document': str(live.pk), 'error': ERRORS['duplicate']}
    return None


def bring_back(encounter, user, *, membership=None, seen=None, press=None) -> dict:
    """Bring a left-out document back (the lead's D820 Q2: an accidental Don't code it is recoverable, durably - no time
    limit and no finish): NEEDS_DATE again with its date record as it was - the readings' dates offered again on its
    card, never filled (the page draws every card's box empty) - and BROUGHT_BACK_EVENT with the press's numbers and the
    milliseconds since the leave-out, never a date nor the button's words; never judged by press_check. Decided under the
    person's membership lock (``membership``), the practice's lock on the file's bytes (as intake takes it), billing's
    restart guard (the account) and the document's own lock, in that order:
    - refused in its own words while the document is not left out (NOT_LEFT_OUT_ANSWER: another tab brought it back -
      never 'not_waiting', BRK-6), in a closed practice ('closed'), when the left-out page it was pressed on no longer
      shows it (``seen``: CHANGED_ANSWER - every leave-out and bring-back is a new drawing, TURNS_KEY, BRK-2), while a
      live document of the same bytes exists (naming it: one live document a file, BRK-4) - each told before billing's
      guard reads the funds, then read again under the document's lock (the lead's D827 (E), R18-MONEY-1: no payment
      changes them) - and by billing when what is available cannot hold it again (billing's code, its sentence naming the
      bring-back, true at the file's stored price: back_words - the bring-back restores the hold: billing counts a document whose latest leave-out or
      bring-back row, in the order they were written in, is a bring-back - so it is admitted as a restart is, BRK-3;
      D827 (C));
    - never read, settled or coded by itself after it (BRK-1): a file held for a paused reading is left as stop_document
      leaves one (reason 'stopped', stopped_at set), so no release, sweep or tick reads it again; its card offers Read
      again. Nothing is queued, read or settled here."""
    if not _left_out(encounter):  # a look first, with no lock: told in its own words before billing is read
        return dict(NOT_LEFT_OUT_ANSWER)
    first = (models.SourceRevision.objects.filter(encounter_id=encounter.pk, number=1).select_related('source_file')
             .first())
    digest = getattr(getattr(first, 'source_file', None), 'sha256', None)
    try:
        with transaction.atomic():
            if membership is not None and not _reviewer_now(membership.pk):
                return {'outcome': 'refused', 'error': ERRORS['access']}
            if digest:
                lock_bytes(encounter.workspace_id, digest)  # an upload of the same bytes meanwhile: one after the other
            refused = _back_refused(Encounter.objects.get(pk=encounter.pk), seen, digest)  # before the funds are read
            if refused:
                return refused
            with billing.restart_guard(encounter):
                locked = Encounter.objects.select_for_update().get(pk=encounter.pk)
                refused = _back_refused(locked, seen, digest)
                if refused:
                    return refused
                now = timezone.now()
                values = dict(locked.user_values) if isinstance(locked.user_values, dict) else {}
                read = dict(values.get(DATE_READ_KEY)) if isinstance(values.get(DATE_READ_KEY), dict) else {}
                held_file = read.get('reason') == 'hold'
                if held_file:  # never read again by the release: stopped, as its Stop would leave it (BRK-1)
                    read['reason'] = 'stopped'
                values[DATE_READ_KEY] = {**read, 'brought_back_by': str(user.pk),
                                         'brought_back_at': now.isoformat(timespec='seconds')}
                values[TURNS_KEY] = turns(values) + 1  # a new drawing (D820 (3))
                Encounter.objects.filter(pk=locked.pk).update(
                    state=NEEDS_DATE, user_values=values, updated_at=now,
                    **({'stopped_at': locked.stopped_at or now, 'stopped_by': locked.stopped_by or user} if held_file else {}))
                # the time since its latest leave-out - the latest by the rows' turns, never the clock (D827 (C)): a row
                # written before repair 18 carries none, and only those are ordered by their stamps
                left = max(models.AuditEvent.objects.filter(encounter_id=locked.pk, event=LEFT_OUT_EVENT),
                           key=lambda row: (row_turn(row), row.created_at), default=None)
                since = max(0, round((now - left.created_at).total_seconds() * 1000)) if left else None
                audit.record(locked.workspace, BROUGHT_BACK_EVENT, encounter=locked, actor=user, **press_numbers(press),
                             since_left_out_ms=since, turn=next_turn(locked.pk))
    except billing.Refused as exc:  # what is available cannot hold it again: nothing written
        return {'outcome': 'refused', 'error': back_words(exc.code, encounter), 'billing': exc.code}
    return {'outcome': 'brought_back'}


def read_again(encounter, user=None, *, automatic=False, membership=None, seen=None, press=None) -> dict:
    """Have a document in NEEDS_DATE whose reads were not made, or not answered (READ_AGAIN), read again: back to
    READING with a fresh date job, kept in the queue as the batch's work is - a person's request (``user``: its job's
    key AGAIN_KEY, so a read refused before is sent again; a Stop the person had asked for is lifted, as a Resume lifts
    one) or, for a hold released, the worker's own (``automatic``: HELD_KEY, the reads the hold refused sent again - the
    operator's release is the act that asks for them - and the date job's own requester kept). Refused while a hold stands (the hold's release reads them again), in a closed practice,
    or for a document no longer waiting. A read of it sent with no outcome known is not sent again before an operator
    reconciled it (_ai_read); the others are made around it. Its audit row names who asked and why it waited - never a
    date - and, for a person's, the numbers of the press that asked (``press``: the lead's D817 (G))."""
    with transaction.atomic():
        if membership is not None and not _reviewer_now(membership.pk):
            return {'outcome': 'refused', 'error': ERRORS['access']}
        locked = Encounter.objects.select_for_update().get(pk=encounter.pk)
        values = dict(locked.user_values) if isinstance(locked.user_values, dict) else {}
        read = values.get(DATE_READ_KEY) if isinstance(values.get(DATE_READ_KEY), dict) else {}
        if (locked.state != NEEDS_DATE or locked.destroyed_at is not None
                or Round.objects.filter(encounter_id=locked.pk).exists() or not is_bulk(locked)):
            return dict(NOT_WAITING_ANSWER)
        if not drawn_from(locked, seen):  # what the person's card was drawn from (``seen``), under this lock
            return CHANGED_ANSWER
        # a closed practice's own sentence, once the access, the waiting and the card checked (a card drawn before the
        # close: 'changed') - before not_again, never "enter it", refused there too (my own attack on repair 19, R19S-1's
        # class; REFUTE-20's R20S-3) - and before a hold: nothing reads it again there (R8-READS-4)
        if jobs.practice_closed(locked.workspace_id):
            return {'outcome': 'refused', 'error': ERRORS['closed']}
        if not can_read_again(read) or (automatic and (read.get('reason') != 'hold' or locked.stopped_at is not None)):
            return {'outcome': 'refused', 'error': ERRORS['not_again']}
        if jobs.standing_holds().exists():  # a held document is read again by the release; any other is not
            held_now = read.get('reason') == 'hold' and locked.stopped_at is None
            return {'outcome': 'refused', 'error': ERRORS['paused' if held_now else 'paused_again']}
        first = Job.objects.filter(encounter_id=locked.pk, kind=DATE_JOB).order_by('created_at').first()
        requester = user if user is not None else getattr(first, 'requested_by', None)
        values[DATE_READ_KEY] = {'source': None, 'reason': None, 'again': {
            'reason': read.get('reason'), 'by': str(user.pk) if user is not None else None,
            'at': timezone.now().isoformat(timespec='seconds')}}
        if not automatic:  # a person's Read again, from the document's card: its reads are its own (D652 (2))
            values[CARD_KEY] = {'act': 'again', 'by': str(user.pk) if user is not None else None,
                                'at': timezone.now().isoformat(timespec='seconds')}
        Encounter.objects.filter(pk=locked.pk).update(state=READING, user_values=values, updated_at=timezone.now())
        if not automatic:
            jobs.clear_stop(locked)  # the person asks for the read again: their own Stop is lifted, as a Resume does
        key = f'{DATE_JOB}:{locked.pk}:{HELD_KEY if automatic else AGAIN_KEY}:{uuid.uuid4()}'
        jobs.enqueue(DATE_JOB, encounter=locked, revision=locked.current_revision, key=key, requested_by=requester)
        _keep_in_queue(locked.pk)
        audit.record(locked.workspace, AGAIN_EVENT, encounter=locked, actor=user, reason=read.get('reason'),
                     automatic=automatic, **press_numbers(press))
    return {'outcome': 'reading'}


def can_read_again(read) -> bool:
    """Whether a waiting document's reads may be made again: it waits for one of READ_AGAIN, or a read of it was not made
    for one of them beside the reason it waits for (REFUTE-5's R5-READS-3: a busy read hid behind A's too_long, an old
    date or the referee's unsure)."""
    not_made = read.get('not_made') if isinstance(read.get('not_made'), list) else []
    return read.get('reason') in READ_AGAIN or any(item in READ_AGAIN for item in not_made)


def awaiting_check(encounter, waiting=None) -> bool:
    """Whether a date read of the document was sent with no outcome known and no operator has reconciled it (or one is
    left sending or reserved by a worker that stopped): that read is not sent again before someone has looked, as the
    coding path's Resume waits, and the page says so (REFUTE-4's DATE4-2). ``waiting``: the set of such documents'
    ids, read once for a whole list (checking_ids)."""
    if waiting is not None:
        return encounter.pk in waiting
    return Run.objects.filter(encounter_id=encounter.pk, purpose__in=DATE_PURPOSES, reconciled_at__isnull=True,
                              state__in=(Run.UNKNOWN, Run.SENDING, Run.RESERVED)).exists()


def checking_ids(ids) -> set:
    """The documents among ``ids`` awaiting an operator's check of a date read (awaiting_check), in one query."""
    return set(Run.objects.filter(encounter_id__in=list(ids), purpose__in=DATE_PURPOSES, reconciled_at__isnull=True,
                                  state__in=(Run.UNKNOWN, Run.SENDING, Run.RESERVED))
               .order_by().values_list('encounter_id', flat=True).distinct())


# The release's work a tick (REFUTE-15's R15S-1; REFUTE-16's R16S-1 and R16S-2). A tick lists the held files once, the
# oldest first, and serves them in turns: the practice least recently served first - one never served before any that
# was, then the one whose held file is the oldest - and within it the uploader least recently served, likewise: one batch
# of theirs a turn, their newest held one (the owner's one batch of a person's at a time, D636), and a file a person took
# over from its card a turn of its own. A turn costs one look for its uploader's rule and one for each file read again,
# its rule read again under the uploader's lock (REFUTE-12's R12S-2); a tick takes HELD_LOOKS looks at most and ends at a
# hold standing again, and a turn the budget cut short is the next tick's first (_held_cursor: the worker's own memory).
# So a practice's oldest held file is read again on its practice's first turn, never behind another practice's volume
# (R16S-2: the newest first across practices, one practice's oldest file waited behind all of another's 2,000 newer ones,
# tick 22), and every practice with held files has its turn within ceil(P / 4) ticks of P such practices - a turn takes
# at most 1 + BULK_FILES_PER_BATCH looks, so a tick of 100 completes four. And no look reads an uploader's history
# (R16S-1: each read every document and sent row of theirs, 79 s a tick at 20,000 earlier documents): which of their
# batches run is read from the work queued (_running_batches), their newest held batch from the tick's list, and whether
# a batch of theirs may still be sent - the whole rule, sending - only once they have sent a file lately (the counter
# note_sent hits, _sends): a person who sent none within SENDING_SECONDS has no batch being sent.
HELD_LOOKS = 100
SENT_SCOPE = 'bulk.sent'  # studio.rate's counter of the batch files a person sends (note_sent), a minute at a time
SENT_WINDOW = 60
_held_cursor = {}  # 'turn': the turns served so far; 'served': {('practice', id) or ('lane', id, lane): its last turn};
# 'cut': (practice, lane) of the turn the last tick cut short - this tick's first (the lead's D817 (F): REFUTE-17's R17S-2)


def _held_files():
    """Every bulk document left waiting because a hold stood when its date was read (reason 'hold'), not stopped, in an
    open practice: what the release reads again (a closed practice's is never read again: REFUTE-7's R7-MONEY-5)."""
    return Encounter.objects.filter(state=NEEDS_DATE, destroyed_at__isnull=True, workspace__closed_at__isnull=True,
                                    stopped_at__isnull=True, **{f'user_values__{DATE_READ_KEY}__reason': 'hold'})


def _held_list() -> list:
    """Every held file, the oldest first - the work the release has, read in one statement whatever anyone's history:
    [(pk, practice, uploader, batch, taken over from its card, created_at)]."""
    return list(_held_files().annotate(batch=KT(f'user_values__{BATCH_KEY}'),
                                       card=ExpressionWrapper(Q(user_values__has_key=CARD_KEY), output_field=BooleanField()))
                .order_by('created_at', 'pk')
                .values_list('pk', 'workspace_id', 'created_by_id', 'batch', 'card', 'created_at'))


def _running_batches(user) -> set:
    """``user``'s batches whose own work still runs - those running() reads (_running, _reachable): a date read queued or
    running of a file still reading its date, or a first round queued or running (not a Resume's, no round after it), of
    their files not taken over from a card and not destroyed - read from the work queued or running, never from the
    person's documents: it costs what the queue holds, whatever their history (REFUTE-16's R16S-1)."""
    live = (Job.objects.filter(state__in=(Job.QUEUED, Job.RUNNING), encounter__created_by_id=getattr(user, 'pk', None),
                               encounter__destroyed_at__isnull=True, encounter__user_values__has_key=BATCH_KEY)
            .exclude(encounter__user_values__has_key=CARD_KEY))
    later = Round.objects.filter(encounter_id=OuterRef('encounter_id'), number__gt=1)
    work = (live.filter(kind=DATE_JOB, encounter__state=READING)
            | live.filter(kind=jobs.CODE).exclude(idempotency_key__contains=':resume:').exclude(Exists(later)))
    return {value for value in work.order_by().values_list(f'encounter__user_values__{BATCH_KEY}', flat=True).distinct()
            if batch_id(value)}


def _sends(user, since) -> int:
    """How many batch files ``user`` sent in the windows that start at or after ``since`` (note_sent's counter) - read
    through the counter's own key, never from their history (REFUTE-16's R16S-1)."""
    return rate.count(SENT_SCOPE, user.pk, since=since)


class _Held:
    """An uploader as the release looks at them, once a tick: which of their batches run (_running_batches), their newest
    held batch (``newest``, from the tick's list) and how many files they sent lately (_sends since ``since``) - the
    whole rule of a batch that may still be sent (sending: their documents and sent rows) read only once they have sent
    one (REFUTE-16's R16S-1). A batch of theirs waits (``waits``) while another of theirs runs, a newer held one of
    theirs is not read yet, or one of theirs may still be sent; once the release reads a file of it again it runs
    (``reads``); for every file the rule is read again (``again``), under the uploader's lock."""

    def __init__(self, user, newest, since):
        self.user, self.newest, self.since = user, newest, since
        self.running = _running_batches(user)
        self.sent = _sends(user, since)
        self.groups, self.checked = None, {}

    def sends(self, batch):
        if not self.sent:
            return None  # none sent by them since SENDING_SECONDS: no batch of theirs is being sent (sending reads the same)
        if self.groups is None:
            self.groups = _sent_groups(self.user)
        return sending(self.user, batch, groups=self.groups, checked=self.checked)

    def waits(self, batch) -> bool:
        batch = str(batch)
        if self.running - {batch}:
            return True
        if batch not in self.running and self.newest not in (None, batch):
            return True
        return self.sends(batch) is not None

    def again(self, batch) -> bool:
        """The rule read again for a file of ``batch`` (REFUTE-12's R12S-2): another batch of theirs started since runs,
        or they sent a file since the look - the whole rule then read again."""
        batch = str(batch)
        if _running_batches(self.user) - {batch}:
            return True
        sent = _sends(self.user, self.since)
        if sent != self.sent:
            self.sent, self.groups, self.checked = sent, None, {}
            return self.sends(batch) is not None
        return False

    def reads(self, batch):
        self.running.add(str(batch))


def read_held_again(limit: int = 500) -> int:
    """Every bulk document left waiting because a hold stood when its date was read (reason 'hold') read again by
    itself once no hold stands - at every tick of the worker's maintenance (REFUTE-3's R3-DATE-2: one practice's
    refused read ended every practice's queued date reads for good, and its release read none again) - in its turn,
    one batch of a person's at a time (the owner's D636; the lead's D652 (2)): a batch's held files only while no other
    batch of its uploader's runs and none of theirs may still be sent (sending: stopped, full, closed, its person's role
    ended, or no file of it stored or sent for SENDING_SECONDS - so an upload paused part-way goes on when its person goes
    on, and one plainly left holds the older batch no longer: REFUTE-12's R12S-1), their newest held batch first - the
    one an upload may still be sending, never cut part-way (REFUTE-11's R11S-1, REFUTE-10's R10S-3) - the rule read again
    for every file it reads again, under the uploader's account lock, the lock intake reads the rule under (REFUTE-12's
    R12S-2; my own attack on repair 11's release). A file a person took over from its card is its own work, read again
    in its turn with no rule. The held files are served in turns, the oldest first - practices, then their uploaders
    (the comment above HELD_LOOKS: REFUTE-16's R16S-2) - HELD_LOOKS looks and ``limit`` files a tick at most, a tick
    ending at a 'paused' refusal - a hold stands again: the next tick once it is released goes on from that turn
    (REFUTE-15's R15S-1). How many were read again."""
    from . import session_store  # here: the lock intake takes first (its lock order)

    if jobs.standing_holds().exists():
        return 0
    held = _held_list()
    if not held:
        _held_cursor.clear()
        return 0
    since = timezone.now() - timedelta(seconds=SENDING_SECONDS + SENT_WINDOW)
    newest, practices = {}, {}
    for pk, practice, by, batch, card, at in held:
        lane = ('file', pk) if card or by is None else ('person', by)
        if lane[0] == 'person':
            newest[by] = str(batch)  # the list is the oldest first: each person's last is their newest held batch
        practices.setdefault(practice, {}).setdefault(lane, []).append((pk, str(batch), at))
    served = _held_cursor.setdefault('served', {})
    live = {('practice', practice) for practice in practices} | {
        ('lane', practice, lane) for practice, lanes in practices.items() for lane in lanes}
    for key in [key for key in served if key not in live]:  # the memory keeps only what is still held
        del served[key]
    turn = _held_cursor.get('turn', 0)
    tick = {'looks': 0, 'queued': 0, 'people': {}}

    def first(files):
        return files[0][2], str(files[0][0])

    cut = _held_cursor.pop('cut', None)
    while practices and tick['looks'] < HELD_LOOKS and tick['queued'] < limit:
        if cut is not None and cut[1] in practices.get(cut[0], {}):  # the turn the last tick cut short, first
            practice, lane = cut
        else:
            practice = min(practices, key=lambda key: (served.get(('practice', key), -1),
                                                       min(first(files) for files in practices[key].values()), str(key)))
            lane = min(practices[practice], key=lambda key: (served.get(('lane', practice, key), -1),
                                                             first(practices[practice][key]), str(key)))
        cut = None
        lanes = practices[practice]
        ended = _held_turn(lane, lanes[lane], newest, since, tick, limit, session_store)
        if ended != 'done':  # cut short by the budget, or a hold stands again: the next tick's first
            _held_cursor['cut'] = (practice, lane)
            break
        turn += 1
        served[('practice', practice)] = served[('lane', practice, lane)] = turn
        del lanes[lane]
        if not lanes:
            del practices[practice]
    _held_cursor['turn'] = turn
    return tick['queued']


def _held_turn(lane, files, newest, since, tick, limit, session_store) -> str:
    """One turn of the release (read_held_again): a file taken over from its card read again; or an uploader's newest
    held batch in this practice read again, file by file, while its rule lets it - 'done', 'cut' when the tick's budget
    ran out before its last file, or 'paused' when a hold stands again."""
    def read(encounter):
        answer = read_again(encounter, automatic=True)
        if answer.get('outcome') == 'reading':
            tick['queued'] += 1
        elif answer.get('error') in (ERRORS['paused'], ERRORS['paused_again']):
            return 'paused'
        return answer.get('outcome')

    kind, by = lane
    if kind == 'file':
        tick['looks'] += 1
        encounter = Encounter.objects.filter(pk=files[0][0]).first()
        return 'paused' if encounter is not None and read(encounter) == 'paused' else 'done'
    batch = newest.get(by)
    files = [item for item in files if item[1] == batch]
    if not files:  # their newest held batch is in another practice: this one's wait for it
        return 'done'
    people = tick['people']
    if by not in people:  # the uploader's rule, looked at once a tick
        tick['looks'] += 1
        user = models.User.objects.filter(pk=by).first()
        people[by] = _Held(user, batch, since) if user is not None else None
    person = people[by]
    if person is None or person.waits(batch):
        people[by] = None
        return 'done'
    for pk, _batch, _at in files:
        if tick['looks'] >= HELD_LOOKS or tick['queued'] >= limit:
            return 'cut'
        tick['looks'] += 1
        encounter = Encounter.objects.filter(pk=pk).first()
        if encounter is None:
            continue
        with transaction.atomic():
            session_store.lock_accounts([by])
            if person.again(batch):  # a batch of theirs started since runs, or may still be sent: theirs wait
                people[by] = None
                return 'done'
            outcome = read(encounter)
        if outcome == 'paused':
            return 'paused'
        if outcome == 'reading':
            person.reads(batch)
    return 'done'


# How long after its last file a batch's page may still be sending it (sending): a member's idle limit, 15 minutes -
# longer than any wait the page tells its person (nginx's limit, "try again in a few minutes"; its own 3 minutes for
# an answer), and as long as a session with no act of its person's stays signed in (REFUTE-12's R12S-1)
SENDING_SECONDS = settings.SESSION_IDLE_MEMBER_SECONDS


def _sent_groups(user) -> dict:
    """Each of ``user``'s batches by its files stored and its files sent (SENT_EVENT): its first and last, its files
    stored, its practice - what sending reads, read once (the release reads it once an uploader a tick: _Held).
    {(batch, workspace_id): {'batch', 'workspace_id', 'first', 'last', 'files'}}"""
    mine = (Encounter.objects.filter(created_by_id=getattr(user, 'pk', None), user_values__has_key=BATCH_KEY)
            .annotate(batch=KT(f'user_values__{BATCH_KEY}')))
    sent = (models.AuditEvent.objects.filter(actor_id=getattr(user, 'pk', None), event=SENT_EVENT)
            .annotate(batch=KT('data__batch')))
    groups = {}
    for found, stored in ((mine, True), (sent, False)):
        for item in (found.values('batch', 'workspace_id').order_by()
                     .annotate(first=Min('created_at'), last=Max('created_at'), files=Count('pk'))):
            group = groups.setdefault((item['batch'], item['workspace_id']), {**item, 'files': 0})
            group['first'], group['last'] = min(group['first'], item['first']), max(group['last'], item['last'])
            group['files'] += item['files'] if stored else 0
    return groups


def sending(user, batch, *, groups=None, checked=None):
    """``user``'s batch begun after ``batch`` (its first file stored later) whose page may still be sending it - the
    newest, should more than one be - or None: an older batch's held files are read again only once there is none
    (read_held_again; REFUTE-12's R12S-1: the release read an older held batch again whenever nothing of its person's
    ran at that instant, and the newer batch, paused part-way - offline, late, a limit, a session, a file to look at -
    had its next files refused). What the server records decides it: the page sends a batch's files one after another,
    each as soon as the one before is answered, and stops only for its person's press - so a batch is no longer being
    sent once it is full (settings.BULK_FILES_PER_BATCH), stopped (record_stop), in a closed practice or one where its
    person no longer uploads, or once no file of it has been stored for SENDING_SECONDS: plainly left. A file of it
    sent after that meets the older batch read again and is refused, naming it (D636). A file of it sent counts as a
    file stored does, whether it was stored or refused on its own (note_sent, SENT_EVENT; REFUTE-13's R13S-1: a batch
    whose files so far were each refused - one the practice already holds, one not a PDF - or whose "Upload these
    again anyway" was still to choose, held nothing stored, and the release cut it). ``groups``: _sent_groups(user),
    read already; ``checked``: what is known of each newer batch's practice, Stop and role, kept between calls (the
    release's, once a tick: REFUTE-15's R15S-1)."""
    groups = _sent_groups(user) if groups is None else groups
    starts = [group['first'] for (name, _workspace), group in groups.items() if name == str(batch)]
    if not starts:
        return None
    start = min(starts)
    recent = timezone.now() - timedelta(seconds=SENDING_SECONDS)
    found = sorted((group for (name, _workspace), group in groups.items() if name != str(batch) and group['first'] > start
                    and group['last'] >= recent and group['files'] < settings.BULK_FILES_PER_BATCH),
                   key=lambda group: group['first'], reverse=True)
    checked = {} if checked is None else checked
    for group in found:
        key = (group['batch'], group['workspace_id'])
        if key not in checked:
            workspace_id = group['workspace_id']
            checked[key] = not (batch_id(group['batch']) is None or jobs.practice_closed(workspace_id)
                                or batch_stopped(workspace_id, group['batch'], user)
                                or not models.Membership.objects.filter(
                                    user_id=getattr(user, 'pk', None), workspace_id=workspace_id, active=True,
                                    role__in=(models.Membership.OWNER, models.Membership.REVIEWER)).exists())
        if checked[key]:
            return group['batch']
    return None


def held(encounter) -> bool:
    """A bulk document waiting because a hold stood when its date was read (reason 'hold') and not stopped: its date is
    read again by itself once the hold is released (read_held_again), and its coding starts if the readings settle it -
    so a Stop still has something to stop (REFUTE-4's R4-MONEY-1)."""
    if encounter.state != NEEDS_DATE or encounter.destroyed_at is not None or encounter.stopped_at is not None:
        return False
    values = encounter.user_values if isinstance(encounter.user_values, dict) else {}
    read = values.get(DATE_READ_KEY) if isinstance(values.get(DATE_READ_KEY), dict) else {}
    # (a closed practice's is never read again: read_held_again skips it - REFUTE-7's R7-MONEY-5)
    return read.get('reason') == 'hold' and is_bulk(encounter) and not jobs.practice_closed(encounter.workspace_id)


def stop_document(encounter, user, *, membership=None) -> dict:
    """The one Stop of a document - its own page's (studio.api.stop), each file of a batch's (POST /api/bulk/dates
    {id, stop} or {batch, stop}), any client's - and its one set of sentences (D612's third principle). Decided under
    the document's row lock, from the row read under it, so a hold's release or a read's end landing at that moment is
    met as it is, never answered "nothing to stop" (REFUTE-5's R5-READS-2, R5-MONEY-2: a release's re-read committed
    between the Stop's look and its lock, every later file of the batch was told so, then read, coded and charged):
    - held for a paused reading: the read the release would make is not made (reason 'stopped', the Stop kept, as
      studio.jobs' Stop keeps one) - 'stopped' (REFUTE-4's R4-MONEY-1);
    - a stage queued or running (its date read, its coding review): studio.jobs' own Stop - queued, it is cancelled
      ('stopped': a read left with no job waits for the person at once); a coding step already sending finishes and
      nothing after it starts ('stopping', said so: REFUTE-5's R5-READS-1); a date read sending stops at its next send;
    - anything else: refused, with what it is (waiting for its date; nothing running).
    ``membership``: the person's, read again under its row lock first (REFUTE-3's R3-ACCESS-2). ``jobs``: how many of
    studio.jobs' jobs it stopped (the document page's answer); the batch's answers leave it out (_answer)."""
    with transaction.atomic():
        if membership is not None and not _reviewer_now(membership.pk):
            return {'outcome': 'refused', 'error': ERRORS['access']}
        locked = Encounter.objects.select_related('workspace').select_for_update(of=('self',)).get(pk=encounter.pk)
        if locked.destroyed_at is not None:
            return {'outcome': 'refused', 'error': ERRORS['nothing_to_stop']}
        if held(locked):
            values = dict(locked.user_values)
            values[DATE_READ_KEY] = {**values[DATE_READ_KEY], 'reason': 'stopped'}
            now = timezone.now()
            Encounter.objects.filter(pk=locked.pk).update(user_values=values, stopped_at=now, stopped_by=user,
                                                          updated_at=now)
            audit.record(locked.workspace, 'pipeline.stopped', encounter=locked, actor=user, jobs=0)
            return {'outcome': STOP_STOPPED, 'jobs': 0}
        active = list(Job.objects.filter(encounter_id=locked.pk, state__in=(Job.QUEUED, Job.RUNNING))
                      .values_list('kind', 'state'))
        if active or locked.state == READING:
            count = jobs.stop_encounter(locked, user)
            stopped_now(Encounter.objects.get(pk=locked.pk))
            sending = any(kind != DATE_JOB and state == Job.RUNNING for kind, state in active)
            return ({'outcome': STOP_STOPPING, 'note': STOPPING_TEXT, 'jobs': count} if sending
                    else {'outcome': STOP_STOPPED, 'jobs': count})
        if locked.state == NEEDS_DATE and is_bulk(locked):
            return {'outcome': 'refused', 'error': ERRORS['waits_for_person']}
        return {'outcome': 'refused', 'error': ERRORS['nothing_to_stop']}


def stopped_now(encounter) -> None:
    """After a member's Stop: a bulk document in READING whose date job was cancelled - none queued or running - waits
    for the person now ('stopped'), not at the sweep's next pass; one whose read runs stops at its next send (the
    stage reads the Stop) and waits then."""
    if encounter.state == READING and is_bulk(encounter) and not Job.objects.filter(
            encounter_id=encounter.pk, kind=DATE_JOB, state__in=(Job.QUEUED, Job.RUNNING)).exists():
        _needs(encounter, 'stopped')


# --- the sweep -------------------------------------------------------------------------------------------------------

def sweep(workspace_id=None) -> int:
    """Every bulk document left in READING with no date job queued or running - its job cancelled by a Stop, an expired
    queue or a closed practice, or ended by a dead worker - moved to NEEDS_DATE ('not_run'), for the person: studio.
    maintenance's tick (every 60 s) and every read of the list (``workspace_id``: that practice's only). How many."""
    found = Encounter.objects.filter(state=READING, destroyed_at__isnull=True)
    if workspace_id is not None:
        found = found.filter(workspace_id=workspace_id)
    active = Job.objects.filter(kind=DATE_JOB, state__in=(Job.QUEUED, Job.RUNNING))
    moved = 0
    for encounter in found.exclude(pk__in=active.values('encounter_id'))[:500]:
        if not is_bulk(encounter):
            continue
        # a member's Stop says so (and offers Read again); any other end of its job is 'not_run'
        if _needs(encounter, 'stopped' if encounter.stopped_at else 'not_run').get('date') == 'needs_person':
            moved += 1
    return moved


# --- the batch: its practice, its person, its files, one at a time (D555 X1 and X3; REFUTE-2's K1 and P-PERSON) -------

def practice_id(value):
    """The practice a batch file names (the page sends the practice its batch was started in: a UUID's text), or
    None."""
    return batch_id(value)


def batch_documents(batch):
    """Every document of the batch ``batch`` (a UUID), in any practice, destroyed ones included."""
    return Encounter.objects.filter(**{f'user_values__{BATCH_KEY}': str(batch)})


def batch_elsewhere(batch, workspace_id, user) -> bool:
    """Whether the batch already holds a document ``user`` uploaded in another practice than ``workspace_id`` (one
    batch, one practice: X1). Another person's documents are never read here: a batch is its practice's and its
    person's own, so an id another practice uses tells this caller nothing (REFUTE-3's R3-ACCESS-5)."""
    return batch_documents(batch).filter(created_by=user).exclude(workspace_id=workspace_id).exists()


def batch_other_person(batch, user, workspace_id) -> bool:
    """Whether the batch already holds a document another person uploaded in this practice (one batch, one person:
    REFUTE-2's P-PERSON - a second sign-in on the same browser must never put its person's name on the first person's
    batch)."""
    return batch_documents(batch).filter(workspace_id=workspace_id).exclude(created_by=user).exists()


def lock_batch(batch) -> None:
    """The batch's own lock, in the caller's transaction (a two-key advisory lock: its first key the bulk upload's own,
    apart from every one-key lock of studio.jobs and studio.maintenance): two files of one batch are taken one after
    the other, so two people's first files of one batch at one moment never both join it (REFUTE-3's R3-ACCESS-6)."""
    from django.db import connection

    value = uuid.UUID(str(batch)).int
    with connection.cursor() as cursor:
        cursor.execute('SELECT pg_advisory_xact_lock(%s, %s)', [BATCH_LOCK_KEY, (value % 2_147_483_647)])


BATCH_LOCK_KEY = 0x42554C4B  # 'BULK': the first key of a batch's lock (lock_batch)
BYTES_LOCK_KEY = 0x42595445  # 'BYTE': the first key of a practice's lock on one file's bytes (lock_bytes)


def lock_bytes(workspace_id, digest) -> None:
    """The practice's lock on one file's bytes, in the caller's transaction (two keys, as lock_batch's): two uploads of
    the same bytes in two batches at one moment - two people, two tabs - are taken one after the other, so the second
    finds the first's document (practice_duplicate) and is answered as such, never made a second time (my own attack on
    repair 3)."""
    from django.db import connection

    value = uuid.UUID(str(workspace_id)).int ^ int(digest[:30], 16)
    with connection.cursor() as cursor:
        cursor.execute('SELECT pg_advisory_xact_lock(%s, %s)', [BYTES_LOCK_KEY, value % 2_147_483_647])


def practice_duplicate(workspace_id, digest):
    """A document of the practice - not destroyed, not left out, not one the practice chose not to code - whose first
    file has the sha256 ``digest``: the same bytes the practice already holds, uploaded in an earlier batch or on their
    own (REFUTE-3's MONEY-1: a file already coded was made, coded and charged again when it came back in another
    batch), or None. A file left out (LEFT_OUT) or not coded by the practice's choice (release 4.1's Don't code it,
    state.NOT_CODED) was never coded, and each is told "upload it again" to code it: taken again, as a new document
    (REFUTE-12's R12-MERGE-2: the not-coded one was answered "uploaded earlier")."""
    return (Encounter.objects.filter(workspace_id=workspace_id, destroyed_at__isnull=True, revisions__number=1,
                                     revisions__source_file__sha256=digest)
            .exclude(state__in=(LEFT_OUT, state.NOT_CODED)).order_by('created_at').first())


def batch_duplicate(workspace_id, batch, digest):
    """The document of the batch, in its practice and not destroyed, whose first file has the sha256 ``digest`` - the
    same bytes already uploaded in this batch (X3: a file sent again after a sign-in, or chosen twice) - or None."""
    return (batch_documents(batch).filter(workspace_id=workspace_id, destroyed_at__isnull=True,
                                          revisions__number=1, revisions__source_file__sha256=digest)
            .order_by('created_at').first())


def batch_full(workspace_id, batch) -> bool:
    """Whether the batch already holds the most files a batch takes (settings.BULK_FILES_PER_BATCH, the owner's D636),
    destroyed ones included."""
    return batch_documents(batch).filter(workspace_id=workspace_id).count() >= settings.BULK_FILES_PER_BATCH


# --- what the customer reads -----------------------------------------------------------------------------------------

def _iso(value) -> str:
    """A timestamp as the contract carries it (studio.customer.iso's form): UTC, to the second, with Z."""
    return value.astimezone(dt_timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')


def progress_block(encounter, now, can_review: bool = False) -> dict:
    """The encounter's progress block while it waits for its date (studio.customer.progress_json's shape): READING is
    'queued' and busy, so the page polls it and finds round 1 when it starts - and offers an owner or reviewer its Stop
    (REFUTE-3's Q3-S1: a file read for its date could not be stopped; studio.api.stop stops its read); NEEDS_DATE and
    LEFT_OUT are 'earlier' - no coding round, no steps - with their own sentence; a document held for a paused reading
    (held) is 'queued' and busy like READING - read again and coded by itself once reading resumes - its Stop offered
    (REFUTE-4's R4-MONEY-1). No Resume or Retry."""
    waiting = encounter.state
    queued = waiting == READING or held(encounter)
    values = encounter.user_values if isinstance(encounter.user_values, dict) else {}
    read = values.get(DATE_READ_KEY) if isinstance(values.get(DATE_READ_KEY), dict) else {}
    # a reading the person stopped is said so (REFUTE-7's R7-READS-7: "could not be read for certain" was said of a file
    # nothing read), and a closed practice's file is never said to be read again (R7-MONEY-5)
    message = (HELD_MESSAGE if queued and waiting != READING
               else jobs.CLOSED_MESSAGE if waiting == NEEDS_DATE and jobs.practice_closed(encounter.workspace_id)
               else LEFT_OUT_CLOSED_MESSAGE if waiting == LEFT_OUT and jobs.practice_closed(encounter.workspace_id)
               else LEFT_OUT_COPY_MESSAGE if waiting == LEFT_OUT and live_copy(encounter) is not None
               else STOPPED_MESSAGE if waiting == NEEDS_DATE and read.get('reason') == 'stopped'
               else NOT_STARTED_MESSAGE if waiting == NEEDS_DATE and read.get('reason') in ('billing', 'not_started')
               else MESSAGES[waiting])
    return {'phase': 'queued' if queued else 'earlier', 'busy': queued, 'started_at': None,
            'finished_at': None, 'server_time': _iso(now),
            'message': message,
            'can_stop': queued and bool(can_review), 'can_resume': False, 'can_retry': False, 'error': None}


def readiness_block(waiting, encounter=None, person=False) -> dict:
    """The readiness block of a bulk document before its round 1: its one blocker - in a closed practice the closed
    practice's own sentence, a left-out file's (R18S-1) and a waiting or held file's (the lead's D836 (C), R19S-1); a
    left-out file's while a live copy of its bytes stands, the file there again (my own attack on repair 18); and the
    left-out one said per reader (``person``: a person who reviews in the practice reads it - told what to do; every
    other reader told who can: R19S-2)."""
    held_now = encounter is not None and held(encounter)  # (never in a closed practice: held)
    closed = waiting in (NEEDS_DATE, LEFT_OUT) and encounter is not None and jobs.practice_closed(encounter.workspace_id)
    copy = waiting == LEFT_OUT and encounter is not None and not closed and live_copy(encounter) is not None
    return {'draft': False, 'approved': False,
            'blockers': [HELD_BLOCKER if held_now else LEFT_OUT_CLOSED_BLOCKER if closed and waiting == LEFT_OUT
                         else NEEDS_DATE_CLOSED_BLOCKER if closed else LEFT_OUT_COPY_BLOCKER if copy
                         else LEFT_OUT_OTHERS_BLOCKER if waiting == LEFT_OUT and not person else BLOCKERS[waiting]]}


def retry_refused(encounter, waiting, agent=False) -> str:
    """The retry's 409 for a bulk upload with no round (studio.api.retry): its state's sentence - but in a closed
    practice the practice's own, where giving its date and bringing it back are refused too (the lead's D827 (E),
    R18S-1); and a left-out file's while a live document of its bytes stands (my own attack: its bring-back is refused
    'duplicate'); a held file's, to every reader, what the server then does (the lead's D840 (C), R20S-1); to an automated
    account (``agent``) said of whoever does it (the lead's D836 (C), R19S-2)."""
    if jobs.practice_closed(encounter.workspace_id):
        return jobs.CLOSED_MESSAGE
    if waiting == LEFT_OUT and live_copy(encounter) is not None:
        return LEFT_OUT_COPY_MESSAGE
    if waiting == NEEDS_DATE and held(encounter):
        return RETRY_HELD
    return (RETRY_OTHERS if agent else RETRY_REFUSED)[waiting]


def live_copy(encounter):
    """A live document of ``encounter``'s own bytes (practice_duplicate of its first file), or None: for a left-out file,
    the document a bring-back is refused for ('duplicate'), which its words name instead of Bring it back."""
    first = (models.SourceRevision.objects.filter(encounter_id=encounter.pk, number=1).select_related('source_file')
             .first())
    digest = getattr(getattr(first, 'source_file', None), 'sha256', None)
    return practice_duplicate(encounter.workspace_id, digest) if digest else None


def _item(value, keys) -> dict:
    """``value`` (a stored offer) with ``keys`` alone, each a string, an int page or a true or false this_encounter
    (what read B said of its date's event), else None."""
    out = {}
    for key in keys:
        item = value.get(key) if isinstance(value, dict) else None
        out[key] = (item if key == 'page' and type(item) is int and 0 < item <= MAX_PAGE else
                    item if key == 'this_encounter' and type(item) is bool else
                    item if key not in ('page', 'this_encounter') and isinstance(item, str) else None)
    return out


def date_read_json(encounter, waiting=None, closed=None) -> dict:
    """What the practice is told of a bulk document's date, or of a single upload's that its specialty check read
    (first_words): once settled, where it came from (the reads that agreed, a referee siding with one of them, or a
    person) with the words that state it; while it waits, why, and what is offered -
    the referee's pick, or the date both reads gave, to confirm with one click (``suggested``), and the reads'
    own dates with their words (``found``: 'a' the note's text, 'b' the pages as printed); whether the person may have
    its reads made again (``again``), and whether a read of it sent with no outcome known waits for an operator's check
    first, never sent again before (``checking``: REFUTE-4's DATE4-2). ``waiting``: awaiting_check's set for a list. A
    waiting document of a closed practice waits for 'closed', whatever stopped its date - never for a reading that
    resumes, nor offered a read again: nothing reads it again or codes it there (REFUTE-8's R8-READS-4, REFUTE-9's
    R9-CARD-3 and R9S-4); ``closed``: whether its practice is closed, when the caller has read it (a list), else read
    here for a document with a reason."""
    from .customer import shown  # here: studio.customer imports this module

    values = encounter.user_values if isinstance(encounter.user_values, dict) else {}
    read = values.get(DATE_READ_KEY) if isinstance(values.get(DATE_READ_KEY), dict) else {}
    source = read.get('source') if read.get('source') in SOURCES else None
    found = [_item(item, ('date', 'quote', 'read', 'event', 'this_encounter')) for item in read.get('found') or []
             if isinstance(item, dict) and isinstance(item.get('date'), str) and isinstance(item.get('quote'), str)]
    for item in found:  # what a read wrote of the date's event: through the customer's display filter
        item['event'] = shown(item['event'])
        # the model-words item (the lead's D1154 and D1160 point 4): the words a read quotes are its own - read A's
        # matched to the PDF's text with case and compatibility forms folded, B's and the referee's possibly placed by
        # the page they name alone, so never VERIFIED in the owner's sense (the document's text, verbatim) - likewise
        item['quote'] = shown(item['quote'])
    suggested = read.get('suggested') if isinstance(read.get('suggested'), dict) else None
    if suggested is not None and isinstance(suggested.get('why'), str):  # the referee's own sentence, likewise
        suggested = {**suggested, 'why': shown(suggested['why'])}
    if suggested is not None and isinstance(suggested.get('quote'), str):  # and the words it offers the date from
        suggested = {**suggested, 'quote': shown(suggested['quote'])}
    reads = [name for name in read.get('reads') or [] if name in READS] if source in (AGREED, REFEREE) else []
    reason = read.get('reason') if isinstance(read.get('reason'), str) and source is None else None
    # a closed practice's waiting file waits for 'closed', whatever else stopped its date: nothing is read again or
    # coded there (REFUTE-8's R8-READS-4 for a held one; REFUTE-9's R9-CARD-3 and R9S-4 for the others, which offered a
    # read again every press of which was refused 'closed')
    if reason is not None and (jobs.practice_closed(encounter.workspace_id) if closed is None else closed):
        reason = 'closed'
    again = source is None and reason is not None and reason not in ('hold', 'closed') and can_read_again(read)
    checking = again and awaiting_check(encounter, waiting)
    # a left-out file whose bytes stand as another live document of its open practice's (live_copy): that document's id,
    # which its page links instead of a Bring it back refused 'duplicate' (the lead's D836 (C), R19-PAGEMERGE-2) - so a
    # left-out page drawn before the copy stood, or since it went, shows it no more ('changed', drawn_from)
    copy = None
    if encounter.state == LEFT_OUT and encounter.destroyed_at is None and not (
            reason == 'closed' or (jobs.practice_closed(encounter.workspace_id) if closed is None else closed)):
        live = live_copy(encounter)
        copy = str(live.pk) if live is not None else None
    return {'source': source,
            # every leave-out and bring-back of it so far: a card or a left-out page drawn before either shows it no
            # more (drawn_from; the lead's D820 (3))
            'turns': turns(values),
            'copy': copy,
            # the words a settled date was read from: a read's own (the model-words item), through the filter too
            'quote': shown(read.get('quote')) if isinstance(read.get('quote'), str) and source != PERSON else None,
            'page': read.get('page') if type(read.get('page')) is int and 0 < read['page'] <= MAX_PAGE and source != PERSON else None,
            'reads': reads,
            'reason': reason,
            # whether the person may have the reads made again (READ_AGAIN; a hold's are read again by themselves)
            'again': again,
            'checking': checking,
            'found': found if source is None else [],
            'suggested': (_item(suggested, ('date', 'quote', 'page', 'read', 'why'))
                          if suggested and isinstance(suggested.get('date'), str) and source is None else None)}


def row_json(encounter, shown_state: str, label: str, waiting=None, closed=None) -> dict:
    values = encounter.user_values if isinstance(encounter.user_values, dict) else {}
    service_date = values.get('service_date')
    corrected = values.get(jobs.CORRECTED_DATE_KEY)  # release 3's correction on the document: the date coding uses
    insurance = values.get('insurance')
    return {'id': str(encounter.pk), 'title': encounter.title, 'state': shown_state, 'state_label': label,
            'service_date': service_date if isinstance(service_date, str) and service_date else None,
            'service_date_corrected': corrected if dates.real_date(corrected) else None,  # REFUTE-3's PAGE-11
            'insurance': insurance if insurance in jobs.INSURANCE else 'unknown',
            'created_at': _iso(encounter.created_at),
            'date': date_read_json(encounter, waiting, closed)}


def list_rows(membership, batch, *, user=None) -> list:
    """The batch's documents in the practice (``batch``: a UUID) - every state, oldest first, at most the files a batch
    takes (settings.BULK_FILES_PER_BATCH): the page's progress of its batch. A document with a round shows its stored state, as the documents list does. (The
    practice's documents waiting for a person's date are no list of this page's any more: each is given its date on
    its own page, and the documents list shows just those - the lead's D630.)"""
    from . import customer  # here: studio.customer imports this module

    found = (Encounter.objects.filter(workspace_id=membership.workspace_id, destroyed_at__isnull=True,
                                      user_values__has_key=BATCH_KEY, **{f'user_values__{BATCH_KEY}': str(batch)})
             .only('pk', 'title', 'state', 'user_values', 'created_at', 'workspace_id', 'created_by_id')
             .order_by('created_at', 'pk'))
    rows = [encounter for encounter in found[:settings.BULK_FILES_PER_BATCH] if is_bulk(encounter)]
    coded = set(Round.objects.filter(encounter_id__in=[row.pk for row in rows]).order_by()
                .values_list('encounter_id', flat=True))
    waiting = checking_ids(row.pk for row in rows if row.state == NEEDS_DATE)  # one query for the list (DATE4-2)
    closed = jobs.practice_closed(membership.workspace_id)
    out = []
    for encounter in rows:
        shown = customer.stored_state(encounter, encounter.pk in coded)
        row = row_json(encounter, shown, customer.ROW_STATE_LABELS.get(shown, shown), waiting, closed)
        row['mine'] = user is not None and encounter.created_by_id == user.pk
        out.append(row)
    return out


def waiting(membership) -> int:
    """How many of the practice's documents wait for a person's date - each given it on its own page (the lead's D630):
    the number the bulk page says, beside its way to the documents list showing just those ("Need your date")."""
    return Encounter.objects.filter(workspace_id=membership.workspace_id, destroyed_at__isnull=True, state=NEEDS_DATE,
                                    user_values__has_key=BATCH_KEY).count()


def batch_id(value):
    """The batch's id as the page sends it (a UUID's canonical text), or None."""
    if not isinstance(value, str) or len(value) != 36:
        return None
    try:
        parsed = uuid.UUID(value)
    except ValueError:
        return None
    return parsed if str(parsed) == value.lower() else None

