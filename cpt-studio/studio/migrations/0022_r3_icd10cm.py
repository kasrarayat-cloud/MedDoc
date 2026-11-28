# Release 3 (RELEASE-3 R3-2 and section 6; D-X-51): the official ICD-10-CM code lists' two tables, each created with its
# own constraints and index. CreateModel only: two new tables no release-2 web or worker reads, and no foreign key to a
# table this migration does not create, so it locks no existing table (ops/install.py migration_verdict reads it safe;
# ops/test_install_harness2.py pins that verdict). Written by hand from the models (studio/models.py DiagnosisRelease,
# DiagnosisCode); tests/test_models.py's makemigrations --check holds the two equal.

import uuid

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('studio', '0021_r2_round_sweep'),
    ]

    operations = [
        migrations.CreateModel(
            name='DiagnosisRelease',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('version', models.CharField(max_length=60, unique=True)),
                ('fiscal_year', models.SmallIntegerField()),
                ('effective_start', models.DateField()),
                ('fiscal_year_end', models.DateField()),
                ('archive_url', models.CharField(max_length=400)),
                ('archive_name', models.CharField(max_length=200)),
                ('archive_size', models.PositiveIntegerField()),
                ('archive_sha256', models.CharField(max_length=64)),
                ('codes_member', models.CharField(max_length=200)),
                ('codes_sha256', models.CharField(max_length=64)),
                ('order_member', models.CharField(max_length=200)),
                ('order_sha256', models.CharField(max_length=64)),
                ('valid_count', models.PositiveIntegerField()),
                ('header_count', models.PositiveIntegerField()),
                ('retrieved_at', models.DateTimeField()),
                ('loaded_at', models.DateTimeField(auto_now_add=True)),
                ('source_note', models.TextField()),
            ],
            options={
                'constraints': [
                    models.CheckConstraint(condition=models.Q(fiscal_year_end__year=models.F('fiscal_year'),
                                                              fiscal_year_end__month=9, fiscal_year_end__day=30),
                                           name='icd10cm_release_fy_end'),
                    models.CheckConstraint(condition=models.Q(effective_start__lte=models.F('fiscal_year_end')) & (
                        models.Q(effective_start__year=models.F('fiscal_year') - 1, effective_start__month__gte=10)
                        | models.Q(effective_start__year=models.F('fiscal_year'))), name='icd10cm_release_window'),
                    models.CheckConstraint(condition=models.Q(archive_url__regex='^https://([a-z0-9-]+[.])*(cdc|cms)[.]gov/'),
                                           name='icd10cm_release_host'),
                    models.UniqueConstraint(fields=['fiscal_year', 'effective_start'], name='icd10cm_release_start'),
                ],
            },
        ),
        migrations.CreateModel(
            name='DiagnosisCode',
            fields=[
                ('id', models.BigAutoField(primary_key=True, serialize=False)),
                ('release', models.ForeignKey(db_index=False, on_delete=django.db.models.deletion.PROTECT,
                                              related_name='codes', to='studio.diagnosisrelease')),
                ('code', models.CharField(max_length=8)),
                ('valid', models.BooleanField()),
                ('order_number', models.PositiveIntegerField()),
                ('short_title', models.CharField(max_length=60)),
                ('title', models.CharField(max_length=400)),
            ],
            options={
                'constraints': [models.UniqueConstraint(fields=['release', 'code'], name='icd10cm_code_once')],
                'indexes': [models.Index(fields=['release', 'code'], opclasses=['uuid_ops', 'varchar_pattern_ops'],
                                         name='icd10cm_code_prefix')],
            },
        ),
    ]
