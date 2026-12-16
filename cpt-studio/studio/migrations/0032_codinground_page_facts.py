# Release 4.5 (D956 row 2, D967): the page check of the PDF a round sends, on studio_codinground alone (its own
# migration: ops/test_install_fk_targets.py allows a migration one table a running release reads or writes).
#
# CodingRound.page_facts (JSON) holds what studio.pagecheck found of the round's PDF - per-page counts, booleans and
# fixed words, never a word of the document - with the warnings derived from them and the check's version. Nullable with
# no database default, so release 4.4's worker and web, which never name it, insert NULL and run on this schema
# unchanged (precedent: 0031_codinground_specialty_check). No index: a round's facts are read with the round.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('studio', '0031_codinground_specialty_check'),
    ]

    operations = [
        migrations.AddField(
            model_name='codinground',
            name='page_facts',
            field=models.JSONField(blank=True, null=True),
        ),
    ]
