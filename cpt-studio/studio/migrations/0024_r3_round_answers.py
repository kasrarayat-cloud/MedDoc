# Release 3 (FEATURES-SPEC R3-11 to R3-13 and section 6; D-F-22; ruling D-X-51): the document search's record and the
# automatic round's origin, on studio_codinground alone.
#
# CodingRound.answer_result (JSON) holds what the answer step recorded of the search (studio.fable.answers.result_record);
# CodingRound.automatic_from names the round an automatic round was started from (policy P1). Both are nullable with no
# database default, so release 2's web and worker, which never name them, insert NULL and run on this schema unchanged
# (ops/install.py migration_verdict: "nullable"). The self key's index and foreign-key constraint name studio_codinground
# only: this migration locks that one table (R2-23's rule; ops/test_install_fk_targets.py counts every table a
# migration locks, its foreign keys' targets included). No foreign key to the answer runs (D-F-22).
#
# Its dependency is the newest migration before it: 0021_r2_round_sweep on lane A's branch, which lanes R (0022) and C
# (0023) work beside; when their migrations reach this branch, this dependency moves to the newest of them in that
# same merge, or Django finds two leaf nodes (ops/test_install_fk_targets.py holds the chain).

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('studio', '0023_r3_round_diagnoses'),
    ]

    operations = [
        migrations.AddField(
            model_name='codinground',
            name='answer_result',
            field=models.JSONField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='codinground',
            name='automatic_from',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='studio.codinground'),
        ),
    ]
