"""Release 4, lane OP (PLAN.md 3.3; CONTRACT sections T, R and P3): the operator console in the owner's design (D477) -
the frame (the forest side, the top bar, the drawer without script, the operator's name, the release chip, the Billing
entry BS's pages are marked by), the stylesheet that replaced the inline style block and the class vocabulary lane BS may
use, the sign-in pages' own layout, the admin host's 404 page, the Encounters list's search, filters and pages (no
content searched, no typed word recorded), the document total against the per-document limit, the diagnoses table
behind the content gate and the round card's diagnosis count. Synthetic data only; nothing is sent."""
import csv
import json
import re
from datetime import timezone as dt_timezone
from decimal import Decimal
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.template.loader import render_to_string
from django.test import Client, RequestFactory, SimpleTestCase, TestCase, override_settings
from django.utils import timezone
from django.utils.html import escape

from studio import jobs, models, operator, read_audit, second_factor, views
from studio.templatetags import ops_frame
from tests.support import operator as ops
from tests.support import rounds as r
from tests.test_admin_console import use_throttle
from tests.test_billing_csv import live_when_read_with_semicolons, records_read
from tests.test_frontend import PLAIN_STATIC, _audit
from tests.test_r3_dx_job import facts_text, lists_answer, not_checked_answer
from tests.test_second_factor import Authenticator, admin_client as door_client, enrolled_operator, options_of, password_step

ROOT = Path(settings.BASE_DIR)
TEMPLATES = ROOT / 'studio' / 'templates' / 'studio'
OPS_CSS = ROOT / 'studio' / 'static' / 'studio' / 'ops.css'
FRONT = ROOT.parent / 'front' / 'quillmd' / 'site' / 'index.html'
Run, Round = models.ProviderRun, models.CodingRound
# CONTRACT section T1: the class names of today's console stylesheet lane BS's billing pages may use, which ops.css keeps.
# "ttf" is no class: it is the fonts' file extension, read from the url()s of the @font-face rules S0 listed beside them,
# which ops_base.html keeps (tests/test_admin_console.py LookTests holds their four addresses).
T1_CLASSES = ('actions back bad brand button card card-head chip danger done error fields flag grid-2 hint hold inline kv '
              'label lead meta mono muted notice num ok pager run scroll secondary secret signin signout single skip stack '
              'stat stats table-card tabs topbar topnav ttf value warn').split()
NOT_A_CLASS = {'ttf'}
NAV = [('/ops/', 'Encounters'), ('/ops/answers/holds', 'Answer holds'), ('/ops/people', 'People'),
       ('/ops/workspaces', 'Workspaces'), ('/ops/spending', 'Spending'), ('/ops/billing', 'Billing'),
       ('/ops/activity', 'Activity'), ('/ops/security', 'Security keys')]
SECTIONS = {'encounters': 'Encounters', 'holds': 'Answer holds', 'people': 'People', 'workspaces': 'Workspaces',
            'spending': 'Spending', 'billing': 'Billing', 'activity': 'Activity', 'security': 'Security keys'}
# billing off (the default): no Billing entry - lane BS's pages then answer what an unknown address answers, so the menu
# draws none (G1; round 1 of the integration's refutation, INT-r1-5-2: the entry was drawn with no condition)
NAV_OFF = [entry for entry in NAV if entry != ('/ops/billing', 'Billing')]
SIGNED_IN_PAGES = ('/ops/', '/ops/answers/holds', '/ops/people', '/ops/workspaces', '/ops/spending', '/ops/activity',
                   '/ops/activity/sign-ins', '/ops/activity/reads', '/ops/security')
# The console's templates this lane owns, read by name: studio/templates/studio/ops_password.html is never opened (the
# one-time password's page, a credential page by rule), nor lane BS's billing pages and fragments.
NEVER_OPENED = {'ops_password.html'}
BS_TEMPLATES = {'ops_billing.html', 'ops_billing_account.html', 'ops_billing_card.html', 'ops_billing_line.html'}
NAV_LINK = re.compile(r'<a (?:class="sub" )?href="(/ops/[^"]*)"( aria-current="page")?>([^<]+)</a>')
# the brand of a page before the console (ops_login, ops_second_factor, ops_enrol): the console for a signed-in visitor,
# the sign-in for anyone else (round 1, OP-r1-0-1 and OP-r1-1-0)
SIGNED_IN_BRAND = '<a class="brand" href="/ops/" aria-label="CPT Studio · Operator console">'
SIGNED_OUT_BRAND = '<a class="brand" href="/login/" aria-label="CPT Studio · Operator console">'
# a sign-out form with its CSRF token, which ops_session.js reads from it (csrf()) for its ping and its sign-out: without
# one every ping is refused and the sign-out at the deadline answers 403 (round 1, OP-r1-1-2)
SIGN_OUT_WITH_TOKEN = re.compile(r'<form method="post" action="/logout/"[^>]*><input type="hidden" '
                                 r'name="csrfmiddlewaretoken" value="[^"]+">')
# the admin host's account page's Back, as release 3 drew it and release 3.1's tests/test_account.py pins it (R4-8)
CONSOLE_BACK = '<a class="meta-link" href="/ops/">Back</a>'
# the frame's sign-out form's id: "Sign out everywhere" submits that form, so ops_session.js's own submit listener tells
# every console tab of the session (round 1, OP-r1-1-3; ops_session.js is frozen, PLAN 3.9)
SIGN_OUT_ID = 'opsSignOut'
EVERYWHERE_BUTTON = (f'<button class="secondary" type="submit" form="{SIGN_OUT_ID}" formaction="/logout/everywhere">'
                     'Sign out everywhere</button>')


def text(response) -> str:
    return response.content.decode('utf-8')


def side(body) -> str:
    """The forest side of a console page: from its <aside class="side"> to its end."""
    start = body.index('<aside class="side"')
    return body[start:body.index('</aside>', start)]


def owned_templates() -> list:
    """The console templates lane OP owns, by name; none of NEVER_OPENED is ever read."""
    names = sorted(path.name for path in TEMPLATES.iterdir() if path.name.startswith('ops_') and path.suffix == '.html')
    return [name for name in names if name not in NEVER_OPENED | BS_TEMPLATES] + ['ops_account.html']


@override_settings(STORAGES=PLAIN_STATIC)
class ConsoleCase(r.CustomerCase, TestCase):
    def setUp(self):
        super().setUp()
        self.operator_user = r.f.user('platform-operator')
        models.User.objects.filter(pk=self.operator_user.pk).update(display_name='Ana Navarro')
        self.operator_user.refresh_from_db()
        self.ops = ops.admin_client(self.operator_user)
        use_throttle(self)


# --- the frame ------------------------------------------------------------------------------------------------------

class FrameTests(ConsoleCase):
    def test_every_signed_in_page_draws_the_side_the_top_bar_and_one_sign_out_form(self):
        for url in SIGNED_IN_PAGES:
            with self.subTest(url=url):
                response = self.ops.get(url)
                self.assertEqual(response.status_code, 200)
                body = text(response)
                self.assertIn('<body class="ops with-side"', body)
                menu = side(body)
                self.assertEqual([(href, label) for href, _current, label in NAV_LINK.findall(menu)], NAV_OFF)
                self.assertIn('<a class="brand" href="/ops/" aria-label="CPT Studio · Operator console">', menu)
                # one sign-out form, the one ops_session.js arms its timer on (it takes the first), inside the side
                self.assertEqual(body.count('action="/logout/"'), 1)
                self.assertIn('action="/logout/"', menu)
                # and it carries the CSRF token ops_session.js reads from it for its ping and its sign-out
                self.assertRegex(menu, SIGN_OUT_WITH_TOKEN)
                # and the id the account page's "Sign out everywhere" names to submit it (round 1, OP-r1-1-3)
                self.assertEqual(body.count(f'id="{SIGN_OUT_ID}"'), 1)
                self.assertIn(f'<form method="post" action="/logout/" id="{SIGN_OUT_ID}">', menu)
                self.assertIn('<nav class="crumbs" aria-label="Where you are">', body)
                self.assertIn('<span class="chip info">Synthetic data only</span>', body)
                # the drawer's control comes before the side and the top bar it is read by (the ~ combinator)
                self.assertLess(body.index('id="opsMenu"'), body.index('<aside class="side"'))
                self.assertLess(body.index('<aside class="side"'), body.index('<header class="topbar">'))
                self.assertIn('<label class="menu-btn button secondary" for="opsMenu">Menu</label>', body)
                self.assertIn('<label class="scrim-close" for="opsMenu" aria-hidden="true"></label>', body)
                # no inline script or handler on any page of the frame
                audit = _audit(body)
                self.assertFalse(audit.inline_script)
                self.assertEqual(audit.handlers, [])

    def test_the_operators_name_and_initials_are_in_the_side(self):
        menu = side(text(self.ops.get('/ops/')))
        self.assertIn('<span class="avatar" aria-hidden="true">AN</span>', menu)
        self.assertIn('<b>Ana Navarro</b><span>Platform operator</span>', menu)
        self.assertIn('<a href="/account/">Account and password</a>', menu)
        models.User.objects.filter(pk=self.operator_user.pk).update(display_name='')
        menu = side(text(self.ops.get('/ops/')))
        self.assertIn('<b>platform-operator</b>', menu)  # User.label(): the username when no name is given
        self.assertIn('<span class="avatar" aria-hidden="true">PO</span>', menu)

    def test_the_release_chip_reads_release_sha_never_a_written_release(self):
        release = '0123456789abcdef0123456789abcdef01234567'
        with override_settings(RELEASE_SHA=release):
            body = text(self.ops.get('/ops/'))
        self.assertIn(f'<span class="chip plain mono" title="release {release}">release 0123456789ab</span>', body)
        self.assertNotIn('release r3', body)

    def test_each_section_marks_its_own_menu_entry_and_no_other(self):
        request = RequestFactory().get('/ops/', HTTP_HOST=settings.ADMIN_HOST)
        request.user = self.operator_user
        for section, label in SECTIONS.items():
            with self.subTest(section=section), override_settings(BILLING='record'):  # Billing drawn while on
                body = render_to_string('studio/ops_base.html', {'section': section, 'release': 'x'}, request=request)
                marked = [found for _href, current, found in NAV_LINK.findall(side(body)) if current]
                self.assertEqual(marked, [label])
                self.assertEqual(body.count(' aria-current="page">'), 1)
        body = render_to_string('studio/ops_base.html', {'section': 'account', 'release': 'x'}, request=request)
        self.assertEqual(body.count(' aria-current="page">'), 0)
        # the answer holds page is the menu's "Answer holds", under Encounters
        marked = [found for _href, current, found in NAV_LINK.findall(side(text(self.ops.get('/ops/answers/holds'))))
                  if current]
        self.assertEqual(marked, ['Answer holds'])

    def test_the_billing_entry_leads_to_lane_bss_page_marked_for_its_section(self):
        # CONTRACT T1: OP's menu has Billing (/ops/billing) marked for section == 'billing'; lane BS's pages render with
        # console._context('billing', ...), which names it
        from studio import console
        self.assertEqual(console._context('billing')['section'], 'billing')
        self.assertNotIn('/ops/billing', text(self.ops.get('/ops/')))  # off: no way to an address answering 404
        with override_settings(BILLING='record'):
            self.assertIn('<a href="/ops/billing">Billing</a>', side(text(self.ops.get('/ops/'))))
        # and lane BS's pages themselves, billing on - this case has it off, where they are the unknown address (round 1,
        # INT-r1-6-4: no test rendered them, so a page marked for another section passed): each marks Billing, and
        # names its place in the trail (INT-r1-3-3: both drew the frame's default "Console" alone)
        trail = '<nav class="crumbs" aria-label="Where you are"><a href="/ops/">Console</a><i aria-hidden="true"></i>'
        with override_settings(BILLING='enforce'):
            for url, place in (('/ops/billing', '<b>Billing</b></nav>'),
                               (f'/ops/billing/{self.ws.pk}', f'<a href="/ops/billing">Billing</a><i aria-hidden="true">'
                                                               f'</i><b>{escape(self.ws.name)}</b></nav>')):
                with self.subTest(url=url):
                    response = self.ops.get(url)
                    self.assertEqual(response.status_code, 200)
                    marked = [found for _href, current, found in NAV_LINK.findall(side(text(response))) if current]
                    self.assertEqual(marked, ['Billing'])
                    self.assertIn(trail + place, text(response))

    def test_the_frame_keeps_the_blocks_lane_bss_pages_and_the_password_page_fill(self):
        source = (TEMPLATES / 'ops_base.html').read_text(encoding='utf-8')
        for block in ('title', 'head_extra', 'topbar_links', 'crumbs', 'body_class', 'content'):
            with self.subTest(block=block):
                self.assertEqual(source.count('{% block ' + block + ' %}'), 1)
        self.assertLess(source.index('</main>'), source.index('<footer class="foot">{% ama_line %}</footer>'))


class StylesheetTests(SimpleTestCase):
    def css(self) -> str:
        return OPS_CSS.read_text(encoding='utf-8')

    def test_the_stylesheet_keeps_every_class_lane_bss_pages_may_use(self):
        css = self.css()
        for name in T1_CLASSES:
            if name in NOT_A_CLASS:
                continue
            with self.subTest(name=name):
                self.assertRegex(css, rf'\.{re.escape(name)}(?![\w-])')

    def test_the_stylesheet_names_nothing_outside_the_site(self):
        css = self.css()
        self.assertNotRegex(css, r'(?i)https?:|@import|//[a-z]')
        self.assertEqual(re.findall(r'url\(', css), [])

    def test_dark_mode_follows_the_browser_until_a_choice_and_the_choice_after(self):
        css = self.css()
        self.assertIn('@media (prefers-color-scheme: dark) {\n  :root:not([data-theme="light"]) { color-scheme: dark;', css)
        self.assertIn(':root[data-theme="dark"] { color-scheme: dark;', css)
        # the two dark sides are the same tokens
        first = css[css.index(':root:not([data-theme="light"])'):]
        first = first[first.index('{') + 1:first.index('}')]
        second = css[css.index(':root[data-theme="dark"]'):]
        second = second[second.index('{') + 1:second.index('}')]
        self.assertEqual(' '.join(first.split()), ' '.join(second.split()))

    def test_the_drawer_opens_by_its_control_alone_at_860px_and_less(self):
        css = self.css()
        phone = css[css.index('@media (max-width: 860px)'):]
        for rule in ('.menu-toggle:checked ~ .side { transform: none; visibility: visible;',
                     '.menu-toggle:checked ~ .scrim-close { display: block;', '.menu-btn { display: inline-flex;',
                     'transform: translateX(-102%); visibility: hidden;'):
            with self.subTest(rule=rule):
                self.assertIn(rule, phone)
        wide, hidden = css[:css.index('@media (max-width')], '.menu-toggle, .menu-btn, .scrim-close { display: none; }'
        self.assertEqual(wide.count(hidden), 1)
        # "Menu" is a .button too, and of two rules of one weight the later holds: the one that hides it stands after
        self.assertGreater(wide.index(hidden), wide.index('\nbutton, .button { display: inline-flex;'))

    def test_the_frame_holds_one_inline_style_block_and_it_names_the_fonts_alone(self):
        source = (TEMPLATES / 'ops_base.html').read_text(encoding='utf-8')
        blocks = re.findall(r'<style>(.*?)</style>', source, re.S)
        self.assertEqual(len(blocks), 1)
        rules = [line.strip() for line in blocks[0].strip().splitlines()]
        self.assertEqual(len(rules), 4)
        self.assertTrue(all(rule.startswith('@font-face {') for rule in rules))
        self.assertIn('<link rel="stylesheet" href="{% static \'studio/ops.css\' %}">', source)

    def test_the_mark_is_the_front_pages_own(self):
        front = FRONT.read_text(encoding='utf-8')
        symbol = re.search(r'<symbol id="logoMark" viewBox="0 0 120 120">(.*?)</symbol>', front, re.S).group(1)
        self.assertEqual(re.findall(r'<path [^>]*/>', symbol),
                         [ops_frame.MARK_SQUARE, ops_frame.MARK_BAR, ops_frame.MARK_LETTER])
        self.assertNotIn(ops_frame.MARK_SQUARE, ops_frame.ops_mark(dark=True))
        self.assertIn(ops_frame.MARK_SQUARE, ops_frame.ops_mark())


class TemplatePolicyTests(SimpleTestCase):
    def test_every_console_template_obeys_the_content_security_policy(self):
        allowed = {'/static/studio/ops_session.js', '/static/studio/ops_second_factor.js'}
        names = owned_templates()
        self.assertIn('ops_base.html', names)
        self.assertNotIn('ops_password.html', names)
        styles = {}
        for name in names:
            with self.subTest(name=name):
                source = (TEMPLATES / name).read_text(encoding='utf-8')
                styles[name] = re.findall(r'(?is)<style\b[^>]*>(.*?)</style>', source)
                audit = _audit(source)
                self.assertFalse(audit.inline_script)
                self.assertEqual(audit.handlers, [])
                self.assertEqual(audit.unsafe_urls, [])
                self.assertEqual([src for src in audit.script_sources if src not in allowed and '{% static' not in src], [])
                # no style attribute: nothing a page shows can reach a style (the rules are in ops.css)
                self.assertNotRegex(source, r'\sstyle=')
                # the one outside address any console page names is the doctors' sign-in, on the sign-in page
                outside = [value for value in audit.external if value != 'https://cpt.quillmd.com/login/']
                self.assertEqual(outside, [])
                # nor does a <style> block load or name anything outside (_audit reads attributes and scripts only:
                # round 1's OP-r1-1-1): no @import, no address, no protocol-relative one, a url() only by the static tag
                # (ops_base.html's four fonts)
                for block in styles[name]:
                    self.assertNotRegex(block, r'(?i)@import|https?:|//')
                    self.assertEqual(re.findall(r'(?i)url\((?!"\{% static \')', block), [])
        # the scan reads the real blocks, so it can fail: the frame's one block with its four fonts by the static tag,
        # and the 404 page's inline rules
        self.assertEqual([len(re.findall(r'url\("\{% static \'', block)) for block in styles['ops_base.html']], [4])
        self.assertEqual(len(styles['ops_error_404.html']), 1)


# --- the pages before the console, and the 404 ----------------------------------------------------------------------

@override_settings(STORAGES=PLAIN_STATIC)
class SignInPagesTests(TestCase):
    def test_the_sign_in_page_has_its_own_layout_and_names_no_release_and_no_menu(self):
        body = text(Client(HTTP_HOST=settings.ADMIN_HOST).get('/login/'))
        self.assertIn('<body class="ops auth">', body)
        self.assertIn('<header class="auth-top"><a class="brand" href="/login/" aria-label="CPT Studio · Operator console">',
                      body)
        self.assertIn('<aside class="auth-art" aria-hidden="true">', body)
        for absent in ('<aside class="side"', 'id="opsMenu"', '<nav class="topnav"', 'action="/logout/"', 'release'):
            with self.subTest(absent=absent):
                self.assertNotIn(absent, body)
        self.assertIn('href="/static/studio/ops.css"', body)

    def test_a_signed_in_operators_pages_before_the_console_lead_back_to_it(self):
        """Round 1 (OP-r1-0-1, OP-r1-1-0): a page before the console that a signed-in operator is shown - the step-up's
        key page and its recovery code page (an act's 303 lands there when the key is no longer recent), the sign-in
        form itself, and the recovery codes setup ends on - names the console in its brand, as release 3's frame did:
        never the sign-in form, whose form, sent, ends the live session (second_factor.begin). Signed out, and at a
        sign-in's own key step (its session is anonymous: login() is not called before the key), it stays the sign-in."""
        client = ops.admin_client(r.f.user('platform-operator'))
        for address in ('/login/second-factor?next=%2Fops%2Fpeople', '/login/recovery?next=%2Fops%2Fpeople', '/login/'):
            with self.subTest(address=address):
                answer = client.get(address)
                self.assertEqual(answer.status_code, 200)
                body = text(answer)
                self.assertTrue(SIGNED_IN_BRAND in body, f'{address}: the brand does not lead to the console')
                self.assertFalse(SIGNED_OUT_BRAND in body, f'{address}: the brand leads to the sign-in form')
                if address != '/login/':  # the step-up's own sign-out form, its token with it (the sign-in form has none)
                    self.assertRegex(body, SIGN_OUT_WITH_TOKEN)
        self.assertIn('<h1 id="factor-title">Confirm with your security key</h1>',
                      text(client.get('/login/second-factor?next=%2Fops%2Fpeople')))  # the step-up, not a sign-in
        # setup's last page: the recovery codes, shown signed in (fixed failure words: the page holds the codes)
        operator = r.f.user('setup-operator')
        ops.grant(operator)
        operator.set_unusable_password()
        operator.save()
        _record, code = second_factor.issue_setup_code(operator, 'Synthetic Person')
        door = door_client()
        new = 'a new synthetic password only I know'
        door.post('/login/enrol', {'step': 'code', 'code': code, 'new_password': new, 'new_password_again': new})
        options = options_of(door, '/login/enrol/options')
        codes = door.post('/login/enrol', {'step': 'key', 'label': 'Blue key',
                                           'credential': json.dumps(Authenticator().register(options))})
        body = text(codes)
        self.assertEqual(codes.status_code, 200)
        self.assertTrue('<h1 id="enrol-title">Your recovery codes</h1>' in body, 'setup did not end on its codes')
        self.assertTrue(SIGNED_IN_BRAND in body, 'the codes page\'s brand does not lead to the console')
        self.assertFalse(SIGNED_OUT_BRAND in body, 'the codes page\'s brand leads to the sign-in form')
        self.assertTrue(SIGN_OUT_WITH_TOKEN.search(body) is not None, 'the codes page\'s sign-out form carries no token')
        # signed out, and at a sign-in's own key step, the brand is the sign-in
        self.assertIn(SIGNED_OUT_BRAND, text(Client(HTTP_HOST=settings.ADMIN_HOST).get('/login/')))
        keyed, _authenticator = enrolled_operator('keystep-operator')
        signing_in = door_client()
        first = password_step(signing_in, keyed)
        self.assertEqual((first.status_code, first['Location']), (302, '/login/second-factor'))
        page = text(signing_in.get('/login/second-factor'))
        self.assertIn('<h1 id="factor-title">Your security key</h1>', page)
        self.assertIn(SIGNED_OUT_BRAND, page)
        self.assertNotIn(SIGNED_IN_BRAND, page)


@override_settings(STORAGES=PLAIN_STATIC)
class NotFoundPageTests(r.CustomerCase, TestCase):
    def test_the_admin_hosts_404_is_the_consoles_look_and_says_nothing_of_the_address(self):
        from tests.test_r4_scaffold import template_stub_lane
        self.assertIsNone(template_stub_lane('studio/ops_error_404.html'))  # restyled: S0's marker deleted
        member = Client(HTTP_HOST=settings.ADMIN_HOST)
        member.force_login(self.reviewer)
        ops.mark_signed_in(member, door='admin')
        refused = member.get('/ops/billing')  # a console address refused to someone who may not use the console
        unknown = member.get('/no-such-page-zz/')
        anonymous = Client(HTTP_HOST=settings.ADMIN_HOST).get('/no-such-page-zz/')
        for answer in (refused, unknown, anonymous):
            self.assertEqual(answer.status_code, 404)
            self.assertEqual([used.name for used in answer.templates], ['studio/ops_error_404.html'])
        self.assertEqual(refused.content, unknown.content)
        self.assertEqual(unknown.content, anonymous.content)
        body = text(unknown)
        self.assertIn('<h1>Page not found</h1>', body)
        # it loads nothing: no script, link or source, and its inline rules import nothing and name no address (round 1,
        # OP-r1-1-1: the rules are inside a <style> block no attribute check reads)
        for absent in ('no-such-page-zz', '/ops', 'console', 'operator', 'csrfmiddlewaretoken', self.reviewer.username,
                       '<script', '<link', 'src=', '@import', 'url(', 'http'):
            with self.subTest(absent=absent):
                self.assertNotIn(absent, body.lower() if absent.islower() else body)


# --- the Encounters list ----------------------------------------------------------------------------------------------

class EncounterListTests(ConsoleCase):
    def record(self):
        return models.AccessRecord.objects.filter(view=read_audit.OPS_LIST).latest('created_at')

    def listed(self, body):
        return re.findall(r'<a href="/ops/encounters/([0-9a-f-]{36})">', body)

    def test_the_first_page_with_nothing_chosen_records_what_release_3_recorded(self):
        enc = self.done(title='Synthetic first page note')
        self.assertEqual(self.ops.get('/ops/').status_code, 200)
        row = self.record()
        self.assertEqual((row.encounter_ids, row.count, row.filters), ([str(enc.pk)], 1, {}))

    def test_the_list_is_searched_by_reference_and_narrowed_by_practice_and_state(self):
        first, second = self.done(title='Synthetic note one'), self.encounter(title='Synthetic note two')
        other = r.f.encounter(self.other_ws, self.outsider, title='Synthetic note three')
        r.f.paste(other, self.outsider)
        reference = str(first.pk)[:8]
        body = text(self.ops.get(f'/ops/?q={reference.upper()}'))  # read as the list shows it: lower case
        self.assertEqual(self.listed(body), [str(first.pk)])
        self.assertEqual(self.record().filters, {'reference': True})
        body = text(self.ops.get(f'/ops/?workspace={self.other_ws.pk}'))
        self.assertEqual(self.listed(body), [str(other.pk)])
        self.assertEqual(self.record().filters, {'workspace': str(self.other_ws.pk)})
        body = text(self.ops.get('/ops/?state=earlier'))  # no coding round: an earlier review
        self.assertEqual(sorted(self.listed(body)), sorted([str(second.pk), str(other.pk)]))
        self.assertEqual(self.record().filters, {'state': 'earlier'})
        state_ = models.Encounter.objects.get(pk=first.pk).state
        body = text(self.ops.get(f'/ops/?state={state_}&workspace={self.ws.pk}'))
        self.assertEqual(self.listed(body), [str(first.pk)])
        self.assertEqual(self.record().filters, {'workspace': str(self.ws.pk), 'state': state_})
        # an unknown state or practice narrows nothing, and is recorded as nothing chosen
        body = text(self.ops.get('/ops/?state=everything&workspace=not-a-workspace'))
        self.assertEqual(len(self.listed(body)), 3)
        self.assertEqual(self.record().filters, {})

    def test_no_content_is_searched_and_the_typed_characters_never_reach_the_record(self):
        enc = self.encounter(title='Synthetic cafe face bead note')
        models.Encounter.objects.filter(pk=enc.pk).update(title='Synthetic cafe face bead note')
        for typed in ('cafe', 'face', 'bead'):  # hexadecimal words of the title: searched as a reference, they find nothing
            with self.subTest(typed=typed):
                if str(enc.pk).startswith(typed):
                    continue
                body = text(self.ops.get(f'/ops/?q={typed}'))
                self.assertEqual(self.listed(body), [])
                self.assertIn('No document matches this choice.', body)
                row = self.record()
                self.assertEqual((row.encounter_ids, row.filters), ([], {'reference': True}))
                self.assertNotIn(typed, json.dumps([row.filters, row.reason, row.view]))
        body = text(self.ops.get('/ops/?q=Synthetic note'))  # not a reference: refused, narrowing nothing
        self.assertIn(escape(operator.REFERENCE_SEARCH_RULE), body)
        self.assertEqual(self.listed(body), [str(enc.pk)])
        row = self.record()
        self.assertEqual(row.filters, {})
        for value in models.AccessRecord.objects.values_list('filters', 'reason'):
            self.assertNotIn('Synthetic', json.dumps(value))
            self.assertNotIn('cafe', json.dumps(value))

    def test_pages_by_position_never_repeat_a_row_and_reach_every_document(self):
        made = [self.encounter(title=f'Synthetic paged note {n}') for n in range(5)]
        same = timezone.now()
        models.Encounter.objects.filter(pk__in=[enc.pk for enc in made[:3]]).update(updated_at=same)  # equal times
        seen, url = [], '/ops/'
        with mock.patch.object(operator, 'LIST_LIMIT', 2):
            for _ in range(5):
                body = text(self.ops.get(url))
                seen += self.listed(body)
                older = re.search(r'<a href="\?(before=[^"]+)">Older &rarr;</a>', body)
                if older is None:
                    break
                url = '/ops/?' + older.group(1).replace('&amp;', '&')
        self.assertEqual(len(seen), len(set(seen)))
        self.assertEqual(sorted(seen), sorted(str(enc.pk) for enc in made))
        cursors = [row.filters.get('before') for row in models.AccessRecord.objects.filter(
            view=read_audit.OPS_LIST).order_by('created_at')]
        self.assertEqual(cursors[0], None)
        self.assertTrue(all(cursors[1:]))

    def test_a_cursor_that_cannot_be_read_shows_nothing_and_offers_the_start(self):
        self.done(title='Synthetic cursor note')
        body = text(self.ops.get('/ops/?before=not-a-cursor'))
        self.assertEqual(self.listed(body), [])
        self.assertIn('<a href="?">&larr; Newest</a>', body)
        self.assertEqual(self.record().encounter_ids, [])

    def test_the_document_total_is_the_consoles_reading_against_the_limit(self):
        enc = self.done(title='Synthetic total note')
        runs = list(Run.objects.filter(encounter=enc))
        known = sum((jobs.run_cost(run) for run in runs), Decimal(0))
        body = text(self.ops.get('/ops/'))
        from studio.console import dollars
        self.assertIn(f'<td class="num mono">{dollars(known)}<meter min="0" max="25" value="', body)
        meter = re.search(r'<meter min="0" max="25" value="([0-9.]+)"', body)
        self.assertEqual(Decimal(meter.group(1)), known)
        Run.objects.filter(pk=runs[0].pk).update(state=Run.UNKNOWN, scope={**runs[0].scope, 'worst_usd': '9.500000'})
        rest = sum((jobs.run_cost(run) for run in runs[1:]), Decimal(0))
        body = text(self.ops.get('/ops/'))
        self.assertIn(f'{dollars(rest)} <span class="flag warn">+ up to 9.50</span>', body)
        meter = re.search(r'<meter min="0" max="25" value="([0-9.]+)"', body)
        self.assertEqual(Decimal(meter.group(1)), rest + Decimal('9.5'))


# --- the admin host's account page ----------------------------------------------------------------------------------

@override_settings(STORAGES=PLAIN_STATIC)
class AccountPageTests(ConsoleCase):
    def test_the_admin_hosts_account_page_is_the_consoles_with_the_same_form(self):
        response = self.ops.get('/account/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual([used.name for used in response.templates][:2], ['studio/ops_account.html', 'studio/ops_base.html'])
        body = text(response)
        for fragment in ('name="current_password"', 'name="new_password"', 'name="new_password_again"',
                         'action="/logout/everywhere"', 'id="everywhereForm"', 'id="passwordForm"',
                         f'(at least {settings.PASSWORD_MIN_LENGTH} characters)',
                         'The console asks for your security key again before the change.',
                         'Signed in as <span class="mono">platform-operator</span>, platform operator.',
                         CONSOLE_BACK,
                         f'You are signed out after {settings.SESSION_IDLE_OPERATOR_SECONDS // 60} minutes without activity'):
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, body)
        self.assertEqual(body.count('action="/logout/"'), 1)  # the frame's one sign-out form, the timer's
        self.assertIn('src="/static/studio/ops_session.js"', body)
        self.assertNotIn('session_news.js', body)  # the doctors' app tabs' script: no doctors' tab on this host
        self.assertEqual(body.count(' aria-current="page">'), 0)

    def test_the_doctors_host_keeps_its_own_account_page(self):
        member = Client()
        member.force_login(self.reviewer)
        response = member.get('/account/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual([used.name for used in response.templates], ['studio/account_security.html'])

    def test_a_required_change_says_so_and_offers_no_way_back(self):
        models.User.objects.filter(pk=self.operator_user.pk).update(password_change_required_at=timezone.now())
        body = text(self.ops.get('/account/?required=1'))
        self.assertIn('Choose your own password.', body)
        self.assertIn('id="requiredNotice"', body)
        self.assertNotIn(CONSOLE_BACK, body)
        self.assertNotIn('>Back</a>', body)  # no Back of any look while the change is required

    def test_a_required_change_draws_no_link_the_gate_answers_with_this_page(self):
        # R4-8 after the joins (round 1 of the integration's refutation, INT-r1-3-0): while a change is required the
        # gate answers every console address with this page, so the frame draws no link to one - not the brand, the
        # menu, the crumb nor the Account link - as release 3.1's account page drew none; the one sign-out form stays
        hrefs = re.compile(r'<a\b[^>]*\bhref="([^"]*)"')
        models.User.objects.filter(pk=self.operator_user.pk).update(password_change_required_at=timezone.now())
        body = text(self.ops.get('/account/?required=1'))
        self.assertEqual(hrefs.findall(body), ['#main'])  # the skip link alone
        self.assertEqual(body.count(f'id="{SIGN_OUT_ID}"'), 1)
        self.assertEqual(body.count('action="/logout/"'), 1)
        self.assertIn(EVERYWHERE_BUTTON, body)
        refused = self.ops.post('/account/', {'current_password': 'wrong', 'new_password': 'x' * 20,
                                              'new_password_again': 'x' * 20})
        self.assertEqual(refused.status_code, 400)
        self.assertEqual(hrefs.findall(text(refused)), ['#main'])
        # once nothing is required: the brand, the menu, the crumb, the Account link and Back again
        models.User.objects.filter(pk=self.operator_user.pk).update(password_change_required_at=None)
        body = text(self.ops.get('/account/?done=changed'))
        for drawn in (SIGNED_IN_BRAND, '<nav class="topnav" aria-label="Console">', '<a href="/ops/">Console</a>',
                      '<a href="/account/">Account and password</a>'):
            self.assertIn(drawn, body)
        self.assertEqual(body.count(CONSOLE_BACK), 1)

    def test_the_frame_looks_up_nothing_a_page_does_not_have(self):
        # the frame serves every console page, and a failed lookup is logged at DEBUG with the page's whole context -
        # the password page's holds the password staff set: the frame reads the request's user, never a page's name
        import logging
        with self.assertLogs('django.template', level='DEBUG') as captured:
            logging.getLogger('django.template').debug('marker')
            self.ops.get('/ops/people')
            self.ops.get('/account/?done=changed')
            models.User.objects.filter(pk=self.operator_user.pk).update(password_change_required_at=timezone.now())
            self.ops.get('/account/?required=1')
        self.assertFalse([line for line in captured.output if 'Failed lookup' in line],
                         [line[:160] for line in captured.output])

    def test_sign_out_everywhere_submits_the_frames_form_so_every_console_tab_is_told(self):
        """Round 1 (OP-r1-1-3): ops_session.js tells this browser's other console tabs the session ended when the page's
        first form[action="/logout/"] - the frame's - is submitted (its own submit listener; the file is frozen). Sign
        out everywhere had a form of its own, so the other tabs heard nothing and kept an open document on screen until
        their next ping. Its button now submits the frame's form to /logout/everywhere (form= and formaction=): the same
        listener tells every tab, and without script the browser posts the frame form's token there. Its form owner is
        read here by the HTML rule (a form= attribute names the form's id); a browser run of exactly these two attributes
        is the round's verifier's (REPAIR.md)."""
        body = text(self.ops.get('/account/'))
        self.assertEqual(body.count(EVERYWHERE_BUTTON), 1)
        owner = re.findall(rf'<form\b([^>]*\bid="{SIGN_OUT_ID}"[^>]*)>', body)
        self.assertEqual(len(owner), 1)
        self.assertIn('method="post"', owner[0])
        self.assertIn('action="/logout/"', owner[0])
        first = next(attrs for attrs in re.findall(r'<form\b([^>]*)>', body) if 'action="/logout/"' in attrs)
        self.assertEqual(first, owner[0])  # the one ops_session.js listens on (querySelector takes the first)
        # the server: the frame form's own token, posted from the console's own origin to /logout/everywhere, ends every
        # session of the account - this one and another
        elsewhere = ops.admin_client(self.operator_user)
        self.assertEqual(elsewhere.get('/ops/').status_code, 200)
        strict = ops.admin_client(self.operator_user, enforce_csrf_checks=True)
        token = re.search(rf'<form method="post" action="/logout/" id="{SIGN_OUT_ID}"><input type="hidden" '
                          r'name="csrfmiddlewaretoken" value="([^"]+)">', text(strict.get('/account/'))).group(1)
        answer = strict.post('/logout/everywhere', {'csrfmiddlewaretoken': token},
                             HTTP_ORIGIN=f'http://{settings.ADMIN_HOST}')
        self.assertEqual((answer.status_code, answer['Location']), (302, '/login/'))
        for client in (strict, elsewhere):
            self.assertEqual(client.get('/ops/').status_code, 302)

    def test_back_is_release_3s_own_link_on_the_page_and_its_confirmation(self):
        """Round 1 (OP-r1-0-0) and the lead's R4-8: release 3.1's tests/test_account.py pins the admin host's Back as
        release 3 drew it - '<a class="meta-link" href="/ops/">Back</a>', on the page and on its confirmation - and
        stays green unmodified at the join. The design is silent on Back, so today's is kept (R4-6 (2)); this page
        draws it in the console's frame, with ops.css's rule for it."""
        for address in ('/account/', '/account/?done=changed'):
            with self.subTest(address=address):
                body = text(self.ops.get(address))
                self.assertEqual(body.count(CONSOLE_BACK), 1)
                self.assertEqual(body.count('>Back</a>'), 1)
        self.assertIn(escape(views.CHANGED), text(self.ops.get('/account/?done=changed')))  # the confirmation itself
        self.assertRegex(OPS_CSS.read_text(encoding='utf-8'), r'\.meta-link(?![\w-])')


# --- Spending: the range, the chart, the cost of one upload, the CSV, average_document_cost ---------------------------

class SpendingRangeTests(ConsoleCase):
    def age(self, encounter, days):
        moment = timezone.now() - timezone.timedelta(days=days)
        Run.objects.filter(encounter=encounter).update(created_at=moment, started_at=moment)

    def test_the_range_sets_the_first_tile_the_chart_and_by_day_and_the_rest_stay_since_the_start(self):
        from studio import console
        recent, old = self.done(title='Synthetic recent note'), self.done(title='Synthetic old note')
        self.age(old, 45)
        default = console.spending()
        self.assertEqual(default, console.spending(range_='30d'))
        self.assertEqual(default['recent']['runs'], Run.objects.filter(encounter=recent).count())
        wide = console.spending(range_='90d')
        self.assertEqual(wide['recent']['runs'], Run.objects.filter(sent=True).count())
        self.assertEqual(console.spending(range_='all')['recent'], wide['recent'])
        self.assertEqual(console.spending(range_='7d')['recent']['runs'], default['recent']['runs'])
        for figures in (default, wide):  # By workspace and By document read since the start
            self.assertEqual({row['encounter'].pk for row in figures['documents']}, {recent.pk, old.pk})
        self.assertEqual(len(default['chart']['bars']), 30)
        self.assertEqual(len(console.spending(range_='7d')['chart']['bars']), 7)
        self.assertEqual(len(wide['chart']['bars']), 90)
        # the page asked with no range records what release 3 recorded; with one, the range
        self.ops.get('/ops/spending')
        self.ops.get('/ops/spending?range=90d')
        self.ops.get('/ops/spending?range=everything')  # an unknown range is the default, recorded as asked for none
        rows = list(models.AccessRecord.objects.filter(view=read_audit.OPS_SPENDING).order_by('created_at'))
        self.assertEqual([row.filters for row in rows], [{}, {'range': '90d'}, {'range': '30d'}])

    def test_the_chart_is_inline_svg_a_bar_a_day_its_height_the_days_known_cost(self):
        self.done(title='Synthetic charted note')
        body = text(self.ops.get('/ops/spending?range=7d'))
        figure = body[body.index('<figure class="card chart"'):body.index('</figure>')]
        bars = re.findall(r'<rect class="bar( unpriced)?" x="(\d+)" y="([0-9.]+)" width="10" height="([0-9.]+)">', figure)
        self.assertEqual(len(bars), 7)
        self.assertEqual(Decimal(bars[-1][3]), Decimal(100))  # today is the highest (the only) day
        self.assertTrue(all(Decimal(height) == 0 for _u, _x, _y, height in bars[:-1]))
        self.assertIn('<svg viewBox="0 0 82 100" preserveAspectRatio="none" role="img"', figure)
        self.assertNotIn('<script', figure)
        self.assertIn('<nav class="range" aria-label="Range">', body)
        self.assertIn('<a href="?range=7d" aria-current="true">7 days</a>', body)
        self.assertEqual(body.count(' aria-current="page">'), 1)  # the menu's alone

    def test_the_cost_of_one_upload_is_a_true_median_over_rounds_with_every_run_priced(self):
        from studio import console, spend
        documents = [self.done(title=f'Synthetic median note {n}') for n in range(3)]
        costs = [sum((jobs.run_cost(run) for run in Run.objects.filter(encounter=enc)), Decimal(0)) for enc in documents]
        figures = console.spending()['upload']
        self.assertEqual(figures['first_pass']['count'], 3)
        self.assertEqual(figures['first_pass']['median'], console.dollars(sorted(costs)[1]))
        self.assertEqual(figures['first_pass']['low'], console.dollars(min(costs)))
        self.assertEqual(figures['first_pass']['high'], console.dollars(max(costs)))
        self.assertEqual(figures['document']['count'], 3)
        # a round with a run of unknown cost leaves its round and its document out, never counted as less
        run = Run.objects.filter(encounter=documents[0]).first()
        Run.objects.filter(pk=run.pk).update(state=Run.UNKNOWN)
        figures = console.spending()['upload']
        self.assertEqual((figures['first_pass']['count'], figures['left_out'], figures['documents_left_out']), (2, 1, 1))
        self.assertEqual(spend.median([Decimal(1), Decimal(4), Decimal(2), Decimal(10)]), Decimal(3))  # (2 + 4) / 2
        self.assertEqual(spend.median([Decimal(5), Decimal(1), Decimal(3)]), Decimal(3))
        self.assertIsNone(spend.median([]))

    def test_average_document_cost_is_the_mean_of_the_documents_whose_runs_are_all_priced(self):
        from studio import spend
        self.assertIsNone(spend.average_document_cost(30))
        first, second = self.done(title='Synthetic mean one'), self.done(title='Synthetic mean two')
        cost = {enc.pk: sum((jobs.run_cost(run) for run in Run.objects.filter(encounter=enc)), Decimal(0))
                for enc in (first, second)}
        expected = ((cost[first.pk] + cost[second.pk]) / 2).quantize(Decimal('0.000001'))
        self.assertEqual(spend.average_document_cost(30), expected)
        self.age(second, 45)
        self.assertEqual(spend.average_document_cost(30), cost[first.pk].quantize(Decimal('0.000001')))
        self.assertEqual(spend.average_document_cost(90), expected)
        run = Run.objects.filter(encounter=first).first()
        Run.objects.filter(pk=run.pk).update(state=Run.UNKNOWN)
        self.assertIsNone(spend.average_document_cost(30))  # its one document has a run of unknown cost: none given
        for days in (0, -1, 1.5, '30', True):
            with self.subTest(days=days), self.assertRaises(ValueError):
                spend.average_document_cost(days)

    def test_the_csv_is_the_pages_figures_recorded_before_it_is_built_and_every_cell_inert(self):
        from studio import console
        enc = self.done(title='Synthetic exported note')
        models.Workspace.objects.filter(pk=self.ws.pk).update(name='=HYPERLINK practice')
        response = self.ops.get('/ops/spending/export.csv?range=7d')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'text/csv; charset=utf-8')
        self.assertRegex(response['Content-Disposition'], r'^attachment; filename="cpt-studio-spending-7d-\d{4}-\d{2}-\d{2}\.csv"$')
        lines = response.content.decode('utf-8').split('\r\n')
        self.assertEqual(next(csv.reader([lines[0]])), list(console.SPENDING_CSV_HEADER))
        self.assertEqual(lines[0], 'Section,Day,Workspace,Document,Runs,"Cost (USD, estimated)",Not priced,At most (USD)')
        self.assertTrue(lines[1].startswith('Range 7 days,,,,'))
        self.assertIn(f"Document,,'=HYPERLINK practice,{str(enc.pk)[:8]},", response.content.decode('utf-8'))
        self.assertNotIn('Synthetic exported note', response.content.decode('utf-8'))
        row = models.AccessRecord.objects.get(view=read_audit.OPS_SPENDING)
        self.assertEqual((row.encounter_ids, row.filters), ([str(enc.pk)], {'range': '7d', 'format': 'csv'}))
        # lane BS's rule, billing_api.neutral, the billing files' (round 1 of the integration's refutation, INT-r1-2-1:
        # the first character alone let a formula through after a ';' or leading white space): the cell on one line,
        # so a tab or a carriage return becomes a space - the two rows moved on purpose, as BS-r3-2-0 moved its own
        for value, cell in (('=1+1', "'=1+1"), ('+1', "'+1"), ('-2', "'-2"), ('@x', "'@x"), ('\tx', ' x'),
                            ('\rx', ' x'), ('\t=1+1', "' =1+1"), (' =1+2 Clinic', "' =1+2 Clinic"),
                            ('Acme Clinic;=1+2;', "Acme Clinic;'=1+2;'"), ('Acme; @SUM(1+2)', "Acme; '@SUM(1+2)"),
                            ('Acme\n=1+2;', "Acme =1+2;'"), ('Plain', 'Plain'), (3, '3'), (None, '')):
            with self.subTest(value=value):
                self.assertEqual(console.csv_cell(value), cell)
        # a workspace name manage.py provision stores as given (the console's form refuses ';'): inert read with ';'
        for name in ('Acme Clinic;=1+2;', 'Acme; @SUM(1+2)', 'Acme\n=1+2;'):
            with self.subTest(name=name):
                models.Workspace.objects.filter(pk=self.ws.pk).update(name=name)
                body = self.ops.get('/ops/spending/export.csv?range=7d').content.decode('utf-8')
                self.assertEqual(live_when_read_with_semicolons(body), [])
                self.assertEqual(records_read(body, ';'), records_read(body, ','))
        # a read that cannot be recorded serves nothing
        with mock.patch.object(read_audit, 'record', side_effect=read_audit.NotRecorded()):
            refused = self.ops.get('/ops/spending/export.csv')
        self.assertEqual((refused.status_code, refused.content.decode()), (503, read_audit.NOT_RECORDED))


# --- People and Activity: their searches ---------------------------------------------------------------------------

class PeopleSearchTests(ConsoleCase):
    def test_the_people_list_is_narrowed_by_words_and_a_practice_and_nothing_is_recorded(self):
        models.User.objects.filter(pk=self.viewer.pk).update(display_name='Dr. Maya Rivera')
        before = models.AccessRecord.objects.count()
        body = text(self.ops.get('/ops/people?q=maya  rivera'))
        self.assertIn('Dr. Maya Rivera', body)
        self.assertNotIn(self.reviewer.username, body.split('<h2 id="operators-title">')[0].split('Workspace members')[1])
        body = text(self.ops.get(f'/ops/people?workspace={self.other_ws.pk}'))
        members = body.split('<h2 id="operators-title">')[0].split('Workspace members')[1]
        self.assertIn(self.outsider.username, members)
        self.assertNotIn(self.reviewer.username, members)
        self.assertIn('memberships shown for this choice', members)
        self.assertEqual(models.AccessRecord.objects.count(), before)


class ActivitySearchTests(ConsoleCase):
    def record(self):
        return models.AccessRecord.objects.filter(view=read_audit.OPS_ACTIVITY).latest('created_at')

    def test_the_search_reads_a_person_a_reference_or_a_day_and_records_search_true_only(self):
        enc = self.done(title='Synthetic activity note')
        events = models.AuditEvent.objects.filter(encounter=enc)
        self.assertTrue(events.exists())
        reference = str(enc.pk)[:8]
        body = text(self.ops.get(f'/ops/activity?q={reference}'))
        self.assertEqual(set(re.findall(r'<a class="mono" href="/ops/encounters/([0-9a-f-]{36})">', body)), {str(enc.pk)})
        self.assertEqual(self.record().filters, {'workspace': None, 'kind': None, 'before': None, 'search': True})
        self.assertNotIn(reference, json.dumps(self.record().filters))
        body = text(self.ops.get(f'/ops/activity?q={self.reviewer.username}'))
        self.assertIn(self.reviewer.username, body)
        day = timezone.now().astimezone(dt_timezone.utc).date().isoformat()
        self.assertIn(reference, text(self.ops.get(f'/ops/activity?q={day}')))
        self.assertNotIn(reference, text(self.ops.get('/ops/activity?q=1999-01-01')))
        self.ops.get('/ops/activity')  # no search: release 3's filters
        self.assertEqual(self.record().filters, {'workspace': None, 'kind': None, 'before': None})
        # no document's content is searched: a word of its title finds none of its events
        body = text(self.ops.get('/ops/activity?q=Synthetic activity note'))
        self.assertNotIn(reference, body.split('<tbody>')[1])
        self.assertEqual(self.record().encounter_ids, [])

    def test_a_billing_events_values_show_beside_it_and_no_other_events_data_changes(self):
        from studio import audit, console
        audit.record(self.ws, 'billing.bonus_given', actor=self.operator_user, amount_cents=1600, reason='goodwill',
                     note=True, requested_by='Synthetic contact, ticket 77')
        audit.record(self.ws, 'operator.role_changed', actor=self.operator_user, amount_cents=99, reason='not shown',
                     requested_by='Synthetic contact')
        body = text(self.ops.get('/ops/activity?kind=billing'))
        self.assertIn('Operator gave a bonus', body)
        self.assertIn('requested_by Synthetic contact, ticket 77 · amount_cents 1600 · reason goodwill · note True', body)
        described = console.describe(models.AuditEvent.objects.get(event='operator.role_changed'))
        self.assertEqual(described['details'], 'requested_by Synthetic contact')


# --- the document page: the document total, the diagnoses ---------------------------------------------------------

def open_content(client, encounter):
    return client.post(f'/ops/encounters/{encounter.pk}/content', {'reason': 'support_request', 'reference': 'SR-2026-1'})


class DocumentPageTests(ConsoleCase):
    DIAGNOSES = [r.diagnosis_row('D1', 'Z12.11', 'ready'), r.diagnosis_row('D2', 'K63.5', 'needs_review', agrees=False),
                 r.diagnosis_row('E1', 'K57.30', 'needs_review', listed_by='checker')]

    def test_the_document_total_counts_runs_of_unknown_cost_at_their_worst_case_as_the_limit_does(self):
        from studio.console import dollars
        enc = self.done(title='Synthetic total card note')
        runs = list(Run.objects.filter(encounter=enc))
        known = sum((jobs.run_cost(run) for run in runs), Decimal(0))
        body = text(self.ops.get(f'/ops/encounters/{enc.pk}'))
        card = body[body.index('<section class="card" aria-labelledby="total-title">'):]
        card = card[:card.index('</section>')]
        self.assertIn(f'Known cost of this version\'s coding requests: ${dollars(known)} <span class="muted mono">(exactly '
                      f'{known.quantize(Decimal("0.000001"))})</span>.', card)
        self.assertIn(f'<span class="chip">${dollars(known)} of $25.00</span>', card)
        Run.objects.filter(pk=runs[0].pk).update(state=Run.UNKNOWN, scope={**runs[0].scope, 'worst_usd': '20.000000'})
        rest = sum((jobs.run_cost(run) for run in runs[1:]), Decimal(0))
        body = text(self.ops.get(f'/ops/encounters/{enc.pk}'))
        card = body[body.index('aria-labelledby="total-title"'):]
        card = card[:card.index('</section>')]
        self.assertIn('1 run of unknown cost counted at their worst case, up to $20.00 more', card)
        self.assertIn(f'${dollars(rest + 20)} of $25.00', card)
        # the limit's own reading agrees: what the revision has spent, counting the unknown run at its worst case
        self.assertEqual(jobs.spent_usd(enc.current_revision), rest + 20)
        Run.objects.filter(pk=runs[0].pk).update(scope={**runs[0].scope, 'worst_usd': '30.000000'})
        body = text(self.ops.get(f'/ops/encounters/{enc.pk}'))
        self.assertIn('<span class="chip bad">', body[body.index('aria-labelledby="total-title"'):])
        meter = re.search(r'<meter min="0" max="25" value="([0-9.]+)"', body[body.index('aria-labelledby="total-title"'):])
        self.assertEqual(Decimal(meter.group(1)), Decimal(25))  # the meter stops at the limit; the words say the sum
        # the round card's own cost and the cost pins stay the round's (tests/test_admin_console.py RefutationRoundThree)
        self.assertNotIn('run(s) with no known cost yet', card)

    def test_the_round_card_counts_diagnoses_with_the_content_closed_and_the_table_shows_them_only_open(self):
        enc = self.encounter(title='Synthetic diagnoses note')
        r.write_round(enc, codes=[r.row('45385', 'ready')], diagnoses=self.DIAGNOSES)
        closed = text(self.ops.get(f'/ops/encounters/{enc.pk}'))
        self.assertIn('1 code line(s) · 3 diagnosis lines · 0 question(s)', closed)
        for content in ('Diagnoses (ICD-10-CM)', 'Z12.11', 'K63.5', 'K57.30', r.synthetic_fact('Z12.11')['text']):
            with self.subTest(closed=content):
                self.assertNotIn(content, closed)
        open_content(self.ops, enc)
        opened = text(self.ops.get(f'/ops/encounters/{enc.pk}'))
        table = opened[opened.index('<h3>Diagnoses (ICD-10-CM)</h3>'):]
        table = table[:table.index('</table>')]
        rows = re.findall(r'<tr><td class="mono">(\w+)</td><td class="mono">([A-L-])</td><td class="mono">([\w.]+)</td>', table)
        self.assertEqual(rows, [('D1', 'A', 'Z12.11'), ('D2', 'B', 'K63.5'), ('E1', 'C', 'K57.30')])
        self.assertIn('<span class="flag ok">agrees</span>', table)
        self.assertIn('<span class="flag bad">disagrees</span>', table)
        self.assertIn('<span class="muted">listed by the checker</span>', table)
        self.assertIn(escape(r.synthetic_fact('Z12.11')['text']), table)
        # the stored round is read as it is, never changed
        self.assertEqual(Round.objects.get(encounter=enc).diagnoses, self.DIAGNOSES)

    def test_a_round_coded_with_icd10_off_says_so_and_one_that_found_none_says_that(self):
        off = self.encounter(title='Synthetic icd off note')
        r.write_round(off, codes=[r.row('45385', 'ready')])
        self.assertIn('1 code line(s) · diagnoses not listed (ICD-10-CM off) · 0 question(s)',
                      text(self.ops.get(f'/ops/encounters/{off.pk}')))
        none = self.encounter(title='Synthetic icd none note')
        r.write_round(none, codes=[r.row('45385', 'ready')], diagnoses=[])
        open_content(self.ops, none)
        body = text(self.ops.get(f'/ops/encounters/{none.pk}'))
        self.assertIn('0 diagnosis lines', body)
        self.assertIn('This coding review listed no diagnoses.', body)

    def card(self, encounter):
        found = re.findall(r'<tr><th>Codes and questions</th><td>(.*?)</td></tr>',
                           text(self.ops.get(f'/ops/encounters/{encounter.pk}')))
        self.assertEqual(len(found), 1)
        return found[0]

    def diagnoses_section(self, encounter):
        """The Diagnoses (ICD-10-CM) part of the document page with its content open, or None when it is not drawn."""
        open_content(self.ops, encounter)
        body = text(self.ops.get(f'/ops/encounters/{encounter.pk}'))
        if '<h3>Diagnoses (ICD-10-CM)</h3>' not in body:
            return None
        part = body[body.index('<h3>Diagnoses (ICD-10-CM)</h3>'):]
        return part[:part.index('<details>')]

    @override_settings(ICD10='on', AUTO_ANSWER='off', FEATURE_SPECIALTIES=('all',))
    def test_a_round_made_with_icd10_on_that_is_not_done_is_never_called_off(self):
        """Round 1 (OP-r1-0-2): studio.jobs writes a round's diagnoses with its codes, once the round is done, so a round
        made with ICD-10-CM on that is queued, failed or stopped stores no list. Its card says the round is not done -
        never "ICD-10-CM off" - by the mode the round was made with (customer.round_icd10_mode, which the practice's page
        and reports read), and with the content open its Diagnoses section says so. The rounds are made by the real
        start_round, the real stage's failure (a fake coder: nothing is sent) and the real Stop; "off" is said for a
        round made with ICD-10-CM off alone, and a done round shows its count."""
        for name, effect in (('_icd10_check', lists_answer), ('_icd10_not_checked', not_checked_answer),
                             ('_icd10_installed', lambda: True), ('_icd10_facts', facts_text)):
            patcher = mock.patch.object(jobs, name, side_effect=effect)
            patcher.start()
            self.addCleanup(patcher.stop)
        not_done = '0 code line(s) · diagnoses not listed (the round is not done) · 0 question(s)'
        # each run_next runs while its encounter's job alone is queued (claim_next takes the oldest)
        failed = self.started(title='Synthetic icd failed note')
        self.use(r.f.FakeCoder(reader=r.f.succeeded(r.f.message([r.f.text_block('Synthetic text, no fenced result.')]))))
        self.run_next()
        done = self.started(title='Synthetic icd done note', service_date='2026-10-05')
        self.use(r.f.FakeCoder(reader=r.f.succeeded(r.dx_reader_message(r.READER_DX)),
                               checker=r.f.succeeded(r.dx_checker_message(r.CHECKER_DX))))
        self.run_next()
        stopped = self.started(title='Synthetic icd stopped note')
        jobs.stop_encounter(stopped, self.reviewer)
        queued = self.started(title='Synthetic icd queued note')
        for label, enc, state_ in (('failed', failed, Round.FAILED), ('stopped', stopped, Round.CANCELLED),
                                   ('queued', queued, Round.QUEUED)):
            with self.subTest(round=label):
                round_ = Round.objects.get(encounter=enc)
                self.assertEqual((round_.state, jobs.round_icd10(round_), round_.diagnoses), (state_, 'on', None))
                self.assertEqual(self.card(enc), not_done)
                section = self.diagnoses_section(enc)
                self.assertIsNotNone(section)
                self.assertIn('No diagnoses: the round is not done.', section)
        with override_settings(ICD10='checker'):
            checker = self.started(title='Synthetic icd checker note')
        self.assertEqual(jobs.round_icd10(Round.objects.get(encounter=checker)), 'checker')
        self.assertEqual(self.card(checker), not_done)
        # the controls: a round made with ICD-10-CM off still says off, and shows no Diagnoses section
        with override_settings(ICD10='off'):
            off = self.started(title='Synthetic icd off queued note')
        self.assertIsNone(jobs.round_icd10(Round.objects.get(encounter=off)))
        self.assertEqual(self.card(off), '0 code line(s) · diagnoses not listed (ICD-10-CM off) · 0 question(s)')
        self.assertIsNone(self.diagnoses_section(off))
        # and a round coded with ICD-10-CM on through the real stage shows its count and its table
        self.assertEqual(Round.objects.get(encounter=done).state, Round.DONE)
        self.assertEqual(self.card(done), '2 code line(s) · 3 diagnosis lines · 1 question(s)')
        section = self.diagnoses_section(done)
        self.assertIn('<td class="mono">Z12.11</td>', section)
        self.assertNotIn('the round is not done', section)


# --- what the design leaves out stays (MA section 7; R4-6 (2): no capability is lost) ---------------------------------

class KeptCapabilityTests(SimpleTestCase):
    """Every part of today's console the design leaves out (map-admin.md section 7) is still drawn, by its own words."""
    KEPT = {
        'ops_index.html': ('of {{ total }} shown', '<th>Created</th>', '<a href="/ops/encounters/{{ item.run.encounter_id }}">',
                           '({{ item.purpose_label }})', 'Release every standing hold'),
        'ops_encounter.html': ('<tr><th>Updated</th>', '<tr><th>Revision</th>', 'Converted PDF read', 'The original Word file',
                               'Saved as encounter-', '<tr><th>Practice values</th>', '<tr><th>File name</th>',
                               '<h3>Questions</h3>', '<h3>Documentation problems</h3>', 'Reviews that belong to no line',
                               'Question ids that name no question', 'Question ids both the reader and the checker defined',
                               "'s whole answer</summary>", 'The request as stored', '<tr><th>Error</th>',
                               '<tr><th>Reconciled</th>', '<h2>Decisions</h2>', '<h2>Answers</h2>',
                               'Retry waits for the reconciliation', 'hold(s) stand', 'Record the reconciliation',
                               'Open the content'),
        'ops_answer_holds.html': ('Standing answer holds', 'Release every answer hold', 'Withdraw them now',
                                  'Of them withdrawn', 'A release reinstates no withdrawn found answer.'),
        'ops_people.html': ('Accounts with no workspace', '<th>Operator since</th>', 'automated account: holds no operator power'),
        'ops_workspaces.html': ('<th>Closed</th>', 'Latin letters (é, ñ and the other Western European accents included)'),
        'ops_spending.html': ('<th class="num">Not priced</th>', 'run{{ recent.runs|pluralize }}', '{{ exact_total }}',
                              'earlier request{{ other_runs|pluralize }}'),
        'ops_activity.html': ('<button type="submit" class="secondary">Show</button>', 'Nobody is locked out.',
                              'a name that is no account', '{{ row.event.event }}', '<span class="flag">destroyed</span>',
                              'That page address could not be read.'),
        'ops_activity_reads.html': ('<th>From</th>', 'sign-in {{ item.row.sign_in_ref }}'),
        'ops_second_factor.html': ('<noscript>', 'Use a recovery code instead', 'attempt{{ attempts_left|pluralize }} left'),
        'ops_enrol.html': ('Name of the key', 'New password again', '<noscript>'),
        'ops_security.html': ('Name of the key', 'The last key cannot be removed'),
        'ops_account.html': ('New password again',),
    }

    def test_every_part_the_design_leaves_out_is_still_drawn(self):
        for name, parts in self.KEPT.items():
            source = (TEMPLATES / name).read_text(encoding='utf-8')
            for part in parts:
                with self.subTest(name=name, part=part):
                    self.assertIn(part, source)

    def test_the_content_gate_and_its_four_reasons_are_todays(self):
        source = (TEMPLATES / 'ops_encounter.html').read_text(encoding='utf-8')
        self.assertIn('<option value="">Choose a reason</option>', source)
        self.assertEqual(list(operator.CONTENT_REASONS), ['support_request', 'failed_processing', 'security_investigation',
                                                          'practice_check'])


# --- billing off: the frame and the slots add nothing (G1) ------------------------------------------------------------

class BillingOffTests(ConsoleCase):
    def test_with_billing_off_the_workspace_and_document_pages_draw_no_billing_and_record_as_before(self):
        from studio import billing
        self.assertFalse(billing.enabled())
        enc = self.done(title='Synthetic billing off note')
        workspace = text(self.ops.get(f'/ops/workspaces/{self.ws.pk}'))
        document = text(self.ops.get(f'/ops/encounters/{enc.pk}'))
        for body in (workspace, document):
            main = body[body.index('<main id="main">'):body.index('</main>')]
            self.assertNotIn('Charged to the practice', main)
            self.assertNotIn('Billing', main)
        self.assertEqual(sorted(models.AccessRecord.objects.values_list('view', flat=True)),
                         sorted([read_audit.OPS_WORKSPACE, read_audit.OPS_DETAIL]))
        # each fragment is included once, in its place (CONTRACT T2, T3)
        source = (TEMPLATES / 'ops_workspace.html').read_text(encoding='utf-8')
        self.assertEqual(source.count('{% include "studio/ops_billing_card.html" %}'), 1)
        source = (TEMPLATES / 'ops_encounter.html').read_text(encoding='utf-8')
        self.assertEqual(source.count('{% include "studio/ops_billing_line.html" %}'), 1)
        table = source[source.index('<table class="kv">'):source.index('</table>')]
        self.assertIn('{% include "studio/ops_billing_line.html" %}', table)

    def test_with_billing_off_no_console_page_names_a_billing_address_and_with_it_on_the_menu_has_billing(self):
        # G1 (round 1, INT-r1-5-2): while billing is off /ops/billing answers what an unknown address answers, so
        # neither the menu nor the Spending page's lead links to it; while it is on, both do
        for url in SIGNED_IN_PAGES:
            with self.subTest(url=url, billing='off'):
                body = text(self.ops.get(url))
                self.assertNotIn('/ops/billing', body)
                self.assertEqual([(href, label) for href, _current, label in NAV_LINK.findall(side(body))], NAV_OFF)
        self.assertEqual(self.ops.get('/ops/billing').status_code, 404)
        for mode in ('record', 'enforce'):
            with override_settings(BILLING=mode):
                for url in SIGNED_IN_PAGES:
                    with self.subTest(url=url, billing=mode):
                        body = text(self.ops.get(url))
                        self.assertEqual([(href, label) for href, _current, label in NAV_LINK.findall(side(body))],
                                         NAV)
                self.assertIn('What practices pay is on <a href="/ops/billing">Billing</a>.',
                              text(self.ops.get('/ops/spending')))
                self.assertEqual(self.ops.get('/ops/billing').status_code, 200)


class WorkspacePageTests(ConsoleCase):
    def test_a_closed_workspace_is_marked_and_says_todays_rule_reading_stays_on(self):
        open_body = text(self.ops.get(f'/ops/workspaces/{self.ws.pk}'))
        self.assertNotIn('<span class="chip">Closed</span>', open_body)
        models.Workspace.objects.filter(pk=self.ws.pk).update(closed_at=timezone.now())
        body = text(self.ops.get(f'/ops/workspaces/{self.ws.pk}'))
        self.assertIn('<span class="chip">Closed</span>', body)
        self.assertIn('Its people still read their documents until the practice confirms it received its data.', body)
        self.assertNotIn('cannot sign in', body)  # the design's sentence contradicts today's rule (MA 4.6): never shown
        self.assertIn('Add a person', body)  # today's add form stays, closed or not (R4-6 (2))


class PasswordPageFrameTests(ConsoleCase):
    """studio/templates/studio/ops_password.html is never opened (a credential page, by rule): its answer is checked here
    for the frame alone, and a failure says so in fixed words, never printing the page."""

    def test_the_one_time_password_page_is_drawn_inside_the_frame(self):
        response = self.ops.post('/ops/people/add', {'workspace': str(self.ws.pk), 'username': 'synthetic-frame-person',
                                                     'role': 'viewer', 'requested_by': 'Synthetic contact, ticket 9'})
        body = text(response)
        self.assertEqual(response.status_code, 200)
        self.assertTrue('<body class="ops with-side"' in body, 'the password page is not in the frame')
        self.assertTrue(body.count('action="/logout/"') == 1, 'not exactly one sign-out form')
        marked = [found for _href, current, found in NAV_LINK.findall(side(body)) if current]
        self.assertTrue(marked == ['People'], 'People is not the one menu entry marked')
        self.assertTrue('<output class="secret"' in body, 'no password shown')
