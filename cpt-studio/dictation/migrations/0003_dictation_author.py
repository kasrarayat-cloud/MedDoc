# Dictation Studio's own migration chain (SPEC 6.4, DS-5; BUILD-PLAN 2.6, D-DB-8), on studio's leaf 0028 (release
# 3's); lane F owns every Dictation migration. Additive only, each model created whole in one migration, at most one
# existing (studio) table named, no RunPython and no RunSQL (ops/install.py migration_verdict judges each as safe).
# 0003: the links to accounts (the author, the attester, the requesters, who confirmed, edited and decided), each a
# nullable AddField on a table 0002 created. Names one existing table: studio_user.

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('dictation', '0002_dictation'),
        # release 4's image gate reads every class value but operations as a literal (ops/install.py
        # _unread_shape, round 4 of its lane RL): ('studio', '__first__') is exactly what
        # migrations.swappable_dependency(settings.AUTH_USER_MODEL) gives, AUTH_USER_MODEL being 'studio.User'
        ('studio', '__first__'),
    ]

    operations = [
        migrations.AddField(
            model_name='dictation',
            name='attested_by',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddField(
            model_name='dictation',
            name='author',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddField(
            model_name='dictationjob',
            name='requested_by',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddField(
            model_name='dictationrun',
            name='requested_by',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddField(
            model_name='notedecision',
            name='decided_by',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddField(
            model_name='noteedit',
            name='created_by',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddField(
            model_name='transcriptversion',
            name='created_by',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to=settings.AUTH_USER_MODEL),
        ),
    ]
