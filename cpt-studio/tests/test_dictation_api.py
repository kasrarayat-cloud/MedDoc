"""Dictation Studio's API (lane A; DS-10, DS-D-36, DS-D-41; revision 5's V1-D-15, V1-D-22): the contract file holds every
route, answer and sentence; a dictation answers only the doctor who started it (another practice's and another doctor's
are the missing dictation's 404, with a refused row; a viewer, an automated agent and a closed practice meet the gate's
unknown URL); an old build gets 409; a planted string sent through every act (a typed identity field, a transcript fix, a
typed name) is found in no act's answer and in no record, and reaches the page only through the recorded reads; a
Discard is refused while a transcription run is reserved or sending, writing nothing. Synthetic data only.

This module also holds the helpers lane A's other test modules import (doctor_client, FakeStore, DictationCase and the
fixtures): helpers and a mixin only, so no test runs twice.
"""
from __future__ import annotations

import hashlib
import json
import secrets
import struct
import uuid
from pathlib import Path
from unittest import mock

from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import URLPattern

from dictation import access, audio_store, compose, library, reads, sweeps, visit
from dictation import models as dm
from dictation import views
from studio import client_contract, models, read_audit
from tests import dictation_support as ds
from tests.dictation_support import doctor_client
from tests.support import rounds as r

ROOT = Path(__file__).resolve().parent.parent
CONTRACT = json.loads((ROOT / 'ops' / 'verification' / 'dictation-contract.json').read_text(encoding='utf-8'))
REQUEST_ID = '0123456789abcdef0123456789abcdef'
CANARY = 'ZZCANARYZZ'
COLONOSCOPY, EGD = ({'id': kind.id, 'version': kind.version, 'sha256': kind.sha256, 'title': kind.name}
                    for kind in map(library.find, ('gastroenterology.colonoscopy', 'gastroenterology.upper_endoscopy')))
REVIEW_MARK = 'synthetic review payload'
NOT_FOUND = {'error': 'Not found.'}
REAL_DISCARD = sweeps.discard  # lane F2's own Discard (DictationCase records a stand-in in its place)


def sha(data) -> str:
    return hashlib.sha256(data.encode('utf-8') if isinstance(data, str) else data).hexdigest()


def typed(**changes) -> dict:
    """The six typed fields as the page sends them (V1-D-3), synthetic."""
    return {**ds.TYPED, **changes}


def start_body(**changes) -> dict:
    body = {'client_key': str(uuid.uuid4()), 'template_id': COLONOSCOPY['id'], 'template_version': 1,
            'typed': typed(), 'synthetic_attestation': True}
    body.update(changes)
    return body


def pcm(samples: int, seed: int = 1) -> bytes:
    """``samples`` of synthetic 16-bit PCM (a sawtooth: no voice)."""
    return b''.join(struct.pack('<h', ((i * 37 + seed * 101) % 2000) - 1000) for i in range(samples))


def wav_bytes(samples: int, seed: int = 3) -> bytes:
    """A 16 kHz mono 16-bit WAV of ``samples`` samples, written as the standard library's wave module writes one."""
    import io
    import wave
    out = io.BytesIO()
    with wave.open(out, 'wb') as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(16000)
        handle.writeframes(pcm(samples, seed))
    return out.getvalue()


class FakeStore:
    """dictation.audio_store's contract kept in memory, for the routes' own logic (lane F's store is the contract stub
    until F1's head is merged; tests/test_dictation_reads.py runs the real store, sealed and plain, for the recording and
    both files): store_* keep the bytes under a fresh 48-hex name and answer StoredFile(name, sha256, size); read_*
    answer them, refusing a name it never stored or a sha256 that does not match. Every write is listed, so a refusal can
    be shown to store nothing."""

    NAMES = ('store_segment', 'read_segment', 'store_wav', 'read_wav', 'store_note_file', 'read_note_file')

    def __init__(self):
        self.files, self.writes = {}, []

    def _store(self, dictation, data, suffix):
        name = secrets.token_hex(24) + suffix
        self.files[(str(dictation.pk), name)] = bytes(data)
        self.writes.append(name)
        return audio_store.StoredFile(name=name, sha256=sha(bytes(data)), size=len(data))

    def store_segment(self, dictation, data):
        return self._store(dictation, data, audio_store.SEGMENT)

    def store_wav(self, dictation, data):
        return self._store(dictation, data, audio_store.WAV)

    def store_note_file(self, dictation, fmt, data):
        return self._store(dictation, data, f'.{fmt}')

    def _read(self, dictation, name, sha256):
        data = self.files.get((str(dictation.pk), name))
        if data is None or sha(data) != sha256:
            raise audio_store.StoreRefused('The stored file could not be read.')
        return data

    read_segment = read_wav = read_note_file = _read

    def install(self, case):
        for name in self.NAMES:
            patcher = mock.patch.object(audio_store, name, getattr(self, name))
            patcher.start()
            case.addCleanup(patcher.stop)
        return self


def review_payload(dictation):
    """A stand-in for dictation.compose.review_payload: a fixed mark and the dictation's id."""
    return {'mark': REVIEW_MARK, 'dictation': str(dictation.pk)}


def machine_transcript(dictation, text, *, start_ms=0, state=dm.Dictation.TRANSCRIBED):
    """A machine transcript as lane W stores one (its words with whole-millisecond times, a spacing between them), and
    the dictation moved to ``state``."""
    run = ds.speech_run(dictation)
    words, at = [], start_ms
    for index, token in enumerate(text.split()):
        if index:
            words.append({'text': ' ', 'start_ms': at, 'end_ms': at, 'type': 'spacing'})
        words.append({'text': token, 'start_ms': at, 'end_ms': at + 300, 'type': 'word'})
        at += 400
    version = dm.TranscriptVersion.objects.create(dictation=dictation, kind=dm.TranscriptVersion.MACHINE, run=run,
                                                  text=text, words=words, segments=[], sha256=sha(text + 'machine'))
    dm.Dictation.objects.filter(pk=dictation.pk).update(state=state)
    dictation.refresh_from_db()
    return version


def with_wav(store, dictation, samples=16000):
    """The dictation's one WAV, stored through ``store`` (FakeStore or the real audio_store) and named on its row."""
    data = wav_bytes(samples)
    saved = store.store_wav(dictation, data)
    dm.Dictation.objects.filter(pk=dictation.pk).update(wav_name=saved.name, wav_sha256=saved.sha256,
                                                      wav_size=saved.size, audio_ms=samples // 16)
    dictation.refresh_from_db()
    return data


def with_files(store, dictation):
    """A signed dictation's two files, stored through ``store`` with their NoteFile rows: {fmt: the bytes}."""
    signature = dictation.signature
    made = {}
    for fmt, data in ((dm.NoteFile.PDF, b'%PDF-1.4 synthetic signed note ' + uuid.uuid4().bytes),
                      (dm.NoteFile.DOCX, b'PK\x03\x04 synthetic signed note ' + uuid.uuid4().bytes)):
        saved = store.store_note_file(dictation, fmt, data)
        dm.NoteFile.objects.create(signature=signature, fmt=fmt, stored_name=saved.name,
                                   download_name=f'QuillMD-note-DS-SYNTH-v1.{fmt}', sha256=saved.sha256,
                                   size=saved.size, renderer_version='synthetic@1')
        made[fmt] = data
    return made


def contract_route(name) -> dict:
    return next(route for route in CONTRACT['routes'] if route['name'] == name)


def shape_problems(answer, node) -> list:
    """The differences between ``answer`` and a contract node, read with ops/scan_customer.py's own reader."""
    return r.scan_customer().shape_problems(answer, node, types=CONTRACT['types'])


def answer_problems(answer, route_name) -> list:
    return shape_problems(answer, {'keys': contract_route(route_name)['answer']['keys']})


@override_settings(DICTATION='on', FILES_ENCRYPTION='off', FILES_KEK_FILE='')
class DictationCase(TestCase):
    """A switched-on synthetic practice, its dictating reviewer (with a name to print) signed in, a stand-in for the
    review payload, a recorder for the sweeps' Discard and the in-memory store."""

    def setUp(self):
        super().setUp()
        self.ws = ds.practice('Synthetic Endoscopy Partners')
        self.user, self.membership = ds.reviewer(self.ws)
        self.client = doctor_client(self.user)
        self.store = FakeStore().install(self)
        self.enterContext(mock.patch.object(compose, 'review_payload', review_payload))
        self.discarded = []
        patcher = mock.patch.object(sweeps, 'discard', side_effect=self._discard)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _discard(self, dictation, by):
        self.discarded.append((dictation.pk, by.pk))
        return {'sends': [['speech', '2026-12-02', 5, True]]}

    def post_json(self, path, body, client=None, **extra):
        return (client or self.client).post(path, json.dumps(body), content_type='application/json', **extra)

    def segment(self, dictation, index, data, *, key=None, client=None, start=None, **headers):
        # the content type is named on an empty body too, as a browser names it (Django's test client drops it there);
        # the start key the page names on every upload (PAGE-1 of the review repair): the dictation's own unless given
        meta = {'HTTP_X_DICTATION_SEGMENT': str(index), 'HTTP_X_DICTATION_KEY': str(uuid.uuid4()) if key is None else key,
                'CONTENT_TYPE': 'application/octet-stream',
                'HTTP_X_DICTATION_START': str(dictation.client_key) if start is None else start}
        meta.update({f'HTTP_{name.upper().replace("-", "_")}': value for name, value in headers.items()})
        return (client or self.client).post(f'/api/dictations/{dictation.pk}/segments', data,
                                            content_type='application/octet-stream', **meta)

    def finish(self, dictation, count, total, capture='0,0', client=None, start=None):
        return self.post_json(f'/api/dictations/{dictation.pk}/finish', {'segment_count': count, 'byte_total': total},
                              client=client, HTTP_X_DICTATION_CAPTURE=capture,
                              HTTP_X_DICTATION_START=str(dictation.client_key) if start is None else start)

    def records(self, **filters):
        return list(models.AccessRecord.objects.filter(**filters).order_by('created_at', 'pk'))

    def assertRefusedWith(self, response, status, sentence_name):
        self.assertEqual(response.status_code, status, response.content[:300])
        self.assertEqual(response.json(), {'error': views.SENTENCES[sentence_name], 'details': {}})


class ContractTests(DictationCase):
    """ops/verification/dictation-contract.json is what the server does: its routes are dictation/urls.py's, its
    sentences views.SENTENCES, every route of the URLconf is behind the gate, and each route allows exactly the methods
    the contract names."""

    def test_the_contract_lists_exactly_the_urlconfs_routes_and_views(self):
        from dictation import urls
        routed = set()
        for pattern in urls.urlpatterns:
            self.assertIsInstance(pattern, URLPattern)
            view = pattern.callback
            while hasattr(view, '__wrapped__'):
                view = view.__wrapped__
            routed.add((str(pattern.pattern), f'{view.__module__}.{view.__qualname__}'))
            self.assertTrue(getattr(pattern.callback, access.GATE_MARK, False), str(pattern.pattern))  # the gate, outermost
        listed = {(route['path'].split('?')[0].lstrip('/').replace('<id>', '<uuid:dictation_id>'), route['view'])
                  for route in CONTRACT['routes']}
        listed.add((CONTRACT['page']['path'].lstrip('/'), CONTRACT['page']['view']))
        self.assertEqual(routed, listed)

    def test_every_sentence_is_the_one_the_server_answers(self):
        self.assertEqual(CONTRACT['sentences'], views.SENTENCES)
        self.assertEqual(CONTRACT['errors']['zone_unavailable']['answer']['error'], views.SENTENCES['zone_unavailable'])
        self.assertEqual(CONTRACT['errors']['not_recorded']['answer']['error'], read_audit.NOT_RECORDED)
        for route in CONTRACT['routes']:
            for status, name in route.get('refusals', []):
                with self.subTest(route=route['name'], refusal=name):
                    self.assertIn(name, views.SENTENCES)
                    self.assertIn(status, (400, 403, 409, 413, 429, 503))

    def test_the_capture_headers_patterns_are_the_servers(self):
        headers = CONTRACT['capture_headers']
        self.assertEqual(headers['X-Dictation-Segment']['pattern'], f'^{views._SEGMENT_INDEX.pattern}$')
        self.assertEqual(headers['X-Dictation-Capture']['pattern'], f'^{views._CAPTURE.pattern}$')
        self.assertEqual(headers['X-Dictation-Gap']['pattern'], f'^{views._GAP.pattern}$')
        self.assertEqual(contract_route('segments')['request']['visit_headers'], ['X-Dictation-Gap'])
        for name in views.OFFSET_HEADERS:
            self.assertEqual(headers[name]['pattern'], f'^{views._OFFSETS.pattern}$', name)
        self.assertEqual(CONTRACT['limits']['segment_bytes'], views.SEGMENT_MAX_BYTES)
        self.assertEqual(CONTRACT['limits']['recording_pieces'], f"{visit.DICTATION_PIECES} segments, a visit's "
                                                                 f'{visit.VISIT_PIECES} (dictation.visit.max_pieces)')
        self.assertEqual(CONTRACT['limits']['audio_part_bytes'], views.AUDIO_PART_BYTES)
        self.assertEqual(CONTRACT['limits']['list_rows'], views.LIST_ROWS)
        self.assertEqual(CONTRACT['limits']['transcript_chars'], views.TRANSCRIPT_CHARS)
        self.assertEqual(CONTRACT['limits']['print_name_chars'], views.PRINT_NAME_CHARS)
        self.assertEqual(CONTRACT['limits']['typed_field_chars'], views.TYPED_TEXT_CHARS)
        self.assertEqual(set(CONTRACT['types']['typed']['keys']), set(views.TYPED_FIELDS))
        self.assertEqual(set(CONTRACT['read_kinds']), {read_audit.DICTATION_LIST, read_audit.DICTATION_DETAIL,
                                                       read_audit.DICTATION_AUDIO, read_audit.DICTATION_FILE})

    def test_each_route_allows_only_the_contracts_methods(self):
        dictation = ds.dictation(self.membership)
        by_path = {}
        for route in CONTRACT['routes']:
            path = route['path'].split('?')[0].replace('<id>', str(dictation.pk))
            by_path.setdefault(path, set()).add(route['method'])
        for path, allowed in by_path.items():
            for method in ('GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'HEAD'):
                if method in allowed:
                    continue
                with self.subTest(path=path, method=method):
                    response = getattr(self.client, method.lower())(path)
                    self.assertEqual(response.status_code, 405)

    def test_the_audit_events_lane_a_writes_are_the_contracts(self):
        source = (ROOT / 'dictation' / 'views.py').read_text(encoding='utf-8')
        import re
        written = set(re.findall(r"audit\.record\([^,]+, '(dictation\.[a-z_]+)'", source))
        listed = {name for name, entry in CONTRACT['audit_events'].items() if entry['writer'] == 'A'}
        self.assertEqual(written, listed)
        from studio import console
        for name in CONTRACT['audit_events']:
            self.assertIn(name, console.EVENT_LABELS, name)

    def test_an_auto_starts_body_is_the_contracts_and_the_server_takes_it(self):
        """The Automatic start's body (the start's request_auto) is exactly what the page sends - the start's own keys less
        the type, and auto - and the server takes exactly it."""
        route = contract_route('start')
        self.assertEqual(list(route['request_auto']['keys']),
                         ['client_key', 'auto', 'typed', 'synthetic_attestation', 'mic_settings', 'recorded_as',
                          'everyone_agreed'])
        self.assertEqual(route['request_auto']['content_type'], 'application/json')
        needed = {key for key, about in route['request_auto']['keys'].items() if not about.startswith('optional')}
        self.assertEqual(needed, {'client_key', 'auto', 'typed', 'synthetic_attestation'})
        self.assertEqual({'template_id', 'template_version'} - set(route['request']['keys']), set())
        body = {'client_key': str(uuid.uuid4()), 'auto': True, 'typed': typed(), 'synthetic_attestation': True,
                'mic_settings': {'sampleRate': 48000, 'channelCount': 1}}
        self.assertEqual(set(body), needed | {'mic_settings'})
        response = self.post_json('/api/dictations', body)
        self.assertEqual(response.status_code, 201, response.content[:300])
        self.assertEqual(answer_problems(response.json(), 'start'), [])
        made = dm.Dictation.objects.get(pk=response.json()['id'])
        self.assertEqual((made.choose_mode, made.template_id, made.template_version), (dm.Dictation.AUTO, '', 0))

    def test_every_event_the_agents_steps_write_is_the_contracts(self):
        import re
        source = (ROOT / 'dictation' / 'agents' / 'steps.py').read_text(encoding='utf-8')
        listed = {name for name, entry in CONTRACT['audit_events'].items() if entry['writer'] == 'T'}
        self.assertEqual(set(re.findall(r"'(dictation\.(?:note|type)_[a-z_]+)'", source)), listed)


class ScopeTests(DictationCase):
    """DS-D-36: every route that names a dictation answers only the doctor who started it."""

    def setUp(self):
        super().setUp()
        self.unsigned = ds.dictation(self.membership, state=dm.Dictation.REVIEW)
        with_wav(self.store, self.unsigned)
        self.signed = ds.dictation(self.membership, state=dm.Dictation.SIGNED)
        with_wav(self.store, self.signed)
        with_files(self.store, self.signed)
        self.other_ws = ds.practice('Synthetic Other Practice')
        self.other_user, self.other_membership = ds.reviewer(self.other_ws)
        self.foreign = ds.dictation(self.other_membership, state=dm.Dictation.REVIEW)
        self.colleague, _ = ds.reviewer(self.ws, name_to_print='Dr Colleague Synthetic')

    def reads(self, dictation):
        return ((f'/api/dictations/{dictation.pk}', read_audit.DICTATION_DETAIL),
                (f'/api/dictations/{dictation.pk}/words', read_audit.DICTATION_DETAIL),
                (f'/api/dictations/{dictation.pk}/audio?part=0', read_audit.DICTATION_AUDIO),
                (f'/api/dictations/{dictation.pk}/files/pdf', read_audit.DICTATION_FILE),
                (f'/api/dictations/{dictation.pk}/files/docx', read_audit.DICTATION_FILE))

    def acts(self, dictation):
        return (('segments', lambda client: self.segment(dictation, 1, pcm(100), client=client)),
                ('finish', lambda client: self.finish(dictation, 1, 200, client=client)),
                ('transcript', lambda client: self.post_json(f'/api/dictations/{dictation.pk}/transcript',
                                                             {'text': 'words', 'machine_sha256': '0' * 64},
                                                             client=client)),
                ('discard', lambda client: client.post(f'/api/dictations/{dictation.pk}/discard')))

    def test_another_practices_dictation_is_the_missing_ones_404_with_a_refused_row_on_every_route(self):
        missing = uuid.uuid4()
        writes_before, events_before = len(self.store.writes), models.AuditEvent.objects.count()
        for path, kind in self.reads(self.foreign):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual((response.status_code, response.json()), (404, NOT_FOUND))
                absent = self.client.get(path.replace(str(self.foreign.pk), str(missing)))
                self.assertEqual((absent.status_code, absent.json()), (404, NOT_FOUND))
        for route, act in self.acts(self.foreign):
            with self.subTest(route=route):
                response = act(self.client)
                self.assertEqual((response.status_code, response.json()), (404, NOT_FOUND))
        refused = self.records(outcome=read_audit.REFUSED, filters__dictation=str(self.foreign.pk))
        self.assertEqual(sorted(row.view for row in refused),
                         sorted([read_audit.DICTATION_DETAIL, read_audit.DICTATION_AUDIO, read_audit.DICTATION_FILE,
                                 read_audit.DICTATION_FILE] + [read_audit.DICTATION_DETAIL] * 5))
        self.assertEqual({row.workspace_id for row in refused}, {self.other_ws.pk})
        self.assertEqual(sorted(row.filters.get('route', '') for row in refused if row.filters.get('route')),
                         ['discard', 'finish', 'segments', 'transcript', 'words'])
        self.assertEqual(self.records(outcome=read_audit.SERVED), [])
        self.assertEqual(self.records(filters__dictation=str(missing)), [])  # a missing id has nothing to name
        # nothing of the other practice's dictation changed, and nothing was stored or discarded
        self.foreign.refresh_from_db()
        self.assertEqual((self.foreign.state, self.foreign.finished_at is not None), (dm.Dictation.REVIEW, True))
        self.assertEqual((len(self.store.writes), self.discarded), (writes_before, []))
        self.assertEqual(models.AuditEvent.objects.count(), events_before)
        self.assertFalse(dm.AudioSegment.objects.filter(dictation=self.foreign).exists())

    def test_another_doctor_of_the_practice_gets_the_404_with_a_refused_row_on_each_read_signed_or_not(self):
        colleague = doctor_client(self.colleague)
        for dictation in (self.unsigned, self.signed):
            for path, kind in self.reads(dictation):
                with self.subTest(dictation=dictation.state, path=path):
                    response = colleague.get(path)
                    self.assertEqual((response.status_code, response.json()), (404, NOT_FOUND))
            for route, act in self.acts(dictation):
                with self.subTest(dictation=dictation.state, route=route):
                    self.assertEqual(act(colleague).status_code, 404)
        refused = self.records(outcome=read_audit.REFUSED)
        self.assertEqual(len(refused), 2 * (5 + 4))
        self.assertEqual({row.actor_id for row in refused}, {self.colleague.pk})
        self.assertEqual({row.workspace_id for row in refused}, {self.ws.pk})
        self.assertEqual(self.records(outcome=read_audit.SERVED), [])
        self.assertEqual(self.discarded, [])
        # the doctor himself is served each of them
        for dictation in (self.unsigned, self.signed):
            self.assertEqual(self.client.get(f'/api/dictations/{dictation.pk}').status_code, 200)
            self.assertEqual(self.client.get(f'/api/dictations/{dictation.pk}/audio?part=0').status_code, 200)
        for fmt in ('pdf', 'docx'):
            self.assertEqual(self.client.get(f'/api/dictations/{self.signed.pk}/files/{fmt}').status_code, 200)

    def test_a_viewer_an_agent_and_a_closed_practice_meet_the_unknown_url_and_write_nothing(self):
        _, viewer_membership = ds.viewer(self.ws)
        agent_user, _ = ds.agent(self.ws)
        closed = ds.practice('Synthetic Closed Practice')
        closed_user, closed_membership = ds.reviewer(closed)
        closed_dictation = ds.dictation(closed_membership)
        closed.closed_at = closed_dictation.created_at
        closed.save(update_fields=['closed_at'])
        unknown = doctor_client(self.user).get('/dictationx/')
        for who, client, dictation in (('viewer', doctor_client(viewer_membership.user), self.unsigned),
                                       ('agent', doctor_client(agent_user), self.signed),
                                       ('closed', doctor_client(closed_user), closed_dictation)):
            paths = [path for path, _ in self.reads(dictation)] + ['/api/dictations', '/dictation/']
            for path in paths:
                with self.subTest(who=who, path=path):
                    response = client.get(path)
                    self.assertEqual((response.status_code, response.content), (404, unknown.content))
                    self.assertNotIn('application/json', response.get('Content-Type', ''))
            for route, act in self.acts(dictation):
                with self.subTest(who=who, route=route):
                    response = act(client)
                    self.assertEqual((response.status_code, response.content), (404, unknown.content))
            response = self.post_json('/api/dictation-print-name', {'name': 'Dr Someone Synthetic'}, client=client)
            self.assertEqual((response.status_code, response.content), (404, unknown.content))
        self.assertEqual(self.records(), [])
        self.assertFalse(dm.PrintName.objects.filter(membership=viewer_membership).exists())

    def outdated(self):
        client = doctor_client(self.user)
        client.defaults[client_contract.WSGI_KEY] = 'customer-2000-01-01'
        return client

    def test_an_old_build_gets_409_on_every_route_the_contract_holds_and_on_no_other(self):
        outdated, outside = self.outdated(), []
        for route in CONTRACT['routes']:
            path = route['path'].replace('<id>', str(self.signed.pk)).replace('<n>', '0')
            with self.subTest(route=route['name']):
                response = outdated.get(path) if route['method'] == 'GET' else self.post_json(path, {}, client=outdated)
                if route['contract']:
                    self.assertEqual((response.status_code, response.json()['error_code']), (409, 'client_outdated'))
                    continue
                outside.append(f"{route['method']} {route['path']}")
                if route['method'] == 'GET':
                    self.assertEqual(response.status_code, 200)  # a download sends no header of the page's
                else:
                    self.assertNotIn('error_code', response.json())
        self.assertEqual(sorted(outside), sorted(CONTRACT['client_contract']['outside_the_contract']))
        self.assertEqual(dm.Dictation.objects.filter(author=self.user).count(), 2)

    def test_a_page_loaded_before_an_update_still_brings_its_recording_home(self):
        outdated, running = self.outdated(), ds.dictation(self.membership)
        self.assertEqual(self.segment(running, 1, pcm(1600), client=outdated).status_code, 201)
        finished = self.finish(running, 1, 3200, client=outdated)
        self.assertEqual((finished.status_code, finished.json()['state']), (200, dm.Dictation.TRANSCRIBING))


class CanaryTests(DictationCase):
    """DS-D-41: a planted string through every act - a typed identity field at start, a transcript fix, a typed name to
    print - is found in no act's answer and in no record, and reaches the page only through the recorded reads."""

    def test_the_planted_string_reaches_only_the_recorded_reads(self):
        answers = []

        def act(response, status):
            self.assertEqual(response.status_code, status, response.content[:300])
            answers.append(response.content.decode('utf-8'))
            return response.json()

        act(self.post_json('/api/dictation-print-name', {'name': f'Dr {CANARY} Synthetic'}), 200)
        started = act(self.post_json('/api/dictations', start_body(typed=typed(patient=f'{CANARY} Patient',
                                                                               referring_clinician=f'Dr {CANARY}'))), 201)
        dictation = dm.Dictation.objects.get(pk=started['id'])
        first, second = pcm(800), pcm(600, seed=2)
        act(self.segment(dictation, 1, first, x_dictation_presses='0', x_dictation_prerolls='400'), 201)
        act(self.segment(dictation, 2, second, x_dictation_releases='500'), 201)
        act(self.finish(dictation, 2, len(first) + len(second), capture='1,0'), 200)
        machine = machine_transcript(dictation, 'The scope was advanced to the cecum.')
        act(self.post_json(f'/api/dictations/{dictation.pk}/transcript',
                           {'text': f'The scope was advanced {CANARY} to the cecum.', 'machine_sha256': machine.sha256,
                            'plays': 2}), 201)
        other = ds.dictation(self.membership)
        act(self.client.post(f'/api/dictations/{other.pk}/discard'), 200)
        for text in answers:
            self.assertNotIn(CANARY, text)
            self.assertNotIn('ZZPATIENTZZ', text)
        # the records hold none of it either: audit rows, security events, read rows
        for model, field in ((models.AuditEvent, 'data'), (models.SecurityEvent, 'data'),
                             (models.AccessRecord, 'filters')):
            for row in model.objects.all():
                self.assertNotIn(CANARY, json.dumps(getattr(row, field)), (model.__name__, row.pk))
        self.assertEqual(models.AccessRecord.objects.count(), 0)  # no act wrote a read row
        # the recorded reads show it: the detail the typed fields and the confirmed words, the list the name to print
        detail = self.client.get(f'/api/dictations/{dictation.pk}')
        self.assertEqual(detail.status_code, 200)
        body = detail.json()
        self.assertEqual(body['typed_as_started']['patient'], f'{CANARY} Patient')
        self.assertIn(CANARY, body['transcript']['doctor']['text'])
        self.assertEqual(body['print_name']['name'], f'Dr {CANARY} Synthetic')
        listing = self.client.get('/api/dictations')
        self.assertEqual(listing.json()['print_name'], {'set': True, 'name': f'Dr {CANARY} Synthetic',
                                                       'printable': True})
        self.assertNotIn(f'{CANARY} Patient', listing.content.decode())  # the list holds no typed field
        views_seen = sorted(row.view for row in models.AccessRecord.objects.all())
        self.assertEqual(views_seen, [read_audit.DICTATION_DETAIL, read_audit.DICTATION_LIST])
        for row in models.AccessRecord.objects.all():
            self.assertNotIn(CANARY, json.dumps(row.filters))


class DiscardTests(DictationCase):
    """V1-D-22: no deletion meets a send in flight."""

    def test_a_discard_is_refused_while_a_transcription_run_is_reserved_or_sending_and_writes_nothing(self):
        self.enterContext(mock.patch.object(sweeps, 'discard', REAL_DISCARD))
        for state in (dm.DictationRun.RESERVED, dm.DictationRun.SENDING):
            with self.subTest(state=state):
                dictation = ds.dictation(self.membership, state=dm.Dictation.TRANSCRIBING)
                ds.speech_run(dictation, state=state)
                events = models.AuditEvent.objects.count()
                response = self.client.post(f'/api/dictations/{dictation.pk}/discard')
                self.assertRefusedWith(response, 409, 'discard_while_sending')
                self.assertEqual(views.SENTENCES['discard_while_sending'],
                                 'Transcribing. You can discard it when this ends.')
                self.assertEqual(models.AuditEvent.objects.count(), events)
                self.assertTrue(dm.Dictation.objects.filter(pk=dictation.pk).exists())

    def test_a_settled_run_or_a_queued_job_does_not_stop_a_discard(self):
        for state in (dm.DictationRun.SUCCEEDED, dm.DictationRun.FAILED, dm.DictationRun.UNKNOWN,
                      dm.DictationRun.NOT_SENT):
            with self.subTest(state=state):
                dictation = ds.dictation(self.membership, state=dm.Dictation.TRANSCRIBING)
                ds.speech_run(dictation, state=state)
                dm.DictationJob.objects.create(dictation=dictation, kind=dm.DictationJob.TRANSCRIBE)
                response = self.client.post(f'/api/dictations/{dictation.pk}/discard')
                self.assertEqual((response.status_code, response.json()), (200, {'id': str(dictation.pk),
                                                                                 'discarded': True}))
                self.assertEqual(self.discarded[-1], (dictation.pk, self.user.pk))
                event = models.AuditEvent.objects.filter(event='dictation.discarded').latest('created_at')
                self.assertEqual(event.data, {'dictation': str(dictation.pk), 'sends': [['speech', '2026-12-02', 5, True]]})

    def test_lane_f2s_own_refusal_is_answered_the_same_and_a_signed_note_is_never_discarded(self):
        dictation = ds.dictation(self.membership)
        # lane F2's DiscardRefused takes its reason key (the contract's stub took none: the join of 2026-12-02)
        with mock.patch.object(sweeps, 'discard', side_effect=sweeps.DiscardRefused(sweeps.SENDING)):
            self.assertRefusedWith(self.client.post(f'/api/dictations/{dictation.pk}/discard'), 409,
                                   'discard_while_sending')
        signed = ds.dictation(self.membership, state=dm.Dictation.SIGNED)
        self.assertRefusedWith(self.client.post(f'/api/dictations/{signed.pk}/discard'), 409, 'signed_not_discarded')
        self.assertEqual(self.discarded, [])
        self.assertFalse(models.AuditEvent.objects.filter(event='dictation.discarded').exists())


class GoneMeanwhileTests(DictationCase):
    """A deletion may take a dictation between an act's first read and its lock, a disposal of the document an addendum
    adds to, say. The act finds nothing then: 404, as for any that is not there, and nothing written."""

    def test_an_act_that_waited_while_its_dictation_was_deleted_finds_nothing(self):
        scoped = reads.scoped

        def deleted_since(*args, **kwargs):
            found = scoped(*args, **kwargs)
            dm.Dictation.objects.filter(pk=found.pk).delete()
            return found

        for act in (lambda one: self.segment(one, 1, b'\0\0'), lambda one: self.finish(one, 1, 2),
                    lambda one: self.post_json(f'/api/dictations/{one.pk}/transcript', {'text': 'Seen.', 'machine_sha256': ds.sha('Seen.')}),
                    lambda one: self.post_json(f'/api/dictations/{one.pk}/choose-type', {'template': EGD['id']}),
                    lambda one: self.post_json(f'/api/dictations/{one.pk}/transcribe-again', {}),
                    lambda one: self.client.post(f'/api/dictations/{one.pk}/discard')):
            dictation = ds.dictation(self.membership)
            with mock.patch.object(reads, 'scoped', deleted_since):
                answer = act(dictation)
            self.assertEqual((answer.status_code, dm.Dictation.objects.exists()), (404, False), answer.content[:300])
        self.assertEqual((dm.AudioSegment.objects.count(), dm.DictationJob.objects.count(), self.discarded), (0, 0, []))


class TranscriptTests(DictationCase):
    """SPEC 3.5: the confirmed words, stored canonical against the machine transcript the page showed, the note queued."""

    def setUp(self):
        super().setUp()
        self.dictation = ds.dictation(self.membership, state=dm.Dictation.TRANSCRIBING)
        self.machine = machine_transcript(self.dictation, 'The cecum was reached. A fifteen millimeter polyp was seen.')

    def confirm(self, text, **changes):
        return self.post_json(f'/api/dictations/{self.dictation.pk}/transcript',
                              {'text': text, 'machine_sha256': self.machine.sha256, **changes})

    def test_the_detail_gives_the_machine_transcripts_digest_under_the_confirmations_own_key(self):
        # DICT-R-10 (laneINT2/WALK-REPAIR.md): the page echoes transcript.machine_sha256 as the confirmation's
        # machine_sha256, so its own source never names the bare word its hygiene scan refuses (DS-32)
        dm.Dictation.objects.filter(pk=self.dictation.pk).update(state=dm.Dictation.TRANSCRIBED)
        detail = self.client.get(f'/api/dictations/{self.dictation.pk}', HTTP_X_CPT_STUDIO_CLIENT=client_contract.VERSION)
        self.assertEqual(detail.status_code, 200, detail.content[:300])
        transcript = detail.json()['transcript']
        self.assertEqual(transcript['machine_sha256'], self.machine.sha256)
        self.assertEqual(transcript['machine_sha256'], transcript['machine']['sha256'])
        self.assertEqual(self.confirm('The cecum was reached.', machine_sha256=transcript['machine_sha256']).status_code, 201)
        empty = ds.dictation(self.membership, state=dm.Dictation.TRANSCRIBING)
        none = self.client.get(f'/api/dictations/{empty.pk}', HTTP_X_CPT_STUDIO_CLIENT=client_contract.VERSION).json()
        self.assertEqual((none['transcript']['machine'], none['transcript']['machine_sha256']), (None, None))

    def test_the_confirmed_words_are_stored_canonical_segmented_aligned_and_the_note_is_queued(self):
        text = 'The cecum was reached.\r\nA fifty millimeter polyp was seen. Café added.'
        response = self.confirm(text, plays=3)
        self.assertEqual(response.status_code, 201, response.content)
        body = response.json()
        self.assertEqual(answer_problems(body, 'transcript'), [])
        version = dm.TranscriptVersion.objects.get(pk=body['transcript'])
        self.assertEqual(version.kind, dm.TranscriptVersion.DOCTOR)
        self.assertEqual(version.text, 'The cecum was reached.\nA fifty millimeter polyp was seen. Café added.')
        self.assertEqual([(s['label'], s['text']) for s in version.segments],
                         [('S1', 'The cecum was reached.'), ('S2', 'A fifty millimeter polyp was seen.'),
                          ('S3', 'Café added.')])
        words = version.words
        self.assertEqual([w['text'] for w in words], version.text.split())
        # the aligned words keep their machine times; the changed word keeps the time of the word it replaced; an added
        # word has none
        self.assertEqual((words[0]['start_ms'], words[0]['end_ms']), (0, 300))
        self.assertEqual(words[5]['text'], 'fifty')
        self.assertEqual((words[5]['start_ms'], words[5]['end_ms']), (2000, 2300))
        self.assertEqual((words[-1]['start_ms'], words[-2]['start_ms']), (None, None))
        self.assertEqual((version.segments[0]['start_ms'], version.segments[0]['end_ms']), (0, 1500))
        self.assertEqual(version.segments[2]['start_ms'], None)
        self.assertEqual(version.counts, {'words': 12, 'words_changed': 3, 'plays': 3, 'segments': 3})
        self.assertEqual(body['sha256'], version.sha256)
        self.assertEqual(version.sha256, views.doctor_transcript(version.text, self.machine)['sha256'])
        job = dm.DictationJob.objects.get(pk=body['job'])
        self.assertEqual((job.kind, job.state, job.params), (dm.DictationJob.WRITE_NOTE, dm.DictationJob.QUEUED, {}))
        self.dictation.refresh_from_db()
        self.assertEqual(self.dictation.state, dm.Dictation.WRITING)
        event = models.AuditEvent.objects.get(event='dictation.transcript_confirmed')
        self.assertEqual(event.data, {'dictation': str(self.dictation.pk), 'transcript': version.pk, 'words': 12,
                                      'words_changed': 3, 'plays': 3, 'segments': 3})
        # the same words again answer the stored version; other words are refused
        again = self.confirm(text)
        self.assertEqual((again.status_code, again.json()['transcript'], again.json()['job']), (200, version.pk, None))
        self.assertRefusedWith(self.confirm('Other words entirely.'), 409, 'words_already_confirmed')
        self.assertEqual(dm.TranscriptVersion.objects.filter(kind=dm.TranscriptVersion.DOCTOR).count(), 1)
        self.assertEqual(dm.DictationJob.objects.filter(kind=dm.DictationJob.WRITE_NOTE).count(), 1)

    def test_each_refusal_writes_nothing(self):
        cases = (
            (self.confirm('Word\x00word'), 400, 'words_unstorable'),
            (self.confirm('Word \ud800 word'), 400, 'words_unstorable'),
            (self.confirm('x' * (views.TRANSCRIPT_CHARS + 1)), 400, 'words_too_long'),
            # what was typed and what is kept are both counted: a letter can be three in the canonical form, or half
            (self.confirm('\ufb2c' * (views.TRANSCRIPT_CHARS // 3 + 1)), 400, 'words_too_long'),
            (self.confirm('e\u0301' * (views.TRANSCRIPT_CHARS // 2 + 1)), 400, 'words_too_long'),
            (self.confirm(' \n\t '), 400, 'words_required'),
            (self.confirm('Words.', plays=-1), 400, 'plays_unreadable'),
            (self.confirm('Words.', plays=True), 400, 'plays_unreadable'),
            (self.confirm('Words.', machine_sha256='nope'), 400, 'transcript_unreadable'),
            (self.post_json(f'/api/dictations/{self.dictation.pk}/transcript', {'text': ['list']}), 400,
             'transcript_unreadable'),
            (self.confirm('Words.', machine_sha256='f' * 64), 409, 'words_changed'),
        )
        for response, status, name in cases:
            with self.subTest(refusal=name):
                self.assertRefusedWith(response, status, name)
        recording = ds.dictation(self.membership)
        self.assertRefusedWith(self.post_json(f'/api/dictations/{recording.pk}/transcript',
                                              {'text': 'Words.', 'machine_sha256': '0' * 64}), 409, 'words_not_ready')
        self.assertFalse(dm.TranscriptVersion.objects.filter(kind=dm.TranscriptVersion.DOCTOR).exists())
        self.assertFalse(dm.DictationJob.objects.exists())
        self.assertFalse(models.AuditEvent.objects.filter(event='dictation.transcript_confirmed').exists())
        self.dictation.refresh_from_db()
        self.assertEqual(self.dictation.state, dm.Dictation.TRANSCRIBED)

    def test_a_machine_transcript_with_no_readable_times_gives_none_never_a_guess(self):
        unreadable = dm.TranscriptVersion.objects.create(
            dictation=self.dictation, kind=dm.TranscriptVersion.MACHINE, text='The cecum was reached.',
            words=[{'text': 'The', 'start': 1.5, 'end': 2.0}, 'x', None, {'text': 'cecum', 'start_ms': True,
                                                                           'end_ms': 9}], sha256=sha('unreadable'))
        built = views.doctor_transcript('The cecum was reached.', unreadable)
        self.assertEqual({(w['start_ms'], w['end_ms']) for w in built['words']}, {(None, None)})
        self.assertEqual([s['start_ms'] for s in built['segments']], [None])


class AlignmentTests(SimpleTestCase):
    """The confirmed words are aligned to the machine's for their times only (SPEC 3.5), in bounded work: difflib's own
    matcher is worse than quadratic on repetitive words (2,600 words of 'the' against 'the a' took 285 s, past the web's
    120 s timeout), so a gap is compared word by word only when small, split at words unique on both sides, and otherwise
    left unaligned, its words with no time."""

    def covers(self, a, b, opcodes):
        at = (0, 0)
        for tag, i1, i2, j1, j2 in opcodes:
            self.assertEqual((i1, j1), at)
            if tag == 'equal':
                self.assertEqual(a[i1:i2], b[j1:j2])
            at = (i2, j2)
        self.assertEqual(at, (len(a), len(b)))

    def test_a_dictations_fixes_align_as_difflibs_exact_matcher_does(self):
        import random
        from difflib import SequenceMatcher
        draw = random.Random(20261128)
        common = ['the', 'was', 'a', 'of', 'in', 'and', 'at', 'with']
        content = [f'term{n}' for n in range(400)] + [str(n) for n in range(120)]
        spoken = [draw.choice(common) if draw.random() < 0.5 else draw.choice(content) for _ in range(1500)]
        confirmed = list(spoken)
        for position in draw.sample(range(len(confirmed)), 60):
            confirmed[position] = 'fixed'
        confirmed[700:700] = ['added'] * 12
        opcodes, work = views.align_words(spoken, confirmed)
        self.covers(spoken, confirmed, opcodes)
        exact = sum(block.size for block in SequenceMatcher(None, spoken, confirmed, autojunk=False).get_matching_blocks())
        self.assertEqual(sum(j2 - j1 for tag, _i1, _i2, j1, j2 in opcodes if tag == 'equal'), exact)
        self.assertNotIn('unaligned', {op[0] for op in opcodes})
        self.assertLess(work, 20 * (len(spoken) + len(confirmed)))

    def test_repetitive_words_stay_in_bounded_work_and_their_words_get_no_time(self):
        for spoken, confirmed in ((['the'] * 600, ['the', 'a'] * 300), (['the', 'a'] * 300, ['the'] * 600),
                                  (['a', 'b'] * 300, ['a'] * 300 + ['b'] * 300)):
            with self.subTest(first=spoken[:2], second=confirmed[:2]):
                opcodes, work = views.align_words(spoken, confirmed)
                self.covers(spoken, confirmed, opcodes)
                self.assertLess(work, 10 * (len(spoken) + len(confirmed)))
                self.assertIn('unaligned', {op[0] for op in opcodes})
        machine = SimpleNamespaceWords(['the'] * 600)
        built = views.doctor_transcript(' '.join(['the', 'a'] * 300), machine)
        self.assertGreater(sum(1 for word in built['words'] if word['start_ms'] is None), 590)
        self.assertEqual(len(built['words']), 600)

    def test_the_most_segments_the_words_can_hold_are_stored_in_linear_time(self):
        """65,536 characters of 'a. ' make 21,845 segments: measured 0.19 s here, where a scan of every word for each
        segment took 15 s. The bound below leaves a margin of more than twenty for a busy host."""
        import time
        text = ('a. ' * (views.TRANSCRIPT_CHARS // 3))[:views.TRANSCRIPT_CHARS].strip()
        started = time.monotonic()
        built = views.doctor_transcript(text, SimpleNamespaceWords(['a.'] * 50))
        self.assertLess(time.monotonic() - started, 5.0)
        self.assertEqual((len(built['segments']), len(built['words'])), (21_845, 21_845))
        self.assertEqual(built['segments'][0], {'label': 'S1', 'text': 'a.', 'start_ms': 0, 'end_ms': 300})


def SimpleNamespaceWords(tokens):
    """A machine transcript holding ``tokens`` as lane W's words, each with whole-millisecond times."""
    from types import SimpleNamespace
    return SimpleNamespace(words=[{'text': token, 'start_ms': 400 * n, 'end_ms': 400 * n + 300, 'type': 'word'}
                                  for n, token in enumerate(tokens)])


class AnswerShapeTests(DictationCase):
    """Every answer the contract lists carries exactly its keys (ops/scan_customer.py's reader)."""

    def test_every_answer_has_the_contracts_keys_and_nothing_else(self):
        named = self.post_json('/api/dictation-print-name', {'name': 'Dr Shape Synthetic'})
        self.assertEqual(answer_problems(named.json(), 'print_name'), [])
        started = self.post_json('/api/dictations', start_body())
        self.assertEqual(answer_problems(started.json(), 'start'), [])
        dictation = dm.Dictation.objects.get(pk=started.json()['id'])
        piece = pcm(1000)
        uploaded = self.segment(dictation, 1, piece, x_dictation_presses='10', x_dictation_prerolls='6400')
        self.assertEqual(answer_problems(uploaded.json(), 'segments'), [])
        finished = self.finish(dictation, 1, len(piece))
        self.assertEqual(answer_problems(finished.json(), 'finish'), [])
        machine = machine_transcript(dictation, 'Words were said.')
        confirmed = self.post_json(f'/api/dictations/{dictation.pk}/transcript',
                                   {'text': 'Words were said.', 'machine_sha256': machine.sha256})
        self.assertEqual(answer_problems(confirmed.json(), 'transcript'), [])
        with_wav(self.store, dictation)
        detail = self.client.get(f'/api/dictations/{dictation.pk}')
        self.assertEqual(answer_problems(detail.json(), 'detail'), [])
        signed = ds.dictation(self.membership, state=dm.Dictation.SIGNED)
        with_files(self.store, signed)
        signed_detail = self.client.get(f'/api/dictations/{signed.pk}').json()
        self.assertEqual(answer_problems(signed_detail, 'detail'), [])
        self.assertEqual(signed_detail['files'], {'pdf': True, 'docx': True})
        self.assertEqual(signed_detail['review'], {'mark': REVIEW_MARK, 'dictation': str(signed.pk)})
        listing = self.client.get('/api/dictations')
        self.assertEqual(answer_problems(listing.json(), 'list'), [])
        discarded = self.client.post(f'/api/dictations/{ds.dictation(self.membership).pk}/discard')
        self.assertEqual(answer_problems(discarded.json(), 'discard'), [])


# --- Automatic: the type heard from what was said, or chosen -----------------------------------------------------------

AUTO_TEXTS = ('Colonoscopy for screening, average risk.', 'The colonoscope was advanced to the cecum.')


def auto_dictation(membership, *, state=dm.Dictation.CHOOSING, words=True):
    """An Automatic dictation with no type stored, its words confirmed (unless ``words`` is False), in ``state``."""
    made = ds.dictation(membership, state=state, template_id='', template_version=0)
    dm.Dictation.objects.filter(pk=made.pk).update(template_sha256='', choose_mode=dm.Dictation.AUTO)
    text = ' '.join(AUTO_TEXTS)
    if words:
        dm.TranscriptVersion.objects.create(dictation=made, kind=dm.TranscriptVersion.DOCTOR, text=text,
                                            segments=[{'label': f'S{at}', 'text': each, 'start_ms': None,
                                                       'end_ms': None} for at, each in enumerate(AUTO_TEXTS, 1)],
                                            sha256=sha(text), created_by=membership.user)
    made.refresh_from_db()
    return made


class AutoConfirmTests(DictationCase):
    """The confirmed words of an Automatic dictation queue the hearing agent's step, never a note in no type; a
    dictation whose type is stored queues its note."""

    def setUp(self):
        super().setUp()
        self.dictation = ds.dictation(self.membership, state=dm.Dictation.TRANSCRIBING, template_id='',
                                      template_version=0)
        dm.Dictation.objects.filter(pk=self.dictation.pk).update(template_sha256='', choose_mode=dm.Dictation.AUTO)
        self.machine = machine_transcript(self.dictation, ' '.join(AUTO_TEXTS))

    def confirm(self, dictation=None, machine=None):
        dictation, machine = dictation or self.dictation, machine or self.machine
        return self.post_json(f'/api/dictations/{dictation.pk}/transcript',
                              {'text': ' '.join(AUTO_TEXTS), 'machine_sha256': machine.sha256, 'plays': 1})

    def test_the_type_is_heard_before_any_note_is_written(self):
        response = self.confirm()
        self.assertEqual(response.status_code, 201, response.content)
        body = response.json()
        self.assertEqual(answer_problems(body, 'transcript'), [])
        job = dm.DictationJob.objects.get(pk=body['job'])
        self.assertEqual((job.kind, job.state, job.params, job.requested_by_id),
                         (dm.DictationJob.PICK_TYPE, dm.DictationJob.QUEUED, {}, self.user.pk))
        dictation = dm.Dictation.objects.get(pk=self.dictation.pk)
        self.assertEqual((dictation.state, dictation.template_id, dictation.template_version, dictation.template_sha256,
                          dictation.choose_mode), (dm.Dictation.WRITING, '', 0, '', dm.Dictation.AUTO))
        event = models.AuditEvent.objects.get(event='dictation.transcript_confirmed')
        self.assertEqual(set(event.data), {'dictation', 'transcript', 'words', 'words_changed', 'plays', 'segments'})
        again = self.confirm()  # the same words again answer the stored version and queue nothing more
        self.assertEqual((again.status_code, again.json()['job']), (200, None))
        self.assertEqual(dm.DictationJob.objects.count(), 1)
        detail = self.client.get(f'/api/dictations/{self.dictation.pk}').json()
        self.assertEqual(answer_problems(detail, 'detail'), [])
        self.assertEqual((detail['state'], detail['processing']['job'], detail['choose_mode'], detail['template']),
                         ('writing', {'kind': 'pick_type', 'state': 'queued'}, 'auto', {'id': '', 'version': 0, 'name': ''}))

    def test_a_type_that_is_stored_queues_its_note(self):
        by_hand = ds.dictation(self.membership, state=dm.Dictation.TRANSCRIBING)
        cases = ((by_hand, machine_transcript(by_hand, ' '.join(AUTO_TEXTS)), 'doctor'),
                 (self.dictation, self.machine, 'auto'))
        dm.Dictation.objects.filter(pk=self.dictation.pk).update(template_id=COLONOSCOPY['id'], template_version=1,
                                                                 template_sha256=COLONOSCOPY['sha256'])
        for dictation, machine, mode in cases:
            with self.subTest(mode=mode):
                response = self.confirm(dictation, machine)
                self.assertEqual(response.status_code, 201, response.content)
                job = dm.DictationJob.objects.get(pk=response.json()['job'])
                self.assertEqual((job.kind, job.params), (dm.DictationJob.WRITE_NOTE, {}))
                detail = self.client.get(f'/api/dictations/{dictation.pk}').json()
                self.assertEqual((detail['choose_mode'], detail['template']['name']), (mode, COLONOSCOPY['title']))


class ChooseTypeTests(DictationCase):
    """POST /api/dictations/<id>/choose-type {template}: the doctor's choice of the type of an Automatic dictation whose
    kind could not be heard (Dictation.CHOOSING): any type of the library, stored, one write_note job queued, audited."""

    def setUp(self):
        super().setUp()
        self.dictation = auto_dictation(self.membership)
        self.planted = []  # jobs a test made itself, never a choice's

    def choose(self, template, dictation=None, client=None, body=None):
        dictation = dictation or self.dictation
        return self.post_json(f'/api/dictations/{dictation.pk}/choose-type',
                              {'template': template} if body is None else body, client=client)

    def written(self, dictation):
        found = dm.Dictation.objects.get(pk=dictation.pk)
        return (found.state, found.failure_kind, found.template_id, found.template_version, found.template_sha256,
                found.choose_mode)

    def assertNothingWritten(self, dictation, before):
        self.assertEqual(self.written(dictation), before)
        self.assertFalse(dm.DictationJob.objects.filter(dictation=dictation, kind=dm.DictationJob.WRITE_NOTE,
                                                        state=dm.DictationJob.QUEUED).exclude(pk__in=self.planted).exists())
        self.assertFalse(models.AuditEvent.objects.filter(event='dictation.type_chosen',
                                                          data__dictation=str(dictation.pk)).exists())

    def test_the_choice_stores_the_type_and_queues_its_note_once(self):
        response = self.choose(EGD['id'])
        self.assertEqual(response.status_code, 200, response.content)
        body = response.json()
        self.assertEqual(answer_problems(body, 'choose_type'), [])
        job = dm.DictationJob.objects.get(pk=body['job'])
        self.assertEqual(body, {'id': str(self.dictation.pk), 'state': 'writing', 'job': job.pk})
        self.assertEqual((job.kind, job.state, job.params, job.requested_by_id),
                         (dm.DictationJob.WRITE_NOTE, dm.DictationJob.QUEUED, {}, self.user.pk))
        self.assertEqual(self.written(self.dictation),
                         (dm.Dictation.WRITING, '', EGD['id'], 1, EGD['sha256'], dm.Dictation.AUTO))
        event = models.AuditEvent.objects.get(event='dictation.type_chosen')
        self.assertEqual(event.data, {'dictation': str(self.dictation.pk), 'job': job.pk, 'template': EGD['id'],
                                      'version': 1})
        self.assertEqual((event.workspace_id, event.actor_id), (self.ws.pk, self.user.pk))
        # a second choice, a double click or another tab, finds it writing: refused, nothing more queued
        self.assertRefusedWith(self.choose(COLONOSCOPY['id']), 409, 'type_not_now')
        self.assertEqual(dm.DictationJob.objects.filter(kind=dm.DictationJob.WRITE_NOTE).count(), 1)
        self.assertEqual(self.written(self.dictation)[2], EGD['id'])

    def test_any_document_of_the_library_whatever_the_practices_specialty(self):
        for type_id in ('ophthalmology-eyes.cataract_surgery', 'schedules.tapering_schedule'):
            with self.subTest(type=type_id):
                dictation = auto_dictation(self.membership)
                self.assertEqual(self.choose(type_id, dictation=dictation).status_code, 200)
                self.assertEqual(self.written(dictation)[2:5], (type_id, 1, library.find(type_id).sha256))

    def test_each_refusal_of_the_body_or_the_type_writes_nothing(self):
        before = self.written(self.dictation)
        for label, body, status, name in (
                ('no body', {}, 400, 'type_unreadable'),
                ('a number', {'template': 7}, 400, 'type_unreadable'),
                ('empty', {'template': ''}, 400, 'type_unreadable'),
                ('a key more', {'template': EGD['id'], 'version': 1}, 400, 'type_unreadable'),
                ('a list', {'template': [EGD['id']]}, 400, 'type_unreadable'),
                ('a type of the old library', {'template': 'gi.colonoscopy'}, 400, 'template_unavailable'),
                ('the hearing agent\'s other', {'template': 'other'}, 400, 'template_unavailable'),
                ('another case', {'template': EGD['id'].upper()}, 400, 'template_unavailable'),
                ('padded', {'template': f' {EGD["id"]}'}, 400, 'template_unavailable')):
            with self.subTest(case=label):
                self.assertRefusedWith(self.choose(None, body=body), status, name)
        self.assertNothingWritten(self.dictation, before)

    def test_only_a_dictation_waiting_for_the_choice_takes_one(self):
        cases = {state: auto_dictation(self.membership, state=state) for state in ds.EVERY_STATE}
        by_hand = auto_dictation(self.membership)  # never made so: a type chosen at the start, waiting for a choice
        dm.Dictation.objects.filter(pk=by_hand.pk).update(choose_mode=dm.Dictation.DOCTOR)
        cases['by hand'] = by_hand
        typed_since = auto_dictation(self.membership)
        dm.Dictation.objects.filter(pk=typed_since.pk).update(template_id=COLONOSCOPY['id'], template_version=1,
                                                              template_sha256=COLONOSCOPY['sha256'])
        cases['its type stored'] = typed_since
        cases['no confirmed words'] = auto_dictation(self.membership, words=False)
        for label, dictation in cases.items():
            with self.subTest(dictation=label):
                before = self.written(dictation)
                self.assertRefusedWith(self.choose(EGD['id'], dictation=dictation), 409, 'type_not_now')
                self.assertNothingWritten(dictation, before)

    def test_never_beside_a_send_in_flight_or_past_one_whose_outcome_is_unknown(self):
        for state in (dm.DictationRun.RESERVED, dm.DictationRun.SENDING):
            with self.subTest(run=state):
                dictation = auto_dictation(self.membership)
                dm.DictationRun.objects.create(dictation=dictation, purpose=dm.DictationRun.PICK_TYPE,
                                               account=dm.DictationRun.ANTHROPIC, state=state,
                                               request_sha256=sha(str(uuid.uuid4())))
                before = self.written(dictation)
                self.assertRefusedWith(self.choose(EGD['id'], dictation=dictation), 409, 'type_not_now')
                self.assertNothingWritten(dictation, before)
        dictation = auto_dictation(self.membership)
        unknown = dm.DictationRun.objects.create(dictation=dictation, purpose=dm.DictationRun.PICK_TYPE,
                                                 account=dm.DictationRun.ANTHROPIC, state=dm.DictationRun.UNKNOWN,
                                                 sent=True, request_sha256=sha(str(uuid.uuid4())))
        before = self.written(dictation)
        self.assertRefusedWith(self.choose(EGD['id'], dictation=dictation), 409, 'transcribe_again_operator')
        self.assertNothingWritten(dictation, before)
        dm.DictationRun.objects.filter(pk=unknown.pk).update(reconciled_at=unknown.created_at, reconciled_by=ds.OPERATOR)
        self.assertEqual(self.choose(EGD['id'], dictation=dictation).status_code, 200, 'settled by an operator')

    def test_never_while_a_job_of_it_is_queued_or_running(self):
        for kind, state in ((dm.DictationJob.PICK_TYPE, dm.DictationJob.RUNNING),
                            (dm.DictationJob.PICK_TYPE, dm.DictationJob.QUEUED),
                            (dm.DictationJob.WRITE_NOTE, dm.DictationJob.QUEUED)):
            with self.subTest(job=kind, state=state):
                dictation = auto_dictation(self.membership)
                job = dm.DictationJob.objects.create(dictation=dictation, kind=kind, state=state,
                                                     requested_by=self.user)
                self.planted.append(job.pk)
                before = self.written(dictation)
                self.assertRefusedWith(self.choose(EGD['id'], dictation=dictation), 409, 'type_not_now')
                self.assertNothingWritten(dictation, before)
                dm.DictationJob.objects.filter(pk=job.pk).update(state=dm.DictationJob.FAILED)  # it ended
                self.assertEqual(self.choose(EGD['id'], dictation=dictation).status_code, 200)

    def test_another_doctors_or_practices_dictation_is_the_missing_ones_404_with_a_refused_row(self):
        colleague, _ = ds.reviewer(self.ws, name_to_print='Dr Colleague Synthetic')
        before = self.written(self.dictation)
        response = self.choose(EGD['id'], client=doctor_client(colleague))
        self.assertEqual((response.status_code, response.json()), (404, NOT_FOUND))
        missing = self.post_json(f'/api/dictations/{uuid.uuid4()}/choose-type', {'template': EGD['id']})
        self.assertEqual((missing.status_code, missing.json()), (404, NOT_FOUND))
        refused = self.records(outcome=read_audit.REFUSED)
        self.assertEqual([(row.view, row.actor_id, row.filters.get('route')) for row in refused],
                         [(read_audit.DICTATION_DETAIL, colleague.pk, 'choose-type')])
        self.assertNothingWritten(self.dictation, before)

    def test_while_it_waits_for_a_type_it_can_be_discarded(self):
        for state in (dm.Dictation.CHOOSING, dm.Dictation.WRITING):
            with self.subTest(state=state):
                dictation = auto_dictation(self.membership, state=state)
                if state == dm.Dictation.WRITING:  # its step queued, not yet sent
                    dm.DictationJob.objects.create(dictation=dictation, kind=dm.DictationJob.PICK_TYPE,
                                                   requested_by=self.user)
                response = self.client.post(f'/api/dictations/{dictation.pk}/discard')
                self.assertEqual((response.status_code, response.json()),
                                 (200, {'id': str(dictation.pk), 'discarded': True}))
                self.assertEqual(self.discarded[-1], (dictation.pk, self.user.pk))


class AutoDiscardTests(DictationCase):
    """The sweeps' own Discard behind the route (not DictationCase's stand-in): refused while the hearing agent's answer
    is out, in the route's own sentence for it; discarded at once when it has ended, with one audit row."""

    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.object(sweeps, 'discard', REAL_DISCARD))

    def test_a_discard_while_its_type_is_being_heard_is_refused_in_its_own_words(self):
        dictation = auto_dictation(self.membership, state=dm.Dictation.WRITING)
        for state in (dm.DictationRun.RESERVED, dm.DictationRun.SENDING):
            with self.subTest(run=state):
                run = dm.DictationRun.objects.create(
                    dictation=dictation, purpose=dm.DictationRun.PICK_TYPE, account=dm.DictationRun.ANTHROPIC,
                    state=state, sent=state == dm.DictationRun.SENDING, request_sha256=sha(str(uuid.uuid4())))
                response = self.client.post(f'/api/dictations/{dictation.pk}/discard')
                self.assertRefusedWith(response, 409, 'discard_while_picking')
                self.assertEqual(views.SENTENCES['discard_while_picking'], sweeps.DISCARD_REFUSALS[sweeps.PICKING])
                self.assertNotEqual(views.SENTENCES['discard_while_picking'], views.SENTENCES['discard_while_sending'])
                self.assertTrue(dm.Dictation.objects.filter(pk=dictation.pk).exists())
                self.assertFalse(models.AuditEvent.objects.filter(event='dictation.discarded').exists())
                dm.DictationRun.objects.filter(pk=run.pk).update(state=dm.DictationRun.SUCCEEDED)
        response = self.client.post(f'/api/dictations/{dictation.pk}/discard')
        self.assertEqual((response.status_code, response.json()), (200, {'id': str(dictation.pk), 'discarded': True}))
        self.assertFalse(dm.Dictation.objects.filter(pk=dictation.pk).exists())
        self.assertEqual(models.AuditEvent.objects.filter(event='dictation.discarded').count(), 1)
