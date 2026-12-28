"""Frontend shell: templates render under the CSP, the approved stylesheet is intact, the customer page's synthetic
fixtures carry the customer contract (client contract customer-2026-12-31, the build specification's section 6 with the
fix passes' line identity, decision ids and download rounds, as ops/verification/customer-contract.json holds it), and
the browser logic's own tests pass (node). Release 3.1 (R4-7): the footer under every view prints the AMA's line from its
one constant (studio.ama.AMA_LINE), and the page names the CPT® code set with its mark wherever it names it. Release 4
(lane CU, PLAN 3.1): the owner's new look - its stylesheet's custom properties pinned, the billing script and its
places loaded and drawn (CONTRACT D), every hook the walk and CORE-UX-DESIGN.md section 8 name still produced, the
sign-in page, the account page and the 404 page restyled under the same rules."""
import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import urllib.request
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from unittest import mock
from urllib.parse import urljoin

from django.conf import settings
from django.contrib.staticfiles.storage import staticfiles_storage
from django.core.management import call_command
from django.template.loader import render_to_string
from django.test import RequestFactory, SimpleTestCase, override_settings

from dictation import printzone
from studio import ama, customer, decisions, views, zones
from studio.access import SecurityHeadersMiddleware

ROOT = Path(settings.BASE_DIR)
STATIC = ROOT / 'studio' / 'static' / 'studio'
TEMPLATES = ROOT / 'studio' / 'templates' / 'studio'
CUSTOMER_FIXTURES = ROOT / 'tests' / 'fixtures' / 'customer'
# The owner-approved look (release 4: the owner's designs of 2026-11-29, D477; PLAN R4-3, moved from the design package of
# 2026-10-23 in the open): styles.css opens with the new look's custom properties, light and dark, transcribed from the
# design's own stylesheet - its bytes must stay the file's prefix, and no rule after it defines one.
APPROVED_CSS_LENGTH = 2897
APPROVED_CSS_SHA256 = '91225b59979553c411a144aa811fc24c83a5a2e9acda5ff75b6a79192d7316f6'
PLAIN_STATIC = {**settings.STORAGES, 'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}}
# The pinned PDF library the review page draws a PDF with (DECISIONS D368): the legacy build of pdfjs-dist 6.5.438 and the
# files it uses, each byte-identical to the npm tarball pdfjs-dist-6.5.438.tgz (sha512 integrity below), and the licence of
# the core-js its legacy build bundles (from core-js-3.51.0.tgz), and nothing else.
PDF_LIB = STATIC / 'lib' / 'pdfjs-6.5.438'
PDF_LIB_NAME = 'studio/lib/pdfjs-6.5.438'
PDF_LIB_INTEGRITY = 'sha512-vg8Pw1x+AFKy4AMDvhuWl5cOYV8d698UoEANoFFhc79hqXDnZQqnOXoxw3HG907WHOg1JYOvLhP756boddFxpA=='
COREJS_INTEGRITY = 'sha512-7bDKx/5jm5MxzsXxc93g6Z2+4ZsuT/MddrfRmTDJNAkWsYWHU8EVNEsBiIEWnMAMCHMmRfUEjkuo3jeNBOIHRw=='
PDF_LIB_SCRIPTS = ('legacy/build/pdf.min.mjs', 'legacy/build/pdf.worker.min.mjs', 'wasm/jbig2_nowasm_fallback.js',
                   'wasm/openjpeg_nowasm_fallback.js')
# The suite's own pin of the library (DECISIONS D368, round 3): the sha256 of every file under PDF_LIB, MANIFEST.json
# included, as the lines "<path> <sha256>\n" sorted by path, hashed together. The checks below read their expectations
# from MANIFEST.json; this one does not, so a changed vendored file - with its manifest entry changed to match - fails
# until this line is changed too, in the open (library_digest).
PDF_LIB_DIGEST = '0a2a90ad83c1c80ba19fc4821e27588f50938c7eda06cc0f23beea8c7aeba0e0'
# core-js's lookup of the global object, as the legacy build bundles it (core-js internals/global-this): the one place
# either legacy file builds a function from a string. It is reached only where globalThis, window, self, global and the
# module's own `this` (undefined in a module) are all missing, which never happens in a browser - and the shell's policy
# has no 'unsafe-eval', so a browser would refuse it anyway. It is allowed by its exact bytes, once per file.
COREJS_GLOBAL_LOOKUP = ('check("object"==typeof globalThis&&globalThis)||check("object"==typeof window&&window)||'
                        'check("object"==typeof self&&self)||check("object"==typeof global&&global)||'
                        'check("object"==typeof this&&this)||function(){return this}()||Function("return this")()')
# Code built from a string, as CODE_FROM_STRINGS reads it in the library's text (D368 rounds 3 and 5, D2): eval named in
# any way (called, or reached as a property: globalThis.eval, x["eval"]); Function called - Function(...), new
# Function(...), self.Function(...), x["Function"](...), Function?.(...) - or used as a tag (Function`...`, new
# Function`...`), passed straight into a call as a value ((0,Function)(...), Reflect.construct(Function, ...)), or called
# through call, apply or bind (Function.call(...), Function?.call(...)); a constructor called with a string literal or used
# as a tag (x.constructor("..."), x.constructor?.("..."), x["constructor"]("..."), x.constructor`...`); and setTimeout or
# setInterval called with a string literal or used as a tag, directly or as a property (setTimeout("..."),
# setTimeout?.("..."), window.setTimeout("..."), window["setTimeout"]("..."), setTimeout`...`). What a text search
# cannot see is not claimed: a value held under another name and called by it (var F = Function; F("..."), or
# [Function][0]("...") and {f: Function}.f("...")), a string held in a variable (setTimeout(code), x.constructor(code)),
# or a name reached by computation (x[name](...)). Those are refused at run time: neither the page's policy nor the
# policy the library's own files are served with (studio.access.SecurityHeadersMiddleware.STATIC_CSP, which binds its
# worker) allows 'unsafe-eval'.
CODE_FROM_STRINGS = re.compile(r'(?<![\w$])eval\b|\[\s*["\'`](?:eval|Function)["\'`]\s*\]'
                               r'|\[\s*["\'`](?:constructor|setTimeout|setInterval)["\'`]\s*\]\s*(?:\?\.\s*)?[(`]'
                               r'|(?<![\w$])Function\s*(?:(?:\?\.\s*)?[(`]|[),]|\??\.\s*(?:call|apply|bind)\b)'
                               r'|\.constructor\s*(?:\?\.\s*)?(?:\(\s*["\'`]|`)'
                               r'|(?<![\w$])set(?:Timeout|Interval)\s*(?:\?\.\s*)?(?:\(\s*["\'`]|`)')
UUID = re.compile(r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$')
# GET /api/session, /api/encounters and /api/encounters/<id>, exactly as the contract file lists them (the build
# specification, section 6, with document.view_media_type, document.converted and the state 'earlier')
CONTRACT = json.loads((ROOT / 'ops' / 'verification' / 'customer-contract.json').read_text(encoding='utf-8'))
ENCOUNTER_KEYS = set(CONTRACT['encounter']['keys'])
DOCUMENT_KEYS = set(CONTRACT['encounter']['keys']['document']['keys'])
CODE_KEYS = set(CONTRACT['types']['code']['keys'])
SESSION_KEYS = set(CONTRACT['session']['keys'])
ROW_KEYS = set(CONTRACT['types']['list_row']['keys'])
STATES = set(CONTRACT['types']['state']['enum'])
LIST_ROW_PDF_MEDIA_TYPE = 'application/pdf'  # a document block's media_type of a PDF upload
# What a customer surface never names (the build specification, section 0): vendor and model names, and the words the
# customer copy never uses.
FORBIDDEN = re.compile(r'(?<![a-z0-9])(?:corti|astra|fable|openai|anthropic|claude|gemini|google)(?![a-z0-9])'
                       r'|\b(?:providers?|models?|tokens?|credits?|vendors?|sha-?256)\b|/ops/', re.IGNORECASE)
# Release 3.1 (R4-7): "CPT" naming the code set without its mark - never "CPT Studio", the product's name, nor a name
# joined to it (X-CPT-Poll, CPT-Studio-draft-...), nor the AMA's own "CPT © 2026"
UNMARKED_CPT = re.compile(r'(?<![\w-])CPT(?![®\w-]|\s+(?:Studio|STUDIO|©))')
# The files of every surface that prints the AMA's line, each of which reads it from studio.ama and none of which holds
# a copy (the one constant, one place: R4-7) - with the code that judges a report by it (studio/customer.py, the
# refutation's complete-0) and the readers that hold the deployed site to it (ops/ama_line.cjs, ops/walk.cjs: regress-2)
AMA_READERS = ('studio/templates/studio/index.html', 'studio/templates/studio/ops_base.html', 'studio/templates/studio/login.html',
               'studio/templatetags/ama_line.py', 'studio/static/studio/app.js', 'studio/static/studio/styles.css',
               'studio/physician_pdf.py', 'studio/physician_report.py', 'studio/record_bundle.py',
               'ops/dev_preview_server.cjs', 'studio/customer.py', 'ops/ama_line.cjs', 'ops/walk.cjs')
INSURANCE = [('medicare', 'Medicare'), ('medicaid', 'Medicaid'), ('commercial', 'Commercial or other'),
             ('unknown', 'Not sure')]
# The server's sentences for a line the second check added (studio/customer.py, FIX-SPEC-2 section 3): with the status
# the second check gave it, or - for a line stored without one - the sentence without a status
ADDED_SENTENCES = {customer.ADDED_BY_CHECK,
                   *(customer.ADDED_WITH_STATUS.format(status=words) for words in customer.CHECK_STATUS_WORDS.values())}


class _Audit(HTMLParser):
    """Collects what the CSP (script-src 'self', no inline handlers) cares about."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids, self.script_sources, self.handlers, self.unsafe_urls, self.external = [], [], [], [], []
        self.inline_script = False
        self._in_script = False

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if values.get('id'):
            self.ids.append(values['id'])
        for name, value in attrs:
            if name.startswith('on'):
                self.handlers.append(f'{tag}[{name}]')
            if name in {'href', 'src', 'action'} and value:
                lowered = value.strip().lower()
                if lowered.startswith(('javascript:', 'data:text/html', 'vbscript:')):
                    self.unsafe_urls.append(value)
                if lowered.startswith(('http:', 'https:', '//')):
                    self.external.append(value)
        if tag == 'script':
            self.script_sources.append(values.get('src'))
            self._in_script = True

    def handle_endtag(self, tag):
        if tag == 'script':
            self._in_script = False

    def handle_data(self, data):
        if self._in_script and data.strip():
            self.inline_script = True


def _audit(html):
    audit = _Audit()
    audit.feed(html)
    return audit


def _customer(name):
    return json.loads((CUSTOMER_FIXTURES / name).read_text(encoding='utf-8'))


def library_digest(root):
    """PDF_LIB_DIGEST's reading of a library folder: every file's "<path> <sha256>" line, sorted by path, hashed."""
    lines = sorted(f'{path.relative_to(root).as_posix()} {hashlib.sha256(path.read_bytes()).hexdigest()}\n'
                   for path in Path(root).rglob('*') if path.is_file())
    return hashlib.sha256(''.join(lines).encode('utf-8')).hexdigest()


def _strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield key
            yield from _strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _strings(item)


@override_settings(STORAGES=PLAIN_STATIC)
class ShellTemplateTests(SimpleTestCase):
    def render_index(self, specialty='Gastroenterology', **more):
        return render_to_string('studio/index.html', {'release': 'test-release', 'specialty': specialty, **more},
                                request=RequestFactory().get('/'))

    def test_index_renders_static_paths_and_a_csrf_token_from_the_request_alone(self):
        html = self.render_index()
        for path in ('/static/studio/styles.css', '/static/studio/app.js', '/static/studio/favicon.svg'):
            self.assertIn(path, html)
        self.assertIn('name="csrfmiddlewaretoken"', html)
        self.assertNotRegex(html, r'\{[%{]')

    def test_index_names_the_pinned_pdf_library_on_its_body_and_loads_no_more_scripts(self):
        html = self.render_index()
        body = re.search(r'<body ([^>]*)>', html).group(1)
        self.assertEqual(dict(re.findall(r'(data-pdf-module|data-pdf-worker)="([^"]*)"', body)), {
            'data-pdf-module': f'/static/{PDF_LIB_NAME}/legacy/build/pdf.min.mjs',
            'data-pdf-worker': f'/static/{PDF_LIB_NAME}/legacy/build/pdf.worker.min.mjs'})
        self.assertNotIn('modulepreload', html, 'the library is loaded only when a PDF is viewed')

    def test_index_obeys_the_content_security_policy(self):
        audit = _audit(self.render_index())
        self.assertFalse(audit.inline_script, 'inline script would be blocked by script-src self')
        self.assertEqual(audit.handlers, [])
        self.assertEqual(audit.unsafe_urls, [])
        self.assertEqual(audit.external, [], 'no external fonts, scripts or requests')
        # release 4 (CONTRACT D; CORE-UX-DESIGN.md rule 4 as amended): the page's script, then lane CB's billing script
        # the bulk upload: its view's script, after them (it draws through the same registry)
        self.assertEqual(audit.script_sources, ['/static/studio/app.js', '/static/studio/billing.js',
                                                '/static/studio/bulk.js'],
                         'exactly the three same-origin scripts, in that order')

    def test_index_carries_the_live_labels_not_the_design_preview_ones(self):
        html = self.render_index()
        self.assertIn('Synthetic only', html)
        self.assertIn('Original documentation. Clearer decisions.', html)
        # release 4 (the plan's R4-7): the footer's words no longer contradict the Billing view
        self.assertIn('Synthetic documents only. The codes are not for insurance claims.', html)
        self.assertNotIn('Not for billing</span>', html)
        # round 1's CU-r1-1-6: neither dialog says an export is not for billing, under the upload's price line
        self.assertNotRegex(html, r'(?i)not for billing')
        self.assertIn('Every export is marked synthetic, not for insurance claims.', html)
        self.assertIn('Every report is marked as synthetic data, not for insurance claims.', html)
        self.assertIn('This document is synthetic and contains no real patient information.', html)
        self.assertIn('Start coding review', html)
        for preview_only in ('Design preview', 'Explore sample results', 'Northside Practice', 'Fictional examples · No AI processing'):
            self.assertNotIn(preview_only, html)
        self.assertRegex(html, r'<select id="specialty" disabled><option>Gastroenterology</option></select>')
        for family in ('EGD', 'Colonoscopy', 'ERCP', 'Endoscopic ultrasound', 'Sigmoidoscopy'):
            self.assertNotIn(f'<option>{family}', html, 'service families are internal, never a required choice')

    def test_the_footer_under_every_view_prints_the_ama_line_from_its_one_constant(self):
        # release 3.1 (R4-7): the shell's footer sits under every view (the codes, the review dialog, History and the
        # toasts are drawn above it) and prints studio.ama.AMA_LINE through its template tag, read when the page is drawn
        self.assertEqual(ama.AMA_LINE, 'CPT® is a registered trademark of the American Medical Association. CPT © 2026 '
                                       'American Medical Association. All rights reserved.')
        html = self.render_index()
        footer = re.findall(r'<footer class="app-footer">(.*?)</footer>', html, re.S)
        self.assertEqual(footer, ['<p class="footer-words"><strong>Original documentation. Clearer decisions.</strong> Synthetic '
                                  f'documents only. The codes are not for insurance claims.</p><p class="ama-line">{ama.AMA_LINE}</p>'])
        self.assertLess(html.index('<main id="main"'), html.index('<footer class="app-footer">'))
        with mock.patch.object(ama, 'AMA_LINE', 'A changed line.'):
            self.assertIn('<p class="ama-line">A changed line.</p>', self.render_index())
        source = (TEMPLATES / 'index.html').read_text(encoding='utf-8')
        self.assertIn('<p class="ama-line">{% ama_line %}</p></footer>', source)
        self.assertTrue(source.startswith('{% load static ama_line %}<!doctype html>'))

    def test_the_review_dialog_prints_the_ama_line_under_the_code_it_shows(self):
        # the refutation of release 3.1, complete-5: the review dialog is a modal - while it shows a code and its reason,
        # the footer's line sits blurred and inert behind its backdrop - so it prints the line itself, under its buttons,
        # from the same constant through the same tag; no other dialog shows a code
        def review_dialog(html):
            return re.search(r'<dialog id="reviewDialog".*?</dialog>', html, re.S).group(0)
        html = self.render_index()
        dialog = review_dialog(html)
        self.assertIn('id="reviewCode"', dialog)
        self.assertEqual(re.findall(r'<p class="ama-line">(.*?)</p>', dialog), [ama.AMA_LINE])
        self.assertLess(dialog.index('id="saveReview"'), dialog.index('<p class="ama-line">'))
        # release 4 (the plan's R4-8): the footer's and the review dialog's, and About's and Export's
        self.assertEqual(html.count('<p class="ama-line">'), 4)
        with mock.patch.object(ama, 'AMA_LINE', 'A changed line.'):
            self.assertIn('<p class="ama-line">A changed line.</p>', review_dialog(self.render_index()))

    def test_the_ama_line_is_written_once_and_every_surface_reads_it(self):
        # release 3.1 (R4-7): one constant, one place - no file of a surface that prints the line holds its words
        # one plain string literal on one line, as the dev preview and the walk read it (ops/ama_line.cjs, the reader
        # both share: its pattern is this one)
        written = re.findall(r'^AMA_LINE = ([\'"])((?:(?!\1)[^\\\n])+)\1$', (ROOT / 'studio' / 'ama.py').read_text(encoding='utf-8'),
                             re.M)
        self.assertEqual([text for _, text in written], [ama.AMA_LINE])
        reader = (ROOT / 'ops' / 'ama_line.cjs').read_text(encoding='utf-8')
        self.assertIn(r'''const LITERAL = /^AMA_LINE = (['"])((?:(?!\1)[^\\\n])+)\1$/m;''', reader)
        for name in ('ops/dev_preview_server.cjs', 'ops/walk.cjs'):  # each reads it through that reader, never its own
            with self.subTest(reads=name):
                source = (ROOT / name).read_text(encoding='utf-8')
                self.assertIn("require('./ama_line.cjs')", source)
                self.assertNotIn('AMA_LINE = ', source)
        for name in AMA_READERS:
            with self.subTest(name):
                text = (ROOT / name).read_text(encoding='utf-8')
                self.assertNotIn('registered trademark', text)
                self.assertNotIn('American Medical Association', text)

    def test_the_page_names_the_cpt_code_set_with_its_mark(self):
        # release 3.1 (R4-7): "CPT" names the code set as "CPT®" wherever the shell says it; "CPT Studio" is the product
        html = self.render_index()
        self.assertEqual(UNMARKED_CPT.findall(html), [])
        self.assertEqual(html.count('suggested CPT® codes'), 2)  # the page's description and the About dialog
        self.assertGreaterEqual(html.count('CPT Studio'), 5)  # the control: the product's name, unmarked
        self.assertEqual(UNMARKED_CPT.findall('suggested CPT codes · CPT ONLY'), ['CPT', 'CPT'])  # the pattern reads both

    def test_upload_asks_for_the_insurance_with_four_fixed_choices(self):
        html = self.render_index()
        select = re.search(r'<label>Insurance<select id="insurance">(.*?)</select></label>', html)
        self.assertIsNotNone(select, 'the upload dialog labels its insurance select')
        options = re.findall(r'<option value="(\w+)"( selected)?>([^<]+)</option>', select.group(1))
        self.assertEqual([(value, label) for value, _, label in options], INSURANCE)
        self.assertEqual([value for value, selected, _ in options if selected], ['unknown'], 'Not sure until the member chooses')

    def test_every_element_id_the_script_looks_up_exists(self):
        index_ids = set(_audit(self.render_index()).ids)
        script = (STATIC / 'app.js').read_text(encoding='utf-8')
        rendered_ids = set(re.findall(r'id="([A-Za-z][\w-]*)"', script)) | set(re.findall(r"\.id = '([A-Za-z][\w-]*)'", script))
        looked_up = set()
        for selector in re.findall(r"\$\$?\('([^']*)'", script):
            looked_up.update(re.findall(r'#([A-Za-z][\w-]*)', selector))
        missing = sorted(looked_up - index_ids - rendered_ids)
        # ruling DA-18: the script asks whether the shell has the menu entry a practice with signed documents alone gets
        self.assertEqual(missing, ['signedNav'])
        self.assertIn('signedNav', _audit(self.render_index(signed_documents=True)).ids)
        # the coding review page (2026-11-20): the review dialog's statement is the label #reviewAcknowledgement, its
        # checkbox #reviewAckBox; the addendum dialog and the modifier choice are gone with the old page
        # the fix pass (2026-11-21): the review dialog states the line it decides - its units and modifiers - as #reviewLine
        self.assertTrue({'uploadDialog', 'insurance', 'reviewDialog', 'reviewAcknowledgement', 'reviewAckBox', 'reviewAckText',
                         'reviewLine', 'reviewNote', 'saveReview', 'exportDialog', 'aboutDialog', 'updateNotice',
                         'toast'} <= index_ids)
        self.assertFalse({'addendumDialog', 'reviewModifier', 'reviewModifierField'} & index_ids)
        # the review page's own hooks (section 7) are drawn by the script
        self.assertTrue({'documentViewer', 'quotesPanel', 'questionsPanel', 'sendAnswers', 'codesList', 'notesPanel'} <= rendered_ids)

    def test_login_renders_the_error_escaped_with_csrf_and_the_next_target(self):
        html = render_to_string('studio/login.html', {'error': '<b>Wrong</b> password', 'next': '/#doc/x"y'},
                                request=RequestFactory().get('/login/'))
        self.assertIn('&lt;b&gt;Wrong&lt;/b&gt; password', html)
        self.assertIn('role="alert"', html)
        self.assertIn('name="csrfmiddlewaretoken"', html)
        self.assertIn('name="next" value="/#doc/x&quot;y"', html)
        self.assertIn('Synthetic demonstration · Authorized users only', html)
        self.assertIn('name="username"', html)
        self.assertIn('name="password" type="password"', html)
        audit = _audit(html)
        self.assertFalse(audit.inline_script)
        # one same-origin script: session_news.js (integrated refutation round 1, session-0; tests/test_session_news.py)
        self.assertEqual(audit.script_sources, ['/static/studio/session_news.js'])
        self.assertEqual(audit.handlers, [])
        self.assertEqual(audit.external, [])

    def test_login_without_an_error_shows_no_alert(self):
        html = render_to_string('studio/login.html', {'error': '', 'next': '/'}, request=RequestFactory().get('/login/'))
        self.assertNotIn('role="alert"', html)
        self.assertNotIn('role="status"', html)

    def test_login_says_why_a_session_ended(self):
        # B5, item 5: the sentence the view gives (studio.views._signed_out_notice), as a status, escaped
        html = render_to_string('studio/login.html', {'error': '', 'next': '/', 'notice': 'You were signed out <b>'},
                                request=RequestFactory().get('/login/'))
        self.assertIn('<p class="upload-status" role="status">You were signed out &lt;b&gt;</p>', html)

    def test_the_console_signs_itself_out_and_without_script_moves_away_after_the_operators_limit(self):
        # B5, item 4: ops_session.js on every signed-in console page; without script a refresh ten seconds after the
        # session's own end (studio.sessions.page_config's refresh_seconds: tests.test_sessions.PageConfigTests), and
        # ten seconds after the operators' idle limit where a page is given none
        source = (TEMPLATES / 'ops_base.html').read_text(encoding='utf-8')
        self.assertIn('{% if user.is_authenticated %}<script src="/static/studio/ops_session.js" defer></script>', source)
        self.assertIn('<noscript><meta http-equiv="refresh" content="{{ request.cpt_page.refresh_seconds|default:'
                      f'{settings.SESSION_IDLE_OPERATOR_SECONDS + 10} }}}};url=/login/?reason=idle"></noscript>{{% endif %}}',
                      source)

    def test_release_one_s_pages_obey_the_content_security_policy(self):
        allowed = {'/static/studio/ops_session.js', '/static/studio/ops_second_factor.js'}
        for name in ('ops_base.html', 'ops_login.html', 'ops_second_factor.html', 'ops_enrol.html', 'ops_security.html',
                     'account_security.html', 'login.html', 'index.html', 'error_404.html'):  # release 4: the 404 page
            with self.subTest(name):
                audit = _audit((TEMPLATES / name).read_text(encoding='utf-8'))
                self.assertFalse(audit.inline_script)
                self.assertEqual(audit.handlers, [])
                self.assertEqual(audit.unsafe_urls, [])
                self.assertEqual([src for src in audit.script_sources if src not in allowed and '{% static' not in src], [])
        # Dictation Studio's page (DS-28): the same audit, and its one script is its own, by {% static %}
        with self.subTest('dictation/page.html'):
            audit = _audit((ROOT / 'dictation' / 'templates' / 'dictation' / 'page.html').read_text(encoding='utf-8'))
            self.assertFalse(audit.inline_script)
            self.assertEqual(audit.handlers, [])
            self.assertEqual(audit.unsafe_urls, [])
            self.assertEqual(audit.external, [])
            self.assertEqual(audit.script_sources, ["{% static 'dictation/dictation.js' %}"])


class StaticAssetTests(SimpleTestCase):
    def test_stylesheet_keeps_the_approved_design_byte_for_byte(self):
        data = (STATIC / 'styles.css').read_bytes()
        self.assertEqual(hashlib.sha256(data[:APPROVED_CSS_LENGTH]).hexdigest(), APPROVED_CSS_SHA256)

    def test_every_export_rule_after_the_approved_prefix_draws_the_excel_button_as_the_pdfs(self):
        # D437 (EXCEL-SPEC 3.3, C3-7): the Excel button is drawn as the PDF buttons are - full width, legible while it is
        # being made (a disabled button is otherwise dimmed), its icon pulsing - so each selector naming .export-pdf (not
        # .export-pdf-note) is paired, in its rule, with the same selector for .export-xlsx. Release 4's stylesheet (lane
        # CU) has three such rules: its reduced motion is one rule for every element, and the dialog's size is the page's
        appended = (STATIC / 'styles.css').read_bytes()[APPROVED_CSS_LENGTH:].decode('utf-8')
        rules = re.findall(r'([^{};]+)\{[^{}]*\}', re.sub(r'/\*.*?\*/', '', appended, flags=re.DOTALL))
        paired = 0
        for rule in rules:
            selectors = [selector.strip() for selector in rule.split(',')]
            for selector in selectors:
                if re.search(r'\.export-pdf(?![\w-])', selector):
                    self.assertIn(re.sub(r'\.export-pdf(?![\w-])', '.export-xlsx', selector), selectors, rule.strip())
                    paired += 1
        self.assertEqual(paired, 3)  # release 4's three export rules (width, busy, its icon)

    def test_appended_rules_add_elements_without_redefining_tokens(self):
        appended = (STATIC / 'styles.css').read_bytes()[APPROVED_CSS_LENGTH:].decode('utf-8')
        self.assertNotIn(':root', appended)
        self.assertIsNone(re.search(r'--[\w-]+\s*:', appended), 'design tokens are defined only by the approved rules')

    def test_assets_are_self_contained(self):
        for name in ('styles.css', 'app.js'):
            text = (STATIC / name).read_text(encoding='utf-8')
            self.assertIsNone(re.search(r'https?://|@import|url\(', text), name)
        script = (STATIC / 'app.js').read_text(encoding='utf-8')
        for unsafe in ('eval(', 'new Function', 'document.write', 'insertAdjacentHTML', 'outerHTML'):
            self.assertNotIn(unsafe, script)
        favicon = (STATIC / 'favicon.svg').read_text(encoding='utf-8')
        self.assertTrue(favicon.startswith('<svg xmlns="http://www.w3.org/2000/svg"'))
        self.assertNotIn('<script', favicon)
        # Dictation Studio's files (DS-29) under the same rules
        dictation = ROOT / 'dictation' / 'static' / 'dictation'
        for name in ('dictation.js', 'dictation-worklet.js', 'dictation.css', 'signed.js'):
            text = (dictation / name).read_text(encoding='utf-8')
            self.assertIsNone(re.search(r'https?://|@import|url\(', text), name)
            if name.endswith('.js'):
                for unsafe in ('eval(', 'new Function', 'document.write', 'insertAdjacentHTML', 'outerHTML'):
                    self.assertNotIn(unsafe, text, name)

    def test_the_customer_page_names_no_vendor_model_or_machinery(self):
        for path in (STATIC / 'app.js', STATIC / 'styles.css', TEMPLATES / 'index.html', TEMPLATES / 'login.html',
                     TEMPLATES / 'account_security.html', TEMPLATES / 'error_404.html'):  # release 4: every page CU draws
            with self.subTest(path.name):
                self.assertEqual(FORBIDDEN.findall(path.read_text(encoding='utf-8')), [])

    def test_the_page_sends_the_client_version_of_this_contract(self):
        script = (STATIC / 'app.js').read_text(encoding='utf-8')
        self.assertIn("const CLIENT_VERSION = 'customer-2026-12-31';", script)
        self.assertRegex(script, r'\[CLIENT_HEADER\]: CLIENT_VERSION')


class ZoneTimesTests(SimpleTestCase):
    """DA-27: a moment reads the same on a page and on a paper. tests/fixtures/zone-times.json holds moments and the
    server's own words for each; tests/frontend/app.test.cjs holds the page's words to the same rows."""

    def test_the_table_is_the_servers_words_in_every_zone_on_offer(self):
        rows = json.loads((ROOT / 'tests' / 'fixtures' / 'zone-times.json').read_text(encoding='utf-8'))['times']
        for at, zone, time, day in rows:
            moment = datetime.fromisoformat(at)
            with self.subTest(at=at, zone=zone):
                self.assertEqual((printzone.stamp(moment, zone), printzone.day(moment, zone)), (time, day))
        self.assertEqual({zone for _at, zone, _time, _day in rows}, {*zones.LABELS, 'UTC'})
        for name in zones.LABELS:  # each in winter and in summer, at midnight and at noon
            told = {time.rpartition(' ')[0] for _at, zone, time, _day in rows if zone == name}
            self.assertLessEqual({f'15 {month} 2027, 12:00 {half}' for month in ('Jan', 'Jul') for half in ('AM', 'PM')},
                                 told, name)


class CustomerFixtureTests(SimpleTestCase):
    """The customer page's fixtures (tests/fixtures/customer), which its node tests and ops/dev_preview_server.cjs read:
    hand-made, synthetic, and shaped exactly as section 6 serves the customer contract."""

    def encounters(self):
        return {path.name: _customer(path.name) for path in sorted(CUSTOMER_FIXTURES.glob('encounter-*.json'))}

    def test_every_encounter_fixture_has_exactly_the_contract_keys(self):
        docs = self.encounters()
        self.assertEqual(len(docs), 12)
        self.assertEqual(DOCUMENT_KEYS, {'name', 'media_type', 'size', 'kind', 'original_url', 'view_url',
                                         'view_media_type', 'converted', 'view_conversion',
                                         'page_check'})  # release 4.5
        for name, doc in docs.items():
            with self.subTest(name):
                self.assertEqual(set(doc), ENCOUNTER_KEYS)
                self.assertEqual(set(doc['document']), DOCUMENT_KEYS)
                self.assertIn(doc['document']['view_media_type'], ('application/pdf', 'text/plain', None))
                self.assertIs(type(doc['document']['converted']), bool)
                # I1-12, I2-2: the stored conversion a Word document's view serves (a UUID), else none
                if doc['document']['converted']:
                    self.assertRegex(doc['document']['view_conversion'], UUID)
                else:
                    self.assertIsNone(doc['document']['view_conversion'])
                self.assertEqual(doc['document']['view_url'] is None, doc['document']['view_media_type'] is None)
                self.assertRegex(doc['id'], UUID)
                self.assertIn(doc['state'], STATES)
                self.assertTrue(doc['title'].startswith('Synthetic '))
                for code in doc['codes']:
                    self.assertEqual(set(code), CODE_KEYS)
        # every state but stopped - and but D572's two (no hand-made fixture: the page's own tests build their documents,
        # app.test.cjs) and the bulk upload's three (a batch's document before its round 1: its page is a no-round
        # document's, held by tests/test_bulk_flow.CustomerTests and ContractTests, and its list bulk.js's)
        self.assertEqual({doc['state'] for doc in docs.values()},
                         STATES - {'stopped', 'other_specialty', 'not_coded'} - set(CONTRACT['vocabulary']['bulk_states']))
        # a Word document viewed as the PDF it was converted to, and the earlier review of one never converted
        self.assertEqual([(doc['document']['view_media_type'], doc['document']['converted'])
                          for doc in (docs['encounter-word.json'], docs['encounter-earlier.json'])],
                         [('application/pdf', True), (None, False)])

    def test_session_and_list_fixtures_have_exactly_the_contract_keys(self):
        for name in ('session.json', 'session-agent.json'):
            self.assertEqual(set(_customer(name)), SESSION_KEYS, name)
        self.assertEqual(_customer('session-agent.json')['user']['actor_kind'], 'agent')
        rows = _customer('encounters.json')['encounters']
        self.assertEqual({row['id'] for row in rows}, {doc['id'] for doc in self.encounters().values()})
        for row in rows:
            self.assertEqual(set(row), ROW_KEYS, row['id'])

    def test_the_list_fixtures_are_a_first_page_with_its_total_and_each_rows_opens_pdf(self):
        # release 2 (R2-19, R2-16, R2-24): a list answer is one page - its rows, the next page's cursor (none: the whole
        # list is on it) and the list's total - and a row says opens_pdf when its document's first stored file is a PDF
        # of at most 1 MiB, which is what each encounter fixture's document block shows
        self.assertEqual(set(CONTRACT['list']['keys']), {'encounters', 'next', 'total', 'workspace'})
        listing = _customer('encounters.json')
        self.assertEqual(set(listing), set(CONTRACT['list']['keys']))
        self.assertEqual((listing['next'], listing['total']), (None, len(listing['encounters'])))
        documents = {doc['id']: doc['document'] for doc in self.encounters().values()}
        for row in listing['encounters']:
            document = documents[row['id']]
            with self.subTest(row['id']):
                self.assertIs(row['opens_pdf'], document['kind'] == 'upload' and document['media_type'] == LIST_ROW_PDF_MEDIA_TYPE
                              and document['size'] <= 1024 * 1024)
        self.assertEqual({row['opens_pdf'] for row in listing['encounters']}, {True, False})
        session = _customer('session.json')['workspace']['id']  # the practice the page was read in (I1-2)
        self.assertEqual(listing['workspace'], session)
        self.assertEqual(_customer('encounters-empty.json'), {'encounters': [], 'next': None, 'total': 0, 'workspace': session})

    def test_every_code_row_names_its_line(self):
        # the fix pass, section 1: the coding review's codes are lines L1..Ln in its order, the codes the second check
        # added are M1..Mk after them; a decision names its line, so one code may stand on two lines
        repeated = 0
        for name, doc in self.encounters().items():
            with self.subTest(name):
                lines = [code['line'] for code in doc['codes']]
                listed = [line for line in lines if line.startswith('L')]
                added = [line for line in lines if line.startswith('M')]
                self.assertEqual(lines, listed + added)
                self.assertEqual(listed, [f'L{n}' for n in range(1, len(listed) + 1)])
                self.assertEqual(added, [f'M{n}' for n in range(1, len(added) + 1)])
                for code in doc['codes']:
                    self.assertEqual(code['line'].startswith('M'), code['second_check']['reason'] in ADDED_SENTENCES)
                    # units as the coding review wrote them: a whole number, 0 included, or null (not given)
                    self.assertTrue(code['units'] is None or (type(code['units']) is int and code['units'] >= 0))
                codes = [code['code'] for code in doc['codes']]
                repeated += len(codes) - len(set(codes))
        self.assertGreaterEqual(repeated, 1, 'a fixture lists one code on two lines')
        same = _customer('encounter-same-code.json')
        self.assertEqual([(code['line'], code['code'], code['modifiers'], code['units']) for code in same['codes']
                          if code['code'] == '45380'], [('L3', '45380', [], 1), ('M1', '45380', ['XS'], None)])

    def test_the_fixtures_name_no_vendor_model_or_machinery(self):
        # release 3 (R3-9): a session's diagnosis_acknowledgement is the server's exact attestation, which names "the
        # treating provider" - the clinician, wording the customer denylist keeps soft (provider_word), not a vendor or
        # machinery - so it alone is spared, and only while it is the server's own sentence for the fixture's kind
        for path in sorted(CUSTOMER_FIXTURES.glob('*.json')):
            with self.subTest(path.name):
                fixture = _customer(path.name)
                spared = fixture.get('diagnosis_acknowledgement') if path.name.startswith('session') else None
                if spared is not None:
                    self.assertEqual(spared, decisions.DIAGNOSIS_ACKNOWLEDGEMENTS[fixture['user']['actor_kind']])
                found = [value for value in _strings(fixture) if FORBIDDEN.search(value) and value != spared]
                self.assertEqual(found, [])


class PdfLibraryTests(SimpleTestCase):
    """The PDF library the review page loads for a document viewed as a PDF: pinned, served by this site with its licence,
    loadable under the shell's policy (its modules as JavaScript, through Django and WhiteNoise, after collectstatic with
    the manifest storage the image builds with)."""

    def manifest(self):
        return json.loads((PDF_LIB / 'MANIFEST.json').read_text(encoding='utf-8'))

    def test_every_pinned_file_is_listed_with_its_checksum_and_nothing_else_is_there(self):
        manifest = self.manifest()
        self.assertEqual((manifest['schema'], manifest['name'], manifest['version'], manifest['build'], manifest['license']),
                         ('cpt-studio-third-party@2', 'pdfjs-dist', '6.5.438', 'legacy', 'Apache-2.0'))
        self.assertEqual(manifest['npm_integrity'], PDF_LIB_INTEGRITY)
        self.assertEqual([(item['name'], item['version'], item['license'], item['npm_integrity'], item['in']) for item in manifest['bundled']],
                         [('core-js', '3.51.0', 'MIT', COREJS_INTEGRITY, list(PDF_LIB_SCRIPTS[:2]))])
        listed = {item['path']: item for item in manifest['files']}
        present = {path.relative_to(PDF_LIB).as_posix() for path in PDF_LIB.rglob('*') if path.is_file()}
        self.assertEqual(present, set(listed) | {'MANIFEST.json'})
        for name, item in listed.items():
            with self.subTest(name):
                data = (PDF_LIB / name).read_bytes()
                self.assertEqual((len(data), hashlib.sha256(data).hexdigest()), (item['bytes'], item['sha256']))
                self.assertTrue(item['why'])
                # each file keeps its path in its package (the core-js licence is that package's own LICENSE)
                expected = ('core-js@3.51.0', 'package/LICENSE') if name == 'core-js-3.51.0/LICENSE' else ('pdfjs-dist@6.5.438', f'package/{name}')
                self.assertEqual((item['package'], item['npm_path']), expected)
        self.assertTrue((PDF_LIB / 'LICENSE').read_text(encoding='utf-8').startswith('\n                                 Apache License'))
        corejs = (PDF_LIB / 'core-js-3.51.0' / 'LICENSE').read_text(encoding='utf-8')
        self.assertTrue(corejs.startswith('Copyright (c) 2013–2025 Denis Pushkarev (zloirock.ru)\n'))
        self.assertIn('Permission is hereby granted, free of charge, to any person obtaining a copy', corejs)
        # the legacy build's two files (no modern build/), the two image decoders without WebAssembly and two standard
        # fonts: no source maps, no scripting sandbox, no WebAssembly, no renderer worker
        self.assertEqual(sorted(name for name in listed if not name.split('/')[-1].startswith('LICENSE')), [
            'legacy/build/pdf.min.mjs', 'legacy/build/pdf.worker.min.mjs', 'standard_fonts/FoxitDingbats.pfb',
            'standard_fonts/FoxitSymbol.pfb', 'wasm/jbig2_nowasm_fallback.js', 'wasm/openjpeg_nowasm_fallback.js'])
        self.assertFalse((PDF_LIB / 'build').exists())
        # the licence is of the core-js version the legacy build carries: each file's core-js record names it
        for name in PDF_LIB_SCRIPTS[:2]:
            with self.subTest(name):
                text = (PDF_LIB / name).read_text(encoding='utf-8')
                self.assertEqual(re.findall(r'\.versions=\[\]\)\)\.push\(\{version:"([0-9.]+)"', text), ['3.51.0'])

    def test_the_suite_pins_every_library_file_itself(self):
        # MANIFEST.json is read by the check above; this pin is the suite's own, so a library file changed together with
        # its manifest entry still fails here until PDF_LIB_DIGEST is changed too (D368 round 3, SEC-2)
        self.assertEqual(library_digest(PDF_LIB), PDF_LIB_DIGEST)
        self.assertEqual(len([path for path in PDF_LIB.rglob('*') if path.is_file()]), 14, 'the 13 listed files and the manifest')

    def test_the_library_evaluates_no_code_from_strings(self):
        for name in PDF_LIB_SCRIPTS:
            with self.subTest(name):
                text = (PDF_LIB / name).read_text(encoding='utf-8')
                # core-js's global lookup, once in each legacy file and nowhere else (see COREJS_GLOBAL_LOOKUP)
                self.assertEqual(text.count(COREJS_GLOBAL_LOOKUP), 1 if name.startswith('legacy/') else 0)
                rest = text.replace(COREJS_GLOBAL_LOOKUP, '')
                self.assertEqual([match.group(0) for match in CODE_FROM_STRINGS.finditer(rest)], [])
                self.assertNotIn('sourceMappingURL', text)
        # the allowance is that occurrence alone: the same text with one more call built from a string fails
        planted = (PDF_LIB / PDF_LIB_SCRIPTS[0]).read_text(encoding='utf-8').replace(
            COREJS_GLOBAL_LOOKUP, COREJS_GLOBAL_LOOKUP + ';Function("return 1")()', 1).replace(COREJS_GLOBAL_LOOKUP, '')
        self.assertEqual([match.group(0) for match in CODE_FROM_STRINGS.finditer(planted)], ['Function('])
        for unsafe in ('eval("1")', '(0,eval)("1")', 'globalThis.eval("1")', 'window["eval"]("1")', 'new Function("a")',
                       'Function("return 1")()', 'self.Function("return 1")()', "self['Function']('return 1')()",
                       '(0,Function)("return 1")()', 'Reflect.construct(Function,["return 1"])', 'Function.call(null,"return 1")',
                       'x.constructor("return this")', 'setTimeout("f()")', 'window.setTimeout("f()")', 'setInterval(`f()`)'):
            with self.subTest(unsafe):
                self.assertIsNotNone(CODE_FROM_STRINGS.search(unsafe))
        # round 5 (R3CS-7): the seven forms the round-4 refutation found missed - a tagged template, an optional call, a
        # name in brackets as a string literal - and the same-class forms its checker found, minified as the library is
        missed = ('Function`return this`', 'Function?.("return 1")', 'new Function`a`', 'x["constructor"]("return this")()',
                  'window["setTimeout"]("f()")', 'setTimeout`f()`', 'setTimeout?.("f()")')
        for unsafe in (*missed, 'Function?.call(null,"return this")()', 't.constructor?.("return this")()', 't.constructor`return this`()',
                       'var g=globalThis.Function?.("return this")();', 'o=new Function`return 1`;', "x['Function']('return 1')()",
                       'g=t["constructor"]("return this")();', 'self["setTimeout"]("t()",0);', "self['setInterval']('t()',9);",
                       'setTimeout?.("t()",0);', 'setInterval`t()`;', 'x[ "constructor" ] ?.( "return this" )'):
            with self.subTest(unsafe):
                self.assertIsNotNone(CODE_FROM_STRINGS.search(unsafe))
        # each planted in the worker's own text fails the assertion above
        worker = (PDF_LIB / PDF_LIB_SCRIPTS[1]).read_text(encoding='utf-8').replace(COREJS_GLOBAL_LOOKUP, '')
        for unsafe in missed:
            with self.subTest(planted=unsafe):
                self.assertNotEqual([match.group(0) for match in CODE_FROM_STRINGS.finditer(f'{worker};{unsafe}')], [])
        # what the comment names as unseen stays unseen: a value held under another name and called by it
        for unseen in ('var F=Function;F("return this")()', '[Function][0]("return this")()', '({f:Function}).f("return this")()',
                       'setTimeout(code)', 'x[name]("return this")'):
            with self.subTest(unseen=unseen):
                self.assertIsNone(CODE_FROM_STRINGS.search(unseen))
        # and what the library's own text holds that builds no code is not read as it
        for safe in ('Function.prototype.toString', 'r=e(Function.toString)', '"Function"===e(t)', 'getRaw("Function")',
                     'parseShadingFunction(e)', 'setTimeout(()=>{t()},0)', 'setTimeout(t.resolve,0)', 'new e.prototype.constructor(t)',
                     'isEvalSupported:!1'):
            with self.subTest(safe):
                self.assertIsNone(CODE_FROM_STRINGS.search(safe))

    def test_the_shell_policy_lets_the_library_run_with_no_eval_and_no_webassembly(self):
        csp = dict(part.strip().split(' ', 1) for part in views.INDEX_CSP.split(';'))
        self.assertEqual(csp['script-src'], "'self'", 'the module and its same-origin module worker (worker-src falls back to it)')
        self.assertEqual(csp['connect-src'], "'self'", 'the PDF from the view address')
        self.assertNotIn('worker-src', csp)
        self.assertNotIn('child-src', csp)
        self.assertNotIn('eval', views.INDEX_CSP, "neither 'unsafe-eval' nor 'wasm-unsafe-eval'")
        self.assertEqual(csp['frame-src'], "'self'", "the browser's own viewer, where the library cannot run")

    def test_collectstatic_with_the_manifest_storage_serves_the_library_as_javascript(self):
        # module scripts and module workers are refused when served as another type under nosniff
        with tempfile.TemporaryDirectory() as root, override_settings(STATIC_ROOT=Path(root) / 'static'):
            call_command('collectstatic', interactive=False, verbosity=0)
            html = render_to_string('studio/index.html', {'release': 'test-release'}, request=RequestFactory().get('/'))
            body = re.search(r'<body ([^>]*)>', html).group(1)
            named = dict(re.findall(r'data-pdf-(module|worker)="([^"]*)"', body))
            self.assertEqual(named, {'module': staticfiles_storage.url(f'{PDF_LIB_NAME}/legacy/build/pdf.min.mjs'),
                                     'worker': staticfiles_storage.url(f'{PDF_LIB_NAME}/legacy/build/pdf.worker.min.mjs')})
            for kind, address in named.items():
                with self.subTest(kind):
                    self.assertRegex(address, rf'^/static/{re.escape(PDF_LIB_NAME)}/legacy/build/pdf(\.worker)?\.min\.[0-9a-f]{{12}}\.mjs$')
            # what the worker asks for by name, two folders up from it (the page derives wasmUrl and standardFontDataUrl as
            # ../../wasm/ and ../../standard_fonts/ of the worker): the image decoders without WebAssembly and the fonts
            fallback = f'/static/{PDF_LIB_NAME}/wasm/openjpeg_nowasm_fallback.js'
            font = f'/static/{PDF_LIB_NAME}/standard_fonts/FoxitDingbats.pfb'
            self.assertEqual((urljoin(named['worker'], '../../wasm/openjpeg_nowasm_fallback.js'),
                              urljoin(named['worker'], '../../standard_fonts/FoxitDingbats.pfb')), (fallback, font))
            for address, kind in ((named['module'], 'text/javascript'), (named['worker'], 'text/javascript'),
                                  (fallback, 'text/javascript'), (font, '')):
                with self.subTest(address):
                    response = self.client.get(address)
                    self.assertEqual(response.status_code, 200)
                    if kind:
                        self.assertEqual(response['Content-Type'].split(';')[0], kind)
                    self.assertEqual(response['X-Content-Type-Options'], 'nosniff')
                    data = b''.join(response.streaming_content) if response.streaming else response.content
                    source = PDF_LIB / address.split(f'{PDF_LIB_NAME}/', 1)[1]
                    if source.exists():
                        self.assertEqual(data, source.read_bytes())
                    else:  # a hashed name: the same bytes as the file it names
                        original = re.sub(r'\.[0-9a-f]{12}(\.mjs)$', r'\1', address.split(f'{PDF_LIB_NAME}/', 1)[1])
                        self.assertEqual(data, (PDF_LIB / original).read_bytes())


class StaticHeaderTests(SimpleTestCase):
    """Every static file - the PDF library's module worker above all, which takes its policy from its own script's
    response and parses the uploaded document - carries the site's security headers, its policy with base-uri 'none'
    (studio.access.SecurityHeadersMiddleware.STATIC_CSP, which wraps WhiteNoise), and keeps WhiteNoise's caching; pages and
    data keep theirs; and the dev preview serves the library with exactly the site's headers (D368 round 3, SEC-1).
    Through the full middleware stack, after collectstatic with the manifest storage the image builds with."""

    REQUIRED = {'default-src': "'self'", 'script-src': "'self'", 'connect-src': "'self'", 'object-src': "'none'",
                'base-uri': "'none'"}
    # what a response's transport adds and its validators (the file's time): not the headers held equal
    VOLATILE = {'date', 'etag', 'last-modified', 'connection', 'keep-alive', 'transfer-encoding'}

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._root = tempfile.TemporaryDirectory()
        cls._static = override_settings(STATIC_ROOT=Path(cls._root.name) / 'static')
        cls._static.enable()
        call_command('collectstatic', interactive=False, verbosity=0)

    @classmethod
    def tearDownClass(cls):
        cls._static.disable()
        cls._root.cleanup()
        super().tearDownClass()

    def policy(self, response):
        return dict(part.strip().split(' ', 1) for part in response['Content-Security-Policy'].split(';'))

    def test_the_site_headers_wrap_whitenoise(self):
        order = settings.MIDDLEWARE
        self.assertLess(order.index('studio.access.SecurityHeadersMiddleware'), order.index('whitenoise.middleware.WhiteNoiseMiddleware'))
        self.assertEqual(SecurityHeadersMiddleware.STATIC_CSP,
                         SecurityHeadersMiddleware.CSP.replace("base-uri 'self'", "base-uri 'none'"))

    def test_static_files_carry_the_site_policy_and_keep_their_caching(self):
        hashed = {name: staticfiles_storage.url(name) for name in (
            f'{PDF_LIB_NAME}/legacy/build/pdf.worker.min.mjs', f'{PDF_LIB_NAME}/legacy/build/pdf.min.mjs', 'studio/app.js',
            'studio/styles.css', 'studio/favicon.svg')}
        unhashed = [f'/static/{PDF_LIB_NAME}/legacy/build/pdf.worker.min.mjs', f'/static/{PDF_LIB_NAME}/wasm/jbig2_nowasm_fallback.js',
                    f'/static/{PDF_LIB_NAME}/standard_fonts/FoxitDingbats.pfb']
        for address in [*hashed.values(), *unhashed]:
            with self.subTest(address):
                response = self.client.get(address)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response['Content-Security-Policy'], SecurityHeadersMiddleware.STATIC_CSP)
                policy = self.policy(response)
                for directive, value in self.REQUIRED.items():
                    self.assertEqual(policy[directive], value, directive)
                self.assertNotIn('eval', response['Content-Security-Policy'])
                caching = response['Cache-Control']
                self.assertNotIn('no-store', caching)
                self.assertEqual(caching, 'max-age=315360000, public, immutable' if address in hashed.values() else 'max-age=60, public')
                self.assertEqual((response['X-Content-Type-Options'], response['X-Robots-Tag'], response['Cross-Origin-Opener-Policy']),
                                 ('nosniff', 'noindex, nofollow', 'same-origin'))
                self.assertNotIn('X-Frame-Options', response)
        worker = self.client.get(hashed[f'{PDF_LIB_NAME}/legacy/build/pdf.worker.min.mjs'], HTTP_ACCEPT_ENCODING='gzip')
        self.assertEqual((worker['Content-Encoding'], worker['Content-Security-Policy']), ('gzip', SecurityHeadersMiddleware.STATIC_CSP))
        # a /static/ address with no file is Django's 404: the static policy, and nothing cached by force
        with self.assertLogs('django.request', 'WARNING'):
            missing = self.client.get('/static/studio/no-such-file.js')
        self.assertEqual((missing.status_code, missing['Content-Security-Policy']), (404, SecurityHeadersMiddleware.STATIC_CSP))

    def test_the_librarys_retry_addresses_are_served_alike(self):
        # the viewer loads the library again at ?attempt=N after a failure or its 20 s limit (D368 round 3, L1): the same
        # bytes as the file, its type, its immutable caching and the static policy, for the module and its worker alike
        def body(response):
            return b''.join(response.streaming_content) if response.streaming else response.content
        for name in (f'{PDF_LIB_NAME}/legacy/build/pdf.min.mjs', f'{PDF_LIB_NAME}/legacy/build/pdf.worker.min.mjs'):
            address = staticfiles_storage.url(name)
            with self.subTest(name):
                first = self.client.get(address)
                retry = self.client.get(f'{address}?attempt=2')
                self.assertEqual((first.status_code, retry.status_code), (200, 200))
                served, again = body(first), body(retry)  # a streamed body is read once
                self.assertEqual(served, (PDF_LIB / name.split(f'{PDF_LIB_NAME}/', 1)[1]).read_bytes())
                self.assertEqual(again, served)
                for header in ('Content-Type', 'Cache-Control', 'Content-Security-Policy', 'X-Content-Type-Options'):
                    self.assertEqual(retry[header], first[header], header)
                self.assertEqual((retry['Content-Security-Policy'], retry['Cache-Control']),
                                 (SecurityHeadersMiddleware.STATIC_CSP, 'max-age=315360000, public, immutable'))

    def test_pages_and_data_keep_their_own_headers(self):
        for address, status in (('/login/', 200), ('/api/session', 401)):
            with self.subTest(address):
                if status == 200:
                    response = self.client.get(address)
                else:
                    with self.assertLogs('django.request', 'WARNING'):
                        response = self.client.get(address)
                self.assertEqual(response.status_code, status)
                self.assertEqual(response['Content-Security-Policy'], SecurityHeadersMiddleware.CSP)
                self.assertEqual((response['Cache-Control'], response['X-Frame-Options']), ('no-store', 'DENY'))

    def test_the_dev_preview_serves_the_library_with_the_sites_headers(self):
        node = shutil.which('node')
        if node is None:
            self.skipTest('node is not installed; the dev preview needs it')
        # CPT_STUDIO_PREVIEW_PORT keeps a run to the port it was given; else one the system gives
        port = int(os.environ.get('CPT_STUDIO_PREVIEW_PORT') or 0)
        if not port:
            with socket.socket() as probe:
                probe.bind(('127.0.0.1', 0))
                port = probe.getsockname()[1]
        server = subprocess.Popen([node, str(ROOT / 'ops' / 'dev_preview_server.cjs'), f'--port={port}'],
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            self.assertIn('CPT Studio dev preview', server.stdout.readline())
            # the preview renders the shell with its fixture session's specialty, as the site does (refutation N1-3-3)
            with urllib.request.urlopen(f'http://127.0.0.1:{port}/', timeout=30) as answer:
                shell = answer.read().decode('utf-8')
            self.assertIn('<select id="specialty" disabled><option>Gastroenterology</option></select>', shell)
            self.assertIn('data-specialty="Gastroenterology"', shell)
            # release 3.1 (R4-7): the preview prints the AMA's line as the site does, read from studio/ama.py
            self.assertIn(f'<p class="ama-line">{ama.AMA_LINE}</p></footer>', shell)
            listed = [item['path'] for item in json.loads((PDF_LIB / 'MANIFEST.json').read_text(encoding='utf-8'))['files']]
            for name in listed:
                with self.subTest(name):
                    address = f'/static/{PDF_LIB_NAME}/{name}'
                    site = self.client.get(address)
                    with urllib.request.urlopen(f'http://127.0.0.1:{port}{address}', timeout=30) as answer:
                        preview = {key.lower(): value for key, value in answer.getheaders()}
                        body = answer.read()
                    expected = {key.lower(): value for key, value in site.items()}
                    self.assertEqual({key: value for key, value in preview.items() if key not in self.VOLATILE},
                                     {key: value for key, value in expected.items() if key not in self.VOLATILE})
                    self.assertEqual(body, (PDF_LIB / name).read_bytes())
        finally:
            server.terminate()
            server.wait(timeout=10)
            server.stdout.close()
            server.stderr.close()


# --- release 4 (lane CU, PLAN 3.1): the new look's shell, its billing places, its pages, and the walk's hooks ----------

WALK = ROOT / 'ops' / 'walk.cjs'
UX = ROOT / 'CORE-UX-DESIGN.md'
# the four places lane CB's billing script fills (CONTRACT D): three the shell or the script draws, the view's own
BILLING_SLOTS = ('billingLine', 'overviewBilling', 'uploadPrice')
# what a browser or Playwright writes, never the page: a modal dialog's open (showModal) and Playwright's :visible
BROWSER_SET = {'open'}
# a browser's own state the walk tests on an element it already holds, never a hook the page draws: box.matches(':modal'),
# where the walk's reading of a line "only as seen" stops at a modal dialog (lane RL's round 2, RL-r2-0-2; met at release
# 4's join of lane RL, where the structural reader called it unreadable)
BROWSER_STATES = {':modal'}
# a hook drawn under a name given at run time: the registered billing view's place (app.js showView, its node test)
RUN_TIME_IDS = {'billing'}
# the elements a selector of section 8 may name (its other backticked words - payload keys, files - are not selectors)
HTML_TAGS = {'a', 'button', 'canvas', 'dialog', 'div', 'footer', 'form', 'iframe', 'input', 'label', 'li', 'main', 'mark',
             'ol', 'p', 'section', 'select', 'span', 'strong', 'textarea', 'ul', 'h1', 'h2', 'h3'}


def walk_selectors(source):
    """Every selector ops/walk.cjs hands the page: the string given to querySelector(All), locator, waitForSelector, $,
    $$, click, fill, check, closest, matches, setInputFiles, selectOption and isVisible (closest and matches: round 2's
    CU-r2-0-6, the text frame's mark hook among them), REVIEW_DIALOG's names put in, the row it builds (approve) read as a
    code row; a ${...} inside one is a value given at run time."""
    dialog = dict(re.findall(r"(\w+): '([^']+)'", re.search(r'const REVIEW_DIALOG = \{(.*?)\};', source, re.S).group(1)))
    found = re.findall(r"""(?:querySelector(?:All)?|locator|waitForSelector|\$\$?|\.click|\.fill|\.check|\.closest|\.matches|"""
                       r"""setInputFiles|selectOption|isVisible)\(\s*(['"`])((?:(?!\1)[^\\]|\\.)*?)\1""", source)
    out = set()
    for _, selector in found:
        selector = re.sub(r'\$\{REVIEW_DIALOG\.(\w+)\}', lambda m: dialog[m.group(1)], selector)
        selector = re.sub(r'^\$\{row\}\s*', 'li.code-row[data-line] ', selector)
        if selector not in BROWSER_STATES:
            out.add(selector)
    return out


def contract_selectors(text):
    """The selectors CORE-UX-DESIGN.md section 8 (the DOM contract) names in backticks - a word, then #id, .class or
    [attribute] parts - leaving out file names, payload keys, calls and the viewer's #page=N address."""
    section = text[text.index('## 8. DOM contract'):text.index('## 9. Install and verify')]
    shape = re.compile(r'^[a-z]*(?:[#.][\w-]+|\[[^\]]+\])+(?:\s*>?\s*[a-z]*(?:[#.][\w-]+|\[[^\]]+\])*)*$')
    tags = re.compile(r'(?:^|[\s>])([a-z][a-z0-9]*)(?=[#.\[])')
    items = {re.sub(r'\[([^\]]*)\]', lambda m: '[' + re.sub(r'\s+', '', m.group(1)) + ']', re.sub(r'\s+', ' ', item))
             for item in re.findall(r'`([^`]+)`', section)}  # a backticked selector the text wraps across two lines
    return {item for item in items if shape.match(item) and not item.startswith('#page=')
            and all(tag in HTML_TAGS for tag in tags.findall(item))}


def selector_parts(selector):
    """[(kind, name, values)] of a selector: its tags, ids, classes and attributes (values None for presence only,
    else the literal values a part names - section 8's "a|b|c" read as each; a value given at run time is presence
    only); Playwright's :visible left out, :not(...)'s own parts read too."""
    parts = []
    selector = re.sub(r'\$\{[^}]*\}', '<run-time>', selector)  # a value the walk gives at run time
    for compound in re.split(r'\s*>\s*|\s+|\s*,\s*', re.sub(r':visible|:not\(([^)]*)\)', r' \1', selector)):
        if not compound:
            continue
        tag = re.match(r'[a-z][a-z0-9]*', compound)
        if tag:
            parts.append(('tag', tag.group(0), None))
        # outside an attribute's value, as a class is - its bracket cut short too, where a run-time value's '>' split
        # it (release 4's join of lane RL: a[href="#doc/${id}"] names no element #doc)
        parts += [('id', name, None) for name in re.findall(r'#([\w-]+)', re.sub(r'\[[^\]]*\]?', '', compound))]
        parts += [('class', name, None) for name in re.findall(r'\.([\w-]+)', re.sub(r'\[[^\]]*\]', '', compound))]
        for name, value in re.findall(r'\[([\w-]+)(?:=([^\]]*))?\]', compound):
            value = value.strip('"\'')
            literal = value and '${' not in value and '<' not in value
            parts.append(('attr', name, value.split('|') if literal else None))
    return parts


def produced(corpus):
    """What the page's own files draw: {'tag', 'id', 'class', 'attr', 'string'} sets read from app.js's markup and its
    element-making calls and the templates' markup."""
    out = {key: set() for key in ('tag', 'id', 'class', 'attr', 'string')}
    out['tag'] |= set(re.findall(r'<([a-z][a-z0-9]*)[\s>/]', corpus)) | set(re.findall(r"createElement\('([a-z]+)'\)", corpus))
    out['id'] |= set(re.findall(r'\sid="([\w-]+)"', corpus)) | set(re.findall(r"\.id = '([\w-]+)'", corpus))
    for value in re.findall(r'class="([^"]*)"', corpus):
        out['class'] |= set(re.sub(r'\$\{[^}]*\}', ' ', value).split())
    out['class'] |= set(re.findall(r"className = '([\w-]+)'", corpus)) | set(re.findall(r"classList\.(?:add|toggle)\('([\w-]+)'", corpus))
    out['attr'] |= set(re.findall(r'\s([a-z][\w-]*)="', corpus)) | set(re.findall(r"\s(data-[\w-]+)(?=[\s>/'\"`])", corpus))
    out['attr'] |= set(re.findall(r'\s(hidden|disabled|download|selected|checked|novalidate|required|defer)(?=[\s>/])', corpus))
    out['attr'] |= set(re.findall(r"(?:setAttribute|toggleAttribute)\('([\w-]+)'", corpus))
    out['attr'] |= {'data-' + re.sub(r'[A-Z]', lambda m: '-' + m.group(0).lower(), name)
                    for name in re.findall(r'dataset\.(\w+) = ', corpus)}
    for match in re.finditer(r"""'([^'\\\n]{1,40})'|"([^"\\\n]{1,40})"|`([^`$\\\n]{1,40})`""", corpus):
        out['string'].add(next(group for group in match.groups() if group is not None))
    return out


def missing_hooks(selectors, corpus):
    """The parts of `selectors` the page's files do not draw, as "selector: part" - a list (a, b) asks for any one of
    its selectors, so it misses only when each does, and is reported by its first."""
    made = produced(corpus)
    missing = []
    for selector in sorted(selectors):
        listed = re.sub(r'\$\{[^}]*\}', '<run-time>', selector).split(',')  # a run-time value may hold a comma
        alternatives = [own_missing(made, corpus, part.strip()) for part in listed]
        if all(alternatives):
            missing += [f'{selector}: {item}' for item in alternatives[0]]
    return missing


def own_missing(made, corpus, selector):
    """The parts of one selector (no list) the page's files do not draw."""
    missing = []
    for kind, name, values in selector_parts(selector):
        if (kind == 'attr' and name in BROWSER_SET) or (kind == 'id' and name in RUN_TIME_IDS):
            continue
        ok = name in made[kind]
        if ok and kind == 'attr' and values:
            ok = all(f'{name}="{value}"' in corpus or value in made['string']
                     # a run-time view's address, the registry's menu entry (app.js registerView: link.href = `#${name}`)
                     or (name == 'href' and value[1:] in RUN_TIME_IDS and value.startswith('#')) for value in values)
        if not ok:
            missing.append(f'{kind} {name}{"=" + "|".join(values) if values else ""}')
    return missing


# Round 1's CU-r1-0-2: the part reader above sees every tag, id, class and attribute somewhere in the files, never on one
# element or through a combinator, so a structural break passed it. tests/frontend/hooks_drawn.cjs matches each
# selector structurally against the pages app.js and the templates draw. What it finds on no page is exactly this set:
# nodes made at run time - the pdf.js viewer's (its pages, text layer, marks, overprint copies and canvas, and the
# framed mode its dataset sets, and its marks as the walk reads them through closest()), a modal dialog's [open]
# (showModal), and three made by DOM calls (filterRows' #searchEmpty, showQuote's .selected, and paintFrame's
# mark[data-quote-mark], drawn in the text frame's own document; round 2's CU-r2-0-6). Release 4's join of lane RL adds
# the two hooks of lane RL's walk the billing script brings at run time (lane CU's NEEDS, round 1, item 3): the Billing
# menu entry the registry draws when billing.js registers its view (registerView: link.href = `#${name}`), and the
# ledger row's document link billing.js's ledgerRow draws inside that view's place (CONTRACT D; lane RL's NEEDS 16).
# Release 5.1 adds the box the viewer paints over a quote's place on a scan (placeBox's .pdf-place), as the walk reads it.
# A hook newly drawn nowhere, or one of these drawn after all, changes the set and fails.
RUN_TIME_SELECTORS = {
    '#documentViewer .pdf-page[data-page="${number}"]', '#documentViewer .pdf-page[data-page="${wanted}"]',
    '#documentViewer .pdf-page[data-page="${wanted}"] .pdf-text', '#documentViewer[data-mode="frame"] iframe', '.pdf-page',
    '.pdf-page[data-page]', '.pdf-text', '.pdf-text .pdf-mark, .pdf-text mark', 'mark.pdf-mark[data-occurrence]',
    'span[data-overprint="1"]', 'canvas', '[data-mode=frame]', '.pdf-mark, mark',
    '.pdf-place', '.pdf-text .pdf-mark, .pdf-text mark, .pdf-place',
    '#exportDialog[open]', '#reviewDialog[open]', '#uploadDialog[open]', 'dialog[open]',
    '#searchEmpty', '.selected', 'mark[data-quote-mark]',
    'a[href="#billing"]', '#main #billing a[href="#doc/${id}"]',
}


def drawn_hooks(test, selectors, app=None, templates=None):
    """tests/frontend/hooks_drawn.cjs over `selectors` (and a copy of app.js and of the templates, for a control):
    {'pages', 'elements', 'missing', 'unreadable'}."""
    node = shutil.which('node')
    if node is None:
        test.skipTest('node is not installed; the structural hook reader needs it')
    command = [node, str(ROOT / 'tests' / 'frontend' / 'hooks_drawn.cjs')]
    command += ['--app', str(app)] if app else []
    command += ['--templates', str(templates)] if templates else []
    result = subprocess.run(command, input=json.dumps({'selectors': sorted(selectors)}), cwd=ROOT, capture_output=True,
                            text=True, timeout=120, check=False)
    test.assertEqual(result.returncode, 0, result.stderr[-3000:])
    return json.loads(result.stdout)


# The page's one global scope, measured (CU-r2-0-5): app.js, then the billing script, run as two classic scripts in one
# context. It prints how many var and function bindings the page made, the second script's refusal if any (a name
# declared again is a SyntaxError before it runs; any error stops it), and the page's bindings whose value it replaced.
ONE_SCOPE = r"""
const vm = require('node:vm');
const fs = require('node:fs');
const [app, billing] = process.argv.slice(-2);
const page = vm.createContext({});
vm.runInContext(fs.readFileSync(app, 'utf8'), page, { filename: 'app.js' });
const before = Object.getOwnPropertyNames(page).map(name => [name, page[name]]);
let refused = null;
try {
  vm.runInContext(fs.readFileSync(billing, 'utf8'), page, { filename: 'billing.js' });
} catch (error) {
  refused = error?.name === 'SyntaxError' ? error.message : `${error?.name}: ${error?.message}`;
}
const replaced = before.filter(([name, value]) => !Object.is(page[name], value)).map(([name]) => name);
console.log(JSON.stringify({ names: before.length, refused, replaced }));
"""


@override_settings(STORAGES=PLAIN_STATIC)
class ReleaseFourShellTests(SimpleTestCase):
    def render_index(self):
        return render_to_string('studio/index.html', {'specialty': 'Gastroenterology'}, request=RequestFactory().get('/'))

    def page_files(self):
        return '\n'.join((path.read_text(encoding='utf-8')) for path in (STATIC / 'app.js', TEMPLATES / 'index.html',
                                                                         TEMPLATES / 'login.html'))

    def test_every_hook_the_walk_and_the_dom_contract_name_is_still_drawn(self):
        walk = walk_selectors(WALK.read_text(encoding='utf-8'))
        contract = contract_selectors(UX.read_text(encoding='utf-8'))
        self.assertGreaterEqual(len(walk), 90)  # what was read (98 with closest(), CU-r2-0-6), so an empty read cannot pass
        self.assertTrue({'mark[data-quote-mark]', '.pdf-mark, mark'} <= walk, 'the selectors the walk hands closest()')
        self.assertGreaterEqual(len(contract), 60)
        self.assertTrue({'ol#codesList > li.code-row', '#uploadDialog[open]', 'footer.app-footer p.ama-line',
                         'form.login-form button[type="submit"]', '[data-action="send-changes"][data-place="date"]'} <= walk)
        self.assertTrue({'#billingLine', '#overviewBilling', '#uploadPrice', 'section.progress-panel[data-phase]'} <= contract)
        self.assertEqual(missing_hooks(walk | contract, self.page_files()), [])
        # and structurally (CU-r1-0-2): each selector on the pages drawn, its parts on one element, each step kept
        drawn = drawn_hooks(self, walk | contract)
        self.assertEqual(drawn['unreadable'], [])
        self.assertGreater(drawn['pages'], 30)  # the shell with each view, the sign-in page, every fixture's review
        self.assertEqual(set(drawn['missing']), RUN_TIME_SELECTORS)

    def test_the_structural_reader_sees_a_hook_drawn_in_the_wrong_shape(self):
        # the control (CU-r1-0-2): three breaks the part reader passes - every tag, id, class and attribute still drawn
        # somewhere - each reported by the structural reader as the walk would meet it: the codes list drawn as a div
        # (walk.cjs 'ol#codesList > li.code-row'), the review heading's items as divs ('.review-meta > span', "Coding
        # review N"), and the sign-in button moved out of its form ('form.login-form button[type="submit"]')
        walk = walk_selectors(WALK.read_text(encoding='utf-8'))
        contract = contract_selectors(UX.read_text(encoding='utf-8'))
        sources = {'app.js': STATIC / 'app.js', 'index.html': TEMPLATES / 'index.html', 'login.html': TEMPLATES / 'login.html'}
        script = sources['app.js'].read_text(encoding='utf-8')
        codes = next(line for line in script.splitlines(True) if '<ol id="codesList"' in line)
        meta = next(line for line in script.splitlines(True) if 'return [`<span>${stateBadge(doc?.state, doc?.state_label)}</span>`' in line)
        breaks = [
            ('app.js', codes, codes.replace('<ol id="codesList"', '<div id="codesList"').replace("join('')}</ol>`", "join('')}</div>`"),
             {'ol#codesList', 'ol#codesList > li.code-row', 'ol#codesList > li.code-row[data-line][data-code][data-status]'}),
            ('app.js', meta, meta.replace('<span>', '<div>').replace('</span>', '</div>'), {'.review-meta > span'}),
            ('login.html', '      <button class="button primary" type="submit">Sign in</button>\n    </form>\n',
             '    </form>\n      <button class="button primary" type="submit">Sign in</button>\n', {'form.login-form button[type="submit"]'}),
        ]
        for name, old, new, expected in breaks:
            with self.subTest(expected=sorted(expected)), tempfile.TemporaryDirectory() as scratch:
                texts = {file: path.read_text(encoding='utf-8') for file, path in sources.items()}
                self.assertEqual(texts[name].count(old), 1)
                self.assertNotEqual(old, new)
                texts[name] = texts[name].replace(old, new)
                for file, text in texts.items():
                    (Path(scratch) / file).write_text(text, encoding='utf-8')
                self.assertIn(new, (Path(scratch) / name).read_text(encoding='utf-8'), 'the break is applied')
                self.assertEqual(missing_hooks(walk | contract, '\n'.join(texts.values())), [], 'the part reader passes it')
                found = drawn_hooks(self, walk | contract, app=Path(scratch) / 'app.js', templates=scratch)
                self.assertEqual(set(found['missing']) - RUN_TIME_SELECTORS, expected)

    def test_the_hook_reader_sees_a_hook_the_page_does_not_draw(self):
        # the control: hooks no file draws are each reported, a value of a known attribute included
        files = self.page_files()
        planted = {'#noSuchHook', 'li.no-such-class', '[data-no-such-hook]', '[data-action="no-such-action"]', 'blink',
                   'a[href="#noSuchView"]', '#noSuchPlace a[href="#doc/${id}"]'}
        self.assertEqual(len(missing_hooks(planted, files)), 7)
        # release 4's join of lane RL: the registered view's own address is drawn, an id inside a value is no id
        self.assertEqual(missing_hooks({'a[href="#billing"]', '#main #billing a[href="#doc/${id}"]'}, files), [])
        self.assertEqual(missing_hooks({'#codesList', 'button[data-decision]'}, files), [])
        self.assertEqual(selector_parts('.progress-step[data-step=reading|checking|finished][data-state]'),
                         [('class', 'progress-step', None), ('attr', 'data-step', ['reading', 'checking', 'finished']),
                          ('attr', 'data-state', None)])

    def test_the_shell_loads_the_billing_script_after_the_page_and_draws_its_places_empty(self):
        html = self.render_index()
        for first, then in (('/static/studio/styles.css', '/static/studio/billing.css'),
                            ('/static/studio/app.js', '/static/studio/billing.js')):
            with self.subTest(then):
                self.assertLess(html.index(first), html.index(then))
        self.assertRegex(html, r'<script defer src="/static/studio/billing\.js"></script>')
        for slot in ('billingLine', 'uploadPrice'):
            with self.subTest(slot=slot):
                self.assertRegex(html, rf'<div class="[\w-]+" id="{slot}"></div>', 'drawn empty, for the billing script')
        self.assertIn('id="overviewBilling"></div>', (STATIC / 'app.js').read_text(encoding='utf-8'), 'the Overview draws its own')
        # the Billing menu entry is the billing script's to register: none in the shell while billing is off
        self.assertNotIn('href="#billing"', html)
        self.assertIn('id="mainNav"', html)

    def test_the_shell_wears_the_quillmd_mark_from_the_front_pages_own_outlines(self):
        front = (ROOT.parent / 'front' / 'quillmd' / 'site' / 'index.html')
        if not front.exists():
            self.skipTest('the front page is not in this checkout')
        logo = re.search(r'<svg class="logo-defs".*?</svg>', front.read_text(encoding='utf-8'), re.S).group(0)
        for name in ('index.html', 'login.html', 'account_security.html'):
            with self.subTest(name):
                source = (TEMPLATES / name).read_text(encoding='utf-8')
                self.assertEqual(re.sub(r'\n\s*', '\n', re.search(r'<svg class="logo-defs".*?</svg>', source, re.S).group(0)),
                                 re.sub(r'\n\s*', '\n', logo))
                self.assertIn('aria-label="QuillMD CPT Studio, home"', source)

    def test_the_sign_in_page_keeps_its_form_and_prints_the_ama_line(self):
        html = render_to_string('studio/login.html', {'error': '', 'next': '/'}, request=RequestFactory().get('/login/'))
        self.assertEqual(re.findall(r'<p class="ama-line">(.*?)</p>', html), [ama.AMA_LINE])
        self.assertEqual(len(re.findall(r'<form class="login-form" method="post" action="">', html)), 1)
        self.assertIn("Forgot your password? CPT Studio staff reset it at your practice's request.", html)
        self.assertEqual(UNMARKED_CPT.findall(html), [])
        self.assertIn('Review CPT® and ICD-10-CM proposals beside the original documentation.', html)
        with mock.patch.object(ama, 'AMA_LINE', 'A changed line.'):
            self.assertIn('<p class="ama-line">A changed line.</p>', render_to_string('studio/login.html', {'next': '/'},
                                                                                      request=RequestFactory().get('/login/')))

    def test_the_account_page_keeps_its_forms_and_its_sentences(self):
        html = render_to_string('studio/account_security.html', {'required': True, 'can_change': True, 'min_length': 15,
                                                                  'idle_minutes': 15, 'home': '/', 'session': 's1'},
                                request=RequestFactory().get('/account/'))
        for kept in ('id="passwordForm"', 'id="everywhereForm"', 'action="/logout/everywhere"', 'name="new_password_again"',
                     'Choose your own password.', 'stops working 72 hours after it was set', 'data-session="s1"'):
            with self.subTest(kept):
                self.assertIn(kept, html)
        audit = _audit(html)
        self.assertEqual((audit.inline_script, audit.handlers, audit.external), (False, [], []))
        self.assertEqual(audit.script_sources, ['/static/studio/session_news.js'])
        # round 1's CU-r1-1-8: the forced change offers nothing else to open - no link at all, the brand included
        # (the page says nothing else opens until the change is made); a change nobody required keeps the brand and
        # Back, both to the host's home (the lead's R4-8)
        self.assertEqual(re.findall(r'<a\b[^>]*>', html), [])
        self.assertIn('<div class="brand" role="img" aria-label="QuillMD CPT Studio">', html)
        unforced = render_to_string('studio/account_security.html', {'required': False, 'can_change': True, 'min_length': 15,
                                                                      'idle_minutes': 15, 'home': '/', 'session': 's1'},
                                    request=RequestFactory().get('/account/'))
        self.assertEqual(re.findall(r'<a\b[^>]*>', unforced),
                         ['<a class="brand" href="/" aria-label="QuillMD CPT Studio, home">', '<a class="meta-link" href="/">'])

    def test_the_404_page_is_restyled_and_never_names_the_address(self):
        source = (TEMPLATES / 'error_404.html').read_text(encoding='utf-8')
        self.assertNotIn('R4 stub', source, 'the stub marker is deleted as the page is restyled (CONTRACT S0-6)')
        self.assertNotIn('{%', source, 'a page that renders anywhere: no tag, so no static manifest is needed')
        self.assertNotIn('{{', source)
        response = self.client.get('/no-such-page/with-a-name-in-it')
        self.assertEqual(response.status_code, 404)
        body = response.content.decode('utf-8')
        self.assertIn('<h1>Page not found</h1>', body)
        self.assertNotIn('no-such-page', body)
        self.assertNotIn('with-a-name-in-it', body)
        audit = _audit(body)
        self.assertEqual((audit.inline_script, audit.handlers, audit.external, audit.script_sources), (False, [], [], []))
        self.assertEqual(FORBIDDEN.findall(body), [])

    def test_the_footer_and_the_dialogs_name_the_cpt_code_set_with_its_mark(self):
        html = self.render_index()
        self.assertEqual(UNMARKED_CPT.findall(html), [])
        self.assertIn('Download the record bundle', html)
        self.assertIn('id="documentTitle" maxlength="160"', html)
        for path in (TEMPLATES / 'account_security.html', TEMPLATES / 'error_404.html'):
            with self.subTest(path.name):
                self.assertEqual(UNMARKED_CPT.findall(path.read_text(encoding='utf-8')), [])

    def test_the_billing_script_declares_none_of_the_pages_top_level_names(self):
        # app.js and billing.js are classic scripts sharing one global scope (CONTRACT D): a top-level const, let or class
        # of one declared again by the other is a SyntaxError and that script never runs; a function declared again
        # replaces the page's own. Round 1's CU-r1-0-4 verdict found lane CB's file declaring SLOTS, UUID and six more
        # beside app.js, so the Billing view never appeared: the page's names stay its own (NEEDS.md). Round 2's CU-r2-0-5:
        # decided by running the two scripts in one context, not by reading declarations at column 0 - a destructuring, a
        # second declarator or an indented line at the top level declares its names all the same
        clean = {'names': self.one_scope('')['names'], 'refused': None, 'replaced': []}
        self.assertGreater(clean['names'], 300)  # the page's own functions were read, so a page that never ran cannot pass
        for source, name in (('const { api, slot } = window.CPTStudio;\n', 'api'), ('  const SLOTS = {};\n', 'SLOTS'),
                             ('let billingShown = false, UUID = null;\n', 'UUID'), ('var billingShown, SLOTS;\n', 'SLOTS')):
            with self.subTest(source):
                self.assertEqual(self.one_scope(source)['refused'], f"Identifier '{name}' has already been declared")
        self.assertEqual(self.one_scope('async function setBusy() {}\n')['replaced'], ['setBusy'])
        self.assertEqual(self.one_scope("'use strict';\n{\n  const SLOTS = {};\n  function setBusy() {}\n}\n"), clean,
                         'the control: a block of its own declares nothing in the page\'s scope')
        self.assertEqual(self.one_scope((STATIC / 'billing.js').read_text(encoding='utf-8')), clean)

    def one_scope(self, billing):
        # node runs app.js, then `billing`, as two classic scripts in one context (ONE_SCOPE)
        node = shutil.which('node')
        if node is None:
            self.skipTest('node is not installed; the page\'s one global scope is measured with it')
        with tempfile.TemporaryDirectory() as scratch:
            path = Path(scratch) / 'billing.js'
            path.write_text(billing, encoding='utf-8')
            result = subprocess.run([node, '-e', ONE_SCOPE, str(STATIC / 'app.js'), str(path)], capture_output=True,
                                    text=True, timeout=60, check=False)
        self.assertEqual(result.returncode, 0, result.stderr[-2000:])
        return json.loads(result.stdout)

    def test_the_theme_is_a_cookie_never_web_storage(self):
        script = (STATIC / 'app.js').read_text(encoding='utf-8')
        # the plan's R4-4: a cookie the server reads; the page's one use of Web Storage stays release 1's session channel
        self.assertIn("const THEME_COOKIE = 'cpt_theme';", script)
        theme = script[script.index('function effectiveTheme()'):script.index('function downloadBundle(')]
        self.assertNotRegex(theme, r'localStorage|sessionStorage|indexedDB')
        self.assertEqual(re.findall(r'(?:local|session)Storage\.\w+', script), ['localStorage.setItem'])


# --- release 4 (lane CU's round 1 repair): what the stylesheet's rules must keep, read from the rules themselves -------

def css_rules(css):
    """[(at_rule, selector, {property: value})] of a stylesheet in this file's shape: rules, and blocks of one at-rule
    level (@media, @keyframes) holding rules; at_rule is the block's prelude ('' outside one); a statement at-rule
    (@charset) holds no rule. Anything else read fails, so a rule the reader cannot see never passes as absent."""
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    token = re.compile(r'\s*(?:@[\w-]+[^{};]*;|(@[\w-]+[^{};]*)\{|(\})|([^{}@;]+)\{([^{}]*)\})')
    rules, block, pos = [], '', 0
    while css[pos:].strip():
        match = token.match(css, pos)
        if not match:
            raise AssertionError(f'the stylesheet is not read at {pos}: {css[pos:pos + 60]!r}')
        if match.group(1):
            block = re.sub(r'\s+', ' ', match.group(1)).strip()
        elif match.group(2):
            block = ''
        elif match.group(3):
            declarations = {}
            for item in match.group(4).split(';'):
                if ':' in item:
                    name, value = item.split(':', 1)
                    declarations[name.strip()] = value.strip()
            rules.append((block, re.sub(r'\s+', ' ', match.group(3)).strip(), declarations))
        pos = match.end()
    return rules


def css_tokens(css):
    """{theme: {token: value}} of the pinned prefix: 'light' (:root), and 'dark' twice - the device's
    (prefers-color-scheme) and the switch's (:root[data-theme="dark"]) - each over the light values it does not set."""
    rules = css_rules(css[:APPROVED_CSS_LENGTH])
    light = next(dict(found) for block, selector, found in rules if (block, selector) == ('', ':root'))
    device = next(found for block, selector, found in rules if 'prefers-color-scheme:dark' in block.replace(' ', ''))
    switch = next(found for block, selector, found in rules if selector == ':root[data-theme="dark"]')
    return {'light': light, 'device dark': {**light, **device}, 'switch dark': {**light, **switch}}


def contrast(foreground, background, opacity=1.0):
    """WCAG 2's contrast ratio of `foreground` (#rgb or #rrggbb) drawn at `opacity` over `background`, blended per
    channel in sRGB as a browser composites it."""
    def channels(value):
        value = value.lstrip('#')
        value = ''.join(part * 2 for part in value) if len(value) == 3 else value
        return [int(value[index:index + 2], 16) for index in (0, 2, 4)]

    def luminance(rgb):
        linear = [(c / 255) / 12.92 if c / 255 <= 0.04045 else (((c / 255) + 0.055) / 1.055) ** 2.4 for c in rgb]
        return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]
    back = channels(background)
    blended = [round(f * opacity + b * (1 - opacity)) for f, b in zip(channels(foreground), back)]
    high, low = sorted((luminance(blended), luminance(back)), reverse=True)
    return (high + 0.05) / (low + 0.05)


# the phone drawer's buttons, each with the classes index.html draws it with (found repairing CU-r3-1-0)
DRAWER_BUTTONS = (('menuButton', ('icon-button', 'mobile-menu')), ('closeNavigation', ('icon-button', 'drawer-close')))


class ReleaseFourStylesheetTests(SimpleTestCase):
    def setUp(self):
        self.css = (STATIC / 'styles.css').read_text(encoding='utf-8')
        self.rules = css_rules(self.css)

    def test_the_rule_reader_reads_every_rule_and_its_blocks(self):
        # the control: the reader sees the file's own rules, inside and outside an at-rule, and refuses what it cannot read
        self.assertGreater(len(self.rules), 300)
        self.assertIn(('', '.viewer-frame', {'display': 'block', 'width': '100%', 'height': 'min(72vh,820px)',
                                             'min-height': '380px', 'border': '0', 'background': 'var(--sheet)'}), self.rules)
        self.assertIn(('@media(max-width:860px)', '.mobile-menu', {'display': 'inline-flex'}), self.rules)
        self.assertEqual(css_rules('a{b:c}@media(x){d,e{f:g}}'), [('', 'a', {'b': 'c'}), ('@media(x)', 'd,e', {'f': 'g'})])
        with self.assertRaises(AssertionError):
            css_rules('a{b:{c}}')

    def test_a_framed_text_document_prefers_the_light_scheme_of_its_white_sheet(self):
        # CU-r1-1-0: the page's dark scheme is the iframe's, and Chromium hands it to the framed text/plain document
        # (which declares "light dark"): its text turned near white over the frame's own white sheet. The text viewer's
        # frame states the light scheme, so the framed text is dark on the sheet in both themes.
        self.assertIn('<iframe id="documentViewer" class="viewer-frame"', (STATIC / 'app.js').read_text(encoding='utf-8'))
        sheet = [found['background'] for block, selector, found in self.rules if selector == '.viewer-frame' and 'background' in found]
        self.assertEqual(sheet, ['var(--sheet)'])
        self.assertEqual({theme: tokens['--sheet'] for theme, tokens in css_tokens(self.css).items()},
                         {'light': '#fff', 'device dark': '#fff', 'switch dark': '#fff'}, 'the sheet is white in every theme')
        schemes = [found.get('color-scheme') for block, selector, found in self.rules
                   if block == '' and 'iframe.viewer-frame' in selector.split(',')]
        self.assertEqual(schemes, ['light'])
        self.assertFalse([selector for block, selector, found in self.rules if 'pdf-viewer' in selector and found.get('color-scheme')],
                         'the PDF viewer (a div) keeps the page\'s scheme')

    def test_a_narrow_window_keeps_the_documents_lists_sort_buttons(self):
        # CU-r1-1-1: the documents list's sort buttons live in its header alone; no window width may hide that header,
        # its Service date cell or a button, while the headers that sort nothing still give way to the rows at 860 px
        hidden = [(block, item) for block, selector, found in self.rules if found.get('display') == 'none'
                  for item in selector.split(',')
                  if re.search(r'\.(?:list-header|date-header|sort-button)\b', item) and ':not(:has(.sort-button))' not in item]
        self.assertEqual(hidden, [])
        narrow = {selector: found for block, selector, found in self.rules if block == '@media(max-width:860px)'}
        self.assertEqual(narrow.get('.list-header:not(:has(.sort-button))'), {'display': 'none'})
        self.assertIn(narrow.get('.list-header:has(.sort-button)', {}).get('display'), {'flex', 'grid', 'block'})
        self.assertEqual(narrow.get('.sort-button', {}).get('min-height'), '44px', 'a touch target, as the zoom buttons')

    def test_every_list_the_page_draws_sets_its_own_padding_and_a_bare_one_no_markers(self):
        # CU-r1-1-4: a list left on the browser's 40 px padding and decimal markers numbers How it works twice; every
        # list the page draws by class has its own padding, and one set flush (padding 0) draws no markers
        drawn = '\n'.join(path.read_text(encoding='utf-8') for path in (
            STATIC / 'app.js', TEMPLATES / 'index.html', TEMPLATES / 'login.html', TEMPLATES / 'account_security.html',
            TEMPLATES / 'error_404.html'))
        classes = {name for value in re.findall(r'<(?:ol|ul)\b[^>]*?\sclass="([^"]*)"', drawn)
                   for name in re.sub(r'\$\{[^}]*\}', ' ', value).split()}
        self.assertTrue({'flow-overview', 'codes-list', 'notes-list', 'about-list'} <= classes, classes)
        own = {}
        for block, selector, found in self.rules:
            for item in selector.split(','):
                subject = re.fullmatch(r'\.([\w-]+)', item.strip())
                if subject and block == '':
                    own.setdefault(subject.group(1), {}).update(found)
        listed = {name: own[name] for name in classes if name in own and any(key.startswith('padding') for key in own[name])}
        missing = sorted({name for name in classes if name in own} - set(listed))
        self.assertEqual(missing, [], 'a list on the browser\'s own padding')
        bare = sorted(name for name, found in listed.items() if found.get('padding') == '0' and found.get('list-style') != 'none')
        self.assertEqual(bare, [], 'a flush list keeps its markers outside its box')
        self.assertIn('flow-overview', listed)

    def test_placeholders_meet_the_contrast_of_text_in_every_theme(self):
        # CU-r1-1-5: a placeholder carries an instruction (what an empty title becomes), so it is text at 4.5:1 on its
        # field; an opacity left unset is Firefox's own 0.54, so the rule states one
        rule = [found for block, selector, found in self.rules if block == '' and 'input::placeholder' in selector.split(',')]
        self.assertEqual(len(rule), 1)
        color = re.fullmatch(r'var\((--[\w-]+)\)', rule[0]['color']).group(1)
        opacity = float(rule[0].get('opacity', '0.54'))
        field = [found['background'] for block, selector, found in self.rules
                 if block == '' and 'textarea' in selector.split(',') and 'background' in found]
        background = re.fullmatch(r'var\((--[\w-]+)\)', field[0]).group(1)
        for theme, tokens in css_tokens(self.css).items():
            with self.subTest(theme):
                self.assertGreaterEqual(round(contrast(tokens[color], tokens[background], opacity), 2), 4.5,
                                        f'{color} at {opacity} on {background}')
        self.assertEqual(round(contrast('#5b665f', '#ffffff', 0.85), 2), 4.25, 'the control: the measured failing pair')

    def test_the_tile_drawn_as_a_button_wears_the_link_tiles_look(self):
        # CU-r2-0-3: the Reviewed tile is a button (the status it opens Documents at is this tab's choice, which a link
        # opened in another tab could not carry); its rule fills the grid cell and sets its words left as the three link
        # tiles show theirs, its font and colour the page's through the button reset
        self.assertTrue('<button type="button" class="state-tile" data-tile=' in (STATIC / 'app.js').read_text(encoding='utf-8'),
                        'the Reviewed tile is drawn as a button')
        tile = [found for block, selector, found in self.rules if block == '' and selector == '.state-tile']
        self.assertEqual(len(tile), 1)
        self.assertEqual((tile[0].get('display'), tile[0].get('width'), tile[0].get('text-align'), tile[0].get('color')),
                         ('block', '100%', 'left', 'inherit'))
        reset = [found for block, selector, found in self.rules if block == '' and selector == 'button,input,select,textarea']
        self.assertEqual(reset, [{'font': 'inherit', 'color': 'inherit'}])

    def test_the_review_bar_flows_with_the_page_so_it_never_covers_the_focus(self):
        # CU-r2-1-0: the owner's design stuck the bar to the window's bottom (sticky, bottom 12px, z-index 5); keyboard focus
        # then landed on Approve, Reject, Undo, an answer box or a quoted passage entirely underneath it at every width
        # above 860 px (WCAG 2.2 SC 2.4.11; CORE-UX-DESIGN.md section 0 rule 5), and its height (89-286 px) leaves no
        # constant scroll padding exact. Release 3's in-flow bar is kept: no rule, at any width, takes it out of the flow
        self.assertTrue('<div class="review-bar"' in (STATIC / 'app.js').read_text(encoding='utf-8'), 'the page draws the bar')
        bar = [(block, found) for block, selector, found in self.rules if '.review-bar' in [item.strip() for item in selector.split(',')]]
        self.assertTrue(bar, 'the bar has its rule')
        self.assertEqual([(block, found['position']) for block, found in bar if 'position' in found], [])
        self.assertEqual([(block, key) for block, found in bar for key in ('top', 'bottom', 'inset', 'z-index') if key in found], [])
        # the control: the reader sees the design's sticky rule
        self.assertEqual(css_rules('.review-bar{position:sticky;bottom:12px;z-index:5}')[0][2]['position'], 'sticky')

    def test_a_ticked_box_and_a_controls_edge_stand_three_to_one_in_every_theme(self):
        # CU-r2-1-2 (WCAG 2.2 SC 1.4.11): a ticked checkbox or a chosen radio is painted in its accent colour, so the accent
        # stands 3:1 from the ground it sits on in every theme - forest on the dark --soft was 1.35:1 (1.16:1 hovered), the
        # box's outline gone; a field's and the theme switch's edge likewise from the page, its own fill and the switch's
        # track - the owner's --edge on the light canvas was 2.84:1
        tokens = css_tokens(self.css)

        def channels(colour):
            colour = colour.lstrip('#')
            colour = ''.join(part * 2 for part in colour) if len(colour) == 3 else colour
            return [int(colour[index:index + 2], 16) for index in (0, 2, 4)]

        def value(theme, expression):
            # var(--x), or color-mix(in srgb, var(--a) P%, var(--b)) as a browser mixes it (per channel, in sRGB)
            plain = re.fullmatch(r'var\((--[\w-]+)\)', expression.strip())
            if plain:
                return tokens[theme][plain.group(1)]
            mix = re.fullmatch(r'color-mix\(in srgb,\s*var\((--[\w-]+)\)\s+(\d+)%,\s*var\((--[\w-]+)\)\)', expression.strip())
            self.assertIsNotNone(mix, expression)
            share = int(mix.group(2)) / 100
            pairs = zip(channels(tokens[theme][mix.group(1)]), channels(tokens[theme][mix.group(3)]))
            return '#' + ''.join(f'{round(first * share + second * (1 - share)):02x}' for first, second in pairs)

        def rule(selector):
            found = [declared for block, written, declared in self.rules if block == '' and written == selector]
            self.assertEqual(len(found), 1, selector)
            return found[0]

        field = 'input:not([type=checkbox]):not([type=radio]):not([type=file]),select,textarea'
        checks = [('.check-label input', rule('.check-label input')['accent-color'], [re.fullmatch(r'var\((--[\w-]+)\)', rule('.check-label')['background']).group(1)]),
                  ('.found-option input', rule('.found-option input')['accent-color'], ['--paper']),  # the questions' card
                  ('.theme-switch', re.fullmatch(r'1px solid (.+)', rule('.theme-switch')['border']).group(1), ['--canvas', '--soft']),
                  (field, re.fullmatch(r'1px solid (.+)', rule(field)['border']).group(1), ['--canvas', '--paper'])]
        for selector, colour, grounds in checks:
            for theme in tokens:
                for ground in grounds:
                    with self.subTest(selector=selector, theme=theme, ground=ground):
                        self.assertGreaterEqual(round(contrast(value(theme, colour), tokens[theme][ground]), 2), 3.0, colour)
        # the controls: the measured failing pairs, and a mix as the verifier measured it in Chromium (light, 85%)
        self.assertEqual(round(contrast('#183d35', '#19231f'), 2), 1.35)
        self.assertEqual(round(contrast('#8a958c', '#f5f5ef'), 2), 2.84)
        self.assertEqual(value('light', 'color-mix(in srgb,var(--edge) 85%,var(--ink))'), '#7a857d')

    def test_the_sign_in_and_account_pages_badge_wraps_so_they_fit_320_px(self):
        # CU-r2-1-3 (WCAG 2.2 SC 1.4.10): the pages outside the app carry "Synthetic demonstration · Authorized users only"
        # in a nowrap badge 301-318 px wide, so the card could not shrink below it and both pages scrolled sideways at
        # 320 px (366 px with the host's fallback font, 349 with Inter); release 3's same pages fit. There the badge wraps;
        # the app's top bar badge, "Synthetic only", keeps its one line
        for name in ('login.html', 'account_security.html'):
            with self.subTest(name):
                self.assertRegex((TEMPLATES / name).read_text(encoding='utf-8'),
                                 r'<p class="login-footnote">[^\n]*<span class="preview-badge"><span></span>Synthetic demonstration · Authorized users only</span></p>')
        wraps = [found for block, selector, found in self.rules if selector == '.login-footnote .preview-badge']
        self.assertEqual(wraps, [{'white-space': 'normal'}])
        badge = [found for block, selector, found in self.rules if block == '' and selector == '.preview-badge']
        self.assertEqual([found.get('white-space') for found in badge], ['nowrap'], 'the top bar\'s badge keeps its one line')
        self.assertIn('<span class="preview-badge"><span></span>Synthetic only</span>', (TEMPLATES / 'index.html').read_text(encoding='utf-8'))

    def test_the_viewer_toolbar_keeps_the_file_name_above_release_threes_step(self):
        # CU-r3-0-1: release 3 hid the toolbar's file name only in a window of 440 px or less; the new look hid it at 520 px
        # and less, so in a 441-520 px window the name was shown nowhere (R4-6 (2): today's behaviour is kept where the
        # design is silent - its own 520 px steps hide no file name). The step is release 3's; above it the name keeps its
        # 12-character row of its own (CORE-UX-DESIGN.md section 8)
        self.assertIn('<span class="viewer-name" title="${escapeHtml(name)}">', (STATIC / 'app.js').read_text(encoding='utf-8'))
        hidden = [block for block, selector, found in self.rules if found.get('display') == 'none'
                  for item in selector.split(',') if re.search(r'\.viewer-name\b', item)]
        self.assertEqual(hidden, ['@media(max-width:440px)'])
        self.assertIn(('', '.viewer-name', {'order': '1', 'flex': '1 0 12ch', 'max-width': 'max-content'}), self.rules)
        # the control: the reader sees the head's shape
        self.assertEqual([block for block, selector, found in css_rules('@media(max-width:520px){.a{b:c}\n.viewer-name{display:none}\n}')
                          if found.get('display') == 'none'], ['@media(max-width:520px)'])

    def test_the_drawers_buttons_show_only_where_the_menu_is_a_drawer(self):
        # Found repairing CU-r3-1-0: the menu button (class "icon-button mobile-menu") was hidden by a rule written before
        # .icon-button's display:inline-flex, so the cascade (equal specificity: the later rule wins) showed it at every
        # width - measured in Chromium at 861, 1024 and 1440 px - and a press there laid the drawer's backdrop over the
        # view and made the view inert. Release 3 hid it above its drawer's width. Each button's display is read from every
        # rule that can set it, in source order: single-class rules (equal specificity), in the page or a max-width block
        index = (TEMPLATES / 'index.html').read_text(encoding='utf-8')

        def display(rules, button, classes, width):
            shown = None
            for block, selector, found in rules:
                for item in selector.split(','):
                    tail = re.split(r'[\s>+~]+', item.strip())[-1]
                    named = set(re.findall(r'\.([\w-]+)', tail)) & set(classes) or f'#{button}' in tail
                    if 'display' not in found or not named:
                        continue
                    self.assertIn(item.strip(), {f'.{name}' for name in classes}, f'a rule this reader cannot place: {item}')
                    media = re.fullmatch(r'@media\(max-width:(\d+)px\)', block)
                    self.assertTrue(block == '' or media, f'a block this reader cannot place: {block}')
                    if block == '' or width <= int(media.group(1)):
                        shown = found['display']
            return shown

        for button, classes in DRAWER_BUTTONS:
            with self.subTest(button):
                self.assertTrue(re.search(rf'<button [^>]*class="{" ".join(classes)}" id="{button}"', index), f'index.html draws #{button} with {classes}')
                self.assertEqual({width: display(self.rules, button, classes, width) for width in (1440, 861, 860, 390)},
                                 {1440: 'none', 861: 'none', 860: 'inline-flex', 390: 'inline-flex'})
        # the control: the head's order, read as Chromium showed it
        head = css_rules('.mobile-menu{display:none}\n.icon-button{display:inline-flex;min-width:44px}\n'
                         '@media(max-width:860px){.mobile-menu{display:inline-flex}\n}')
        self.assertEqual(display(head, 'menuButton', ('icon-button', 'mobile-menu'), 1440), 'inline-flex')

    def test_the_open_drawer_has_its_own_close_button_outside_the_part_made_inert(self):
        # CU-r3-1-0: while the drawer is open .main-shell is inert (CU-r2-1-4), and the menu button - the only control that
        # toggled the drawer - is in it, so the open drawer offered no control that closes it without leaving the view (a
        # touch screen reader has no Escape, and the backdrop has no name). The drawer's own close button is its first
        # control, in the drawer and outside the part made inert; the page binds it (app.test.cjs, CU-r3-1-0)
        index = (TEMPLATES / 'index.html').read_text(encoding='utf-8')
        start = index.index('<aside class="sidebar" id="sidebar" aria-label="Main navigation">')
        drawer = index[start:index.index('</aside>', start)]
        first = re.search(r'<(?:a|button|input|select|textarea)\b[^>]*>', drawer[len('<aside'):])
        self.assertEqual(first.group(0), '<button type="button" class="icon-button drawer-close" id="closeNavigation" aria-label="Close navigation">')
        self.assertIn('<use href="#i-close"/></svg></button>\n      <a class="brand" href="#workspace"', drawer)
        shell = index[index.index('<div class="main-shell">'):]
        self.assertNotIn('id="closeNavigation"', shell)
        self.assertIn('id="menuButton"', shell[:shell.index('</header>')], 'the menu button is in the part made inert')
        self.assertTrue("$('#closeNavigation').addEventListener('click', closeNavigation);" in (STATIC / 'app.js').read_text(encoding='utf-8'),
                        'app.js binds the close button')

    def test_the_export_dialogs_bundle_button_wraps_so_the_dialog_fits_320_px(self):
        # CU-r3-1-1 (WCAG 2.2 SC 1.4.10): "Download the record bundle" is a .button (white-space:nowrap), 300 px wide with the
        # host's fallback font and 265 px with Inter, in an export dialog whose content box is 246 px in a 320 px window, so
        # the dialog scrolled sideways (36 px and 1 px; 76 and 41 at 280 px); release 3's dialog, without the bundle, fit.
        # There its label wraps; every other button keeps its one line
        index = (TEMPLATES / 'index.html').read_text(encoding='utf-8')
        self.assertTrue('<div class="export-bundle"><p>' in index and '<button type="button" class="button secondary" data-action="bundle">' in index,
                        'the export dialog draws the bundle button in .export-bundle')
        wraps = [found for block, selector, found in self.rules if selector == '.export-bundle .button']
        self.assertEqual(wraps, [{'white-space': 'normal'}])
        button = [found.get('white-space') for block, selector, found in self.rules if block == '' and selector == '.button']
        self.assertEqual(button, ['nowrap'], 'the other buttons keep their one line')

    def test_a_team_members_username_and_label_wrap_so_the_row_fits_and_nothing_covers_them(self):
        # CU-r4-1-0 (WCAG 2.2 SC 1.4.10): a member's detail line - role, kind and username, the one thing that tells two
        # accounts of one label apart - is the <small> of .doc-row-main, whose text span is a flex item (min-width:auto).
        # A username the console allows (40 characters, studio/console.py's USERNAME_RE) holds no break, so the span grew
        # past its cell: #teamList (overflow:hidden) cut the line's end, and the label's, at 320-360 px, and at 861-1100 px
        # the Access column's badges painted over it (measured in Chromium). The line breaks anywhere, as the label does;
        # break-word would not do: it leaves the span's narrowest width the whole username
        app = (STATIC / 'app.js').read_text(encoding='utf-8')
        self.assertIn("<span><strong>${escapeHtml(label)}</strong><small>${escapeHtml(detail)}</small></span></span>", app)
        self.assertIn("'Person', text(member.username)]\n    .filter(Boolean).join(' · ');", app, 'the line ends with the username')
        for part in ('strong', 'small'):
            with self.subTest(part):
                wraps = [(block, found['overflow-wrap']) for block, selector, found in self.rules if 'overflow-wrap' in found
                         and any(re.fullmatch(rf'\.doc-row-main\b.*\b{part}', item.strip()) for item in selector.split(','))]
                self.assertEqual(wraps, [('', 'anywhere')])
        kept = [(block, selector) for block, selector, found in self.rules if re.search(r'\.(?:doc-row-main|team-row)\b', selector)
                and (found.get('white-space', 'normal') != 'normal' or found.get('word-break') == 'keep-all')]
        self.assertEqual(kept, [], 'nothing keeps a row\'s text on one line')
        # the control: the reader sees the head's rule, which breaks no word
        head = css_rules('.doc-row-main small{display:block;margin-top:2px;font-size:.8125rem;color:var(--muted)}')
        self.assertEqual(head, [('', '.doc-row-main small', {'display': 'block', 'margin-top': '2px', 'font-size': '.8125rem', 'color': 'var(--muted)'})])

    def test_the_theme_switch_shows_its_state_in_forced_colours(self):
        # CU-r4-1-1 (WCAG 2.2 SC 1.4.11): the switch says its state by its knob's place (left, or 22 px right when on), and
        # the knob is a background colour only. Forced colours paint each author colour as the track's, so the knob
        # vanished: off and on were pixel-identical in Chromium in both forced palettes, and a keyboard press changed no
        # pixel. In forced colours the knob takes ButtonText, the system pair of the track's forced ButtonFace, in both
        # states: the block names the on state's selector too, more specific than the off state's, and stands after it
        def knob(rules, state, name):
            # the value of `name` that wins on the knob in `state` with forced colours active: the page's rules and the
            # forced-colours block's, the more specific first, then the later; a rule or block this reader cannot place
            # fails it
            forms = {'.theme-switch>span': ((0, 1, 1), {'off', 'on'}), '.theme-switch[aria-checked="true"]>span': ((0, 2, 1), {'on'})}
            names = {'background': ('background', 'background-color'), 'transform': ('transform',)}[name]
            best = None
            for order, (block, selector, found) in enumerate(rules):
                for item in (part.strip() for part in selector.split(',')):
                    written = [key for key in names if key in found]
                    if not written or not re.search(r'\.theme-switch\b.*>\s*span$', item):
                        continue
                    self.assertIn(item, forms, f'a rule this reader cannot place: {item}')
                    self.assertIn(block, ('', '@media (forced-colors: active)'), f'a block this reader cannot place: {block}')
                    weight, states = forms[item]
                    if state in states and (best is None or (weight, order) >= best[0]):
                        best = ((weight, order), found[written[-1]])
            return best and best[1]

        for state in ('off', 'on'):
            with self.subTest(state):
                self.assertEqual(knob(self.rules, state, 'background'), 'ButtonText')
        self.assertNotEqual(knob(self.rules, 'off', 'transform'), knob(self.rules, 'on', 'transform'), 'its place tells the states apart')
        # the controls: the head's rules leave the author's colours, which forced colours paint as the track's; a block
        # naming the first selector alone loses the on state to the on rule's higher specificity
        head = ('.theme-switch>span{left:4px;background:var(--forest);transform:translateY(-50%)}\n'
                '.theme-switch[aria-checked="true"]>span{transform:translate(22px,-50%);background:var(--lime)}\n')
        self.assertEqual([knob(css_rules(head), state, 'background') for state in ('off', 'on')], ['var(--forest)', 'var(--lime)'])
        alone = head + '@media (forced-colors: active){.theme-switch>span{background:CanvasText}\n}'
        self.assertEqual([knob(css_rules(alone), state, 'background') for state in ('off', 'on')], ['CanvasText', 'var(--lime)'])


class BrowserLogicTests(SimpleTestCase):
    def setUp(self):
        self.node = shutil.which('node')
        if self.node is None:
            self.skipTest('node is not installed; the browser logic tests need it')

    def test_browser_logic_unit_tests_pass(self):
        # node counts a test FILE that registers no tests (an early return, an emptied file) as one passing test,
        # so exit 0 and '# fail 0' prove nothing alone (round 3, evidence:7): every test the file declares must
        # pass, and a named test that guards the page's most exposed surface must be among them.
        # A skipped or todo test is declared and never asserts (round 3, evidence:4), so every declaration form is
        # counted and node must report none skipped and none todo.
        path = ROOT / 'tests' / 'frontend' / 'app.test.cjs'
        declared = len(re.findall(r'(?m)^test(?:\.(?:skip|todo|only))?\(', path.read_text(encoding='utf-8')))
        result = subprocess.run([self.node, '--test', '--test-reporter=tap', str(path)],
                                cwd=ROOT, capture_output=True, text=True, timeout=120, check=False)
        self.assertEqual(result.returncode, 0, result.stdout[-4000:] + result.stderr[-2000:])

        def total(name):
            return [int(n) for n in re.findall(rf'(?m)^# {name} (\d+)$', result.stdout)]
        self.assertGreater(declared, 20)
        self.assertEqual(total('fail')[-1:], [0], result.stdout[-2000:])
        self.assertEqual((total('skipped')[-1:], total('todo')[-1:]), ([0], [0]), result.stdout[-2000:])
        self.assertTrue(total('pass') and total('pass')[-1] >= declared, (total('pass'), declared))
        # moved by the coding review page (2026-11-20): text the coding review writes reaches the customer for the
        # first time, so the guard is now the escaping of that text wherever the page draws it
        self.assertRegex(result.stdout, r'(?m)^ok \d+ - model-written text \(reasons, questions, notes, quotes\) is escaped '
                                        r'wherever it is drawn$')
        # the static weight as this node measures it (EXCEL-SPEC 3.3, C3-15): CI's node is not pinned, so the early size
        # gate prints its own figures and they are echoed here, into the suite's log, beside the host's
        weight = re.findall(r'(?m)^# (static weight: app\.js \d+ B, styles\.css \d+ B gzipped by node \S+)$', result.stdout)
        self.assertEqual(len(weight), 1, 'the size gate printed no figures')
        sys.stderr.write(f'\n[BrowserLogicTests] {weight[0]}\n')

    def test_scripts_parse(self):
        for path in (STATIC / 'app.js', STATIC / 'ops_session.js', STATIC / 'ops_second_factor.js', STATIC / 'session_news.js',
                     ROOT / 'ops' / 'dev_preview_server.cjs'):
            result = subprocess.run([self.node, '--check', str(path)], capture_output=True, text=True, timeout=60, check=False)
            self.assertEqual(result.returncode, 0, result.stderr)
