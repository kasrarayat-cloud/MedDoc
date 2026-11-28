"""Release 3, R3-10 (FEATURES-SPEC; rulings D-X-56, D-X-59, D-X-61 and D-X-66; D-F-38): the document search's own module,
studio.fable.answers - the finder's and the answer checker's requests, the strict reading of their replies and of their
ANSWER and VERIFY sections, V0 rule by rule with the agree rule, the rows and the round's record, and the fixed
renderings of a passage.

Each V0 rule has its own case beside a baseline that passes every rule, so a mutant of any one rule fails its own test
(the free table's F8). The LIMIT pins hold what V0 cannot see by design: a title, a passage stating another fact and a
passage answering a neighbouring question all pass the structure, and only the checker - its exact "agree" and its own
"alone" - can refuse them (D-F-38). The section grammar is D-X-59's: prose naming a line and a code ends nothing, a
marker in the wrong case is no section and ends the one it is in. Synthetic text only; nothing is sent, no database is
read.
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
    """The rows of one search: both replies read, then studio.fable.answers.found_rows. ``checker`` None: it was not
    asked."""
    document = document or text_document()
    checker = good_checker() if checker is DEFAULT else checker
    read = None if checker is None else answers.read_checker(checker)
    return answers.found_rows(questions, answers.read_finder(finder), read, document=document, held=held)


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
        # the finder answers q9, which is no askable question of the round: q1 is missing, q9's section is no one's
        finder = finder_reply(('ANSWER q9', cited(BIOPSY, at(BIOPSY))), entries=[entry('q9')])
        [row] = judge(finder)
        self.assertEqual((row['question_key'], row['accepted'], row['reason'], row['quotes']),
                         ('q1', False, answers.MISSING, []))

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
            with self.subTest(layout=name):
                rows = judge(finder, questions=two)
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
        rows = answers.structural(questions, answers.read_finder(finder), text_document())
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
                rows = answers.structural(questions, answers.read_finder(finder), text_document())
                self.assertEqual([row['reason'] for row in rows], [answers.PROPOSED])
                [used] = judge(finder, good_checker(), questions=questions)
                self.assertEqual((used['accepted'], used['reason']), (True, answers.ACCEPTED))
                for refusal, reason in ((verdict(verdict='disagree'), answers.NOT_AGREED),
                                        (verdict(alone=False), answers.NOT_ALONE)):
                    [row] = judge(finder, good_checker(entries=[refusal]), questions=questions)
                    self.assertEqual((row['accepted'], row['reason']), (False, reason))


# --- the sections (D-X-59) ----------------------------------------------------------------------------------------------

# A marker for q2 written as a model may write it (refutation round 1, A-r1-support-0): each is marker-like, so it ends
# the section it is in and opens none - the first seventeen fell to the question before them until that round; the last
# four were caught already and stay so.
MALFORMED_MARKERS = ('ANSWER: q2', 'ANSWER:q2', '**ANSWER:** q2', '**ANSWER**: q2', '### ANSWER: q2', 'ANSWER (q2)',
                     'ANSWER [q2]', 'ANSWER `q2`', 'ANSWER #q2', 'ANSWER - q2', 'ANSWER — q2', '• ANSWER q2',
                     '– ANSWER q2', '| ANSWER q2 |', 'ANSWER q 2', 'ANSWERq2', 'ANSWER_q2',
                     '1) ANSWER q2', 'ANSWER\tq2', 'ANSWER q2', 'ANSWER q2.')


class SectionGrammarTests(SimpleTestCase):
    def test_prose_naming_a_line_and_a_code_ends_no_section(self):
        [row] = judge(good_finder())
        self.assertEqual((row['accepted'], row['quotes']), (True, [passage(BIOPSY)]))
        # the control: the coder's own line-label rule would have ended the section at that very line
        self.assertIsNotNone(fable_result._MARKER_LIKE.search(
            'The question concerns line L2 (45380). The report states: ' + BIOPSY))

    def test_a_marker_in_the_wrong_case_or_shape_is_no_section(self):
        for marker in ('ANSWER Q1', 'answer q1', 'Answer q1', 'ANSWER q01', 'ANSWER  q1', ' ANSWER q1', 'ANSWER q1:',
                       '## ANSWER q1', '**ANSWER q1**', '1. ANSWER q1', '> ANSWER q1', 'ANSWER q1 (the biopsies)',
                       'VERIFY q1', 'ANSWERq1', 'ANSWER\tq1'):
            with self.subTest(marker=marker):
                [row] = judge(finder_reply((marker, cited(BIOPSY, at(BIOPSY)))))
                self.assertEqual((row['accepted'], row['reason'], row['quotes']), (False, answers.NO_CITATION, []))

    def test_a_marker_like_line_ends_the_section_it_is_in(self):
        two = QUESTIONS + [{'id': 'q2', 'text': 'Was a polyp removed?', 'lines': ['L1'], 'codes': ['45385'],
                            'source': 'reader'}]
        for marker in ('ANSWER Q2', '## ANSWER q2', '**ANSWER q2**', 'answer q2', 'VERIFY q2') + MALFORMED_MARKERS:
            finder = finder_reply(('ANSWER q1', cited(BIOPSY, at(BIOPSY)), plain(f'\n{marker}\n'),
                                   cited(SNARE, at(SNARE))),
                                  entries=[entry(), entry('q2', answer='A polyp was removed by snare.')])
            with self.subTest(marker=marker):
                first, second = judge(finder, questions=two)
                # the polyp's passage after the malformed marker never falls to q1
                self.assertEqual((first['accepted'], first['quotes']), (True, [passage(BIOPSY)]))
                self.assertEqual((second['accepted'], second['reason'], second['quotes']),
                                 (False, answers.NO_CITATION, []))

    def test_a_malformed_marker_never_gives_the_question_before_it_another_questions_passage(self):
        # refutation round 1 (A-r1-support-0): q1's own section cites nothing, so V0's code-enforced rule - a citation in
        # the question's own section - refuses it; the polyp's passage after a malformed marker for q2 is no one's, never
        # q1's only quote (as help, as an option, or as what the checker is told the finder relied on)
        two = QUESTIONS + [{'id': 'q2', 'text': 'Was a polyp removed?', 'lines': ['L1'], 'codes': ['45385'],
                            'source': 'reader'}]
        entries = [entry(), entry('q2', answer='A polyp was removed by snare.')]
        for marker in MALFORMED_MARKERS:
            finder = finder_reply(('ANSWER q1', plain('Yes, as the analysis above shows.'), plain(f'\n{marker}\n'),
                                   cited(SNARE, at(SNARE))), entries=entries)
            with self.subTest(marker=marker):
                first, second = answers.structural(two, answers.read_finder(finder), text_document())
                self.assertEqual((first['reason'], first['quotes']), (answers.NO_CITATION, []))
                self.assertEqual((second['reason'], second['quotes']), (answers.NO_CITATION, []))
                self.assertEqual(answers.proposals([first, second]), [])
                # a conflict of q1 keeps its own two passages only: the polyp's is no option of it
                conflict = finder_reply(('ANSWER q1', cited(BIOPSY, at(BIOPSY)), plain('\n'), cited(TITLE, at(TITLE)),
                                         plain(f'\n{marker}\n'), cited(SNARE, at(SNARE))),
                                        entries=[entry(outcome='conflicting', answer=''), entries[1]])
                [row, _] = answers.structural(two, answers.read_finder(conflict), text_document())
                self.assertEqual(row['quotes'], [passage(BIOPSY), passage(TITLE)])
                self.assertEqual(answers.options(row), [answers.chosen_rendering(passage(BIOPSY)),
                                                        answers.chosen_rendering(passage(TITLE))])
        # the control: the exact marker opens q2's own section, where its passage counts for q2 and q2 only
        finder = finder_reply(('ANSWER q1', plain('Yes, as the analysis above shows.')),
                              ('ANSWER q2', cited(SNARE, at(SNARE))), entries=entries)
        first, second = answers.structural(two, answers.read_finder(finder), text_document())
        self.assertEqual([(first['reason'], first['quotes']), (second['reason'], second['quotes'])],
                         [(answers.NO_CITATION, []), (answers.PROPOSED, [passage(SNARE)])])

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

    def test_nothing_after_the_final_answer_starts_a_section(self):
        finder = f.message([plain('Read.\n'), plain(f.fenced({'answers': [entry()]})), plain('\nANSWER q1\n'),
                            cited(BIOPSY, at(BIOPSY))])
        reply_read = answers.read_finder(finder)
        self.assertEqual(reply_read.entries, [entry()])  # the final answer is read
        [row] = judge(finder)
        self.assertEqual((row['accepted'], row['reason']), (False, answers.NO_CITATION))

    def test_a_question_whose_marker_opens_two_sections_is_not_used(self):
        finder = finder_reply(('ANSWER q1', cited(BIOPSY, at(BIOPSY))), ('ANSWER q1', plain('Again, the biopsies.')))
        [row] = judge(finder)
        # none of its citations counts: no passage is kept for it (refutation round 1, A-r1-support-1)
        self.assertEqual((row['accepted'], row['reason'], row['quotes']), (False, answers.SECTION_REPEATED, []))

    def test_a_conflict_whose_marker_opens_two_sections_keeps_no_passage_and_offers_no_option(self):
        # refutation round 1 (A-r1-support-1): the second 'ANSWER q1' was meant for the next question; the code cannot
        # tell which section is q1's, so neither section's passage is offered for it - help or option - and the page
        # (studio.customer.found_shown_state) hides a conflict with no passage
        questions = [{'id': 'q1', 'text': 'Was a polyp removed, and how?', 'lines': ['L1'], 'codes': ['45385'],
                      'source': 'reader'}]
        finder = finder_reply(('ANSWER q1', cited(SNARE, at(SNARE)), plain('\n'), cited(TITLE, at(TITLE))),
                              ('ANSWER q1', cited(BIOPSY, at(BIOPSY))),
                              entries=[entry(outcome='conflicting', answer='')])
        read = answers.read_finder(finder)
        self.assertEqual(read.repeated, frozenset({'q1'}))
        [row] = answers.structural(questions, read, text_document())
        self.assertEqual((row['outcome'], row['quotes']), (answers.CONFLICTING, []))
        self.assertEqual(answers.options(row), [])
        # the control: the second section labelled q2, as the finder meant it - q1 keeps its own two passages
        single = finder_reply(('ANSWER q1', cited(SNARE, at(SNARE)), plain('\n'), cited(TITLE, at(TITLE))),
                              ('ANSWER q2', cited(BIOPSY, at(BIOPSY))), entries=[entry(outcome='conflicting', answer='')])
        [kept] = answers.structural(questions, answers.read_finder(single), text_document())
        self.assertEqual(answers.options(kept), [answers.chosen_rendering(passage(SNARE)),
                                                 answers.chosen_rendering(passage(TITLE))])

    def test_the_checkers_sections_are_its_verify_markers_only(self):
        checker = checker_reply(('ANSWER q1', cited('The biopsies are stated.', at(BIOPSY))))
        [row] = judge(good_finder(), checker)
        self.assertEqual((row['accepted'], row['checker_citations']), (True, []))  # its verdict is its JSON's
        self.assertEqual(answers.read_checker(good_checker()).cited, {'q1': [at(BIOPSY)]})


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
                read = answers.read_finder(finder)
                self.assertIsNone(read.entries)
                self.assertTrue(read.problem)
                self.assertEqual(answers.found_rows(QUESTIONS, read, answers.read_checker(good_checker()),
                                                    document=text_document()), [])
                self.assertEqual(answers.result_record(finder=read, rows=[])['rows'], 0)

    def test_null_or_absent_text_fields_read_as_empty(self):
        finder = good_finder(entries=[{'question_id': 'q1', 'outcome': 'answered', 'answer': ANSWER, 'value': None}])
        self.assertEqual(answers.read_finder(finder).entries,
                         [{'question_id': 'q1', 'outcome': 'answered', 'answer': ANSWER, 'value': '', 'read': ''}])
        [row] = judge(finder)
        self.assertEqual((row['accepted'], row['value']), (True, ''))

    def test_a_reply_with_no_fence_is_read_as_the_coders_reader_reads_it(self):
        spanned = f.message([plain('Read.\n\nANSWER q1\n'), cited(BIOPSY, at(BIOPSY)),
                             plain('\nEND\n' + json.dumps({'answers': [entry()]}))])
        self.assertEqual(answers.read_finder(spanned).entries, [entry()])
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
                self.assertIsNone(answers.read_checker(checker).entries)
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
                rows = answers.structural(QUESTIONS, answers.read_finder(finder), text_document())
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
        proposed = answers.proposals(answers.structural(QUESTIONS, answers.read_finder(finder), document))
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
        finder, checker = answers.read_finder(good_finder()), answers.read_checker(good_checker())
        rows = answers.found_rows(QUESTIONS, finder, checker, document=text_document())
        record = answers.result_record(finder=finder, checker=checker, rows=rows)
        self.assertEqual(record, {'skipped': '', 'finder': {'problem': '', 'answers': [entry()]},
                                  'checker': {'problem': '', 'verdicts': [verdict()]},
                                  'reasons': {'q1': answers.ACCEPTED}, 'rows': 1})
        self.assertEqual(json.loads(json.dumps(record)), record)  # storable as JSON as it is
        self.assertEqual(answers.result_record(skipped='hold'),
                         {'skipped': 'hold', 'finder': None, 'checker': None, 'reasons': {}, 'rows': 0})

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
        rows = judge(good_finder(entries=[entry(), entry('q2', outcome=answers.NOT_DOCUMENTED, answer='')]),
                     questions=questions)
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
