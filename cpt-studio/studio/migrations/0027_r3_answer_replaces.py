# Release 3 (FEATURES-SPEC R3-14 and section 6; D-F-22, D-F-33; ruling D-X-51): a member's answer that replaces a found
# answer, or is a passage he chose from one, on studio_codinganswer alone.
#
# CodingAnswer.replaces_found and CodingAnswer.chosen_from are nullable foreign keys to FoundAnswer with no database
# default, so release 2's inserts leave them NULL (ops/install.py migration_verdict: "nullable"). Each locks
# studio_codinganswer - the one table a release-2 pair reads or writes that this migration names - and studio_foundanswer,
# created by 0025 and idle while release 2 runs (ruling D-X-51 (a); ops/test_install_fk_targets.py). Both keys are
# index-adding AddFields on that one table (ruling D-X-51 (d); ops/test_install.py's one-table rule).

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('studio', '0026_r3_found_actions'),
    ]

    operations = [
        migrations.AddField(
            model_name='codinganswer',
            name='replaces_found',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='studio.foundanswer'),
        ),
        migrations.AddField(
            model_name='codinganswer',
            name='chosen_from',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='studio.foundanswer'),
        ),
    ]
