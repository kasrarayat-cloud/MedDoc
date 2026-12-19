"""Owner direction 2026-11-22 (D390): "make sure Fable covers every code ... I don't want to miss any". Nothing in CPT
Studio may drop a code Fable writes: a code written the way the CPT book prints an add-on or a resequenced code ("+22614", "#+22853") is
that code wherever an answer names it - a reader code, a missed code, a review, the checker's correction, a question's
target and a section marker - so a marked line and a marked review of it agree (refutation N2-1-1..4; no stored round
on cpt.quillmd.com holds a marked code, measured 2026-11-22). Everything else stays as FIX-SPEC-2 section 2 decided: white space, lower case or a code joined to a
modifier make the answer unreadable rather than altered or guessed (tests/test_answer_fields.py). Plumbing only: it
decides no code (D358). Synthetic answers only; nothing reaches the network."""
import json

from django.test import SimpleTestCase

from studio.fable import result
from tests.support import coding as f
from tests.support import rounds as r


def texts(found, key):
    return [item['text'] for item in found.get(key, [])]


class WrittenCodeTests(SimpleTestCase):
    def test_a_code_lines_code_is_read_with_the_books_marks_set_aside(self):
        cases = {'+22614': '22614', '#22853': '22853', '+#22853': '22853', '#+22853': '22853', '+63048': '63048',
                 '+0075T': '0075T', '+L1832': 'L1832', '22614': '22614'}
        for written, read in cases.items():
            with self.subTest(written=written):
                self.assertEqual(result._written_code(written), read)
        # not of the code shape once the marks are set aside: returned as written, never guessed
        for kept in (' 22614 ', 'g0453', '+ 22614', '+22614 ', ' +22614', '22614-62', '+22614-62', 'L2', '++22614',
                     '##22853', '+#+22853', '+2261', '', 'spine fusion'):
            with self.subTest(kept=kept):
                self.assertEqual(result._written_code(kept), kept)
        self.assertIsNone(result._written_code(None))

    def test_an_add_on_written_with_its_mark_is_a_code_line_not_a_failed_round(self):
        answer = f.reader_message(f.reader_result([f.code('22612'), f.code('+22614', units=2), f.code('#+22853')]))
        checker = f.message([f.text_block(f.fenced(f.checker_result([r.review('L1', '22612'), r.review('L2', '+22614'),
                                                                       r.review('L3', '#22853')])))])
        lines = result.combine(result.read_reader(answer), result.read_checker(checker))['codes']
        self.assertEqual([(line['line'], line['code'], line['units'], line['status']) for line in lines],
                         [('L1', '22612', 1, 'ready'), ('L2', '22614', 2, 'ready'), ('L3', '22853', 1, 'ready')])
        missed = result.read_checker(f.message([f.text_block(f.fenced(f.checker_result(
            [r.review('L1', '22612')], missed=[r.missed('+22614')])))]))
        self.assertEqual([line['code'] for line in result.combine(result.read_reader(f.reader_message(
            f.reader_result([f.code('22612')]))), missed)['codes']], ['22612', '22614'])

    def test_a_marked_review_agrees_disagrees_and_asks_as_its_line_is_read(self):
        # refutation N2-1-1: a marked line and its marked agreeing review agree
        lines = result.combine(f.reader_result([f.code('22612'), f.code('+22614', units=2)]),
                               f.checker_result([r.review('L1', '22612'), r.review('L2', '+22614')]))['codes']
        self.assertEqual([(line['status'], line['second_check']['agrees']) for line in lines],
                         [('ready', True), ('ready', True)])
        # N2-1-2: a marked disagreeing review naming another line still reaches every line carrying its code
        lines = result.combine(
            f.reader_result([f.code('22612'), f.code('+22614', units=2)]),
            f.checker_result([r.review('L1', '22612'), r.review('L2', '22614'),
                              r.review('L1', '+22614', 'disagree', reason='Only one additional interspace.')]))['codes']
        self.assertEqual(lines[1]['status'], 'needs_review')
        # N2-1-3: a marked review's own question stays with the line it reviews
        combined = result.combine(f.reader_result([f.code('+22614', 'needs_answer')]), f.checker_result(
            [r.review('L1', '+22614', reason='Levels unclear.', question='Was the fusion extended to L5-S1?')]))
        self.assertIn('Was the fusion extended to L5-S1?', json.dumps(combined))
        self.assertEqual(combined['codes'][0]['status'], 'needs_answer')
        # N2-1-4: the checker's correction and a question's target are read the same way
        lines = result.combine(f.reader_result([f.code('+22614')]), f.checker_result(
            [{**r.review('L1', '22614'), 'correct_code': '+22614'}]))['codes']
        self.assertEqual(lines[0]['second_check']['correct_code'], '22614')
        combined = result.combine(
            f.reader_result([f.code('+22614', 'needs_answer')],
                            questions=[{'id': 'Q1', 'question': 'How many additional interspaces were fused?',
                                        'affects': ['+22614']}]),
            f.checker_result([r.review('L1', '22614')]))
        self.assertEqual([question['lines'] for question in combined['questions']], [['L1']])

    def test_a_code_joined_to_a_modifier_still_fails_the_round_rather_than_being_guessed(self):
        with self.assertRaises(result.Unreadable):
            result.combine(result.read_reader(f.reader_message(f.reader_result([f.code('22614-62')]))),
                           result.read_checker(f.message([f.text_block(f.fenced(f.checker_result([])))])))

    def test_a_section_marker_with_the_books_marks_files_its_citations_under_its_line(self):
        reader = f.message([
            f.text_block('LINE L1 22612\n'),
            f.text_block('Fusion at L4-L5.', [f.page_cite('posterolateral arthrodesis L4-L5', 1)]),
            f.text_block('\n\nLINE L2 +22614\n'),
            f.text_block('A second level.', [f.page_cite('extended to L5-S1', 1)]),
            f.text_block('\n\nLINE L3 #+22853\n'),
            f.text_block('A cage.', [f.page_cite('interbody cage at L4-L5', 1)]),
            # a prose line that starts with "#" ends the section, as on main, so what follows it goes to _document and
            # never to the line before (refutation N3-1-2; N2-1-5 is a recorded limit)
            f.text_block('\n#22853 is reported once per interspace.\n'),
            f.text_block('One cage.', [f.page_cite('a single cage was inserted', 1)]),
            f.text_block('\nEND'),
            f.text_block(f.fenced(f.reader_result([f.code('22612'), f.code('+22614'), f.code('#+22853')])))])
        found = result.citations(reader, None)
        self.assertEqual((texts(found, 'L1'), texts(found, 'L2'), texts(found, 'L3'), texts(found, '_document')),
                         (['posterolateral arthrodesis L4-L5'], ['extended to L5-S1'], ['interbody cage at L4-L5'],
                          ['a single cage was inserted']))

    def test_a_bare_resequencing_mark_is_a_marker_and_a_heading_still_ends_a_section(self):
        # refutation N4-2-3: "LINE L1 #22853" is that line's marker
        reader = f.message([
            f.text_block('LINE L1 #22853\n'),
            f.text_block('A cage.', [f.page_cite('interbody cage at L4-L5', 1)]),
            f.text_block('\nEND'),
            f.text_block(f.fenced(f.reader_result([f.code('#22853')])))])
        self.assertEqual(texts(result.citations(reader, None), 'L1'), ['interbody cage at L4-L5'])
        # N4-2-2: a heading that starts with a code, as the CPT book prints an entry's title, ends the section as on main,
        # so what follows goes to _document and never to the line before
        for heading in ('#+22853 Insertion of an interbody device, each interspace', '# 22853', '#22853', '##+22614 Add-on'):
            with self.subTest(heading=heading):
                reader = f.message([
                    f.text_block('LINE L1 22612\n'),
                    f.text_block('Fusion.', [f.page_cite('posterolateral arthrodesis', 1)]),
                    f.text_block('\n' + heading + '\n'),
                    f.text_block('After it.', [f.page_cite('a cage was inserted', 1)]),
                    f.text_block('\nEND'),
                    f.text_block(f.fenced(f.reader_result([f.code('22612')])))])
                found = result.citations(reader, None)
                self.assertEqual((texts(found, 'L1'), texts(found, '_document')),
                                 (['posterolateral arthrodesis'], ['a cage was inserted']))


class VeinAndBariatricWrittenCodeTests(SimpleTestCase):
    """Owner direction 2026-12-03 (D558): Fable codes Vascular surgery (vein) and Bariatrics (weight loss) as it codes
    the others, so their add-on and resequenced codes written with the CPT book's marks are read as D390's reading reads
    any code - with no change to the reading: the endovenous add-ons ("+36476", "+36479", "+36474"), the adhesive
    closure's resequenced pair ("#36482", "#+36483"), the balloon codes ("#43290", "#43291"), the debridement add-ons
    ("+97598", "+11045"). A pin of the reading as it is; it decides no code (D358)."""

    def test_the_new_specialties_marked_codes_are_read_as_the_codes_they_mark(self):
        cases = {'+36476': '36476', '+36479': '36479', '+36474': '36474', '#36482': '36482', '#+36483': '36483',
                 '+#36483': '36483', '#43290': '43290', '#43291': '43291', '+97598': '97598', '+11045': '11045',
                 '43889': '43889', '43659': '43659', 'G0447': 'G0447', '36468': '36468'}
        for written, read in cases.items():
            with self.subTest(written=written):
                self.assertEqual(result._written_code(written), read)
        for kept in ('+ 36476', '36476-RT', '+36476-RT', '##36482', '#+#36483', '+3647', '36475 ', 'g0447'):
            with self.subTest(kept=kept):
                self.assertEqual(result._written_code(kept), kept)

    def test_a_vein_round_with_marked_add_ons_keeps_every_line_and_its_units(self):
        answer = f.reader_message(f.reader_result([f.code('36478'), f.code('+36479', units=2), f.code('#36482'),
                                                   f.code('#+36483')]))
        checker = f.message([f.text_block(f.fenced(f.checker_result([
            r.review('L1', '36478'), r.review('L2', '+36479'), r.review('L3', '#36482'), r.review('L4', '36483')])))])
        lines = result.combine(result.read_reader(answer), result.read_checker(checker))['codes']
        self.assertEqual([(line['line'], line['code'], line['units'], line['status']) for line in lines],
                         [('L1', '36478', 1, 'ready'), ('L2', '36479', 2, 'ready'), ('L3', '36482', 1, 'ready'),
                          ('L4', '36483', 1, 'ready')])
        # a missed add-on the second check writes with its mark is that code
        missed = result.read_checker(f.message([f.text_block(f.fenced(f.checker_result(
            [r.review('L1', '36475')], missed=[r.missed('+36476')])))]))
        self.assertEqual([line['code'] for line in result.combine(result.read_reader(f.reader_message(
            f.reader_result([f.code('36475')]))), missed)['codes']], ['36475', '36476'])

    def test_a_bariatric_balloon_code_with_its_mark_files_its_citations_under_its_line(self):
        reader = f.message([
            f.text_block('LINE L1 #43290\n'),
            f.text_block('Balloon placed.', [f.page_cite('the balloon was filled with 600 mL of saline', 1)]),
            f.text_block('\nEND'),
            f.text_block(f.fenced(f.reader_result([f.code('#43290')])))])
        self.assertEqual(texts(result.citations(reader, None), 'L1'), ['the balloon was filled with 600 mL of saline'])


class OphthalmologyWrittenCodeTests(SimpleTestCase):
    """Owner direction 2026-12-18 (D1120): Fable codes Ophthalmology (eyes) as it codes the others, so its add-on and
    resequenced codes written with the CPT book's marks are read as D390's reading reads any code - with no change to
    the reading: the cataract codes with a drainage device or with endoscopic cyclophotocoagulation ("#66989",
    "#66991", "#66987", "#66988"), the strabismus add-ons ("+67335", "+67320", "+67331", "+67332"), the ophthalmic
    endoscope ("+66990") and the corneal graft's preparation ("+65757"). A pin of the reading as it is; it decides no
    code (D358)."""

    def test_the_eye_codes_marked_are_read_as_the_codes_they_mark(self):
        cases = {'#66989': '66989', '#66991': '66991', '#66987': '66987', '#66988': '66988', '+67335': '67335',
                 '+67320': '67320', '+67331': '67331', '+67332': '67332', '+66990': '66990', '+65757': '65757',
                 '#+66991': '66991', '66984': '66984', '67028': '67028', 'J2777': 'J2777', '0671T': '0671T'}
        for written, read in cases.items():
            with self.subTest(written=written):
                self.assertEqual(result._written_code(written), read)
        for kept in ('+ 67335', '66984-RT', '#66991-RT', '##66991', '#+#66989', '+6733', '67028 ', 'j2777'):
            with self.subTest(kept=kept):
                self.assertEqual(result._written_code(kept), kept)

    def test_a_strabismus_round_with_its_marked_add_on_keeps_every_line_and_its_units(self):
        answer = f.reader_message(f.reader_result([f.code('67312'), f.code('+67335'), f.code('#66991')]))
        checker = f.message([f.text_block(f.fenced(f.checker_result([
            r.review('L1', '67312'), r.review('L2', '+67335'), r.review('L3', '66991')])))])
        lines = result.combine(result.read_reader(answer), result.read_checker(checker))['codes']
        self.assertEqual([(line['line'], line['code'], line['units'], line['status']) for line in lines],
                         [('L1', '67312', 1, 'ready'), ('L2', '67335', 1, 'ready'), ('L3', '66991', 1, 'ready')])
        # a missed add-on the second check writes with its mark is that code
        missed = result.read_checker(f.message([f.text_block(f.fenced(f.checker_result(
            [r.review('L1', '67312')], missed=[r.missed('+67335')])))]))
        self.assertEqual([line['code'] for line in result.combine(result.read_reader(f.reader_message(
            f.reader_result([f.code('67312')]))), missed)['codes']], ['67312', '67335'])

    def test_a_resequenced_cataract_code_with_its_mark_files_its_citations_under_its_line(self):
        reader = f.message([
            f.text_block('LINE L1 #66991\n'),
            f.text_block('Stent placed.', [f.page_cite('two trabecular micro-bypass stents were placed nasally', 1)]),
            f.text_block('\nEND'),
            f.text_block(f.fenced(f.reader_result([f.code('#66991')])))])
        self.assertEqual(texts(result.citations(reader, None), 'L1'),
                         ['two trabecular micro-bypass stents were placed nasally'])
