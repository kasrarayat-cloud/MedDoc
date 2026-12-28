# DA-27: the time zone a dictation was started in, by its name. '' (the database's own default, so a row that an older
# release inserts is one, and so is every row there is): the site's, in which each of their times was printed.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('dictation', '0012_visit'),
    ]

    operations = [
        migrations.AddField(
            model_name='dictation',
            name='time_zone',
            field=models.CharField(db_default='', default='', max_length=64),
        ),
    ]
