# Dictation Studio's own migration chain (SPEC 6.4, DS-5; BUILD-PLAN 2.6, D-DB-8), on studio's leaf 0028 (release
# 3's); lane F owns every Dictation migration. Additive only, each model created whole in one migration, at most one
# existing (studio) table named, no RunPython and no RunSQL (ops/install.py migration_verdict judges each as safe).
# 0005: NoteSignature, NoteFile, and the vendor-copy queue VendorCopyDeletion with its done row (V1-D-22).
# Names one existing table: studio_user (the signer).

import django.db.models.deletion
import uuid
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('dictation', '0004_print_name'),
        # release 4's image gate reads every class value but operations as a literal (ops/install.py
        # _unread_shape, round 4 of its lane RL): ('studio', '__first__') is exactly what
        # migrations.swappable_dependency(settings.AUTH_USER_MODEL) gives, AUTH_USER_MODEL being 'studio.User'
        ('studio', '__first__'),
    ]

    operations = [
        migrations.CreateModel(
            name='NoteSignature',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('text', models.TextField(blank=True)),
                ('text_sha256', models.CharField(max_length=64)),
                ('shown_sha256', models.CharField(max_length=64)),
                ('signed_at', models.DateTimeField()),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('dictation', models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name='signature', to='dictation.dictation')),
                ('draft', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='+', to='dictation.notedraft')),
                ('print_name', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='+', to='dictation.printname')),
                ('signed_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='+', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'abstract': False,
            },
        ),
        migrations.CreateModel(
            name='VendorCopyDeletion',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('account', models.CharField(max_length=20)),
                ('transcription_id', models.CharField(blank=True, max_length=64)),
                ('no_id', models.BooleanField(default=False)),
                ('workspace_id', models.UUIDField()),
                ('dictation_id', models.UUIDField()),
                ('run_id', models.UUIDField(blank=True, null=True)),
                ('origin', models.CharField(max_length=20)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'ordering': ['id'],
                'indexes': [models.Index(fields=['workspace_id'], name='dictation_copy_workspace'), models.Index(fields=['dictation_id'], name='dictation_copy_dictation')],
                'constraints': [models.UniqueConstraint(fields=('run_id',), name='dictation_one_copy_row_per_run')],
            },
        ),
        migrations.CreateModel(
            name='VendorCopyDeletionDone',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('http_status', models.PositiveIntegerField()),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('queue', models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name='done', to='dictation.vendorcopydeletion')),
            ],
            options={
                'abstract': False,
            },
        ),
        migrations.CreateModel(
            name='NoteFile',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('fmt', models.CharField(max_length=4)),
                ('stored_name', models.CharField(max_length=80)),
                ('download_name', models.CharField(max_length=80)),
                ('sha256', models.CharField(max_length=64)),
                ('size', models.PositiveIntegerField()),
                ('renderer_version', models.CharField(max_length=40)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('signature', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='files', to='dictation.notesignature')),
            ],
            options={
                'constraints': [models.UniqueConstraint(fields=('signature', 'fmt'), name='dictation_one_file_per_format')],
            },
        ),
    ]
