"""Dictation Studio's page, GET /dictation/ (DS-28; revision 5's V1-D-3, V1-D-16; the build plan's D-DB-7).

- behind the gate (dictation.access.dictation_view, outermost), the page answers only a doctor who may dictate in a
  practice that is on; a viewer, an automated agent, another practice, a practice that is off, the switch off and a
  signed-out visitor each get exactly what an unknown URL gets, and never ``microphone=(self)``;
- the page alone sets ``Permissions-Policy: camera=(), microphone=(self), geolocation=()``; CPT Studio's own shell keeps
  ``microphone=()``; the page keeps the site's Content-Security-Policy and no-store;
- the shell carries the page timer's seconds, the enabled templates as the Dictate screen shows them and the doctor's
  own name to print, and no PHI;
- CPT Studio's sidebar shows the link only when the gate would admit the member, and a member who is not admitted gets a
  shell byte-identical to one without the link.

Until lane A's dictation/urls.py routes the page, this module routes it the way A's brief says A will
(``dictation_view(page.page)`` at ``dictation/``), ahead of the site's own URLconf; tests/test_route_coverage.py (lane A)
holds the real route.
"""
import json
import re
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.http import Http404
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import include, path

from dictation import access, page as dictation_page
from studio.access import SecurityHeadersMiddleware
from tests import dictation_support as ds

PLAIN_STATIC = {**settings.STORAGES, 'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}}

urlpatterns = [
    path('dictation/', access.dictation_view(dictation_page.page)),
    path('', include('cptstudio.urls')),
]

MICROPHONE_ON = 'camera=(), microphone=(self), geolocation=()'
MICROPHONE_OFF = 'camera=(), microphone=(), geolocation=()'
DICTATE_LINES = ['One procedure per dictation. Both in one session? Dictate each as its own note.',
                 'Two procedures in one session? Give the sedation times in one note only, and say so in the other.']
TEMPLATES = [
    {'schema': 'dictation-template@1', 'id': 'gi.colonoscopy', 'version': 1, 'title': 'Colonoscopy',
     'print_title': 'Colonoscopy Report', 'typed_fields': ['patient'], 'dictate_lines': DICTATE_LINES,
     'sections': [{'key': 'procedure', 'title': 'Procedure', 'speak': 'Say the procedure.', 'instruct': 'WRITER-ONLY'},
                  {'key': 'findings', 'title': 'Findings', 'speak': 'Each finding: where, what, size.'}]},
    {'schema': 'dictation-template@1', 'id': 'gi.egd', 'version': 1, 'title': 'Upper endoscopy',
     'print_title': 'Upper Endoscopy Report', 'typed_fields': ['patient'], 'dictate_lines': DICTATE_LINES,
     'sections': [{'key': 'findings', 'title': 'Findings',
                   'speak': 'Each finding: the organ and where, what, size, grade, what you did.'}]},
]


@override_settings(ROOT_URLCONF='tests.test_dictation_page', STORAGES=PLAIN_STATIC, DICTATION='on')
class PageTests(TestCase):
    def setUp(self):
        patcher = mock.patch('dictation.library.enabled_templates', return_value=TEMPLATES)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.practice = ds.practice()
        self.doctor, self.membership = ds.reviewer(self.practice, name_to_print='Dr Page <Synthetic>')

    def signed_in(self, user):
        self.client.force_login(user)
        return self.client

    def unknown(self, client):
        return client.get('/dictationx/')

    def assert_unknown_path(self, response, client):
        expected = self.unknown(client)
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.content, expected.content)
        self.assertEqual(response.get('Content-Type'), expected.get('Content-Type'))
        self.assertEqual(response.get('Permissions-Policy'), MICROPHONE_OFF)

    def test_the_doctor_gets_the_page_with_the_microphone_allowed_on_it_alone(self):
        response = self.signed_in(self.doctor).get('/dictation/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Permissions-Policy'], MICROPHONE_ON)
        self.assertEqual(response['Content-Security-Policy'], SecurityHeadersMiddleware.CSP, 'the site policy, unchanged')
        self.assertEqual(response['Cache-Control'], 'no-store')
        # CPT Studio's own shell, for the same doctor, keeps the microphone off
        shell = self.client.get('/')
        self.assertEqual(shell.status_code, 200)
        self.assertEqual(shell['Permissions-Policy'], MICROPHONE_OFF)

    def test_off_answers_exactly_an_unknown_path_and_never_allows_the_microphone(self):
        cases = {
            'a practice with no access row': lambda: ds.reviewer(ds.practice(on=False))[0],
            'a practice switched off again': lambda: self.switched_off(),
            'a closed practice': lambda: ds.reviewer(ds.practice(closed=True))[0],
            'a viewer': lambda: ds.viewer(self.practice)[0],
            'an automated agent': lambda: ds.agent(self.practice)[0],
        }
        for name, make in cases.items():
            with self.subTest(case=name):
                client = self.client_class()
                client.force_login(make())
                self.assert_unknown_path(client.get('/dictation/'), client)
        with self.subTest(case='signed out'):
            client = self.client_class()
            self.assert_unknown_path(client.get('/dictation/'), client)
        with self.subTest(case='the switch off'), override_settings(DICTATION='off'):
            client = self.client_class()
            client.force_login(self.doctor)
            self.assert_unknown_path(client.get('/dictation/'), client)

    def switched_off(self):
        practice = ds.practice()
        ds.set_access(practice, False)
        return ds.reviewer(practice)[0]

    def test_the_address_without_its_slash_answers_as_an_unknown_one(self):
        client = self.signed_in(self.doctor)
        response = client.get('/dictation')
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.content, self.unknown(client).content)

    def test_the_page_answers_get_alone(self):
        response = self.signed_in(self.doctor).post('/dictation/')
        self.assertEqual(response.status_code, 405)
        self.assertNotEqual(response.get('Permissions-Policy'), MICROPHONE_ON)

    def test_the_shell_carries_the_timer_the_templates_and_the_name_and_no_phi(self):
        ds.dictation(self.membership, state='review')
        response = self.signed_in(self.doctor).get('/dictation/')
        html = response.content.decode('utf-8')
        for attribute in ('data-idle-seconds="', 'data-cap-seconds="', 'data-warning-seconds="', 'data-session="',
                          'data-preroll-ms="400"', 'data-postroll-ms="300"',
                          'data-worklet="/static/dictation/dictation-worklet.js"'):
            self.assertIn(attribute, html)
        self.assertRegex(html, r'data-idle-seconds="\d+"')
        self.assertIn('data-print-name="Dr Page &lt;Synthetic&gt;"', html, 'the name to print, escaped')
        shown = response.context['templates_json']
        self.assertIn('"id":"gi.colonoscopy"', shown)
        self.assertIn('"title":"Upper endoscopy"', shown)
        for line in DICTATE_LINES:
            self.assertIn(line, shown)
        self.assertIn('Each finding: the organ and where, what, size, grade, what you did.', shown)
        self.assertNotIn('WRITER-ONLY', shown, 'what the writer is told never reaches the page')
        self.assertNotIn('Colonoscopy Report', shown)
        for typed in ds.TYPED.values():
            self.assertNotIn(typed, html, 'no typed field of any dictation is in the shell')

    def test_the_shell_carries_autos_two_fixed_lines(self):
        """Lane B's B2, A7 (BUILD-PLAN 2.2; the lead's D777): the Dictate screen in Auto - a dictation with no note type
        yet - shows two fixed lines, the page's own and no template's: begin with the kind of note, one note per
        dictation; never say the patient's name or date of birth (today that warning is template data only, and the lines
        every offered type shares are none). The shell carries them (data-auto-lines-json), and nothing else is added
        to it: no typed field, no PHI."""
        self.assertEqual(dictation_page.AUTO_LINES, (
            'Begin by saying what kind of note this is. One note per dictation: a second procedure or visit is dictated '
            'as its own note.',
            "Never say the patient's name or date of birth: they are typed above."))
        ds.dictation(self.membership, state='review')
        response = self.signed_in(self.doctor).get('/dictation/')
        html = response.content.decode('utf-8')
        self.assertEqual(json.loads(response.context['auto_lines_json']), list(dictation_page.AUTO_LINES))
        self.assertIn('data-auto-lines-json="[&quot;Begin by saying what kind of note this is.', html)
        self.assertEqual(html.count('data-auto-lines-json='), 1)
        for typed in ds.TYPED.values():
            self.assertNotIn(typed, html, 'no typed field of any dictation is in the shell')

    def test_the_page_loads_one_same_origin_script_and_no_inline_code(self):
        html = self.signed_in(self.doctor).get('/dictation/').content.decode('utf-8')
        self.assertEqual(html.count('<script'), 1)
        self.assertIn('<script defer src="/static/dictation/dictation.js"></script>', html)
        self.assertIn('<link rel="stylesheet" href="/static/dictation/dictation.css">', html)
        self.assertNotRegex(html, r'\son[a-z]+=')
        self.assertNotRegex(html, r'(?:src|href)="(?:https?:)?//')
        self.assertIn('Synthetic only', html)
        self.assertIn('Back to CPT Studio', html)

    def test_the_page_wears_release_4s_brand(self):
        # Release 4's look (the owner's design, D477), where release 4 restyled the shell: the QuillMD marks are CPT
        # Studio's own symbols, byte for byte, with this studio's name beside them as CPT Studio's pages name theirs,
        # and release 4's theme colour (the join of 2026-12-02)
        html = self.signed_in(self.doctor).get('/dictation/').content.decode('utf-8')
        index = (Path(settings.BASE_DIR) / 'studio' / 'templates' / 'studio' / 'index.html').read_text(encoding='utf-8')
        marks = re.search(r'  <svg class="logo-defs".*?\n  </svg>\n', index, flags=re.S).group(0)
        self.assertIn(marks, html)
        self.assertIn('<span class="brand" role="img" aria-label="QuillMD Dictation Studio"><svg class="brand-mark" '
                      'viewBox="0 0 120 120" aria-hidden="true"><use href="#logoMark"/></svg><svg class="brand-name" '
                      'viewBox="0 0 302 120" aria-hidden="true"><use href="#logoName"/></svg><span class="brand-sep" '
                      'aria-hidden="true"></span><span class="brand-product">Dictation Studio</span></span>', html)
        self.assertIn('<meta name="theme-color" content="#183d35">', html)
        self.assertIn('<span class="preview-badge"><span></span>Synthetic only</span>', html)

    def test_the_sidebar_link_is_shown_only_when_the_gate_would_admit_the_member(self):
        shell = self.signed_in(self.doctor).get('/').content.decode('utf-8')
        self.assertIn('<a href="/dictation/" id="dictationNav">', shell)
        self.assertIn('Dictation Studio</a>', shell)
        self.assertNotRegex(shell, r'<a href="/dictation/"[^>]*data-nav', 'app.js leaves a link without data-nav alone')
        for name, user in (('a viewer', ds.viewer(self.practice)[0]), ('an agent', ds.agent(self.practice)[0]),
                           ('a practice that is off', ds.reviewer(ds.practice(on=False))[0])):
            with self.subTest(member=name):
                client = self.client_class()
                client.force_login(user)
                html = client.get('/').content.decode('utf-8')
                self.assertNotIn('/dictation/', html)
                self.assertNotIn('Dictation Studio', html)
                # byte-identical where the link would be: the team link runs straight into the end of the nav
                self.assertIn('Team</a>\n      </nav>', html)
        with override_settings(DICTATION='off'):
            html = self.signed_in(self.doctor).get('/').content.decode('utf-8')
            self.assertNotIn('Dictation Studio', html)
            self.assertIn('Team</a>\n      </nav>', html)

    def test_a_request_the_gate_did_not_admit_is_never_served(self):
        request = mock.Mock(spec=['method', 'GET'])
        request.method = 'GET'
        with self.assertRaises(Http404):
            dictation_page.page(request)


class ReleaseFourTokensTests(SimpleTestCase):
    """dictation.css's custom properties are release 4's own (studio/static/studio/styles.css), light and both dark
    blocks, value for value, for every name the page reads; a dark block sets every name release 4's dark blocks set
    (the join of 2026-12-02: the page follows release 4's look; the two studios cannot drift apart)."""

    BLOCKS = {'light': r'(?:^|\n):root\{(.*?)\}',
              'device': r'@media \(prefers-color-scheme:dark\)\{:root:not\(\[data-theme="light"\]\)\{(.*?)\}\}',
              'switch': r'(?:^|\n):root\[data-theme="dark"\]\{(.*?)\}'}

    def tokens(self, path):
        text = path.read_text(encoding='utf-8')
        found = {}
        for name, pattern in self.BLOCKS.items():
            match = re.search(pattern, text)
            self.assertIsNotNone(match, f'{path.name}: no {name} block')
            found[name] = dict(re.findall(r'(--[\w-]+):([^;]+)', match.group(1)))
        return found

    def test_the_page_s_tokens_are_release_4s(self):
        base = Path(settings.BASE_DIR)
        house = self.tokens(base / 'studio' / 'static' / 'studio' / 'styles.css')
        page = self.tokens(base / 'dictation' / 'static' / 'dictation' / 'dictation.css')
        self.assertGreaterEqual(len(page['light']), 25)
        for block, values in page.items():
            for name, value in values.items():
                with self.subTest(block=block, name=name):
                    self.assertEqual(value, house[block].get(name), 'a value release 4 does not give this name here')
        for block in ('device', 'switch'):
            self.assertEqual(set(page[block]), {name for name in house[block] if name in page['light']},
                             f'the {block} dark block sets exactly the page\'s names release 4 darkens')


class ARowRunsEndIsDrawnBeyondColourTests(ReleaseFourTokensTests):
    """Lane B's B6d (the lead's D838 (E), round 6's R6-VIEW-3; WCAG 2.2 SC 1.4.1 and 1.4.11): beside each table, where a
    row's run of words ends is drawn by more than colour - each run boxed by a solid border, a shape a forced-colours
    mode keeps (it paints a border in its own colour, where it drops a background or a box shadow) - and that border has
    3:1 against both colours it touches, the panel's and the mark's own, in the light theme and both dark ones."""
    test_the_page_s_tokens_are_release_4s = None  # its parent's test, run once there

    def declarations(self, css, selector):
        match = re.search(r'(?:^|\n|\})' + re.escape(selector) + r'\{([^}]*)\}', css)
        self.assertIsNotNone(match, f'no rule {selector}')
        return dict(part.split(':', 1) for part in match.group(1).split(';') if ':' in part)

    def test_each_run_is_boxed_by_a_border_of_three_to_one_against_the_panel_and_the_mark_in_every_theme(self):
        from tests.test_frontend import contrast
        path = Path(settings.BASE_DIR) / 'dictation' / 'static' / 'dictation' / 'dictation.css'
        css = path.read_text(encoding='utf-8')
        mark = self.declarations(css, 'mark.row-words')
        panel = self.declarations(css, '.table-dictation')
        self.assertRegex(mark.get('border', ''), r'^[1-9][0-9]*px solid var\(--[\w-]+\)$', 'a solid border on every side')
        self.assertNotIn('forced-color-adjust', css, 'forced colours paint the border in their own colour')
        border = re.search(r'var\((--[\w-]+)\)', mark['border']).group(1)
        inside = re.fullmatch(r'var\((--[\w-]+)\)', mark['background']).group(1)
        outside = re.fullmatch(r'var\((--[\w-]+)\)', panel['background']).group(1)
        for block, tokens in self.tokens(path).items():
            values = {**self.tokens(path)['light'], **tokens}
            for touches in (inside, outside):
                with self.subTest(block=block, touches=touches):
                    self.assertGreaterEqual(contrast(values[border], values[touches]), 3.0)
