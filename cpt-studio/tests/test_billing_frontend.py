"""Release 4, lane CB (PLAN section 3.2; CONTRACT sections D and J): the customer page's billing script and stylesheet,
studio/static/studio/billing.js and billing.css, held to the customer surface's rules - and the browser logic's own tests
(tests/frontend/billing.test.cjs, node) run, every test they declare.

The static rules: no code built from a string and no markup written but through innerHTML (CORE-UX-DESIGN.md section 0
rule 4, as tests/test_frontend.py holds app.js); no request but through the page's registry (window.CPTStudio.api, which
names the page's build and the CSRF header and stays on this origin), and no address but the four billing ones;
nothing kept in the browser; no navigation away from the page and no form posted anywhere (nothing is paid on this site:
the lead's R4-5); no handler, style attribute or form target in what it draws; the customer words (the shared denylist,
ops/verification/customer-denylist.json, on the surface it reads a same-origin script with, and tests/test_frontend.py's
words, with "credit" only in the two phrases CONTRACT S0-7 allows - "Using credit: $X of $Y" and "credit limit"); no
"cost" (the plan's R4-7); every key of a billing answer the script reads is one the contract file gives; no design token
defined, every token read with a fallback, and every class the lane's own (billing-); and the two files' own size budget,
measured with the size gate's instrument (WhiteNoise's gzip: tests/test_static_weight.py)."""
import json
import re
import shutil
import subprocess
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase
from whitenoise.compress import Compressor

ROOT = Path(settings.BASE_DIR)
STATIC = ROOT / 'studio' / 'static' / 'studio'
SCRIPT = STATIC / 'billing.js'
STYLES = STATIC / 'billing.css'
NODE_TESTS = ROOT / 'tests' / 'frontend' / 'billing.test.cjs'
CONTRACT = json.loads((ROOT / 'ops' / 'verification' / 'customer-contract.json').read_text(encoding='utf-8'))
DENYLIST = json.loads((ROOT / 'ops' / 'verification' / 'customer-denylist.json').read_text(encoding='utf-8'))
# The two files' budgets, gzipped as WhiteNoise serves them (the release 3 size gate's instrument, D-X-71), set in the
# open by lane CB's first commit: measured there at 13,774 B (billing.js) and 2,575 B (billing.css), each given room for
# its refutation rounds' repairs. A file past its budget fails here; moving a budget is a change made in the open, with
# its figures in its commit. Moved once, by round 1's repair (2026-11-30): billing.js measured 14,145 B at the build's
# head, 14,956 B after its first ten repairs and 15,158 B with the eleventh; the seven repairs still to come add about
# 1,000 B more, so its budget is 17,000 B, which leaves the next round's repairs about 800 B. billing.css is unchanged.
# Moved again, by round 2's repair (2026-11-30): billing.js measured 16,354 B at round 1's head and 16,936 B after round
# 2's seventeen findings; its names kept in a block of their own (the page's one global scope: CU's guard) add about
# 140 B more, past 17,000 B, so its budget is 18,000 B, which leaves the next round about 900 B. billing.css is
# unchanged (2,676 B).
# Moved a third time, by round 4's repair (2026-11-30): billing.js measured 17,750 B at round 3's head and 17,931 B
# after round 4's first four repairs; all of round 4's repairs measured 18,604 B on a scratch copy before any was
# committed (each step's own figure is in its commit), past 18,000 B, so its budget is 19,500 B, which leaves the
# next round about 900 B. billing.css keeps 3,000 B (2,674 B at round 3's head, 2,833 B with round 4's two
# stylesheet repairs).
BUDGETS = {'billing.js': 19500, 'billing.css': 3000}
# tests/test_frontend.py's reading of what a customer surface never names (vendor and model names, the words the
# customer copy never uses), the same words; "credit" is read once the two phrases CONTRACT S0-7 allows are taken out
FORBIDDEN = re.compile(r'(?<![a-z0-9])(?:corti|astra|fable|openai|anthropic|claude|gemini|google)(?![a-z0-9])'
                       r'|\b(?:providers?|models?|tokens?|credits?|vendors?|sha-?256)\b|/ops/', re.IGNORECASE)
# the two phrases as lane RL's denylist reads them (its allowed_phrases: ASCII, case-insensitive), so 'credit limits'
# is no phrase (CB-r4-2-1)
CREDIT_PHRASES = tuple(re.compile(source, re.ASCII | re.IGNORECASE) for source in (r'\busing credit(?=:)', r'\bcredit limit\b'))
COST = re.compile(r'\bcosts?\b', re.IGNORECASE)
# tests/test_frontend.py's CODE_FROM_STRINGS, the same reading of code built from a string (D368 rounds 3 and 5, D2)
CODE_FROM_STRINGS = re.compile(r'(?<![\w$])eval\b|\[\s*["\'`](?:eval|Function)["\'`]\s*\]'
                               r'|\[\s*["\'`](?:constructor|setTimeout|setInterval)["\'`]\s*\]\s*(?:\?\.\s*)?[(`]'
                               r'|(?<![\w$])Function\s*(?:(?:\?\.\s*)?[(`]|[),]|\??\.\s*(?:call|apply|bind)\b)'
                               r'|\.constructor\s*(?:\?\.\s*)?(?:\(\s*["\'`]|`)'
                               r'|(?<![\w$])set(?:Timeout|Interval)\s*(?:\?\.\s*)?(?:\(\s*["\'`]|`)')
BILLING_ADDRESSES = {'/api/billing', '/api/billing/activity.csv', '/api/billing/funds-request', '/api/billing/method'}
# What ManifestStaticFilesStorage rewrites inside a file it serves (tests/test_static_weight.py's REWRITTEN): with none
# of it the served file is these bytes, and its .gz is WhiteNoise's compression of them
REWRITTEN = re.compile(rb'url\(|@import|sourceMappingURL')
# The tests the node file must declare by name: the money rules and the escaping (a renamed or dropped guard fails here)
NAMED_TESTS = (
    'money: zero, negative, $2,000.00, one cent and large figures format correctly',
    'money: a value that is not a whole number of cents is never shown as a figure',
    "the page never computes a figure: available, documents left, balance, held and limit are the server's own",
    "the low and paused states follow the server's state key, never a page threshold",
    "\"Using credit: $X of $Y\" shows while the server's credit in use is above zero, never capped at the limit",
    "owners act and everyone else reads: the server's can_act decides, never the page's role",
    'a double click starts one request, and the request carries a fresh version-4 client key',
    'a request sent again after its answer was lost carries the same client key; any answer the server gives ends it',
    "the server's refusal sentence is shown as served",
    'while billing is off nothing is drawn, asked, registered or watched',
    'an answer naming another practice than the page shows is never drawn',
    'text from the server is escaped wherever it is drawn, and only a document id that is a UUID is linked',
    'every word the script draws passes the denylist, the word "credit" only in its two phrases',
)


def source(path: Path) -> str:
    return path.read_text(encoding='utf-8')


def without_credit_phrases(text: str) -> str:
    for phrase in CREDIT_PHRASES:
        text = phrase.sub(' ', text)
    return text


def whitenoise_gzip(data: bytes) -> int:
    return len(Compressor.compress_gzip(data))


def contract_keys() -> set:
    """Every key the contract file gives a billing answer (J1, J2, J4, J5, J6) and the session, and the client-outdated
    answer's error_code (API.md: a page of another build is answered 409 {"error_code": "client_outdated"})."""
    keys = {'error_code'}
    types = CONTRACT['types']
    for name in ('billing_session', 'bill', 'funds_request', 'ledger_document', 'ledger_row'):
        keys |= set(types[name]['keys'])
    for name in ('billing', 'billing_funds_request', 'billing_method', 'billing_refused', 'session'):
        keys |= set(CONTRACT[name]['keys'])
    keys |= set(CONTRACT['billing_refused']['keys']['details']['keys'])
    return keys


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
        # the reader is shown on its own cases, so a pattern that stopped matching would not pass for nothing
        for case in ('eval(text)', 'new Function("x")', 'setTimeout("x()", 1)', 'x.constructor("y")'):
            self.assertTrue(CODE_FROM_STRINGS.search(case), case)

    def test_the_script_asks_the_server_only_through_the_registry_and_only_at_the_billing_addresses(self):
        script = source(SCRIPT)
        for call in ('fetch(', 'XMLHttpRequest', 'sendBeacon', 'WebSocket', 'EventSource', 'import(', 'importScripts',
                     'Worker('):
            self.assertNotIn(call, script)
        self.assertIn('state.registry.api(path, options)', script)
        self.assertEqual(script.count('.api('), 1, 'one door to the server: ask()')
        addresses = set(re.findall(r"""['"`](/[^'"`$\s]*)""", script))
        self.assertEqual(addresses - {'/'}, BILLING_ADDRESSES)

    def test_the_script_declares_no_name_in_the_pages_global_scope(self):
        # app.js and billing.js are classic scripts sharing one global scope (CONTRACT D): CU's guard (tests.test_frontend,
        # "the billing script declares none of the page's top-level names") reads a declaration at the start of a line
        # as one in that scope. Every name here stays in one block, under 'use strict' (so its functions stay in it too):
        # the only lines at the left margin are the directive, the header's comments and the block's two braces
        script = source(SCRIPT)
        self.assertEqual(re.findall(r'(?m)^(?:const|let|var|class|(?:async\s+)?function\*?)\s+([A-Za-z_$][\w$]*)', script), [])
        self.assertTrue(script.startswith("'use strict';\n"))
        self.assertEqual(re.findall(r'(?m)^[^\s/].*$', script), ["'use strict';", '{', '}'])
        # the reader is shown on its own cases: a declaration at the margin is read, one indented in a block is not
        self.assertEqual(re.findall(r'(?m)^(?:const|let|var|class|(?:async\s+)?function\*?)\s+([A-Za-z_$][\w$]*)',
                                    'const SLOTS = 1;\nasync function setBusy() {}\n{\n  const kept = 1;\n}\n'), ['SLOTS', 'setBusy'])

    def test_the_script_holds_no_regular_expression_look_behind(self):
        # Safari and iOS before 16.4 refuse a look-behind as they parse a script, which would stop the whole file there:
        # no place, notice or view drawn (CB-r5-1-2; parseDollars matches the digit and puts it back instead)
        look_behind = re.compile(r'\(\?<[=!]')
        self.assertIsNone(look_behind.search(source(SCRIPT)))
        # the reader is shown on its own cases: both look-behinds are read, a look-ahead and a named group are not
        self.assertEqual([bool(look_behind.search(case)) for case in (r'/(?<=\d),/', r'/(?<!x)y/', r'/(?=\d)/', r'/(?<year>\d{4})/')],
                         [True, True, False, False])

    def test_the_script_keeps_nothing_in_the_browser(self):
        script = source(SCRIPT)
        for store in ('localStorage', 'sessionStorage', 'indexedDB', 'cookie', 'caches.', 'openDatabase', 'serviceWorker'):
            self.assertNotIn(store, script)

    def test_the_script_never_takes_the_member_away_and_posts_no_form(self):
        script = source(SCRIPT)
        self.assertIsNone(re.search(r'location\s*\.\s*(?:assign|replace|reload|href)|window\.open|\.href\s*=|\.submit\(\)',
                                    script))
        # the one address the script sets: the Billing view's own hash, when an owner asks to add funds elsewhere
        self.assertEqual(re.findall(r'\.hash\s*=(?!=)', script), ['.hash ='])
        self.assertIn('address.hash = VIEW;', script)
        # the one form it draws is the Add funds dialog's, which the script itself answers: a dialog form, never a
        # form with an address
        self.assertEqual(re.findall(r'<form\b[^>]*>', script),
                         ['<form class="billing-dialog-form" method="dialog" data-billing-form="funds" novalidate>'])

    def test_what_the_script_draws_carries_no_handler_style_or_target(self):
        # markup attributes as the script writes them (name="..."), never its own code (const target = ...)
        script = source(SCRIPT)
        self.assertIsNone(re.search(r'\son[a-z]+="|\sstyle="|\saction="|formaction|\starget="|javascript:|<script|<iframe'
                                    r'|<object|<embed|<link|<meta', script, re.IGNORECASE))
        # the reader is shown on its own cases
        for case in ('<a onclick="x">', '<p style="x">', '<form action="/x">', '<a target="_blank">'):
            self.assertTrue(re.search(r'\son[a-z]+="|\sstyle="|\saction="|\starget="', case), case)
        # every address it draws: the Billing view, a document of this practice, and the activity download
        self.assertEqual({found for found in re.findall(r'href="([^"$]*)', script) if found}, {'#billing', '#doc/'})
        self.assertEqual(re.findall(r'href="\$\{([A-Z_]+)\}"', script), ['CSV_URL'])
        self.assertIn('href="${CSV_URL}" download', script)

    def test_every_class_is_the_lanes_own(self):
        drawn = {name for found in re.findall(r'class="([^"$]*)', source(SCRIPT)) for name in found.split()}
        drawn |= set(re.findall(r"className = '([^']*)'", source(SCRIPT)))
        self.assertTrue(drawn)
        self.assertEqual({name for name in drawn if not name.startswith('billing-')}, set())
        styled = set(re.findall(r'\.([A-Za-z_][\w-]*)', re.sub(r'/\*.*?\*/', '', source(STYLES), flags=re.S)))
        self.assertEqual({name for name in styled if not name.startswith('billing-')}, set())


class WordTests(SimpleTestCase):
    def test_the_customer_words_and_credit_only_in_its_two_phrases(self):
        for path in (SCRIPT, STYLES):
            with self.subTest(path.name):
                text = without_credit_phrases(source(path))
                self.assertEqual(FORBIDDEN.findall(text), [])
                self.assertEqual(COST.findall(text), [])
        # the phrases are there, and only as the lead's words give them
        script = source(SCRIPT)
        self.assertIn('`Using credit: ${money(block.credit_used_cents)} of ${money(block.credit_limit_cents)}.`', script)
        self.assertIn('Your credit limit', script)
        self.assertNotIn('Credit limit', script)
        # a phrase is read whole (CB-r4-2-1): what only contains one is the word itself
        for text in ('Your credit limits', 'credit limited', 'credit limitation', 'Reusing credit: $8.00'):
            self.assertTrue(FORBIDDEN.search(without_credit_phrases(text)), text)
        self.assertEqual(without_credit_phrases('Using credit: $8.00 of $16.00. Your credit limit').count('credit'), 0)

    def test_the_denylist_finds_nothing_in_either_file_as_it_reads_a_same_origin_script(self):
        patterns = [(item['id'], re.compile(item['source'], re.ASCII if item.get('case_sensitive') else re.ASCII | re.IGNORECASE))
                    for item in DENYLIST['patterns'] if 'bundle' in item['surfaces']]
        self.assertGreater(len(patterns), 10)
        for path in (SCRIPT, STYLES):
            text = source(path)
            for allowed in sorted(DENYLIST['allowed'], key=len, reverse=True):
                text = text.replace(allowed, ' ')
            with self.subTest(path.name):
                self.assertEqual([(name, match.group(0)) for name, pattern in patterns for match in pattern.finditer(text)], [])

    def test_every_sentence_either_file_holds_passes_the_denylists_page_patterns(self):
        # the walk reads what the script shows on the dom surface; every literal is read here, whatever path shows it - a
        # toast, the dialog's status line, a notice the node matrix draws no block for (CB-r4-2-0) - comments too
        patterns = [(item['id'], re.compile(item['source'], re.ASCII if item.get('case_sensitive') else re.ASCII | re.IGNORECASE))
                    for item in DENYLIST['patterns'] if 'dom' in item['surfaces']]
        self.assertGreater(len(patterns), 25)
        for path in (SCRIPT, STYLES):
            text = without_credit_phrases(source(path))
            for allowed in sorted(DENYLIST['allowed'], key=len, reverse=True):
                text = text.replace(allowed, ' ')
            with self.subTest(path.name):
                self.assertEqual([(name, match.group(0)) for name, pattern in patterns for match in pattern.finditer(text)], [])
        # the reader is shown on its own cases: a sentence only a toast shows, and one the matrix draws no block for
        for case in ('The server did not confirm the change. Its endpoint trace shows what it says now.',
                     'Sending your request id…', 'Endpoint trace: What is available is low.'):
            self.assertTrue([name for name, pattern in patterns if pattern.search(without_credit_phrases(case))], case)

    def test_every_key_the_script_reads_is_one_the_contract_file_gives(self):
        script = source(SCRIPT)
        read = set(re.findall(r'\.([a-z][a-z0-9]*(?:_[a-z0-9]+)+)\b', script))
        listed = re.search(r'const CENTS_KEYS = \[([^\]]*)\]', script).group(1)
        read |= set(re.findall(r"'([a-z_]+)'", listed))
        self.assertGreater(len(read), 15)
        self.assertEqual(read - contract_keys(), set())
        # the request bodies the script sends are API.md's (J4, J5)
        self.assertIn('json: { amount_cents: cents, client_key: funds.key }', script)
        self.assertIn('json: { method }', script)


class StylesheetTests(SimpleTestCase):
    def test_the_stylesheet_defines_no_token_and_reads_every_token_with_a_fallback(self):
        styles = source(STYLES)
        self.assertNotIn(':root', styles)
        self.assertIsNone(re.search(r'--[\w-]+\s*:', styles), 'the shared look defines the tokens')
        self.assertIsNone(re.search(r'var\(\s*--[\w-]+\s*\)', styles), 'a token read with no fallback')
        self.assertGreater(styles.count('var(--'), 30)

    def test_cus_slot_and_the_line_inside_it_draw_one_rule(self):
        # CU's slot (#billingLine) wears billing-line too, so its rule and this file's drew on the slot and on the link
        # inside it: two rules, 16 px apart (CB-r2-2-7, measured in Chromium by its verifier; no browser ran here). The
        # slot holding this script's root draws none of the line's spacing and rule: one rule, the link's, and none while
        # the root is hidden (an unreadable block)
        styles = source(STYLES)
        line = re.search(r'(?m)^\.billing-line \{([^}]*)\}', styles).group(1)
        drawn = {name for name in ('margin-top', 'padding-top', 'border-top') if re.search(rf'(?<![\w-]){name}\s*:', line)}
        self.assertEqual(drawn, {'margin-top', 'padding-top', 'border-top'})
        reset = re.search(r'(?m)^\.billing-line:has\(> \.billing-slot\) \{([^}]*)\}', styles)
        self.assertIsNotNone(reset, "the slot holding this script's root resets the line's rule")
        self.assertEqual({name for name in drawn if re.search(rf'(?<![\w-]){name}\s*:\s*0\s*;', reset.group(1))}, drawn)

    def test_nothing_scrolls_sideways_on_a_phone(self):
        # at 860 px and less each table row is a card of labelled lines, and the view's two columns one
        styles = source(STYLES)
        phone = re.search(r'@media \(max-width: 860px\) \{(.*?)\n\}', styles, re.S).group(1)
        self.assertIn('.billing-grid { grid-template-columns: minmax(0, 1fr); }', phone)
        self.assertIn('.billing-table, .billing-table tbody, .billing-table tr, .billing-table td { display: block;', phone)
        self.assertIn('content: attr(data-label)', phone)
        self.assertIn('overflow-wrap: anywhere', styles)

    def test_a_money_figure_is_never_cut_across_two_lines(self):
        # every cell wraps anywhere, so a long title or reference never pushes the page sideways - and a figure did
        # too: a due bill's State sentence squeezed the money columns at laptop widths, "$620.00" was drawn as "$62"
        # over "0.00" and "+$2,000.00" as "+$2,000." over "00" (CB-r4-0-0, measured in Chromium). A money cell
        # breaks only where a line may, and an amount keeps its sign with its figure (else a lone minus over "$8.00")
        rules = re.sub(r'/\*.*?\*/', '', source(STYLES), flags=re.S)
        self.assertRegex(rules, r'(?m)^\.billing-table td \{[^}]*overflow-wrap: anywhere;[^}]*\}')
        self.assertIn('\n.billing-table td.billing-r { overflow-wrap: normal; }\n', rules)
        self.assertIn('\n.billing-amount { white-space: nowrap; }\n', rules)

    def test_a_phone_row_stacks_each_part_of_a_value_beside_its_label(self):
        # at 860 px and less a cell is its label (its ::before) and its value, and every part of the value - a ledger row's
        # text and its detail, an amount and "on the monthly bill" - stacks in a grid's second column, as the desktop
        # table stacks them. A flex row of the parts let `anywhere` squeeze "Bonus from CPT Studio" beside a long bonus
        # note to a letter or three a line, "Bon/us/fro/m" (CB-r4-0-4, measured in Chromium)
        phone = re.search(r'@media \(max-width: 860px\) \{(.*?)\n\}', source(STYLES), re.S).group(1)
        phone = re.sub(r'/\*.*?\*/', '', phone, flags=re.S)
        cell = re.search(r'(?m)^  \.billing-table td \{([^}]*)\}', phone).group(1)
        self.assertIn('display: grid; grid-template-columns: max-content minmax(0, 1fr);', cell)
        self.assertNotIn('flex', cell)
        self.assertIn('\n  .billing-table td > * { grid-column: 2; }\n', phone)
        # the money cells the script draws are the ones these rules name: every amount and balance in its .billing-r cell
        script = source(SCRIPT)
        self.assertEqual(len(re.findall(r'<td data-label="(?:Amount|Balance after|Paid)" class="billing-r">', script)), 5)
        self.assertIn('<span class="billing-amount', script)


class SizeTests(SimpleTestCase):
    def test_each_file_is_served_as_it_is_written(self):
        for path in (SCRIPT, STYLES):
            with self.subTest(path.name):
                self.assertIsNone(REWRITTEN.search(path.read_bytes()), f'{path.name} holds something the static storage rewrites')

    def test_each_file_is_within_its_budget_as_whitenoise_serves_it(self):
        for path in (SCRIPT, STYLES):
            with self.subTest(path.name):
                measured = whitenoise_gzip(path.read_bytes())
                self.assertLessEqual(measured, BUDGETS[path.name], f'{path.name}: {measured:,} B gzipped by WhiteNoise, '
                                                                   f'the budget {BUDGETS[path.name]:,} B')

    def test_the_instrument_is_whitenoises_own(self):
        data = SCRIPT.read_bytes()
        once, again = Compressor.compress_gzip(data), Compressor.compress_gzip(data)
        self.assertEqual(once, again)
        self.assertEqual(once[:4], b'\x1f\x8b\x08\x00')
        self.assertEqual(once[4:8], b'\x00\x00\x00\x00')


class BrowserLogicTests(SimpleTestCase):
    def setUp(self):
        self.node = shutil.which('node')
        if self.node is None:
            self.skipTest('node is not installed; the browser logic tests need it')

    def test_the_script_parses(self):
        result = subprocess.run([self.node, '--check', str(SCRIPT)], capture_output=True, text=True, timeout=60, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_browser_logic_unit_tests_pass(self):
        # as tests/test_frontend.py runs app.test.cjs: node counts a file that registers no test as one pass, so every
        # test the file declares must pass, none skipped and none todo, and the named guards must be among them
        text = NODE_TESTS.read_text(encoding='utf-8')
        declared = len(re.findall(r'(?m)^test(?:\.(?:skip|todo|only))?\(', text))
        self.assertEqual(len(re.findall(r'(?m)^test\.(?:skip|todo|only)\(', text)), 0)
        result = subprocess.run([self.node, '--test', '--test-reporter=tap', str(NODE_TESTS)],
                                cwd=ROOT, capture_output=True, text=True, timeout=120, check=False)
        self.assertEqual(result.returncode, 0, result.stdout[-4000:] + result.stderr[-2000:])

        def total(name):
            return [int(n) for n in re.findall(rf'(?m)^# {name} (\d+)$', result.stdout)]
        self.assertGreaterEqual(declared, 50)
        self.assertEqual(total('fail')[-1:], [0], result.stdout[-2000:])
        self.assertEqual((total('skipped')[-1:], total('todo')[-1:]), ([0], [0]), result.stdout[-2000:])
        self.assertTrue(total('pass') and total('pass')[-1] >= declared, (total('pass'), declared))
        passed = set(re.findall(r'(?m)^ok \d+ - (.*)$', result.stdout))
        self.assertEqual([name for name in NAMED_TESTS if name not in passed], [])
