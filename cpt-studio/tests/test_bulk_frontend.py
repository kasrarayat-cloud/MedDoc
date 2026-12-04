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
                  'small-badge', 'form-error', 'empty-state', 'chip'}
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
# own attack: R7A-1, R7A-2), from 31,435 B at e3b860265 (108,265 B raw).
BUDGETS = {'bulk.js': 31500, 'bulk.css': 2000}
NAMED_TESTS = (
    "a batch uploads one file at a time; a file refused on its own does not stop it; billing's refusal stops it and "
    "names every file not uploaded",
    'the upload limit stops the batch with how long to wait, and trying again sends the same files with the same keys',
    'the person confirms dates and leaves files out in one send; each result is shown; a refused one keeps its date',
    'the compact list: each document, why it waits, the date the system read filled in, the dates the note labels to '
    'pick, a date box and Leave out - escaped',
    'a list of another practice than the one the page shows is never drawn',
    # refutation 1 (D555)
    "F6 (page): what the list offers is never the reading it refused, and no sentence calls a date it offers another "
    "event's",
    "the one click: the date the system read is filled in, and one Confirm sends it with the person's own choices",
    'a batch is bound to the practice it was started in: every file names it, whatever the session says later',
    "X3: a session that ends mid-batch keeps the batch before the page leaves, and after the sign-in the same files go "
    "on in the same batch with the same keys, the uploaded ones never sent again",
    "X4: the view's own refreshes, every 5 s while its rows move, are marked as polls - never the person's activity (B5)",
    # refutation 2 (the multi-lens workflow on c0f58795) and the owner's D566
    'OC4: one Confirm sends only the rows the person had in front of them, never a row a refresh brought in since',
    'OC4: one Confirm never sends a row the page has not drawn, whichever read answers first',
    'OC8: Leave out, ticked and then unticked, gives the row back the date a reading suggested',
    "P-REDRAW: the view's refreshes and the upload never redraw the list of dates to confirm",
    "P-INS: a batch kept through a sign-in sends the insurance its rows show, the same for all or each file's own",
    'L1: a practice closed mid-batch stops the batch: every later file would be refused the same way',
    "P-PERSON (page): a file of another person's batch stops the batch, with nothing to try again",
    'L2: a batch kept for one person survives another person signing in on the same tab',
    "W1: the batch's one-at-a-time answer never says another batch is still being uploaded",
    "a full batch's rest goes as another batch, with the same keys",
    # my own attack on repair 2 (AT-2)
    "a batch is kept only for the person who started it, never under a second sign-in's name",
    # refutation 3 (wf_f321f7d2-988): the HIGH, PAGE-1
    'PAGE-1: a late answer never replaces what the person typed - Confirm sends the date the box shows at the click',
    'PAGE-1: a late answer never undoes a Leave out the person ticked - Confirm leaves the file out',
    'PAGE-1: Confirm sends what the rows on the page show, read from the page itself at the click',
    # refutation 3: the MEDIUMs of the page and the page halves of the others, the LOWs repaired
    "PAGE-2: the insurance sent is the insurance each row shows - the one select out of use while each file has its own",
    'PAGE-3: a list that cannot be read keeps the rows drawn, says so above them, and is read again',
    'PAGE-4: Stop after this file is never replaced while the files go, so a press on it is never lost',
    'PAGE-5 (page): a list that shows fewer documents than wait says so, and reaches the others by their batch',
    'PAGE-6 (page): a date offered beside the box carries what the pages said of its event',
    'PAGE-7, restated by D626 (A): the list keeps its place - a read draws nothing above it, and the page never scrolls',
    "PAGE-8: each row's date box and Leave out are named by their document, and the person's acts keep the focus",
    'PAGE-9: another practice mid-batch leaves the batch on the screen, sending; a batch of another practice is kept',
    'PAGE-10: files chosen after a kept batch is offered go on in it, whether or not their fingerprints match',
    "PAGE-12: a full batch's first rows keep their state after the rest goes as another batch, and the reads end once "
    "nothing moves",
    'PAGE-13: a kept batch taken up again counts only the files it sends',
    'PAGE-14: a box the person emptied stays empty through Leave out ticked and unticked',
    'MONEY-1 (page): a file the practice already holds is named, never sent again by itself, and goes again only when '
    'chosen',
    'MONEY-3 and MONEY-4: no word of billing says uploads stop where billing refuses nothing',
    'R3-DATE-2 and Q3-T1 (page): the dates not read are read again in one act, never a row the person answered',
    "Q3-S1 (page): the reads of a batch's dates are stopped in one act from the batch",
    # my own attack on repair 3
    'A1: a box that shows no whole date stops the Confirm - nothing is sent as if it were empty',
    "A2: Leave out ticked and unticked on a row the person never changed keeps no date of theirs - a new suggestion "
    "shows",
    'A4: a box that shows a whole date the page cannot send stops the Confirm - never a row skipped unsaid',
    # refutation 4 (on 56b3c1a36)
    'R4-PAGE-1: a relist whose read failed is never carried out by a later poll - the row being typed in stays, and the '
    'page says the list changed',
    'R4-PAGE-1: "Show the new list" whose read failed leaves the rows as they are until the person asks again',
    'R4-PAGE-2: Leave out ticked, the list drawn again, Leave out unticked - the box shows the new suggestion, and Confirm '
    'sends it',
    'R4-PAGE-3, restated by D626 (A): a drawn row read again with another date keeps the list said changed - the row never drawn again nor marked',
    "R4-PAGE-6: an act whose own control goes puts the focus on what comes next - never the page's body",
    "R4-PAGE-6: a 5 s read that draws the batch's table again keeps the focus on the link that had it",
    "R4-PAGE-4: a document a read showed moving, gone since, is said gone - and the reads and the batch's Stop end",
    'R4-PAGE-5: the insurance radio the person chose keeps the focus when its part is drawn again',
    'R4-PAGE-7: a year typed short as three digits (10/14/202) stops the Confirm as any year not typed whole does',
    "R4-QUEUE-2 and R4-MONEY-1 (page): the batch's Stop reaches every file still read, coded or held, and says what it "
    'could not stop',
    "DATE4-2 (page): a reading whose outcome is unknown says so, and that it is not sent again before an operator's "
    'check',
    # my own attack on repair 4
    "R4A-2: a confirm answered whose list could not be read after it says each row's outcome in place - a refusal is "
    'never unsaid',
    "R4A-3: a 5 s read due when the person acts is never asked meanwhile - their own act's read alone draws the list",
    # refutation 5 and the lead's D612: the findings, then a sweep for each of the four page-wide principles
    "R5-PAGE-1: a 5 s read never focuses anything - the batch's heading is drawn once, and the page is never scrolled to "
    'it',
    "R5-PAGE-2: the batch's Stop keeps what the person typed and ticked in the held rows that stay waiting",
    'R5-PAGE-3: while a read the person asked for goes, no row is in use - its read draws the list, nothing typed meanwhile can be lost - Show the new list and Confirm',
    'R5-PAGE-4: Upload leads the focus to the status place, never to Stop after this file',
    "R5-PAGE-5 and R5-READS-5: each refusal of the batch's Stop is said in its own words, in its file's row and in the "
    'notice',
    "R5-READS-1 (page): a coding step already sending is said to be stopping, in the document page's own words",
    "R5-MONEY-1 (page): the person's batches still going are offered their Stop from the server - after a reload, in a "
    'new tab, after Choose other files',
    'D612 first principle (sweep): every focus() of the page passes preventScroll, and no poll or read moves the focus',
    "D612 second principle (sweep): no poll, read, Stop or Read again ever draws a touched row again - only the person's "
    'own Confirm or Show',
    "D612 third principle (sweep): every Stop the page sends is the server's one Stop of a batch",
    "D612 fourth principle (sweep): a page that holds no batch rebuilds every going batch's Stop from the server, "
    'whatever its files do',
    # my own attack on repair 5 (REPAIR-5.md section 5)
    'R5A-1: no date box is in use while a Confirm goes - one typed in part, or holding the focus, is never drawn over; the focus goes to the status place, never the body',
    'R5A-2: a 5 s read never takes away a control, nor the one that holds the focus - and a Stop that reaches nothing is answered by the server, in its words',
    "R5A-3: the same files chosen again after a reload keep the batch's Stop - the server's, until the batch's own rows "
    'offer it',
    "R5A-6: a 5 s read never draws a part again for the person's own choice already shown - the Upload button and the "
    'select stay under the pointer',
    # refutation 6 and the lead's D621: the findings, then a sweep for each of the five new principles (the ninth is the
    # server's: tests/test_bulk_refute6.py)
    'R6-PAGE-1: the rows a Confirm sends are out of use until it is answered - nothing typed or ticked meanwhile is shown as confirmed',
    "R6-PAGE-2: while one act is sent every act control is out of use - a Stop during a Confirm, a second batch's Stop, a Confirm during a Stop: none pressed and dropped unsaid",
    "R6-PAGE-3: a done row's controls are out of use, its readings' dates included - a date picked there never re-opens its box",
    "R6-PAGE-4: a Stop that fails is said as a Stop, in its own words - with or without a list drawn, from the batch's card or the going card",
    'R6-PAGE-5: a row read again is back in use the moment its read ends - whether or not it comes back as it was drawn',
    "R6-PAGE-6: no refresh draws again a part that holds a control - the going card's Stop and the batch card's buttons stay under a press",
    "R6-PAGE-7: no act leaves a busy mark or another act's refusal behind - each act's words replace the last",
    "R6-MONEY-1 (page): a file refused because its batch was stopped stops the upload, said in the server's words - nothing offered to try again, nothing kept",
    "R6-MONEY-2 (page): a batch going in another practice of the person's is offered its Stop, named by its practice - a viewer of this practice included",
    'R6-READS-3 (page): of two batches, the one with nothing to stop is not said beside the files the same Stop stopped - a batch out of reach is',
    "D621 fifth principle (sweep): from every act's press until its answer every control of the view is out of use - an upload's own Stop apart - the status place says which act is sent, and an act not answered in time is said",
    "D621 sixth principle (sweep): every act's outcome and failure is said in its own words, in a status place that is always there",
    "D621 seventh principle (sweep): a row's controls follow its state alone - none in use on a row done, its readings' dates included; in use again the moment its read ends",
    # the lead's D626 (A) and (B): the page static between the person's acts, every refusal in the status place
    "D626 (A) (sweep): nothing but the person's own act changes the page - every 5 s read and every act's read leaves every element, its attributes and its words as they were, but the words of the places of one line and the status place, and nothing scrolls",
    "D626 (B) (sweep): every refusal of an act - the page's own as much as the server's - is said in the status place",
    # refutation 7 (the multi-lens workflow on e3b860265)
    'R7-PAGE-1: a 5 s read that finds a drawn row changed - its suggestion superseded, or gone - leaves every row as drawn: no mark grows a row, a press lands where it was aimed',
    'R7-PAGE-2: a 5 s read that finds the list changed, or a batch going the card does not show, draws nothing above the list - every Stop where it was, a press on one stops that batch',
    "R7-PAGE-3: nothing typed in a row is drawn over - the view's own read holds every control until it has drawn the view, and an upload's end draws nothing in the list",
    "R7-PAGE-6: an upload refused - no file chosen, the documents not attested - is said in the status place, as every act's refusal is",
    "R7-READS-2: in another practice a 5 s read draws nothing - the batch's Stop stays the element it was, and a press on it is sent",
    'R7-PAGE-5: files dropped while an act goes are said once, and still said once it is answered',
    'R7-PAGE-7: Show the new list in another practice, with no batch on the page, says the page is of another practice - never a batch',
    'R7-PAGE-8: a focused box a read found done takes no typing - and once the focus leaves it, it is out of use, with no read after',
    'R7-PAGE-9 and R7-MONEY-2 (page): two batches going from one day are told apart - their time, their files, each Stop named by its batch, the answer naming it',
    "R7-READS-5: in another practice the page stops reading once nothing of the person's batches is read or coded",
    "R7-READS-6 and R7-MONEY-3: once the batch is stopped - by the person's own Stop, or a file refused for it - nothing is offered that its stop would refuse",
    'R7-MONEY-1: a row whose reading the person stopped is filled in with nothing - a Confirm for another row never sends it, and its suggested date is one to pick',
    # my own attack on repair 7 (REPAIR-7.md section 5)
    'R7A-1: what a read says comes first in the status place - never below the fold of its fixed size, under a long outcome',
    'R7A-2: the view opened while its own read fails says so - it never says "Loading…" while nothing loads',
    # my own attack on repair 6 (REPAIR-6.md section 5)
    'R6A-7: a view drawn anew for another practice while an act went is read once the act ends - never left loading',
    'R6A-6: the buttons an upload draws as it ends are out of use until its own read is answered - a Stop pressed then is not taken unsaid',
    'R6A-5: a row done elsewhere while its Leave out holds the focus takes no tick - its box stays out of use, so nothing is typed there to go unsent',
    'R6A-1: files dropped while an act goes are not taken - nothing drawn then can be pressed and lost',
    "R6A-2: while an upload goes, the list's batch choice is out of use - a choice there would ask an act refused unsaid",
    'R6A-3: a row done elsewhere while its date box holds the focus takes no more typing - and is out of use once the focus leaves',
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
        # the reads (each batch the view sent files in, and the list: one call, the answers applied only when newest -
        # REFUTE-3's PAGE-1), a file, the dates
        self.assertEqual(len(re.findall(r'state\.registry\.api\(', script)), 3)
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
        # every address it draws: a document of this practice
        self.assertEqual({found for found in re.findall(r'href="([^"$]*)', script) if found}, {'#doc/'})

    def test_every_class_is_the_files_own_or_one_of_the_shared_looks_few(self):
        drawn = {name for found in re.findall(r'class="([^"$]*)', source(SCRIPT)) for name in found.split()}
        self.assertTrue(drawn)
        self.assertEqual({name for name in drawn if not name.startswith('bulk-')} - SHARED_CLASSES, set())
        shared = source(STATIC / 'styles.css')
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

    def test_the_places_a_read_writes_in_are_of_one_line_and_never_change_size(self):
        # D626 (A): a read updates only words in places whose size never changes - each file's state (.bulk-state, in a
        # table laid out fixed) and each going batch's counts (.bulk-going-now): one line each, never wrapped
        styles = re.sub(r'/\*.*?\*/', '', source(STYLES), flags=re.S)
        self.assertRegex(styles, r'\.bulk-table\s*\{[^}]*table-layout:\s*fixed;')
        rule = re.search(r'\.bulk-state,\s*\.bulk-going-now\s*\{([^}]*)\}', styles)
        self.assertIsNotNone(rule, 'the places a read writes in are not held to one line')
        for part in ('display: block', 'overflow: hidden', 'white-space: nowrap', 'text-overflow: ellipsis'):
            with self.subTest(part=part):
                self.assertIn(part, rule.group(1))
        status = re.search(r'\.bulk-status\s*\{([^}]*)\}', styles)  # the status place: a size that never changes
        self.assertIsNotNone(status)
        for part in ('height: 4.5em', 'overflow-y: auto'):
            with self.subTest(part=part):
                self.assertIn(part, status.group(1))
        script = source(SCRIPT)
        self.assertIn('class="bulk-state" data-words=', script)
        self.assertIn('class="bulk-going-now" data-going-words=', script)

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
