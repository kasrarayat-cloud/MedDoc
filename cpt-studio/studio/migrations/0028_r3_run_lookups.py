# Release 3 (FEATURES-SPEC R3-11, R3-13 and section 6; D-F-14, D-F-22; ruling D-X-51): a round's runs of the four coding
# purposes, on studio_providerrun alone.
#
# studio_run_round3 is Django's own non-unique Index on scope -> 'round', partial over the four purposes a round sends -
# the reader's and the checker's (release 2's studio_run_round, which stays) and the document search's two - so a lookup
# of every run of a round (spend, the stale sweep, the operator's round card, the installer's close) reads its round's
# runs instead of every run. It refuses no write, so release 2's web and worker run on this schema unchanged
# (ops/install.py migration_verdict), and CREATE INDEX takes a SHARE lock on its one table (R2-23's rule).

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('studio', '0027_r3_answer_replaces'),
    ]

    operations = [
        migrations.AddIndex(
            model_name='providerrun',
            index=models.Index(models.F('scope__round'), condition=models.Q(('purpose__in', ['coding_reader', 'coding_checker', 'answer_finder', 'answer_checker'])), name='studio_run_round3'),
        ),
    ]
