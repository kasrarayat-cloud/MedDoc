"""ROUND 13'S FINDINGS SIGNED END TO END (lane B's B6l: the lead's D893) - each through lane T's stage (NOTE_MODE replay),
the table check's job on lane W's run_job (the checker's and the referee's answers replayed by their requests' sha256),
the page's own clicks (TableSignPathTests: every open part answered by the page's code, sent to the real routes) and the
page's own Sign; then the signed text, the coded paste, the Word table and the PDF. Where the code used to sign another
row's value silently (R13-WORDS-1, R13-WORDS-2, R13-WORDS-3, R13-VIEW-1, R13-IDEN-1), it now either prints each row's
own dictated value or shows the doctor a must-act item with both readings BEFORE he can sign - never a silent pass.
Made-up words only; nothing is sent anywhere."""
import json
from pathlib import Path

from django.conf import settings

from dictation import library
from dictation import models as dm
from dictation import worker
from dictation.note import checks, compose, labels as note_labels, stage
from dictation.note import request as note_request
from tests import dictation_support as ds
from tests import dictation_table_checker_support as checker_support
from tests import dictation_table_support as tables
from tests import test_dictation_sign_path as sign_path

NOW = sign_path.NOW  # its two own tests are run by its own module, not again here

SEGMENTS = ('Venous duplex of the right leg for reflux.',
            'The common femoral and femoral veins are compressible with no reflux.',
            'Diameters, great saphenous vein at the junction 6 millimeters, proximal thigh 5 millimeters.',
            'Reflux, junction .5 seconds, proximal thigh 5 seconds.',
            'Reflux in the great saphenous vein.')
VSEGMENTS = ('Venous duplex of the right leg for reflux.',
             'Great saphenous vein at the junction 6 millimeters, reflux 2 seconds, proximal thigh 5 millimeters, reflux 3 '
             'seconds, mid thigh 4 millimeters, no reflux.',
             'The common femoral and femoral veins are compressible with no reflux.',
             'Reflux in the great saphenous vein.')
VROWS = [('Great saphenous vein at the junction', '6 millimeters,', 'reflux 2 seconds,'),
         ('proximal thigh', '5 millimeters,', 'reflux 3 seconds,'),
         ('mid thigh', '4 millimeters,', 'no reflux.')]
FACTS = [tables.fact('legs', 'dictated', ('S1', 'right leg'))] + [tables.fact(key, 'not_dictated') for key in (
    'extent', 'reflux_position', 'reflux_times', 'diameters', 'clot_notified')]


def at(texts, segment, phrase):
    """The positions of the exact tokens ``phrase`` in ``segment`` (a test's own reading)."""
    words = [(f'S{n}', token) for n, text in enumerate(texts, 1) for token in text.split()]
    own = [k for k, (label, _) in enumerate(words) if label == segment]
    wanted = phrase.split()
    for start in range(len(own) - len(wanted) + 1):
        if [words[own[start + j]][1] for j in range(len(wanted))] == wanted:
            return own[start:start + len(wanted)]
    raise AssertionError((segment, phrase))


def grouped_answer(swap=None):
    """The grouped dictation's labelled answer: the truth, its reflux cells' copies swapped ('consistent'), or each
    quoting its own words with the other's labels ('quoted')."""
    raw = tables.tag({
        'template_fit': {'fits': True, 'better_template': '', 'why': ''},
        'sections': [{'section': 'study', 'items': [{'sentences': [tables.sentence('S1')]}]},
                     {'section': 'deep', 'items': [{'sentences': [tables.sentence('S2')]}]},
                     {'section': 'impression', 'items': [{'sentences': [tables.sentence('S5')]}]}],
        'facts': FACTS, 'set_aside': [],
        'tables': {'superficial': {'rows': [
            {'cells': [tables.cell('vein', 'S3', 'great saphenous vein at the junction'),
                       tables.cell('diameter', 'S3', '6 millimeters,'), tables.cell('reflux', 'S4', '.5 seconds,')]},
            {'cells': [tables.cell('vein', 'S3', 'proximal thigh'), tables.cell('diameter', 'S3', '5 millimeters.'),
                       tables.cell('reflux', 'S4', '5 seconds.')]}]},
            'perforators': {'rows': []}}}, SEGMENTS)
    rows = raw['tables']['superficial']['rows']
    one, two = rows[0]['cells'][2]['sources'][0], rows[1]['cells'][2]['sources'][0]
    one['tags'] = [tables.label(p) for p in at(SEGMENTS, 'S4', '.5 seconds,')]
    two['tags'] = [tables.label(p) for p in at(SEGMENTS, 'S4', '5 seconds.')]
    if swap == 'consistent':
        one['tags'], two['tags'] = two['tags'], one['tags']
        one['words'], two['words'] = two['words'], one['words']
    elif swap == 'quoted':
        one['tags'], two['tags'] = two['tags'], one['tags']
    return raw


def values_answer(order):
    """Each row its own name, VROWS[order[k]]'s values - every source said once, its tags valid (R13-WORDS-3)."""
    return tables.tag({
        'template_fit': {'fits': True, 'better_template': '', 'why': ''},
        'sections': [{'section': 'study', 'items': [{'sentences': [tables.sentence('S1')]}]},
                     {'section': 'deep', 'items': [{'sentences': [tables.sentence('S3')]}]},
                     {'section': 'impression', 'items': [{'sentences': [tables.sentence('S4')]}]}],
        'facts': FACTS, 'set_aside': [],
        'tables': {'superficial': {'rows': [{'cells': [
            tables.cell('vein', 'S2', VROWS[k][0]), tables.cell('diameter', 'S2', VROWS[order[k]][1]),
            tables.cell('reflux', 'S2', VROWS[order[k]][2])]} for k in range(3)]}, 'perforators': {'rows': []}}},
        VSEGMENTS)


class SignedCase(sign_path.TableSignPathTests):
    """One note: its writer's answer, its checker's cells, its referee's copies (None: no referee answer recorded - its
    read is not made), and (``ACT_FIRST``) his typed [Edit] pressed on the page while the check is queued."""
    test_a_replayed_table_note_is_signed_shown_coded_and_printed_byte_for_byte = None
    test_t8_a_value_drawn_under_another_column_is_never_signed = None
    SEGMENTS, REFEREE, ACT_FIRST = SEGMENTS, None, False

    def writer_answer(self):
        raise NotImplementedError

    def checker_cells(self, evaluation):
        raise NotImplementedError

    def referee_copies(self, evaluation, found):
        return self.REFEREE

    def replayed(self, name):
        template = library.load(*self.TEMPLATE)
        dictation = ds.dictation(self.membership, state=dm.Dictation.WRITING, template_id=template.id,
                                 template_version=template.version, now=NOW)
        dm.Dictation.objects.filter(pk=dictation.pk).update(template_sha256=template.sha256)
        dictation.refresh_from_db()
        text = ' '.join(self.SEGMENTS)
        transcript = dm.TranscriptVersion.objects.create(
            dictation=dictation, kind=dm.TranscriptVersion.DOCTOR, text=text, sha256=ds.sha(text), created_by=self.user,
            segments=[{'label': f'S{index}', 'text': each} for index, each in enumerate(self.SEGMENTS, 1)])
        request = note_request.for_draft(dictation, transcript, template)
        message = {'id': 'msg_synthetic_replay_b6l', 'type': 'message', 'role': 'assistant', 'model': note_request.NOTE_MODEL,
                   'content': [{'type': 'text', 'text': json.dumps(self.writer_answer(), ensure_ascii=False,
                                                                   separators=(',', ':'))}],
                   'stop_reason': 'end_turn', 'stop_sequence': None, 'usage': {'input_tokens': 0, 'output_tokens': 0}}
        (Path(settings.NOTE_REPLAY_DIR) / f'{request.sha256}.json').write_text(json.dumps(message), encoding='utf-8')
        job = dm.DictationJob.objects.create(dictation=dictation, kind=dm.DictationJob.WRITE_NOTE,
                                             state=dm.DictationJob.RUNNING, params={}, requested_by=self.user)
        self.assertEqual(stage.write_note(job, now=NOW).state, dm.DictationJob.SUCCEEDED)
        dictation.refresh_from_db()
        self.written = compose.load(dictation).evaluation
        self.printed_before = self.cells(self.written)
        if self.ACT_FIRST:  # his [Edit] of a typed field, pressed on the page while the check is queued: it waits
            detail = self.detail(dictation)
            page = self.drawn(detail)
            place = next(button['dataset'] for button in page['buttons']
                         if button['dataset'] == {'action': 'edit-typed', 'field': 'place_of_service'})
            # lane B's B6m (the lead's D896 Q2): the page draws the note read only while the check is out - his press
            # sends nothing; a request made anyway (a page drawn before the check was queued) the route refuses
            made = self.page(detail, {'kind': 'click', 'dataset': place, 'typed': 'Synthetic Early Center'})
            self.assertEqual(made['requests'], [], 'the page waits: nothing is sent while the check is out')
            early = {'url': f'/api/dictations/{dictation.pk}/note', 'method': 'POST',
                     'headers': {'Accept': 'application/json', sign_path.client_contract.HEADER: sign_path.client_contract.VERSION,
                                 'Content-Type': 'application/json'},
                     'body': json.dumps({'draft': detail['review']['draft'], 'revision': detail['review']['revision'],
                                         'op': {'op': 'field', 'field': 'place_of_service', 'value': 'Synthetic Early Center'}})}
            refused = self.send(early)
            self.assertEqual((refused.status_code, refused.json().get('details', {}).get('refusal')), (409, 'checking'))
            self.refused = refused.json()['error']
        self.table_checked(dictation, template, transcript)
        return dictation, template

    def next_click(self, review, buttons, chosen):
        """The page's own answer to a table check's row item first - his Keep the row, pressed once he has read both
        readings (each kept row recorded: self.kept) - then every other open part as the sign path answers it."""
        answer = [button['dataset'] for button in buttons if button['dataset'].get('action') == 'answer']
        for item in review['items']:
            keep = next((dataset for dataset in answer if dataset.get('item') == item['id']
                         and dataset.get('choice') == checks.KEEP_ROW), None)
            if keep is not None and item['kind'] == 'row':
                self.kept = getattr(self, 'kept', []) + [item['id']]
                return keep, None
        return super().next_click(review, buttons, chosen)

    def cells(self, evaluation):
        """Each superficial row's printed cells, in the writer's order."""
        return [[evaluation.sentence_text(s) if s.kind == checks.DICTATED else s.text for s in item.sentences]
                for item in evaluation.sections['superficial'] if item.row]

    def table_checked(self, dictation, template, transcript):
        texts = [row['text'] for row in transcript.segments]
        checker = note_labels.build_check(template, texts)
        words = self.written.transcript.words
        rows = {}
        for number, column, positions in self.checker_cells(self.written):
            rows.setdefault(number, []).append({'column': column, 'tags': [tables.label(p) for p in positions],
                                                'words': ' '.join(words[p].text for p in positions)})
        made = {'tables': {'superficial': {'rows': [{'cells': rows[n]} for n in sorted(rows)]}, 'perforators': {'rows': []}}}
        (Path(settings.NOTE_REPLAY_DIR) / f'{checker.sha256}.json').write_text(
            json.dumps(checker_support.message(json.dumps(made))), encoding='utf-8')
        read = note_labels.read_check(json.dumps(made), self.written.transcript, template)
        self.assertTrue(read.valid, read.problem)
        self.found = note_labels.disputes(self.written, read)
        copies = self.referee_copies(self.written, self.found)
        if self.found and copies is not None:
            referee = note_labels.build_referee(template, transcript.segments, self.written, self.found)
            (Path(settings.NOTE_REPLAY_DIR) / f'{referee.sha256}.json').write_text(json.dumps(checker_support.message(
                checker_support.referee_answer(self.found, copies))), encoding='utf-8')
        [check] = dm.DictationJob.objects.filter(dictation=dictation, kind=dm.DictationJob.CHECK_TABLE,
                                                 state=dm.DictationJob.QUEUED)
        dm.DictationJob.objects.filter(pk=check.pk).update(state=dm.DictationJob.RUNNING)
        check.refresh_from_db()
        self.assertEqual(worker.run_job(check, now=NOW), dm.DictationJob.SUCCEEDED)
        loaded = compose.load(dictation).evaluation
        self.items = [item for item in loaded.review()['items'] if item['kind'] == 'row']
        self.repinned = dict(loaded.repinned)
        self.printed_after = self.cells(loaded)

    def signed_rows(self, dictation):
        signature = dm.NoteSignature.objects.get(dictation=dictation)
        link = dm.DictationLink.objects.get(dictation=dictation)
        self.assertEqual(link.revision.pasted_text, signature.text)
        return [line for line in signature.text.split('\n') if line.startswith('Vein and segment:')]

    def walked(self):
        dictation, template, detail, page, body, answer = self.walk('table')
        self.assertShownSignedCodedPrinted(dictation, template, detail, page, body, answer)
        return dictation


class R13Words1AWriterSwapRefereeUnsureTests(SignedCase):
    """R13-WORDS-1 (a), R13-VIEW-1 (b): the writer's two reflux cells on each other's copy ('.5 seconds' and '5 seconds' -
    OTHER words since B6l), the checker hears the truth, the referee is unsure: each row a must-act item showing both
    readings before Sign (B6k: none - it signed the swap)."""
    def writer_answer(self):
        return grouped_answer('consistent')

    def checker_cells(self, evaluation):
        return [(0, 'vein', at(SEGMENTS, 'S3', 'great saphenous vein at the junction')),
                (0, 'diameter', at(SEGMENTS, 'S3', '6 millimeters,')), (0, 'reflux', at(SEGMENTS, 'S4', '.5 seconds,')),
                (1, 'vein', at(SEGMENTS, 'S3', 'proximal thigh')), (1, 'diameter', at(SEGMENTS, 'S3', '5 millimeters.')),
                (1, 'reflux', at(SEGMENTS, 'S4', '5 seconds.'))]

    REFEREE = ['unsure', 'unsure']

    def test_each_row_is_a_must_act_item_showing_both_readings_before_sign(self):
        dictation = self.walked()
        self.assertEqual(len(self.found), 2)
        self.assertEqual(len(self.items), 2, self.items)
        self.assertTrue(all("'.5 seconds'" in item['detail'] and "'5 seconds'" in item['detail'] for item in self.items))
        self.assertEqual(sorted(self.kept), sorted(item['id'] for item in self.items), 'signed only after his answer')
        self.assertEqual(self.repinned, {})
        self.assertEqual(len(self.signed_rows(dictation)), 2)


class R13Words1BRefereeReadNotMadeTests(R13Words1AWriterSwapRefereeUnsureTests):
    """R13-WORDS-1 (b), R13-VIEW-2 (iii): no referee answer recorded (its read is not made): the same two items."""
    REFEREE = None


class R13Words1CCheckerSwapRefereeBTests(SignedCase):
    """R13-WORDS-1 (c), R13-VIEW-1 (a): the writer is right, the checker hears the two reflux copies swapped and the
    referee agrees with it: OTHER words - never applied silently (B6k re-pinned it and signed the swap): each row a
    must-act item, and the cells print the dictated values until he answers."""
    def writer_answer(self):
        return grouped_answer()

    def checker_cells(self, evaluation):
        return [(0, 'vein', at(SEGMENTS, 'S3', 'great saphenous vein at the junction')),
                (0, 'diameter', at(SEGMENTS, 'S3', '6 millimeters,')), (0, 'reflux', at(SEGMENTS, 'S4', '5 seconds.')),
                (1, 'vein', at(SEGMENTS, 'S3', 'proximal thigh')), (1, 'diameter', at(SEGMENTS, 'S3', '5 millimeters.')),
                (1, 'reflux', at(SEGMENTS, 'S4', '.5 seconds,'))]

    REFEREE = ['B', 'B']

    def test_a_wrong_checker_and_referee_change_no_printed_value_and_the_doctor_is_asked(self):
        dictation = self.walked()
        self.assertEqual(self.repinned, {})
        self.assertEqual([row[2] for row in self.printed_after], ['.5 seconds', '5 seconds'])
        self.assertEqual(len(self.items), 2)
        self.assertEqual(sorted(self.kept), sorted(item['id'] for item in self.items), 'signed only after his answer')
        rows = self.signed_rows(dictation)
        self.assertIn('Vein and segment: great saphenous vein at the junction; Diameter: 6 millimeters; Reflux: .5 '
                      'seconds', rows)
        self.assertIn('Vein and segment: proximal thigh; Diameter: 5 millimeters; Reflux: 5 seconds', rows)


class R13Words2AQuotedSlipTests(SignedCase):
    """R13-WORDS-2: each reflux cell quotes its own words with the other's labels - tags on another SURFACE are not
    valid since B6l. Since lane B's B6m (the lead's D896 Q3, R14-WORDS-2) a quote whose only copy another row's labels
    cite is NOT PINNED - the code cannot tell this from labels right and quotes exchanged - so each cell is asked, the
    doctor types its value, and it is signed exactly: never a value its writer did not quote, nothing silent."""
    def writer_answer(self):
        return grouped_answer('quoted')

    checker_cells = R13Words1AWriterSwapRefereeUnsureTests.checker_cells
    REFEREE = ['unsure', 'unsure']
    TYPED = {'Superficial veins, row 1, Reflux': '.5 seconds', 'Superficial veins, row 2, Reflux': '5 seconds'}

    def next_click(self, review, buttons, chosen):
        answer = [button['dataset'] for button in buttons if button['dataset'].get('action') == 'answer']
        for item in review['items']:
            place = item['label'].split(':')[0]
            if item['kind'] == 'not_found' and place in self.TYPED:
                self.asked.append(place)
                return next(d for d in answer if d.get('item') == item['id'] and d.get('choice') == 'edit'), self.TYPED[place]
        return super().next_click(review, buttons, chosen)

    def test_each_cell_is_asked_and_signs_what_he_typed(self):
        self.asked = []
        dictation = self.walked()
        self.assertEqual([row[2] for row in self.printed_before], ['', ''])
        self.assertEqual((self.found, self.items), ([], []))
        self.assertEqual(sorted(self.asked), sorted(self.TYPED))
        rows = '\n'.join(self.signed_rows(dictation))
        self.assertIn('great saphenous vein at the junction; Diameter: 6 millimeters; Reflux: .5 seconds', rows)
        self.assertIn('proximal thigh; Diameter: 5 millimeters; Reflux: 5 seconds', rows)


class R13Words3ValuesShiftedTests(SignedCase):
    """R13-WORDS-3: each row its own name and the NEXT row's values (valid tags); the checker hears the truth. Rows are
    matched by their name copy since B6l: every displaced value is a dispute of its own cell, and a referee reading the
    row its question names answers the checker's copy - other words: each row a must-act item before Sign (B6k disputed
    the names alone, the referee answered the circular question, and the note signed every value one row off)."""
    SEGMENTS = VSEGMENTS

    def writer_answer(self):
        return values_answer([1, 2, 0])

    def checker_cells(self, evaluation):
        return [(k, column, at(VSEGMENTS, 'S2', VROWS[k][c])) for k in range(3)
                for c, column in enumerate(('vein', 'diameter', 'reflux'))]

    def referee_copies(self, evaluation, found):
        truth = {at(VSEGMENTS, 'S2', VROWS[k][0])[0]: k for k in range(3)}
        out = []
        for dispute in found:
            item = evaluation.find_item(dispute['item'])[2]
            name = next(s for s in item.sentences if s.column == 'vein')
            k = truth[min(name.positions)]
            true = at(VSEGMENTS, 'S2', VROWS[k][('vein', 'diameter', 'reflux').index(dispute['column'])])
            out.append('A' if true == dispute['printed'] else 'B' if true == dispute['heard'] else 'unsure')
        return out

    def test_every_displaced_value_is_disputed_and_each_row_asked_before_sign(self):
        dictation = self.walked()
        self.assertEqual(sorted(d['column'] for d in self.found), ['diameter', 'diameter', 'diameter', 'reflux', 'reflux',
                                                                   'reflux'])
        self.assertEqual(len(self.items), 3, 'each row a must-act item showing both readings')
        self.assertTrue(all('the second reading heard' in item['detail'] for item in self.items))
        self.assertEqual(sorted(self.kept), sorted(item['id'] for item in self.items), 'signed only after his answer')


class R13Iden1HisActWaitsForTheCheckTests(SignedCase):
    """R13-IDEN-1, R13-GATE-1, R13-VIEW-1 (c): his typed [Edit] pressed on the page while the check is queued is refused
    (409 'checking', Sign's own sentence) - so the record stands first, the referee's B (the same words) re-pins both
    cells, and the note signs each row on its own copy (B6k admitted the act and dropped the referee's answer)."""
    SEGMENTS = ('Venous duplex of the right leg for reflux.',
                'Mid thigh five millimeters no reflux below knee four millimeters no reflux.',
                'The common femoral and femoral veins are compressible with no reflux.',
                'Reflux in the great saphenous vein.')
    ACT_FIRST = True

    def writer_answer(self):
        raw = tables.tag({
            'template_fit': {'fits': True, 'better_template': '', 'why': ''},
            'sections': [{'section': 'study', 'items': [{'sentences': [tables.sentence('S1')]}]},
                         {'section': 'deep', 'items': [{'sentences': [tables.sentence('S3')]}]},
                         {'section': 'impression', 'items': [{'sentences': [tables.sentence('S4')]}]}],
            'facts': FACTS, 'set_aside': [],
            'tables': {'superficial': {'rows': [
                {'cells': [tables.cell('vein', 'S2', 'Mid thigh'), tables.cell('diameter', 'S2', 'five millimeters'),
                           tables.cell('reflux', 'S2', 'no reflux')]},
                {'cells': [tables.cell('vein', 'S2', 'below knee'), tables.cell('diameter', 'S2', 'four millimeters'),
                           tables.cell('reflux', 'S2', 'no reflux.')]}]}, 'perforators': {'rows': []}}}, self.SEGMENTS)
        rows = raw['tables']['superficial']['rows']
        one, two = rows[0]['cells'][2]['sources'][0], rows[1]['cells'][2]['sources'][0]
        one['tags'], one['words'] = [tables.label(p) for p in at(self.SEGMENTS, 'S2', 'no reflux.')], 'no reflux.'
        two['tags'], two['words'] = [tables.label(p) for p in at(self.SEGMENTS, 'S2', 'no reflux')], 'no reflux'
        return raw

    def checker_cells(self, evaluation):
        s = self.SEGMENTS
        return [(0, 'vein', at(s, 'S2', 'Mid thigh')), (0, 'diameter', at(s, 'S2', 'five millimeters')),
                (0, 'reflux', at(s, 'S2', 'no reflux')), (1, 'vein', at(s, 'S2', 'below knee')),
                (1, 'diameter', at(s, 'S2', 'four millimeters')), (1, 'reflux', at(s, 'S2', 'no reflux.'))]

    REFEREE = ['B', 'B']

    def test_the_act_waits_the_record_stands_first_and_each_row_signs_on_its_own_copy(self):
        from dictation import views_note
        dictation = self.walked()
        self.assertEqual(self.refused, views_note.TABLE_CHECKING_ACT)  # lane B's B6m (R14-VIEW-2): its own words
        self.assertEqual(len(self.found), 2)
        self.assertEqual(sorted(self.repinned.values()), sorted([tuple(at(self.SEGMENTS, 'S2', 'no reflux')),
                                                                 tuple(at(self.SEGMENTS, 'S2', 'no reflux.'))]))
        self.assertEqual(self.items, [])
        rows = self.signed_rows(dictation)
        self.assertIn('Vein and segment: Mid thigh; Diameter: five millimeters; Reflux: no reflux', rows)
        self.assertIn('Vein and segment: below knee; Diameter: four millimeters; Reflux: no reflux', rows)



class MarkedNoteSignedTests(SignedCase):
    """Release 4.5 (the lead's D958) END TO END: a labelled writer's answer that points to each value cell's finding and
    each leg's opener ({first, last} labels: the schema's `value` and `opener`), through lane T's stage (read and stored
    as note-answer@3 with its marks), the table check's job on run_job (its record keeping the checker's own run of each
    value cell it agreed with), lane N's review (each cell's bold run), the page's own drawing (each run in <strong>, the
    side row its heavier rule), its own read-back and Sign - the digest of the drawn note AND its runs, accepted - then the
    signed text and the coded paste (the plain words: never a run, never the digest's tail), the Word file (exactly the
    runs' words bold, the side row's cells bordered heavier) and the PDF (the runs' words in the semibold face). Made-up
    words only; nothing is sent anywhere."""
    SEGMENTS = ('Venous duplex of the right leg for reflux.',
                'Right leg. great saphenous vein at the junction it is 6.4 mm with no reflux beyond 0.5 seconds,',
                'mid thigh about 5 mm reflux up to 3 seconds with Valsalva.',
                'The common femoral and femoral veins are compressible with no reflux.',
                'Reflux in the great saphenous vein.')
    CELLS = [('S2', ('Right leg. great saphenous vein at the junction', 'it is 6.4 mm',
                     'with no reflux beyond 0.5 seconds,')),
             ('S3', ('mid thigh', 'about 5 mm', 'reflux up to 3 seconds with Valsalva.'))]
    # the writer's marks and the checker's own words for each value (and the name of each row), by row and column
    MARKS = {(0, 'vein'): 'Right leg.', (0, 'diameter'): '6.4 mm', (0, 'reflux'): 'no reflux beyond 0.5 seconds,',
             (1, 'diameter'): 'about 5 mm', (1, 'reflux'): 'up to 3 seconds with Valsalva.'}
    HEARD = {(0, 'vein'): 'great saphenous vein at the junction', (0, 'diameter'): '6.4 mm',
             (0, 'reflux'): 'no reflux beyond 0.5 seconds,', (1, 'vein'): 'mid thigh', (1, 'diameter'): 'about 5 mm',
             (1, 'reflux'): 'up to 3 seconds with Valsalva.'}
    BOLD = [['Right leg.', '6.4 mm', 'no reflux beyond 0.5 seconds'], ['', 'about 5 mm', 'up to 3 seconds with Valsalva']]

    def writer_answer(self):
        rows = []
        for number, (segment, words) in enumerate(self.CELLS):
            cells = [tables.cell(column, segment, said) for column, said in zip(('vein', 'diameter', 'reflux'), words)]
            rows.append({'cells': cells})
        raw = tables.tag({
            'template_fit': {'fits': True, 'better_template': '', 'why': ''},
            'sections': [{'section': 'study', 'items': [{'sentences': [tables.sentence('S1')]}]},
                         {'section': 'deep', 'items': [{'sentences': [tables.sentence('S4')]}]},
                         {'section': 'impression', 'items': [{'sentences': [tables.sentence('S5')]}]}],
            'facts': FACTS, 'set_aside': [],
            'tables': {'superficial': {'rows': rows}, 'perforators': {'rows': []}}}, self.SEGMENTS)

        def run(number, column):
            said = self.MARKS.get((number, column))
            if not said:
                return {'first': '', 'last': ''}
            positions = at(self.SEGMENTS, self.CELLS[number][0], said)
            return {'first': tables.label(positions[0]), 'last': tables.label(positions[-1])}
        for number, row in enumerate(raw['tables']['superficial']['rows']):
            for cell in row['cells']:
                cell['value'] = run(number, cell['column']) if cell['column'] != 'vein' else {'first': '', 'last': ''}
            row['opener'] = run(number, 'vein')
        return raw

    def checker_cells(self, evaluation):
        return [(number, column, at(self.SEGMENTS, self.CELLS[number][0], said))
                for (number, column), said in sorted(self.HEARD.items())]

    def test_the_bold_runs_are_drawn_read_back_signed_and_printed_and_never_in_the_signed_text(self):
        import hashlib
        import io

        from dictation.render import note_text
        dictation, template, detail, page, body, answer = self.walk('table')
        self.assertEqual(self.found, [])  # the two readings agree on every cell
        draft = dm.NoteDraft.objects.get(dictation=dictation, replaced_at__isnull=True)
        self.assertEqual(draft.answer['schema'], 'note-answer@3')  # the stored name does not move
        rows = [item for section in draft.answer['sections'] for item in section['items'] if item.get('row')]
        self.assertEqual([[sentence.get('value_run') is not None for sentence in row['sentences']] for row in rows],
                         [[False, True, True], [False, True, True]])
        self.assertEqual([row.get('opener_run') is not None for row in rows], [True, False])
        [record] = [edit.op for edit in dm.NoteEdit.objects.filter(draft=draft) if edit.op.get('op') == 'table_check']
        self.assertEqual(len(record['runs']), 4)  # the checker's run of each value cell it agreed with
        # the review the page drew: each cell's run; the page's Sign: the digest of the drawn note and those runs
        review = detail['review']
        lines = review['lines']
        drawn = [[cell['strong'] for cell in line['cells']] for line in lines if line['kind'] == 'row']
        self.assertEqual(drawn, [[[0, 1], [2, 3], [1, 5]], [[], [0, 2], [1, 6]]])
        runs = [[at_, column, *cell['strong']] for at_, line in enumerate(lines) if line['kind'] == 'row'
                for column, cell in enumerate(line['cells']) if cell['strong']]
        shown = '\n'.join(page['lines'])
        self.assertEqual(shown, review['shown_text'])
        expected = hashlib.sha256((shown + '\n\u0002' + json.dumps(runs, separators=(',', ':'))).encode('utf-8')).hexdigest()
        self.assertEqual(body, {'shown_sha256': expected})
        self.assertNotEqual(expected, hashlib.sha256(shown.encode('utf-8')).hexdigest())
        signature = dm.NoteSignature.objects.get(dictation=dictation)
        self.assertEqual(signature.shown_sha256, expected)
        # the signed text and the coded paste: the plain words - the shown text less its identity lines, the signature line
        signed = signature.text
        self.assertEqual(signed, '\n'.join(page['lines'][2:]) + '\n' + signed.split('\n')[-1])
        self.assertNotIn('\u0002', signed)
        link = dm.DictationLink.objects.get(dictation=dictation)
        self.assertEqual(link.revision.pasted_text, signed)
        self.assertEqual(self.signed_rows(dictation), [
            'Vein and segment: Right leg. great saphenous vein at the junction; Diameter: it is 6.4 mm; Reflux: with no '
            'reflux beyond 0.5 seconds',
            'Vein and segment: mid thigh; Diameter: about 5 mm; Reflux: reflux up to 3 seconds with Valsalva'])
        # both files, version 3: the Word file's runs bold exactly, the side row's cells bordered; the PDF's in semibold
        files = {row.fmt: row for row in dm.NoteFile.objects.filter(signature=signature)}
        self.assertEqual((files['pdf'].renderer_version, files['docx'].renderer_version), ('note-pdf@3', 'note-docx@3'))
        import docx
        word = docx.Document(io.BytesIO(self.downloaded(dictation, 'docx')))
        [table] = word.tables
        self.assertEqual([[''.join(run.text for paragraph in cell.paragraphs for run in paragraph.runs if run.bold)
                           for cell in row.cells] for row in table.rows[1:]], self.BOLD)
        self.assertEqual([[cell.text for cell in row.cells] for row in table.rows[1:]], [
            ['Right leg. great saphenous vein at the junction', 'it is 6.4 mm', 'with no reflux beyond 0.5 seconds'],
            ['mid thigh', 'about 5 mm', 'reflux up to 3 seconds with Valsalva']])
        borders = [[cell._tc.tcPr.find('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}tcBorders')
                    is not None for cell in row.cells] for row in table.rows[1:]]
        self.assertEqual(borders, [[True] * 3, [False] * 3])
        from pypdf import PdfReader
        chunks = []
        for pdf_page in PdfReader(io.BytesIO(self.downloaded(dictation, 'pdf'))).pages:
            pdf_page.extract_text(visitor_text=lambda text, cm, tm, font, size: chunks.append(
                (text.strip(), str(font.get('/BaseFont')) if font else '')) if text.strip() else None)
        semi = {word for text, font in chunks if font.endswith('-SemiBold') for word in text.split()}
        regular = {word for text, font in chunks if font.endswith('-Regular') for word in text.split()}
        for word in ('6.4', 'about', 'Valsalva', '0.5', 'beyond'):
            self.assertIn(word, semi, word)
            self.assertNotIn(word, regular, word)
        self.assertIn('junction', regular)
        self.assertEqual(note_text.VERSION, 'note-text@2')

    def test_load_prints_a_note_over_the_cap_by_its_bold_alone_plain_and_opens_its_item_only_if_plain_is_over(self):
        """compose.load's own page-cap step on a marked note in review (the Dictation refutation's refute:false-green,
        LOW: no test held it - a mutant of load dropping the plain fallback put a must-act too_long item on a note that
        fits plain, and every test stayed green), lane R's page count (compose._over_cap) stood in for: over the cap only
        while it prints bold - the note load gives prints plain, its digest the shown text's own, and opens no item, and
        the review the page is served draws no bold; over it plain too - plain, and its too_long item; within it - the
        bold, no item."""
        import hashlib
        from unittest import mock
        dictation, _template = self.replayed('table')
        marked = compose.load(dictation).evaluation
        self.assertGreater(marked.strong_count, 0)
        self.assertNotIn('too_long', [item['kind'] for item in marked.open])
        bold_only = mock.patch.object(compose, '_over_cap', side_effect=lambda d, dr, ev, n, a: ev.strong_count > 0)
        with bold_only:
            loaded = compose.load(dictation).evaluation
        self.assertEqual((loaded.marks_off, loaded.strong_count), (True, 0))
        self.assertNotIn('too_long', [item['kind'] for item in loaded.open])
        self.assertEqual(loaded.text, marked.text)
        self.assertEqual(loaded.sha256, hashlib.sha256(loaded.text.encode('utf-8')).hexdigest())
        with bold_only:
            review = self.detail(dictation)['review']
        self.assertFalse(any(cell['strong'] for line in review['lines'] if line['kind'] == 'row' for cell in line['cells']))
        self.assertEqual(review['shown_sha256'], hashlib.sha256(review['shown_text'].encode('utf-8')).hexdigest())
        self.assertNotIn('too_long', [item['kind'] for item in review['items']])
        with mock.patch.object(compose, '_over_cap', return_value=True):
            over = compose.load(dictation).evaluation
        self.assertEqual((over.marks_off, over.strong_count), (True, 0))
        self.assertEqual([item['kind'] for item in over.open].count('too_long'), 1)
        with mock.patch.object(compose, '_over_cap', return_value=False):
            within = compose.load(dictation).evaluation
        self.assertEqual((within.marks_off, within.strong_count), (False, marked.strong_count))
        self.assertNotIn('too_long', [item['kind'] for item in within.open])

    def test_a_page_of_release_4_4_left_open_is_told_to_reload_and_never_signs_or_meets_changed(self):
        """The Dictation refutation's refute:signing (LOW): release 4.4's page (the build of 2026-12-09) signs the shown
        text's own sha256 and never reads a cell's `strong`, so on a marked note - whose digest holds its runs - its every
        Sign was answered CHANGED until a reload by hand, the build it named being this release's too. Release 4.5 named
        the build of 2026-12-16 (studio.client_contract, every copy moved as the page-warnings branch moved it, 312a36c1f),
        release 4.7 the build of 2026-12-18 (the quote check) and the anesthesia build a later one (its surfaces, kept
        over release 4.7's by the merge), so a page of an earlier build - here the installed one, RELEASE_1_BUILD - has
        its Sign of the plain digest answered client_outdated before any view runs, and nothing is signed or written;
        this release's own build reaches the view (its refusal is the view's own, never client_outdated)."""
        import hashlib

        from studio import client_contract
        from tests.test_cux_client_contract import RELEASE_1_BUILD  # the build before this one, the installed one
        dictation, _template = self.replayed('table')
        review = self.detail(dictation)['review']
        self.assertTrue(any(cell['strong'] for line in review['lines'] if line['kind'] == 'row' for cell in line['cells']))
        plain = hashlib.sha256(review['shown_text'].encode('utf-8')).hexdigest()  # what release 4.4's page sends
        self.assertNotEqual(plain, review['shown_sha256'])  # a marked note: its digest holds its runs
        edits = dm.NoteEdit.objects.filter(draft__dictation=dictation).count()
        sign = f'/api/dictations/{dictation.pk}/sign'
        stale = self.client.post(sign, data=json.dumps({'shown_sha256': plain}), content_type='application/json',
                                 **{client_contract.WSGI_KEY: RELEASE_1_BUILD})
        self.assertEqual((stale.status_code, stale.json()), (409, client_contract.OUTDATED))
        self.assertNotEqual(RELEASE_1_BUILD, client_contract.VERSION)
        self.assertFalse(dm.NoteSignature.objects.filter(dictation=dictation).exists(), 'nothing signed')
        self.assertEqual(dm.NoteEdit.objects.filter(draft__dictation=dictation).count(), edits, 'nothing written')
        self.assertEqual(dm.Dictation.objects.get(pk=dictation.pk).state, dm.Dictation.REVIEW)
        # the control: the same request naming this release's build is read by the Sign view, which refuses it its own way
        current = self.client.post(sign, data=json.dumps({'shown_sha256': plain}), content_type='application/json',
                                   **{client_contract.WSGI_KEY: client_contract.VERSION})
        self.assertEqual(current.status_code, 409, current.content[:300])
        self.assertNotEqual(current.json().get('error_code'), 'client_outdated')
        self.assertIn(current.json()['details'].get('refusal'), ('open', 'check_lines', 'changed'))
        self.assertFalse(dm.NoteSignature.objects.filter(dictation=dictation).exists())
