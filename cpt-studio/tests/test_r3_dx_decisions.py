"""Release 3, R3-9 (lane C; D430, D-F-7, D-F-37, D-F-51, D-X-70): deciding diagnoses, and the encounter state.

A diagnosis line (D1.., E1..) is decided exactly as a code line - the same CodeDecision table, sequence, undo rule and
allowed actions - with its own exact attestation, and never with the code's (nor a code line with the diagnosis's). A
diagnosis whose code no CodeDecision can hold has no action and counts as not_supported, so it never keeps a document in
the queue. On real documents (SYNTHETIC_ONLY off: reachable only under override_settings, D-X-70) an agent's approval
of a diagnosis, or of any line of a round whose context carried found answers, is refused 403 with its sentence; with
SYNTHETIC_ONLY on, as through all of release 3's synthetic life, agents act as today. Synthetic data only."""
import json

from django.test import TestCase, override_settings

from studio import decisions, models, state
from tests.support import rounds as r

Round, Decision = models.CodingRound, models.CodeDecision
# R3-9's attestation texts, exactly as the specification gives them (copied here, so this pin never moves with the code)
HUMAN_DIAGNOSIS = ("I read the whole source document, not only the quoted passages, and the treating provider's "
                   'documentation supports this diagnosis for this encounter. The coding review can be wrong. This '
                   'synthetic review is not clinical approval or billing advice.')
AGENT_DIAGNOSIS = ("I am an automated agent. I read the whole source document, not only the quoted passages, and the "
                   "treating provider's documentation supports this diagnosis for this encounter. The coding review "
                   'can be wrong. This agent-executed synthetic review is not clinical approval or billing advice.')


dx_row = r.diagnosis_row  # one diagnosis row as combine stores it, with its reference (tests.support.rounds)


class DiagnosisDecisionCase(r.CustomerCase, TestCase):
    def setUp(self):
        super().setUp()
        self.enc = self.encounter()
        self.round = r.write_round(self.enc, codes=[r.row('45385', 'ready')])
        self.set_diagnoses([dx_row('D1', 'K63.5', 'ready'), dx_row('D2', 'Z12.11', 'needs_review'),
                            dx_row('D3', 'K21.0', 'needs_answer'), dx_row('D4', 'K57.30', 'not_supported'),
                            dx_row('E1', 'K57.30', 'needs_review', listed_by='checker')])

    def set_diagnoses(self, rows, context=None):
        fields = {'diagnoses': rows}
        if context is not None:
            fields['context'] = context
        Round.objects.filter(pk=self.round.pk).update(**fields)
        self.round.refresh_from_db()
        state.refresh(self.enc)

    def record(self, line, code, action, *, user=None, ack=None, decision=None):
        user = user or self.reviewer
        membership = models.Membership.objects.get(user=user, workspace=self.ws)
        return decisions.record(self.enc, user, membership, round_number=self.round.number, line=line, code=code,
                                action=action, acknowledgement=ack or '', decision=decision)

    def refused(self, status, message, *args, **kwargs):
        with self.assertRaises(decisions.Refused) as caught:
            self.record(*args, **kwargs)
        self.assertEqual((caught.exception.status, caught.exception.message), (status, message))


class DecidingDiagnosesTests(DiagnosisDecisionCase):
    def test_the_attestation_texts_are_r3_9_s_and_served_by_kind(self):
        self.assertEqual(decisions.DIAGNOSIS_ACKNOWLEDGEMENTS, {'human': HUMAN_DIAGNOSIS, 'agent': AGENT_DIAGNOSIS})
        self.assertEqual(decisions.diagnosis_acknowledgement_for(self.reviewer), HUMAN_DIAGNOSIS)
        self.assertEqual(decisions.diagnosis_acknowledgement_for(self.agent), AGENT_DIAGNOSIS)
        self.assertEqual(decisions.diagnosis_acknowledgement_for(object()), '')
        # the two attestations share no text: one can never stand for the other
        self.assertFalse(set(decisions.DIAGNOSIS_ACKNOWLEDGEMENTS.values()) & set(decisions.ACKNOWLEDGEMENTS.values()))

    def test_a_diagnosis_line_is_approved_rejected_and_undone_like_a_code_line(self):
        approved = self.record('D1', 'K63.5', Decision.APPROVE, ack=HUMAN_DIAGNOSIS)
        self.assertEqual((approved.line, approved.code, approved.action, approved.acknowledgement),
                         ('D1', 'K63.5', 'approve', HUMAN_DIAGNOSIS))
        self.record('E1', 'K57.30', Decision.REJECT)
        self.refused(409, decisions.DECIDED_ALREADY, 'D1', 'K63.5', Decision.APPROVE, ack=HUMAN_DIAGNOSIS)
        self.record('D1', 'K63.5', Decision.REVOKE, decision=str(approved.pk))
        self.assertNotIn('D1', state.current_decisions(self.round))
        self.record('D1', 'K63.5', Decision.REJECT)
        self.assertEqual({line: row.action for line, row in state.current_decisions(self.round).items()},
                         {'E1': 'reject', 'D1': 'reject'})
        audit = models.AuditEvent.objects.filter(encounter=self.enc, event='decision.recorded').last()
        self.assertEqual((audit.data['line'], audit.data['code']), ('D1', 'K63.5'))

    def test_the_code_attestation_is_refused_on_a_diagnosis_line_and_the_reverse(self):
        self.refused(400, decisions.ATTESTATION_REFUSED, 'D1', 'K63.5', Decision.APPROVE,
                     ack=decisions.ACKNOWLEDGEMENTS['human'])
        self.refused(400, decisions.ATTESTATION_REFUSED, 'L1', '45385', Decision.APPROVE, ack=HUMAN_DIAGNOSIS)
        self.refused(400, decisions.ATTESTATION_REFUSED, 'D1', 'K63.5', Decision.APPROVE, ack=AGENT_DIAGNOSIS)
        self.record('L1', '45385', Decision.APPROVE, ack=decisions.ACKNOWLEDGEMENTS['human'])  # control: each its own
        self.record('D2', 'Z12.11', Decision.APPROVE, ack=HUMAN_DIAGNOSIS)

    def test_a_needs_answer_or_not_supported_diagnosis_is_never_decided(self):
        self.refused(409, decisions.NOT_DECIDABLE['needs_answer'], 'D3', 'K21.0', Decision.APPROVE, ack=HUMAN_DIAGNOSIS)
        self.refused(409, decisions.NOT_DECIDABLE['not_supported'], 'D4', 'K57.30', Decision.REJECT)

    def test_a_line_neither_list_holds_or_with_another_code_is_refused(self):
        self.refused(409, decisions.NOT_IN_ROUND, 'D9', 'K63.5', Decision.REJECT)
        self.refused(409, decisions.NOT_IN_ROUND, 'D1', 'K63.9', Decision.REJECT)
        self.refused(409, decisions.NOT_IN_ROUND, 'E1', 'K63.5', Decision.REJECT)

    def test_the_decision_limits_are_one_rule_read_from_the_state(self):
        self.assertIs(decisions.decidable_code, state.decidable_code)
        self.assertEqual((decisions.CODE_CHARS, decisions.LINE_CHARS), (8, 4))
        self.assertEqual(decisions.decidable_code({'line': 'D12', 'code': 'S72.001A'}), 'S72.001A')  # both fit
        for row in ({'line': 'D1', 'code': 'Z86.0100 '}, {'line': 'D1', 'code': 'K63.5 (polyp)'},
                    {'line': 'D1000', 'code': 'K63.5'}, {'line': 'D1', 'code': '  '}):
            with self.subTest(row=row):
                self.assertEqual(decisions.decidable_code(row), '')


class UndecidableDiagnosisTests(DiagnosisDecisionCase):
    """C-14 (D-F-51): a diagnosis whose code no CodeDecision can hold has no action and counts as not_supported."""

    def test_it_has_no_action_and_never_keeps_the_document_in_the_queue(self):
        self.set_diagnoses([dx_row('D1', 'K63.5 (polyp)', 'ready'), dx_row('D2', 'Z86.0100 ', 'needs_review')])
        for row in self.round.diagnoses:
            with self.subTest(code=row['code']):
                self.assertEqual(decisions.allowed_actions(row, None, True), [])
        self.refused(409, 'This code cannot be decided here.', 'D1', 'K63.5 (polyp)', Decision.APPROVE,
                     ack=HUMAN_DIAGNOSIS)
        self.assertEqual(state.compute(self.enc), 'ready')  # L1 still waits
        self.record('L1', '45385', Decision.APPROVE, ack=decisions.ACKNOWLEDGEMENTS['human'])
        self.assertEqual(state.compute(self.enc), 'reviewed')  # the two undecidable diagnoses keep nothing waiting
        self.assertEqual([row['status'] for row in Round.objects.get(pk=self.round.pk).diagnoses],
                         ['ready', 'needs_review'])  # the stored rows are never changed


class AgentOnRealDocumentsTests(DiagnosisDecisionCase):
    """D-F-37 and D-X-70: tested under override_settings(SYNTHETIC_ONLY=False), the release that opens real documents
    checks them again."""

    def test_an_agents_diagnosis_approval_is_refused_on_real_documents_and_accepted_on_synthetic_ones(self):
        with override_settings(SYNTHETIC_ONLY=False):
            self.refused(403, decisions.PERSON_APPROVES, 'D1', 'K63.5', Decision.APPROVE, user=self.agent,
                         ack=AGENT_DIAGNOSIS)
            # a diagnosis the checker found (E) too: D-F-37 covers D and E lines (refutation round 1, C-r1-routing-1)
            self.refused(403, decisions.PERSON_APPROVES, 'E1', 'K57.30', Decision.APPROVE, user=self.agent,
                         ack=AGENT_DIAGNOSIS)
            self.record('L1', '45385', Decision.APPROVE, user=self.agent, ack=decisions.ACKNOWLEDGEMENTS['agent'])
            self.record('D2', 'Z12.11', Decision.REJECT, user=self.agent)  # only an approval is a person's to give
            self.record('E1', 'K57.30', Decision.APPROVE, ack=HUMAN_DIAGNOSIS)  # a person approves
        self.record('D1', 'K63.5', Decision.APPROVE, user=self.agent, ack=AGENT_DIAGNOSIS)  # synthetic: as today
        self.set_diagnoses(self.round.diagnoses + [dx_row('E2', 'K21.00', 'needs_review', listed_by='checker')])
        self.record('E2', 'K21.00', Decision.APPROVE, user=self.agent, ack=AGENT_DIAGNOSIS)  # synthetic: an E line too

    def test_any_line_of_a_round_whose_context_carried_found_answers_needs_a_person_on_real_documents(self):
        context = {**self.round.context, 'found': [{'question': 'Q?', 'reading': 'R.', 'quotes': []}]}
        self.set_diagnoses(self.round.diagnoses, context=context)
        with override_settings(SYNTHETIC_ONLY=False):
            self.refused(403, decisions.PERSON_APPROVES, 'L1', '45385', Decision.APPROVE, user=self.agent,
                         ack=decisions.ACKNOWLEDGEMENTS['agent'])
            self.set_diagnoses(self.round.diagnoses, context={**context, 'found': []})  # none carried: as today
            self.record('L1', '45385', Decision.APPROVE, user=self.agent, ack=decisions.ACKNOWLEDGEMENTS['agent'])

    def test_the_refusal_s_sentence_reaches_the_page(self):
        with override_settings(SYNTHETIC_ONLY=False):
            client = self.client_for(self.agent)
            response = client.post(f'/api/encounters/{self.enc.pk}/decisions', data=json.dumps(
                {'round': self.round.number, 'line': 'D1', 'code': 'K63.5', 'action': 'approve',
                 'acknowledgement': AGENT_DIAGNOSIS, 'note': ''}), content_type='application/json')
        self.assertEqual((response.status_code, response.json()['error']), (403, decisions.PERSON_APPROVES))
        self.assertFalse(Decision.objects.filter(round=self.round, line='D1').exists())


class StateWithDiagnosesTests(DiagnosisDecisionCase):
    """R2-25's state table, changed on purpose (R3-9): diagnoses count as code lines."""

    def test_the_state_reads_diagnosis_lines_as_code_lines(self):
        self.set_diagnoses([dx_row('D1', 'K21.0', 'needs_answer')])
        self.assertEqual(state.compute(self.enc), 'awaiting_answer')
        self.set_diagnoses([dx_row('D1', 'K63.5', 'needs_review')])
        self.record('L1', '45385', Decision.APPROVE, ack=decisions.ACKNOWLEDGEMENTS['human'])
        self.assertEqual(state.compute(self.enc), 'needs_review')  # the diagnosis still waits
        self.set_diagnoses([dx_row('D1', 'K63.5', 'ready')])
        self.assertEqual(state.compute(self.enc), 'ready')
        self.record('D1', 'K63.5', Decision.APPROVE, ack=HUMAN_DIAGNOSIS)
        self.assertEqual(state.compute(self.enc), 'reviewed')
        self.set_diagnoses([dx_row('D1', 'K63.5', 'not_supported')])
        self.assertEqual(state.compute(self.enc), 'reviewed')  # L1's approval stands; nothing else to decide

    def test_a_checker_found_diagnosis_counts_as_a_code_line(self):
        # refutation round 1, C-r1-routing-0: an E line the checker found keeps the document waiting until it is decided
        self.set_diagnoses([dx_row('E1', 'K57.30', 'needs_review', listed_by='checker')])
        self.record('L1', '45385', Decision.APPROVE, ack=decisions.ACKNOWLEDGEMENTS['human'])
        self.assertEqual(state.compute(self.enc), 'needs_review')  # E1 still waits
        self.record('E1', 'K57.30', Decision.APPROVE, ack=HUMAN_DIAGNOSIS)
        self.assertEqual(state.compute(self.enc), 'reviewed')

    def test_the_state_reads_a_diagnosis_s_final_status_not_its_listed_one(self):
        # refutation round 1, C-r1-routing-0: combine sends a D line to review on any disagreement, missing or unplaced
        # review, or a status the instructions do not allow - its stored status, never the one the reader listed, counts
        self.record('L1', '45385', Decision.APPROVE, ack=decisions.ACKNOWLEDGEMENTS['human'])
        for listed in ('ready', 'confirmed'):  # the check disagreed; a status the instructions do not allow
            with self.subTest(listed_status=listed):
                self.set_diagnoses([{**dx_row('D1', 'K63.5', 'needs_review'), 'listed_status': listed}])
                self.assertEqual(state.compute(self.enc), 'needs_review')

    def test_a_round_with_only_diagnoses_is_not_no_codes(self):
        Round.objects.filter(pk=self.round.pk).update(codes=[])
        self.set_diagnoses([dx_row('D1', 'K63.5', 'ready')])
        self.assertEqual(state.compute(self.enc), 'ready')

    def test_an_undecidable_diagnosis_needing_an_answer_counts_as_not_supported(self):
        self.set_diagnoses([dx_row('D1', 'K63.5 (polyp)', 'needs_answer')])
        self.assertEqual(state.compute(self.enc), 'ready')  # never awaiting_answer for a line no decision can hold
        self.assertEqual(state.diagnosis_lines(self.round), [{**dx_row('D1', 'K63.5 (polyp)', 'needs_answer'),
                                                              'status': 'not_supported'}])

    def test_a_round_without_diagnoses_derives_as_release_2(self):
        Round.objects.filter(pk=self.round.pk).update(diagnoses=None)
        self.round.refresh_from_db()
        self.assertEqual(state.diagnosis_lines(self.round), [])
        self.assertEqual(state.compute(self.enc), 'ready')
