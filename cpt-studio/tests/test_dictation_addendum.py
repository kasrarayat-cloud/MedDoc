"""An addendum to a signed document (ruling DA-18; dictation.models.Dictation.adds_to): how it is started, what its
agents are given, what it is signed and printed as, and where it and the document it adds to name each other - through
the real routes. The signed document itself never changes. Synthetic data only; the agents' answers are given
(tests.dictation_agent_support)."""
from __future__ import annotations

import copy
import hashlib
import json
import re
import uuid
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest import mock

from django.db import connection
from django.test import override_settings
from django.test.utils import CaptureQueriesContext

from dictation import audio_store, compose, export, library, printzone, views, views_note
from dictation import models as dm
from dictation.agents import instructions, steps
from dictation.render import note_document
from studio import models as house
from studio import read_audit, record_bundle
from studio.fable import client as fable_client
from tests import dictation_agent_support as a
from tests import dictation_support as ds
from tests import test_dictation_review as review
from tests.support import rounds as r
from tests.test_dictation_api import answer_problems, contract_route, shape_problems
from tests.test_dictation_by_hand import spoken
from tests.test_dictation_page import PLAIN_STATIC
from tests.test_dictation_review import NAME, PATIENT

Dictation = dm.Dictation
SAID = ('This is an addendum.', 'The first polyp was in the transverse colon, not the ascending colon.')
CORRECTION = ('In the table under Polyps, the first row gives the location as ascending colon. This is incorrect. The '
              'polyp was in the transverse colon.')
ADDED = {'title': '', 'sections': [{'title': 'Correction', 'as': 'text', 'lines': [
    {'text': CORRECTION, 'from': ['S2']}]}], 'not_said': [], 'heard': a.NOTE['heard']}
PATHOLOGY = {**ADDED, 'sections': [{'title': 'Pathology Result', 'as': 'text', 'lines': [
    {'text': 'The polyp of the sigmoid colon was a tubular adenoma.', 'from': ['S2']}]}]}

# the requests of test_no_request_but_a_corrections_changed_with_the_visits: each step, and how its request's sha256 begins
HEARD_KIND = [(a.HEAR, 'c0e47bd83301757f'), (a.WRITE, '3715399940dbdb8d'), (a.CHECK, '582e7ec38dcd876e'),
              (a.FIX, 'c065b4e5c6b6deda'), (a.CHECK, 'db4021e3e243d44e'), (a.FIX, '96c5c6d0c9b98a13'),
              (a.CHECK, 'ca9a47017ab996d8')]
CHOSEN = [(a.WRITE, 'a9aa2844f35915ca'), (a.WRITE, 'fb7839e83b4560a1'), (a.CHECK, 'c9eedceb726250a2')]
NO_KIND = [(a.HEAR, 'c0e47bd83301757f'), (a.WRITE, 'f708a0e6a59b80f9'), (a.CHECK, '4d929fc5a26b2215')]
ADDENDUM = [(a.WRITE, '98babe7251c24722'), (a.CHECK, 'a9728dc7fd7a2b88'), (a.FIX, '6fc275114ad834f9'),
            (a.CHECK, 'a9728dc7fd7a2b88'), (a.FIX, 'c27c1bf82bab5efb'), (a.CHECK, 'e0f49c19f1b6e52d')]
# what the three agents are told since, and the words it stands between. Since dictation-agents@5: of a dose or a measurement
# whose unit nobody said, and that a doubt is asked of the doctor also where the writer has named it as not said; of an
# addendum the second reader is told as well that what it leaves in doubt is a doubt of that kind. Since @6: which steps of a
# schedule have a date where the doctor dated one, the day the words were recorded on (RECORDED), and a weekday that does not
# fit its date, these of a visit too; of an addendum, that a dated step was moved or held and nothing said of the later ones.
# Since @7: that what the doctor typed may be a slip of the hand, of a visit too
WRITTEN = [('write the rule alone.\n',
            '- Where the doctor gave the date of one step of such a schedule, every other step still to come gets its date '
            'too, reckoned from that one, wherever there can be no doubt about the day; such a date counts as said. A step '
            'that lay behind them when they spoke has a date only if they gave it. There is doubt where the rule can be '
            'counted in two ways ("monthly"; "weekly for four weeks, then every eight weeks", for the steps after the '
            'change); where a step after the dated one had come due by the day they spoke; and where anything else they say '
            'puts in question whether the course still runs by the rule (a step missed, moved, held or late; the patient '
            '"still on the 40" when the 30 was due). There write only the dates they gave, and keep the rule, unless they '
            'say how it goes on (on schedule; the others stay; the later ones move with it; from a new date): then reckon '
            'by what they say. The day the dictation was recorded stands above it only to show which year is meant and what '
            'is still to come. Take nothing else from it: do not write it down, add no year to any other date, and leave '
            '"today", "tomorrow", "next Thursday" and "in two weeks" as they were said.\n',
            '- A dose or a measurement said'),
           ('write the rule alone.\n',
            '- A dose or a measurement said without its unit gets the unit it always comes in at such a number ("lisinopril 20" '
            'is 20 mg, "aortic root 3.6" is 3.6 cm). Where more than one is possible, leave it out and name it in "not_said".\n',
            '- When the doctor takes something back')]
SINCE = {a.WRITE: WRITTEN, a.FIX: WRITTEN, a.CHECK: [
    ('a step the rule gives was said.',
     ' Where the doctor gave the date of one of the steps, every other step still to come has its date too, wherever there '
     'can be no doubt about the day: reckon each from that one, and compare; a date reckoned so was said. Of any other step '
     'a date is "added" unless the doctor gave it: of one that lay behind them when they spoke; where the rule can be '
     'counted in two ways ("monthly"; "weekly for four weeks, then every eight weeks", for the steps after the change); '
     'where a step after the dated one had come due by the day they spoke; and where anything else they say puts in '
     'question whether the course still runs by the rule (a step missed, moved, held or late; the patient "still on the 40" '
     'when the 30 was due). But where they say how it goes on (on schedule; the others stay; the later ones move with it; '
     'from a new date), reckon by what they say. The day the dictation was recorded stands above it only to show which year '
     'these dates are in and what is still to come; nothing else in the document can rest on it, no year beside another '
     'date either.',
     ' A dose or a measurement that'),
    ('a step the rule gives was said.',
     ' A dose or a measurement that was said without its unit rightly has the one it always comes in at such a number; where more '
     'than one is possible, a unit nobody said is "added".', '\n2. Take each line'),
    ('a number that cannot be right',
     ', a weekday that does not fit its date (where other dates were reckoned from it, say that too)',
     '.\n\nThe doctor may have worked'),
    ('of the document, report that as "unclear".',
     ' So too where what they typed, in a line, the title or a heading, looks like a slip of the hand: it says something else '
     'than they dictated, which would harm if it were a mistake, and nothing shows that they meant it (a dose ten times the one '
     'they said, the other side, a drug whose name is nearly the same, a "no" that is gone). What may as well be a change of '
     'mind is theirs: do not ask. Nor ask again what they have answered; but a new slip is a new question, in the same line '
     'too.', '\n\nReport only real differences'),
    ("or what already waits for the doctor's answer.",
     ' Of what is named as not said the doctor is told, not asked: a doubt of point 3 that stands only there is reported all the '
     'same.', ' The page itself prints')]}
SINCE_OF_AN_ADDENDUM = [
    ('- Also', ' a doubt of point 3, and so', ' "unclear": the dictation contradicts what stands'),
    ('or leaves open which place is meant',
     '; or the doctor moves or holds a dated step of a signed schedule and does not say whether the later ones move with it',
     '.\n')]
RECORDED = re.compile(
    r'(?<=\n\n)RECORDED ON [A-Z][a-z]+day, [A-Z][a-z]+ [1-9][0-9]?, 20[0-9]{2}\n\n(?=THE DICTATION\n|THE TALK )')


def before_since(step, request, since=None) -> dict:
    """What is sent, whole, without those words (``since``: another's than SINCE, a visit's), which stand once and in their
    place, and without the day above what was said, which every agent is told once but the one that names the kind: the
    request of the code before them."""
    params = copy.deepcopy(request.params)
    [part] = params['messages'][0]['content']
    part['text'], days = RECORDED.subn('', part['text'])
    if days != (step != a.HEAR):
        part['text'] = f'{step} is told the day {days} times'
    of_an_addendum = SINCE_OF_AN_ADDENDUM if instructions.CHECK_ADDENDUM in params['system'] else []
    for above, told, below in [*(SINCE if since is None else since).get(step, ()), *of_an_addendum]:
        first, found, rest = params['system'].partition(above + told + below)
        params['system'] = first + above + below + rest if found and told not in first + rest else f'{step} is not told once'
    return params


class AddendumCase(review.ReviewCase):
    def signed(self, dictation=None, **more):
        """``dictation``, or a new one as ReviewCase.in_review makes it, signed on its page."""
        dictation = dictation or self.in_review(**more)
        answer = self.sign(dictation)
        self.assertEqual(answer.status_code, 200, answer.content[:300])
        dictation.refresh_from_db()
        return dictation

    def start(self, first, *, client=None, without=(), **more):
        body = {'client_key': str(uuid.uuid4()), 'adds_to': str(first), 'synthetic_attestation': True,
                'mic_settings': None, **more}
        return (client or self.client).post('/api/dictations', json.dumps(
            {key: value for key, value in body.items() if key not in without}), content_type='application/json')

    def started(self, first):
        answer = self.start(first.pk)
        self.assertEqual(answer.status_code, 201, answer.content[:300])
        return Dictation.objects.get(pk=answer.json()['id'])

    def addendum(self, first, answer=None, *, said=SAID, checks=(a.NOTHING_WRONG,), fixes=(), begun=None):
        """An addendum to ``first``, started on its page (at the moment ``begun``, or now), in review; the agents' sends are
        ``self.sender``'s."""
        dictation = self.started(first)
        if begun:
            Dictation.objects.filter(pk=dictation.pk).update(created_at=begun)
        a.says(dictation, said)
        spoken(dictation)
        with a.answering({a.WRITE: [answer or ADDED], a.CHECK: list(checks), a.FIX: list(fixes)}) as self.sender:
            a.loop()
        dictation.refresh_from_db()
        self.assertEqual(dictation.state, Dictation.REVIEW)
        return dictation

    def chosen(self, zone):
        """The practice has chosen ``zone`` (studio.zones.change)."""
        house.Workspace.objects.filter(pk=self.practice.pk).update(time_zone=zone)


class StartTests(AddendumCase):
    def test_it_belongs_to_the_document_and_carries_its_header_as_it_was_signed(self):
        first = self.in_review()
        self.act(first, {'op': 'field', 'field': 'patient', 'value': 'ZZPATIENTZZ Corrected'},
                 {'op': 'field', 'field': 'insurance', 'value': 'medicare'})
        self.signed(first)
        made = self.started(first)
        self.assertEqual((made.adds_to_id, made.author_id, made.workspace_id, made.state, made.choose_mode),
                         (first.pk, self.user.pk, self.practice.pk, Dictation.RECORDING, Dictation.DOCTOR))
        self.assertEqual(made.typed, {**ds.TYPED, 'patient': 'ZZPATIENTZZ Corrected', 'insurance': 'medicare'})
        for one in (first, made):  # and each page shows it so
            self.assertEqual({field['name']: field['value'] for field in self.detail(one)['document']['fields']},
                             made.typed)
        kind = library.ADDENDUM
        self.assertEqual((made.template_id, made.template_version, made.template_sha256),
                         (kind.id, kind.version, kind.sha256))
        self.assertIsNone(library.find(kind.id), 'no list offers it, and no agent can choose it')
        row = house.AuditEvent.objects.filter(event='dictation.started').latest('id')
        self.assertEqual(row.data, {'dictation': str(made.pk), 'template': 'addendum', 'version': kind.version,
                                    'adds_to': str(first.pk)})

    def test_the_same_start_again_answers_the_same_addendum(self):
        first, other = self.signed(), self.signed()
        key = str(uuid.uuid4())
        once, again = (self.start(first.pk, client_key=key) for _ in range(2))
        self.assertEqual((once.status_code, again.status_code, again.json()), (201, 200, once.json()))
        ordinary = {'without': ('adds_to',), 'typed': ds.TYPED}
        for answer in (self.start(other.pk, client_key=key), self.start(None, client_key=key, auto=True, **ordinary),
                       self.start(None, client_key=key, template_id=library.ADDENDUM.id,
                                  template_version=library.ADDENDUM.version, **ordinary)):
            self.assertEqual((answer.status_code, answer.json()['error']), (409, views.SENTENCES['client_key_used']))
        self.assertEqual(Dictation.objects.filter(adds_to__isnull=False).count(), 1)

    def test_only_to_a_signed_document_that_is_no_addendum(self):
        first = self.signed()
        added = self.signed(self.addendum(first))
        for target in (self.in_review(), added):
            answer = self.start(target.pk)
            self.assertEqual((answer.status_code, answer.json()['error']),
                             (409, views.SENTENCES['addendum_to_signed']))
        for more in ({'typed': ds.TYPED}, {'auto': True}, {'template_id': a.LETTER}, {'template_version': 1}):
            answer = self.start(first.pk, **more)
            self.assertEqual((answer.status_code, answer.json()['error']),
                             (400, views.SENTENCES['addendum_alone']), more)
        # and no start names the kind itself
        answer = self.start(None, without=('adds_to',), typed=ds.TYPED, template_id=library.ADDENDUM.id,
                            template_version=library.ADDENDUM.version)
        self.assertEqual((answer.status_code, answer.json()['error']), (400, views.SENTENCES['template_unavailable']))
        self.assertEqual(Dictation.objects.filter(adds_to=first).count(), 1)

    def test_only_to_a_document_of_ones_own(self):
        first = self.signed()
        colleague = ds.doctor_client(ds.reviewer(self.practice)[0])
        elsewhere = ds.doctor_client(ds.owner(ds.practice('Another synthetic practice'))[0])
        for client in (colleague, elsewhere):
            self.assertEqual(self.start(first.pk, client=client).status_code, 404)
        for missing in (uuid.uuid4(), 'x', ''):
            self.assertEqual(self.start(missing).status_code, 404)
        self.assertEqual(self.start(None, adds_to=None).status_code, 404)
        self.assertEqual([(row.outcome, row.filters) for row in house.AccessRecord.objects.filter(
            view=read_audit.DICTATION_DETAIL, outcome=read_audit.REFUSED)],
            [(read_audit.REFUSED, {'dictation': str(first.pk), 'route': 'start'})] * 2)
        self.assertFalse(Dictation.objects.filter(adds_to__isnull=False).exists())

    def test_the_document_is_locked_while_an_addendum_to_it_is_started_or_signed(self):
        """A disposal of it at the same moment waits, or this one finds nothing to add to."""
        first = self.signed()

        def locks(act) -> int:
            with CaptureQueriesContext(connection) as asked:
                self.assertIn(act().status_code, (200, 201))
            return sum('FOR UPDATE' in one['sql'] and first.pk.hex in one['sql'] for one in asked)
        self.assertEqual(locks(lambda: self.start(first.pk)), 1)
        added = self.addendum(first)
        drawn = self.drawn(added)
        self.assertEqual(locks(lambda: self.sign(added, **drawn)), 1)


class AgentsTests(AddendumCase):
    def test_each_agent_reads_the_signed_document_and_the_earlier_addenda_without_their_headers(self):
        first = self.signed()
        self.signed(self.addendum(first))
        self.started(first)  # not signed: nobody but its doctor reads it, an agent neither
        wrong = {'kind': 'changed', 'line': 'N1', 'said': ['S2'], 'note': 'The sigmoid polyp was meant.', 'do': '',
                 'section': '', 'after': '', 'fix': ''}
        dictation = self.addendum(first, PATHOLOGY, checks=({'findings': [wrong]}, a.NOTHING_WRONG), fixes=(PATHOLOGY,),
                                  begun=datetime(2026, 7, 5, 6, tzinfo=timezone.utc))  # there it is still the 4th
        beside = ('THE SIGNED DOCUMENT\nColonoscopy Report\n\nINDICATION\nAverage risk screening.\n\nPOLYPS\n'
                  'Location: Ascending colon; Size: 6 mm; Shape: Sessile; Removal: Cold snare\n'
                  'Location: Sigmoid colon; Size: 4 mm; Removal: Cold forceps\n\nPLAN\n'
                  'Repeat colonoscopy in five years.\n\n'
                  f'ADDENDUM 1 TO IT, SIGNED ALREADY\nAddendum: Colonoscopy Report\n\nCORRECTION\n{CORRECTION}\n\n'
                  f'RECORDED ON Saturday, July 4, 2026\n\nTHE DICTATION\nS1 | {SAID[0]}\n')
        requests = self.sender.requests
        self.assertEqual([step for step, _request in requests], [a.WRITE, a.CHECK, a.FIX, a.CHECK], 'no kind is heard')
        for step, request in requests:
            content, agent = request.params['messages'][0]['content'][0]['text'], steps.AGENTS[step]
            self.assertTrue(content.startswith('Document: Addendum\n'), step)
            self.assertNotIn('not chosen by the doctor', content)
            self.assertEqual(content.count(beside), 1, step)
            self.assertEqual((request.params['system'], bool(agent.addendum)), (agent.system + agent.addendum, True))
            for words in ('ZZPATIENTZZ', '1970', '2027', NAME, 'Dr Referring', 'Endoscopy Center', 'DS-', 'signed by'):
                self.assertNotIn(words, content)
        self.assertEqual((instructions.WRITE_ADDENDUM[:2], instructions.CHECK_ADDENDUM[:2]), ('\n\n',) * 2)
        self.assertEqual({run.adapter_version for run in dm.DictationRun.objects.filter(
            dictation=dictation, purpose__in=(a.WRITE, a.CHECK, a.FIX))}, {steps.VERSION})

    def test_a_name_in_what_it_stands_beside_is_shown_as_it_stands_there(self):
        """The page takes a vendor's name out of what an agent says, unless the doctor's own words hold it."""
        named = {**ADDED, 'sections': [{'title': 'Follow-up', 'as': 'text', 'lines': [
            {'text': 'Refer to Dr. Claude Martin.', 'from': ['S2']}]}]}
        doubt = {'kind': 'unclear', 'line': 'N1', 'said': ['S2'], 'note': 'The earlier addendum names Dr. Claude Martin.',
                 'do': '', 'section': '', 'after': '', 'fix': ''}
        first = self.signed()
        for signed, note in ((False, 'The earlier addendum names Dr. The system Martin.'), (True, doubt['note'])):
            if signed:
                self.signed(self.addendum(first, named))
            shown = self.review(self.addendum(first, checks=({'findings': [doubt]},)))
            self.assertEqual([one['note'] for one in shown['check']['findings']], [note])

    def test_every_other_documents_requests_are_what_they_were_before_there_were_addenda(self):
        """Each whole request of a flow through all four agents, taken from the code before (commit 8be616f38), but for the one
        line that says since whose word the name of the kind is, for what the doctor asked in writing, which the check reads
        since also where the note stayed as it was, for what was not said, which the corrector is told of since, and for the
        day and the sentences of SINCE."""
        def before(step, request):
            params = before_since(step, request)
            [part] = params['messages'][0]['content']
            named, _line, rest = part['text'].partition(f'\n{told[step]}\n')
            self.assertEqual(named, f'Document: {library.find(a.COLONOSCOPY).name}')
            part['text'] = f'{named}\n{rest}'.replace(f'\n- Asked in writing: {ask}', '')
            if step == a.FIX:
                part['text'] = part['text'].replace('\n\nNAMED AS NOT SAID: Quality of the bowel preparation', '')
                params['system'] = params['system'].replace(
                    ' What is named as not said stays in "not_said", unless it now stands in the document.', '')
            return hashlib.sha256(fable_client.canonical(params)).hexdigest()

        with a.answering({a.HEAR: [a.heard()], a.WRITE: [a.wrong_note()], a.FIX: [a.note(), a.note()],
                          a.CHECK: [{'findings': [a.WRONG_SIZE, a.DOUBT]}, *[a.NOTHING_WRONG] * 2]}) as sender:
            dictation = a.confirmed(self.membership, kind=None)
            a.loop()
            left, ask = self.review(dictation)['check']['findings'][0]['id'], 'Put the plan first.'
            self.act(dictation, {'op': 'finding', 'id': left, 'as': 'kept'}, {'op': 'ask', 'text': ask})
            a.loop()
        told = {a.WRITE: instructions.HEARD, a.CHECK: instructions.HEARD_CHECK, a.FIX: instructions.HEARD}
        self.assertEqual([(step, before(step, request) if step in told else request.sha256)
                          for step, request in sender.requests], [
            (a.HEAR, 'c0e47bd83301757f028cb8169f5ac63f79dfbcaeaa5f38052c96f992ac383be4'),
            (a.WRITE, 'a9aa2844f35915ca5aeda184439c0d92e30cb7dcd8c3d3a189e1e9693b759315'),
            (a.CHECK, '56e65f959a965f081d673c95445312a629827e9fca9d7e06b1d9b2f6e69a4c2a'),
            (a.FIX, '7f4db0dbc0a78ca978cf39314a3dac169630f9b52c8142897d4d349a1748c354'),
            (a.CHECK, 'c55685e0bfeff3c95dbf3a7fd3a75016428e2aa485ac056c7756c44556faf69c'),
            (a.FIX, '408aa88ed649c5ff7e4303b44e31f451dee58520eb9a1c5c98a739c2b14652d1'),
            (a.CHECK, 'a510317715a9d363dd22d770624c106cd265b51989134271acc6a1b8bb50d99e')])

    def test_no_request_but_a_corrections_changed_with_the_visits(self):
        """Every whole request, to the byte, of a dictation whose kind was heard, was chosen (its first answer not to be read)
        and is none of the library's, and of an addendum corrected and then changed as its doctor asked: taken from the code
        before a visit could be recorded (commit 523db9ed5), but for FIX's, which is told since what was not said, and but for
        the day and the sentences of SINCE."""
        def sent(answers, made, *acts) -> list:
            with a.answering(answers) as sender:
                a.loop()
                if acts:
                    self.act(made, *acts)
                    a.loop()
            return [(step, hashlib.sha256(fable_client.canonical(before_since(step, request))).hexdigest()[:16])
                    for step, request in sender.requests]
        ask = {'op': 'ask', 'text': 'Put the plan first.'}
        doubted = {'findings': [a.WRONG_SIZE, a.DOUBT]}
        self.assertEqual(sent({a.HEAR: [a.heard()], a.WRITE: [a.wrong_note()], a.CHECK: [doubted, *[a.NOTHING_WRONG] * 2],
                               a.FIX: [a.note()] * 2}, a.confirmed(self.membership, kind=None), ask), HEARD_KIND)
        self.assertEqual(sent({a.WRITE: ['No.', a.note()], a.CHECK: [a.NOTHING_WRONG]}, a.confirmed(self.membership)), CHOSEN)
        self.assertEqual(sent({a.HEAR: [a.heard('other', name='Fitness for duty statement', kind='letter')],
                               a.WRITE: [a.note()], a.CHECK: [a.NOTHING_WRONG]},
                              a.confirmed(self.membership, kind=None)), NO_KIND)
        added = self.started(self.signed())
        a.says(added, SAID)
        wrong = {**a.DOUBT, 'kind': 'changed', 'line': 'N1', 'note': 'The sigmoid polyp was meant.'}
        self.assertEqual(sent({a.WRITE: [ADDED], a.CHECK: [{'findings': [wrong]}, *[a.NOTHING_WRONG] * 2],
                               a.FIX: [ADDED, ADDED]}, added, ask), ADDENDUM)

    def test_a_text_of_an_earlier_release_loses_its_header_and_signature_too(self):
        from dictation.render import note_text
        self.assertEqual(note_text.without_header(
            'Letter\nDate of service: 14 Jan 2027\nClinician: Dr A\n\nDear Dr. B,\n\nShe is well.\n\n'
            'Electronically signed by Dr A on 14 Jan 2027, 9:30 PM PST'), 'Letter\n\nDear Dr. B,\n\nShe is well.')
        self.assertEqual(note_text.without_header('Letter\nElectronically signed by Dr A'), 'Letter')


class TheTitleAndTheHeaderTests(AddendumCase):
    """Both are the signed document's: the page prints them, and neither an agent nor the doctor changes them here."""
    TITLE = 'Addendum: Colonoscopy Report'

    def test_no_agents_title_stands(self):
        named = {'kind': 'changed', 'line': 'title', 'said': [], 'note': 'It names no polyp.', 'do': 'replace',
                 'section': '', 'after': '', 'fix': 'Polyp Addendum'}
        dictation = self.addendum(self.signed(), {**ADDED, 'title': 'Colonoscopy Report, corrected'},
                                  checks=({'findings': [named]}, {'findings': [named]}),
                                  fixes=({**ADDED, 'title': 'Polyp Addendum'},))
        shown = self.review(dictation)
        self.assertEqual(shown['note']['title'], self.TITLE)
        self.assertEqual([(one['line'], one['do'], one['fix']) for one in shown['check']['findings']],
                         [('title', '', '')])
        self.assert_refused(self.one(dictation, {'op': 'finding', 'id': 'F2', 'as': 'used'}), 'unknown')
        with a.answering({a.FIX: [{**ADDED, 'title': 'Polyp Addendum'}], a.CHECK: [a.NOTHING_WRONG]}):
            self.act(dictation, {'op': 'finding', 'id': 'F2', 'as': 'kept'},
                     {'op': 'ask', 'text': 'Name it Polyp Addendum.'})
            a.loop()
        shown = self.review(dictation)
        self.assertEqual((shown['note']['title'], shown['changed']['title']), (self.TITLE, False))

    def test_a_title_no_document_could_have_ends_no_agents_step(self):
        """A corrector is shown the page's title, which may be longer than an agent's own may be, and can give it back."""
        wrong = {'kind': 'changed', 'line': 'N1', 'said': ['S2'], 'note': 'The sigmoid polyp was meant.', 'do': '',
                 'section': '', 'after': '', 'fix': ''}
        dictation = self.addendum(self.signed(), {**ADDED, 'title': None},
                                  checks=({'findings': [wrong]}, a.NOTHING_WRONG),
                                  fixes=({**PATHOLOGY, 'title': 'Addendum: ' + 'x' * 120},))
        self.assertEqual([step for step, _request in self.sender.requests], [a.WRITE, a.CHECK, a.FIX, a.CHECK],
                         'none of them was asked a second time')
        shown = self.review(dictation)
        self.assertEqual((shown['note']['title'], shown['note']['sections'][0]['title']), (self.TITLE, 'Pathology Result'))

    def test_nor_one_of_the_doctors_nor_another_kind(self):
        dictation = self.addendum(self.signed())
        rows = dm.NoteEdit.objects.count()
        for op in ({'op': 'title', 'text': 'Polyp Addendum'},
                   {'op': 'field', 'field': 'patient', 'value': 'ZZPATIENTZZ Other'},
                   {'op': 'field', 'field': 'insurance', 'value': 'medicare'}):
            self.assert_refused(self.one(dictation, op), 'unknown')
        for route in ('write-again', 'by-hand'):
            answer = self.post(dictation, route, {'template': a.COLONOSCOPY, **self.drawn(dictation)})
            self.assert_refused(answer, 'template')
        self.assertEqual((dm.NoteEdit.objects.count(), Dictation.objects.get(pk=dictation.pk).template_id),
                         (rows, library.ADDENDUM.id))

    def test_written_again_and_by_hand_it_stays_an_addendum(self):
        long_title = 'Report of the operation ' + 'x' * 96  # as long as a title may be: 120 characters
        first = self.signed(answer=a.note(title=long_title))
        dictation = self.addendum(first)
        with a.answering({a.WRITE: [ADDED], a.CHECK: [a.NOTHING_WRONG]}) as sender:
            self.assertEqual(self.again(dictation, library.ADDENDUM.id).status_code, 200)
            a.loop()
        self.assertIn('THE SIGNED DOCUMENT\nReport of the operation', sender.read_by(a.WRITE)[0])
        self.assertEqual(self.post(dictation, 'by-hand', {
            'template': library.ADDENDUM.id, **self.drawn(dictation)}).status_code, 200)
        shown = self.act(dictation, {'op': 'compared'})
        self.assertEqual((shown['note']['title'], shown['type']['id'], shown['by_hand'], shown['can_sign']),
                         (f'Addendum: {long_title}', library.ADDENDUM.id, True, True))
        self.signed(dictation)


class SignedAddendumTests(AddendumCase):
    text_of = review.SignTests.text_of

    def files_of(self, dictation) -> list:
        return [(row.fmt, row.sha256, hashlib.sha256(audio_store.read_note_file(dictation, row.stored_name, row.sha256)
                                                     ).hexdigest())
                for row in dm.NoteFile.objects.filter(signature__dictation=dictation).order_by('fmt')]

    def test_it_is_a_document_of_its_own_that_names_the_one_it_adds_to_and_that_one_never_changes(self):
        first = self.signed()
        signature = dm.NoteSignature.objects.get(dictation=first)
        before = (self.files_of(first), signature.text, signature.text_sha256, Dictation.objects.filter(
            pk=first.pk).values().get(), house.Encounter.objects.get().current_revision.pasted_text)
        dictation = self.addendum(first)
        shown = self.review(dictation)
        names = (f'Addendum to: Colonoscopy Report, {note_document.reference(signature.pk)}, signed '
                 f'{printzone.stamp(signature.signed_at, first.time_zone)}')
        self.assertEqual(f"{shown['adds_to']['label']}: {shown['adds_to']['text']}", names)
        self.assertEqual({field['name']: field['value'] for field in shown['fields']}, ds.TYPED)
        self.signed(dictation)
        made = dm.NoteSignature.objects.get(dictation=dictation)
        *lines, signed_line = made.text.split('\n')
        self.assertEqual(lines, [
            'Addendum: Colonoscopy Report', 'Date of service: 14 Jan 2027',
            'Place of service: Synthetic Endoscopy Center', f'Clinician: {NAME}',
            'Referring clinician: Dr Referring Example', names, '', 'CORRECTION', CORRECTION, ''])
        self.assertIn('Electronically signed by', signed_line)
        self.assertEqual(shown['shown_sha256'], ds.sha('\n'.join(
            [f'Patient: {PATIENT}', 'Date of birth: 1 Jan 1970', *lines])), 'that line is part of what is signed')
        for fmt in ('pdf', 'docx'):
            printed = self.text_of(dictation, fmt)
            for words in ('Addendum: Colonoscopy Report', PATIENT, '1 Jan 1970', names, CORRECTION, signed_line):
                self.assertIn(words, printed, fmt)
        self.assertIn(note_document.reference(made.pk), self.text_of(dictation, 'pdf'))
        signature.refresh_from_db()
        self.assertEqual((self.files_of(first), signature.text, signature.text_sha256, Dictation.objects.filter(
            pk=first.pk).values().get(), house.Encounter.objects.get().current_revision.pasted_text), before)

    def test_it_is_never_coded(self):
        from django.utils import timezone

        from dictation import handoff
        dictation = self.signed(self.addendum(self.signed()))
        detail = self.detail(dictation)
        self.assertEqual((detail['coded_document'], detail['coding_waits'], detail['review']['type']['coded']),
                         (None, False, False))
        self.assertEqual(handoff.hand_off_waiting(timezone.now())['handed_off'], 0)
        self.assertEqual(house.Encounter.objects.filter(workspace=self.practice).count(), 1, 'the first document alone')

    def test_one_a_release_before_addenda_went_on_with_opens_here_and_is_never_coded(self):
        """That release lets the doctor change its title, its header and its kind, and its agents write it as a document
        no type fits, which is coded."""
        from django.utils import timezone

        from dictation import handoff
        first = self.signed()
        made, again = self.addendum(first), self.addendum(first)
        for dictation in (made, again):
            draft = dm.NoteDraft.objects.get(dictation=dictation)
            dm.NoteDraft.objects.filter(pk=draft.pk).update(template_id=library.OTHER, answer={**draft.answer, 'type': {
                'id': library.OTHER, 'name': 'Document', 'kind': 'report', 'coded': True, 'specialty': ''}})
            Dictation.objects.filter(pk=dictation.pk).update(template_id=a.COLONOSCOPY)
            for op in ({'op': 'title', 'text': 'Polyp Addendum'},
                       {'op': 'field', 'field': 'place_of_service', 'value': 'Synthetic Clinic'}):
                dm.NoteEdit.objects.create(draft=draft, op=op, created_by=self.user)
        shown = self.review(made)
        self.assertEqual((shown['type']['id'], shown['type']['coded'], shown['note']['title']),
                         (library.ADDENDUM.id, False, 'Polyp Addendum'))
        self.signed(made)
        detail = self.detail(made)
        self.assertEqual((detail['coded_document'], detail['coding_waits'], detail['review']['type']), (None, False, {
            'id': library.ADDENDUM.id, 'name': library.ADDENDUM.name, 'kind': library.ADDENDUM.kind, 'coded': False}))
        self.assertEqual(handoff.hand_off_waiting(timezone.now()),
                         {'handed_off': 0, 'waiting': 0, 'closed': 0, 'refused': 0})
        signature = dm.NoteSignature.objects.get(dictation=made)
        self.assertEqual((compose.signed(signature).fields['place_of_service'], signature.text.split('\n')[:3]),
                         ('Synthetic Clinic', ['Polyp Addendum', 'Date of service: 14 Jan 2027',
                                               'Place of service: Synthetic Clinic']), 'as the doctor left it there')
        with a.answering({a.WRITE: [ADDED], a.CHECK: [a.NOTHING_WRONG]}):
            self.assertEqual(self.again(again, library.ADDENDUM.id).status_code, 200)
            a.loop()
        shown = self.review(again)
        self.assertEqual((shown['note']['title'], {field['name']: field['value'] for field in shown['fields']}),
                         ('Addendum: Colonoscopy Report', ds.TYPED), 'both are its document\'s again')

    def test_one_a_release_before_addenda_could_not_write_is_written_here(self):
        """That release leaves it failed, as a document no type fits; the page sends back the type it was given."""
        first = self.signed()
        for route in ('write-again', 'by-hand'):
            dictation = self.started(first)
            a.says(dictation, SAID, step='')
            spoken(dictation)
            Dictation.objects.filter(pk=dictation.pk).update(state=Dictation.FAILED, template_id=library.OTHER)
            shown = self.detail(dictation)['template']
            self.assertEqual((shown['id'], shown['name']), (library.ADDENDUM.id, library.ADDENDUM.name))
            answer = self.post(dictation, route, {'template': shown['id'], 'draft': None, 'revision': None})
            self.assertEqual(answer.status_code, 200, answer.content[:300])
            dictation.refresh_from_db()
            self.assertEqual(dictation.template_id, library.ADDENDUM.id)

    def test_it_is_signed_only_beside_its_document(self):
        """What the start made sure of is asked again under the lock."""
        first, stranger = self.signed(), ds.reviewer(self.practice)[0]
        dictation = self.addendum(first)
        drawn = {**self.drawn(dictation), 'shown': self.review(dictation)['shown_sha256']}
        elsewhere = ds.practice('Another synthetic practice')
        for change, back in (({'state': Dictation.REVIEW}, {'state': Dictation.SIGNED}),
                             ({'author': stranger}, {'author': self.user}),
                             ({'workspace': elsewhere}, {'workspace': self.practice}),
                             ({'adds_to': self.signed()}, {'adds_to': None})):
            Dictation.objects.filter(pk=first.pk).update(**change)
            with self.subTest(change):
                answer = self.post(dictation, 'sign', {'draft': drawn['draft'], 'revision': drawn['revision'],
                                                       'shown_sha256': drawn['shown'], 'passkey': None})
                self.assert_refused(answer, 'adds_to')
                self.assertEqual(answer.json()['error'], views_note.NO_FIRST)
                asked = self.post(dictation, 'sign-options', {'draft': drawn['draft'], 'revision': drawn['revision'],
                                                              'shown_sha256': drawn['shown']})
                self.assert_refused(asked, 'adds_to')
            Dictation.objects.filter(pk=first.pk).update(**back)
        self.assertFalse(dm.NoteSignature.objects.filter(dictation=dictation).exists())
        self.signed(dictation)

    def test_nothing_is_signed_while_no_time_can_be_told(self):
        dictation = self.addendum(self.signed())
        drawn = {**self.drawn(dictation), 'shown_sha256': self.review(dictation)['shown_sha256']}
        with override_settings(DICTATION_PRINT_TIME_ZONE='Nowhere/Synthetic_Zone'):
            for route, body in (('sign', {**drawn, 'passkey': None}), ('sign-options', drawn)):
                answer = self.post(dictation, route, body)
                self.assert_refused(answer, 'zone')
                self.assertEqual(answer.json()['error'], printzone.ZONE_UNAVAILABLE)
        self.signed(dictation)


@override_settings(STORAGES=PLAIN_STATIC)
class TheZoneItWasStartedInTests(AddendumCase):
    """Ruling DA-27. A report of New York, signed at one in the morning there, and an addendum to it begun there too, open
    when the practice chooses another zone."""
    text_of = review.SignTests.text_of

    def setUp(self):
        super().setUp()
        self.chosen(ds.NEW_YORK)
        first = self.in_review()
        Dictation.objects.filter(pk=first.pk).update(created_at=ds.NIGHT, time_zone=ds.NEW_YORK)
        self.first = self.signed_at(0, first)
        self.added = self.addendum(self.first, begun=ds.NIGHT)
        self.names = (f'Addendum to: Colonoscopy Report, {note_document.reference(self.first.signature.pk)}, signed '
                      '15 Jan 2027, 1:00 AM EST')

    def signed_at(self, hours, dictation, shown=None):
        """``dictation`` signed so many ``hours`` after that moment, on the page drawn now or with the digest ``shown``."""
        with mock.patch.object(views_note, 'timezone', SimpleNamespace(now=lambda: ds.NIGHT + timedelta(hours=hours))):
            answer = self.sign(dictation, shown)
        self.assertEqual(answer.status_code, 200, answer.content[:300])
        return Dictation.objects.select_related('signature').get(pk=dictation.pk)

    def test_nothing_about_an_open_one_changes_and_it_signs_as_it_was_shown(self):
        shown = self.detail(self.added)
        self.assertEqual((shown['times']['started'], '{label}: {text}'.format(**shown['review']['adds_to'])),
                         ('15 Jan 2027, 1:00 AM EST', self.names))
        self.chosen('Pacific/Honolulu')
        self.assertEqual(self.detail(self.added), shown)
        added = self.signed_at(1, self.added, shown['review']['shown_sha256'])
        later = self.signed_at(2, self.addendum(self.first, PATHOLOGY, begun=ds.NIGHT))  # begun since: of the new zone
        for one, when in ((added, '15 Jan 2027 at 2:00 AM EST'), (later, '14 Jan 2027 at 10:00 PM HST')):
            with self.subTest(when):
                last = one.signature.text.split('\n')[-1]
                self.assertEqual(last, f'Electronically signed by {NAME} on {when}')
                self.assertIn(f'\n{self.names}\n', one.signature.text)  # as that document's own paper says it
                for fmt in ('pdf', 'docx'):
                    printed = self.text_of(one, fmt)
                    self.assertEqual([words in printed for words in (self.names, last)], [True, True], fmt)
                _title, *head = one.signature.text.split('\n\n', 1)[0].split('\n')  # the export keeps every line of it
                self.assertEqual([f"{line['label']}: {line['text']}" for line in
                                  export.record(one.signature)['note']['header']], head)

    def test_each_is_told_of_in_its_own_wherever_it_is_named(self):
        self.signed_at(1, self.added)
        self.chosen('Pacific/Honolulu')
        later = self.signed_at(2, self.addendum(self.first, PATHOLOGY, begun=ds.NIGHT))
        begun = self.started(self.first)
        Dictation.objects.filter(pk=begun.pk).update(created_at=ds.NIGHT)
        self.chosen('America/Denver')  # in which none of them was started
        first, last = '15 Jan 2027, 1:00 AM EST', '14 Jan 2027, 10:00 PM HST'
        addenda = [{'id': str(self.added.pk), 'signed': '15 Jan 2027, 2:00 AM EST'}, {'id': str(later.pk), 'signed': last}]
        for one in (self.first, later):  # the page of each names all of them
            document = self.detail(one)['document']
            self.assertEqual((document['signed'], document['addenda'], document['begun']),
                             (first, addenda, [{'id': str(begun.pk), 'begun': '14 Jan 2027, 8:00 PM HST'}]))
        rows = {row['id']: row for row in self.client.get('/api/dictations').json()['dictations']}
        self.assertEqual(rows[str(self.first.pk)]['addenda'], addenda)
        self.assertEqual((rows[str(later.pk)]['adds_to']['signed'], rows[str(later.pk)]['times']['signed']),
                         (first, f'Signed {last}'))
        colleague = ds.doctor_client(ds.viewer(self.practice)[0])
        page = colleague.get(f'/api/encounters/{self.first.link.revision.encounter_id}').json()
        self.assertEqual((page['title'], page['document']['addenda']), ('Colonoscopy Report, signed 15 Jan 2027', addenda))
        [row] = colleague.get('/api/encounters').json()['encounters']
        self.assertEqual(row['addendum_signed'], last)
        listed = colleague.get('/signed/').content.decode()
        self.assertEqual([listed.count(words) for words in (
            'Signed 15 Jan 2027, 2:00 AM EST', f'Signed {last}', f'Adds to Colonoscopy Report, signed {first}')], [1, 1, 2])


@override_settings(STORAGES=PLAIN_STATIC)
class WhereTheyNameEachOtherTests(AddendumCase):
    def setUp(self):
        super().setUp()
        self.member = ds.viewer(self.practice)[0]
        self.colleague = ds.doctor_client(self.member)

    def test_in_dictation_studio(self):
        first = self.signed()
        signature = dm.NoteSignature.objects.get(dictation=first)
        dictation = self.addendum(first)
        document = {'id': str(first.pk), 'title': 'Colonoscopy Report',
                    'reference': note_document.reference(signature.pk), 'signed': ds.signed_when(first),
                    'fields': [{key: field[key] for key in ('name', 'label', 'value', 'shown')}
                               for field in self.review(dictation)['fields']], 'addenda': []}
        self.assertEqual({field['name']: field['value'] for field in document['fields']}, ds.TYPED)
        begun = [{'id': str(dictation.pk), 'begun': printzone.stamp(dictation.created_at, dictation.time_zone)}]
        self.assertEqual((self.detail(first)['document'], self.detail(dictation)['document']),
                         ({**document, 'begun': begun}, document))
        self.assertIsNone(self.detail(self.in_review())['document'], 'nothing is added to one that is not signed')

        def rows():
            return {row['id']: (row['template']['name'], row['adds_to'], row['addenda'])
                    for row in self.client.get('/api/dictations').json()['dictations']}
        named = {'id': str(first.pk), 'name': 'Colonoscopy report', 'signed': ds.signed_when(first)}
        self.assertEqual((rows()[str(first.pk)][1:], rows()[str(dictation.pk)]), ((None, []), ('Addendum', named, [])))
        signed = [self.signed(dictation), self.signed(self.addendum(first, PATHOLOGY))]
        addenda = [{'id': str(one.pk), 'signed': ds.signed_when(one)} for one in signed]
        self.assertEqual(rows()[str(first.pk)][1:], (None, addenda))
        for one in (first, *signed):
            self.assertEqual(self.detail(one)['document'], {**document, 'addenda': addenda})

    def test_the_page_of_a_signed_document_names_the_addenda_begun_and_not_signed(self):
        """Until each is signed or discarded, on the page of the document and of a signed addendum alike, by no
        statement more - and to nobody but their doctor."""
        first, other = self.signed(), self.signed()

        def begun(one):
            with CaptureQueriesContext(connection) as asked:
                document = self.detail(one)['document']
            self.assertEqual(sum('"adds_to_id" = ' in item['sql'] for item in asked.captured_queries), 1,
                             'one read finds those signed and those begun')
            return [row['id'] for row in document.get('begun', ())], len(asked)
        self.detail(first)  # the first read is recorded, the ones after it within the minute are not
        nothing, asked = begun(first)
        self.assertEqual((nothing, 'begun' in self.detail(first)['document']), ([], False))
        reviewed, recording = self.addendum(first), self.started(first)
        for one, minute in ((reviewed, 0), (recording, 30)):  # one evening's in the practice, told apart by their times
            Dictation.objects.filter(pk=one.pk).update(created_at=datetime(2027, 1, 15, 7, minute, tzinfo=timezone.utc))
        self.assertEqual(self.detail(first)['document']['begun'], [
            {'id': str(reviewed.pk), 'begun': '14 Jan 2027, 11:00 PM PST'},
            {'id': str(recording.pk), 'begun': '14 Jan 2027, 11:30 PM PST'}])
        self.assertEqual(begun(first), ([str(reviewed.pk), str(recording.pk)], asked))
        self.assertNotIn('begun', self.detail(reviewed)['document'], 'its own page offers no other')
        self.assertEqual((self.detail(first)['document']['addenda'], begun(other)[0]), ([], []))
        self.signed(reviewed)
        for one in (first, reviewed):
            self.assertEqual(begun(one)[0], [str(recording.pk)])
        # nobody else is told: neither the list of the practice's signed documents nor the coded document's page
        encounter = dm.DictationLink.objects.get(dictation=first).revision.encounter_id
        for address in ('/signed/', f'/api/encounters/{encounter}', '/api/encounters'):
            self.assertNotIn(str(recording.pk), self.colleague.get(address).content.decode(), address)
        Dictation.objects.filter(pk=recording.pk).update(author=self.member)  # as no act of the app leaves one
        self.assertNotIn('begun', self.detail(first)['document'], 'and one of somebody else is not named here')
        Dictation.objects.filter(pk=recording.pk).update(author=self.user)
        self.assertEqual(self.client.post(f'/api/dictations/{recording.pk}/discard', '{}',
                                          content_type='application/json').status_code, 200)
        self.assertNotIn('begun', self.detail(first)['document'])

    def test_every_answer_that_names_one_is_the_contracts(self):
        """ops/verification/dictation-contract.json, and customer-contract.json for the coded document's page."""
        first = self.signed()
        encounter = dm.DictationLink.objects.get(dictation=first).revision.encounter_id
        with mock.patch.object(self.client, 'post', wraps=self.client.post) as posted:
            self.assertEqual(answer_problems(self.start(first.pk).json(), 'start'), [])
        body = json.loads(posted.call_args.args[1])
        self.assertEqual(set(body), set(contract_route('start')['request_addendum']['keys']))
        dictation, customers = self.addendum(first), r.scan_customer()
        for done in (False, True):
            if done:
                self.signed(dictation)
            self.assertEqual(answer_problems(self.client.get('/api/dictations').json(), 'list'), [])
            for one, state in ((first, True), (dictation, done)):
                detail = self.detail(one)
                self.assertEqual(answer_problems(detail, 'detail'), [])
                self.assertEqual(shape_problems(detail['review'], {'ref': 'review_signed' if state else 'review'}), [])
            page = self.colleague.get(f'/api/encounters/{encounter}').json()
            self.assertEqual(customers.shape_problems(page, customers.CONTRACT['encounter']), [])
            self.assertEqual(len(page['document'].get('addenda', ())), int(done))

    def test_the_list_asks_as_much_for_many_as_for_one(self):
        def asked() -> int:
            with CaptureQueriesContext(connection) as queries:
                self.assertEqual(self.client.get('/api/dictations').status_code, 200)
            return len(queries)
        self.signed(self.addendum(self.signed()))
        asked()  # the first read is recorded, the ones after it within the minute are not
        few = asked()
        for _ in range(2):
            self.signed(self.addendum(self.signed()))
        asked()
        self.assertEqual(asked(), few)

    def test_in_the_practices_signed_documents(self):
        letter, coded = self.signed(kind=a.LETTER), self.signed()
        added = {one.pk: self.signed(self.addendum(one)) for one in (letter, coded)}
        self.started(letter)  # not signed: nobody else is told of it
        with CaptureQueriesContext(connection) as asked:
            page = self.colleague.get('/signed/').content.decode()
        few = len(asked)
        encounter = dm.DictationLink.objects.get(dictation=coded).revision.encounter_id
        for link in (
                f'<a href="/signed/{added[letter.pk].pk}/pdf">An addendum was signed on '
                f'{ds.signed_when(added[letter.pk])}</a>',
                f'<a href="/signed/{letter.pk}/pdf">Adds to Colonoscopy Report, signed {ds.signed_when(letter)}</a>',
                f'<a href="/#doc/{encounter}">Adds to Colonoscopy Report, signed {ds.signed_when(coded)}</a>'):
            self.assertEqual(page.count(link), 1, link)
        self.assertEqual((page.count('Adds to'), page.count('An addendum was signed')), (2, 1))
        for one in (letter, coded):  # one statement asks for every row's
            self.signed(self.addendum(one, PATHOLOGY))
        with self.assertNumQueries(few):
            self.assertEqual(self.colleague.get('/signed/').content.decode().count('Adds to'), 4)

    def test_on_the_coded_documents_page_and_a_member_opens_it(self):
        first, other = self.signed(), self.signed()

        def addenda():  # None: the page is served without the key, as every document was before
            return [self.colleague.get(f'/api/encounters/{link.revision.encounter_id}').json()['document'].get(
                'addenda') for link in (first.link, other.link)]
        dictation = self.addendum(first)
        self.assertEqual(addenda(), [None, None], 'not signed: nobody else is told of it')
        self.assertEqual(self.colleague.get(f'/signed/{dictation.pk}/pdf').status_code, 404)
        self.signed(dictation)
        named = [{'id': str(dictation.pk), 'signed': ds.signed_when(dictation)}]
        self.assertEqual(addenda(), [named, None])
        rows = self.colleague.get('/api/encounters').json()['encounters']  # and their rows in the lists say the same
        self.assertEqual({row['id']: row.get('addendum_signed') for row in rows}, {
            str(first.link.revision.encounter_id): named[0]['signed'], str(other.link.revision.encounter_id): None})
        Dictation.objects.filter(pk=dictation.pk).update(time_zone='Nowhere/Synthetic_Zone')  # no time can be told
        self.assertEqual(addenda(), [[{'id': str(dictation.pk), 'signed': None}], None])
        Dictation.objects.filter(pk=dictation.pk).update(time_zone=dictation.time_zone)
        row = dm.NoteFile.objects.get(signature__dictation=dictation, fmt='pdf')
        opened = self.colleague.get(f'/signed/{dictation.pk}/pdf')
        self.assertEqual((opened.status_code, hashlib.sha256(opened.content).hexdigest()), (200, row.sha256))
        read = house.AccessRecord.objects.filter(view=read_audit.DICTATION_FILE).latest('created_at')
        self.assertEqual((read.outcome, read.filters), (read_audit.SERVED, {
            'dictation': str(dictation.pk), 'signed': 'practice', 'format': 'pdf'}))
        elsewhere = ds.doctor_client(ds.owner(ds.practice('Another synthetic practice'))[0])
        self.assertEqual(elsewhere.get(f'/signed/{dictation.pk}/pdf').status_code, 404)
        # and in the record its bundle and the practice's export hold, where the key costs no document its bundle
        for link, given in ((first.link, named), (other.link, None)):
            record = record_bundle.record_json(link.revision.encounter, self.membership)
            self.assertEqual(record['document']['document'].get('addenda'), given)
            plain = dict(record_bundle._without_line([('record.json', b'')], record))['record.json']
            self.assertNotIn('addenda', json.loads(plain)['document']['document'])

    def test_a_vendors_name_in_the_signed_document_is_the_doctors_own_word(self):
        """A finding that quotes Dr. Claude Martin from the signed document reads as written."""
        plan = {'title': 'Plan', 'as': 'text', 'lines': [{'text': 'Refer to Dr. Claude Martin.', 'from': ['S5']}]}
        doubt = {**a.DOUBT, 'line': 'N1', 'said': ['S2'],
                 'note': 'The report refers to Dr. Claude Martin; is that wrong?'}
        first = self.signed(answer=a.note(sections=[plan]))
        dictation = self.addendum(first, checks=({'findings': [doubt]},))
        self.assertEqual(self.review(dictation)['check']['findings'][0]['note'], doubt['note'])
