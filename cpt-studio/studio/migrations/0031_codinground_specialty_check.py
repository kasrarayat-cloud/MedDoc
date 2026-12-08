# D572 (the build specification DESIGN.md 2.2 and 2.3): the specialty check's record of a round, on studio_codinground
# alone (its own migration: ops/test_install_fk_targets.py allows a migration one table a running release reads or
# writes).
#
# CodingRound.specialty_check (JSON) holds what studio.specialty.gate decided for the round - the outcome, who settled
# it, the three reads, the verified words of the document a stop shows, and the person's choice - which is content, read
# by an operator only through the console's content opening. Nullable with no database default, so release 4.1's
# worker, which never names it, inserts NULL and runs on this schema unchanged (precedent: 0024_r3_round_answers). No
# index: a round's record is read with the round.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('studio', '0030_workspace_added_specialties'),
    ]

    operations = [
        migrations.AddField(
            model_name='codinground',
            name='specialty_check',
            field=models.JSONField(blank=True, null=True),
        ),
    ]
