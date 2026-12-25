# The letterhead's details of a practice, PracticeDetails, and the row each signature printed. Names one existing table:
# studio_membership.

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('dictation', '0010_dictation_adds_to'),
        ('studio', '0033_legal_hold'),
    ]

    operations = [
        migrations.CreateModel(
            name='PracticeDetails',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('address', models.CharField(blank=True, max_length=242)),
                ('phone', models.CharField(blank=True, max_length=80)),
                ('fax', models.CharField(blank=True, max_length=80)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('membership', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='+', to='studio.membership')),
            ],
            options={
                'ordering': ['id'],
            },
        ),
        migrations.AddField(
            model_name='notesignature',
            name='practice_details',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='dictation.practicedetails'),
        ),
    ]
