"""One recorded visit on its whole road, from its start to the practice's export: the page's requests, the speech stage, the
agents' steps, the signature and the hand-off to coding as they stand together, with stand-ins for the two paid services.
What each part does alone, its own module proves (test_dictation_visit, _visit_speech, _visit_note)."""
import json
import uuid
from unittest import mock

from dictation import export
from dictation import models as dm
from dictation.agents import visit_words
from dictation.speech import client, fake
from studio import record_bundle

from . import dictation_agent_support as das
from . import dictation_speech_support as dss
from . import dictation_support as ds
from .test_dictation_api import answer_problems
from .test_dictation_review import ReviewCase
from .test_dictation_visit import scanned, visit_body

LATER = 'One more thing, doctor.'  # what the doctor and the patient say in each of the two parts after the first


class WholeVisitTests(ReviewCase):
    def answer(self, response, name, status=200) -> dict:
        self.assertEqual(response.status_code, status, response.content[:400])
        body = response.json()
        self.assertEqual(answer_problems(body, name), [], name)
        return body

    def recorded(self):
        """A visit of three takes in four pieces: 20 s, then 6 s after a pause of 75 s, then 7 s after 8 lost ones."""
        begun = visit_body(template_id=ds.VISIT_KIND.id, template_version=ds.VISIT_KIND.version)
        started = self.answer(self.client.post('/api/dictations', json.dumps(begun), content_type='application/json'),
                              'start', 201)
        made = dm.Dictation.objects.get(pk=started['id'])
        long, after_pause, after_loss = dss.noise(20), dss.noise(6, seed=2), dss.noise(7, seed=3)
        pieces = [(long[:480_000], ''), (long[480_000:], None), (after_pause, 'paused:75'), (after_loss, 'lost:8')]
        for index, (sound, gap) in enumerate(pieces, 1):  # None: the piece goes on with the take before it
            begins = {} if gap is None else {
                'HTTP_X_DICTATION_PRESSES': '0', 'HTTP_X_DICTATION_PREROLLS': '0', 'HTTP_X_DICTATION_GAP': gap}
            self.answer(self.client.post(
                f'/api/dictations/{made.pk}/segments', sound, content_type='application/octet-stream',
                HTTP_X_DICTATION_SEGMENT=str(index), HTTP_X_DICTATION_KEY=str(uuid.uuid4()),
                HTTP_X_DICTATION_START=str(made.client_key), **begins), 'segments', 201)
        return made, [sound for sound, _gap in pieces]

    def test_a_visit_from_its_start_to_the_export(self):
        made, sounds = self.recorded()
        path = f'/api/dictations/{made.pk}'
        now = self.answer(self.client.get(path), 'detail')
        self.assertEqual((now['state'], now['audio'], now['times']['last_sound_ago'] in range(60)), ('recording', None, True))
        self.answer(self.client.post(
            f'{path}/finish', json.dumps({'segment_count': 4, 'byte_total': sum(map(len, sounds))}),
            content_type='application/json', HTTP_X_DICTATION_CAPTURE='0,0',
            HTTP_X_DICTATION_START=str(made.client_key)), 'finish')
        heard = dss.InTurn(fake.load_script('visit_short'), fake.script_of_lines([(1, LATER), (0, 'Yes?')]))
        with mock.patch.object(client, 'engine', return_value=heard), \
                das.answering({das.WRITE: [das.VISIT_NOTE], das.CHECK: [das.NOTHING_WRONG]}) as sender:
            self.assertEqual(das.loop(), [(step, 'succeeded') for step in ('transcribe', 'write_note', 'check_note')])

        shown, said = self.answer(self.client.get(path), 'detail'), self.answer(self.client.get(f'{path}/words'), 'words')
        breaks = [{'why': 'paused', 'after': 22, 'at_ms': 20_000, 'seconds': 75},
                  {'why': 'lost', 'after': 24, 'at_ms': 26_000, 'seconds': 8}]
        self.assertEqual((shown['state'], shown['transcript']['breaks'], said['breaks']), ('review', breaks, breaks))
        self.assertEqual([line['text'] for line in said['lines']][-4:], [LATER, 'Yes?'] * 2)
        self.assertEqual(len({line['voice'] for line in said['lines']}), 7)  # each take numbers its own voices
        self.assertEqual(shown['transcript']['machine_sha256'], said['machine_sha256'])
        self.assertEqual([hit['match'] for hit in scanned(shown, *(line['text'] for line in said['lines']))],
                         ['dictation-review@1'])  # the schema's name, in every review today: no line of the talk
        self.assertEqual(shown['audio'], {'parts': 4, 'bytes': sum(map(len, sounds)), 'ms': 33_000})
        for part, sound in enumerate(sounds):
            answer = self.client.get(f'{path}/audio?part={part}')
            self.assertEqual((answer.status_code, answer.content == sound), (200, True), part)
        self.assertEqual([step for step, _request in sender.sent], [das.WRITE, das.CHECK])
        stops = [visit_words.broken(one) for one in breaks]
        for step, request in sender.sent:  # each is given every line, and each break once, where it stands
            words = json.dumps(request, ensure_ascii=False)
            self.assertEqual([words.count(one) for one in (LATER, *stops)], [2, 1, 1], step)
            self.assertLess(words.index(stops[0]), words.index(LATER))

        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.sign(made).status_code, 200)
        self.answer(self.client.get(path), 'detail')
        signature = dm.NoteSignature.objects.get(dictation=made)
        files = dict(export.files(signature))
        talk = files['conversation-by-machine.txt'].decode()
        self.assertEqual([talk.count(one) for one in (LATER, 'The recording was paused here for 1 minute.',
                                                      'Nothing was recorded here for 8 seconds.')], [2, 1, 1])
        self.assertNotIn('confirmed-words.txt', files)
        self.assertEqual({key: export.record(signature)[key] for key in ('recorded_as', 'agreed_words')},
                         {'recorded_as': 'visit', 'agreed_words': made.agreed_words})
        revision = signature.link.revision
        coded = json.dumps(record_bundle.record_json(revision.encounter, self.membership), default=str)
        self.assertEqual((LATER in revision.pasted_text, LATER in coded, '"recorded_as": "visit"' in coded),
                         (False, False, True))
