# Release 3 (R3-8 and section 6; D430, D-X-51): a coding round's diagnoses, on studio_codinground alone.
#
# A round coded with ICD-10 on keeps its diagnoses (the reader's D rows and the checker's E rows, each with the official
# list's reference) and its lookups of the official lists in two columns of its own, never inside codes, which release 2
# reads as procedures: after a switch-back they are simply not shown. Two nullable JSON columns with no database default,
# so release 2's web and worker insert rows that leave them NULL and read none of them (ops/install.py migration_verdict:
# "nullable"); no index, constraint, SQL or Python. Adding a nullable column takes a brief exclusive lock on its one
# table, under the 5 s lock timeout with its retries (RELEASE-2-SPEC R2-23's one-table rule).
#
# It follows 0022_r3_icd10cm (lane R) in release 3's chain. Lane R's migration is not on this branch yet, so 0023 names
# release 2's last migration for now; when 0022 arrives (the lead's merge of lane R's head or of main), this dependency
# becomes ('studio', '0022_r3_icd10cm') in that same merge - ops/test_install_harness2.py's chain test fails until it
# does, as Django's own makemigrations check does (two leaves).

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('studio', '0021_r2_round_sweep'),
    ]

    operations = [
        migrations.AddField(
            model_name='codinground',
            name='diagnoses',
            field=models.JSONField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='codinground',
            name='diagnosis_reference',
            field=models.JSONField(blank=True, null=True),
        ),
    ]
