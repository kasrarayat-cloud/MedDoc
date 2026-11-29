# Release 3 (FEATURES-SPEC R3-13 and section 6; D-F-18, D-F-22; rulings D-X-51 and D-X-58): FoundAnswer, a new table.
#
# One immutable row per askable question of a searched round, accepted or not, with UNIQUE (round, question_key) - a
# constraint on the table this migration creates, which no older revision writes (ops/install.py migration_verdict).
# Its only foreign key to an existing table is its round's: creating it locks studio_codinground (SHARE ROW EXCLUSIVE)
# and no other table a release-2 pair reads or writes (R2-23's rule; ops/test_install_fk_targets.py).

import uuid

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('studio', '0024_r3_round_answers'),
    ]

    operations = [
        migrations.CreateModel(
            name='FoundAnswer',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('question_key', models.CharField(max_length=16)),
                ('question', models.TextField()),
                ('outcome', models.CharField(blank=True, max_length=16)),
                ('answer', models.TextField(blank=True)),
                ('value', models.CharField(blank=True, max_length=200)),
                ('quotes', models.JSONField(default=list)),
                ('checker_citations', models.JSONField(default=list)),
                ('verdict', models.CharField(blank=True, max_length=16)),
                ('alone', models.BooleanField(blank=True, null=True)),
                ('accepted', models.BooleanField(default=False)),
                ('reason', models.CharField(max_length=500)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('round', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='found_answers', to='studio.codinground')),
            ],
            options={
                'ordering': ['created_at'],
            },
        ),
        migrations.AddConstraint(
            model_name='foundanswer',
            constraint=models.UniqueConstraint(fields=('round', 'question_key'), name='one_found_answer_per_question'),
        ),
    ]
