"""The customer contract's two readers held to each other (FG-E): ops/walk.cjs shapeProblems - what the browser walk
holds every customer JSON it reads to - and ops/scan_customer.py shape_problems - what the scanner and the Django suite
hold the server to - give the same sentences for the same payload, on ops/verification/customer-contract.json, for a
conforming payload of each kind and for every way one can differ (a key added at any depth, a key missing, a value of
another type, a word outside an enum, a null where none is allowed, past the bound of 60). So a reader cannot drift from
the other, and the walk cannot be green on a payload the server's own tests would refuse.

Known reading difference, left out on purpose: JavaScript's JSON reads 1.0 as the integer 1 and writes 1e21 as '1e+21',
so a float with no fraction where the contract has an integer, and numbers of 21 digits or more, read differently. The
server writes neither (studio.customer serves integers as integers).

Needs node (the walk's runtime, as CI has it); skipped, never passed, without it. No network, no Django, no database.

Run from cpt-studio/:  python3 -B -m unittest discover -s ops -p 'test_walk_contract.py' -v
"""
import copy
import importlib.util
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

OPS = Path(__file__).resolve().parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules.setdefault(name, module)
    spec.loader.exec_module(module)
    return module


sc = load('f3_walk_contract_scan', OPS / 'scan_customer.py')
CONTRACT = sc.CONTRACT
# The walk's reader, run by node on cases read from stdin: [[schema, value], ...] -> [[problem, ...], ...]
WALK_READER = ("const walk = require(process.argv[1]);"
               "const cases = JSON.parse(require('fs').readFileSync(0, 'utf8'));"
               "process.stdout.write(JSON.stringify(cases.map(([schema, value]) => "
               "walk.shapeProblems(value, walk.contract()[schema]))));")
LINES = 'line' in CONTRACT['types']['code']['keys']  # LINE IDENTITY: lane F1a's contract lists each row's line
QUESTION_LINES = 'lines' in CONTRACT['types']['question']['keys']  # and each question's lines (FIX-SPEC section 3)
DECISION_IDS = 'id' in CONTRACT['types']['decision']['keys']  # DECISION IDS: a decision shown carries its id (FIX-SPEC-2 5)
CONTRACT_COUNTS = CONTRACT['session']['keys']['counts']['keys']
CONTRACT_ROUND = CONTRACT['encounter']['keys']['round']['keys']

# Release 4 (CONTRACT J7; lane S0's repair of its review's finding 3): lane SV's payload keys are in these samples once
# the contract file lists them - so SV's change of that file and these samples never wait on each other's commit - with
# the values a practice and a round of neither feature serve: session.counts.states, the sample's documents in the
# sample's one state and 0 in every other; a round's icd10 and date_correction, false (coded with ICD-10 off, not
# started by a date correction)
J7_STATES = tuple(CONTRACT_COUNTS.get('states', {}).get('keys', ()))
J7_ROUND = tuple(key for key in ('icd10', 'date_correction') if key in CONTRACT_ROUND)


def j7_counts(documents, state) -> dict:
    """session.counts' J7 key, when the contract lists it: ``documents`` in ``state``, 0 in every other state."""
    return {'states': {name: documents if name == state else 0 for name in J7_STATES}} if J7_STATES else {}


def j7_round() -> dict:
    """A round's J7 keys the contract lists, each false."""
    return {key: False for key in J7_ROUND}


# Release 3 (R3-15; the lead's decisions-4 U-Q1, lane U): the payloads below carry release 3's keys with the values a
# document with neither feature serves - [] or null, false for a flag - as studio.customer serves them; each call makes
# its own lists, so a case that changes one changes no other payload
def release_3_code_keys():
    return {'diagnoses': [], 'second_check_diagnoses': None, 'reference': None,
            'page_note': None,  # and release 4.5's: no note where the round has no page check
            # and the anesthesia build's S6: no anesthesia details, nor base units, on a line of any other round
            'anesthesia': None, 'second_check_anesthesia': None, 'base_units': None}


def release_3_encounter_keys():
    return {'diagnoses': [], 'service_date_corrected': None, 'can_correct_date': False}


def practice_answer_keys(ident):
    return {'kind': 'practice', 'id': ident, 'quotes': [], 'reading': None, 'withdrawn': None, 'can_change': False}


def diagnosis(line, letter, code, **extra):
    """A diagnosis as studio.customer.diagnosis_json serves it (R3-15; release 4.5's page_note): the contract's keys,
    and - where ``extra`` names it - the model-words repair's decidable (the lead's D1212 (b)), a diagnosis's one
    optional key: served where the vendor-name filter rewrote its code, and on no other diagnosis."""
    return {'line': line, 'letter': letter, 'code': code, 'title': None, 'status': 'needs_review',
            'status_label': 'Needs your review', 'reason': 'Stated.',
            'second_check': {'agrees': True, 'reason': 'Agreed.'}, 'question': None,
            'quotes': [{'text': 'A synthetic quoted passage.', 'page': 1}],
            'reference': {'state': 'not_a_shape', 'text': 'Written as the system: not an ICD-10-CM code shape.',
                          'checked_on_read': False},
            'decision': None, 'allowed_actions': ['approve', 'reject'], 'page_note': None, **extra}


def encounter_with_diagnoses():
    """encounter() with three diagnoses: two whose code the filter rewrote (decidable true; false, offering nothing)
    and one served as stored, without the key."""
    return mutated(encounter, lambda e: e.update(diagnoses=[
        diagnosis('D1', 'A', 'The system', decidable=True),
        diagnosis('D2', 'B', 'The system', decidable=False, allowed_actions=[]),
        diagnosis('D3', 'C', 'K63.5')]))


def encounter_with_places():
    """encounter() whose first code's page note has release 5.1's optional key: places, beside its list of reads."""
    return mutated(encounter, lambda e: e['codes'][0].update(page_note={
        'kinds': ['picture'], 'pages': [1], 'text': 'Checked by a second reading of the page image.',
        'reads': ['as_written', 'not_on_page'], 'places': [[62, 101, 938, 124], None]}))


def code_row(code, status, line, **extra):
    row = {'code': code, 'units': 1, 'modifiers': [], 'status': status, 'status_label': 'Ready for approval',
           'reason': f'{code} is documented.', 'second_check': {'agrees': True, 'reason': 'Agreed.'}, 'question': None,
           'quotes': [{'text': 'A synthetic quoted passage.', 'page': 1}], 'decision': None,
           'allowed_actions': ['approve', 'reject'], **release_3_code_keys(), **extra}
    return {'line': line, **row} if LINES else row


def encounter():
    eid = 'e5c1d3a2-1111-4222-8333-944455556666'
    return {
        'id': eid, 'title': 'Synthetic colonoscopy note', 'created_at': '2026-11-20T10:00:00Z',
        'updated_at': '2026-11-20T10:05:00+00:00', 'state': 'ready', 'state_label': 'Ready for approval',
        'permissions': {'can_review': True},
        'document': {'name': 'synthetic-note.pdf', 'media_type': 'application/pdf', 'size': 1024, 'kind': 'upload',
                     'original_url': f'/api/encounters/{eid}/original',
                     'view_url': f'/api/encounters/{eid}/original?view=1', 'view_media_type': 'application/pdf',
                     'converted': False, 'view_conversion': None,
                     'page_check': None},  # release 4.5: a round with no page check
        'context': {'service_date': '2026-11-02', 'insurance': 'medicare'},
        'progress': {'phase': 'done', 'busy': False, 'started_at': '2026-11-20T10:00:01.123Z',
                     'finished_at': '2026-11-20T10:04:59Z', 'server_time': '2026-11-20T10:05:30Z', 'message': '',
                     'can_stop': False, 'can_resume': False, 'can_retry': False, 'error': None},
        'round': {'number': 1, 'trigger': 'upload', 'finished_at': '2026-11-20T10:04:59Z', 'automatic': False,
                  'found_used': 0, **j7_round()},
        'codes': [code_row('45385', 'ready', 'L1'),
                  code_row('45380', 'needs_answer', 'L2', status_label='Needs your answer', allowed_actions=[],
                           question='Was a biopsy taken from a separate site?', units=None)],
        'questions': [{'id': 'q1', 'text': 'Was a biopsy taken from a separate site?', 'codes': ['45380'],
                       **({'lines': ['L2']} if QUESTION_LINES else {}), 'found': None}],
        'answers': [{'question': 'Was it?', 'answer': 'Yes.', 'by': 'Coder1', 'at': '2026-11-20T10:03:00Z',
                     **practice_answer_keys('a1')}],
        'notes': ['The note is not signed.'],
        'readiness': {'draft': True, 'approved': False, 'blockers': ['No code has been approved.']},
        # the PDF report, made since 2026-11-21, listed newest first beside a TXT made before that: an
        # earlier export stays listed as made (the contract's fmt keeps txt and csv for those)
        'reports': [{'id': 'r2', 'kind': 'draft', 'fmt': 'pdf', 'filename': 'CPT-Studio-draft-r1-20261121T100700.pdf',
                     'generated_at': '2026-11-21T10:07:00Z', 'download_url': '/api/reports/r2/download',
                     'current': True},
                    {'id': 'r1', 'kind': 'draft', 'fmt': 'txt', 'filename': 'x.txt',
                     'generated_at': '2026-11-20T10:06:00Z', 'download_url': '/api/reports/r1/download',
                     'current': True}],
        'activity': [{'at': '2026-11-20T10:00:00Z', 'text': 'Uploaded.'}],
        **release_3_encounter_keys(),
        'date_read': None,  # where a batch's document's date, or a single upload's that was read, came from; else null
    }


def session():
    return {'user': {'id': 'u1', 'label': 'Coder1', 'initials': 'C', 'actor_kind': 'human'},
            'workspace': {'id': 'w1', 'name': 'Gastroenterology', 'specialty': 'Gastroenterology',
                          'time_zone': 'America/Los_Angeles'}, 'role': 'reviewer',
            'can_review': True, 'can_manage_team': False,
            'acknowledgement': 'I reviewed this code against the document.',
            'diagnosis_acknowledgement': 'I reviewed this diagnosis against the document.',
            'counts': {'documents': 1, 'queue': 0, **j7_counts(1, 'processing')},  # listing()'s one document
            'billing': None}  # release 4 (lane S0): null while billing is off


def listing():
    # release 2 (R2-19, R2-24): one page of a list, its next cursor and the list's total; each row's opens_pdf
    return {'encounters': [{'id': 'e1', 'title': 'Synthetic', 'state': 'processing', 'state_label': 'Processing',
                            'service_date': None, 'insurance': 'unknown', 'created_at': '2026-11-20T10:00:00Z',
                            'kind': 'paste', 'opens_pdf': False}], 'next': None, 'total': 1, 'workspace': 'w1'}


# Release 4 (lane S0's contract, J1 to J6): the practice's billing as the session's block and the billing answers carry
# it - a prepaid practice using $8.00 of its $16.00 credit limit, a monthly bill, a funds request - each made anew
def billing_session():
    return {'method': 'prepaid', 'price_cents': 800, 'balance_cents': -800, 'held_cents': 0, 'credit_limit_cents': 1600,
            'credit_used_cents': 800, 'available_cents': 800, 'documents_left': 1, 'state': 'low', 'paused': None,
            'can_upload': True, 'can_act': True, 'bill': None, 'unpaid_bill': None, 'funds_request': funds_request()}


def funds_request():
    return {'id': 'f1', 'amount_cents': 4000, 'at': '2026-11-20T10:00:00Z', 'by': 'Coder1', 'answered': False}


def monthly_bill():
    return {'period': '2026-11-01', 'documents': 2, 'amount_cents': 1600, 'paid_cents': 0, 'state': 'open',
            'due_on': '2026-12-15', 'pauses_on': '2026-12-30'}


def billing():
    return {'billing': billing_session(), 'next': None, 'bills': [monthly_bill()], 'funds_requests': [funds_request()],
            'workspace': 'w1',
            'ledger': [{'id': 'l2', 'at': '2026-11-20T10:05:00Z', 'kind': 'credit_limit_changed',
                        'text': 'Credit limit changed by CPT Studio', 'detail': '$16.00', 'document': None,
                        'amount_cents': 0, 'on_bill': False, 'bill_period': None, 'balance_after_cents': -800},
                       {'id': 'l1', 'at': '2026-11-20T10:04:59Z', 'kind': 'document_charge', 'text': 'Document',
                        'detail': None, 'document': {'id': 'e1', 'title': 'Synthetic'}, 'amount_cents': -800,
                        'on_bill': False, 'bill_period': None, 'balance_after_cents': -800}]}


def mutated(make, change):
    value = make()
    change(value)
    return value


def conforming():
    """[schema, value] pairs: each kind as served, and what the contract allows to be null, null."""
    return [['encounter', encounter()], ['session', session()], ['list', listing()],
            ['encounter', mutated(encounter, lambda e: e.update(round=None, codes=[], reports=[]))],
            # the model-words repair (the lead's D1212 (b)): diagnoses with the one optional key, and one without it
            ['encounter', encounter_with_diagnoses()],
            ['encounter', encounter_with_places()],  # release 5.1: a page note with its optional key
            # release 4: the session with billing on, and each billing answer
            ['session', mutated(session, lambda s: s.update(billing=billing_session()))],
            ['session', mutated(session, lambda s: s.update(billing={
                **billing_session(), 'method': 'monthly', 'available_cents': None, 'documents_left': None,
                'state': 'paused', 'paused': 'bill_overdue', 'can_upload': False, 'funds_request': None,
                'bill': monthly_bill(), 'unpaid_bill': {**monthly_bill(), 'state': 'overdue'}}))],
            ['billing', billing()],
            ['billing_funds_request', {'funds_request': funds_request(),
                                       'message': 'CPT Studio received your request for $40.00.'}],
            ['billing_method', {'billing': billing_session(), 'message': 'Your method is now pay as you go.'}],
            ['billing_refused', {'error': 'Uploads are paused.', 'details': {'billing': 'funds'}}]]


def cases():
    """[schema, value] pairs: each kind as served (conforming), and every way a payload can differ from its contract."""
    out = conforming()
    changes = [
        lambda e: e.update(internal_round_id='x'),
        lambda e: e['document'].update(storage_hint='x'),
        lambda e: e['progress'].update(phase_detail='x'),
        lambda e: e['codes'][0].update(decision={**({'id': 'd1'} if DECISION_IDS else {}), 'action': 'approve',
                                                 'by': 'R', 'at': '2026-11-20T10:06:00Z', 'note': '',
                                                 'acknowledgement': 'x'}),
        *([lambda e: e['codes'][0].update(decision={'action': 'approve', 'by': 'R', 'at': '2026-11-20T10:06:00Z',
                                                    'note': ''})] if DECISION_IDS else []),  # a decision without its id
        lambda e: e['document'].pop('view_media_type'),
        lambda e: e['codes'][1].pop('quotes'),
        lambda e: e['document'].update(kind='txt'),
        lambda e: e['document'].update(kind='üpload'),  # a word outside the enum, written as json.dumps writes it
        lambda e: e['document'].update(kind=1.5),
        lambda e: e['document'].update(kind=1e-07),
        lambda e: e['document'].update(kind=None),
        lambda e: e['document'].update(kind=['upload']),
        lambda e: e['document'].update(kind={'a': 'b', 'c': [1, True, None]}),
        lambda e: e['context'].update(insurance=True),
        lambda e: e['progress'].update(server_time=None),
        lambda e: e['progress'].update(server_time='2026-11-20 10:05:30'),
        lambda e: e['progress'].update(error={'text': 'x', 'code': 1}),
        lambda e: e['progress'].update(busy='no'),
        lambda e: e['codes'][0]['quotes'][0].update(page='one'),
        lambda e: e['codes'][0].update(second_check='agrees'),
        lambda e: e['codes'][0].update(units=1.5),
        lambda e: e['codes'][0].update(modifiers='25'),
        lambda e: e['codes'][0].update(modifiers=[25]),
        lambda e: e['codes'][0].update(allowed_actions=['approve', 'escalate']),
        lambda e: e.update(codes={'0': {}}),
        lambda e: e.update(codes=['45385']),
        lambda e: e.update(round={'number': 1, 'trigger': 'upload'}),
        lambda e: e.update(round=5),
        lambda e: e.update(title=None),
        lambda e: e.update(notes=[1, 'x']),
        lambda e: e.update(activity=[{'at': 'yesterday', 'text': 'x'}]),
        lambda e: e['context'].update(service_date='14/10/2026'),
        lambda e: e['readiness'].update(draft='yes'),
        lambda e: e['reports'][0].update(fmt='docx'),  # a format outside the contract's
        lambda e: e.update(**{f'extra_{index:02d}': index for index in range(70)}),  # past the bound of 60
        lambda e: e.update(naïve='x'),
    ]
    out += [['encounter', mutated(encounter, change)] for change in changes]
    out += [['session', mutated(session, lambda s: s.pop('counts'))],
            ['session', mutated(session, lambda s: s.update(role='admin'))],
            ['session', mutated(session, lambda s: s['user'].update(actor_kind='robot', token='t'))],
            ['list', mutated(listing, lambda r: r['encounters'][0].update(kind='upload', extra=1))],
            ['list', mutated(listing, lambda r: r.update(encounters=None))],
            ['list', 'not an object']]
    # release 4: every way a billing payload can differ - a key added or missing, a word outside an enum, a number as
    # text, a null where none is allowed - in the session's block and in each answer
    out += [['session', mutated(session, lambda s: s.pop('billing'))],
            ['session', mutated(session, lambda s: s.update(billing={**billing_session(), 'credits': 2}))],
            ['session', mutated(session, lambda s: s.update(billing={**billing_session(), 'state': 'empty'}))],
            ['session', mutated(session, lambda s: s.update(billing={**billing_session(), 'paused': 'cost'}))],
            ['session', mutated(session, lambda s: s.update(billing={**billing_session(), 'price_cents': '800'}))],
            ['session', mutated(session, lambda s: s.update(billing={**billing_session(), 'credit_used_cents': None}))],
            ['billing', mutated(billing, lambda b: b['ledger'][0].update(kind='credit'))],
            ['billing', mutated(billing, lambda b: b['ledger'][1].update(document={'title': 'Synthetic'}))],
            ['billing', mutated(billing, lambda b: b['bills'][0].update(state='late'))],
            ['billing', mutated(billing, lambda b: b['bills'][0].update(due_on='2026-12-15T00:00:00Z'))],
            ['billing', mutated(billing, lambda b: b.update(next=5))],
            ['billing', mutated(billing, lambda b: b.pop('workspace'))],
            ['billing_funds_request', {'funds_request': {**funds_request(), 'answered': 'no'}, 'message': 'x'}],
            ['billing_method', {'billing': None, 'message': 'x'}],
            ['billing_refused', {'error': 'x', 'details': {'billing': 'paused'}}],
            ['billing_refused', {'error': 'x', 'details': {}}]]
    # the model-words repair (the lead's D1212 (b)): the optional key of another type, null where none is allowed, on a
    # node that names no optional key (a code row), and a key the diagnosis names nowhere beside it
    out += [['encounter', mutated(encounter_with_diagnoses, lambda e: e['diagnoses'][0].update(decidable='yes'))],
            ['encounter', mutated(encounter_with_diagnoses, lambda e: e['diagnoses'][1].update(decidable=None))],
            ['encounter', mutated(encounter_with_diagnoses, lambda e: e['codes'][0].update(decidable=True))],
            ['encounter', mutated(encounter_with_diagnoses, lambda e: e['diagnoses'][2].update(stored_code='x'))]]
    # release 5.1: a page note's optional places - null, a box that is no list, an edge that is no whole number or null -
    # and the box on a quote, whose type names no such key
    noted = [lambda e, places=places: e['codes'][0]['page_note'].update(places=places)
             for places in (None, ['62 101 938 124'], [[62.5, 101, 938, 124]], [[None, 101, 938, 124]])]
    noted.append(lambda e: e['codes'][0]['quotes'][0].update(place=[62, 101, 938, 124]))
    out += [['encounter', mutated(encounter_with_places, change)] for change in noted]
    return out


class ContractReadersAgreeTests(unittest.TestCase):
    def setUp(self):
        self.node = shutil.which('node')
        if self.node is None:
            self.skipTest('node is not here: the walk cannot be run')

    def walk_problems(self, battery):
        done = subprocess.run([self.node, '-e', WALK_READER, str(OPS / 'walk.cjs')], input=json.dumps(battery),
                              capture_output=True, text=True, timeout=60, check=False)
        self.assertEqual(done.returncode, 0, done.stderr[-2000:])
        return json.loads(done.stdout)

    def test_a_conforming_payload_of_each_kind_has_no_difference_for_either_reader(self):
        battery = conforming()
        python = [sc.shape_problems(copy.deepcopy(value), CONTRACT[schema]) for schema, value in battery]
        self.assertEqual(python, [[]] * len(battery))
        self.assertEqual(self.walk_problems(battery), python)
        # release 4: every billing answer the contract names is among them
        self.assertLessEqual({'billing', 'billing_funds_request', 'billing_method', 'billing_refused'},
                             {schema for schema, _value in battery})

    def test_both_readers_give_the_same_sentences_for_every_difference(self):
        battery = cases()
        python = [sc.shape_problems(copy.deepcopy(value), CONTRACT[schema]) for schema, value in battery]
        walk = self.walk_problems(battery)
        self.assertEqual(len(walk), len(battery))
        for (schema, value), expected, found in zip(battery, python, walk):
            with self.subTest(schema=schema, value=json.dumps(value)[:120]):
                self.assertEqual(found, expected)
        # and the battery is not vacuous: every changed payload differs from its contract, one by more than 60
        self.assertTrue(all(problems for problems in python[len(conforming()):]))
        self.assertGreater(max(len(problems) for problems in python), 60)


if __name__ == '__main__':
    unittest.main()
