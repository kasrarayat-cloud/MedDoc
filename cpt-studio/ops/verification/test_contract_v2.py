"""The customer contract of the Fable coding build (ops/verification/customer-contract.json; BUILD-SPEC section 6, client
contract customer-2026-12-31), held to itself, to the tools that read it and to the client build they name. The Django
suite holds the server to the same file (tests/test_api_customer.py, through ops/scan_customer.py's readers). No Django,
no database, no network.

Run from cpt-studio/:  python3 -B -m unittest discover -s ops/verification -p 'test_*.py' -v
"""
import ast
import importlib.util
import json
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
OPS = HERE.parent
APP = OPS.parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules.setdefault(name, module)
    spec.loader.exec_module(module)
    return module


sc = load('cpt_contract_v2_scan', OPS / 'scan_customer.py')
CONTRACT = json.loads((HERE / 'customer-contract.json').read_text(encoding='utf-8'))
ENCOUNTER = CONTRACT['encounter']['keys']
PLACES = {'places': {'items': {'items': 'integer', 'nullable': True}}}  # release 5.1's: a page note's optional key
# ruling DA-18's: the document block's optional keys, a list row's
SIGNED_ADDENDA = {'items': {'keys': {'id': 'string', 'signed': 'string?'}}}
ADDENDA = {'addenda': SIGNED_ADDENDA, 'addenda_coded': SIGNED_ADDENDA, 'can_code_addenda': 'boolean',
           'own_note': 'string'}
ADDENDUM_SIGNED = {'addendum_signed': 'string?'}
SINCE_DAYS = {'since_days': 'integer'}  # and the answer's of ?list=addenda


def literal(path, name):
    for node in ast.parse(path.read_text(encoding='utf-8')).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise AssertionError(f'{name} is not a literal of {path}')


class ContractTests(unittest.TestCase):
    def test_the_vocabulary_and_the_types_name_the_same_states_phases_and_statuses(self):
        vocabulary, types = CONTRACT['vocabulary'], CONTRACT['types']
        # the bulk upload: a document of a batch with no coding round shows one of its own three states besides them
        # (studio.bulk); the list's state filter, the counts and the page's own labels keep the contract's states (the
        # nine, and D572's two since the merge with main's release 4.2)
        self.assertEqual(list(vocabulary['states']) + list(vocabulary['bulk_states']), types['state']['enum'])
        self.assertEqual(vocabulary['bulk_states'], {'reading_date': 'Reading the date of service',
                                                     'needs_date': 'Date of service needed',
                                                     'left_out': 'Left out: not coded'})
        self.assertEqual(vocabulary['phases'], ENCOUNTER['progress']['keys']['phase']['enum'])
        self.assertEqual(list(vocabulary['code_statuses']), types['code']['keys']['status']['enum'])
        self.assertEqual(list(vocabulary['insurance']), types['insurance']['enum'])
        # BUILD-SPEC 5's eight states and their labels, D572's two (the specialty check: a stop, and not coded), and
        # 'earlier': an encounter with no coding round - in this order
        self.assertEqual(list(vocabulary['states'].items()), list({
            'processing': 'Processing', 'stopped': 'Stopped', 'failed': 'Could not finish',
            'awaiting_answer': 'Questions for you', 'needs_review': 'Needs your review', 'ready': 'Ready for approval',
            'reviewed': 'Reviewed', 'no_codes': 'No codes found', 'other_specialty': 'Other specialty?',
            'not_coded': 'Not coded', 'earlier': 'Earlier review'}.items()))

    def test_every_reference_names_a_type_the_contract_defines(self):
        def refs(node):
            if isinstance(node, dict):
                if 'ref' in node:
                    yield node['ref']
                for value in node.values():
                    yield from refs(value)
            elif isinstance(node, list):
                for value in node:
                    yield from refs(value)
        named = set(refs({key: CONTRACT[key] for key in ('types', 'session', 'list', 'encounter', 'members',
                                                          'member_access', 'rate_limited',
                                                          # release 4 (lane S0)
                                                          'billing', 'billing_funds_request', 'billing_method',
                                                          'billing_refused')}))
        self.assertTrue(named)
        self.assertLessEqual(named, set(CONTRACT['types']))

    def test_no_key_of_the_earlier_contract_is_served(self):
        # the earlier pipeline's update, what-changed and history blocks, its proposals and its trace are gone
        for key in ('update', 'earlier_codes', 'what_changed', 'decision_history', 'proposals', 'service_date', 'trace'):
            self.assertNotIn(key, ENCOUNTER, key)
        self.assertEqual(sorted(ENCOUNTER), sorted([
            'id', 'title', 'created_at', 'updated_at', 'state', 'state_label', 'permissions', 'document', 'context',
            'progress', 'round', 'codes', 'questions', 'answers', 'notes', 'readiness', 'reports', 'activity',
            # release 3 (R3-15)
            'diagnoses', 'service_date_corrected', 'can_correct_date',
            # a batch's document's date (the lead's D630), or a single upload's that was read: where it came from, or
            # why it waits
            'date_read']))

    def test_the_tools_name_the_servers_current_client_build(self):
        version = literal(APP / 'studio' / 'client_contract.py', 'VERSION')
        self.assertTrue(re.fullmatch(r'customer-\d{4}-\d{2}-\d{2}', version))
        login = (OPS / 'verify_login.py').read_text(encoding='utf-8')
        self.assertIn(f"CLIENT_HEADER, CLIENT_VERSION = 'X-CPT-Studio-Client', '{version}'", login)
        walk = (OPS / 'walk.cjs').read_text(encoding='utf-8')
        self.assertIn(f"const CLIENT_HEADERS = {{ 'X-CPT-Studio-Client': '{version}' }};", walk)

    def test_release_one_adds_the_team_and_the_limit_answer(self):
        # RELEASE-1-SPEC C4 and C5: the session's can_manage_team, GET api/members and POST api/members/<id>/access (the
        # shapes Lane 2's Team panel is built against) and the 429 answer, each exactly these keys
        self.assertEqual(CONTRACT['session']['keys']['can_manage_team'], 'boolean')
        member = CONTRACT['types']['member']['keys']
        self.assertEqual(sorted(member), sorted(['id', 'label', 'username', 'role', 'active', 'actor_kind', 'last_sign_in',
                                                 'password_change_required']))
        self.assertEqual(member['actor_kind'], {'enum': ['human', 'agent']})
        self.assertEqual(member['last_sign_in'], 'iso?')
        self.assertEqual(CONTRACT['members'], {'keys': {'members': {'items': {'ref': 'member'}}}})
        self.assertEqual(CONTRACT['member_access'], {'keys': {'member': {'ref': 'member'}}})
        self.assertEqual(CONTRACT['rate_limited'], {'keys': {'error': {'enum': ['rate_limited']},
                                                             'retry_after': 'integer'}})
        # the member's username key (the lead's shape, which Lane 2's Team panel reads) is the one key of the type the
        # denylist forbids elsewhere: a reader of this payload exempts it, and nothing else of it is forbidden
        denylist = json.loads((HERE / 'customer-denylist.json').read_text(encoding='utf-8'))
        self.assertEqual(set(member) & set(denylist['forbidden_keys']), {'username'})
        self.assertEqual(sc.shape_problems({'error': 'rate_limited', 'retry_after': 42}, CONTRACT['rate_limited']), [])
        self.assertTrue(sc.shape_problems({'error': 'rate_limited'}, CONTRACT['rate_limited']))

    def test_release_two_pages_the_list_and_says_which_rows_open_a_pdf(self):
        # RELEASE-2-SPEC R2-19, R2-16 and R2-24: a list answer is one page - its rows, the next page's cursor and, on a
        # first page, the list's total, each nullable - and each row says whether its first stored file is a small PDF
        self.assertEqual(CONTRACT['list']['keys'], {'encounters': {'items': {'ref': 'list_row'}}, 'next': 'string?',
                                                    'total': 'integer?', 'workspace': 'string'})
        row = CONTRACT['types']['list_row']['keys']
        self.assertEqual(sorted(row), sorted(['id', 'title', 'state', 'state_label', 'service_date', 'insurance',
                                              'created_at', 'kind', 'opens_pdf']))
        self.assertEqual(row['opens_pdf'], 'boolean')
        page = {'encounters': [], 'next': '20261126T101500.123456Z~0b7f3a52-9c1e-4d2a-8f61-2a9e5d0c4b17', 'total': None,
                'workspace': 'fa000000-0000-4000-8000-000000000002'}  # the practice it was read in (I1-2)
        self.assertEqual(sc.shape_problems(page, CONTRACT['list']), [])
        self.assertEqual(sc.shape_problems({**page, 'next': None, 'total': 0}, CONTRACT['list']), [])
        self.assertEqual(sc.shape_problems({**page, 'workspace': None}, CONTRACT['list']),
                         ['$.workspace: null where the contract has string'])
        # release 1's whole-list answer is now a difference: a reader of it would take a page for the whole practice
        self.assertEqual(sc.shape_problems({'encounters': []}, CONTRACT['list']),
                         ['$.next: missing (the contract lists it)', '$.total: missing (the contract lists it)',
                          '$.workspace: missing (the contract lists it)'])
        self.assertTrue(sc.shape_problems({'encounters': [], 'next': 5, 'total': '1'}, CONTRACT['list']))
        denylist = json.loads((HERE / 'customer-denylist.json').read_text(encoding='utf-8'))
        self.assertFalse({'next', 'total', 'opens_pdf'} & set(denylist['forbidden_keys']))
        self.assertIn('POST /api/encounters/search', CONTRACT['about'])

    def test_release_three_adds_its_keys_always_present_and_nullable_where_they_do_not_apply(self):
        # RELEASE-3 R3-15 with D-X-74 (a): every new key is on every encounter and row, [] or null where it does not
        # apply - so the flags-off shape below is a whole encounter, and a key left out is a difference
        types = CONTRACT['types']
        self.assertEqual(sorted(types['code']['keys']), sorted([
            'line', 'code', 'units', 'modifiers', 'status', 'status_label', 'reason', 'second_check', 'question',
            'quotes', 'decision', 'allowed_actions', 'diagnoses', 'second_check_diagnoses', 'reference',
            'page_note',  # release 4.5 (its own test below)
            'anesthesia', 'second_check_anesthesia', 'base_units']))  # the anesthesia build's S6 (its own test below)
        self.assertEqual(types['code']['keys']['second_check_diagnoses'], {'items': {'ref': 'pointer'}, 'nullable': True})
        self.assertEqual(types['code']['keys']['reference'], {'nullable': True, 'keys': {'text': 'string'}})
        self.assertEqual(types['pointer'], {'keys': {'letter': 'string?', 'line': 'string', 'code': 'string?'}})
        self.assertEqual(sorted(types['diagnosis']['keys']), sorted([
            'line', 'letter', 'code', 'title', 'status', 'status_label', 'reason', 'second_check', 'question', 'quotes',
            'reference', 'decision', 'allowed_actions', 'page_note']))  # release 4.5 (its own test below)
        self.assertEqual(types['reference']['keys']['state']['enum'], CONTRACT['vocabulary']['reference_states'])
        self.assertTrue(types['found']['nullable'])
        self.assertEqual(types['found']['keys']['state']['enum'], CONTRACT['vocabulary']['found_states'])
        self.assertEqual(types['question']['keys']['found'], {'ref': 'found'})
        self.assertEqual(types['answer']['keys']['kind']['enum'], CONTRACT['vocabulary']['answer_kinds'])
        self.assertEqual(ENCOUNTER['round']['keys']['automatic'], 'boolean')
        self.assertEqual(ENCOUNTER['round']['keys']['found_used'], 'integer')  # refutation round 1, truth-5
        self.assertEqual(CONTRACT['session']['keys']['diagnosis_acknowledgement'], 'string')
        self.assertIn('answering', ENCOUNTER['progress']['keys']['phase']['enum'])
        # the shapes with nothing of release 3 in them: a release-2 code row, question and answer carrying the new keys
        # empty pass; the same rows without them do not
        code = {'line': 'L1', 'code': '45385', 'units': 1, 'modifiers': [], 'status': 'ready',
                'status_label': 'Ready for approval', 'reason': '', 'second_check': {'agrees': True, 'reason': None},
                'question': None, 'quotes': [], 'decision': None, 'allowed_actions': []}
        empty = {'diagnoses': [], 'second_check_diagnoses': None, 'reference': None,
                 'page_note': None,  # and release 4.5's, null where the round has no page check
                 'anesthesia': None, 'second_check_anesthesia': None, 'base_units': None}  # and the anesthesia S6's
        self.assertEqual(sc.shape_problems({**code, **empty}, {'ref': 'code'}), [])
        self.assertTrue(sc.shape_problems(code, {'ref': 'code'}))
        question = {'id': 'q', 'text': 'Which?', 'codes': [], 'lines': []}
        self.assertEqual(sc.shape_problems({**question, 'found': None}, {'ref': 'question'}), [])
        self.assertTrue(sc.shape_problems(question, {'ref': 'question'}))
        answer = {'question': 'Which?', 'answer': 'This.', 'by': 'Reviewer', 'at': '2026-11-28T10:00:00Z'}
        practice = {'kind': 'practice', 'id': 'a', 'quotes': [], 'reading': None, 'withdrawn': None, 'can_change': False}
        self.assertEqual(sc.shape_problems({**answer, **practice}, {'ref': 'answer'}), [])
        self.assertTrue(sc.shape_problems(answer, {'ref': 'answer'}))
        found = {'id': 'f', 'state': 'conflicting', 'reading': None, 'quotes': [{'text': 'A.', 'page': None}],
                 'options': [{'text': 'A.', 'page': None, 'choice': 'The document says: «A.»'}]}
        self.assertEqual(sc.shape_problems(found, {'ref': 'found'}), [])
        self.assertTrue(sc.shape_problems({**found, 'state': 'used'}, {'ref': 'found'}))
        # none of the new keys is one the denylist forbids
        denylist = json.loads((HERE / 'customer-denylist.json').read_text(encoding='utf-8'))
        new_keys = {'diagnoses', 'second_check_diagnoses', 'reference', 'letter', 'title', 'state', 'text',
                    'checked_on_read', 'found', 'reading', 'options', 'choice', 'kind', 'withdrawn', 'can_change',
                    'service_date_corrected', 'can_correct_date', 'automatic', 'found_used', 'diagnosis_acknowledgement',
                    'date'}
        self.assertFalse(new_keys & set(denylist['forbidden_keys']))

    def test_release_four_adds_the_billing_block_null_while_off_and_its_three_answers(self):
        # release 4 (lane S0's contract freeze; /home/claude/cpt-r4-20261130/s0/CONTRACT.md section J): the session's
        # billing is always present - null while billing is off - and the billing answers are exactly these keys
        self.assertEqual(CONTRACT['session']['keys']['billing'], {'ref': 'billing_session', 'nullable': True})
        self.assertEqual(sorted(CONTRACT['billing']['keys']), sorted(['billing', 'ledger', 'next', 'bills',
                                                                       'funds_requests', 'workspace']))
        self.assertEqual(CONTRACT['billing_funds_request'], {'keys': {'funds_request': {'ref': 'funds_request'},
                                                                      'message': 'string'}})
        self.assertEqual(CONTRACT['billing_method'], {'keys': {'billing': {'ref': 'billing_session'},
                                                               'message': 'string'}})
        refused = {'error': 'Uploads, and retries of documents not yet charged, are paused.',
                   'details': {'billing': 'funds'}}
        self.assertEqual(sc.shape_problems(refused, CONTRACT['billing_refused']), [])
        self.assertTrue(sc.shape_problems({**refused, 'details': {}}, CONTRACT['billing_refused']))
        self.assertTrue(sc.shape_problems({**refused, 'details': {'billing': 'cost'}}, CONTRACT['billing_refused']))
        self.assertIn('GET /api/billing', CONTRACT['about'])

    def test_release_four_five_adds_the_page_check_and_each_lines_page_note_null_where_none(self):
        # release 4.5 (the page warnings; studio.pagecheck): document.page_check and every code's and diagnosis's
        # page_note are always present - null where the round has no page check - and exactly these shapes
        types = CONTRACT['types']
        self.assertEqual(ENCOUNTER['document']['keys']['page_check'], {'ref': 'page_check'})
        self.assertEqual(types['code']['keys']['page_note'], {'ref': 'page_note'})
        self.assertEqual(types['diagnosis']['keys']['page_note'], {'ref': 'page_note'})
        self.assertTrue(types['page_check']['nullable'] and types['page_note']['nullable'])
        self.assertEqual(sorted(types['page_check']['keys']), ['pages', 'state', 'text', 'warnings'])
        self.assertEqual(types['page_check']['keys']['state']['enum'], ['checked', 'partly_checked', 'not_checked'])
        self.assertEqual(types['page_warning']['keys']['kind']['enum'],
                         ['picture', 'drawn_text', 'hidden_text', 'low_resolution', 'sideways', 'form_fields', 'xfa'])
        self.assertEqual(types['page_note']['keys']['kinds'], {'items': {'enum': ['picture', 'drawn_text', 'hidden_text',
                                                                                  'form_fields']}})
        check = {'state': 'partly_checked', 'pages': 260, 'text': 'Pages 201\u2013260 were not checked.',
                 'warnings': [{'kind': 'picture', 'pages': [2], 'text': 'Page 2 is a picture of a page.'},
                              {'kind': 'xfa', 'pages': [], 'text': 'This file is an XFA form.'}]}
        self.assertEqual(sc.shape_problems(check, {'ref': 'page_check'}), [])
        self.assertEqual(sc.shape_problems(None, {'ref': 'page_check'}), [])
        self.assertEqual(sc.shape_problems({**check, 'state': 'not_checked', 'pages': None, 'warnings': []},
                                           {'ref': 'page_check'}), [])
        self.assertTrue(sc.shape_problems({**check, 'state': 'unknown'}, {'ref': 'page_check'}))
        self.assertTrue(sc.shape_problems({**check, 'warnings': [{'kind': 'blurry', 'pages': [1], 'text': 'x'}]},
                                          {'ref': 'page_check'}))
        # release 4.7: every note that is not null carries reads (null, or one word per quote)
        note = {'kinds': ['picture'], 'pages': [2], 'text': 'The quotes for this code come from page 2.', 'reads': None}
        self.assertEqual(sc.shape_problems(note, {'ref': 'page_note'}), [])
        self.assertTrue(sc.shape_problems({**note, 'kinds': ['sideways']}, {'ref': 'page_note'}))
        self.assertTrue(sc.shape_problems({**note, 'page': 2}, {'ref': 'page_note'}))
        denylist = json.loads((HERE / 'customer-denylist.json').read_text(encoding='utf-8'))
        self.assertFalse({'page_check', 'page_note', 'warnings', 'kinds', 'pages'} & set(denylist['forbidden_keys']))
        self.assertIn('document.page_check', CONTRACT['about'])

    def test_an_addendum_adds_its_address_and_its_time_to_the_document_it_adds_to(self):
        # ruling DA-18: served on a dictated note with signed addenda, those its codes were made without and those they
        # were made with, and on no other document; the offer to code it with them only where it is made, and the
        # note's address only to its own doctor, where the coding asks a question
        self.assertEqual(ENCOUNTER['document']['optional'], ADDENDA)
        self.assertFalse(set(ADDENDA) & set(ENCOUNTER['document']['keys']))
        addenda = SIGNED_ADDENDA
        one = {'id': 'e5c1d3a2-1111-4222-8333-944455556666', 'signed': '14 Jan 2027, 11:00 PM PST'}
        for given in ([], [one], [one, {**one, 'signed': None}]):
            self.assertEqual(sc.shape_problems(given, addenda), [])
        self.assertTrue(sc.shape_problems([{**one, 'title': 'Addendum'}], addenda))
        self.assertTrue(sc.shape_problems(None, addenda))
        denylist = json.loads((HERE / 'customer-denylist.json').read_text(encoding='utf-8'))
        self.assertFalse({*ADDENDA, 'signed'} & set(denylist['forbidden_keys']))
        for key in ADDENDA:
            self.assertIn(f'document.{key} ', CONTRACT['about'])

    def test_an_addendum_adds_its_time_to_the_row_of_the_document_it_adds_to(self):
        # ruling DA-18: served on the row of a dictated note with signed addenda, and on no other row
        row = CONTRACT['types']['list_row']
        self.assertEqual(row['optional'], ADDENDUM_SIGNED)
        self.assertNotIn('addendum_signed', row['keys'])
        one = {'id': 'e5c1d3a2-1111-4222-8333-944455556666', 'title': 'Synthetic note', 'state': 'ready',
               'state_label': 'Ready for approval', 'service_date': None, 'insurance': 'unknown',
               'created_at': '2027-01-14T18:00:00+00:00', 'kind': 'dictated', 'opens_pdf': False}
        for more in ({}, {'addendum_signed': '14 Jan 2027, 11:00 PM PST'}, {'addendum_signed': None}):
            self.assertEqual(sc.shape_problems({**one, **more}, {'ref': 'list_row'}), [], more)
        self.assertEqual(sc.shape_problems({**one, 'addendum_signed': 1}, {'ref': 'list_row'}),
                         ['$.addendum_signed: number where the contract has string?'])
        denylist = json.loads((HERE / 'customer-denylist.json').read_text(encoding='utf-8'))
        self.assertNotIn('addendum_signed', denylist['forbidden_keys'])
        self.assertTrue(sc.shape_problems({**one, 'kind': 'text'}, {'ref': 'list_row'}))
        self.assertTrue(sc.shape_problems('dictated', {'ref': 'kind'}))  # its own page's block keeps paste
        self.assertIn('adds addendum_signed', CONTRACT['about'])

    def test_the_list_of_the_addenda_says_how_far_it_looks_back(self):
        # ruling DA-18: its days, always a number; no other list is served the key
        page = {'encounters': [], 'next': None, 'total': 0, 'workspace': 'fa000000-0000-4000-8000-000000000002'}
        self.assertEqual(CONTRACT['list']['optional'], SINCE_DAYS)
        self.assertNotIn('since_days', CONTRACT['list']['keys'])
        for more in ({}, {'since_days': 7}, {'since_days': 15}):
            self.assertEqual(sc.shape_problems({**page, **more}, CONTRACT['list']), [], more)
        for wrong in ('7', None):
            self.assertTrue(sc.shape_problems({**page, 'since_days': wrong}, CONTRACT['list']), wrong)
        denylist = json.loads((HERE / 'customer-denylist.json').read_text(encoding='utf-8'))
        self.assertNotIn('since_days', denylist['forbidden_keys'])
        for named in ('?list=addenda', 'since_days'):
            self.assertIn(named, CONTRACT['about'])

    def test_release_four_seven_adds_each_quotes_second_reading_to_the_page_note(self):
        # release 4.7 (the quote check): page_note.reads - null, or one of five words per quote, on every note that is
        # not null; a name the denylist does not forbid
        types = CONTRACT['types']
        self.assertEqual(types['page_note']['keys']['reads'],
                         {'items': {'enum': ['as_written', 'other_words', 'not_on_page', 'unreadable', 'not_read']},
                          'nullable': True})
        self.assertEqual(sorted(types['page_note']['keys']), ['kinds', 'pages', 'reads', 'text'])
        note = {'kinds': ['drawn_text'], 'pages': [1, 2], 'text': 'Checked by a second reading of the page image.',
                'reads': ['as_written', 'not_read']}
        self.assertEqual(sc.shape_problems(note, {'ref': 'page_note'}), [])
        self.assertEqual(sc.shape_problems({**note, 'reads': None}, {'ref': 'page_note'}), [])
        self.assertTrue(sc.shape_problems({**note, 'reads': ['found']}, {'ref': 'page_note'}))
        missing = {key: value for key, value in note.items() if key != 'reads'}
        self.assertTrue(sc.shape_problems(missing, {'ref': 'page_note'}))
        denylist = json.loads((HERE / 'customer-denylist.json').read_text(encoding='utf-8'))
        self.assertNotIn('reads', denylist['forbidden_keys'])
        self.assertIn('page_note adds reads', CONTRACT['about'])

    def test_a_vendor_or_a_machinery_key_in_a_customer_payload_is_a_hit(self):
        # the denylist reads every key and every value of what the contract serves
        ctx = sc.scan_context()
        hits = sc.scan_json({'codes': [{'reason': 'Read by claude-fable-5-2.', 'reader_run': 'x'}]}, ctx)
        found = {hit['id'] for hit in hits}
        self.assertIn('forbidden_key', found)
        self.assertIn('model_id', found)
        self.assertEqual(sc.scan_json({'codes': [{'reason': 'Biopsies were taken (page 1).'}]}, ctx), [])

    def test_the_model_words_repair_makes_decidable_a_diagnosiss_one_optional_key(self):
        # the lead's D1212 (b): served on a diagnosis whose code the vendor-name filter rewrote, and on no other - so a
        # key the node names beside its keys ("optional"), never among them, held to its node when present; read the
        # same by both readers (ops/test_walk_contract.py) and by tests/frontend/app.test.cjs's
        types = CONTRACT['types']
        self.assertEqual(types['diagnosis']['optional'], {'decidable': 'boolean'})
        self.assertNotIn('decidable', types['diagnosis']['keys'])

        def optional(node):
            if isinstance(node, dict):
                if 'optional' in node:
                    yield node['optional']
                for value in node.values():
                    yield from optional(value)
            elif isinstance(node, list):
                for value in node:
                    yield from optional(value)
        self.assertEqual(list(optional({key: value for key, value in CONTRACT.items() if key != 'about'})),
                         [{'decidable': 'boolean'}, PLACES, ADDENDUM_SIGNED, SINCE_DAYS, ADDENDA])  # each later one its
        # own test
        item = {'line': 'D1', 'letter': 'A', 'code': 'The system', 'title': None, 'status': 'ready',
                'status_label': 'Ready for approval', 'reason': 'Stated.',
                'second_check': {'agrees': True, 'reason': 'Agreed.'}, 'question': None, 'quotes': [],
                'reference': {'state': 'not_a_shape', 'text': 'Written as the system: not an ICD-10-CM code shape.',
                              'checked_on_read': False},
                'decision': None, 'allowed_actions': ['approve', 'reject'], 'page_note': None}
        for decidable in ((), (('decidable', True),), (('decidable', False),)):
            self.assertEqual(sc.shape_problems({**item, **dict(decidable)}, {'ref': 'diagnosis'}), [], decidable)
        self.assertEqual(sc.shape_problems({**item, 'decidable': 'yes'}, {'ref': 'diagnosis'}),
                         ['$.decidable: string where the contract has boolean'])
        self.assertEqual(sc.shape_problems({**item, 'decidable': None}, {'ref': 'diagnosis'}),
                         ['$.decidable: null where the contract has boolean'])
        self.assertEqual(sc.shape_problems({**item, 'stored_code': 'x'}, {'ref': 'diagnosis'}),
                         ['$.stored_code: not in the customer contract'])
        code = {'line': 'L1', 'code': '45385', 'units': 1, 'modifiers': [], 'status': 'ready',
                'status_label': 'Ready for approval', 'reason': '', 'second_check': {'agrees': True, 'reason': None},
                'question': None, 'quotes': [], 'decision': None, 'allowed_actions': [], 'diagnoses': [],
                'second_check_diagnoses': None, 'reference': None, 'page_note': None,
                # and the anesthesia build's S6 keys every code row carries (null on a line of any other round)
                'anesthesia': None, 'second_check_anesthesia': None, 'base_units': None}
        self.assertEqual(sc.shape_problems(code, {'ref': 'code'}), [])
        self.assertEqual(sc.shape_problems({**code, 'decidable': True}, {'ref': 'code'}),
                         ['$.decidable: not in the customer contract'])
        denylist = json.loads((HERE / 'customer-denylist.json').read_text(encoding='utf-8'))
        self.assertNotIn('decidable', denylist['forbidden_keys'])
        self.assertIn('a diagnosis whose code the vendor-name filter rewrote', CONTRACT['about'])
        self.assertIn('"optional"', CONTRACT['about'])

    def test_release_five_one_makes_places_the_page_notes_one_optional_key(self):
        # release 5.1 (R51-2, R51-3): served beside a list of reads when a quote has a place, on no other note - a box
        # of whole numbers or null for each quote; a name the denylist does not forbid
        types = CONTRACT['types']
        self.assertEqual(types['page_note']['optional'], PLACES)
        self.assertNotIn('places', types['page_note']['keys'])
        note = {'kinds': ['picture'], 'pages': [2], 'text': 'Checked by a second reading of the page image.',
                'reads': ['as_written', 'not_on_page']}
        for places in ([[62, 101, 938, 124], None], [None, [62, 101, 938, 124]]):
            self.assertEqual(sc.shape_problems({**note, 'places': places}, {'ref': 'page_note'}), [], places)
        for places in (None, [[62.5, 101, 938, 124]], [True], ['62 101 938 124'], [[None, 101, 938, 124]]):
            with self.subTest(places=places):
                self.assertTrue(sc.shape_problems({**note, 'places': places}, {'ref': 'page_note'}))
        quote = {'text': 'Made-up words.', 'page': 2}
        self.assertTrue(sc.shape_problems({**quote, 'place': [62, 101, 938, 124]}, {'ref': 'quote'}))  # no quote's key
        denylist = json.loads((HERE / 'customer-denylist.json').read_text(encoding='utf-8'))
        self.assertNotIn('places', denylist['forbidden_keys'])
        self.assertIn('page_note may add places', CONTRACT['about'])


if __name__ == '__main__':
    unittest.main()
