"""The note writer's answer schema and its strict reading (lane N; DS-22's schema.py as revision 5 cuts it; N1).

Each test names the bad shape it fails on: the chosen template nameable in `better_template` (V1-D-21); a removed field
(`wording`, `group`, `group_sources`, `turned_off_section`); an optional property or a union; transcript or template
prose reaching the schema; an answer read with a repeated key, NaN, an unstorable character or a property the schema
does not have; a finding fact keyed by its position instead of its item's stable id.

Table sections (the lead's D777; lane B's BUILD-PLAN 3.3-3.4), with the made-up @4 fixture of
tests/dictation_table_support.py: a table template's `tables` not closed, not required, a union, or a column of another
table offered; a table key the request never carries let through; a table answer refused, or stored otherwise than as
note-answer@2 (each row an item before its section's sentences, each cell a sentence with its column); with the
template, a table missing or extra, a column of another table, or a cell with no source read. And every template
without a table, its answer schema and its stored answers measured on release 4.2's code and pinned byte for byte.
MOVED by lane B's B6j (the lead's D885 (1)), deliberately: a table template's schema asks `tags` of every source and
set-aside entry, the citation first in its `required` orders, and its answer is read LABELLED and stored as note-answer@3
(an untagged one refused) - so these table tests read labelled answers (tests/dictation_table_support.tag).
"""
import hashlib
import json

from django.test import SimpleTestCase

from dictation import library
from dictation.note import schema
from dictation.note import request as note_request
from tests import dictation_note_support as ns
from tests import dictation_table_support as tables
from tests import dictation_template_fixtures as fixtures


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


# --- every path without a table stays release 4.2's, byte for byte (BUILD-PLAN 5.1's identity pins) -----------------

def offered_pairs():
    """(category, template) of every template a practice is offered, category by category (the general set in each),
    as the request builds it for that category (dictation.note.request.for_draft)."""
    for category in library.OFFERED:
        for template_id, version in library.offered(category):
            yield category, library.load(template_id, version)


def has_table(template) -> bool:
    return any(section.shape == 'table' for section in template.sections)


def fixed_answers():
    """(name, FixedDictation) of every hand-written answer the identity pins measure (tests/dictation_template_fixtures.py
    without_tables): the walk's three (replay_answers.FIXED), one per D562 template without a table, and in place of
    vein.duplex@3's (a table template: its answer and note are new) vein.duplex@2's, the version it replaced, as 4.2
    offered it - a draft written in it before the change reads, composes and is checked as at 4.2."""
    yield from fixtures.without_tables()


# The sha256 of the canonical JSON of each offered template's answer schema, in each category it is offered, and of
# each replayed answer as read_answer stores it - read alone (the stage's first send, stage.py step 10) and read with
# its template (the text form's reading and the review's): all measured on release 4.2's code (44653d9de's
# cpt-studio/dictation, the branch base a9ccfd92b), before any table code. A template without a table section is
# asked, and its answer stored, exactly as at 4.2; a failure here is the alarm working, never a reason to re-pin.
# Lane B's T9 offers vein.duplex at 3 (its tables: its schema is new, tested on its own), so vein.duplex@2's row left
# SCHEMA_PINS - no request is built in it again (a write in a retired version is refused: tests/
# test_dictation_text_form_retry.py) - and every other row stands as measured, the five other vein templates' too:
# they name vein.duplex by its id alone. Its replayed answer is measured in vein.duplex@2, as 4.2 offered it (a draft
# written there before the change is read as at 4.2: tests/dictation_template_fixtures.py, RETIRED).
SCHEMA_PINS = {
    ('bariatrics-weight-loss', 'bariatric.endoscopic_sleeve@2'):
        '26577b75f262f6cc895cc96a64dc762dda3383823b39bec83635feeb7215a55a',
    ('bariatrics-weight-loss', 'bariatric.follow_up@2'):
        '7b24874dcb6816dcbc1178090e33f67d21f38c909800f6463816238700c339ae',
    ('bariatrics-weight-loss', 'bariatric.gastric_bypass@2'):
        '7e971fdf4c89fbbf3a4dd459f56b2be1588eefaf3aa4146f83a266d58054bac9',
    ('bariatrics-weight-loss', 'bariatric.sleeve_gastrectomy@2'):
        '9b6f86592595d79fb4ee4f8666b563430c8eda89d29e4bb4fc3bd5e1c1ec9738',
    ('bariatrics-weight-loss', 'bariatric.weight_management@2'):
        'bf456b975d03f020c48d9ccaf61c410217a2804b49d268439fadfb41256ee173',
    ('bariatrics-weight-loss', 'general.consultation@2'):
        '5fa40ae786f8be808b2c1383c80eb49df79bf4d64f9b2211324494e96577b7db',
    ('bariatrics-weight-loss', 'general.follow_up@2'):
        'd1831a27ef8ae581494cd98050837bd6c845264f017941e84ea024aec42c0256',
    ('bariatrics-weight-loss', 'general.letter@2'):
        '4fb52da4b229532df40768b0afb485bab258b700ec6b52c4b32557bea343ef87',
    ('bariatrics-weight-loss', 'general.postoperative@2'):
        '0348f663685bd80e8e2ea56f016e74a70b2b6c10720255db77a71f818fef3802',
    ('bariatrics-weight-loss', 'general.procedure@2'):
        'a14bf82eaff52320afeefdafa422c51fab0202da4cdba771b29e257905bd6c7c',
    ('gastroenterology', 'general.consultation@2'):
        'bcaac74cc0b8cd8cdefc038ce1cde79eb46340bafb8e061947d313fca48a4ffa',
    ('gastroenterology', 'general.follow_up@2'):
        'f8eda1982e3657127c8630703c007cb20b88e868e500fd8fadb57c07e8622868',
    ('gastroenterology', 'general.letter@2'):
        'd45502bca94575ef787e9521f461cb11b83df9edebead3c9ee1358ffd71e9cbe',
    ('gastroenterology', 'general.postoperative@2'):
        '33f89fb11bd0a3568f057b8910fa3afba9237177bfe18901e556f57bf455e6c8',
    ('gastroenterology', 'general.procedure@2'):
        '8454cb3c2263864b2ca7170fe50b1bfb5cf968996c798502c61430c1a0e1188c',
    ('gastroenterology', 'gi.colonoscopy@2'):
        '27317cf11099a924da84e455f3f87403f52c94e286424e17989f1921a76ce77d',
    ('gastroenterology', 'gi.egd@2'):
        '99b52a90326e99bef5853bdb643846b340e0b2b48416163e7fc549549c44389c',
    ('neurosurgery', 'general.consultation@2'):
        '3953558eab3c8f265cd462f2f1b628642fbadef1b0bc390a064ad919e75b5e27',
    ('neurosurgery', 'general.follow_up@2'):
        '4c89ab7b71e74f33ea520bb1fc6d48f1f728aa4eb18acc3257ef40eee2a4ade9',
    ('neurosurgery', 'general.letter@2'):
        'd8309602ccbbbbf4a8bcddd8f89af31d3d5e74d7da6da476d422d50a962c5d88',
    ('neurosurgery', 'general.postoperative@2'):
        'f6d51e7ac15505576ee8f01461ada701b936bbc04d259a3e416bfd7434cd1f76',
    ('neurosurgery', 'general.procedure@2'):
        '2f4caa4d9b58ad42207d3294e69c91d7b796c35cd567b3f5bae3b8ea76551b8e',
    ('neurosurgery', 'neuro.acdf@2'):
        '894b29cc7656e5495050585607cd1c6ce5122809d31d4c0743266c5e74f78553',
    ('neurosurgery', 'neuro.cranial@2'):
        '712f711d76e5d4ce99f4e7a4680705c02a0ba71039a8afcf74bea023103370d1',
    ('neurosurgery', 'neuro.lumbar_spine@2'):
        '24ef0a09a192f0195f99bdd73e1921282a6af7ec85ff480b2df370fa8041712a',
    ('neurosurgery', 'neuro.office_visit@2'):
        'ef84e53b2598acf7617bcf2527930b995d7f3c7b611347cfe546a93b23bb2aa5',
    ('orthopedic-surgery', 'general.consultation@2'):
        'afce734040faeeaafaa22860fb36bf40447023138a7ac6b9a73ef388734f428a',
    ('orthopedic-surgery', 'general.follow_up@2'):
        'd99d7c26dd9272c6398f54d4fe8822e6da4ce5e82d3262fa7aab4e3cc99a895d',
    ('orthopedic-surgery', 'general.letter@2'):
        'cb307ea6c31f7d808b837fcdb7bca214d25e6d62ea7d7bb5a48ad8f2ebf527e8',
    ('orthopedic-surgery', 'general.postoperative@2'):
        '52d672d027fde39f4134c68ba765ed06850b297c93a5176639394daaec100844',
    ('orthopedic-surgery', 'general.procedure@2'):
        '41d7d631b3ed57c2817829f093bfcba7e332d4287fc4cc8eb290f5fac28bba56',
    ('orthopedic-surgery', 'ortho.arthroplasty@2'):
        '8d4c08d657b1879f61db92893c44a430ec7b363f566c87c4c0b565037be90005',
    ('orthopedic-surgery', 'ortho.arthroscopy@2'):
        '164aff344dd82d49e512498f2816b02b518c9deb6f3cb8bcaac538df10d66494',
    ('orthopedic-surgery', 'ortho.fracture_fixation@2'):
        'bffd26cdbcfd2728e46b6cfdb47e3aae8a9080c9cc70d96b0eb6f18ad883e11f',
    ('orthopedic-surgery', 'ortho.joint_injection@2'):
        '889d9dad303269024a2dd421389ca34e15c9fb657187e3c066a2faedb8c156a0',
    ('orthopedic-surgery', 'ortho.office_visit@2'):
        '0ab5443295edb24698f3588b3b58bc3fe047fd6baa97e1e93946b16cacb3bbd9',
    ('vascular-surgery-vein', 'general.consultation@2'):
        '169b0e7e1f920128ecc62281cd08ad7ad75d51ccf2145080eedee0ffe3da0097',
    ('vascular-surgery-vein', 'general.follow_up@2'):
        '1350bfdf95f4905173b5f30ba5255c809acbe8e7ccfe828865386c4042fb24cb',
    ('vascular-surgery-vein', 'general.letter@2'):
        '88ca0562d34349d3aa51551b022fef5cbe6a0a5e479270031638cc7a798d35fd',
    ('vascular-surgery-vein', 'general.postoperative@2'):
        '93b0f78814d901b27e6f3d3781bbd9fdd5fd8b42324a9bf72c73c17bb8ca5105',
    ('vascular-surgery-vein', 'general.procedure@2'):
        'ea9954ed214288edb32e54f786fbb615868cef82c55763177e708c5e05147123',
    ('vascular-surgery-vein', 'vein.consultation@2'):
        'e0864bc9914789321c8771899bf065309b79da49f517047b2129055be88cc38c',
    ('vascular-surgery-vein', 'vein.nonthermal_ablation@2'):
        '7bf65c4437f072f4fcc564da0addee28236b9a474da32bc5a674dced16dfcd1e',
    ('vascular-surgery-vein', 'vein.phlebectomy@2'):
        '3d4d60afe61935391f83ab6fee3a49564b0c2f2a80c07285e2b2b502563a3e96',
    ('vascular-surgery-vein', 'vein.sclerotherapy@2'):
        '1d5d6d81d95afec29c6d4250800ade2fdf18ed1e896c9064ba71d8a4d1c94d5e',
    ('vascular-surgery-vein', 'vein.thermal_ablation@2'):
        '0fba6e4ad90bdcc472ba156583bb1caea387da5ec7a6c11809dc6d2213d241a7',
}
STORED_PINS = {
    'bariatric.endoscopic_sleeve': ('fb7f8c2dd51391c8a63b38e1167d9ff0ffac927fb6c10867b9152508d909c740',
                                    'ac81a68ca50367629d6f18b10b0fef51bd7622a6af6427b1a38e23e4613a01a5'),
    'bariatric.follow_up': ('4b71a82d00199218596a4ea883b0f39e2849bd3dd3cde7d7aedc2043232a71a6',
                            'fbe12587b914fb53d2881bbd9a4686fd54787a1e396053b8684ec3ef22c6328e'),
    'bariatric.gastric_bypass': ('de97b5804071d503f9834ab10fd737a9a9a589cea546ff0044b2657d5666d2de',
                                 'b729050918c3623638674bd69224ae4efc7376c1a5839eb5e6af453f6ba4b618'),
    'bariatric.sleeve_gastrectomy': ('d56d7dc8f2ddec1f638a8c80712b5dca1e1c5e2dfa420a81e13e0ce9847205b0',
                                     '40437ccb19b47119c842418206578966e5d3f6159c0fc313c43bab49c4706a79'),
    'bariatric.weight_management': ('ef900c4610c2edb9203ddf2ae754db50f77f960f8cf86eae299d02fb72ab8fca',
                                    'b1deb206a59f751cf40853731c64783dcf0ee943a6c9e5fac065d85e0deb5ff6'),
    'colonoscopy': ('f8c48ae15c646c9f0294f722408f1bffcd699bd544e985935bb5524238357ea4',
                    'f864fd700064f2db01fff8bce34678d51406dc824e14c3a85c78baa25b9dc9cd'),
    'general.consultation': ('14992f6bb3508b171927d3316c39f93c3b58bf77238d036e9dada3578bc2fc19',
                             '8aa861d519fc55152e861edaf51f016ee0f69af7534aeff0848dca84db6fe436'),
    'general.follow_up': ('15524f0967714038a3df51a9cebde0f992aedac3524f86b4a0a7194d0e566053',
                          '8e24d52b0b7cf6882c8b9ad8d9fc3662d5e5e109617e1205f94d78decbd8ceed'),
    'general.letter': ('b68e69fc9c23c1e905e543c2e7a78e8d22fd5b40a7e2085653cd6edeabb0049f',
                       '0b9b47ec0c83dfbc06b2519cf375f66d9f51977d7f1f064282ab2c5df24b1233'),
    'general.postoperative': ('bc6c1391dac5927b8fec1720f9010723d9982d84763bc70d45a92ab37d62c944',
                              'd1e78095a9a5eae2399799569a0d57d2b8f6819a10db5a2b3590c1dedd629c04'),
    'general.procedure': ('589097ba2d7fcfe950c5109495b5222d27293509d84e7a54f5374e44d4a389ea',
                          '30f8ea6cd5408b434342442d403f4e45d49f7ea494d3ce114d965edc8c1de588'),
    'misfit': ('f829b842243545bf7e2217bcddccb564c706a2c0fffa5edb8e865ecb7bd12658',
               'f99b2d2083049004046dae15e70d818c6c34b5bab79236a27b49d064d9b66102'),
    'neuro.acdf': ('26b2ed20614b9f113a61ff3cfed66368109ab098bfdf558f912c1263e44909d7',
                   '26ac58e8ed0ef9fc1897ed56533e2ae5ff4256dda7b31ffd06576aa2be292861'),
    'neuro.cranial': ('57468d99c270b68dd40f435168e520574625c9db691426b04787564f4851f74d',
                      '73c8c3cc3699bc80e7fb4810c45f14965e9bdb1c2cf676958f0f31b26430d548'),
    'neuro.lumbar_spine': ('d53a4c1c9491068c1594bcaf142939a50ff2cc88e4ec0b6a64111c4a9c0130c9',
                           'dd627eb01cfed9c772dbbe0f8f09650de5bb0bf3b1aeba90ddb01b935f4fd955'),
    'neuro.office_visit': ('2c60781978c2d1215261db7e76711c1a622cfc768d703a5d99d3ea922a58d65a',
                           '7e91b7bb36458764ac6c0431cee45db27f116c377e84b8e59e9bd7df9cff3cbf'),
    'ortho.arthroplasty': ('78ed28cbb9f2c0ac6589d48e0f0c676794c894c2fcad6ac4491695c12f2b30d4',
                           'b60e7fdb6a17d7fa0deed809c3fb2288d9d719294cef9f0f3c487bad499cce6b'),
    'ortho.arthroscopy': ('3bfd3a54c9ea995f3ce404d9506e696d3bc4195f764d829f52c1f1c3fef960f2',
                          '2e85f9257bb63831100b46913428f725922d5d205b6d0f60fb2190026b96b4eb'),
    'ortho.fracture_fixation': ('c6e805449302107524399f59651bbe1f7e0ed590fd86b78e9f909678d0839494',
                                '2dbac8c97866e4fb869e8e49bc6ad951d4ce622df90c801fb494e1dd9214e184'),
    'ortho.joint_injection': ('98c3193c9fb26086af972b103200673e9fbf25b0a43e74fd2534ddac7622e6ff',
                              'a5ba1ea544ba9decfd68e35173b026ce42be2ce94feeef6a34272819f79f9ab0'),
    'ortho.office_visit': ('142307cf4e51f615ce923ac16c36b579d0720f9ba7864feb118225d90911a739',
                           'b6233395fcd3d5c90f9b4a9908917659501bbe1657994fb91d6f350d90744d30'),
    'upper_endoscopy': ('2c1e93ab433ba9f24df2328e71bd3b48597d9360ac8694203624063e12667b38',
                        'bfbd3893c7cd7ce5e04e1baf41079b5687b5d9373e5cf1b6f02f543803e6e971'),
    'vein.consultation': ('755a51cee979ad101999a1d71b1035d492241a18994fc8cd26905fa52d27ab35',
                          '53cb37a426782f8074fa71f92d1c0b6d38f05d169aae6f4b1a3206f13f1d54cb'),
    'vein.duplex': ('ebaf83fdea12bdca4d2b8eb71e484aadc5196e1bdb6035df9920853d39d016dd',
                    'ae00e07f14d92f44812083a31d8db56b12756fe13732d974147879a618a69eb8'),
    'vein.nonthermal_ablation': ('71503620c590b5294bfcf3dc0c8b6ddb2a8b8e39a42a7d789f3cc6f1de99d43d',
                                 'a58bdd806fbeb65b16fee38cefb6ab895d8d833040e6a5745c25734fe8c670f1'),
    'vein.phlebectomy': ('35a5b6771ee8793017eb3015aa78827c0a3ea518bf8ad7ea4648bc73983f713e',
                         'af1b1245a8a4b73efd0335f2026ef4e897e7a19710ab00811a58fad344c92a0c'),
    'vein.sclerotherapy': ('173eefb92eef6740a8c50342576dc3045df76489433dcd902bded7d50144760a',
                           'a70574590697c252d8f6a19b4afaead1d30c61322135e8609676440166566bf2'),
    'vein.thermal_ablation': ('fb247359acde845058f8fb1b1899daedfe42979078cd9f5317df38b9a2564264',
                              'c67cca81c92f649a5ae9c775ed0974e97371db593f07d74cb8ca474041a5aac7'),
}


class TheNonTablePathIsFourTwosTests(SimpleTestCase):
    maxDiff = None

    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)

    def test_every_offered_templates_answer_schema_is_4_2s_byte_for_byte(self):
        measured = {}
        for category, template in offered_pairs():
            if has_table(template):
                continue  # a table template's schema is new: tested on its own
            others = [other.id for other in library.other_templates(template, category)]
            built = schema.answer_schema(template, others)
            measured[(category, template.ref)] = hashlib.sha256(schema.canonical_json(built)).hexdigest()
        self.assertEqual(measured, SCHEMA_PINS)

    def test_every_replayed_answer_is_stored_as_at_4_2_byte_for_byte(self):
        measured = {}
        for name, fixed in fixed_answers():
            template = library.load(*fixed.template)
            others = [other.id for other in library.other_templates(template, fixed.category)]
            text = json.dumps(fixed.answer)
            bare = schema.read_answer(text)
            held = schema.read_answer(text, template=template, other_template_ids=others)
            self.assertEqual((bare['schema'], held['schema']), ('note-answer@1', 'note-answer@1'), name)
            measured[name] = (schema.answer_sha256(bare), schema.answer_sha256(held))
        self.assertEqual(measured, STORED_PINS)


# --- table sections (BUILD-PLAN 3.3-3.4; the lead's D777: DS-D-17 superseded for format @4 only, a cell a sentence) ---

class TableCase(SimpleTestCase):
    def setUp(self):
        library._loaded.clear()
        self.addCleanup(library._loaded.clear)
        self.template = tables.table_template()
        self.others = tables.other_ids(self.template)

    def built(self):
        return schema.answer_schema(self.template, self.others)


class TheTableSchemaTests(TableCase):
    def test_a_table_template_is_answered_with_tables_every_object_closed_every_property_required_no_union(self):
        built = self.built()
        self.assertEqual(built['required'], ['template_fit', 'sections', 'facts', 'set_aside', 'tables'])
        node = built['properties']['tables']
        self.assertEqual((node['type'], node['additionalProperties'], node['required'], list(node['properties'])),
                         ('object', False, list(tables.TABLES), list(tables.TABLES)))
        for path, node in walk(built):
            if isinstance(node, dict) and node.get('type') == 'object':
                self.assertIs(node.get('additionalProperties'), False, path)
                self.assertEqual(sorted(node['required']), sorted(node['properties']), path)
            if isinstance(node, dict):
                for union in ('anyOf', 'oneOf', 'allOf', 'not'):
                    self.assertNotIn(union, node, path)
                self.assertNotIsInstance(node.get('type'), list, path)
        # every section is still a section the answer may name: a table section's own sentences (BP-6)
        self.assertEqual(built['properties']['sections']['items']['properties']['section']['enum'],
                         [section.key for section in self.template.sections])
        # the rest of the schema is what the same sections and facts are given without tables (vein.duplex@2's) - but,
        # since lane B's B6j, every source and set-aside entry's `tags` and the citation first in a sentence's and an
        # entry's `required` order
        plain = schema.answer_schema(library.load('vein.duplex', 2), self.others)
        self.assertEqual(built['properties']['facts'], plain['properties']['facts'])  # its sources: the source def
        tags = {'type': 'array', 'items': {'type': 'string'}}
        self.assertEqual(built['$defs'], {'source': {'type': 'object', 'additionalProperties': False,
                                                     'required': ['segment', 'tags', 'words'],
                                                     'properties': {'segment': {'type': 'string'}, 'tags': tags,
                                                                    'words': {'type': 'string'}}}})
        sentence = built['properties']['sections']['items']['properties']['items']['items']['properties']['sentences'][
            'items']
        plain_sentence = plain['properties']['sections']['items']['properties']['items']['items']['properties'][
            'sentences']['items']
        self.assertEqual((sentence['required'], sentence['properties']),
                         (['sources', 'text'], plain_sentence['properties']))
        self.assertEqual(built['properties']['sections']['items']['properties']['section'],
                         plain['properties']['sections']['items']['properties']['section'])
        entry, plain_entry = built['properties']['set_aside']['items'], plain['properties']['set_aside']['items']
        self.assertEqual(entry['required'], ['segment', 'tags', 'words', 'why', 'kept_as'])
        self.assertEqual({key: value for key, value in entry['properties'].items() if key != 'tags'},
                         plain_entry['properties'])
        self.assertEqual(entry['properties']['tags'], tags)

    def test_each_tables_column_is_an_enum_of_its_own_columns_a_row_and_a_cell_never_empty(self):
        built = self.built()
        for key, columns in tables.TABLES.items():
            with self.subTest(table=key):
                table = built['properties']['tables']['properties'][key]
                self.assertEqual((table['required'], list(table['properties'])), (['rows'], ['rows']))
                rows = table['properties']['rows']
                self.assertEqual(rows['type'], 'array')
                self.assertNotIn('minItems', rows)  # a table he dictated nothing for has no row
                row = rows['items']
                # release 4.5 (the lead's D958): a row's `opener`, after its cells
                self.assertEqual((row['required'], list(row['properties'])), (['cells', 'opener'], ['cells', 'opener']))
                cells = row['properties']['cells']
                self.assertEqual((cells['type'], cells['minItems']), ('array', 1))
                cell = cells['items']
                # B6j: the citation first; D958: a cell's `value` after it, in both orders a writer writes keys in
                self.assertEqual(cell['required'], ['column', 'sources', 'text', 'value'])
                self.assertEqual(sorted(cell['required']), cell['required'])
                self.assertEqual(cell['properties']['column'], {'type': 'string', 'enum': [k for k, _ in columns]})
                self.assertEqual(cell['properties']['text'], {'type': 'string'})
                self.assertEqual(cell['properties']['sources'], {'type': 'array', 'minItems': 1,
                                                                 'items': {'$ref': '#/$defs/source'}})

    def test_no_title_cue_or_instruction_reaches_the_schema(self):
        built = self.built()
        self.assertEqual(list(built['properties']['tables']['properties']), list(tables.TABLES))  # tables are there
        text = json.dumps(built)
        for words in [title for columns in tables.TABLES.values() for _, title in columns] + list(tables.CUES.values()):
            self.assertNotIn(words, text)
        for section in self.template.sections:
            self.assertNotIn(section.instruct, text)

    def test_a_table_key_the_request_never_carries_is_refused(self):
        for forbidden in note_request.FORBIDDEN_KEYS:
            with self.subTest(key=forbidden):
                template = tables.table_data()
                for section in template['sections']:
                    if section['key'] == 'perforators':
                        section['key'] = forbidden
                with self.assertRaises(ValueError):
                    schema.answer_schema(template, self.others)
        # the control: the same key on a section without a table is an enum value only, never a key
        template = tables.table_data()
        for section in template['sections']:
            if section['key'] == 'deep':
                section['key'] = 'tools'
        self.assertEqual(note_request.forbidden_keys_in(schema.answer_schema(template, self.others)), [])

    def test_a_table_section_with_no_column_builds_no_schema(self):
        template = tables.table_data()
        for section in template['sections']:
            if section['key'] == 'superficial':
                section['table_columns'] = []
        with self.assertRaises(ValueError):
            schema.answer_schema(template, self.others)


def table_text(**changes) -> str:
    """The fixture's answer with ``changes``, LABELLED as a table template's writer answers since lane B's B6j."""
    return json.dumps(tables.tag(tables.table_answer(**changes)))


def rows_of(**tables_changes):
    """The fixture's `tables`, one table's rows replaced: {table key: [row's cells, ...]}."""
    made = tables.table_answer()['tables']
    for key, rows in tables_changes.items():
        made[key] = {'rows': [{'cells': cells} for cells in rows]}
    return made


class TheTableAnswerIsReadTests(TableCase):
    def assertUnreadable(self, text, reason, **kwargs):
        with self.assertRaises(schema.AnswerUnreadable) as caught:
            schema.read_answer(text, **kwargs)
        self.assertEqual(caught.exception.reason, reason)

    def test_a_table_answer_is_stored_as_note_answer_3_each_row_an_item_before_the_sections_sentences(self):
        stored = schema.read_answer(table_text())
        self.assertEqual(stored['schema'], 'note-answer@3')  # MOVED by lane B's B6j from note-answer@2: labelled
        read = json.loads(table_text())

        def tags_of(segment, words):  # the labels the writer gave, stored as written
            for source in [source for section in read['sections'] for item in section['items']
                           for sentence in item['sentences'] for source in sentence['sources']] + \
                    [source for table in read['tables'].values() for row in table['rows'] for cell in row['cells']
                     for source in cell['sources']]:
                if (source['segment'], source['words']) == (segment, words):
                    return source['tags']
            raise AssertionError((segment, words))

        def cell(sid, column, segment, words):
            return {'id': sid, 'text': words, 'sources': [{'segment': segment, 'tags': tags_of(segment, words),
                                                           'words': words}], 'column': column}

        def said(sid, segment, words=''):
            return {'id': sid, 'text': words or 'writer text',
                    'sources': [{'segment': segment, 'tags': tags_of(segment, words), 'words': words}], 'column': ''}
        self.assertEqual(stored['sections'], [
            {'section': 'study', 'items': [{'id': 'i1', 'row': False, 'sentences': [said('s1', 'S1')]}]},
            {'section': 'deep', 'items': [{'id': 'i2', 'row': False, 'sentences': [
                said('s2', 'S2', 'the common femoral and femoral veins are compressible with no reflux.')]}]},
            {'section': 'superficial', 'items': [
                {'id': 'i3', 'row': True, 'sentences': [
                    cell('s3', 'vein', 'S3', 'Great saphenous vein at the junction'),
                    cell('s4', 'diameter', 'S3', 'six millimeters'),
                    cell('s5', 'reflux', 'S3', 'with reflux of two seconds.')]},
                {'id': 'i4', 'row': True, 'sentences': [
                    cell('s6', 'vein', 'S4', 'Mid thigh'), cell('s7', 'diameter', 'S4', 'five millimeters'),
                    cell('s8', 'reflux', 'S4', 'no reflux.')]},
                {'id': 'i5', 'row': False, 'sentences': [said('s9', 'S5')]}]},
            {'section': 'impression', 'items': [{'id': 'i6', 'row': False, 'sentences': [said('s10', 'S7')]}]},
            # a table no entry of `sections` names comes after them, in the answer's own order
            {'section': 'perforators', 'items': [{'id': 'i7', 'row': True, 'sentences': [
                cell('s11', 'perforator', 'S6', 'Perforator at the mid calf'),
                cell('s12', 'diameter', 'S6', 'three millimeters'), cell('s13', 'reflux', 'S6', 'with reflux.')]}]},
        ])
        self.assertNotIn('tables', stored)  # the rows are the stored answer's items: one place, read by id
        self.assertEqual([entry['id'] for entry in stored['set_aside']], ['a1'])
        self.assertEqual(sorted(stored), ['facts', 'schema', 'sections', 'set_aside', 'template_fit'])

    def test_the_template_reading_stores_the_same_answer_its_note_facts_keyed_to_no_item(self):
        bare = schema.read_answer(table_text())
        held = schema.read_answer(table_text(), template=self.template, other_template_ids=self.others)
        self.assertEqual(held['sections'], bare['sections'])
        self.assertEqual([fact['item'] for fact in held['facts']], [''] * len(held['facts']))
        self.assertEqual([{k: v for k, v in fact.items() if k != 'item'} for fact in held['facts']], bare['facts'])

    def test_an_empty_table_adds_no_entry_and_a_table_beside_its_sentences_puts_its_rows_first(self):
        stored = schema.read_answer(table_text(tables=rows_of(perforators=[])))
        self.assertNotIn('perforators', [section['section'] for section in stored['sections']])
        self.assertEqual(stored['schema'], 'note-answer@3')  # MOVED by lane B's B6j: labelled
        superficial = next(s for s in stored['sections'] if s['section'] == 'superficial')
        self.assertEqual([item['row'] for item in superficial['items']], [True, True, False])

    def test_a_column_is_read_as_any_enum_is_case_insensitively_and_stored_in_lower_case(self):
        changed = rows_of(perforators=[[tables.cell('Perforator', 'S6', 'Perforator at the mid calf'),
                                        tables.cell('DIAMETER', 'S6', 'three millimeters')]])
        held = schema.read_answer(table_text(tables=changed), template=self.template, other_template_ids=self.others)
        perforators = next(s for s in held['sections'] if s['section'] == 'perforators')
        self.assertEqual([cell['column'] for cell in perforators['items'][0]['sentences']], ['perforator', 'diameter'])

    def test_with_the_template_tables_exactly_when_it_has_a_table_section(self):
        kwargs = {'template': self.template, 'other_template_ids': self.others}
        four = tables.table_answer()
        del four['tables']
        self.assertUnreadable(json.dumps(four), 'tables', **kwargs)  # a table template answered without its tables
        plain = library.load('vein.duplex', 2)
        self.assertUnreadable(table_text(), 'tables', template=plain, other_template_ids=self.others)
        schema.read_answer(json.dumps(four), template=plain, other_template_ids=self.others)  # the control

    def test_with_the_template_each_table_is_its_own_and_each_column_its_tables(self):
        kwargs = {'template': self.template, 'other_template_ids': self.others}
        missing = tables.table_answer()['tables']
        del missing['perforators']
        extra = tables.table_answer()['tables']
        extra['deep'] = {'rows': []}
        cases = {
            'a table section missing': (missing, 'table_unknown'),
            'a section that is no table': (extra, 'table_unknown'),
            'a column of another table': (rows_of(perforators=[[tables.cell('vein', 'S6', 'Perforator at the mid '
                                                                                         'calf')]]), 'column_unknown'),
            'a column of no table': (rows_of(superficial=[[tables.cell('site', 'S3', 'Great saphenous vein')]]),
                                     'column_unknown'),
        }
        for name, (changed, reason) in cases.items():
            with self.subTest(case=name):
                self.assertUnreadable(table_text(tables=changed), reason, **kwargs)
        # the first send is read without the template: its format already binds each column to its own table
        read = schema.read_answer(table_text(tables=cases['a column of another table'][0]))
        self.assertEqual(read['schema'], 'note-answer@3')  # MOVED by lane B's B6j: labelled

    def test_a_cell_is_held_as_a_sentence_is_and_every_shape_is_exact(self):
        cell = tables.cell('vein', 'S3', 'Great saphenous vein')
        cases = {
            'a cell without a source': (rows_of(superficial=[[{**cell, 'sources': []}]]), 'sources'),
            'a cell source without its words': (rows_of(superficial=[[{**cell, 'sources': [{'segment': 'S3'}]}]]),
                                                'sources'),
            'a row without a cell': (rows_of(superficial=[[]]), 'cells'),
            'a cell without its text': (rows_of(superficial=[[{k: v for k, v in cell.items() if k != 'text'}]]),
                                        'cells'),
            'a cell with a key the schema does not have': (rows_of(superficial=[[{**cell, 'wording': ''}]]),
                                                            'cells'),
            'a cell whose column is no column': (rows_of(superficial=[[{**cell, 'column': ''}]]), 'cells'),
            'a cell whose column is not text': (rows_of(superficial=[[{**cell, 'column': 1}]]), 'cells'),
            'a row with a key the schema does not have': ({**rows_of(), 'superficial': {'rows': [
                {'cells': [cell], 'group': ''}]}}, 'rows'),
            'rows that are not a list': ({**rows_of(), 'superficial': {'rows': {'cells': [cell]}}}, 'rows'),
            'a table with a key the schema does not have': ({**rows_of(), 'superficial': {'rows': [], 'title': ''}},
                                                            'tables'),
            'a table that is a list': ({**rows_of(), 'superficial': []}, 'tables'),
            'tables holding no table': ({}, 'tables'),
            'tables that are a list': ([], 'tables'),
        }
        for name, (changed, reason) in cases.items():
            for kwargs in ({}, {'template': self.template, 'other_template_ids': self.others}):
                with self.subTest(case=name, template=bool(kwargs)):
                    self.assertUnreadable(table_text(tables=changed), reason, **kwargs)

    def test_a_table_answer_keeps_every_rule_of_the_four_keys(self):
        for broken, reason in ((table_text(sections=[{'section': 'study', 'items': []},
                                                     {'section': 'STUDY', 'items': []}]), 'section_twice'),
                               (json.dumps({**tables.table_answer(), 'extra': 1}), 'shape'),
                               (table_text().replace('"filler"', '"turned_off_section"'), 'set_aside')):
            with self.subTest(reason=reason):
                self.assertUnreadable(broken, reason)


# === the bold value marks (release 4.5, the lead's D958) ==============================================================
MARK = {'type': 'object', 'additionalProperties': False, 'required': ['first', 'last'],
        'properties': {'first': {'type': 'string'}, 'last': {'type': 'string'}}}


def marked_text(values=None, openers=None, raw=None):
    """The fixture's labelled answer with ``values`` {(table, row, cell index): value} on its cells and ``openers``
    {(table, row): opener} on its rows, each written exactly as given (a writer's {first, last}, or anything else)."""
    made = tables.tag(tables.table_answer()) if raw is None else raw
    for (key, row, cell), value in (values or {}).items():
        made['tables'][key]['rows'][row]['cells'][cell]['value'] = value
    for (key, row), opener in (openers or {}).items():
        made['tables'][key]['rows'][row]['opener'] = opener
    return json.dumps(made)


class TheMarksTests(TableCase):
    """A cell's `value` and a row's `opener` (the lead's D958): every property required in the schema, and the reader
    tolerating their absence; a mark stored only when given as two non-empty strings, never making an answer
    unreadable."""

    def test_every_cell_names_its_value_and_every_row_its_opener_first_and_last_required(self):
        built = self.built()
        for key in tables.TABLES:
            with self.subTest(table=key):
                row = built['properties']['tables']['properties'][key]['properties']['rows']['items']
                self.assertEqual(row['properties']['opener'], MARK)
                self.assertEqual(row['properties']['cells']['items']['properties']['value'], MARK)
        self.assertEqual(note_request.forbidden_keys_in(built), [])
        # no name is the review's must-act `marks`, and no other template's schema holds either key
        self.assertNotIn('"marks"', json.dumps(built))
        plain = json.dumps(schema.answer_schema(library.load('vein.duplex', 2), self.others))
        self.assertNotIn('"value"', plain)
        self.assertNotIn('"opener"', plain)

    def test_a_given_mark_is_stored_on_its_cell_and_its_row_and_an_answer_without_marks_byte_for_byte_as_before(self):
        given = marked_text(values={('superficial', 0, 1): {'first': 'cg', 'last': 'ch'},
                                    ('superficial', 1, 2): {'first': 'cn', 'last': 'co'}},
                            openers={('superficial', 0): {'first': 'by', 'last': 'bz'}})
        for kwargs in ({}, {'template': self.template, 'other_template_ids': self.others}):
            with self.subTest(template=bool(kwargs)):
                before = schema.read_answer(table_text(), **kwargs)
                stored = schema.read_answer(given, **kwargs)
                self.assertEqual(stored['schema'], 'note-answer@3')  # the stored name does not move
                rows = [item for section in stored['sections'] for item in section['items'] if item['row']]
                self.assertEqual(rows[0]['opener_run'], ['by', 'bz'])
                self.assertEqual(rows[0]['sentences'][1]['value_run'], ['cg', 'ch'])
                self.assertEqual(rows[1]['sentences'][2]['value_run'], ['cn', 'co'])
                self.assertNotIn('opener_run', rows[1])
                self.assertNotIn('value_run', rows[0]['sentences'][0])
                # less the marks, the stored answer is the one stored without them, byte for byte
                for row in rows:
                    row.pop('opener_run', None)
                    for sentence in row['sentences']:
                        sentence.pop('value_run', None)
                self.assertEqual(schema.answer_sha256(stored), schema.answer_sha256(before))
        # an answer whose marks all point to nothing stores no mark at all - byte for byte today's
        empty = {'first': '', 'last': ''}
        nothing = marked_text(values={('superficial', row, cell): dict(empty) for row in range(2) for cell in range(3)},
                              openers={('superficial', row): dict(empty) for row in range(2)})
        self.assertEqual(schema.answer_sha256(schema.read_answer(nothing)),
                         schema.answer_sha256(schema.read_answer(table_text())))

    def test_a_cell_or_row_without_a_mark_reads_and_anything_else_stores_no_mark_never_unreadable(self):
        """The reader tolerates the key's absence (the D734 write-again is read with no format forcing it), and stores
        no mark for anything that is not two non-empty strings - a malformed mark prints its cell plain (the checks)."""
        before = schema.read_answer(table_text(), template=self.template, other_template_ids=self.others)
        for bad in ({'first': 'cg'}, {'first': 'cg', 'last': ''}, {'first': '', 'last': 'ch'}, {'first': 1, 'last': 'ch'},
                    {'first': 'cg', 'last': 'ch', 'why': ''}, 'cg', ['cg', 'ch'], None, 7, {}):
            with self.subTest(bad=bad):
                stored = schema.read_answer(marked_text(values={('superficial', 0, 1): bad},
                                                        openers={('superficial', 0): bad}),
                                            template=self.template, other_template_ids=self.others)
                self.assertEqual(schema.answer_sha256(stored), schema.answer_sha256(before))
        # one cell with a mark beside cells without one: each read as it is
        mixed = schema.read_answer(marked_text(values={('perforators', 0, 1): {'first': 'dv', 'last': 'dw'}}))
        rows = [item for section in mixed['sections'] for item in section['items'] if item['row']]
        self.assertEqual([[sentence.get('value_run') for sentence in row['sentences']] for row in rows],
                         [[None, None, None], [None, None, None], [None, ['dv', 'dw'], None]])
        # every other key on a cell or a row is still refused, as before
        cell = tables.cell('vein', 'S3', 'Great saphenous vein')
        for name, changed, reason in (
                ('a cell with another key', {**rows_of(), 'superficial': {'rows': [{'cells': [{**cell, 'mark': ''}]}]}},
                 'cells'),
                ('a row with another key', {**rows_of(), 'superficial': {'rows': [{'cells': [cell], 'marks': ''}]}},
                 'rows')):
            with self.subTest(name):
                with self.assertRaises(schema.AnswerUnreadable) as caught:
                    schema.read_answer(table_text(tables=changed))
                self.assertEqual(caught.exception.reason, reason)

    def test_a_four_key_answer_and_every_other_templates_schema_are_untouched(self):
        raw = ns.answer({'procedure': [[ns.sentence(ns.src('S1'))]]})
        stored = schema.read_answer(json.dumps(raw))
        self.assertEqual(stored['schema'], 'note-answer@1')
        self.assertNotIn('value_run', json.dumps(stored))
