"""Dictation Studio's page, GET /dictation/ (DS-28; revision 5's V1-D-3; the build plan's D-DB-7).

- behind the gate (dictation.access.dictation_view, outermost), the page answers only a doctor who may dictate in a
  practice that is on; a viewer, an automated agent, another practice, a practice that is off, the switch off and a
  signed-out visitor each get exactly what an unknown URL gets, and never ``microphone=(self)``;
- the page alone sets ``Permissions-Policy: camera=(), microphone=(self), geolocation=()``; CPT Studio's own shell keeps
  ``microphone=()``; the page keeps the site's Content-Security-Policy and no-store;
- the shell carries the page timer's seconds, the library as this practice's picker shows it, what the recording of a
  whole visit needs and the doctor's own name to print, and no PHI;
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

from dictation import access, library, visit
from dictation import page as dictation_page
from studio.access import SecurityHeadersMiddleware
from tests import dictation_support as ds

PLAIN_STATIC = {**settings.STORAGES, 'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}}

urlpatterns = [
    path('dictation/', access.dictation_view(dictation_page.page)),
    path('', include('cptstudio.urls')),
]

MICROPHONE_ON = 'camera=(), microphone=(self), geolocation=()'
MICROPHONE_OFF = 'camera=(), microphone=(), geolocation=()'


@override_settings(ROOT_URLCONF='tests.test_dictation_page', STORAGES=PLAIN_STATIC, DICTATION='on')
class PageTests(TestCase):
    def setUp(self):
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

    def test_the_shell_carries_the_timer_the_lines_and_the_name_and_no_phi(self):
        ds.dictation(self.membership, state='review')
        response = self.signed_in(self.doctor).get('/dictation/')
        html = response.content.decode('utf-8')
        for attribute in ('data-idle-seconds="', 'data-cap-seconds="', 'data-warning-seconds="', 'data-session="',
                          'data-preroll-ms="400"', 'data-postroll-ms="300"', 'data-library-json="[{&quot;slug&quot;:',
                          'data-worklet="/static/dictation/dictation-worklet.js"', 'data-held=""'):
            self.assertEqual(html.count(attribute), 1, attribute)
        self.assertRegex(html, r'data-idle-seconds="\d+"')
        self.assertIn('data-print-name="Dr Page &lt;Synthetic&gt;"', html, 'the name to print, escaped')
        self.assertEqual(json.loads(response.context['lines_json']), list(dictation_page.SPEAKING_LINES))
        self.assertIn('data-lines-json="[&quot;Begin by saying what this is: a visit note, ', html)
        self.assertEqual(json.loads(response.context['visit_json']), visit.page_data())
        self.assertEqual(html.count('data-visit-json="{&quot;open&quot;:true,&quot;seconds&quot;:3600,'), 1)
        for name, typed in ds.TYPED.items():
            if name != 'insurance':  # one of four fixed words, 'commercial', which the library's names use too
                self.assertNotIn(typed, html, 'no typed field of any dictation is in the shell')

    def test_the_picker_holds_every_type_and_the_cues_of_the_practices_own(self):
        shown = json.loads(self.signed_in(self.doctor).get('/dictation/').context['library_json'])
        self.assertEqual([group['slug'] for group in shown[:3]], ['gastroenterology', *library.SHARED])
        self.assertEqual([group['own'] for group in shown], [True] * 3 + [False] * (len(shown) - 3))
        self.assertEqual([kind['id'] for group in shown for kind in group['types']],
                         [kind.id for _slug, _name, types in library.ordered(('gastroenterology',)) for kind in types])
        self.assertEqual(len({kind['id'] for group in shown for kind in group['types']}), len(library.types()))
        for group in shown:
            for kind in group['types']:
                found = library.find(kind['id'])
                cues = {'sections': [section['title'] for section in found.sections],
                        'ask': list(found.ask)} if group['own'] else {}
                self.assertEqual(kind, {'id': found.id, 'version': found.version, 'name': found.name, 'kind': found.kind,
                                        'coded': found.coded, **cues})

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
