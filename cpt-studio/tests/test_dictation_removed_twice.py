"""A WORD TWO ACTS TOOK OUT BELONGS TO THE LATEST (lane B's B6d: the lead's D838 (D), after round 6's IDEN-R6-1). When
two of his acts take one dictated word out of the note - it was printed by two sentences (N6, used twice), and he edits
or deletes both - the 'Not in the note' entry of his edits that holds it is the LATEST act's, as release 4.2 holds it
(a9ccfd92b checks.py: an ascending loop over the acts that overwrites): its grouping, its id, its words, its count and
the stretch its Play plays are release 4.2's. B6b's loop (D828 (3)) gave the FIRST act when no labels govern the note;
the labels' own order (the latest, decided only when it decided the word) is unchanged.

Notes WITHOUT a table, made-up words only: lane N's own templates and B6d's differential's scenarios (round 6's identity
verifier's S-A, S-B, S-C); nothing is sent anywhere."""
from __future__ import annotations

from django.test import SimpleTestCase

from tests import dictation_note_support as ns

TEXT = 'The patient tolerated the procedure well and was discharged home in stable condition.'
TEXTS = ['Colonoscopy to the cecum.', TEXT]  # S1 0-3; S2 4-16


def overlapping():
    """Findings cites S2's 'The patient tolerated the procedure well and' (4-10) and Additional comments S2's 'the
    procedure well and was discharged home in stable condition.' (7-16): 7-10 used twice."""
    return ns.answer({'procedure': [[ns.sentence(ns.src('S1'))]],
                      'findings': [[ns.sentence(ns.src('S2', 'The patient tolerated the procedure well and'))]],
                      'additional': [[ns.sentence(ns.src('S2', 'the procedure well and was discharged home in stable '
                                                               'condition.'))]]})


def nested():
    """Findings cites all of S2 (4-16); Additional comments S2's 'the procedure well' (7-9) inside it."""
    return ns.answer({'procedure': [[ns.sentence(ns.src('S1'))]], 'findings': [[ns.sentence(ns.src('S2'))]],
                      'additional': [[ns.sentence(ns.src('S2', 'the procedure well'))]]})


def sentence_id(evaluation, section):
    return evaluation.sections[section][0].sentences[0].id


def removed(evaluation):
    return [(entry['id'], entry['reason'], entry['decided'], entry['words'])
            for entry in evaluation.review()['not_in_note'] if entry['reason'] == 'edit']


class TheLatestActOwnsAWordTwoActsTookOutTests(SimpleTestCase):
    def do(self, session, op, section, text=None):
        made = {'op': op, 'sentence': sentence_id(session.evaluation(), section)}
        if text is not None:
            made['text'] = text
        return session.do(made)

    def test_two_deletes_of_sentences_sharing_words_the_latest_holds_the_shared_words(self):
        session = ns.Session(overlapping(), TEXTS)
        self.assertIn('used_twice', ns.open_kinds(session.evaluation()))
        self.do(session, 'delete', 'findings')
        after = self.do(session, 'delete', 'additional')
        self.assertEqual(removed(after), [
            ('4:7', 'edit', True, 'The patient tolerated'),
            ('7:17', 'edit', True, 'the procedure well and was discharged home in stable condition.')])
        words = {word['position']: word['entry'] for segment in after.review()['transcript'] for word in segment['words']}
        self.assertEqual([words[p] for p in (4, 6, 7, 10, 16)], ['4:7', '4:7', '7:17', '7:17', '7:17'])

    def test_an_edit_then_a_delete_the_latest_holds_the_shared_words(self):
        session = ns.Session(overlapping(), TEXTS)
        self.do(session, 'edit', 'additional', 'Discharged home in stable condition.')
        after = self.do(session, 'delete', 'findings')
        self.assertEqual(removed(after), [
            ('4:11', 'edit', True, 'The patient tolerated the procedure well and'),
            ('11:17', 'edit', True, 'was discharged home in stable condition.')])

    def test_the_inner_sentence_deleted_then_the_outer_one_is_one_entry(self):
        session = ns.Session(nested(), TEXTS)
        self.do(session, 'delete', 'additional')
        after = self.do(session, 'delete', 'findings')
        self.assertEqual(removed(after), [
            ('4:17', 'edit', True, 'The patient tolerated the procedure well and was discharged home in stable '
                                   'condition.')])
        self.assertEqual(after.review()['not_in_note_count'], 1)
