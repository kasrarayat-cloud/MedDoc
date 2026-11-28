"""Release 3, the console's part of the document search (FEATURES-SPEC R3-13; ruling D-X-68): the purposes' labels -
jobs.PURPOSE_LABELS, read by the round card and by the standing holds of the console's first page. Synthetic data only;
nothing is sent."""
from __future__ import annotations

from django.test import TestCase, override_settings

from studio import jobs, models, operator
from tests.support import operator as ops
from tests.support import rounds as r
from tests.test_frontend import PLAIN_STATIC


# --- the purposes' labels (D-X-68) ----------------------------------------------------------------------------------------

@override_settings(STORAGES=PLAIN_STATIC)  # the console names its fonts by the static tag (R2-26)
class PurposeLabelTests(r.CustomerCase, TestCase):
    def test_each_of_the_four_purposes_has_its_label_and_they_are_studio_run_round3s(self):
        self.assertEqual(jobs.PURPOSE_LABELS, {'coding_reader': 'Coding review', 'coding_checker': 'Second check',
                                               'answer_finder': 'Document search',
                                               'answer_checker': 'Document search check'})
        self.assertEqual((jobs.ANSWER_FINDER, jobs.ANSWER_CHECKER), ('answer_finder', 'answer_checker'))
        self.assertLessEqual(set(jobs.PURPOSES), set(jobs.PURPOSE_LABELS))
        [index] = [item for item in models.ProviderRun._meta.indexes if item.name == 'studio_run_round3']
        self.assertEqual(index.condition.children, [('purpose__in', list(jobs.PURPOSE_LABELS))])
        self.assertLessEqual(max(map(len, jobs.PURPOSE_LABELS)),
                             models.ProviderRun._meta.get_field('purpose').max_length)

    def test_the_round_card_and_the_standing_holds_name_a_run_by_its_label(self):
        enc = self.done(title='Synthetic labels note')
        reader = models.ProviderRun.objects.get(encounter=enc, purpose=jobs.READER)
        checker = models.ProviderRun.objects.get(encounter=enc, purpose=jobs.CHECKER)
        self.assertEqual((operator.run_view(reader)['role'], operator.run_view(checker)['role']),
                         ('Coding review', 'Second check'))
        models.InterpreterHold.objects.create(reason='auth', http_status=401, vendor_status='authentication_error',
                                              violations=[], run=reader)
        page = ops.admin_client(r.f.user('platform-operator')).get('/ops/').content.decode()
        self.assertIn(f'{reader.pk}</a> (Coding review)', page)
