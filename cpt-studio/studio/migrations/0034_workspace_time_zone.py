# DA-27: the time zone a practice has chosen, by its name (studio.zones), on studio_workspace alone. NULL: it chose none
# and has the site's. Nullable with no database default, so an older release's inserts (console.create_workspace,
# manage.py provision) leave it NULL, and nothing it reads has moved. No index: it is read with the workspace row.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('studio', '0033_legal_hold'),
    ]

    operations = [
        migrations.AddField(
            model_name='workspace',
            name='time_zone',
            field=models.CharField(blank=True, max_length=64, null=True),
        ),
    ]
