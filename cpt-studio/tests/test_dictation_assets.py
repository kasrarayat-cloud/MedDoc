"""Dictation Studio's static files (DS-29, DS-30; the build plan's D-DB-13; revision 5's V1-D-3, V1-D-4).

- dictation.js, dictation-worklet.js, dictation.css and signed.js (the script of the practice's signed documents) are
  self-contained: no address, no @import, no url(), and the scripts build no code from a string and write no markup
  but through escaped text (the page rules of CORE-UX-DESIGN.md, as tests/test_frontend.py holds app.js to them);
- each has its own size gate, recorded in tests/frontend/dictation-weight.json at its measured size plus 10%: WhiteNoise's
  own gzip (what collectstatic serves) here, node's gzip at level 9 in tests/frontend/dictation.test.cjs, both read from
  the one record so they cannot drift; a gate moves only in the open, with the record;
- the page writes nothing to Web Storage but the session channel's one fallback key, never touches IndexedDB or the Cache
  API, formats no time of its own (every time is the server's text), plays no media element and asks the browser for no
  speech recognition; the worklet keeps nothing anywhere;
- CI runs tests/frontend/dictation.test.cjs through this module, counted strictly as tests/test_frontend.py counts
  app.test.cjs: every declared test passes, none is skipped or todo, the file declares at least MIN_DECLARED, and the
  named tests (the recording's, the session timer's, the document's and its signature's) are among those that passed.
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
FILES = ('dictation.js', 'dictation-worklet.js', 'dictation.css', 'signed.js')
SCRIPTS = ('dictation.js', 'dictation-worklet.js', 'signed.js')
NODE_FILE = ROOT / 'tests' / 'frontend' / 'dictation.test.cjs'
RECORD = ROOT / 'tests' / 'frontend' / 'dictation-weight.json'
# the tests the node file declared when the page began to record a whole visit (2026-12-26): an emptied or thinned file
# fails here, whatever node reports
MIN_DECLARED = 475
NAMED_TESTS = (
    # the recording: nothing said is lost, nothing kept outlives its end
    'every end of the wipe list ends every track and zeroes every buffer',
    "the page sends each segment's own offsets, as lane A takes them (DICT-R-7), and the stored takes equal the recorded ones",
    'PAGE-1: a start that answers after its screen was left binds nothing, and the next screen records only for its own '
    'dictation',
    'PAGE-4: a pause still sending is never joined by a second recorder for its dictation; the next one follows it',
    'FAIL-2: a segment that cannot be sent stops the recording, says so, asks before the page is left, and goes on once '
    'sent',
    'FAIL2-R2-1: a start that fails for a passing reason is sent again, and what was recorded meanwhile is stored',
    'PG2-1: a hidden tab\'s pause that cannot send says so on its screen; a piece refused while paused is said and never '
    'armed over',
    'PG2-2: Finish never names a dictation address without its id; a start failing inside its post-roll is sent again',
    'Finish waits for a piece on its way; one refused is said, and the same press finishes nothing without it',
    'a piece refused once its screen was left is said on the screen the doctor is on, and once',
    'a piece refused in the midst of a take is said, its microphone let go, and Finish then finishes what is stored',
    'Finish pressed while a piece is on its way is sent wherever the doctor is by then, never once that piece was let go',
    'a recorder that a refused Discard let go counts nothing of what is stored, however late it ends',
    'a Discard carried out ends its dictation on a screen opened of it meanwhile, its microphone and its take too',
    # the session's timer, and the box it opens over the page
    "the page timer speaks the doctors' protocol on its channel",
    'a held take sends at most one activity ping a minute; one that is over sends none, though the key is held on',
    'the idle warning closes an open Sign or Discard box as it opens and says so, so no click acts through it, however it '
    'closes',
    'while the warning is open a scroll keeps no session open: the page makes one itself; every other input does',
    'a box asked before another box opened acts on nothing, and no box opens over another',
    "a click within a double click's reach after the warning closed acts on nothing beneath it; one a moment later acts",
    # the words and the kind of document
    "every request the page sends before Review has lane A's body and headers (its contract file)",
    "the words screen plays lane A's audio parts, taps a word at lane W's own times, and confirms with lane A's body",
    'PAGE-3: an act that answers after the doctor went on draws nothing, and letting go always ends a take',
    'PA-1: Discard and Try again on a screen being left act on nothing, never on the dictation loading next',
    'with nothing chosen, neither Automatic nor a kind, no press is taken and no start leaves',
    # the document, its acts and its signature
    'every act on the document sends exactly the keys the server takes, with the drawing it was made on, and the document is '
    'read again',
    "a refused act is said in the server's own words, and the document is drawn as it now stands",
    'an open editor keeps what is typed in it through every drawing, and when its place is gone what was typed is said',
    'a section without a title prints without one: no heading, nothing to change it with, a name for a screen reader, its '
    'lines like any other',
    'a correction says what it does and where: the title, a heading, a line moved or added; without one the place can be '
    'changed by hand',
    'findings made before a correction that could not be checked again say so, beside the notice that the check is missing',
    'a document that could not be written again stands as it was, and why no new one came is said over it',
    'Sign names the signer, the document and where it goes, and sends the value the server gave with the drawing; it is off '
    'while something is open',
    'the Sign box signs the drawing it was opened on or nothing: not one drawn behind it, nor one of another dictation',
    'the letterhead stands over the document as it prints; one that changed is read before a signature',
    'one request about a document at a time: Sign waits for an act and an act for the Sign, each saying why',
    'an answer that comes after the doctor went elsewhere draws nothing there; the same document opened again is held until '
    'it is answered',
    'a document opened again whose read is still out when its Sign answers shows the signature, never the older read',
    "every text of the server's is escaped wherever it is drawn, in a text and in an attribute",
    # a whole visit: nothing said is lost without a word, and what was said is shown to its doctor alone
    'a visit from the list to its Finish: asked first, recorded in takes, each request as the contract takes it',
    "sixty minutes through the page's own code: the pieces, the clock, ten minutes left, the limit, and every byte at "
    'the server',
    'without a connection it records on, says how much waits, and sends it in order once the server is back',
    'the microphone lost for two minutes: after one the visit is paused, and only Resume goes on',
    'zeros alone for a minute are no recording: paused, and the gap begins with them',
    'a computer asleep: three seconds are a gap that is told, ten minutes a pause; whichever wakes first',
    'a page loaded again shows the visit paused, asks for no microphone, and goes on behind the last piece the server '
    'has',
    'the idle warning never comes over a visit that records, and the usual sign-out comes in a pause once all of it '
    'is sent',
    'Discard in mid-visit with forty pieces waiting: asked first, nothing sent meanwhile, everything zero; refused, '
    'all of it goes on',
    'Finish with sound still to send: how much, and that the page must stay; tried until it is answered',
    "every end of the wipe list ends a visit's microphone and zeroes every buffer of it",
    "a dictation's own requests carry nothing of a visit's",
    'no screen of a finished visit, each failed one among them, says what is true of a dictation alone',
    'a conversation that comes after the doctor went elsewhere is not drawn, there or in another visit, nor kept',
    'every end of the page lets the conversation go, from the page and from its memory',
    'a line of a visit is played from the pieces it spans alone, half a second before to half a second after, each '
    'piece fetched once',
    'of two lines pressed one after the other the last is played, and none once the doctor has left; what comes late '
    'is zeroed',
    "why a visit's note is not there is said in a sentence of its own, and the way on asks for what is missing",
    'a signed visit shows neither its conversation nor its sound',
    'the styles of a finished visit touch nothing that a dictation shows, and hide nothing that may hold the focus',
    # a visit where two things happen at once: a press, an answer, the end of a sign-in, a list read twice
    'an answer made before the last piece was stored, and read after it, takes nothing back: the next take is '
    'stored behind that piece',
    'another doctor signs in, and a piece is the first to be refused: what waits is told as lost, not let go of '
    'like a visit discarded',
    'a Start that does not get through is told aloud, in the title and in words, whatever stopped it; one that '
    'works makes no sound',
    'a Discard with no answer goes out again until there is one, wherever the doctor is; nothing of the visit is '
    'sent meanwhile',
    "the sign-in ended while a visit's Discard is out: it goes out again with the same doctor's next one, and "
    "nothing else of the visit; a Discard refused before changes nothing",
    'from its press on a Resume is one that opens: Pause alone stands there and takes it back, and no late word '
    'of the server opens a microphone',
    'the server has five seconds for its word on a sign-in that ends too soon, from each press on: then Start and'
    ' Resume are refused aloud, and stay so',
    'a Resume that comes through behind the open Discard box stops with the confirmed Discard, whatever becomes '
    'of that',
    'signed in beside this page when all that waited here is sent: the visit on the screen goes on at the first '
    'press, for its own doctor alone',
    'signed in beside, and the visit on the screen was discarded on another device: that is said there, and the '
    'one before it goes on being sent',
    'the newest list that was drawn stands: an older read answered late, or failed, draws nothing over it; but it'
    ' is drawn while the newer one is out',
    'while nothing may be discarded no start is made anew to be discarded, nor one whose screen was left',
    # what the page says of itself, and the way on from where it says it
    'the sign of a visit that does not record yet stands in a box of its own shape; the one that records in none',
    'the row of a visit of which no sound has arrived says what can be done with it: there is no Finish yet, and it may be '
    'recording elsewhere',
    'what is busy, paused or not available just now is told with when to try again, beside the button for it',
    'what could not be read is asked for again from its message, by its own name, and every way that is offered leads '
    'somewhere',
    'the list that cannot be read is asked for again while a visit is still sent from here, until it stands; with nothing '
    'to send it is not',
    'the screen of a dictation or a visit that failed says whose it is and when it began, and leads to the list',
    'in the written-down talk what is missing does not look like a pause',
    'a sign-in that ran out in another tab is told as that, and keeps what a visit here has not sent; one that a hand '
    'ended there takes it',
    'signed in again in another tab, a page with nothing to lose is loaded anew; with something typed or not sent on it, '
    'it asks for the sign-in',
    "after a sign-in in this same tab the doctor's own pause is still one, a loss still a loss, and one Back leads to the "
    'list',
)
UNSAFE = ('eval(', 'new Function', 'document.write', 'insertAdjacentHTML', 'outerHTML')


def source(name: str) -> str:
    return (STATIC / name).read_text(encoding='utf-8')


class SelfContainedTests(SimpleTestCase):
    def test_the_files_load_nothing_from_elsewhere(self):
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
    def test_the_record_lists_every_file_with_gates_ten_percent_over_its_measured_size(self):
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
