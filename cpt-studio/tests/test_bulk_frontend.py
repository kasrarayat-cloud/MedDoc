"""The bulk upload's page script and stylesheet (studio/static/studio/bulk.js and bulk.css), held to the customer
surface's rules as billing.js is (tests/test_billing_frontend.py, whose readers are used here as they are) - and the
browser logic's own tests (tests/frontend/bulk.test.cjs, node) run, every test they declare.

No code built from a string and no markup written but through innerHTML; no request but through the page's registry
(window.CPTStudio.api: the page's build, the CSRF header, this origin, the page's own handling of a session that ended)
and no address but the bulk upload's three; one thing kept in the browser - the batch, in this tab's session storage
under one key a person, through the browser wiring alone (the lead's ruling D555, X3; REFUTE-2's L2) - and nothing else
anywhere; no navigation away and no form posted; no
handler, style attribute or form target in what it draws; no regular expression look-behind (Safari before 16.4 would
refuse the whole file); no name in the page's one global scope; the customer words (the shared denylist and
tests/test_frontend.py's words); no design token defined and every token read with a fallback; every class its own
(bulk-) or one of the shared look's few it draws with; the page shell loads it after billing.js; and the two files'
own size budget, measured with the size gate's instrument (WhiteNoise's gzip)."""
import re
import shutil
import subprocess
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

from tests.test_billing_frontend import CODE_FROM_STRINGS, COST, DENYLIST, FORBIDDEN, REWRITTEN, whitenoise_gzip

ROOT = Path(settings.BASE_DIR)
STATIC = ROOT / 'studio' / 'static' / 'studio'
SCRIPT = STATIC / 'bulk.js'
STYLES = STATIC / 'bulk.css'
NODE_TESTS = ROOT / 'tests' / 'frontend' / 'bulk.test.cjs'
BULK_ADDRESSES = {'/api/encounters', '/api/bulk', '/api/bulk/dates'}
# The shared look's classes the view draws with, so it looks as the dashboard does (styles.css defines each); every
# other class is the file's own, bulk- prefixed
SHARED_CLASSES = {'card', 'section-heading', 'heading-row', 'drop-zone', 'button', 'primary', 'secondary',
                  'small-badge', 'form-error', 'empty-state', 'chip', 'state-tile'}
# ... and a class a browser reads, never a look - styled nowhere: notranslate, which a page translation leaves untouched
# (Code it's words, the lead's D817 (D))
BROWSER_CLASSES = {'notranslate'}
# The two files' budgets, gzipped as WhiteNoise serves them (D-X-71's instrument), set in the open by the bulk upload's
# first commit: measured there at 10,235 B (bulk.js) and 1,334 B (bulk.css), each given room for the refutation's
# repairs. Moving one is a change made in the open, with its figures in its commit: bulk.js's moved 12,500 -> 15,000 B
# with the independent refutation's repair (D555: the one-click confirm, the batch kept through a sign-in, its
# practice, its pace, the polls) - 10,551 B at 63682b1b9, 13,952 B with the repair (bulk.css 1,344 -> 1,394 B); and
# 15,000 -> 17,000 B with repair 2 (REFUTE-2 and the owner's D566: the readings' words and sources, the list kept
# under the person while the view refreshes, the batch's new stops, one kept batch a person) - 15,526 B by gzip -9 at
# repair 2 (bulk.css 1,394 -> 1,537 B); and 17,000 -> 24,000 B with repair 3 (REFUTE-3, wf_f321f7d2-988: a read applied
# only when it is the newest, Confirm reading the rows on the page, the upper part drawn in parts and the list kept in its
# place, focus kept, the list's errors, insurance, the batches waiting, read again, files already in the practice) -
# 21,712 B at the HIGH's commit, from 15,626 B at 5f43c91eb, the same instrument; and 24,000 -> 27,000 B with repair 4
# (REFUTE-4: a relist carried out only by the read the person's act asked for, a row changed since drawn told in place,
# a Leave out holding no reading's date, the focus put back after every act and poll, the batch's Stop reaching every
# file it can stop) - 24,844 B with the page's repair, from 22,428 B at 56b3c1a36, the same instrument; and 27,000 ->
# 29,000 B with repair 5 (REFUTE-5 and the lead's D612: the focus moved by the person's acts alone, a touched row drawn
# again by their own Confirm or Show alone, the batch's one Stop and each file's own words, the batches still going
# from the server; and its own attack's R5A-1..6: a date box typed in part, a control a refresh would take from under
# the focus, the batch's Stop kept after its files are chosen again, a choice shown in place) - 27,060 B at the paused
# WIP c1b49d027 (recorded there as 26,995 B, a figure taken before its last edits), 28,237 B at this repair's head, from
# 25,187 B at f04c61a0c, WhiteNoise's own gzip; and 29,000 -> 32,000 B with repair 6 (REFUTE-6 and the lead's D621: one
# act at a time with its timeout and its own words in a status place always there, a row's controls following its state,
# no refresh drawing a part that holds a control - the batch's table and the going card written in place) - 30,926 B
# with the page's repair, 31,171 B at this repair's head (its own attack: R6A-1..3), from 28,237 B at fdc035415, the
# same instrument; and 32,000 -> 31,500 B with repair 7 (REFUTE-7 and the lead's D626: the page static between the
# person's acts - steady(), the notices, the row's change mark, the batch head and foot, a read's every draw deleted;
# the page smaller) - 31,209 B with the page's repair (105,847 B raw), 31,303 B at this repair's head (106,148 B raw; its
# own attack: R7A-1, R7A-2), from 31,435 B at e3b860265 (108,265 B raw). Repair 8 (the lead's D630: the list of dates,
# its rows, Confirm, Leave out and Read again deleted; each file's Stop and the document's "Needs your date" card added)
# keeps both budgets, its figures in REPAIR-8.md; repair 9 keeps them too. 31,500 -> 32,000 B with repair 10 (REFUTE-10
# and the lead's D643: the card told a read that is not the person's act and saying it in a place of its own, a late
# answer read as a poll is, the page's uploading out of use for another batch of the person's alone, a press or a choice
# then said and its files named, a held file's row, the focus led past a control out of use) - 31,820 B at its page's
# edit, from 31,080 B at 89699c9ab (WhiteNoise's gzip; 106,866 B raw from 104,155 B). 32,000 -> 32,500 B with repair 11
# (REFUTE-11 and the lead's D652: a card's act in flight kept out of use where the page draws it anew, the date sent
# never kept as typed, the held words for one batch at a time, the focus led on past a control drawn out of use, a kept
# batch's words) - 32,159 B at its page's edit, from 31,951 B at b9a5c8c50 (107,928 B raw from 107,273 B); bulk.css
# keeps its 2,000 B (1,993 B, from 1,987 B: every room counted in lines, the drop zone quiet out of use). Repair 12 kept
# both. 32,500 -> 33,000 B with repair 13 (REFUTE-13: the card's act out of use until its own read has drawn it - the
# lead's D637 - a refusal because its document waits no more read again, an end said where the person is) - 32,629 B
# at its page's edit, from 32,448 B at f07b41dc8 (109,421 B raw from 108,881 B); bulk.css keeps its 2,000 B (1,995 B,
# from 1,993 B: two rooms grown in lines, one rule fewer). 33,000 -> 33,500 B with repair 14 (REFUTE-14: a card's act
# writes in and puts in use its own card alone - R14-CARD-4 - a refusal as its document waits no more said where the card
# was until the person moves on - R14-PAGE-1 - ends landing away said together, the late words there promising no read
# - R14-PAGE-2, R14-PAGE-3) - 33,222 B at its page's edit, from 32,629 B at 15569d6ec (111,201 B raw from 109,421 B);
# bulk.css keeps its 2,000 B (1,995 B, unchanged). 33,500 -> 35,500 B with repair 16 (the lead's D809, REFUTE-16: no
# draw of the card makes a sendable box - the person's typed date its first chip, "Your date"; a chip's change said in a
# live region, the chip pressed, Code it naming its date; the box a text box of the person's typing, month/day/year;
# the empty-box words right for the card, cleared once met; the focus after a double press; how the date was chosen
# sent) - 34,862 B at its page's edit, from 33,487 B at 46087c798 (115,959 B raw from 111,827 B), 638 B left for the
# next round; and bulk.css 2,000 -> 2,300 B - 2,170 B, from 1,995 B: a pressed chip's look at its own size, Code it's
# room for the longest date it names (in line heights), the empty-box words' room kept once met. 35,500 -> 38,200 B with
# repair 16b (the lead's D813: the card marks where the page lands the focus on its redraw; the person's own date on a
# line of its own, exactly as typed, never a chip's; the room that keeps a control that fills or sends from where another
# stood; the record of each press sent with its date; a future date refused on the page) - 37,792 B at its page's edit,
# from 34,862 B at dcad71d61 (125,025 B raw from 115,959 B), 408 B left; and bulk.css 2,300 -> 2,600 B - 2,517 B, from
# 2,170 B: the own line's room in lines, the room's element out of the flow until grown, the browser's scroll anchoring
# off where the room is. 38,200 -> 40,000 B with repair 17 (the lead's D817: the room on every draw of a bulk document's
# page, grown from what stood at that draw alone and bounded by the screen, a route's first draw kept from the list it
# was taken from; a pressed suggestion never the person's however it comes back; the record true to its press; Code it
# out of a page translation's reach, its words written only when they change; a stale label sending nothing; every
# card act's press) - 39,587 B at its page's edit, from 37,792 B at 0a1f80fc2 (130,946 B raw from 125,025 B),
# 413 B left; bulk.css keeps its 2,600 B (2,517 B, unchanged). 40,000 -> 42,500 B with repair 17b (the lead's D820 and
# D822: a press whose Code it words were written under it sends nothing; Code it's words kept by the page's own record,
# a translator's words told from a stale label in a sentence of their own; Bring it back on a left-out document's own
# page, its act and its press; the room after a route kept from the point it was pressed on) - 41,425 B at its page's
# edit, from 39,587 B at a82dd90f0 (137,933 B raw from 130,946 B), 1,075 B left; and bulk.css 2,600 -> 2,800 B -
# 2,676 B, from 2,517 B: nothing inside Code it takes a press, the translation sentence's room in lines. 42,500 ->
# 45,000 B with repair 19 (the lead's D836: a press begun before a painted frame showed Code it's words void; every press
# heard kept in the order it began, each with its own beginning and input, each click its own pointer's; the left-out
# words; the live copy's link; the translation sentence's room in the Tab order) - 44,495 B at its page's edit, from
# 42,265 B at 6990bbca4 (147,533 B raw from 140,503 B), 505 B left; bulk.css keeps its
# 2,800 B (2,737 B, unchanged).
BUDGETS = {'bulk.js': 45000, 'bulk.css': 2800}
# the tests of the page's findings and principles that must be declared and pass (repair 8, the lead's D630: those of
# the former list of dates dropped or moved to the document's card - each named in REPAIR-8.md)
NAMED_TESTS = (
    "a batch uploads one file at a time; a file refused on its own does not stop it; billing's refusal stops it, and each file's row says why it was not uploaded",
    "nginx's limit stops the batch, and trying again sends the same files with the same keys (the 60 s spacing's wait gone: D636)",
    'a list of another practice than the one the page shows is never drawn',
    'a batch is bound to the practice it was started in: every file names it, whatever the session says later',
    'X3: a session that ends mid-batch keeps the batch before the page leaves, and after the sign-in the same files go on in the same batch with the same keys, the uploaded ones never sent again',
    "X4: the view's own refreshes, every 5 s while its rows move, are marked as polls - never the person's activity (B5)",
    "P-INS: a batch kept through a sign-in sends the insurance its rows show, the same for all or each file's own",
    'L1: a practice closed mid-batch stops the batch: every later file would be refused the same way',
    "P-PERSON (page): a file of another person's batch stops the batch, with nothing to try again",
    'L2: a batch kept for one person survives another person signing in on the same tab',
    "W1, restated for the owner's D636: the one-batch-at-a-time answer says the other batch is still read and coded, never that it is still being uploaded",
    "D636: a full batch stops the upload - its rest is the next batch's, chosen once this one finishes: nothing goes as another batch, Try again out of use",
    "a batch is kept only for the person who started it, never under a second sign-in's name",
    'PAGE-2: the insurance sent is the insurance each row shows - the one select out of use while each file has its own',
    'PAGE-3, restated by D630: a read that fails is said in a line of its own and read again - nothing drawn, the page as it was',
    'PAGE-4: Stop after this file is never replaced while the files go, so a press on it is never lost',
    'PAGE-9: another practice mid-batch leaves the batch on the screen, sending; a batch of another practice is kept',
    'PAGE-10: files chosen after a kept batch is offered go on in it, whether or not their fingerprints match',
    "PAGE-12, restated for the owner's D636: a full batch's first rows keep their state after it stops, and the reads end once nothing moves",
    'PAGE-13: a kept batch taken up again counts only the files it sends',
    'MONEY-1 (page): a file the practice already holds is named, never sent again by itself, and goes again only when chosen',
    'MONEY-3 and MONEY-4: no word of billing says uploads stop where billing refuses nothing',
    "Q3-S1 (page): the reads of a batch's dates are stopped in one act from the batch",
    "R4-PAGE-6: an act whose own control goes puts the focus on what comes next - never the page's body",
    "R4-PAGE-6: a 5 s read writes the batch's rows in place - the link that has the focus keeps it",
    "R4-PAGE-4: a document a read showed moving, gone since, is said gone - and the reads and the batch's Stop end",
    'R4-PAGE-5: the insurance radio the person chose keeps the focus when its part is drawn again',
    "R4-QUEUE-2 and R4-MONEY-1 (page): the batch's Stop reaches every file still read, coded or held, and says what it could not stop",
    "R4A-3: a 5 s read due when the person acts is never asked meanwhile - their own act's read alone draws the view",
    "R5-PAGE-1: a 5 s read never focuses anything - the batch's heading is drawn once, and the page is never scrolled to it",
    'R5-PAGE-4: Upload leads the focus to the status place, never to Stop after this file',
    "R5-PAGE-5 and R5-READS-5: each refusal of the batch's Stop is said in its own words in the status place - each file's row says where it stands",
    "R5-READS-1 (page): a coding step already sending is said to be stopping, in the document page's own words",
    "R5-MONEY-1 (page): the person's batches still going are offered their Stop from the server - after a reload, in a new tab, after Choose other files",
    'D612 first principle (sweep): every focus() of the page passes preventScroll, and no poll or read moves the focus',
    "D612 third principle (sweep): every Stop the page sends is the server's one Stop - of a batch, or of a file's document (D630)",
    "D612 fourth principle (sweep): a page that holds no batch rebuilds the going batch's Stop from the server, whatever its files do - one batch a person (D636)",
    'R5A-2: a 5 s read never takes away a control, nor the one that holds the focus - and a Stop that reaches nothing is answered by the server, in its words',
    "R5A-3: the same files chosen again after a reload keep the batch's Stop - the server's, until the batch's own rows offer it",
    "R5A-6: a 5 s read never draws a part again for the person's own choice already shown - the Upload button and the select stay under the pointer",
    "R6-PAGE-2: while one act is sent every act control is out of use - the batch's Stop pressed again, Show the new list: none pressed and dropped unsaid (one batch going: D636)",
    "R6-PAGE-4: a Stop that fails is said as a Stop, in its own words - from the batch's card, a file's row or the going card",
    "R6-PAGE-6: no refresh draws again a part that holds a control - the going card's Stop and the batch card's buttons stay under a press",
    "R6-PAGE-7: no act leaves a busy mark or another act's refusal behind - each act's words replace the last",
    'R6-MONEY-1 (page): a file refused because its batch was stopped stops the upload, said in its rows - nothing offered to try again, nothing kept',
    "R6-MONEY-2 (page): a batch going in another practice of the person's is offered its Stop, named by its practice - a viewer of this practice included",
    "R6-READS-3 (page): a batch's nothing to stop is not said beside the files the same Stop stopped - a batch out of reach is (one batch: D636)",
    "D621 fifth principle (sweep): from every act's press until its answer every control of the view is out of use - an upload's own Stop apart - the status place says which act is sent, and an act not answered in time is said",
    "D621 sixth principle (sweep): every act's outcome and failure is said in its own words, in a status place that is always there",
    "D621 seventh principle (sweep): each control follows its state alone - a file's Stop in use only while a Stop reaches the file, a going batch's only while it goes, back in use the moment it does again",
    "D626 (A) (sweep): nothing but the person's own act changes the page - every 5 s read and every act's read leaves every element, its attributes and its words as they were, but the words of the places a read writes in, and nothing scrolls",
    "D626 (B) (sweep): every refusal of an act - the page's own as much as the server's - is said in the status place",
    "R7-PAGE-2, restated for one batch going (D636): a 5 s read that finds another batch going than the card shows draws nothing - the card's Stop where it was, out of use with its words, the new one said, Show draws it",
    "R7-PAGE-3: the view's own read holds every control until it has drawn the view, and an upload's end draws nothing",
    "R7-PAGE-6: an upload refused - no file chosen, the documents not attested - is said in the status place, as every act's refusal is",
    "R7-READS-2: in another practice a 5 s read draws nothing - the batch's Stop stays the element it was, and a press on it is sent",
    'R7-PAGE-5: files dropped while an act goes are said once, and still said once it is answered',
    'R7-PAGE-7: Show the new list in another practice, with no batch on the page, says the page is of another practice - never a batch',
    'R7-PAGE-8, restated for the controls that remain: a focused Stop a read found out of reach stays in use under the focus - and once the focus leaves it, it is out of use, with no read after',
    "R7-PAGE-9 and R7-MONEY-2 (page), restated for the owner's D636: the going card holds one batch, named by its time and how many files - never a file's title (R8-MONEY-1) - its Stop named beginning with its words, then its batch, the answer naming it",
    "R7-READS-5: in another practice the page stops reading once nothing of the person's batches is read or coded",
    "R7-READS-6 and R7-MONEY-3: once the batch is stopped - by the person's own Stop, or a file refused for it - nothing is offered that its stop would refuse",
    'R7A-2: the view opened while its own read fails says so - it never says "Loading…" while nothing loads',
    'R6A-7: a view drawn anew for another practice while an act went is read once the act ends - never left loading',
    'R6A-6: the buttons an upload draws as it ends are out of use until its own read is answered - a Stop pressed then is not taken unsaid',
    'R6A-1: files dropped while an act goes are not taken - nothing drawn then can be pressed and lost',
    "R8-PAGE-3: each file's state is shown whole - why a file was not uploaded stays in its row after any act, in no tooltip",
    "R8-PAGE-2: an act's outcome has its own place, shown whole, which no read writes; a read's news is one short line of its own",
    "R8-PAGE-4 (D629 (13), sweep): every control's accessible name begins with its visible label - the page in each of its states, and the document's card",
    'R8-READS-1 and R8-READS-2, impossible now (D630; D629 (12) structural): no act of the bulk page sends anything of a document but its one Stop - never a date, a leave out or a read again - and a card sends its own document alone',
    "R8-PAGE-6: the upload's end leads the focus from its Stop after this file to the status place - never the page's body",
    'R8-PAGE-7: a read that finds nothing new writes nothing - no live region, no place, is written again with the same words',
    'R8-PAGE-5: a read refused because CPT Studio was updated says to reload the page - never that it is read again soon',
    "R8-READS-3: the person's own Stop leaves nothing of the batch kept to go on with, and a Stop refused for access is not taken as one",
    'R8-READS-5: a going batch whose files a Stop reaches no more has its Stop out of use with its words - and any Stop of it names the batch as drawn',
    "D630: a file's own Stop is drawn with each file, in use only while a Stop reaches the file, named by the file - and sends the server's one Stop of its document",
    "D630: the status place says how many files need a date, written in place - and its way to them is the documents list's own filter",
    "D630, restated for the lead's D799: the document's card - why it waits, the suggested date with the note's words, the first of the readings' dates to pick (never filled in), a date box, Code it and Don't code it, Read again only where a reading can be made; none for a viewer; a settled date says where it came from",
    'D630 (R7-MONEY-1, moved): a reading the person stopped is filled in with nothing on its card - its suggested date is one to pick',
    "D630: the card's acts send its one document - its date, Don't code it, Read again - every control of it out of use until the answer, said whole in the card; a document that moved on is read again by the page",
    "D630, restated for the lead's D809: the card keeps what the person typed across the page's redraws - as its first chip, never in its box - picks a reading's date into its box, never carries a pick, and never sends a date that is not whole (A1, A4, R4-PAGE-7, moved)",
    'D629 (11) (static): no layout width comes from a text - every grid column can shrink to nothing, every text wraps, no word is cut short or left to a tooltip',
    "D636: choosing more files than a batch takes (the server's limit) takes none and says so before anything is sent - as many as it takes are taken, the view's words say the limit, and none is taken while it is not known",
    "D636: while a batch of the person's is still read or coded, choosing and uploading are out of use, one fixed sentence in the status place says why - in use again once it has finished, a read changing nothing else (D626 (A))",
    "D636: an upload refused because another batch of the person's runs stops in its words - each file says so - and the act's own read puts choosing and uploading out of use, the fixed sentence said",
    # refutation 9 (the lead's D637): the page and the card
    'R9-PAGE-1: the files not taken are named with why in a card of their own - kept through the upload until the person chooses again - and the status place never promises a list it does not draw',
    "R9-PAGE-2 (static): no rule moves the act's outcome to the view's end - on a short screen the foot stays, on a narrow one too the dock (the act's outcome and the news), on one 300 px tall or less the act's outcome",
    "R9-PAGE-4: a file's Stop kept in use under the focus after a read found nothing left for it to stop asks the server, and says its answer - never lost unsaid",
    'R9-PAGE-5: the batch this tab kept, stopped from the going card, is offered no more - its files chosen again start a new batch',
    'R9-PAGE-6: a file the person stopped is said stopped in its row, never as if it waited for the date that codes it',
    "R9-PAGE-7: a file whose answer never came is found by its document's name once a read lists it - its words and its Stop its document's - and the files never sent after it say they were not sent",
    "R9-CARD-2, restated for the lead's D652 (1): no Stop, Resume or Retry of the document page is beside the card, so none ends its keeping - drawn as the document stands once that changed (R10A-3), kept while it shows the document drawn",
    "R9-CARD-3: a closed practice's waiting document offers Don't code it alone - no date to give, no Code it, no Read again",
    "R9-CARD-4, restated for the lead's D809: a card's act whose answer did not come in time reads the document again, as its words say - drawn anew, the card keeps what was typed (its first chip, its box empty) and said",
    'R9-CARD-5: an automated account is drawn no card - a person confirms these dates',
    "R9-CARD-6 (the card): a date corrected on the document since is never said its date of service beside the date panel's",
    # refutation 10 (the lead's D643): the card's rule, and the page
    "R10-CARD-1: an answer that did not come in time ends nothing - its read is a poll's, the card kept as drawn under the typing, never drawn anew",
    "D643: a read that is not the person's act is said in the card's own place - what changed, the server not reached, a new build - and the card is never drawn anew by it",
    'R10-CARD-4: what a person typed is never carried into a later visit - a page drawn anew draws the document as it stands',
    "R10-CARD-5, restated for the held file's turn (R12-PAGE-1, R12-PAGE-4): a file held for a paused reading is said held in its row and its card - read again in its turn once reading resumes, coded if its date is settled",
    "R10-PAGE-1 and R10-PAGE-2: files chosen or dropped while another batch of the person's runs are each named with why, and a press of Upload, Try again or Upload these again then is said - never lost",
    "R10-PAGE-6: the page's own batch still read never stops its own files - Try again and a kept batch go on in it; another batch of the person's does",
    'R10-PAGE-3: an act that takes away its own control leads the focus past a control out of use - Choose other files while another batch runs',
    # my own attack on repair 10
    "R10A-2: a press sends what its card was drawn from, never what a read found since; refused as changed, the card is drawn as the document stands, with the date typed and the server's sentence",
    'R10A-3: a card is kept through a draw only while it shows the document drawn, so a press sends what it shows; a press refused as changed asks a read that draws whatever it reads',
    # refutation 11 (the lead's D652): the card's rules (1) and (3), the held words, the page's LOWs
    "R11-CARD-1 (D652 (1)): a card's act in flight keeps the card out of use wherever the page draws it anew - a route away and back - its words with it; its answer is said there, and no second act is sent beside it",
    "R11S-2 (D652 (3)): a card drawn anew carries only what the person typed or picked - never the reading's date its box was filled with - so the next press sends what the card shows",
    "R11-PAGE-2: files chosen while another batch of the person's runs, the focus on the chooser - drawn again out of use - lead it on to the part's heading, never the page's body",
    'R11-PAGE-3: a kept batch, or the page\'s own batch\'s rest, waiting while another batch of the person\'s runs is said so - never "the next batch", never told to choose files it cannot - and a new batch is still "the next batch"',
    'R11-CARD-2 and R11-PAGE-4 (static): every room a read writes in is counted in lines, never in em, so it grows with the text; the drop zone out of use keeps its look at rest under the pointer and a drag',
    # my own attack on repair 11
    "R11A-1 (my own attack, R11-CARD-1's class): a card's answer that lands while the person is on another document's page reads nothing - that page is not its to draw - and the card is drawn as its document stands when they come back",
    # refutation 12 (repair 12)
    "R12-CARD-2, restated for the lead's D809: a card drawn anew while its Code it goes - a route away and back - shows the date being sent, the person's own; a failed answer puts it in use with an empty box, the person's date its first chip - one press puts it back, and the next press sends it",
    "R12-CARD-2, restated for the lead's D799: a card drawn anew while its act goes, from a document changed meanwhile, shows the date being sent while it goes - and once it failed, the person's own date, never the card's new suggestion; refused as changed, the date typed is carried into the card drawn anew",
    "R12-CARD-3 (D643): a card drawn anew while its act goes keeps the room its late words take - given at the press - so the late answer writes words into a room that does not grow",
    "R12-PAGE-1 and R12-PAGE-4: a held file's words, in its row and on its card, are true of every held file - read again in its turn once reading resumes, coded if its date is settled - and its row's words are no longer than they were before repair 11 (3 lines at the Large font size)",
    "R12-PAGE-3: the page's own batch with nothing of it left to go on - every file uploaded, stopped by its person, full, its practice closed - is \"the next batch\" while another batch of the person's runs; only a batch that can go on is told it goes on",
    "R12S-3 and R12-PAGE-2: a batch's Stop that did not reach every file still read or coded says so beside what it stopped - the server's own sentence, never \"nothing is running\"",
    # refutation 13 (repair 13)
    "R13-CARD-1 (D637, every path that draws the card): typed in the box as each read or draw lands - polls, the own read, the route back, online again, the update notice, another tab, a hold released, a read's end, an export finishing, another document's act, a failure, refused as changed, the own read past its bound - the box, its date and the focus stay as the person left them, and the press sends what was typed",
    "R13-PAGE-1: a card's act whose answer lands while its card is not shown - the person on another page - is said where they are, its document named: never written into a card no longer on the page alone",
    "R13-CARD-3: a press on a card whose document waits no more - a held file's reading resumed - reads it again and draws it as it stands: its reading, and that reading's Stop; never the card left in use over a file being read",
    "R13-PAGE-3 and R13-PAGE-4 (static): a place a read writes keeps the room its longest words need at an 18 or 20 px minimum font - the going batch's counts two lines at every width; the card's news three lines in a card under 380 px wide, and the room the late words take at the press six lines there",
    # refutation 14 (repair 14; the class R14-CARD-1..3 is now the lead's D799's - the box empty - met in real Chromium by
    # tests/test_empty_box_browser.py, which restates repair 14's guard test, removed with the guard)
    "R14-CARD-4: a card's act whose own read lands after the person left and came back never puts the card drawn for another act back in use, nor writes in it - that act's own read draws the document as it stands",
    "R14-PAGE-1: a press refused because its document waits no more is said where its card was, until the person moves on - the document drawn as it stands below it, its date entered by a person never this press's",
    "R14-PAGE-2: card acts whose ends land while neither card is shown are said together where the person is - never the first replaced unsaid by the second",
    "R14-PAGE-3: a card act's answer that did not come in time, said where the person is away from its card, promises no read the page does not make",
    # repair 15 (the lead's D799: the card's box empty on every draw, the press guard removed; REFUTE-15's R15-CARD-1)
    "D799 (1): the card's box starts empty whatever the card is drawn for - the date a reading suggests is the first of the readings' dates to pick, with its words; a pick fills the box; Code it with the box empty sends nothing, says to choose or type the date first and puts the focus in the box",
    "D799 (1), R15-CARD-1, restated for the lead's D809: after a press refused as its document waits no more, the card drawn when it waits again carries the date the person typed on it - as its first chip, its box empty - with what was said; never the readings' suggestion, never a pick; nothing typed, its box is empty",
    "D799 (1), every path that draws the card: a route, a poll, online again or the tab shown again, a hold released, a press refused as changed, the route back - its box empty unless the person typed or picked a date on it, and Code it then sends nothing",
    "D799 (2): the second click of one gesture is not a choice on the card's four acts - Code it, Don't code it, Read again and a reading's date (event.detail > 1)",
    # repair 16 (the lead's D809: the card never draws a sendable box; the box takes only what the person types)
    'D809 (1), R16-CARD-1 and R16-CARD-2: no draw of the card makes a sendable box - drawn anew by the poll after its press was refused as it waited no more, or by its own read after a refusal as changed, its box is empty; the person\'s typed date is its first chip, "Your date", one press putting it back; a pick is never carried; Code it on the fresh card sends nothing',
    "D809 (1): a chip that fills or replaces the box is never silent - the date on Code it, the chip chosen pressed, the change said in a live region; a whole date typed is named on Code it too, and Code it sends how the date was chosen",
    "D809 (2), R16-CARD-3 and R16-PAGEMERGE-2: the box takes only what the person types - a text box with month/day/year, a whole date or nothing, a number pad on a phone, nothing remembered; never a date field, its picker or its default",
    "D809 (3), R16-CARD-4 and R16-PAGEMERGE-1: the empty-box words are right for every card - a reading's date to choose only where one is offered, the person's own where it is, neither on a card with none - and cleared once met by a pick or a whole date typed; the room they took stays, so nothing moves on a pick",
    "D809 (4), R16-CARD-5: a double press on Code it with the box empty leaves the focus in the box, as a single press does - the second click's own press took it back to Code it",
    # repair 16b (the lead's D813: the focus after a page-made redraw, the person's own date, the record of each press, a
    # future date refused on the page)
    "D813 (1): after a page-made redraw nothing on the card has focus - the poll after a press refused as it waits no more (the focus on the reading's Stop, on the refusal said, or lost), the act's own read after one refused as changed, another document, the route back while its act goes - the focus is on the card's note or heading, never a control or the box; a key in flight then reaches nothing of the card",
    "D813 (1) (static): the card marks the one place the page lands the focus on when it draws it anew - its note when it says something, else its heading, which takes the focus",
    "D813 (2): the person's own date - only a whole date they typed on this document, restored exactly as typed, on a line of its own kept on every card so the readings' dates keep their places, its words saying what it is, the focus left on it when pressed",
    "D813 (2) (static): the line for the person's own date is kept on every card that takes a date, empty until they typed one - so nothing moves when it is drawn; a closed practice's card has none",
    "D813 (4): Code it sends the record of its press beside the date - the draw it is sent from and the draw the date entered the box in, the time since the page last drew the card anew (none for a card a route drew) and since a chip last filled the box, the input that pressed and its repeat flag, and its own text",
    "D813 (5): a future date is refused on the page too - Code it names no date later than today and sends nothing for one, saying so; today's is named and sent",
    # repair 17 (the lead's D817: the room on every draw, a pressed suggestion never the person's, the record true to its
    # press, Code it out of a page translation's reach, a stale label sending nothing, every card act's press)
    "D817 (A), R17-CARD-1: the room on every draw of a bulk document's page - the reading page a route draws keeps the card's room, so the card the poll draws there is a page-made redraw: grown from what stood, and its press timed since that redraw",
    "D817 (A), R17-CARD-4: what stood is measured before the page writes anything of the document - a read's draw measures before it writes the heading, a route before it writes its loading view or the page",
    "D817 (B), R17-CARD-3: a pressed suggestion never returns as the person's, however it comes back - select-all and Delete then Undo, Backspace then Undo, Undo then Redo, the same digits typed again, edited away and back: a whole date in the box equal to a date a chip filled on this drawing is that chip's, shown pressed, sent as its choice - never 'typed', never offered as theirs",
    "D817 (C), R17-REC-1: since_fill_ms belongs to the drawing - a chip that filled the box on an earlier drawing is never timed on a later one, whatever drew it (a route away and back; the act's own read after a refusal as changed); a fill on this drawing is",
    "D817 (C), R17-REC-2: a heard key or pointer is used up at every press of Code it - sent or refused on the page - and counts only for the click it caused: a later click with no input of its own (a screen reader's, a script's) is recorded as a click",
    "D817 (D), R17-REC-3, R17S-1, R17-PAGEMERGE-1: Code it carries translate=\"no\" and the notranslate class, so a browser's page translation leaves its words as the page wrote them; they are written only when they change - never replaced under a press with the same words",
    "D817 (E), R17-REC-4, R17-PAGEMERGE-2: a stale label sends nothing - at a press, Code it's words that do not name the box's date (local midnight passed since they were written, or any other mismatch) send nothing: Code it names the date, the card says to check it and press again, the focus in the box; the next press sends it, its record holding",
    "D817 (G), R17S-3: Don't code it and Read again send the record of their press, as Code it does - the drawing pressed on, the drawing a date entered the box in, the times since the page's redraw and a chip's fill, the input that pressed, its repeat flag and the button's own words",
    # repair 17b (the lead's D820: the void press, translation told from staleness, Bring it back, the Left out filter;
    # D822: the narrower room after a route)
    "D820 (2), B3 and B1: a press whose Code it words were written between its pointerdown or key and its click sends nothing - Code it names the date, D817 (E)'s words, the focus in the box; the next press sends; a key press whose words were written before its keydown sends at once",
    "D820 (3), B5, PAGE-CAUSES: the page tells translation from staleness by its own record - Code it words that are not the page's own last-written words send nothing and say so (translation), never written over; the page's own words naming another or no date keep D817 (E) exactly - never \"reload\"",
    "D820 (2) and (3) (static): nothing inside Code it takes a press (pointer-events none) and the translation sentence has a room of its own in lines; Code it carries the page's own record of its words (data-day), translate=\"no\" and notranslate on the whole button, no element of a date of its own",
    "D820 Q2 (1) (static): a left-out document's own page draws Bring it back in the card's place, below the room, for a person who reviews in its open practice - never for a viewer, a closed practice, or a document of another state",
    "D820 Q2 (1): Bring it back reopens the card - its own act, its press recorded, its page's seen - drawn anew EMPTY (no chip pressed, Code it naming no date), the focus on its note; refused as no longer left out, the document drawn as it stands with that act's own words (never \"not waiting\"); refused for a live copy, said in place; never drawn for an automated account; Don't code it's own read draws it in the card's place",
    "D822, restated for the lead's D827 (D): after a route the room is kept from the one control the route was pressed on - its point, with 12 px around it, so a slow double tap's second tap a finger's width off meets nothing that fills or sends - never every control of the list that stood; none when no pointer press made the route (a key, Back, a script)",
    "D820 Q2 (7): the documents list's state filter offers Left out beside Need your date",
    # repair 18 (the lead's D827: Code it's words never written by the box's change, an assistive activation recorded as
    # one, the duplicate's link)
    "D827 (A), R18-REC-1: Code it's words are never written by the box's change (its blur, an Enter in it) - only by the person's input, a chip, a page draw or D817 (E)'s own relabel: local midnight passed with the box focused, the box then left, and Code it still names no date",
    "D827 (A), R18-REC-1 (B3 by every path): at local midnight - Etc/GMT+8 and Etc/GMT-13 - a press whose Code it named no date when it was activated sends nothing: a screen reader's activation (the focus moved first, then its pointer events), one on a Code it already focused, a mouse, a touch, a pen, Tab then Enter - Code it names the date, D817 (E)'s words, the focus in the box; the next press of the same kind sends it, recorded as it was pressed",
    "D827 (B), R18-REC-2: an assistive activation is recorded as one - a click whose press began with no pointerdown before the focus moved to the control, or whose mousedown carries detail 0, is recorded event 'click' with no pointer, on Code it, Don't code it, Read again and Bring it back; a real mouse, touch and pen keep their records - a screen reader's focus or a Tab before a real mouse press included",
    "D827 (E), R18-PAGEMERGE-3 (b): a bring-back refused for a live copy of its file says the server's words and links that document - never naming it by a title this page wears too",
    # repair 19 (the lead's D836: the press begun before its words were painted is void, every press used up by its own
    # click, the left-out words, the live copy's link, the translation sentence's room in the Tab order)
    "D836 (A), R19-REC-1: a press that began before the page painted its last write of Code it's words is void - nothing sent, Code it names the date, D817 (E)'s words, the focus in the box: two presses queued behind one long task - a mouse's, a pen's, a touch's, a screen reader's - at local midnight in Etc/GMT+8 and Etc/GMT-13 and after a fill the page did not hear send nothing; the press after a painted frame sends, recorded as it was pressed",
    "D836 (B), R19-REC-2: heard inputs and press beginnings kept in order and used up in order - two taps queued behind one long task keep true records (pointerup, touch each) on Code it, Don't code it, Read again and Bring it back, by their pointerIds and by their order alone",
    "D836 (B), L20: an abandoned press's input never credits a later click - a touch turned into a scroll (pointercancel), a long press (contextmenu), a press with no click put away by a later click of another pointer, by the next press of its own pointer, by a key that makes no click and by a draw of the card - each later click recorded as it was made, judged by its own beginning",
    "D836 (A), (B): the page hears what the rules need - its frames by requestAnimationFrame, a press that ends without a click (pointercancel, contextmenu), and a press's beginning before its input (pointerdown and keydown heard first)",
    "R19-PAGEMERGE-1: a left-out file's words after Don't code it are true since Bring it back - never \"it will not be coded\"",
    "R19-PAGEMERGE-2, restated for R20-PAGEMERGE-3: a left-out file whose bytes stand as a live document again (date_read.copy) draws that document's link, \"Open the other document\", in the card's place - its sentence said by the progress message alone - never a Bring it back the server refuses 'duplicate' - for a reviewer and a viewer; none to an id that is not one",
    "R19-PAGEMERGE-4: the translation sentence's room, fixed at the press, is reachable by the keyboard (in the Tab order, so the keys scroll it) and stays a status place a screen reader hears whole",
    # repair 20 (the lead's D840: a held Space one press, a screen reader known by the mouse's signs alone, the copy's
    # link kept by the room and said once, the translation room given up)
    "D840 (A), R20-CARD-1 and R20-REC-1: a held Space is one press - its auto-repeated keydowns begin none, so its keyup is its own press's input and its click is recorded 'keyup' on Code it, Don't code it, Read again and Bring it back; Enter held keeps every keydown a press of its own (each click recorded 'keydown'); nothing is left over - a later quick Space or Enter on the same button keeps its own record",
    "D840 (B), R20-REC-3: a screen reader's activation after a stale touch press is recorded as one - two fingers that made no click on the button, or a finger resting on it, never take its mousedown's detail nor stop the focus's sign: {event 'click', pointer ''} on Code it, Don't code it, Read again and Bring it back; a real mouse, tap and pen keep their records - after a stale touch press, and after Tab moved the focus with no press",
    "D840 (C), R20-CARD-2: the live copy's link drawn in Bring it back's place is among the controls the room keeps away from where a control of another kind stood - a stray second tap after the 'changed' redraw never follows it",
    "D840 (C), R20-PAGEMERGE-3: the copy sentence is said once on the page - the progress message says it; the card draws only its link, whose words stand alone",
    "D840 (C), R20-PAGEMERGE-4: the translation sentence's room gives up its Tab stop and its fixed height once the status place says something else - a send's words, a refusal that draws nothing anew, the empty box's words; said again, it takes them again",
)


def source(path: Path) -> str:
    return path.read_text(encoding='utf-8')


class ScriptRuleTests(SimpleTestCase):
    def test_both_files_are_self_contained(self):
        for path in (SCRIPT, STYLES):
            with self.subTest(path.name):
                self.assertIsNone(re.search(r'https?://|@import|url\(', source(path)), path.name)

    def test_the_script_builds_no_code_from_a_string_and_writes_markup_only_through_innerHTML(self):
        script = source(SCRIPT)
        self.assertEqual(CODE_FROM_STRINGS.findall(script), [])
        for unsafe in ('new Function', 'document.write', 'insertAdjacentHTML', 'outerHTML', 'createContextualFragment',
                       'DOMParser', 'srcdoc'):
            self.assertNotIn(unsafe, script)

    def test_the_script_asks_the_server_only_through_the_registry_and_only_at_the_bulk_addresses(self):
        script = source(SCRIPT)
        for call in ('fetch(', 'XMLHttpRequest', 'sendBeacon', 'WebSocket', 'EventSource', 'import(', 'importScripts',
                     'Worker('):
            self.assertNotIn(call, script)
        # the reads (each batch the view sent files in, and the practice's count and batches going: one call, the answers
        # applied only when newest - REFUTE-3's PAGE-1), a file, a Stop, and a document card's act (the lead's D630)
        self.assertEqual(len(re.findall(r'state\.registry\.api\(', script)), 4)
        addresses = set(re.findall(r"""['"`](/[^'"`$\s]*)""", script))
        self.assertEqual(addresses, BULK_ADDRESSES)

    def test_the_script_declares_no_name_in_the_pages_global_scope(self):
        script = source(SCRIPT)
        self.assertTrue(script.startswith("'use strict';\n"))
        self.assertEqual(re.findall(r'(?m)^[^\s/].*$', script), ["'use strict';", '{', '}'])

    def test_the_script_scrolls_nothing(self):
        # D626 (A): nothing but the person's own act changes the page, and nothing scrolls it - no scrollTo, scrollBy,
        # scrollIntoView, nor a scroll position written (REFUTE-7's R7-PAGE-2 and R7-PAGE-4: steady() scrolled the page,
        # moving the going card's Stops under the pointer and opening the view past its own heading)
        script = re.sub(r'//[^\n]*', '', source(SCRIPT))
        self.assertIsNone(re.search(r'\bscroll(?:To|By|IntoView)\b|\bscroll(?:Top|Left|X|Y)\s*=(?!=)', script))

    def test_the_script_holds_no_regular_expression_look_behind(self):
        self.assertIsNone(re.search(r'\(\?<[=!]', source(SCRIPT)))

    def test_the_script_keeps_one_batch_in_this_tab_alone_and_never_takes_the_member_away(self):
        script = source(SCRIPT)
        for store in ('localStorage', 'indexedDB', 'cookie', 'caches.', 'openDatabase', 'serviceWorker'):
            self.assertNotIn(store, script)
        # this tab's session storage, read once, in the browser wiring (below the pure part node runs), under one key a
        # person - STORE_KEY and the person's id, made in one place (REFUTE-2's L2)
        self.assertEqual(script.count('sessionStorage'), 1)
        self.assertGreater(script.index('sessionStorage'), script.index('// --- browser wiring'))
        self.assertEqual(re.findall(r"STORE_KEY = '([^']+)'", script), ['cptstudio.bulk.batch'])
        self.assertEqual(re.findall(r'(?:getItem|setItem|removeItem)\(([^)]*)\)', script), ['key', 'key, value', 'key'])
        self.assertEqual(re.findall(r'kept\??\.(?:get|set|remove)\(([^,)]*)', script), ['keyOf(user'] * 4)  # the key, made by keyOf, at every read and write
        self.assertEqual(script.count('const keyOf = user => `${STORE_KEY}.${user}`;'), 1)
        self.assertIsNone(re.search(r'location\s*\.\s*(?:assign|replace|reload|href)|window\.open|\.href\s*=|\.submit\(\)'
                                    r'|\.hash\s*=(?!=)|<form\b', script))

    def test_what_the_script_draws_carries_no_handler_style_or_target(self):
        script = source(SCRIPT)
        self.assertIsNone(re.search(r'\son[a-z]+="|\sstyle="|\saction="|formaction|\starget="|javascript:|<script|<iframe'
                                    r'|<object|<embed|<link|<meta', script, re.IGNORECASE))
        # every address it draws: a document of this practice - each one made by docHref, from a UUID (the duplicate's
        # link too, its address made by docHref from the answer's id: the lead's D827 (E), R18-PAGEMERGE-3 (b); and the live
        # copy's on the left-out page, made by docHref from date_read.copy: D836 (C), R19-PAGEMERGE-2)
        self.assertEqual({found for found in re.findall(r'href="([^"$]*)', script) if found}, set())
        self.assertEqual(re.findall(r'href="\$\{([^}]*)\}', script), ['escapeHtml(target)', 'escapeHtml(copy)', 'href', 'escapeHtml(result.copy)'])  # (and controlKey's selector)
        self.assertEqual(script.count('    const copy = docHref(read?.copy);'), 1)
        self.assertEqual(script.count("const docHref = id => (UUID.test(text(id)) ? `#doc/${encodeURIComponent(id)}` : '');"), 1)
        self.assertEqual(len(re.findall(r'const target = docHref\(', script)), 2)
        self.assertEqual(script.count("copy: item.reason === 'duplicate' ? docHref(item.document) : ''"), 1)

    def test_every_class_is_the_files_own_or_one_of_the_shared_looks_few(self):
        drawn = {name for found in re.findall(r'class="([^"$]*)', source(SCRIPT)) for name in found.split()}
        self.assertTrue(drawn)
        self.assertEqual({name for name in drawn if not name.startswith('bulk-')} - SHARED_CLASSES - BROWSER_CLASSES, set())
        shared = source(STATIC / 'styles.css')
        for name in BROWSER_CLASSES:  # never a look: styled by neither stylesheet
            self.assertNotRegex(shared + source(STYLES), rf'\.{re.escape(name)}\b')
        for name in SHARED_CLASSES - {'chip'}:  # chip is styled here, in its own row of chips
            with self.subTest(name=name):
                self.assertRegex(shared, rf'\.{re.escape(name)}\b')
        styled = set(re.findall(r'\.([A-Za-z_][\w-]*)', re.sub(r'/\*.*?\*/', '', source(STYLES), flags=re.S)))
        self.assertEqual({name for name in styled if not name.startswith('bulk-')} - SHARED_CLASSES, set())


class WordTests(SimpleTestCase):
    def test_the_customer_words(self):
        for path in (SCRIPT, STYLES):
            with self.subTest(path.name):
                text = source(path)
                self.assertEqual(FORBIDDEN.findall(text), [])
                self.assertEqual(COST.findall(text), [])

    def test_the_denylist_finds_nothing_in_either_file(self):
        patterns = [(item['id'], re.compile(item['source'], re.ASCII if item.get('case_sensitive') else re.ASCII | re.IGNORECASE))
                    for item in DENYLIST['patterns'] if 'bundle' in item['surfaces'] or 'dom' in item['surfaces']]
        self.assertGreater(len(patterns), 25)
        for path in (SCRIPT, STYLES):
            text = source(path)
            for allowed in sorted(DENYLIST['allowed'], key=len, reverse=True):
                text = text.replace(allowed, ' ')
            with self.subTest(path.name):
                self.assertEqual([(name, match.group(0)) for name, pattern in patterns for match in pattern.finditer(text)], [])


class StylesheetTests(SimpleTestCase):
    def test_the_stylesheet_defines_no_token_and_reads_every_token_with_a_fallback(self):
        styles = source(STYLES)
        self.assertNotIn(':root', styles)
        self.assertIsNone(re.search(r'--[\w-]+\s*:', styles))
        self.assertIsNone(re.search(r'var\(\s*--[\w-]+\s*\)', styles))

    def test_a_control_the_focus_moves_to_is_kept_clear_of_the_status_place(self):
        # the status place sits at the screen's foot once it says something (D621's sixth principle): a control the focus
        # moves to is scrolled to above it, never under it - WCAG 2.2's 2.4.11 (my own attack on repair 6, R6A-4: tabbing
        # down a list of 30 in Chromium 147 left 3 of 60 focused controls wholly under it at 1280x800, 22 at 320x568)
        # (repair 7: the status place with Show the new list, at the screen's foot always - D626 (A))
        styles = re.sub(r'/\*.*?\*/', '', source(STYLES), flags=re.S)
        self.assertRegex(styles, r'\.bulk-foot\s*\{[^}]*position:\s*sticky;[^}]*bottom:\s*0;')
        padding = re.search(r'html:has\(\.bulk-foot\)\s*\{\s*scroll-padding-bottom:\s*(\d+(?:\.\d+)?)rem;\s*\}', styles)
        self.assertIsNotNone(padding, 'the sticky status place keeps no focused control clear of it')
        self.assertGreaterEqual(float(padding.group(1)), 10)

    def test_the_places_a_read_writes_in_keep_the_room_their_words_need_and_show_them_whole(self):
        # D626 (A) and D629 (10), (11): a read writes only words in places that keep, from the first draw, the room their
        # longest words need - each file's state (.bulk-state), each going batch's counts (.bulk-going-now), the status
        # place's news (.bulk-news), the files that need a date (.bulk-need) - every word wrapped and shown whole, none cut
        # short, scrolled within or left to a tooltip (REFUTE-8's R8-PAGE-2, R8-PAGE-3); the act's outcome (.bulk-status)
        # whole in a place only an act writes, never of a fixed height (the real sizes: tests/test_bulk_layout_browser.py)
        styles = re.sub(r'/\*.*?\*/', '', source(STYLES), flags=re.S)
        own = [(selector.strip(), body) for selector, body in re.findall(r'([^{}]+)\{([^{}]*)\}', styles)]
        for name in ('bulk-state', 'bulk-going-now', 'bulk-news', 'bulk-status'):
            with self.subTest(place=name):
                rules = [body for selector, body in own if selector == f'.{name}']
                self.assertTrue(rules and all('min-height:' in rule for rule in rules), rules)
                self.assertFalse(any(re.search(r'(?<![-\w])height:|overflow|white-space|text-overflow', rule) for rule in rules), rules)
        self.assertRegex(styles, r'\.bulk-foot \.bulk-need\s*\{[^}]*min-height:')
        script = source(SCRIPT)
        self.assertIn('class="bulk-state" data-words=', script)
        self.assertIn('class="bulk-going-now" data-going-words=', script)
        self.assertIn('id="bulkNews" class="bulk-news" role="status"', script)

    def test_the_page_shell_loads_both_after_billing(self):
        page = source(ROOT / 'studio' / 'templates' / 'studio' / 'index.html')
        self.assertLess(page.index("studio/billing.css"), page.index("studio/bulk.css"))
        self.assertLess(page.index("studio/billing.js"), page.index("studio/bulk.js"))
        self.assertIn('<a href="#bulk" data-close>Upload many</a>', page)


class SizeTests(SimpleTestCase):
    def test_each_file_is_served_as_it_is_written(self):
        for path in (SCRIPT, STYLES):
            self.assertIsNone(REWRITTEN.search(path.read_bytes()), path.name)

    def test_each_file_is_within_its_budget_as_whitenoise_serves_it(self):
        for name, budget in BUDGETS.items():
            with self.subTest(name):
                self.assertLessEqual(whitenoise_gzip((STATIC / name).read_bytes()), budget)


class BrowserLogicTests(SimpleTestCase):
    def setUp(self):
        self.node = shutil.which('node')
        if self.node is None:
            self.skipTest('node is not installed; the browser logic tests need it')

    def test_the_script_parses(self):
        result = subprocess.run([self.node, '--check', str(SCRIPT)], capture_output=True, text=True, timeout=60, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_browser_logic_unit_tests_pass(self):
        text = NODE_TESTS.read_text(encoding='utf-8')
        declared = len(re.findall(r'(?m)^test(?:\.(?:skip|todo|only))?\(', text))
        self.assertEqual(len(re.findall(r'(?m)^test\.(?:skip|todo|only)\(', text)), 0)
        result = subprocess.run([self.node, '--test', '--test-reporter=tap', str(NODE_TESTS)],
                                cwd=ROOT, capture_output=True, text=True, timeout=120, check=False)
        self.assertEqual(result.returncode, 0, result.stdout[-4000:] + result.stderr[-2000:])

        def total(name):
            return [int(n) for n in re.findall(rf'(?m)^# {name} (\d+)$', result.stdout)]
        self.assertGreaterEqual(declared, 15)
        self.assertEqual(total('fail')[-1:], [0], result.stdout[-2000:])
        self.assertEqual((total('skipped')[-1:], total('todo')[-1:]), ([0], [0]), result.stdout[-2000:])
        self.assertTrue(total('pass') and total('pass')[-1] >= declared, (total('pass'), declared))
        passed = set(re.findall(r'(?m)^ok \d+ - (.*)$', result.stdout))
        self.assertEqual([name for name in NAMED_TESTS if name not in passed], [])
