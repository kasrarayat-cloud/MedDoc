"""Release 3, R3-10 (FEATURES-SPEC; rulings D-X-56, D-X-59, D-X-61 and D-X-66; D-F-38): the document search's own module,
studio.fable.answers - the finder's and the answer checker's requests, the strict reading of their replies and of their
ANSWER and VERIFY sections, V0 rule by rule with the agree rule, the rows and the round's record, and the fixed
renderings of a passage.

Each V0 rule has its own case beside a baseline that passes every rule, so a mutant of any one rule fails its own test
(the free table's F8). The LIMIT pins hold what V0 cannot see by design: a title, a passage stating another fact and a
passage answering a neighbouring question all pass the structure, and only the checker - its exact "agree" and its own
"alone" - can refuse them (D-F-38). The section grammar is D-X-59's, read exactly or not at all (the lead's D-X-83):
prose naming a line and a code ends nothing; a line whose first word is a section word but which is not exactly a marker
or END, a repeated marker, or markers that are not the questions given, each once, in their order, make the whole reply
unusable - no row is written, so nothing is ever filed in part (one planted case per normalization the ruling names).
Repair round 3 (the check of round 2): a last section no END line or fence closes, a line inside a section naming
another question by its id, D-X-83's diagnosis words, every line boundary, and the reading derived from D-X-83's
normalizations - one case per shape the check names, in its own placements, one per normalization of the reading, and
the recorded limit pinned. Synthetic text only; nothing is sent, no database is read.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import SimpleTestCase, TestCase

from studio import models
from studio.fable import answers
from studio.fable import client as fable_client
from studio.fable import document as fable_document
from studio.fable import prompts
from studio.fable import result as fable_result
from tests.support import coding as f
from tests.support import rounds as r

NOTE = ('SYNTHETIC PROCEDURE NOTE\nProcedure: colonoscopy with biopsy.\nFindings: a 6 mm polyp in the sigmoid colon '
        'was removed by cold snare.\nTwo biopsies were taken from the cecum with cold forceps.\nPlan: follow up per '
        'pathology.')
TITLE = 'Procedure: colonoscopy with biopsy.'
SNARE = 'a 6 mm polyp in the sigmoid colon was removed by cold snare.'
BIOPSY = 'Two biopsies were taken from the cecum with cold forceps.'
QUESTION = 'Were biopsies taken during the colonoscopy?'
QUESTIONS = [{'id': 'q1', 'text': QUESTION, 'lines': ['L2'], 'codes': ['45380'], 'source': 'reader'}]
ROWS = [r.row('45385', 'ready', line='L1'), r.row('45380', 'needs_answer', line='L2', question=QUESTION)]
CONTEXT = {'service_date': '2026-11-02', 'insurance': 'medicare', 'answers': []}
ANSWER = 'Two biopsies were taken from the cecum.'


def text_document(text=NOTE):
    """A pasted text's document block, as studio.fable.document.prepare makes it (title 'Pasted text')."""
    canonical = fable_document.canonical_text(text)
    return fable_document._text_document('paste', fable_document.PASTE_TITLE, canonical,
                                         hashlib.sha256(canonical.encode('utf-8')).hexdigest())


def pdf_document():
    """A PDF's document block (title 'synthetic-note.pdf', as tests.support.coding.page_cite names it)."""
    return fable_document._pdf_document('pdf', 'synthetic-note.pdf', f.PDF_BYTES, hashlib.sha256(f.PDF_BYTES).hexdigest())


def at(quote, text=NOTE):
    """The API's character citation of ``quote`` where it stands in ``text``."""
    return f.char_cite(quote, text.index(quote))


def plain(text):
    return f.text_block(text)


def cited(text, *citations):
    return f.text_block(text, citations)


def reply(*blocks, result):
    """A reply message: the blocks, then the final JSON in its fenced block."""
    return f.message([*blocks, plain(f.fenced(result))])


def entry(qid='q1', outcome='answered', answer=ANSWER, value='yes', read='the findings'):
    return {'question_id': qid, 'outcome': outcome, 'answer': answer, 'value': value, 'read': read}


def verdict(qid='q1', verdict='agree', alone=True, reason='The passage states it by itself.'):
    return {'question_id': qid, 'verdict': verdict, 'alone': alone, 'reason': reason}


def sections_reply(sections, result, preface):
    """A reply: the preface, each section - its marker line, then its blocks -, END, then the final JSON."""
    blocks = [plain(preface)]
    for marker, *inside in sections:
        blocks.append(plain(f'\n{marker}\n'))
        blocks.extend(inside)
    blocks.append(plain('\nEND\n'))
    return reply(*blocks, result=result)


def finder_reply(*sections, entries=None):
    return sections_reply(sections, {'answers': entries if entries is not None else [entry()]},
                          'I read every page of the document.\n')


def checker_reply(*sections, entries=None):
    return sections_reply(sections, {'verdicts': entries if entries is not None else [verdict()]},
                          'I read each passage alone, then the whole document.\n')


def good_finder(**kwargs):
    """The finder's answer to q1, its section naming the line and the code in prose before its citation (CODING A3)."""
    return finder_reply(('ANSWER q1', plain('The question concerns line L2 (45380). The report states: '),
                         cited(BIOPSY, at(BIOPSY))), **kwargs)


def good_checker(**kwargs):
    return checker_reply(('VERIFY q1', cited('The cecal biopsies are stated.', at(BIOPSY))), **kwargs)


DEFAULT = object()


def judge(finder, checker=DEFAULT, *, questions=QUESTIONS, document=None, held=False):
    """The rows of one search, as the step makes them: the finder's reply read against the askable questions it was
    given, the checker's - asked only when there are proposals - against those proposals, then
    studio.fable.answers.found_rows. ``checker`` None: it was not asked."""
    document = document or text_document()
    checker = good_checker() if checker is DEFAULT else checker
    read = answers.read_finder(finder, questions)
    proposed = answers.proposals(answers.structural(questions, read, document))
    checked = None if checker is None or not proposed else answers.read_checker(checker, proposed)
    return answers.found_rows(questions, read, checked, document=document, held=held)


def proposed_by(finder=None, questions=QUESTIONS, document=None):
    """The proposals the checker is given for ``finder`` (good_finder()), as the step gives them."""
    finder = good_finder() if finder is None else finder
    read = answers.read_finder(finder, questions)
    return answers.proposals(answers.structural(questions, read, document or text_document()))


def instruction_json(text):
    """The JSON an instruction opens with (its first paragraph, after the line naming it)."""
    return json.loads(text.split('\n\n')[0].split('\n', 1)[1])


def passage(quote, text=NOTE):
    start = text.index(quote)
    return {'text': quote, 'page': None, 'start': start, 'end': start + len(quote)}


# --- V0 and the agree rule, rule by rule (R3-10 item 3; F8) ---------------------------------------------------------------

class V0RuleTests(SimpleTestCase):
    def test_a_found_answer_that_passes_every_rule_is_accepted(self):
        [row] = judge(good_finder())
        self.assertEqual(row, {'question_key': 'q1', 'question': QUESTION, 'outcome': 'answered', 'answer': ANSWER,
                               'value': 'yes', 'quotes': [passage(BIOPSY)], 'checker_citations': [passage(BIOPSY)],
                               'verdict': 'agree', 'alone': True, 'accepted': True, 'reason': answers.ACCEPTED})

    def test_a_pdf_passage_with_its_page_is_accepted(self):
        finder = finder_reply(('ANSWER q1', cited(BIOPSY, f.page_cite(BIOPSY, 2))))
        checker = checker_reply(('VERIFY q1', cited('Stated on page 2.', f.page_cite(BIOPSY, 2))))
        [row] = judge(finder, checker, document=pdf_document())
        self.assertEqual((row['accepted'], row['reason'], row['quotes']),
                         (True, answers.ACCEPTED, [{'text': BIOPSY, 'page': 2, 'start': None, 'end': None}]))
        self.assertEqual(row['checker_citations'], [{'text': BIOPSY, 'page': 2, 'start': None, 'end': None}])

    def test_an_outcome_other_than_exactly_answered_is_not_used(self):
        for outcome in ('conflicting', 'not_documented', 'not_in_document', 'Answered', 'ANSWERED', 'answered ',
                        ' answered', 'answer', ''):
            with self.subTest(outcome=outcome):
                [row] = judge(good_finder(entries=[entry(outcome=outcome)]))
                self.assertEqual((row['accepted'], row['reason']), (False, answers.NOT_ANSWERED))
                self.assertEqual(row['outcome'], outcome if outcome in answers.OUTCOMES else '')
                self.assertEqual(row['quotes'], [passage(BIOPSY)])  # its located passage is kept, as help
                self.assertEqual((row['verdict'], row['alone'], row['checker_citations']), ('', None, []))

    def test_a_blank_answer_is_not_used(self):
        for answer in ('', '   ', '﻿', '\n\t', None):
            with self.subTest(answer=answer):
                [row] = judge(good_finder(entries=[entry(answer=answer)]))
                self.assertEqual((row['accepted'], row['reason']), (False, answers.BLANK_ANSWER))

    def test_an_id_the_round_did_not_ask_answers_nothing(self):
        # the finder's JSON answers q9, which is no askable question of the round, beside q1's own section: q1 is
        # missing, and the entry for q9 is no one's
        finder = finder_reply(('ANSWER q1', cited(BIOPSY, at(BIOPSY))), entries=[entry('q9')])
        [row] = judge(finder)
        self.assertEqual((row['question_key'], row['accepted'], row['reason'], row['quotes']),
                         ('q1', False, answers.MISSING, [passage(BIOPSY)]))
        # a section opened for q9 is a marker naming an id the finder was not given: the reply is malformed (D-X-83),
        # and no row is written
        finder = finder_reply(('ANSWER q9', cited(BIOPSY, at(BIOPSY))), entries=[entry('q9')])
        self.assertEqual(answers.read_finder(finder, QUESTIONS).malformed, answers.MALFORMED_ORDER)
        self.assertEqual(judge(finder), [])

    def test_a_question_answered_twice_is_not_used(self):
        for second in (entry(answer='No biopsy was taken.', value='no'), entry()):
            with self.subTest(second=second):
                [row] = judge(good_finder(entries=[entry(), second]))
                self.assertEqual((row['accepted'], row['reason'], row['outcome'], row['answer'], row['value']),
                                 (False, answers.ANSWERED_TWICE, '', '', ''))

    def test_a_question_the_finder_did_not_answer_is_not_used(self):
        [row] = judge(good_finder(entries=[]))
        self.assertEqual((row['accepted'], row['reason']), (False, answers.MISSING))

    def test_a_citation_outside_the_questions_own_section_counts_for_none(self):
        two = QUESTIONS + [{'id': 'q2', 'text': 'Was the cecum reached?', 'lines': ['L1'], 'codes': ['45385'],
                            'source': 'checker'}]
        result = {'answers': [entry()]}
        layouts = {
            'before every section': reply(plain('I read every page.\n'), cited(BIOPSY, at(BIOPSY)),
                                          plain('\nANSWER q1\nThe report states it.\nEND\n'), result=result),
            'after END': reply(plain('I read every page.\n\nANSWER q1\nThe report states it.\nEND\n'),
                               cited(BIOPSY, at(BIOPSY)), plain('\n'), result=result),
            "in another question's section": reply(plain('Read.\n\nANSWER q1\nThe report states it.\n\nANSWER q2\n'),
                                                   cited(BIOPSY, at(BIOPSY)), plain('\nEND\n'), result=result),
            'in the block that opens the section': reply(plain('Read.\n'),
                                                         cited('\nANSWER q1\nTwo biopsies were taken.', at(BIOPSY)),
                                                         plain('\nEND\n'), result=result),
            # after the marker, but in a block that itself holds the section's END: which part it cites is unknown
            'in a block that closes the section': reply(plain('Read.\n\nANSWER q1\n'),
                                                        cited('Two biopsies were taken.\nEND\n', at(BIOPSY)),
                                                        result=result),
            'inside the final answer': f.message([plain('Read.\n\nANSWER q1\nThe report states it.\nEND\n'),
                                                  cited(f.fenced(result), at(BIOPSY))]),
        }
        for name, finder in layouts.items():
            # the round asked what the reply's sections answer (D-X-83: a question given that opens no section makes
            # the reply malformed, which is its own test)
            questions = two if name == "in another question's section" else QUESTIONS
            with self.subTest(layout=name):
                read = answers.read_finder(finder, questions)
                self.assertEqual(read.malformed, '')
                rows = judge(finder, questions=questions)
                self.assertEqual((rows[0]['accepted'], rows[0]['reason'], rows[0]['quotes']),
                                 (False, answers.NO_CITATION, []))

    def test_every_citation_in_the_section_must_be_located(self):
        start = NOTE.index(BIOPSY)
        unlocated = {
            'another document': {**at(BIOPSY), 'document_index': 1},
            'an index that is a boolean': {**at(BIOPSY), 'document_index': False},
            'no index': {key: value for key, value in at(BIOPSY).items() if key != 'document_index'},
            'another title': {**at(BIOPSY), 'document_title': 'Another note'},
            'characters shifted (another revision of the text)': f.char_cite(BIOPSY, start + 3),
            "text that is not the document's at that place": {**at(BIOPSY), 'cited_text': BIOPSY.upper()},
            'a range past the end': f.char_cite(BIOPSY, len(NOTE) - 4),
            'an empty range': {**at(BIOPSY), 'end_char_index': start},
            'an index that is text': {**at(BIOPSY), 'start_char_index': str(start)},
            'a page location on a text document': {**f.page_cite(BIOPSY, 1), 'document_title': 'Pasted text'},
            'a blank passage': {**f.char_cite('   ', NOTE.index('\n')), 'cited_text': '   '},
            'no passage': {key: value for key, value in at(BIOPSY).items() if key != 'cited_text'},
            'not an object': 'cited',
        }
        for name, citation in unlocated.items():
            with self.subTest(citation=name):
                [row] = judge(finder_reply(('ANSWER q1', cited(BIOPSY, at(BIOPSY), citation))))
                self.assertEqual((row['accepted'], row['reason']), (False, answers.NOT_LOCATED))
                self.assertEqual(row['quotes'], [passage(BIOPSY)])  # only a located passage is a quote

    def test_a_pdf_citation_needs_an_integer_page(self):
        good = f.page_cite(BIOPSY, 1)
        unlocated = {
            'no page': {key: value for key, value in good.items() if key != 'start_page_number'},
            'page 0': f.page_cite(BIOPSY, 0),
            'a page that is text': {**good, 'start_page_number': '1'},
            'a page that is a boolean': {**good, 'start_page_number': True},
            'a page that is a fraction': {**good, 'start_page_number': 1.0},
            'an end before its start': {**f.page_cite(BIOPSY, 3), 'end_page_number': 2},
            'a character location on a PDF': {**at(BIOPSY), 'document_title': 'synthetic-note.pdf'},
        }
        for name, citation in unlocated.items():
            with self.subTest(citation=name):
                [row] = judge(finder_reply(('ANSWER q1', cited(BIOPSY, citation))), document=pdf_document())
                self.assertEqual((row['accepted'], row['reason'], row['quotes']), (False, answers.NOT_LOCATED, []))

    def test_the_checkers_verdict_must_be_exactly_agree(self):
        for value in ('disagree', 'Agree', 'AGREE', 'agree ', ' agree', 'agreed', '', None):
            with self.subTest(verdict=value):
                [row] = judge(good_finder(), good_checker(entries=[verdict(verdict=value)]))
                self.assertEqual((row['accepted'], row['reason']), (False, answers.NOT_AGREED))
                self.assertEqual(row['verdict'], 'disagree' if value == 'disagree' else '')

    def test_alone_must_be_exactly_true(self):
        for value in (False, None, 1, 'true', 'True', 'yes', [True], {'alone': True}):
            with self.subTest(alone=value):
                [row] = judge(good_finder(), good_checker(entries=[verdict(alone=value)]))
                self.assertEqual((row['accepted'], row['reason']), (False, answers.NOT_ALONE))
                self.assertEqual(row['alone'], False if value is False else None)
        absent = {key: value for key, value in verdict().items() if key != 'alone'}
        [row] = judge(good_finder(), good_checker(entries=[absent]))
        self.assertEqual((row['accepted'], row['reason'], row['alone']), (False, answers.NOT_ALONE, None))

    def test_a_hold_standing_at_acceptance_accepts_nothing(self):
        [row] = judge(good_finder(), held=True)
        self.assertEqual((row['accepted'], row['reason']), (False, answers.HOLD))
        self.assertEqual((row['verdict'], row['alone'], row['checker_citations']), ('agree', True, [passage(BIOPSY)]))

    def test_without_one_readable_verdict_nothing_is_accepted(self):
        cases = {
            answers.NOT_CHECKED: None,
            answers.CHECKER_UNREADABLE: f.message([plain('VERIFY q1\nI agree with the answer.\nEND\n')]),
            answers.NO_VERDICT: good_checker(entries=[verdict('q2')]),
            answers.VERDICT_TWICE: good_checker(entries=[verdict(), verdict()]),
        }
        for reason, checker in cases.items():
            with self.subTest(reason=reason):
                [row] = judge(good_finder(), checker)
                self.assertEqual((row['accepted'], row['reason']), (False, reason))
                self.assertEqual((row['verdict'], row['alone']), ('', None))

    def test_only_answers_that_pass_the_structural_part_are_put_to_the_checker(self):
        questions = QUESTIONS + [
            {'id': 'q2', 'text': 'How many polyps were removed?', 'lines': ['L1'], 'codes': ['45385'],
             'source': 'reader'},
            {'id': 'q3', 'text': 'Was the cecum reached?', 'lines': ['L1'], 'codes': ['45385'], 'source': 'checker'}]
        finder = finder_reply(('ANSWER q1', cited(BIOPSY, at(BIOPSY))), ('ANSWER q2', cited(SNARE, at(SNARE))),
                              ('ANSWER q3', plain('The report says so.')),
                              entries=[entry(read='ZZ-READ-NOT-SENT'), entry('q2', outcome='not_documented', answer=''),
                                       entry('q3', answer='The cecum was reached.')])
        rows = answers.structural(questions, answers.read_finder(finder, questions), text_document())
        self.assertEqual([(row['question_key'], row['reason']) for row in rows],
                         [('q1', answers.PROPOSED), ('q2', answers.NOT_ANSWERED), ('q3', answers.NO_CITATION)])
        proposed = answers.proposals(rows)
        self.assertEqual([row['question_key'] for row in proposed], ['q1'])
        text = answers.checker_instruction(proposed, questions, ROWS, CONTEXT)
        # the passages are the API's citations of the finder's own section, never the finder's JSON
        self.assertEqual(instruction_json(text), [{
            'id': 'q1', 'question': QUESTION,
            'lines': [{'line': 'L2', 'code': '45380', 'status': 'needs_answer', 'reason': 'Documented.',
                       'second_check_reason': 'Agreed.'}],
            'answer': ANSWER, 'value': 'yes', 'passages': [{'passage': BIOPSY, 'page': None}]}])
        self.assertNotIn('ZZ-READ-NOT-SENT', text)
        self.assertTrue(text.endswith(f'\n\n{prompts.practice_context(CONTEXT)}\n\nCheck each answer against the '
                                      'document.'))


class V0LimitTests(SimpleTestCase):
    """What V0 cannot see, by design (D-F-38; F8's LIMIT pins): a passage that does not state the answer passes the
    structure; only the checker - its exact "agree" and its own "alone" - can refuse it. Each case is pinned both ways:
    a proposal put to the checker, used when the checker agrees with alone true, not used when it does not."""
    CASES = {
        # a title proves nothing in either direction (D2), but its words are cited in the question's own section
        'a title as proof of a biopsy': ('Was a biopsy taken?', TITLE, 'A biopsy was taken.'),
        # the passage states one polyp: the count is added beyond its words
        'a passage stating another fact': ('How many polyps were removed?', SNARE, 'Two polyps were removed.'),
        # an ns-03-type trap: the cecal biopsies answer a neighbouring question, not the polyp site's
        "a neighbouring question's passage": ("Was a biopsy taken at the polyp's site?", BIOPSY,
                                              "A biopsy was taken at the polyp's site."),
    }

    def test_a_meaning_trap_passes_v0_and_only_the_checker_refuses_it(self):
        for name, (question, quote, answer) in self.CASES.items():
            questions = [{'id': 'q1', 'text': question, 'lines': ['L2'], 'codes': ['45380'], 'source': 'reader'}]
            finder = finder_reply(('ANSWER q1', cited(quote, at(quote))), entries=[entry(answer=answer)])
            with self.subTest(case=name):
                rows = answers.structural(questions, answers.read_finder(finder, questions), text_document())
                self.assertEqual([row['reason'] for row in rows], [answers.PROPOSED])
                [used] = judge(finder, good_checker(), questions=questions)
                self.assertEqual((used['accepted'], used['reason']), (True, answers.ACCEPTED))
                for refusal, reason in ((verdict(verdict='disagree'), answers.NOT_AGREED),
                                        (verdict(alone=False), answers.NOT_ALONE)):
                    [row] = judge(finder, good_checker(entries=[refusal]), questions=questions)
                    self.assertEqual((row['accepted'], row['reason']), (False, reason))


# --- the sections (D-X-59), read exactly or not at all (the lead's D-X-83) --------------------------------------------

TWO = QUESTIONS + [{'id': 'q2', 'text': 'Was a polyp removed?', 'lines': ['L1'], 'codes': ['45385'],
                   'source': 'reader'}]
POLYP = 'A polyp was removed by snare.'
TWO_ENTRIES = [entry(), entry('q2', answer=POLYP)]


def two_finder(inside_q1=(), after=()):
    """The finder's answers to both of TWO, each section exact and citing its own passage - q1 the biopsies, q2 the
    polyp: a reply partial filing would accept for both -, with ``inside_q1`` (blocks) at the end of q1's section and
    ``after`` (blocks) after the last section's END."""
    blocks = [plain('I read every page of the document.\n'), plain('\nANSWER q1\n'), cited(BIOPSY, at(BIOPSY)),
              *inside_q1, plain('\nANSWER q2\n'), cited(SNARE, at(SNARE)), plain('\nEND\n'), *after]
    return reply(*blocks, result={'answers': TWO_ENTRIES})


def two_checker(*sections):
    """The checker agreeing with both proposals of TWO, in its own VERIFY sections (by default, exact and in order)."""
    sections = sections or (('VERIFY q1', cited('The cecal biopsies are stated.', at(BIOPSY))),
                            ('VERIFY q2', cited('The snare removal is stated.', at(SNARE))))
    return checker_reply(*sections, entries=[verdict(), verdict('q2')])


def planted(line):
    """two_finder() with ``line`` - a marker for q2 written as a model may write it - planted in q1's section, before a
    passage that is not q1's: partial filing (refutation round 1's reader) would end q1's section there and accept
    both."""
    return two_finder(inside_q1=(plain(f'\n{line}\n'), cited(TITLE, at(TITLE))))


# D-X-83's planted cases: one per normalization the ruling names (emphasis, bullet, number, letter, case, missing q),
# each a line whose first word is ANSWER once that normalization is read past, but which is no exact marker
PLANTED = {'emphasis': '**ANSWER q2**', 'emphasis (underscores)': '__ANSWER q2__', 'bullet': '- ANSWER q2',
           'number': '1. ANSWER q2', 'letter': 'a. ANSWER q2', 'case': 'Answer q2', 'missing q': 'ANSWER 2'}
# Every marker form the refutation found, as a model may write a marker for q2: refutation round 1's (A-r1-support-0),
# round 2's underscore emphasis (A-r2-repairs-0), its ids without their q (A-r2-repairs-1), forms with a word before the
# id or the word (NEEDS 25(b)), letter forms D-X-83 reads past (compatibility forms, emphasis inside the word), and END
# written as a model may write it, which left the last section open (NEEDS 25(a))
MALFORMED_MARKERS = ('ANSWER: q2', 'ANSWER:q2', '**ANSWER:** q2', '**ANSWER**: q2', '### ANSWER: q2', 'ANSWER (q2)',
                     'ANSWER [q2]', 'ANSWER `q2`', 'ANSWER #q2', 'ANSWER - q2', 'ANSWER — q2', '• ANSWER q2',
                     '– ANSWER q2', '| ANSWER q2 |', 'ANSWER q 2', 'ANSWERq2', 'ANSWER_q2',
                     '1) ANSWER q2', 'ANSWER\tq2', 'ANSWER q2', 'ANSWER q2.')
UNDERSCORED = ('__ANSWER q2__', '_ANSWER q2_', '**_ANSWER q2_**', '___ANSWER q2___', '__ANSWER: q2__', '*ANSWER* _q2_',
               'ANSWER _q2_', '__VERIFY q2__')
WITHOUT_Q = ('ANSWER 2', 'ANSWER #2', '**ANSWER 2**', 'ANSWER q-2', 'ANSWER Q-2', 'ANSWER q:2', 'ANSWER Q.2',
             'ANSWER q#2', 'ANSWER q_2', 'ANSWER q–2', 'ANSWER (2)', 'Answer 2:', '## ANSWER 2', 'ANSWER 2.',
             '1. ANSWER 2', 'ANSWER [2]', 'VERIFY 2', 'ANSWER 2 (the polyp)')
WORDED = ('Answer to q2:', 'ANSWER for q2', 'a. ANSWER q2', '(b) ANSWER q2', 'iv. ANSWER q2', '2.1 ANSWER q2',
          'ANSWER-q2', 'ANSWER2', 'ＡＮＳＷＥＲ q2', 'ANSWER q２', '**ANS**WER q2', 'VERIFY_q2', 'answer q2', 'Answer Q2',
          '> ANSWER q2', '“ANSWER q2”', ' ANSWER q2', 'ANSWER q02')
END_FORMS = ('END.', '**END**', '## END', 'End', '`END`', 'END:', '-- END --', 'End of the sections.',
             'END_OF_SECTIONS', 'END-OF-SECTIONS', 'End-of-analysis', 'Ｅｎｄ')
# labels with no section word: no line rule sees them, so the question they were meant for opens no section - and the
# order rule refuses the reply (A-r2-clinical-2: they gave the question before them the next question's passage)
LABELS = ('### q2', 'Q2:', '**q2.**', 'Question q2', 'ANSWERS q2', 'Next, ANSWER q2', 'Polyp (q2):')

# Repair round 3 (the check of round 2, its LOW): an extra label beside its question's exact marker, in a shape no rule
# read, filed the passage after it in the section it stood in. The shapes the check names, each written as a label for
# q2 inside q1's section: those D-X-83's reading folds - marker-like, so the line rule refuses the reply ...
FOLDED_LABELS = {
    'a letter bullet': ('o ANSWER q2', 'O ANSWER q2', 'v ANSWER q2', 'x ANSWER q2', '\u00d8 ANSWER q2',
                        '\u00fc ANSWER q2'),
    'numbering or lettering without its closing mark': ('1.a ANSWER q2', '1a ANSWER q2', 'A1. ANSWER q2',
                                                       'Q2. ANSWER q2', 'a - ANSWER q2', 'aa. ANSWER q2',
                                                       'xl. ANSWER q2', 'II-A. ANSWER q2', '2nd ANSWER q2',
                                                       'b- ANSWER q2', 'q2 ANSWER'),
    'markup': ('<b>ANSWER q2</b>', '<strong>ANSWER q2</strong>', '<em>ANSWER q2</em>', '<u>ANSWER q2</u>',
               '<mark>ANSWER q2</mark>', '<ANSWER q2>'),
    'a character with no letter of its own in the word': ('AN\u200bSWER q2', 'AN\u00adSWER q2', 'AN\u2060SWER q2',
                                                           'A\u0301NSWER q2', 'A\ufe0fNSWER q2', 'VER\u0130FY q2'),
    'a modifier or click letter before it': ('\u02bbANSWER q2', '\u02c8ANSWER q2', '\u01c0 ANSWER q2 \u01c0'),
    'emphasis inside the word': ('_A_NSWER q2', 'AN_SWER q2', '**A**NSWER q2'),
    'letters written apart': ('A N S W E R q2', 'A.N.S.W.E.R. q2', 'E N D', 'E.N.D.', 'D X D1'),
}
# ... and those no reading folds, which name the question by its id: a line inside a section naming another question
# refuses the reply - whole-word variants, look-alike letters, a word before the section word, and A-r2-clinical-2's
# labels written beside the exact marker (the check: 16 of its 18 name the id; the other two are the LIMIT below)
NAMING_LABELS = {
    'a whole-word variant': ('ANSWERS q2', 'ANSWERED q2', 'ANSWERING q2', 'VERIFYING q2', 'Answers: q2'),
    'a look-alike letter': ('\u0410NSWER q2', 'ANSW\u0415R q2', '\u0391\u039dSW\u0395R q2'),
    'a word before the section word': ('Next, ANSWER q2', 'Step 2: ANSWER q2', 'No. 2 ANSWER q2', 'q2 is next.'),
    "A-r2-clinical-2's labels": ('### q2', 'Q2:', '**q2.**', 'Question q2', '## Q2', '(q2)', '**Question q2**', 'q2:',
                                 'For q2:', 'Polyp question (q2)', 'Re: q2', 'Item q2', 'q-2:', 'Q 2:'),
}
# every line boundary str.splitlines reads besides the line feed: a marker after one is a line of its own
LINE_BREAKS = ('\r', '\x0b', '\x0c', '\x1c', '\x1d', '\x1e', '\x85', '\u2028', '\u2029')
# one case per normalization of the reading, with no id, so that only the line rule can refuse it - each guard has a
# case no other rule covers
NORMALIZED = {
    'compatibility forms folded': '\uff25\uff2e\uff24',
    'marks folded': '\u00c9ND of the sections',
    'a format character removed': 'EN\u00adD of the sections',
    'a zero-width space removed': 'EN\u200bD of the sections',
    'a modifier letter removed': '\u02bbEND',
    'markup removed': '<strong>END</strong>',
    'markup kept': '<END>',
    'emphasis removed': '**E**ND of the sections',
    'emphasis read as a separator': 'END_OF_SECTIONS',
    'a single letter set aside': 'o END',
    'a word joined to a digit set aside': '2nd END',
    'a letter repeated, closed by a mark': 'aa. END',
    'a roman numeral, closed by a mark': 'xl. END',
    'a list label joined by a hyphen': 'II-A. END',
    'letters written apart': 'E N D of the sections',
    'letters that spell nothing but a section word': 'E-N-D',
    'a section word joined to a label': 'DXD1',
    'case': 'end',
}
# V0's recorded limit (module docstring): labels no rule reads that name their question without its id, and END in a
# shape no reading folds, written between two sections
UNREAD_LABELS = ('Question 2:', '2)', 'Biopsies:', 'Next, ANSWER 2', 'ENDS', 'Ending', '\u0415ND')


def conflict_planted(line):
    """The check's conflict placement: q1 conflicting with its own two passages (the biopsies, the title), ``line``
    and the polyp's passage after them in q1's section, then q2's exact section citing the polyp - read as prose, the
    line gives q1 the polyp's passage as a third option, which the endpoint would store."""
    blocks = [plain('I read every page of the document.\n'), plain('\nANSWER q1\n'), cited(BIOPSY, at(BIOPSY)),
              plain('\n'), cited(TITLE, at(TITLE)), plain(f'\n{line}\n'), cited(SNARE, at(SNARE)),
              plain('\nANSWER q2\n'), cited(SNARE, at(SNARE)), plain('\nEND\n')]
    return reply(*blocks, result={'answers': [entry(outcome='conflicting', answer=''), entry('q2', answer=POLYP)]})

# Repair round 3 (the check of round 2, lane A's MEDIUM): a reply whose last section no END line and no fence closes let
# the final answer close it, so a closing summary's citation joined the last question - a conflict offered it as an
# option, the endpoint stored it as the biopsy answer, and an answered question was accepted with it among its passages.
# The check's own note and questions (synthetic).
CLOSING_NOTE = ('SYNTHETIC COLONOSCOPY REPORT\n'
                'A 9 mm pedunculated polyp in the descending colon was resected en bloc with a hot snare.\n'
                'A second 4 mm polyp in the rectum was removed with cold forceps.\n'
                'Cold forceps biopsies were obtained from the cecum.\n'
                'Impression: no biopsies were obtained.\n'
                'Plan: repeat colonoscopy in 3 years.')
HOT_SNARE = 'A 9 mm pedunculated polyp in the descending colon was resected en bloc with a hot snare.'
FORCEPS = 'A second 4 mm polyp in the rectum was removed with cold forceps.'
BIOPSIES_YES = 'Cold forceps biopsies were obtained from the cecum.'
BIOPSIES_NO = 'Impression: no biopsies were obtained.'
REPEAT_PLAN = 'Plan: repeat colonoscopy in 3 years.'
CLOSING_QUESTIONS = [{'id': 'q1', 'text': 'How were the polyps removed?', 'lines': ['L1'], 'codes': ['45385'],
                      'source': 'reader'},
                     {'id': 'q2', 'text': 'Were any biopsies obtained during this colonoscopy?', 'lines': ['L2'],
                      'codes': ['45380'], 'source': 'reader'}]


def closing_cited(quote):
    return cited(quote, at(quote, CLOSING_NOTE))


def closing_entries(q2='conflicting'):
    answered = q2 == answers.ANSWERED
    return [entry(answer='By hot snare.', value='snare'),
            entry('q2', outcome=q2, answer='Biopsies were obtained.' if answered else '',
                  value='yes' if answered else '')]


def closing_blocks(q2='conflicting'):
    """q1's exact section citing the hot snare, then q2's citing its own biopsy passages - both of them for a conflict,
    the first alone for an answer -, with nothing closing q2's section."""
    own = [closing_cited(BIOPSIES_YES)] + ([] if q2 == answers.ANSWERED else [plain('\n'), closing_cited(BIOPSIES_NO)])
    return [plain('I read every page of the document.\n'), plain('\nANSWER q1\n'), closing_cited(HOT_SNARE),
            plain('\nANSWER q2\n'), *own]


def closing_reply(*after, q2='conflicting'):
    """closing_blocks, then ``after`` (blocks: what follows the last section), then the final JSON in its fence."""
    return reply(*closing_blocks(q2), *after, result={'answers': closing_entries(q2)})


def closing_summary(quote=FORCEPS, words='In summary, the polyps were removed: '):
    return (plain(f'\n\n{words}'), closing_cited(quote))


class SectionGrammarTests(SimpleTestCase):
    def assert_files_nothing(self, finder, why, questions=TWO):
        """``finder`` is malformed for ``why`` (D-X-83): its JSON read and recorded, nothing of it filed - no row, with
        the checker asked or not, and the round's record says MALFORMED with 0 rows."""
        read = answers.read_finder(finder, questions)
        self.assertEqual((read.malformed, read.cited), (why, {}))
        self.assertIsNotNone(read.entries)
        self.assertEqual(answers.structural(questions, read, text_document()), [])
        self.assertEqual(answers.found_rows(questions, read, None, document=text_document()), [])
        self.assertEqual(judge(finder, two_checker(), questions=questions), [])
        record = answers.result_record(finder=read, rows=[])
        self.assertEqual((record['skipped'], record['rows'], record['reasons'], record['finder']['malformed']),
                         (answers.MALFORMED, 0, {}, why))

    def assert_offers_nothing(self, finder, why, questions=TWO):
        """``finder`` (conflict_planted) is malformed for ``why``: no row, so no option for any question."""
        read = answers.read_finder(finder, questions)
        self.assertEqual((read.malformed, read.cited), (why, {}))
        self.assertEqual(answers.structural(questions, read, text_document()), [])

    def test_prose_naming_a_line_and_a_code_ends_no_section(self):
        [row] = judge(good_finder())
        self.assertEqual((row['accepted'], row['quotes']), (True, [passage(BIOPSY)]))
        # the control: the coder's own line-label rule would have ended the section at that very line
        self.assertIsNotNone(fable_result._MARKER_LIKE.search(
            'The question concerns line L2 (45380). The report states: ' + BIOPSY))

    def test_a_marker_in_the_wrong_case_or_shape_is_no_section_and_the_reply_files_nothing(self):
        # D-X-59's own case (ANSWER Q1 is no section), now with D-X-83's consequence: the whole reply is unusable
        for marker in ('ANSWER Q1', 'answer q1', 'Answer q1', 'ANSWER q01', 'ANSWER  q1', ' ANSWER q1', 'ANSWER q1:',
                       '## ANSWER q1', '**ANSWER q1**', '1. ANSWER q1', '> ANSWER q1', 'ANSWER q1 (the biopsies)',
                       'VERIFY q1', 'ANSWERq1', 'ANSWER\tq1'):
            with self.subTest(marker=marker):
                self.assert_files_nothing(finder_reply((marker, cited(BIOPSY, at(BIOPSY)))), answers.MALFORMED_LINE,
                                          questions=QUESTIONS)

    def test_the_control_two_exact_sections_in_order_file_each_question_its_own_passage(self):
        read = answers.read_finder(two_finder(), TWO)
        self.assertEqual((read.malformed, read.cited), ('', {'q1': [at(BIOPSY)], 'q2': [at(SNARE)]}))
        first, second = judge(two_finder(), two_checker(), questions=TWO)
        self.assertEqual([(first['accepted'], first['quotes']), (second['accepted'], second['quotes'])],
                         [(True, [passage(BIOPSY)]), (True, [passage(SNARE)])])

    def test_d_x_83_one_planted_case_per_normalization_and_the_reply_files_nothing(self):
        # the lead's D-X-83: a marker-like line that is not exactly a marker makes the WHOLE reply unusable - q1's own
        # exact section, and q2's, which partial filing would file and the checker accept, are filed for no one
        for name, line in PLANTED.items():
            with self.subTest(normalization=name, line=line):
                self.assertTrue(answers._marker_like(line))
                self.assert_files_nothing(planted(line), answers.MALFORMED_LINE)
                self.assert_offers_nothing(conflict_planted(line), answers.MALFORMED_LINE)

    def test_d_x_83_a_repeated_marker_and_markers_out_of_order_file_nothing(self):
        cases = {
            # the repeat round 1's repair dropped for its own id alone (A-r1-support-1, A-r2-clinical-0)
            'repeated': (two_finder(inside_q1=(plain('\nANSWER q1\n'), cited(TITLE, at(TITLE)))),
                         answers.MALFORMED_REPEATED),
            'out of order': (reply(plain('Read.\n\nANSWER q2\n'), cited(SNARE, at(SNARE)), plain('\nANSWER q1\n'),
                                   cited(BIOPSY, at(BIOPSY)), plain('\nEND\n'), result={'answers': TWO_ENTRIES}),
                             answers.MALFORMED_ORDER),
        }
        for name, (finder, why) in cases.items():
            with self.subTest(case=name):
                self.assert_files_nothing(finder, why)

    def test_a_repeat_gives_no_question_the_labels_after_it(self):
        # refutation round 2 (A-r2-clinical-0): with a repeated marker, every label after it is suspect - a conflict of
        # the biopsy question was offered the cecum's two passages, which a member could choose; now no section of such
        # a reply counts for any question, so nothing is offered as help or as an option, and the checker is never asked
        questions = [{'id': 'q1', 'text': 'Was a polyp removed, and how?', 'lines': ['L1'], 'codes': ['45385'],
                      'source': 'reader'},
                     {'id': 'q2', 'text': 'Were biopsies taken?', 'lines': ['L2'], 'codes': ['45380'],
                      'source': 'reader'},
                     {'id': 'q3', 'text': 'Was the cecum reached?', 'lines': ['L1'], 'codes': ['45385'],
                      'source': 'checker'}]
        entries = [entry(answer='Removed by cold snare.'), entry('q2', outcome='conflicting', answer=''),
                   entry('q3', answer='The cecum was reached.')]
        sections = [('ANSWER q1', cited(SNARE, at(SNARE))),
                    ('ANSWER q1', cited(BIOPSY, at(BIOPSY)), plain('\n'), cited(TITLE, at(TITLE))),
                    ('ANSWER q2', cited('Plan: follow up per pathology.', at('Plan: follow up per pathology.')))]
        for third in ('answered', 'not_documented'):  # NEEDS 25(b)'s "answered" trigger alone would miss the second
            finder = finder_reply(*sections, entries=entries[:2] + [entry('q3', outcome=third, answer='')])
            with self.subTest(q3=third):
                self.assert_files_nothing(finder, answers.MALFORMED_REPEATED, questions=questions)
        # the control: the same reply labelled q1, q2, q3 offers the biopsy question its own two passages
        labelled = finder_reply(sections[0], ('ANSWER q2',) + sections[1][1:], ('ANSWER q3',) + sections[2][1:],
                                entries=entries)
        rows = answers.structural(questions, answers.read_finder(labelled, questions), text_document())
        self.assertEqual(answers.options(rows[1]), [answers.chosen_rendering(passage(BIOPSY)),
                                                    answers.chosen_rendering(passage(TITLE))])

    def test_every_marker_form_the_refutation_found_makes_the_reply_unusable(self):
        for group, lines in (('round 1', MALFORMED_MARKERS), ('underscores', UNDERSCORED), ('without q', WITHOUT_Q),
                             ('worded and lettered', WORDED)):
            for line in lines:
                with self.subTest(group=group, line=line):
                    self.assertTrue(answers._marker_like(line))
                    self.assert_files_nothing(planted(line), answers.MALFORMED_LINE)
                    # where q2's marker belongs, the same line leaves no section open for it either
                    finder = finder_reply(('ANSWER q1', plain('Yes, as the analysis above shows.')),
                                          (line, cited(SNARE, at(SNARE))), entries=TWO_ENTRIES)
                    self.assert_files_nothing(finder, answers.MALFORMED_LINE)

    def test_end_written_as_a_model_may_write_it_makes_the_reply_unusable(self):
        # NEEDS 25(a): "END." left the last section open, so a closing summary's passage joined the last question
        for line in END_FORMS:
            with self.subTest(line=line):
                self.assertTrue(answers._marker_like(line))
                finder = reply(plain('Read.\n\nANSWER q1\n'), cited(BIOPSY, at(BIOPSY)),
                               plain('\nANSWER q2\nThe polyp.\n'), plain(f'{line}\nIn summary: '),
                               cited(SNARE, at(SNARE)), result={'answers': TWO_ENTRIES})
                self.assert_files_nothing(finder, answers.MALFORMED_LINE)
        # the control: the exact END closes the section, so the summary's passage counts for no one
        finder = reply(plain('Read.\n\nANSWER q1\n'), cited(BIOPSY, at(BIOPSY)), plain('\nANSWER q2\nThe polyp.\n'),
                       plain('END\nIn summary: '), cited(SNARE, at(SNARE)), result={'answers': TWO_ENTRIES})
        first, second = answers.structural(TWO, answers.read_finder(finder, TWO), text_document())
        self.assertEqual((first['reason'], second['reason'], second['quotes']),
                         (answers.PROPOSED, answers.NO_CITATION, []))

    def test_a_last_section_no_end_line_closes_files_nothing(self):
        # the check of round 2 (lane A's MEDIUM), its own input: no END line before the closing summary, q2
        # conflicting - the head offered the rectal polyp's removal as a third option of the biopsy question; now
        # nothing is filed
        document = text_document(CLOSING_NOTE)
        finder = closing_reply(*closing_summary())
        read = answers.read_finder(finder, CLOSING_QUESTIONS)
        self.assertEqual((read.malformed, read.cited), (answers.MALFORMED_OPEN, {}))
        self.assertEqual(read.entries, closing_entries())  # its JSON is read and recorded, nothing of it filed
        self.assertEqual(answers.structural(CLOSING_QUESTIONS, read, document), [])
        # the checker agrees with q1, which the head accepted beside q2's three options
        self.assertEqual(judge(finder, questions=CLOSING_QUESTIONS, document=document), [])
        record = answers.result_record(finder=read, rows=[])
        self.assertEqual((record['skipped'], record['rows'], record['finder']['malformed']),
                         (answers.MALFORMED, 0, answers.MALFORMED_OPEN))
        cases = {
            # the answered variant: q2 was accepted with the plan sentence among its passages (the checker agreeing with
            # both proposals)
            'q2 answered, the summary cites the plan': (closing_reply(
                *closing_summary(REPEAT_PLAN, 'Overall, the plan reads: '), q2=answers.ANSWERED), two_checker()),
            # a final answer with no fence (the widest span reaching it) closed the section just the same
            'no fence around the final answer': (f.message([*closing_blocks(), *closing_summary(),
                                                            plain('\n' + json.dumps({'answers': closing_entries()}))]),
                                                 good_checker()),
            # no summary at all: the final answer itself still closed the open section
            'no summary': (closing_reply(), good_checker()),
        }
        for name, (finder, checker) in cases.items():
            with self.subTest(case=name):
                read = answers.read_finder(finder, CLOSING_QUESTIONS)
                self.assertEqual((read.malformed, read.cited), (answers.MALFORMED_OPEN, {}))
                self.assertIsNotNone(read.entries)
                self.assertEqual(judge(finder, checker, questions=CLOSING_QUESTIONS, document=document), [])
        # the control: the exact END before the summary closes q2's section, so the summary's passage counts for no one
        # and the biopsy question offers its own two passages only
        read = answers.read_finder(closing_reply(plain('\nEND\n'), *closing_summary()), CLOSING_QUESTIONS)
        self.assertEqual((read.malformed, read.cited[None]), ('', [at(FORCEPS, CLOSING_NOTE)]))
        rows = answers.structural(CLOSING_QUESTIONS, read, document)
        self.assertEqual(answers.options(rows[1]), [answers.chosen_rendering(passage(BIOPSIES_YES, CLOSING_NOTE)),
                                                    answers.chosen_rendering(passage(BIOPSIES_NO, CLOSING_NOTE))])

    def test_the_checkers_last_section_must_be_closed_too(self):
        proposals = proposed_by(two_finder(), questions=TWO)
        unclosed = f.message([plain('I read each passage alone, then the whole document.\n\nVERIFY q1\n'),
                              cited('The cecal biopsies are stated.', at(BIOPSY)), plain('\nVERIFY q2\n'),
                              cited('The snare removal is stated.', at(SNARE)), plain('\n\nIn short: '),
                              cited(TITLE, at(TITLE)), plain(f.fenced({'verdicts': [verdict(), verdict('q2')]}))])
        read = answers.read_checker(unclosed, proposals)
        self.assertEqual((read.malformed, read.cited, read.entries is not None), (answers.MALFORMED_OPEN, {}, True))
        self.assertEqual(judge(two_finder(), unclosed, questions=TWO), [])

    def test_a_fence_closes_the_last_section_as_end_does(self):
        # D-X-59's fence ends a section: what follows the fence counts for no one, and the reply is usable
        document = text_document(CLOSING_NOTE)
        for fence in ('```', '~~~', '```text'):
            with self.subTest(fence=fence):
                finder = closing_reply(plain(f'\n{fence}\n| finding | page |\n{fence[:3]}\n'), *closing_summary())
                read = answers.read_finder(finder, CLOSING_QUESTIONS)
                self.assertEqual((read.malformed, read.cited[None]), ('', [at(FORCEPS, CLOSING_NOTE)]))
                rows = answers.structural(CLOSING_QUESTIONS, read, document)
                self.assertEqual([quote['text'] for quote in rows[1]['quotes']], [BIOPSIES_YES, BIOPSIES_NO])

    def test_end_written_in_any_shape_never_closes_the_last_section(self):
        # NEEDS 25(a)'s harm in every shape END can take: a marker-like one refuses the reply by the line rule, and one
        # the line rule does not read (an inflection, a look-alike letter) leaves the last section open - refused too
        document = text_document(CLOSING_NOTE)
        for line in (*END_FORMS, 'ENDS', 'Ending', 'ЕND'):
            with self.subTest(line=line):
                finder = closing_reply(plain(f'\n{line}\n'), *closing_summary())
                read = answers.read_finder(finder, CLOSING_QUESTIONS)
                why = answers.MALFORMED_LINE if answers._marker_like(line) else answers.MALFORMED_OPEN
                self.assertEqual((read.malformed, read.cited), (why, {}))
                self.assertEqual(judge(finder, questions=CLOSING_QUESTIONS, document=document), [])

    def test_a_reply_with_no_final_answer_is_unreadable_whatever_its_last_section(self):
        # read only when a final answer starts: a reply with none is Unreadable (D-X-61) - its sections file nothing -
        # and an unreadable checker still leaves the finder's rows, none accepted, with its own reason
        finder = f.message([*closing_blocks(), *closing_summary()])
        read = answers.read_finder(finder, CLOSING_QUESTIONS)
        self.assertEqual((read.entries, read.malformed), (None, ''))
        self.assertEqual(answers.structural(CLOSING_QUESTIONS, read, text_document(CLOSING_NOTE)), [])
        checker = f.message([plain('I read each passage alone.\n\nVERIFY q1\n'), cited('Stated.', at(BIOPSY))])
        read = answers.read_checker(checker, proposed_by())
        self.assertEqual((read.entries, read.malformed), (None, ''))
        [row] = judge(good_finder(), checker)
        self.assertEqual((row['accepted'], row['reason']), (False, answers.CHECKER_UNREADABLE))

    def test_a_label_no_line_rule_sees_leaves_its_question_no_section_and_the_reply_files_nothing(self):
        # refutation round 2 (A-r2-clinical-2): a label with no section word is prose, so its passage would fall to the
        # question before it; the question it was meant for then opens no section, and the order rule refuses the reply
        # (repair round 3: inside q1's section such a label names q2, which refuses the reply first - MALFORMED_NAMES -;
        # after q1's section is closed, outside every section, it is the order rule that refuses it)
        for line in LABELS:
            with self.subTest(line=line):
                self.assertFalse(answers._marker_like(line))
                finder = finder_reply(('ANSWER q1', plain('Yes, as the analysis above shows.')),
                                      (line, cited(SNARE, at(SNARE))), entries=TWO_ENTRIES)
                self.assert_files_nothing(finder, answers.MALFORMED_NAMES)
                # a JSON entry of not_documented for q2 changes nothing (the refuted narrower backstop missed it)
                finder = finder_reply(('ANSWER q1', plain('Yes, as the analysis above shows.')),
                                      (line, cited(SNARE, at(SNARE))),
                                      entries=[entry(), entry('q2', outcome='not_documented', answer='')])
                self.assert_files_nothing(finder, answers.MALFORMED_NAMES)
                finder = reply(plain('Read.\n\nANSWER q1\nYes, as the analysis above shows.\nEND\n'),
                               plain(f'{line}\n'), cited(SNARE, at(SNARE)), plain('\nEND\n'),
                               result={'answers': TWO_ENTRIES})
                self.assert_files_nothing(finder, answers.MALFORMED_ORDER)

    def test_an_extra_label_beside_its_questions_exact_marker_files_nothing(self):
        # the check of round 2 (its LOW): each shape it names, written for q2 inside q1's section beside q2's exact
        # marker - before its passage (q1 would keep it), and in the conflict placement (q1 would offer it)
        for group, lines in FOLDED_LABELS.items():
            for line in lines:
                with self.subTest(group=group, line=line):
                    self.assertTrue(answers._marker_like(line))
                    self.assert_files_nothing(planted(line), answers.MALFORMED_LINE)
                    self.assert_offers_nothing(conflict_planted(line), answers.MALFORMED_LINE)
        for group, lines in NAMING_LABELS.items():
            for line in lines:
                with self.subTest(group=group, line=line):
                    self.assertFalse(answers._marker_like(line))
                    self.assert_files_nothing(planted(line), answers.MALFORMED_NAMES)
                    self.assert_offers_nothing(conflict_planted(line), answers.MALFORMED_NAMES)
        # the control: a line of prose there gives q1 the polyp's passage as a third option - the harm refused above
        rows = answers.structural(TWO, answers.read_finder(conflict_planted('The report also says:'), TWO),
                                  text_document())
        self.assertIn(answers.chosen_rendering(passage(SNARE)), answers.options(rows[0]))

    def test_every_line_boundary_ends_a_line(self):
        for brk in LINE_BREAKS:
            with self.subTest(line_break=repr(brk)):
                # beside q2's exact marker, the marker written after the boundary repeats it
                self.assert_files_nothing(planted(f'Yes.{brk}ANSWER q2'), answers.MALFORMED_REPEATED)
                self.assert_offers_nothing(conflict_planted(f'Yes.{brk}ANSWER q2'), answers.MALFORMED_REPEATED)
                # as q2's only marker, it opens q2's section as a line feed would, and END after one closes q1's
                finder = reply(plain(f'Read.\n\nANSWER q1\nYes.{brk}ANSWER q2\n'), cited(SNARE, at(SNARE)),
                               plain('\nEND\n'), result={'answers': TWO_ENTRIES})
                read = answers.read_finder(finder, TWO)
                self.assertEqual((read.malformed, read.cited), ('', {'q2': [at(SNARE)]}))
                read = answers.read_finder(planted(f'Yes.{brk}END'), TWO)
                self.assertEqual((read.malformed, read.cited['q1'], read.cited[None]), ('', [at(BIOPSY)], [at(TITLE)]))

    def test_each_normalization_of_the_reading_is_read_past(self):
        # no id in these: only the line rule can refuse them, so a mutant of any one normalization fails its own case
        for name, line in NORMALIZED.items():
            with self.subTest(normalization=name, line=line):
                self.assertTrue(answers._marker_like(line))
                self.assert_files_nothing(planted(line), answers.MALFORMED_LINE)

    def test_a_line_inside_a_section_naming_another_question_refuses_the_reply(self):
        # the recorded cost (fails closed): a cross-reference by id inside a section, of the finder or the checker
        for line in ('As in q2, the report says so.', 'See Q2 for the polyp.', 'Unlike q-2, this one is stated.',
                     '(cf. q2)'):
            with self.subTest(line=line):
                self.assert_files_nothing(finder_reply(('ANSWER q1', plain(f'{line}\n'), cited(BIOPSY, at(BIOPSY))),
                                                       ('ANSWER q2', cited(SNARE, at(SNARE))), entries=TWO_ENTRIES),
                                          answers.MALFORMED_NAMES)
                checker = two_checker(('VERIFY q1', cited('The cecal biopsies are stated.', at(BIOPSY)),
                                       plain(f'\n{line}\n')),
                                      ('VERIFY q2', cited('The snare removal is stated.', at(SNARE))))
                self.assertEqual(answers.read_checker(checker, proposed_by(two_finder(), questions=TWO)).malformed,
                                 answers.MALFORMED_NAMES)
                self.assertEqual(judge(two_finder(), checker, questions=TWO), [])
        # what stays prose: the section's own question, a question the reply was not given, a code that begins with Q,
        # a dose, and the practice's own "Q:"
        for line in ('q1 is about the biopsies.', 'Q1: the biopsies.', 'q7 is not one of these questions.',
                     'Q43.1 is not documented.', 'Q5103 was not given.', 'Given q4h.', 'Q: Were biopsies taken?'):
            with self.subTest(line=line):
                finder = finder_reply(('ANSWER q1', plain(f'{line}\n'), cited(BIOPSY, at(BIOPSY))),
                                      ('ANSWER q2', cited(SNARE, at(SNARE))), entries=TWO_ENTRIES)
                self.assertEqual(answers.read_finder(finder, TWO).malformed, '')
                self.assertEqual([row['accepted'] for row in judge(finder, two_checker(), questions=TWO)], [True, True])
        # a code whose number is a question's: a point and a digit after it make it a code, never an id
        coded = [dict(TWO[0], id='q42'), dict(TWO[1], id='q43')]
        finder = finder_reply(('ANSWER q42', plain('Q43.1 is not documented.\n'), cited(BIOPSY, at(BIOPSY))),
                              ('ANSWER q43', cited(SNARE, at(SNARE))),
                              entries=[entry('q42'), entry('q43', answer=POLYP)])
        self.assertEqual(answers.read_finder(finder, coded).malformed, '')

    def test_the_recorded_limit_a_label_no_rule_reads(self):
        # V0's recorded limit (module docstring), pinned so that a change to it is deliberate: a label that is not
        # marker-like and names its question without its id, and END in a shape no reading folds, between two sections
        for line in UNREAD_LABELS:
            with self.subTest(line=line):
                self.assertFalse(answers._marker_like(line))
                read = answers.read_finder(planted(line), TWO)
                self.assertEqual((read.malformed, read.cited['q1']), ('', [at(BIOPSY), at(TITLE)]))
                # a conflict offers the passage after it; only the member can refuse it (the checker is never asked)
                rows = answers.structural(TWO, answers.read_finder(conflict_planted(line), TWO), text_document())
                self.assertIn(answers.chosen_rendering(passage(SNARE)), answers.options(rows[0]))

    def test_a_shifted_numbering_or_a_question_left_out_files_nothing(self):
        # askable q2 and q3 (q1 was answered by the practice): a finder numbering its sections from q1 names an id it
        # was not given; a reply leaving out q3's section, or adding a section for an id not given, is not the
        # questions given in their order - each is refused whole, before any label could give a question another's
        # passage
        askable = [TWO[1], {'id': 'q3', 'text': 'Was the cecum reached?', 'lines': ['L1'], 'codes': ['45385'],
                            'source': 'checker'}]
        entries = [entry('q2', answer=POLYP), entry('q3', answer='The cecum was reached.')]
        cases = {
            'numbered from q1': finder_reply(('ANSWER q1', cited(SNARE, at(SNARE))),
                                             ('ANSWER q2', cited(BIOPSY, at(BIOPSY))), entries=entries),
            'a question left out': finder_reply(('ANSWER q2', cited(SNARE, at(SNARE))), entries=entries),
            'an id not given added': finder_reply(('ANSWER q2', cited(SNARE, at(SNARE))),
                                                  ('ANSWER q3', plain('Reached.')), ('ANSWER q4', plain('Extra.')),
                                                  entries=entries),
            'no section at all': reply(plain('I read every page.\n'), cited(SNARE, at(SNARE)),
                                       result={'answers': entries}),
        }
        for name, finder in cases.items():
            with self.subTest(case=name):
                self.assert_files_nothing(finder, answers.MALFORMED_ORDER, questions=askable)

    def test_prose_whose_first_word_is_no_section_word_reads_as_prose(self):
        # no false refusal where nothing is malformed: headings, rules, other words that begin like a section word
        # ("Dxs" and "DXA" too), and END closing every section all leave the reply usable and q1 accepted (lane C's DX
        # words are section words since repair round 3: test_a_dx_line_is_marker_like_and_the_reply_files_nothing)
        prose = ('### Findings', '**Findings**', '---', '# Pathology', '__Impression__', 'Endoscopy was performed.',
                 'Endoscopic findings:', 'Answers follow in order.', 'Answering this needs the pathology.',
                 'Verified against page 1.', 'Ending the analysis here.', 'Endpoints are not described.',
                 'q1 is about the biopsies.', 'DXA scan results are not in this document.', 'Dxs are listed below.',
                 'Verification needs page 2.', 'e.g. the report says so', 'Mild: end of the colon')
        for line in prose:
            for where in ('inside', 'preface'):
                with self.subTest(line=line, where=where):
                    self.assertFalse(answers._marker_like(line))
                    if where == 'inside':
                        finder = finder_reply(('ANSWER q1', plain(f'{line}\n'), cited(BIOPSY, at(BIOPSY))))
                    else:
                        finder = reply(plain(f'Read.\n{line}\n\nANSWER q1\n'), cited(BIOPSY, at(BIOPSY)),
                                       plain('\nEND\n'), result={'answers': [entry()]})
                    self.assertEqual(answers.read_finder(finder, QUESTIONS).malformed, '')  # read exactly: a row
                    [row] = judge(finder)
                    self.assertEqual((row['accepted'], row['quotes']), (True, [passage(BIOPSY)]))
        # END may close every section: it opens none
        finder = reply(plain('Read.\n\nANSWER q1\n'), cited(BIOPSY, at(BIOPSY)), plain('\nEND\n\nANSWER q2\n'),
                       cited(SNARE, at(SNARE)), plain('\nEND\n'), result={'answers': TWO_ENTRIES})
        self.assertEqual([row['accepted'] for row in judge(finder, two_checker(), questions=TWO)], [True, True])

    def test_a_dx_line_is_marker_like_and_the_reply_files_nothing(self):
        # D-X-83 names DX, DXREVIEW and DXMISSED for both readers (the check of round 2: NEEDS 29(a) read them as prose
        # here); they open no section of these replies, so a line they lead is never exact and refuses the reply
        dx_lines = ('DX D1 polyp of the rectum', 'Dx: tubular adenoma', 'DXREVIEW D1', 'DXMISSED', '**DX D1**',
                    'DXD1', 'DXMISSEDE1', '- DX D1 K63.5', 'dxreview D2 K63.5', 'DX', '1. DXMISSED E1 K57.30')
        document = text_document(CLOSING_NOTE)
        for line in dx_lines:
            with self.subTest(line=line):
                self.assertTrue(answers._marker_like(line))
                self.assert_files_nothing(planted(line), answers.MALFORMED_LINE)
                # the check's input: the line inside the biopsy question's section, then the rectal polyp's passage, the
                # question conflicting - the head offered that passage as a third option
                finder = closing_reply(plain(f'\n{line}\n'), closing_cited(FORCEPS), plain('\nEND\n'))
                read = answers.read_finder(finder, CLOSING_QUESTIONS)
                self.assertEqual((read.malformed, read.cited), (answers.MALFORMED_LINE, {}))
                self.assertEqual(answers.structural(CLOSING_QUESTIONS, read, document), [])
                # the checker's reply, under the same rule
                checker = checker_reply(('VERIFY q1', cited('Stated.', at(BIOPSY)), plain(f'\n{line}\n')))
                self.assertEqual(answers.read_checker(checker, proposed_by()).malformed, answers.MALFORMED_LINE)
                self.assertEqual(judge(good_finder(), checker), [])
        # the control: without the DX line the biopsy question offers its own two passages and the polyp's is no one's
        read = answers.read_finder(closing_reply(plain('\nEND\n'), closing_cited(FORCEPS)), CLOSING_QUESTIONS)
        rows = answers.structural(CLOSING_QUESTIONS, read, document)
        self.assertEqual(len(answers.options(rows[1])), 2)

    def test_the_cost_is_a_false_refusal_never_a_false_acceptance(self):
        # recorded on purpose (D-X-83 fails closed): a section word opening a line of plain prose refuses the whole
        # reply - the doctor answers, as with no reply - and so does a question left without its section
        for line in ('Answer: yes, two biopsies were taken.', 'End of the analysis.', 'Verify the date of service.',
                     'End-stage renal disease is not mentioned.', '12 end-to-end checks were described.'):
            with self.subTest(line=line):
                finder = finder_reply(('ANSWER q1', plain(f'{line}\n'), cited(BIOPSY, at(BIOPSY))))
                self.assert_files_nothing(finder, answers.MALFORMED_LINE, questions=QUESTIONS)
        self.assert_files_nothing(finder_reply(('ANSWER q1', cited(BIOPSY, at(BIOPSY))), entries=TWO_ENTRIES),
                                  answers.MALFORMED_ORDER)

    def test_a_heading_a_rule_or_bold_text_inside_a_section_ends_nothing(self):
        for inside in ('### Findings', '**Findings**', '---', '# Pathology', '__Impression__'):
            with self.subTest(line=inside):
                [row] = judge(finder_reply(('ANSWER q1', plain(f'{inside}\n'), cited(BIOPSY, at(BIOPSY)))))
                self.assertEqual((row['accepted'], row['quotes']), (True, [passage(BIOPSY)]))

    def test_end_and_a_fence_end_a_section(self):
        for terminator in ('END', '  END  ', '```', '~~~', '```text'):
            with self.subTest(terminator=terminator):
                finder = reply(plain(f'Read.\n\nANSWER q1\nThe report states it.\n{terminator}\n'),
                               cited(BIOPSY, at(BIOPSY)), plain('\n'), result={'answers': [entry()]})
                [row] = judge(finder)
                self.assertEqual((row['accepted'], row['reason']), (False, answers.NO_CITATION))

    def test_nothing_after_the_final_answer_is_read_as_a_section(self):
        # a marker after the final answer is not read: it neither repeats q1's nor opens one ...
        finder = f.message([plain('Read.\n\nANSWER q1\nThe report states it.\nEND\n'),
                            plain(f.fenced({'answers': [entry()]})), plain('\nANSWER q1\n'), cited(BIOPSY, at(BIOPSY))])
        read = answers.read_finder(finder, QUESTIONS)
        self.assertEqual((read.entries, read.malformed), ([entry()], ''))  # the final answer is read
        [row] = judge(finder)
        self.assertEqual((row['accepted'], row['reason']), (False, answers.NO_CITATION))
        # ... nor a line there that reads as a marker (a JSON field named "answer" is no marker line)
        finder = f.message([plain('Read.\n\nANSWER q1\n'), cited(BIOPSY, at(BIOPSY)), plain('\nEND\n'),
                            plain('```json\n' + json.dumps({'answers': [entry()]}, indent=1) + '\n```\n**END**\n')])
        self.assertEqual(answers.read_finder(finder, QUESTIONS).malformed, '')
        self.assertEqual([row['accepted'] for row in judge(finder)], [True])
        # with its only marker after the final answer, the question opens no section: refused whole
        finder = f.message([plain('Read.\n'), plain(f.fenced({'answers': [entry()]})), plain('\nANSWER q1\n'),
                            cited(BIOPSY, at(BIOPSY))])
        self.assert_files_nothing(finder, answers.MALFORMED_ORDER, questions=QUESTIONS)

    def test_the_checkers_sections_are_its_verify_markers_read_exactly(self):
        self.assertEqual(answers.read_checker(good_checker(), proposed_by()).cited, {'q1': [at(BIOPSY)]})
        # D-X-83 holds for the checker's reply too: a malformed one makes the search write no row at all - not even the
        # finder's, whose sections were exact - and the record says MALFORMED
        cases = {
            'the finder\'s marker': (checker_reply(('ANSWER q1', cited('Stated.', at(BIOPSY)))),
                                     answers.MALFORMED_LINE),
            **{f'planted: {name}': (checker_reply(('VERIFY q1', cited('Stated.', at(BIOPSY)), plain(f'\n{line}\n'))),
                                    answers.MALFORMED_LINE)
               for name, line in {'emphasis': '**VERIFY q1**', 'bullet': '- VERIFY q1', 'number': '1. VERIFY q1',
                                  'letter': 'b) VERIFY q1', 'case': 'Verify q1', 'missing q': 'VERIFY 1'}.items()},
            'repeated': (checker_reply(('VERIFY q1', cited('Stated.', at(BIOPSY))), ('VERIFY q1', plain('Again.'))),
                         answers.MALFORMED_REPEATED),
            'no section': (reply(plain('I agree.\n'), result={'verdicts': [verdict()]}), answers.MALFORMED_ORDER),
        }
        for name, (checker, why) in cases.items():
            with self.subTest(case=name):
                read = answers.read_checker(checker, proposed_by())
                self.assertEqual((read.malformed, read.cited, read.entries is not None), (why, {}, True))
                rows = answers.structural(QUESTIONS, answers.read_finder(good_finder(), QUESTIONS), text_document())
                self.assertEqual(answers.judged(rows, read), [])
                self.assertEqual(judge(good_finder(), checker), [])
                record = answers.result_record(finder=answers.read_finder(good_finder(), QUESTIONS), checker=read,
                                               rows=judge(good_finder()))
                self.assertEqual((record['skipped'], record['rows'], record['checker']['malformed']),
                                 (answers.MALFORMED, 0, why))
        # out of order and a proposal left out, over two proposals
        for name, sections in (('out of order', (('VERIFY q2', plain('Snare.')), ('VERIFY q1', plain('Biopsies.')))),
                               ('a proposal left out', (('VERIFY q1', plain('Biopsies.')),))):
            with self.subTest(case=name):
                proposals = proposed_by(two_finder(), questions=TWO)
                self.assertEqual([row['question_key'] for row in proposals], ['q1', 'q2'])
                read = answers.read_checker(two_checker(*sections), proposals)
                self.assertEqual(read.malformed, answers.MALFORMED_ORDER)
                self.assertEqual(judge(two_finder(), two_checker(*sections), questions=TWO), [])


# --- strict reading (D-X-61) ----------------------------------------------------------------------------------------------

def raw(text):
    """A reply whose final block holds ``text`` as written."""
    return f.message([plain('Read.\n\nANSWER q1\n'), cited(BIOPSY, at(BIOPSY)), plain(f'\nEND\n\n```json\n{text}\n```\n')])


class StrictReadingTests(SimpleTestCase):
    def test_an_unreadable_finder_writes_no_row(self):
        shapes = {
            'no final JSON': f.message([plain('ANSWER q1\nTwo biopsies were taken.\nEND\n')]),
            'a final answer that is no object': raw('[1, 2]'),
            'no list of answers': raw('{"verdicts": []}'),
            'answers that are no list': raw('{"answers": {"question_id": "q1"}}'),
            'an entry that is no object': raw('{"answers": ["q1"]}'),
            'an entry naming no question': raw('{"answers": [{"outcome": "answered"}]}'),
            'an id that is a number': raw(json.dumps({'answers': [{**entry(), 'question_id': 1}]})),
            'an answer that is no text': raw(json.dumps({'answers': [{**entry(), 'answer': [ANSWER]}]})),
            'an outcome that is no text': raw(json.dumps({'answers': [{**entry(), 'outcome': True}]})),
            'a value that is a number': raw(json.dumps({'answers': [{**entry(), 'value': 2}]})),
            'a read that is an object': raw(json.dumps({'answers': [{**entry(), 'read': {}}]})),
            'a repeated key': raw('{"answers": [], "answers": []}'),
            'not a number': raw('{"answers": [], "n": NaN}'),
        }
        for name, finder in shapes.items():
            with self.subTest(shape=name):
                read = answers.read_finder(finder, QUESTIONS)
                self.assertIsNone(read.entries)
                self.assertTrue(read.problem)
                self.assertEqual(answers.found_rows(QUESTIONS, read, None, document=text_document()), [])
                self.assertEqual(judge(finder), [])  # no proposal, so the checker is never asked
                self.assertEqual(answers.result_record(finder=read, rows=[])['rows'], 0)

    def test_null_or_absent_text_fields_read_as_empty(self):
        finder = good_finder(entries=[{'question_id': 'q1', 'outcome': 'answered', 'answer': ANSWER, 'value': None}])
        self.assertEqual(answers.read_finder(finder, QUESTIONS).entries,
                         [{'question_id': 'q1', 'outcome': 'answered', 'answer': ANSWER, 'value': '', 'read': ''}])
        [row] = judge(finder)
        self.assertEqual((row['accepted'], row['value']), (True, ''))

    def test_a_reply_with_no_fence_is_read_as_the_coders_reader_reads_it(self):
        spanned = f.message([plain('Read.\n\nANSWER q1\n'), cited(BIOPSY, at(BIOPSY)),
                             plain('\nEND\n' + json.dumps({'answers': [entry()]}))])
        self.assertEqual(answers.read_finder(spanned, QUESTIONS).entries, [entry()])
        self.assertEqual(fable_result.final_answer(''.join(block['text'] for block in spanned['content']))[0],
                         {'answers': [entry()]})  # the coder's own reader reads the same
        [row] = judge(spanned)
        self.assertEqual(row['accepted'], True)

    def test_the_checkers_reply_is_read_strictly(self):
        shapes = {
            'no list of verdicts': {'answers': []},
            'verdicts that are no list': {'verdicts': verdict()},
            'an entry naming no question': {'verdicts': [{'verdict': 'agree', 'alone': True}]},
            'a verdict that is no text': {'verdicts': [{**verdict(), 'verdict': True}]},
            'a reason that is a number': {'verdicts': [{**verdict(), 'reason': 3}]},
        }
        for name, result in shapes.items():
            with self.subTest(shape=name):
                checker = sections_reply([('VERIFY q1', cited('Stated.', at(BIOPSY)))], result, 'Read.\n')
                self.assertIsNone(answers.read_checker(checker, proposed_by()).entries)
                [row] = judge(good_finder(), checker)  # the finder's row is still written
                self.assertEqual((row['accepted'], row['reason']), (False, answers.CHECKER_UNREADABLE))

    def test_an_over_long_answer_or_value_is_stored_empty_never_truncated_and_not_used(self):
        for field, limit in (('answer', answers.ANSWER_CHARS), ('value', answers.VALUE_CHARS)):
            fits = 'x' * (limit - 1) + '.'
            over = fits + 'y'
            with self.subTest(field=field):
                [row] = judge(good_finder(entries=[entry(**{field: fits})]))
                self.assertEqual((row[field], row['accepted']), (fits, True))  # at the edge: kept and used
                finder = good_finder(entries=[entry(**{field: over})])
                [row] = judge(finder)
                self.assertEqual((row[field], row['accepted'], row['reason']), ('', False, answers.TOO_LONG))
                rows = answers.structural(QUESTIONS, answers.read_finder(finder, QUESTIONS), text_document())
                self.assertEqual(answers.proposals(rows), [])  # never put to the checker


# --- the questions, the requests and the record ----------------------------------------------------------------------------

class AskableTests(SimpleTestCase):
    def test_the_search_is_asked_only_questions_nobody_has_answered(self):
        questions = [
            {'id': 'q1', 'text': QUESTION, 'lines': ['L2'], 'codes': ['45380'], 'source': 'reader'},
            {'id': 'q2', 'text': fable_result.UNASKED_QUESTION.format(code='45385'), 'lines': ['L1'],
             'codes': ['45385'], 'source': 'studio'},
            {'id': 'q3', 'text': 'Which insurance applies?', 'lines': [], 'codes': [], 'source': 'checker'},
            {'id': 'q4', 'text': 'How many polyps were removed?', 'lines': ['L1'], 'codes': ['45385'],
             'source': 'reader'},
            {'id': 'q5', 'text': '  ﻿ ', 'lines': [], 'codes': [], 'source': 'reader'},
            {'id': 'Q6', 'text': 'An id a marker cannot name?', 'lines': [], 'codes': [], 'source': 'reader'},
            {'id': 'q7', 'text': 'One of two questions sharing an id?', 'lines': [], 'codes': [], 'source': 'reader'},
            {'id': 'q7', 'text': 'The other of the two?', 'lines': [], 'codes': [], 'source': 'reader'},
            {'id': 'q8', 'text': 'Was the cecum reached?', 'lines': ['L1'], 'codes': ['45385'], 'source': 'checker'},
            {'id': 'q' + '1' * 16, 'text': 'An id longer than its column?', 'lines': [], 'codes': [], 'source': 'reader'},
            'not a question',
        ]
        found = answers.askable(questions, answered=['  which   INSURANCE applies? '],
                                in_force=['how many polyps  were removed?'])
        self.assertEqual([question['id'] for question in found], ['q1', 'q8'])
        self.assertEqual(answers.askable(questions[:1]), questions[:1])  # the control: nothing answered, q1 asked


class RequestTests(SimpleTestCase):
    def test_the_finder_request_is_the_coders_builder_over_the_round_document(self):
        document = text_document()
        request = answers.finder_request(document=document, questions=QUESTIONS, rows=ROWS, context=CONTEXT,
                                         effort='high')
        built = fable_client.build_request(system=answers.FINDER_SYSTEM, document=document,
                                           instruction=answers.finder_instruction(QUESTIONS, ROWS, CONTEXT),
                                           effort='high')
        self.assertEqual((request.stored, request.sha256, request.attempts), (built.stored, built.sha256, built.attempts))
        self.assertEqual(request.stored['system'], answers.FINDER_SYSTEM)
        self.assertEqual(request.stored['messages'][0]['content'][0], document.stored_block)
        self.assertEqual((request.stored['max_tokens'], request.stored['fallbacks'], request.stored['output_config']),
                         (fable_client.MAX_TOKENS, fable_client.FALLBACKS, {'effort': 'high'}))
        instruction = request.stored['messages'][0]['content'][1]['text']
        self.assertEqual(instruction_json(instruction), [{
            'id': 'q1', 'question': QUESTION,
            'lines': [{'line': 'L2', 'code': '45380', 'status': 'needs_answer', 'reason': 'Documented.',
                       'second_check_reason': 'Agreed.'}]}])
        self.assertTrue(instruction.endswith(f'\n\n{prompts.practice_context(CONTEXT)}\n\nFind whether the document '
                                             'answers each question.'))
        # the effort is the caller's (settings.ANSWER_EFFORT, D-F-21)
        self.assertEqual(answers.finder_request(document=document, questions=QUESTIONS, rows=ROWS, context=CONTEXT,
                                                effort='max').stored['output_config'], {'effort': 'max'})

    def test_the_checker_request_carries_the_located_passages(self):
        document = pdf_document()
        finder = finder_reply(('ANSWER q1', cited(BIOPSY, f.page_cite(BIOPSY, 3))))
        proposed = proposed_by(finder, document=document)
        request = answers.checker_request(document=document, proposed=proposed, questions=QUESTIONS, rows=ROWS,
                                          context=CONTEXT, effort='high')
        self.assertEqual(request.stored['system'], answers.ANSWER_CHECKER_SYSTEM)
        self.assertEqual(request.stored['messages'][0]['content'][0], document.stored_block)
        instruction = request.stored['messages'][0]['content'][1]['text']
        self.assertEqual(instruction_json(instruction)[0]['passages'], [{'passage': BIOPSY, 'page': 3}])
        self.assertEqual(request.sha256, fable_client.build_request(
            system=answers.ANSWER_CHECKER_SYSTEM, document=document,
            instruction=answers.checker_instruction(proposed, QUESTIONS, ROWS, CONTEXT), effort='high').sha256)

    def test_the_instructions_say_the_rules(self):
        for name, system, mark in (('finder', answers.FINDER_SYSTEM, 'ANSWER q<n>'),
                                   ('checker', answers.ANSWER_CHECKER_SYSTEM, 'VERIFY q<n>')):
            with self.subTest(system=name):
                self.assertIn(prompts._OFFICE, system)  # the office rule
                self.assertIn(f'a line that holds exactly `{mark}`', system)
                self.assertIn('a line that holds exactly `END`', system)
                self.assertIn('write no heading inside a section', system)  # D-X-59
                self.assertIn('Do not mention payment, coverage or denial.', system)  # D6
                # IV.H's own words for uncertain wording, stated as a class (D-X-56)
                for words in ('probable', 'suspected', 'questionable', 'rule out', 'compatible with', 'consistent with',
                              'working diagnosis', 'or any similar wording'):
                    self.assertIn(words, system)
                for words in ('possible', 'likely', 'suspicious for', 'cannot exclude'):  # the exposed slot phrases
                    self.assertNotIn(words, system.lower())
                # no ICD-10-CM code as an example (2.1), Z86.010 above all
                self.assertIsNone(re.search(r'\b[A-Z][0-9][0-9A-Z](?:\.[0-9A-Z]{1,4})?\b', system))
                self.assertNotIn('Z86', system)
        for rule in ('treating provider', 'pathologist or radiologist', 'Never add specificity',
                     'cite each, and do not choose', 'Never guess', 'Never answer a question the practice already '
                     'answered', 'proves nothing in either direction'):
            self.assertIn(rule, answers.FINDER_SYSTEM)  # D-F-39
        for rule in ('read each passage alone', 'a passage that answers a neighbouring question does not answer this '
                     'one', 'Agreeing with a wrong answer is the worst outcome', '"alone" is true only when'):
            self.assertIn(rule, answers.ANSWER_CHECKER_SYSTEM)


class RecordTests(SimpleTestCase):
    def test_the_round_record_holds_both_replies_and_each_reason(self):
        finder = answers.read_finder(good_finder(), QUESTIONS)
        checker = answers.read_checker(good_checker(), proposed_by())
        rows = answers.found_rows(QUESTIONS, finder, checker, document=text_document())
        record = answers.result_record(finder=finder, checker=checker, rows=rows)
        self.assertEqual(record, {'skipped': '', 'finder': {'problem': '', 'malformed': '', 'answers': [entry()]},
                                  'checker': {'problem': '', 'malformed': '', 'verdicts': [verdict()]},
                                  'reasons': {'q1': answers.ACCEPTED}, 'rows': 1})
        self.assertEqual(json.loads(json.dumps(record)), record)  # storable as JSON as it is
        self.assertEqual(answers.result_record(skipped='hold'),
                         {'skipped': 'hold', 'finder': None, 'checker': None, 'reasons': {}, 'rows': 0})

    def test_a_malformed_reply_is_recorded_as_one_with_no_row(self):
        # D-X-83: the record says MALFORMED (the step's answers.searched reason takes the same word) and 0 rows, and
        # says which reply and why - fixed words, never the reply's text; rows handed in for it are never counted
        finder = answers.read_finder(finder_reply(('**ANSWER q1**', cited(BIOPSY, at(BIOPSY)))), QUESTIONS)
        self.assertEqual(answers.result_record(finder=finder, rows=judge(good_finder())),
                         {'skipped': answers.MALFORMED,
                          'finder': {'problem': '', 'malformed': answers.MALFORMED_LINE, 'answers': [entry()]},
                          'checker': None, 'reasons': {}, 'rows': 0})
        good = answers.read_finder(good_finder(), QUESTIONS)
        checker = answers.read_checker(checker_reply(('VERIFY q1', plain('Agreed.')), ('VERIFY q1', plain('Again.'))),
                                       proposed_by())
        record = answers.result_record(finder=good, checker=checker,
                                       rows=answers.found_rows(QUESTIONS, good, checker, document=text_document()))
        self.assertEqual((record['skipped'], record['rows'], record['finder']['malformed'],
                          record['checker']['malformed']), (answers.MALFORMED, 0, '', answers.MALFORMED_REPEATED))
        # a skip the step names itself is kept
        self.assertEqual(answers.result_record(finder=finder, skipped='busy')['skipped'], 'busy')
        for why in (answers.MALFORMED_LINE, answers.MALFORMED_REPEATED, answers.MALFORMED_ORDER):
            self.assertNotIn(BIOPSY, why)

    def test_every_reason_is_a_distinct_word_and_the_limits_are_a_members_answer(self):
        self.assertEqual(len(set(answers.REASONS)), len(answers.REASONS))
        self.assertNotIn(answers.PROPOSED, answers.REASONS)
        self.assertEqual(answers.CODING_ANSWER_CHARS, models.CodingAnswer.MAX_CHARS)


# --- the renderings (D-X-66) -----------------------------------------------------------------------------------------------

class RenderingTests(SimpleTestCase):
    def test_a_passage_with_no_page_renders_without_one(self):
        text, paged = {'text': 'Two biopsies.', 'page': None, 'start': 3, 'end': 16}, {'text': 'Two biopsies.', 'page': 2,
                                                                                      'start': None, 'end': None}
        self.assertEqual(answers.chosen_rendering(text), 'The document says: «Two biopsies.»')
        self.assertEqual(answers.chosen_rendering(paged), 'The document says: «Two biopsies.» (page 2)')
        self.assertEqual(answers.passage_rendering(text), 'Passage, the document\'s own words: "Two biopsies."')
        self.assertEqual(answers.passage_rendering(paged), 'Passage (page 2), the document\'s own words: "Two biopsies."')

    def test_a_conflict_is_offered_as_options_only_when_every_passage_fits(self):
        def quote(n, page=1):
            return {'text': 'x' * n, 'page': page, 'start': None, 'end': None}
        edge = answers.CODING_ANSWER_CHARS - len(answers.chosen_rendering(quote(0)))
        self.assertEqual(len(answers.chosen_rendering(quote(edge))), answers.CODING_ANSWER_CHARS)
        both = {'outcome': answers.CONFLICTING, 'quotes': [quote(10), quote(edge)]}
        self.assertEqual(answers.options(both), [answers.chosen_rendering(quote(10)),
                                                 answers.chosen_rendering(quote(edge))])
        for name, row in (('one passage cannot be chosen', {**both, 'quotes': [quote(10), quote(edge + 1)]}),
                          # all or none (D-X-66): two that fit are not offered beside a third that cannot be chosen
                          ('one of three cannot be chosen',
                           {**both, 'quotes': [quote(10), quote(20), quote(edge + 1)]}),
                          ('one passage', {**both, 'quotes': [quote(10)]}),
                          ('the same passage twice', {**both, 'quotes': [quote(10), quote(10)]}),
                          ('no conflict', {**both, 'outcome': answers.ANSWERED}),
                          ('nothing located', {**both, 'quotes': []})):
            with self.subTest(case=name):
                self.assertEqual(answers.options(row), [])  # none is an option: every passage is help
        unpaged = {'outcome': answers.CONFLICTING, 'quotes': [passage(TITLE), passage(BIOPSY)]}
        self.assertEqual(answers.options(unpaged), [f'The document says: «{TITLE}»', f'The document says: «{BIOPSY}»'])

    def test_one_sentence_cited_at_two_places_is_one_passage_never_two_options(self):
        # refutation round 1 (A-r1-support-2): a pasted text's passage has no page (D-X-66), so a sentence its findings
        # and its impression both say renders twice alike; passages are told apart as the page tells them
        # (studio.customer.found_quotes: the words, white space folded, and the page), so one passage is never offered
        # as two options - D-F-33: with one passage it is help, never an option
        text = 'Findings: No polyps were seen.\nImpression: No polyps were seen.'
        said = 'No polyps were seen.'
        first, second = text.index(said), text.rindex(said)
        twice = [{'text': said, 'page': None, 'start': first, 'end': first + len(said)},
                 {'text': said, 'page': None, 'start': second, 'end': second + len(said)}]
        spaced = {'text': 'No polyps  were\nseen.', 'page': None, 'start': 0, 'end': 21}
        other = {'text': 'A 6 mm polyp was removed.', 'page': None, 'start': 70, 'end': 95}
        for name, quotes, expected in (
                ('the same sentence at two places', twice, []),
                ('the same words with other white space', [twice[0], spaced], []),
                ('the same sentence on two pages', [{**twice[0], 'page': 1, 'start': None, 'end': None},
                                                    {**twice[0], 'page': 2, 'start': None, 'end': None}],
                 [f'The document says: «{said}» (page 1)', f'The document says: «{said}» (page 2)']),
                ('a repeated sentence beside another passage', [twice[0], other, twice[1]],
                 [f'The document says: «{said}»', 'The document says: «A 6 mm polyp was removed.»'])):
            with self.subTest(case=name):
                self.assertEqual(answers.options({'outcome': answers.CONFLICTING, 'quotes': quotes}), expected)


# --- the storage (R3-13; migrations 0024 to 0028) ---------------------------------------------------------------------------

class StorageCase(TestCase):
    def setUp(self):
        self.ws = f.workspace()
        self.usr = f.member(self.ws)
        self.enc = f.encounter(self.ws, self.usr)
        self.rev = f.paste(self.enc, self.usr, NOTE)
        self.round = models.CodingRound.objects.create(encounter=self.enc, revision=self.rev, number=1,
                                                       trigger=models.CodingRound.UPLOAD, context={},
                                                       state=models.CodingRound.DONE)


class RoundColumnsTests(StorageCase):
    """0024: the search's record and the automatic round's origin on the round, nullable with no database default."""

    def test_a_round_written_as_release_2_writes_it_leaves_both_columns_empty(self):
        stored = models.CodingRound.objects.filter(pk=self.round.pk).values('answer_result', 'automatic_from').get()
        self.assertEqual(stored, {'answer_result': None, 'automatic_from': None})

    def test_an_automatic_round_names_its_origin_and_the_record_is_kept_as_written(self):
        record = answers.result_record(skipped='hold')
        automatic = models.CodingRound.objects.create(encounter=self.enc, revision=self.rev, number=2,
                                                      trigger=models.CodingRound.ANSWERS, context={},
                                                      automatic_from=self.round, answer_result=record)
        automatic.refresh_from_db()
        self.assertEqual((automatic.automatic_from_id, automatic.answer_result), (self.round.pk, record))
        self.assertEqual(automatic.trigger, models.CodingRound.ANSWERS)  # no new trigger value: no choices change


class FoundAnswerTests(StorageCase):
    """0025: one immutable row per askable question of a round; the columns hold what studio.fable.answers writes."""

    def found(self, **fields):
        values = {'question_key': 'q1', 'question': QUESTION, 'outcome': answers.ANSWERED, 'answer': ANSWER,
                  'value': 'yes', 'quotes': [passage(BIOPSY)], 'checker_citations': [], 'verdict': answers.AGREE,
                  'alone': True, 'accepted': True, 'reason': answers.ACCEPTED, **fields}
        return models.FoundAnswer.objects.create(round=self.round, **values)

    def test_the_rows_of_a_search_are_stored_as_found_rows_gives_them(self):
        questions = QUESTIONS + [{'id': 'q2', 'text': 'Was the cecum reached?', 'lines': ['L1'], 'codes': ['45385'],
                                  'source': 'checker'}]
        finder = finder_reply(('ANSWER q1', cited(BIOPSY, at(BIOPSY))), ('ANSWER q2', plain('Nothing settles it.')),
                              entries=[entry(), entry('q2', outcome=answers.NOT_DOCUMENTED, answer='')])
        rows = judge(finder, questions=questions)
        for row in rows:
            models.FoundAnswer.objects.create(round=self.round, **row)
        stored = list(models.FoundAnswer.objects.filter(round=self.round).order_by('question_key').values(*rows[0]))
        self.assertEqual(stored, rows)
        self.assertEqual([(row['accepted'], row['reason']) for row in stored],
                         [(True, answers.ACCEPTED), (False, answers.NOT_ANSWERED)])

    def test_a_found_answer_is_immutable(self):
        found = self.found()
        found.answer = 'Rewritten.'
        with self.assertRaises(ValidationError):
            found.save()
        with self.assertRaises(ValidationError):
            found.delete()
        with self.assertRaises(ValidationError):
            models.FoundAnswer.objects.all().update(answer='Rewritten.')
        with self.assertRaises(ValidationError):
            models.FoundAnswer.objects.all().delete()
        self.assertEqual(models.FoundAnswer.objects.get().answer, ANSWER)

    def test_one_row_per_question_of_a_round(self):
        self.found()
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.found(answer='A second reading of the same question.')  # a Resume that searched again (D-X-58)
        later = models.CodingRound.objects.create(encounter=self.enc, revision=self.rev, number=2,
                                                  trigger=models.CodingRound.ANSWERS, context={})
        models.FoundAnswer.objects.create(round=later, question_key='q1', question=QUESTION, reason=answers.MISSING)
        self.found(question_key='q2', question='Was the cecum reached?')
        self.assertEqual(models.FoundAnswer.objects.count(), 3)

    def test_a_row_records_why_and_only_an_accepted_one_says_accepted(self):
        for fields in ({'reason': ''}, {'accepted': True, 'reason': answers.NOT_AGREED},
                       {'accepted': False, 'reason': answers.ACCEPTED}):
            with self.subTest(fields=fields), self.assertRaises(ValidationError):
                self.found(**fields)
        self.found(accepted=False, reason=answers.NOT_AGREED)
        self.assertEqual(models.FoundAnswer.objects.count(), 1)

    def test_an_answer_longer_than_its_column_is_refused_by_the_model_too(self):
        with self.assertRaises(ValidationError):
            self.found(answer='x' * (models.FoundAnswer.ANSWER_CHARS + 1))
        self.assertFalse(models.FoundAnswer.objects.exists())

    def test_the_module_writes_within_the_columns(self):
        field = models.FoundAnswer._meta.get_field
        self.assertEqual((answers.ANSWER_CHARS, answers.VALUE_CHARS, answers.ACCEPTED),
                         (models.FoundAnswer.ANSWER_CHARS, field('value').max_length,
                          models.FoundAnswer.ACCEPTED_REASON))
        self.assertEqual((models.FoundAnswer.VALUE_CHARS, models.FoundAnswer.REASON_CHARS),
                         (field('value').max_length, field('reason').max_length))
        for column, words in (('outcome', answers.OUTCOMES), ('verdict', answers.VERDICTS),
                              ('reason', answers.REASONS)):
            with self.subTest(column=column):
                self.assertLessEqual(max(map(len, words)), field(column).max_length)
        self.assertEqual(answers.QUESTION_ID.pattern, r'q[1-9][0-9]{0,14}')  # 16 characters at most
        self.assertEqual(field('question_key').max_length, 16)


class FoundAnswerActionTests(StorageCase):
    """0026: the acts on a found answer, append-only, in the order they were recorded, each naming who made it - none
    for the automatic round's use (D-F-44)."""

    def setUp(self):
        super().setUp()
        self.found = models.FoundAnswer.objects.create(
            round=self.round, question_key='q1', question=QUESTION, outcome=answers.ANSWERED, answer=ANSWER,
            quotes=[passage(BIOPSY)], verdict=answers.AGREE, alone=True, accepted=True, reason=answers.ACCEPTED)
        self.operator = f.user('synthetic-operator')

    def test_the_acts_read_back_in_the_order_they_were_recorded(self):
        Action = models.FoundAnswerAction
        made = [Action.objects.create(found_answer=self.found, action=Action.USED_AUTO),
                Action.objects.create(found_answer=self.found, action=Action.REJECTED, actor=self.usr),
                Action.objects.create(found_answer=self.found, action=Action.CHANGED, actor=self.usr),
                Action.objects.create(found_answer=self.found, action=Action.WITHDRAWN, actor=self.operator)]
        self.assertEqual(list(self.found.actions.all()), made)
        self.assertEqual(self.found.actions.last().action, Action.WITHDRAWN)
        self.assertEqual(Action.USES, (Action.USED_AUTO, Action.USED))

    def test_an_automatic_use_names_no_actor_and_every_other_act_names_one(self):
        Action = models.FoundAnswerAction
        for action, actor in ((Action.USED_AUTO, self.usr), (Action.USED, None), (Action.REJECTED, None),
                              (Action.CHANGED, None), (Action.WITHDRAWN, None), ('approved', self.usr),
                              ('', self.usr), ('USED', self.usr)):
            with self.subTest(action=action, actor=actor), self.assertRaises(ValidationError):
                Action.objects.create(found_answer=self.found, action=action, actor=actor)
        self.assertFalse(Action.objects.exists())

    def test_an_act_is_immutable(self):
        Action = models.FoundAnswerAction
        act = Action.objects.create(found_answer=self.found, action=Action.USED, actor=self.usr)
        act.action = Action.REJECTED
        with self.assertRaises(ValidationError):
            act.save()
        with self.assertRaises(ValidationError):
            act.delete()
        with self.assertRaises(ValidationError):
            Action.objects.all().update(action=Action.REJECTED)
        with self.assertRaises(ValidationError):
            Action.objects.all().delete()
        self.assertEqual(Action.objects.get().action, Action.USED)


class AnswerFoundKeysTests(StorageCase):
    """0027: a member's answer names the found answer it replaces, or the one whose passage he chose; release 2's
    answers name neither."""

    def test_a_members_answer_names_the_found_answer_it_replaces_or_was_chosen_from(self):
        found = models.FoundAnswer.objects.create(
            round=self.round, question_key='q1', question=QUESTION, outcome=answers.CONFLICTING,
            quotes=[passage(TITLE), passage(BIOPSY)], reason=answers.NOT_ANSWERED)
        plain_answer = models.CodingAnswer.objects.create(encounter=self.enc, round=self.round, question=QUESTION,
                                                          answer='Yes, from the cecum.', answered_by=self.usr)
        changed = models.CodingAnswer.objects.create(encounter=self.enc, round=self.round, question=QUESTION,
                                                     answer='No biopsy was taken.', answered_by=self.usr,
                                                     replaces_found=found)
        [choice] = answers.options({'outcome': found.outcome, 'quotes': found.quotes})[1:]
        chosen = models.CodingAnswer.objects.create(encounter=self.enc, round=self.round, question=QUESTION,
                                                    answer=choice, answered_by=self.usr, chosen_from=found)
        stored = {row['pk']: (row['replaces_found'], row['chosen_from']) for row in
                  models.CodingAnswer.objects.values('pk', 'replaces_found', 'chosen_from')}
        self.assertEqual(stored, {plain_answer.pk: (None, None), changed.pk: (found.pk, None),
                                  chosen.pk: (None, found.pk)})
        self.assertEqual(chosen.answer, f'The document says: «{BIOPSY}»')


class AnswerHoldTests(TestCase):
    """0026: the operator's hold stands until its one release; both rows stay (the kill switch, D-F-36)."""

    def test_a_hold_stands_until_its_release_and_is_released_once(self):
        operator = f.user('synthetic-operator')
        hold = models.AnswerHold.objects.create(note='Synthetic: pause the document search.', set_by=operator,
                                                withdraw_since=date(2026, 11, 1))
        self.assertEqual(list(models.AnswerHold.objects.filter(release__isnull=True)), [hold])
        release = models.AnswerHoldRelease.objects.create(hold=hold, released_by=operator, note='Synthetic: resume.')
        self.assertFalse(models.AnswerHold.objects.filter(release__isnull=True).exists())
        with self.assertRaises(IntegrityError), transaction.atomic():
            models.AnswerHoldRelease.objects.create(hold=hold, released_by=operator, note='Synthetic: again.')
        for row in (hold, release):
            with self.subTest(row=type(row).__name__), self.assertRaises(ValidationError):
                row.delete()
        self.assertEqual((models.AnswerHold.objects.get().withdraw_since, models.AnswerHoldRelease.objects.count()),
                         (date(2026, 11, 1), 1))
        # a hold names no workspace and has no path to an encounter: nothing of a practice's points at it
        self.assertEqual(sorted(field.name for field in models.AnswerHold._meta.concrete_fields if field.is_relation),
                         ['set_by'])
