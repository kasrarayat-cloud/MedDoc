"""What only a real browser shows of the Dictation page (tests/frontend/dictation_page_browser.cjs, one scenario a
test): a recording that could not be stored is said and never called stored, a Finish and a Discard act once, the
sign-out warning covers no open box, the document fits a phone, its lines are changed by the keyboard alone; and, on CPT
Studio's own page, a note coded again with its addendum.

The harness is tests/test_dictation_walk.py's: the live site, its session and its recording routes are real. A document
in review is answered in the browser, from the page tests' own example documents; the walk holds the real one. Synthetic
data only."""
from django.test import override_settings

from dictation import models as dm
from studio import customer, state
from tests import dictation_support as ds
from tests import test_dictation_coded_again as again
from tests import test_dictation_walk as walk

BUSY = 'The server could not do this just now. Try again in a moment.'
LOST = ('micError: The microphone stopped: unplugged, muted or taken by a call. What you said before that is kept. '
        'Say your last sentence again when the button is on.')
SIGNING = 'This document is being signed. Wait for the signature to finish.'
COVERED = 'noteError: The sign-out warning cancelled your {}, so nothing was {}. Press {} again.'
WARNED = override_settings(SESSION_IDLE_MEMBER_SECONDS=200, SESSION_IDLE_WARNING_SECONDS=135)  # the warning after 65 s


class PageBrowserTests(walk.LiveDictation):
    def setUp(self):
        self.user, self.membership = ds.reviewer(ds.practice(), name_to_print=walk.NAME)

    def scenario(self, name, **given) -> dict:
        return self.drive('dictation_page_browser.cjs', self.user, seconds=240, scenario=name, **given)['result']

    # --- a phone ------------------------------------------------------------------------------------------------------
    def test_on_a_phone_a_finger_records_a_lost_microphone_is_said_and_the_next_take_goes_on_after_it(self):
        result = self.scenario('phone')
        self.assertEqual(result['form'], {'button': 'Hold to talk', 'small': [], 'wide': []})
        self.assertEqual(result['document'], {'small': [], 'wide': []})
        self.assertRegex(result['clock'], '^0:0[34] of 15:00$')
        self.assertEqual(result['said'], [LOST])
        self.assertEqual(result['then'], [], 'the next take is recorded, and nothing more is said')
        dictation = dm.Dictation.objects.get()
        self.assertEqual(dictation.state, dm.Dictation.TRANSCRIBING)
        seconds = sum(dictation.segments.values_list('size', flat=True)) / 32000
        self.assertTrue(7 < seconds < 11, f'3 s, 2 s until the microphone went, 2 s after it: {seconds}')

    # --- the document -------------------------------------------------------------------------------------------------
    def test_a_document_opened_again_while_its_sign_is_out_says_so_sends_nothing_then_shows_the_signature(self):
        result = self.scenario('sign_still_out')
        self.assertEqual(result['said'], [f'noteError: {SIGNING}'])
        self.assertFalse(result['typing'], 'its boxes take no typing that the next drawing would lose')
        self.assertEqual((result['boxes'], result['posts']), ([False, False], ['sign']), 'no second Sign, no Discard')
        self.assertEqual(result['body'], {'draft': 2, 'revision': 5, 'shown_sha256': 'a' * 64, 'passkey': None})
        self.assertEqual(result['title'], 'Colonoscopy')

    def test_a_refused_discard_gives_back_what_was_typed_in_an_open_box(self):
        words = 'Corrected, and not yet saved.'
        result = self.scenario('refused_discard_gives_back', words=words)
        self.assertEqual((result['words'], result['posts']), (words, ['discard']))

    def test_the_document_fits_a_desktop_and_a_phone_and_a_letter_prints_without_a_heading(self):
        result = self.scenario('layout')
        self.assertEqual({name: each['wide'] for name, each in result.items() if each['wide']}, {})
        self.assertEqual(result['plain_360']['scrolls'], [False], 'a table of three columns stands whole on a phone')
        self.assertEqual(result['crowded_360']['scrolls'], [True], 'the wide table scrolls in its own box')
        self.assertEqual([heading.split()[0] for heading in result['crowded_1280']['headings']],
                         ['INDICATION', 'POLYPS', 'PLAN'])
        self.assertEqual((result['letter_1280']['headings'], result['letter_360']['headings']), ([], []))

    def test_a_line_is_reached_opened_changed_and_saved_by_the_keyboard_alone(self):
        words = 'No symptoms at all.'
        result = self.scenario('keyboard', words=words)
        self.assertEqual(result['path'][-1], 'line-N2', result['path'])
        self.assertEqual((result['opened'], result['ops']), ('edit0', [{'op': 'line', 'id': 'N2', 'text': words}]))
        self.assertEqual((result['after'], result['line']), ('line-N2', words), 'the focus is on the line it changed')

    # --- the sign-out warning over an open box ------------------------------------------------------------------------
    def assertTheWarningActedOnNothing(self, result, act, done):
        self.assertFalse(result['still_open'], 'the warning closed the box under it as it opened')
        self.assertEqual(result['said'], [COVERED.format(act, done, act)])
        self.assertEqual(result['posts'], [], 'a click aimed at the warning acted through it')
        self.assertEqual(result['then'], [act.lower()], 'a fresh press acts, once')

    @WARNED
    def test_a_double_click_aimed_at_the_warning_signs_nothing(self):
        self.assertTheWarningActedOnNothing(self.scenario('warning_double_click'), 'Sign', 'signed')

    @WARNED
    def test_a_click_after_the_warning_closed_by_itself_on_a_key_signs_nothing(self):
        result = self.scenario('warning_closed_by_a_key')
        self.assertTrue(result['closed'])
        self.assertTheWarningActedOnNothing(result, 'Sign', 'signed')

    @WARNED
    def test_a_click_after_the_warning_closed_by_itself_on_another_tab_discards_nothing(self):
        result = self.scenario('warning_closed_by_another_tab')
        self.assertTrue(result['closed'])
        self.assertTheWarningActedOnNothing(result, 'Discard', 'discarded')

    # --- the recording ------------------------------------------------------------------------------------------------
    def test_a_take_let_go_by_a_refused_discard_is_said_to_be_lost_and_never_to_have_reached_the_server(self):
        result = self.scenario('lost_take_after_a_refused_discard', id=str(ds.dictation(self.membership).pk))
        self.assertEqual(result['stored'], 0, 'the take never reached the server')
        said = ' '.join(result['said'])
        self.assertNotIn('The recording reached the server.', said)
        self.assertIn('since it last reached the server was not kept', said)

    def test_a_loss_is_said_on_the_screen_when_the_list_could_not_be_read(self):
        [said] = self.scenario('loss_said_when_the_list_is_unread')['said']
        self.assertTrue(said.startswith('messageError:') and 'not kept' in said, said)

    def test_a_loss_said_on_another_dictations_screen_is_still_said_after_it_moves_on(self):
        result = self.scenario('loss_said_on_another_dictation')
        for said in (result['said'], result['after']):
            self.assertTrue(len(said) == 1 and said[0].startswith('statusError:') and 'not kept' in said[0], result)

    def test_finish_waiting_for_a_slow_piece_is_drawn_off_and_sends_one_finish(self):
        result = self.scenario('finish_pressed_twice', id=str(ds.dictation(self.membership).pk))
        self.assertEqual(result, {'off': True, 'finishes': 1, 'off_after': False}, 'its refusal gives Finish back')

    def test_a_start_answering_while_a_discard_is_out_never_carries_out_that_discard_once_it_is_refused(self):
        result = self.scenario('start_answers_during_a_discard')
        self.assertEqual(result['discards'], 1, 'nothing discards it later')
        self.assertTrue(any(BUSY in said for said in result['said']), result['said'])
        self.assertEqual(dm.Dictation.objects.get().state, dm.Dictation.RECORDING)

    # --- the coded document's own page --------------------------------------------------------------------------------
    def test_a_note_is_coded_again_with_its_addendum_and_the_page_then_shows_the_text_of_both(self):
        document, _note, (addendum,) = again.coded(self.membership, again.FIRST)
        on = customer.signed_stamp(addendum.signed_at)
        result = self.scenario('code_again', document=str(document.pk))
        self.assertEqual(result['before'], {'meta': 'Coding review 1', 'text': again.NOTE, 'notices': [
            f'An addendum to this document was signed on {on} (PDF, Word). The codes on this page are made without it. '
            'Code again with the addendum']})
        self.assertEqual(result['box'], 'A new coding review reads the note and its addendum. These codes and the decisions on '
                                        'them leave this page when it starts; the new codes appear when it finishes.')
        self.assertEqual(result['after'], {'meta': 'Coding review 2, with the addendum', 'text': f'{again.NOTE}\n\n{again.FIRST}',
                                           'notices': [f'This coding review is made from the note and its addendum signed on {on} (PDF, Word).']})
        self.assertEqual(result['said'], 'A new coding review has started.')
        self.assertEqual(state.latest_round(document).revision.pasted_text, f'{again.NOTE}\n\n{again.FIRST}')
