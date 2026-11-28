# Dictation Studio's own migration chain (SPEC 6.4, DS-5; BUILD-PLAN 2.6, D-DB-8), on studio's leaf 0028 (release
# 3's); lane F owns every Dictation migration. Additive only, each model created whole in one migration, at most one
# existing (studio) table named, no RunPython and no RunSQL (ops/install.py migration_verdict judges each as safe).
# 0004: the name to print, PrintName (V1-D-3). Names one existing table: studio_membership.

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('dictation', '0003_dictation_author'),
        ('studio', '0028_r3_run_lookups'),
    ]

    operations = [
        migrations.CreateModel(
            name='PrintName',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=120)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('membership', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='+', to='studio.membership')),
            ],
            options={
                'ordering': ['id'],
            },
        ),
    ]
