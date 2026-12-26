# A whole visit recorded as well as a doctor's dictation: what was recorded, the doctor's confirmation that everybody in
# the room said yes, and on a piece of the recording the gap before it. Each column is null or has a default in the
# database, so a release that knows none of them still inserts its rows, and every row there is stays a dictation.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('dictation', '0011_practice_details'),
    ]

    operations = [
        migrations.AddField(
            model_name='dictation',
            name='recorded_as',
            field=models.CharField(db_default='dictation', default='dictation', max_length=10),
        ),
        migrations.AddField(
            model_name='dictation',
            name='agreed_at',
            field=models.DateTimeField(null=True),
        ),
        migrations.AddField(
            model_name='dictation',
            name='agreed_words',
            field=models.CharField(db_default='', default='', max_length=40),
        ),
        migrations.AddField(
            model_name='audiosegment',
            name='gap',
            field=models.CharField(db_default='', default='', max_length=16),
        ),
    ]
