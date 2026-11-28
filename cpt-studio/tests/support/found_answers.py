"""Synthetic found answers for release 3's tests (lane A: FEATURES-SPEC R3-12 to R3-14; tests/test_answers_api.py and
tests/test_answer_holds.py). Rounds are written directly in the shape studio.jobs stores them (tests.support.rounds),
with their found answers and acts as the answer step writes them; an automatic round's context names the found answers
it was coded with, as phase A2's context_snapshot writes them ({found_answer, question, reading, quotes}). Synthetic
text only; nothing is sent."""
from __future__ import annotations

import json
from datetime import datetime, time, timezone as dt_timezone
from unittest import mock

from studio import decisions, jobs, models
from studio.fable import answers
from tests.support import rounds as r

Round, Found, Action = models.CodingRound, models.FoundAnswer, models.FoundAnswerAction
Q1, Q2, Q3 = ('Were biopsies taken during the colonoscopy?', 'Was the cecum reached?',
              'Was the polyp removed in one piece?')
QUESTIONS = [{'id': 'q1', 'text': Q1, 'lines': ['L2'], 'codes': ['45380'], 'source': 'reader'},
             {'id': 'q2', 'text': Q2, 'lines': ['L1'], 'codes': ['45385'], 'source': 'checker'}]
CODES = [r.row('45385', 'ready'), r.row('45380', 'needs_answer', question=Q1)]
BIOPSY = 'Two biopsies were taken from the cecum with cold forceps.'
CECUM = 'The cecum was reached and photographed.'
READING = 'The cecum was biopsied twice.'


def quote(text, page=1):
    """A located passage as FoundAnswer.quotes holds it: a PDF's page; no character range."""
    return {'text': text, 'page': page, 'start': None, 'end': None}


def found(round_, key='q1', *, accepted=True, outcome=answers.ANSWERED, quotes=None):
    """The found answer of ``round_``'s question ``key`` as the answer step stores it: accepted (the checker agreed and
    said the passage alone states it), or not (it disagreed; a conflict never reaches the checker)."""
    question = next(item['text'] for item in round_.questions if item['id'] == key)
    answered = outcome == answers.ANSWERED
    return Found.objects.create(
        round=round_, question_key=key, question=question, outcome=outcome,
        answer=READING if answered else '', value='yes' if answered else '',
        quotes=[quote(BIOPSY)] if quotes is None else quotes,
        verdict=(answers.AGREE if accepted else answers.DISAGREE) if answered else '',
        alone=accepted if answered else None, accepted=accepted,
        reason=answers.ACCEPTED if accepted else answers.NOT_AGREED if answered else answers.NOT_ANSWERED)


def act(row, action, *, actor=None, at=None):
    """An act on ``row``, recorded at ``at`` when given (auto_now_add reads django.utils.timezone.now)."""
    if at is None:
        return Action.objects.create(found_answer=row, action=action, actor=actor)
    with mock.patch('django.utils.timezone.now', return_value=at):
        return Action.objects.create(found_answer=row, action=action, actor=actor)


def acts(row):
    """[(action, actor id)] of the acts on ``row``, in the order they were recorded."""
    return list(Action.objects.filter(found_answer=row).values_list('action', 'actor_id'))


def entry(row):
    """A found answer as a round's context names it (phase A2's context_snapshot)."""
    return {'found_answer': str(row.pk), 'question': row.question, 'reading': row.answer,
            'quotes': [{'text': item['text'], 'page': item['page']} for item in row.quotes]}


def qid(round_, key):
    """The id the customer page gives question ``key`` of ``round_`` (decisions.question_id)."""
    return decisions.question_id(round_, {'id': key})


def day_start(day):
    """The start of ``day`` in UTC, as the console files its days."""
    return datetime.combine(day, time.min, tzinfo=dt_timezone.utc)


class FoundAnswersMixin:
    """For a TestCase with tests.support.rounds.CustomerCase: the reviewer's client, the answers endpoint, and the
    searched and automatic rounds."""

    def setUp(self):
        super().setUp()
        self.client = self.client_for(self.reviewer)

    def send(self, enc, body, client=None):
        return (client or self.client).post(f'/api/encounters/{enc.pk}/answers', data=json.dumps(body),
                                            content_type='application/json')

    def searched(self, *, questions=QUESTIONS, **kwargs):
        """An encounter (pasted text) whose round 1 is done, asked ``questions`` and searched: its found answer to q1,
        accepted, that nobody has acted on."""
        enc = self.encounter(pdf=False, **kwargs)
        round_ = r.write_round(enc, codes=CODES, questions=questions)
        return enc, round_, found(round_)

    def automatic(self, enc, round_, *rows, questions=(), at=None, state_=Round.DONE):
        """The automatic round of mode auto (R3-12): ``rows`` used with no actor (at ``at``), then round N+1 - trigger
        answers, automatic_from round N - its context naming the found answers it was coded with. Done, with two ready
        lines (L1 45385, L2 45380) and asking ``questions``, unless ``state_`` says otherwise: a queued or running one has
        no codes yet and its code job ('code:<round>'), queued, or running as the worker's claim leaves it."""
        for row in rows:
            act(row, Action.USED_AUTO, at=at)
        done = state_ == Round.DONE
        auto = r.write_round(enc, state_=state_, codes=[r.row('45385', 'ready'), r.row('45380', 'ready')] if done else (),
                             questions=questions, trigger=Round.ANSWERS)
        Round.objects.filter(pk=auto.pk).update(context={**auto.context, 'found': [entry(row) for row in rows]},
                                                automatic_from=round_)
        auto.refresh_from_db()
        if state_ in (Round.QUEUED, Round.RUNNING):
            job = jobs.enqueue(jobs.CODE, encounter=enc, revision=auto.revision, key=f'{jobs.CODE}:{auto.pk}',
                               requested_by=self.reviewer)
            if state_ == Round.RUNNING:
                models.Job.objects.filter(pk=job.pk).update(state=models.Job.RUNNING, started_at=auto.started_at,
                                                            attempts=1)
        return auto

    def members_round(self, enc, row, state_=Round.DONE):
        """Round N+1 started by a member's "Use" of the found answer ``row`` (R3-14): ``row`` used by the reviewer, then a
        round of trigger answers with no automatic_from, its context naming ``row``. Done with one ready line (L1 45385),
        unless ``state_`` says otherwise: a queued one has no codes yet and its code job ('code:<round>'), queued."""
        act(row, Action.USED, actor=self.reviewer)
        done = state_ == Round.DONE
        mine = r.write_round(enc, state_=state_, codes=[r.row('45385', 'ready')] if done else (), trigger=Round.ANSWERS)
        Round.objects.filter(pk=mine.pk).update(context={**mine.context, 'found': [entry(row)]})
        mine.refresh_from_db()
        if state_ == Round.QUEUED:
            jobs.enqueue(jobs.CODE, encounter=enc, revision=mine.revision, key=f'{jobs.CODE}:{mine.pk}',
                         requested_by=self.reviewer)
        return mine

    def snapshot(self, enc):
        """What an act on ``enc`` could record: its acts, answers, rounds, audit rows and values."""
        return (Action.objects.filter(found_answer__round__encounter=enc).count(),
                models.CodingAnswer.objects.filter(encounter=enc).count(), Round.objects.filter(encounter=enc).count(),
                models.AuditEvent.objects.filter(encounter=enc).count(),
                models.Encounter.objects.get(pk=enc.pk).user_values)

    def refused(self, enc, body, status, message, client=None):
        """``body`` refused with ``status`` and ``message``, nothing recorded: no act, answer, round, audit row or value."""
        before = self.snapshot(enc)
        response = self.send(enc, body, client)
        self.assertEqual((response.status_code, response.json().get('error')), (status, message), response.content[:400])
        self.assertEqual(self.snapshot(enc), before)
        return response

    def accepted(self, enc, body, client=None):
        """``body`` accepted (201): the round it started, as the endpoint answers it."""
        response = self.send(enc, body, client)
        self.assertEqual(response.status_code, 201, response.content[:400])
        return response.json()['round']
