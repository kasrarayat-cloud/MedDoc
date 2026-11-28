# Release 3 (FEATURES-SPEC R3-12 to R3-14 and section 6; D-F-18, D-F-19, D-F-22; ruling D-X-51): three new tables -
# AnswerHold and AnswerHoldRelease (the operator's kill switch) and FoundAnswerAction (each use, rejection, change and
# withdrawal of a found answer).
#
# Their foreign keys name studio_user - the one table a release-2 pair reads or writes that this migration locks - and
# two tables no release-2 pair ever reads or writes: studio_answerhold, created here, and studio_foundanswer, created by
# 0025 and idle while release 2 runs (ruling D-X-51 (a): the second, idle table 0026 locks; ops/test_install_fk_targets.py).

import django.db.models.deletion
import uuid
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('studio', '0025_r3_found_answer'),
    ]

    operations = [
        migrations.CreateModel(
            name='AnswerHold',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('note', models.TextField()),
                ('withdraw_since', models.DateField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('set_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='+', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['created_at'],
            },
        ),
        migrations.CreateModel(
            name='AnswerHoldRelease',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('note', models.TextField()),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('hold', models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name='release', to='studio.answerhold')),
                ('released_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='+', to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.CreateModel(
            name='FoundAnswerAction',
            fields=[
                ('id', models.BigAutoField(primary_key=True, serialize=False)),
                ('action', models.CharField(max_length=12)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('actor', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to=settings.AUTH_USER_MODEL)),
                ('found_answer', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='actions', to='studio.foundanswer')),
            ],
            options={
                'ordering': ['id'],
            },
        ),
    ]
