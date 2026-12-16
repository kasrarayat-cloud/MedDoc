"""Dictation Studio's static files (DS-29, DS-30; the build plan's D-DB-13; revision 5's V1-D-3, V1-D-4).

- dictation.js, dictation-worklet.js and dictation.css are self-contained: no address, no @import, no url(), and the two
  scripts build no code from a string and write no markup but through escaped text (the page rules of
  CORE-UX-DESIGN.md, as tests/test_frontend.py holds app.js to them);
- each has its own size gate, recorded in tests/frontend/dictation-weight.json at its measured size plus 10%: WhiteNoise's
  own gzip (what collectstatic serves) here, node's gzip at level 9 in tests/frontend/dictation.test.cjs, both read from
  the one record so they cannot drift; a gate moves only in the open, with the record;
- the page writes nothing to Web Storage but the session channel's one fallback key, never touches IndexedDB or the Cache
  API, formats no time of its own (every time is the server's text), plays no media element and asks the browser for no
  speech recognition; the worklet keeps nothing anywhere;
- CI runs tests/frontend/dictation.test.cjs through this module, counted strictly as tests/test_frontend.py counts
  app.test.cjs: every declared test passes, none is skipped or todo, the file declares at least MIN_DECLARED, and the
  named tests (the timer's channel, the released button, the memory wipe) are among those that passed.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase
from whitenoise.compress import Compressor

from studio import client_contract

ROOT = Path(settings.BASE_DIR)
STATIC = ROOT / 'dictation' / 'static' / 'dictation'
FILES = ('dictation.js', 'dictation-worklet.js', 'dictation.css')
SCRIPTS = ('dictation.js', 'dictation-worklet.js')
NODE_FILE = ROOT / 'tests' / 'frontend' / 'dictation.test.cjs'
RECORD = ROOT / 'tests' / 'frontend' / 'dictation-weight.json'
# the node file's declared tests when this gate was set: an emptied or thinned file fails here, whatever node reports
# (51 since the sign repair, DICT-R-4 and DICT-R-5: the page on lane N's payload and acts; 57 since the walk repair,
# DICT-R-7 to DICT-R-9: the page on lane A's list, start, segments, resume, words screen and status screen; 71 since the
# review repair, laneINT2/REVIEW-REPAIR-1.md: each finding of the note path's refutation the page carries; 81 since the
# repair's own attack, its section 4: each counterexample its page and sign lenses reproduced - 83 tests run, PA-4's two
# declared once, in a loop; the templates branch, D562, declared 3 more on the walk repair's 57: the fit mark among more
# than two templates, a letter's Sign box and signed screen, and since its refutation the Dictate screen's lines as the
# chosen template's own - so 84 when the two met; 86 since the merge's own two, laneINT2/MERGE-TEMPLATES.md: the signed
# screen of a letter and of a waiting note, and an item's Write it again among more than two templates - 88 tests run;
# 101 since repair 2's fifteen, laneINT2/REVIEW-REPAIR-2.md: round 2's page findings; 112 since its own attack's eight
# and the three its self-review found; 116 since repair 3's D609 four, laneINT2/REVIEW-REPAIR-3.md; 122 since its six
# of round 3's page findings; 130 since its own attack's eight - 132 tests run; 140 since repair 4's ten,
# laneINT2/REVIEW-REPAIR-4.md: round 4's page findings and the sweeps of D619's principles (3), (4) and (5) - 142 run;
# 166 since repair 5, laneINT2/REVIEW-REPAIR-5.md (D627): its own attack's ports kept from repair 4, round 5's R5-SIGN-1
# (nothing ever covers an open act box: one declared in a loop over three boxes), the rule's own attack (A5-1) and round
# 5's page LOWs - 171 run; 171 since the merge step's five, laneINT2/MERGE-MAIN-2.md (D635): the re-check's BOX5R-1 to
# BOX5R-5 - 176 run; 173 since D640's two, the merge check's rule (1) page half and MERGE-LENS-3 - 178 run; 181 since
# lane B's T8's six, BUILD-PLAN 3.7 - a table section's rows drawn as one table and each row line read back from it -
# on the 175 the file declared at the build's base - 186 run; 189 since lane B's A7's eight, BUILD-PLAN 2.2 and 4.4 -
# Auto on the page: the Dictate screen opening in Auto, its start, "Choose the note type", the review's "Written as",
# the Sign box naming the type, the Try again of a failed Auto dictation - 194 run; 194 since the merge of the
# tables' two repairs beside it, their five with A7's eight (MERGE-B.md) - 199 run; 195 since B2's repair WT-2's
# one, the D795 wording of the type a review and its Sign box name - 200 run; 197 since D796 (1)'s two, Add a row
# after a table's rows and after the note's lines - 202 run; still 197 when D800 (1)'s replaced D792 (3)'s place naming
# one for one; 200 since D800 (2)'s three: no act while one is in flight, none on a gesture's second click, a `changed`
# refusal drawn and said - 205 run; 201 since D800 (3)'s one, WT2-CASE-1's type named once when its titles differ in
# capitals only - 206 run; 203 since lane B's B4 two: a correction's entry says how to keep the first version and an
# entry names the table row it sits in (D805 (d)), and the note's other acts drawn busy while one is out - 208 run;
# 205 since lane B's B5 two, the lead's D811 (2): a row item drawn with its part of the dictation beside the row it
# prints, MARKED only when the server marks it, its Add a row the table's own; and an entry a row item answers drawn
# with no choice of its own and not counted - B4's naming of the row an entry sits inside superseded - 210 run; 209
# since lane B's B6 four, the lead's D818: a row-start read not made said in the Sign box and before Sign; the row's
# other Deletes held while its row item asks words, the item's own Delete described by every word it leaves out; words
# a row item answers listed once before Sign; an entry before a table's first row named with that item - 214 run; 213
# since lane B's B6b four, the lead's D828: a segment question drawn with its segments' words, MARKED when flagged, its
# answers lane N's ops; a run asked again (an opener's Put it back at the head of the rows it opens); a table note whose
# labels were not read said in the Sign box; R5-ACTS-3, the grid's held Delete said held to a screen reader - 218 run;
# 218 since lane B's B6c five, the lead's D833 (B): beside each table the dictation with each row's words marked
# (four), the Sign box's sentence for a note that prints a table (one); D784's, D818 (D)'s and D828 (5)'s tests now
# hold that the check names no table row and no read not made is drawn - 223 run; 253 since release 4.5's four, the
# lead's D958, on the 249 the file declared at the r45 build's base: a cell's bold run drawn in its own words with a side
# row's heavier rule, Sign reading the runs back and signing the server's digest from one fixture
# (tests/frontend/strong-tail.json), a drawing whose run is missing, moved or misplaced signing nothing the server signs,
# and a review whose cells carry no run drawn and signed as before)
MIN_DECLARED = 253
NAMED_TESTS = (
    # repair 5 (D627): nothing ever covers an open act box, and a click within a double click's reach after the warning
    # closed acts on nothing
    'R5-SIGN-1 (D627): the idle warning closes the Sign box his press opened as it opens, so no way it closes leaves a '
    'click acting through it',
    'R5-SIGN-1 (D627): the idle warning closes the Discard box as it opens, so no way it closes leaves a click acting '
    'through it',
    'A5-1 (the box rule\'s own attack): a click within a double click\'s reach after the warning closed acts on nothing '
    'beneath it; one a moment later acts',
    "the page timer speaks the doctors' protocol on its channel",
    'a released button sends no activity ping, and a held one at most one a minute',
    'every end of the wipe list ends every track and zeroes every buffer',
    "every act the page sends is lane N's: {draft, revision, op}, a choice's op exactly as the server gave it",
    'the sign request carries the digest of exactly the lines the page drew',
    "every request the page sends before Review has lane A's body and headers (its contract file)",
    "the page sends each segment's own offsets, as lane A takes them (DICT-R-7), and the stored takes equal the recorded ones",
    "the words screen plays lane A's audio parts, taps a word at lane W's own times, and confirms with lane A's body",
    # the review repair's HIGH findings and the silent loss of audio (laneINT2/REVIEW-REPAIR-1.md)
    'PAGE-1: a start that answers after its screen was left binds nothing, and the next screen records only for its own '
    'dictation',
    'PAGE-3: an act that answers after the doctor went on draws nothing, and letting go always ends a take',
    'ID-1, PAGE-2: Sign is off while a change is open or in flight, and it signs only the lines drawn on the screen',
    'PAGE-4: a pause still sending is never joined by a second recorder for its dictation; the next one follows it',
    'FAIL-2: a segment that cannot be sent stops the recording, says so, asks before the page is left, and goes on once '
    'sent',
    # the repair's own attack: its HIGH counterexamples (laneINT2/REVIEW-REPAIR-1.md section 4)
    'PA-1: Discard and Try again on a screen being left act on nothing, never on the dictation loading next',
    "PA-4: a 404 of one dictation never wipes another dictation's unsent audio",
    'PA-8: the Sign box asked on one note signs that note or nothing, never one drawn after a navigation',
    "SG-1: the Sign box signs the drawing it named - a redraw behind it signs nothing - and Sign waits for an act's redraw",
    # D562's templates (templates/TEMPLATES.md)
    'with more than two templates offered, the fit mark offers the one the writer named, or each other one',
    'a letter is signed and printed and its Sign box and signed screen say it is not sent for coding',
    "the Dictate screen shows the chosen template's own two lines, Auto's two from the shell while Auto is chosen (lane "
    "B's A7), and with no choice only the lines all share",
    # the templates merge (laneINT2/MERGE-TEMPLATES.md): the page hunks both branches changed
    "MERGE: a signed letter never reads as waiting for coding, and a coded note keeps both FAIL-1's lines",
    "MERGE: an item whose sentence says Write it again offers the note's template and each other one the practice is "
    'offered',
    # repair 2 (laneINT2/REVIEW-REPAIR-2.md): round 2's audio losses and the Sign race
    'FAIL2-R2-1: a start that fails for a passing reason is sent again, and what was recorded meanwhile is stored',
    'PG2-1: a hidden tab\'s pause that cannot send says so on its screen; a piece refused while paused is said and never '
    'armed over',
    'PG2-2: Finish never names a dictation address without its id; a start failing inside its post-roll is sent again',
    'SIGN2-2, SIGN2-3: nothing is sent while a Sign answers, and a Sign another tab overtook is said on the signed screen',
    # lane B's B1, step T8 (BUILD-PLAN 3.7; BP-11; N12): a table section's rows drawn as one table, read back from it
    'N12 (T8): Sign reads each row line back from the grid it drew - its drawn cells under its drawn titles - and '
    'signs the digest of exactly that text',
    'N12 (T8): a cell drawn under another title, a column title moved, a cell missing or one too many - what is drawn '
    'is not the note, so Sign says so and signs nothing',
    # lane B's B2, step A7 (BUILD-PLAN 2.2, 4.4; D777): Auto on the page
    "A7: the Auto choice arms the microphone (canArm) with no type chosen by hand, and its start sends lane A's Auto "
    'body - auto true, no template - locked once sent; a type chosen by hand sends the start it always sent',
    'A7: with nothing chosen - neither Auto nor a type - no press is taken and no start leaves, so no dictation is ever '
    'made in a mode he did not choose',
    "A7 (BUILD-PLAN 2.2, 4.4; B2 repair WT-2, D795): an Auto note's review says \"Written as <picker title> (printed "
    "as <printed title>) - Change\"; Change opens his other types, each today's Write it again, saying his changes are "
    "lost; a note chosen by hand draws exactly what it drew",
    # release 4.5 (the lead's D958): a cell's bold run drawn, read back and signed
    "D958: a cell's bold run is drawn in <strong> inside its own words - the words before it in a plain lead, the words "
    'after it plain - its words drawn whole, and a row a leg opens carries the heavier rule',
    'D958 (N12): Sign reads the bold runs back from what it drew and signs the digest of the drawn note and its runs - '
    'the very digest the server signs, from one fixture',
    'D958 (N12): a drawing whose bold run is missing, moved onto other words or not where its lead says signs nothing '
    'the server signs',
    "D958: a review whose cells carry no run (release 4.4's) is drawn and signed exactly as before",
)
UNSAFE = ('eval(', 'new Function', 'document.write', 'insertAdjacentHTML', 'outerHTML')


def source(name: str) -> str:
    return (STATIC / name).read_text(encoding='utf-8')


class SelfContainedTests(SimpleTestCase):
    def test_the_three_files_load_nothing_from_elsewhere(self):
        for name in FILES:
            with self.subTest(file=name):
                self.assertIsNone(re.search(r'https?://|@import|url\(', source(name)), name)

    def test_the_scripts_build_no_code_from_strings_and_write_no_raw_markup(self):
        for name in SCRIPTS:
            text = source(name)
            for unsafe in UNSAFE:
                with self.subTest(file=name, construct=unsafe):
                    self.assertNotIn(unsafe, text)
            with self.subTest(file=name, construct='setTimeout with a string'):
                self.assertIsNone(re.search(r'set(?:Timeout|Interval)\(\s*["\'`]', text))

    def test_the_page_names_its_build_on_every_call(self):
        script = source('dictation.js')
        self.assertIn(f"const CLIENT_HEADER = '{client_contract.HEADER}';", script)
        self.assertIn(f"const CLIENT_VERSION = '{client_contract.VERSION}';", script)
        self.assertRegex(script, r'\[CLIENT_HEADER\]: CLIENT_VERSION')


class PageMemoryScanTests(SimpleTestCase):
    """The source half of DS-30's storage rule (the behaviour half is the node file's): one reach for Web Storage, the
    session channel's fallback, written exactly as app.js writes it; nothing else."""

    def test_the_only_web_storage_write_is_the_session_channels_fallback(self):
        script = source('dictation.js')
        self.assertEqual(script.count('localStorage'), 1, 'one reach for Web Storage: env.storage')
        self.assertIn('storage: () => globalThis.localStorage,', script)
        self.assertEqual(re.findall(r'\.setItem\(([^,]*),', script), ['SESSION_CHANNEL'])
        self.assertIn('env.storage().setItem(SESSION_CHANNEL, JSON.stringify(data));', script)
        self.assertEqual(script.count('env.storage()'), 1)
        for name in ('sessionStorage', 'indexedDB', 'caches', 'CacheStorage', 'openDatabase', '.getItem(', 'document.cookie =',
                     'cookieStore'):
            with self.subTest(name=name):
                self.assertNotIn(name, script)

    def test_the_worklet_keeps_nothing_anywhere(self):
        worklet = source('dictation-worklet.js')
        for name in ('localStorage', 'sessionStorage', 'indexedDB', 'caches', 'fetch(', 'XMLHttpRequest', 'importScripts'):
            with self.subTest(name=name):
                self.assertNotIn(name, worklet)

    def test_the_page_formats_no_time_of_its_own(self):
        script = source('dictation.js')
        for name in ('toLocale', 'Intl.', 'getHours', 'getUTC', 'getTimezoneOffset', 'toISOString', 'new Date(', 'Date.parse',
                     'formatTimestamp'):
            with self.subTest(name=name):
                self.assertNotIn(name, script)

    def test_playback_uses_web_audio_and_no_media_element_and_no_speech_recognition(self):
        script = source('dictation.js')
        self.assertIn('decodeAudioData', script)
        for name in ('new Audio', 'createObjectURL', '<audio', 'blob:', 'MediaRecorder', 'SpeechRecognition', 'WebAssembly'):
            with self.subTest(name=name):
                self.assertNotIn(name, script)


class SizeGateTests(SimpleTestCase):
    def test_the_record_lists_the_three_files_with_gates_ten_percent_over_their_measured_size(self):
        record = json.loads(RECORD.read_text(encoding='utf-8'))
        self.assertEqual(set(record['files']), set(FILES))
        for name, item in record['files'].items():
            for measure in ('raw', 'whitenoise_gzip', 'node_gzip9'):
                with self.subTest(file=name, measure=measure):
                    measured = item['measured'][measure]
                    self.assertTrue(type(measured) is int and measured > 0)
                    self.assertEqual(item['gate'][measure], -(-measured * 11 // 10), 'the gate is the measured size plus 10%')

    def test_each_file_is_within_its_gate_by_whitenoises_gzip(self):
        record = json.loads(RECORD.read_text(encoding='utf-8'))
        for name in FILES:
            data = (STATIC / name).read_bytes()
            with self.subTest(file=name):
                self.assertLessEqual(len(data), record['files'][name]['gate']['raw'])
                self.assertLessEqual(len(Compressor.compress_gzip(data)), record['files'][name]['gate']['whitenoise_gzip'])


class NodeRunnerTests(SimpleTestCase):
    def setUp(self):
        self.node = shutil.which('node')
        if self.node is None:
            self.skipTest('node is not installed; the browser logic tests need it')

    def test_the_page_logic_tests_pass_counted_strictly(self):
        # node counts a file that registers no tests (an early return, an emptied file) as passing, so exit 0 and
        # '# fail 0' prove nothing alone: every declared test must pass, none skipped or todo, at least MIN_DECLARED of
        # them, and the named ones among the passes
        text = NODE_FILE.read_text(encoding='utf-8')
        declared = len(re.findall(r'(?m)^test(?:\.(?:skip|todo|only))?\(', text))
        result = subprocess.run([self.node, '--test', '--test-reporter=tap', str(NODE_FILE)], cwd=ROOT, capture_output=True,
                                text=True, timeout=300, check=False)
        self.assertEqual(result.returncode, 0, result.stdout[-4000:] + result.stderr[-2000:])

        def total(name):
            return [int(n) for n in re.findall(rf'(?m)^# {name} (\d+)$', result.stdout)]
        self.assertGreaterEqual(declared, MIN_DECLARED)
        self.assertEqual(total('fail')[-1:], [0], result.stdout[-2000:])
        self.assertEqual((total('skipped')[-1:], total('todo')[-1:]), ([0], [0]), result.stdout[-2000:])
        self.assertTrue(total('pass') and total('pass')[-1] >= declared, (total('pass'), declared))
        for name in NAMED_TESTS:
            with self.subTest(named=name):
                self.assertRegex(result.stdout, rf'(?m)^ok \d+ - {re.escape(name)}$')

    def test_the_scripts_parse(self):
        for name in SCRIPTS:
            result = subprocess.run([self.node, '--check', str(STATIC / name)], capture_output=True, text=True, timeout=60,
                                    check=False)
            self.assertEqual(result.returncode, 0, result.stderr)
