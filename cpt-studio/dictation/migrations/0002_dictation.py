# Dictation Studio's own migration chain (SPEC 6.4, DS-5; BUILD-PLAN 2.6, D-DB-8), on studio's leaf 0028 (release
# 3's); lane F owns every Dictation migration. Additive only, each model created whole in one migration, at most one
# existing (studio) table named, no RunPython and no RunSQL (ops/install.py migration_verdict judges each as safe).
# 0002: a dictation and its working rows, each created whole (Dictation, AudioSegment, DictationJob, DictationRun,
# DictationHold and its release, TranscriptVersion, NoteDraft, NoteEdit, NoteDecision). Names one existing table:
# studio_workspace; the links to accounts come in 0003.

import django.db.models.deletion
import django.utils.timezone
import uuid
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('dictation', '0001_access'),
        ('studio', '0028_r3_run_lookups'),
    ]

    operations = [
        migrations.CreateModel(
            name='DictationHold',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('account', models.CharField(max_length=20)),
                ('reason', models.CharField(max_length=20)),
                ('http_status', models.PositiveIntegerField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'ordering': ['id'],
            },
        ),
        migrations.CreateModel(
            name='Dictation',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('client_key', models.UUIDField(editable=False)),
                ('attested_at', models.DateTimeField()),
                ('template_id', models.CharField(max_length=60)),
                ('template_version', models.PositiveIntegerField()),
                ('template_sha256', models.CharField(max_length=64)),
                ('typed', models.JSONField(default=dict)),
                ('state', models.CharField(default='recording', max_length=20)),
                ('failure_kind', models.CharField(blank=True, max_length=30)),
                ('mic_settings', models.JSONField(default=dict)),
                ('segment_count', models.PositiveIntegerField(blank=True, null=True)),
                ('byte_total', models.BigIntegerField(blank=True, null=True)),
                ('capture_drift_takes', models.PositiveIntegerField(blank=True, null=True)),
                ('capture_clipped_takes', models.PositiveIntegerField(blank=True, null=True)),
                ('wav_name', models.CharField(blank=True, max_length=80)),
                ('wav_sha256', models.CharField(blank=True, max_length=64)),
                ('wav_size', models.BigIntegerField(blank=True, null=True)),
                ('audio_ms', models.PositiveIntegerField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('last_change_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('finished_at', models.DateTimeField(blank=True, null=True)),
                ('signed_at', models.DateTimeField(blank=True, null=True)),
                ('audio_deleted_at', models.DateTimeField(blank=True, null=True)),
                ('workspace', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='+', to='studio.workspace')),
            ],
            options={
                'ordering': ['created_at'],
            },
        ),
        migrations.CreateModel(
            name='AudioSegment',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('index', models.PositiveSmallIntegerField()),
                ('client_key', models.UUIDField()),
                ('size', models.PositiveIntegerField()),
                ('sha256', models.CharField(max_length=64)),
                ('request_id', models.CharField(blank=True, max_length=64)),
                ('stored_name', models.CharField(max_length=80)),
                ('presses', models.TextField(blank=True)),
                ('prerolls', models.TextField(blank=True)),
                ('releases', models.TextField(blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('removed_at', models.DateTimeField(blank=True, null=True)),
                ('dictation', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='segments', to='dictation.dictation')),
            ],
            options={
                'ordering': ['dictation', 'index'],
            },
        ),
        migrations.CreateModel(
            name='DictationHoldRelease',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('released_by', models.CharField(max_length=120)),
                ('note', models.TextField()),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('hold', models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name='release', to='dictation.dictationhold')),
            ],
            options={
                'abstract': False,
            },
        ),
        migrations.CreateModel(
            name='DictationJob',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('kind', models.CharField(max_length=12)),
                ('state', models.CharField(default='queued', max_length=10)),
                ('params', models.JSONField(default=dict)),
                ('attempts', models.PositiveIntegerField(default=0)),
                ('error', models.TextField(blank=True)),
                ('result', models.JSONField(default=dict)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('started_at', models.DateTimeField(blank=True, null=True)),
                ('beat_at', models.DateTimeField(blank=True, null=True)),
                ('finished_at', models.DateTimeField(blank=True, null=True)),
                ('dictation', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='jobs', to='dictation.dictation')),
            ],
            options={
                'ordering': ['created_at'],
            },
        ),
        migrations.CreateModel(
            name='DictationRun',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('purpose', models.CharField(max_length=12)),
                ('account', models.CharField(max_length=20)),
                ('state', models.CharField(default='reserved', max_length=10)),
                ('sent', models.BooleanField(default=False)),
                ('adapter_version', models.CharField(blank=True, max_length=40)),
                ('request_sha256', models.CharField(max_length=64)),
                ('request_body', models.JSONField(default=dict)),
                ('audio_sha256', models.CharField(blank=True, max_length=64)),
                ('text_sha256', models.CharField(blank=True, max_length=64)),
                ('requested_model', models.CharField(blank=True, max_length=100)),
                ('returned_model', models.CharField(blank=True, max_length=100)),
                ('authorization_ref', models.CharField(blank=True, max_length=200)),
                ('worst_case_units', models.BigIntegerField(blank=True, null=True)),
                ('worst_case_basis', models.CharField(blank=True, max_length=200)),
                ('cost_units', models.BigIntegerField(blank=True, null=True)),
                ('http_status', models.PositiveIntegerField(blank=True, null=True)),
                ('response_sha256', models.CharField(blank=True, max_length=64)),
                ('response_bytes', models.BinaryField(blank=True, default=bytes)),
                ('latency_ms', models.FloatField(blank=True, null=True)),
                ('usage', models.JSONField(default=dict)),
                ('usage_basis', models.CharField(blank=True, max_length=200)),
                ('transcription_id', models.CharField(blank=True, max_length=64)),
                ('provider_request_id', models.CharField(blank=True, max_length=120)),
                ('response_id', models.CharField(blank=True, max_length=140)),
                ('outcome', models.CharField(blank=True, max_length=20)),
                ('hold_reason', models.CharField(blank=True, max_length=20)),
                ('error', models.TextField(blank=True)),
                ('duration_mismatch', models.BooleanField(default=False)),
                ('reconciled_by', models.CharField(blank=True, max_length=120)),
                ('reconciled_at', models.DateTimeField(blank=True, null=True)),
                ('reconciliation_note', models.TextField(blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('started_at', models.DateTimeField(blank=True, null=True)),
                ('finished_at', models.DateTimeField(blank=True, null=True)),
                ('dictation', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='runs', to='dictation.dictation')),
                ('job', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='runs', to='dictation.dictationjob')),
                ('reused_from', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='reuses', to='dictation.dictationrun')),
            ],
            options={
                'ordering': ['created_at'],
            },
        ),
        migrations.AddField(
            model_name='dictationhold',
            name='run',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='holds', to='dictation.dictationrun'),
        ),
        migrations.CreateModel(
            name='NoteDraft',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('template_id', models.CharField(max_length=60)),
                ('template_version', models.PositiveIntegerField()),
                ('template_sha256', models.CharField(max_length=64)),
                ('answer', models.JSONField(default=dict)),
                ('answer_sha256', models.CharField(max_length=64)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('replaced_at', models.DateTimeField(blank=True, null=True)),
                ('dictation', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='drafts', to='dictation.dictation')),
                ('run', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='+', to='dictation.dictationrun')),
            ],
            options={
                'ordering': ['id'],
            },
        ),
        migrations.CreateModel(
            name='NoteDecision',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('start', models.PositiveIntegerField()),
                ('end', models.PositiveIntegerField()),
                ('choice', models.CharField(max_length=24)),
                ('data', models.JSONField(default=dict)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('draft', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='decisions', to='dictation.notedraft')),
            ],
            options={
                'ordering': ['id'],
            },
        ),
        migrations.CreateModel(
            name='NoteEdit',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('op', models.JSONField()),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('draft', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='edits', to='dictation.notedraft')),
            ],
            options={
                'ordering': ['id'],
            },
        ),
        migrations.CreateModel(
            name='TranscriptVersion',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('kind', models.CharField(max_length=10)),
                ('text', models.TextField()),
                ('words', models.JSONField(default=list)),
                ('segments', models.JSONField(default=list)),
                ('sha256', models.CharField(max_length=64)),
                ('counts', models.JSONField(default=dict)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('dictation', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='transcripts', to='dictation.dictation')),
                ('run', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='dictation.dictationrun')),
            ],
            options={
                'ordering': ['id'],
            },
        ),
        migrations.AddField(
            model_name='notedraft',
            name='transcript',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='+', to='dictation.transcriptversion'),
        ),
        migrations.AddIndex(
            model_name='dictation',
            index=models.Index(condition=models.Q(('audio_deleted_at__isnull', True), ('signed_at__isnull', False)), fields=['signed_at'], name='dictation_audio_due'),
        ),
        migrations.AddIndex(
            model_name='dictation',
            index=models.Index(condition=models.Q(('signed_at__isnull', True)), fields=['last_change_at'], name='dictation_unsigned_due'),
        ),
        migrations.AddConstraint(
            model_name='dictation',
            constraint=models.UniqueConstraint(fields=('workspace', 'client_key'), name='dictation_one_client_key'),
        ),
        migrations.AddConstraint(
            model_name='audiosegment',
            constraint=models.UniqueConstraint(fields=('dictation', 'index'), name='dictation_one_segment_index'),
        ),
        migrations.AddIndex(
            model_name='dictationjob',
            index=models.Index(fields=['state', 'created_at'], name='dictation_job_claim'),
        ),
        migrations.AddIndex(
            model_name='dictationrun',
            index=models.Index(fields=['request_sha256'], name='dictation_run_request'),
        ),
        migrations.AddIndex(
            model_name='dictationrun',
            index=models.Index(condition=models.Q(('state__in', ['sending', 'reserved'])), fields=['created_at'], name='dictation_run_in_flight'),
        ),
    ]
