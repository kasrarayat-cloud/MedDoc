# Dictation Studio's own migration chain (SPEC 6.4, DS-5; BUILD-PLAN 2.6, D-DB-8), on studio's leaf 0028 (release
# 3's); lane F owns every Dictation migration. Additive only, each model created whole in one migration, at most one
# existing (studio) table named, no RunPython and no RunSQL (ops/install.py migration_verdict judges each as safe).
# 0006: DictationLink, the document a signed dictation became. Names one existing table: studio_sourcerevision.

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('dictation', '0005_signature'),
        ('studio', '0028_r3_run_lookups'),
    ]

    operations = [
        migrations.CreateModel(
            name='DictationLink',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('text_sha256', models.CharField(max_length=64)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('dictation', models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name='link', to='dictation.dictation')),
                ('revision', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='+', to='studio.sourcerevision')),
                ('signature', models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name='link', to='dictation.notesignature')),
            ],
            options={
                'abstract': False,
            },
        ),
    ]
