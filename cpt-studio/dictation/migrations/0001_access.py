# Dictation Studio's own migration chain (SPEC 6.4, DS-5; BUILD-PLAN 2.6, D-DB-8), on studio's leaf 0028 (release
# 3's); lane F owns every Dictation migration. Additive only, each model created whole in one migration, at most one
# existing (studio) table named, no RunPython and no RunSQL (ops/install.py migration_verdict judges each as safe).
# 0001: the practice switch's rows, DictationAccess (DS-4). Names one existing table: studio_workspace.

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('studio', '0028_r3_run_lookups'),
    ]

    operations = [
        migrations.CreateModel(
            name='DictationAccess',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('on', models.BooleanField()),
                ('by', models.CharField(max_length=120)),
                ('reason_sha256', models.CharField(max_length=64)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('workspace', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='+', to='studio.workspace')),
            ],
            options={
                'ordering': ['id'],
            },
        ),
    ]
