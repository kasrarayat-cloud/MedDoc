# Dictation Studio's own migration chain (SPEC 6.4, DS-5; BUILD-PLAN 2.6, D-DB-8), on studio's leaf 0028 (release
# 3's). Additive only, each model created whole in one migration, at most one existing (studio) table named, no
# RunPython and no RunSQL (ops/install.py migration_verdict judges each as safe).
# 0007: Dictation.choose_mode (lane B's B2, Auto mode: the lead's D777; its BUILD-PLAN 4.5 and 4.6), how the note type
# is chosen - 'doctor' or 'auto' - added NOT NULL with a DATABASE default ('doctor'), so every dictation made before
# this migration is one whose doctor chose its type, and so is a row the previous release inserts during the overlap or
# after a rollback (it names no mode): the installer reads it safe as "NOT NULL with a database default". Names no
# existing table of another app.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('dictation', '0006_link'),
    ]

    operations = [
        migrations.AddField(
            model_name='dictation',
            name='choose_mode',
            field=models.CharField(db_default='doctor', default='doctor', max_length=10),
        ),
    ]
