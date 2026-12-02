"""The note writer's answer schema and its strict reading (lane N; DS-22's schema.py as revision 5 cuts it; N1).

Each test names the bad shape it fails on: the chosen template nameable in `better_template` (V1-D-21); a removed field
(`wording`, `group`, `group_sources`, `turned_off_section`); an optional property or a union; transcript or template
prose reaching the schema; an answer read with a repeated key, NaN, an unstorable character or a property the schema
does not have; a finding fact keyed by its position instead of its item's stable id.
"""
import json

from django.test import SimpleTestCase

from dictation.note import schema
from tests import dictation_note_support as ns


def walk(node, path=()):
    yield path, node
    if isinstance(node, dict):
        for key, value in node.items():
            yield from walk(value, path + (key,))
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from walk(value, path + (index,))


class AnswerSchemaTests(SimpleTestCase):
    def test_better_template_names_only_the_other_enabled_templates(self):
        built = schema.answer_schema(ns.COLONOSCOPY, ['gi.colonoscopy', 'gi.egd', 'gi.egd'])
        enum = built['properties']['template_fit']['properties']['better_template']['enum']
        self.assertEqual(enum, ['', 'gi.egd'])
        self.assertNotIn('gi.colonoscopy', enum)
        built = schema.answer_schema(ns.EGD, ['gi.colonoscopy', 'gi.egd'])
        self.assertEqual(built['properties']['template_fit']['properties']['better_template']['enum'],
                         ['', 'gi.colonoscopy'])

    def test_every_object_closed_every_property_required_and_no_union(self):
        built = schema.answer_schema(ns.COLONOSCOPY, ['gi.egd'])
        for path, node in walk(built):
            if isinstance(node, dict) and node.get('type') == 'object':
                self.assertIs(node.get('additionalProperties'), False, path)
                self.assertEqual(sorted(node['required']), sorted(node['properties']), path)
            if isinstance(node, dict):
                for union in ('anyOf', 'oneOf', 'allOf', 'not'):
                    self.assertNotIn(union, node, path)
                self.assertNotIsInstance(node.get('type'), list, path)

    def test_no_removed_field_anywhere(self):
        text = json.dumps(schema.answer_schema(ns.COLONOSCOPY, ['gi.egd']))
        for removed in schema.REMOVED_FIELDS:
            self.assertNotIn(f'"{removed}"', text, removed)
        built = schema.answer_schema(ns.COLONOSCOPY, ['gi.egd'])
        why = built['properties']['set_aside']['items']['properties']['why']['enum']
        self.assertEqual(why, list(schema.WHY))
        self.assertNotIn('turned_off_section', why)

    def test_the_schema_holds_only_the_templates_keys_and_ids(self):
        """A canary in every prose field of the template (titles, cues, instructions, questions, labels, the fixed
        line) never reaches the schema; the schema takes no transcript, typed field or setting at all."""
        canary = 'ZZCANARYZZ'
        template = json.loads(json.dumps(ns.COLONOSCOPY))
        template['title'] = template['print_title'] = canary
        template['sedation_elsewhere_line'] = template['sedation_elsewhere_choice'] = canary
        for section in template['sections']:
            section['title'] = section['speak'] = section['instruct'] = canary
        for fact in template['facts']:
            fact['ask'] = fact['label'] = fact['why'] = canary
            fact['applies'] = canary
        text = json.dumps(schema.answer_schema(template, ['gi.egd']))
        self.assertNotIn(canary, text)
        section_enum = schema.answer_schema(template, [])['properties']['sections']['items']['properties']['section']
        self.assertEqual(section_enum['enum'], [section['key'] for section in template['sections']])


def raw(**changes):
    base = ns.answer({'procedure': [[ns.sentence(ns.src('S1', 'The scope was advanced.'))]],
                      'findings': [[ns.sentence(ns.src('S2', 'A polyp.'))], [ns.sentence(ns.src('S3', 'A cyst.'))]]},
                     facts=[ns.fact('indication_type', 'not_dictated'),
                            ns.fact('lesion_site', 'dictated', ns.src('S3', 'A cyst.'), item=2)],
                     set_aside=[ns.aside('S1', 'um')])
    base.update(changes)
    return base


class ReadAnswerTests(SimpleTestCase):
    def assertUnreadable(self, text, reason, **kwargs):
        with self.assertRaises(schema.AnswerUnreadable) as caught:
            schema.read_answer(text, **kwargs)
        self.assertEqual(caught.exception.reason, reason)

    def test_strict_json(self):
        good = json.dumps(raw())
        self.assertEqual(schema.read_answer(good)['schema'], schema.STORED_SCHEMA)
        repeated = good.replace('{"fits": true,', '{"fits": true, "fits": true,', 1)
        self.assertNotEqual(repeated, good)
        self.assertUnreadable(repeated, 'repeated_key')
        self.assertUnreadable(good.replace('"item": 0', '"item": NaN', 1), 'json')
        self.assertUnreadable(good.replace('"item": 0', '"item": Infinity', 1), 'json')
        self.assertUnreadable(good.replace('synthetic', 'syn\\u0000thetic', 1), 'unstorable')
        self.assertUnreadable(good.replace('synthetic', 'syn\\ud800thetic', 1), 'unstorable')
        self.assertUnreadable(good[:-1], 'json')
        self.assertUnreadable(b'\xff' + good.encode(), 'encoding')
        self.assertUnreadable(12, 'type')

    def test_exactly_the_schemas_shape(self):
        for broken in (
                {**raw(), 'extra': 1},
                {key: value for key, value in raw().items() if key != 'facts'},
                raw(template_fit={'fits': 'true', 'better_template': '', 'why': ''}),
                raw(template_fit={'fits': True, 'better_template': '', 'why': '', 'group': ''}),
                raw(sections=[{'section': 'procedure', 'items': [{'sentences': [], 'group': ''}]}]),
                raw(sections=[{'section': 'procedure', 'items': [{'sentences': [
                    {'text': 'x', 'sources': [ns.src('S1')], 'wording': ''}]}]}]),
                raw(sections=[{'section': 'procedure', 'items': [{'sentences': [{'text': 'x', 'sources': []}]}]}]),
                raw(facts=[{**ns.fact('indication_type', 'dictated'), 'item': True}]),
                raw(facts=[{**ns.fact('indication_type', 'dictated'), 'item': -1}]),
                raw(facts=[{**ns.fact('indication_type', 'dictated'), 'item': 1.0}]),
                raw(facts=[ns.fact('indication_type', 'stated')]),
                raw(set_aside=[ns.aside('S1', 'um', why='turned_off_section')]),
                raw(set_aside=[{**ns.aside('S1', 'um'), 'kept_as': [{'segment': 'S1'}]}])):
            with self.subTest(broken=json.dumps(broken)[:120]):
                with self.assertRaises(schema.AnswerUnreadable):
                    schema.read_answer(json.dumps(broken))

    def test_no_section_twice_and_enums_case_insensitive(self):
        twice = raw(sections=[{'section': 'procedure', 'items': []}, {'section': 'PROCEDURE', 'items': []}])
        self.assertUnreadable(json.dumps(twice), 'section_twice')
        upper = raw(set_aside=[ns.aside('S1', 'um', why='Filler')],
                    facts=[ns.fact('Indication_Type', 'Not_Dictated')])
        read = schema.read_answer(json.dumps(upper))
        self.assertEqual(read['set_aside'][0]['why'], 'filler')
        self.assertEqual((read['facts'][0]['fact'], read['facts'][0]['status']), ('indication_type', 'not_dictated'))

    def test_the_templates_own_keys_when_the_template_is_given(self):
        others = ['gi.egd']
        self.assertUnreadable(json.dumps(raw(sections=[{'section': 'organs', 'items': []}])), 'section_unknown',
                              template=ns.COLONOSCOPY, other_template_ids=others)
        self.assertUnreadable(json.dumps(raw(facts=[ns.fact('organ', 'dictated')])), 'fact_unknown',
                              template=ns.COLONOSCOPY, other_template_ids=others)
        self.assertUnreadable(json.dumps(raw(template_fit={'fits': True, 'better_template': 'gi.flexsig', 'why': ''})),
                              'better_template', template=ns.COLONOSCOPY, other_template_ids=others)
        # the chosen id is read (and then read as empty by the fit check: V1-D-21), never refused here
        chosen = schema.read_answer(json.dumps(raw(template_fit={'fits': True, 'better_template': 'gi.colonoscopy',
                                                                 'why': ''})),
                                    template=ns.COLONOSCOPY, other_template_ids=others)
        self.assertEqual(chosen['template_fit']['better_template'], 'gi.colonoscopy')

    def test_stable_ids_and_finding_facts_rekeyed_to_their_items(self):
        read = schema.read_answer(json.dumps(raw()), template=ns.COLONOSCOPY, other_template_ids=['gi.egd'])
        items = [(section['section'], [item['id'] for item in section['items']]) for section in read['sections']]
        self.assertEqual(items, [('procedure', ['i1']), ('findings', ['i2', 'i3'])])
        sentences = [sentence['id'] for section in read['sections'] for item in section['items']
                     for sentence in item['sentences']]
        self.assertEqual(sentences, ['s1', 's2', 's3'])
        self.assertEqual([entry['id'] for entry in read['set_aside']], ['a1'])
        by_fact = {fact['fact']: fact for fact in read['facts']}
        self.assertEqual(by_fact['indication_type']['item'], '')
        self.assertEqual((by_fact['lesion_site']['item'], by_fact['lesion_site']['item_number']), ('i3', 2))
        out_of_range = schema.read_answer(json.dumps(raw(facts=[ns.fact('lesion_site', 'dictated', item=7),
                                                               ns.fact('indication_type', 'dictated', item=1)])),
                                          template=ns.COLONOSCOPY, other_template_ids=['gi.egd'])
        self.assertEqual([fact['item'] for fact in out_of_range['facts']], [None, None])

    def test_answer_sha256_is_of_the_canonical_json(self):
        read = schema.read_answer(json.dumps(raw()))
        shuffled = json.loads(json.dumps(read, sort_keys=False))
        self.assertEqual(schema.answer_sha256(read), schema.answer_sha256(dict(reversed(list(shuffled.items())))))
        changed = json.loads(json.dumps(read))
        changed['set_aside'][0]['words'] = 'uh'
        self.assertNotEqual(schema.answer_sha256(read), schema.answer_sha256(changed))
