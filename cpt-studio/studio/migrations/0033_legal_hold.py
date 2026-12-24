# The legal hold of a practice (studio.legal_hold): one new table of append-only rows, naming the practice by a plain
# id, so no table a running release writes is locked and an older release reads and writes none of it.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('studio', '0032_codinground_page_facts'),
    ]

    operations = [
        migrations.CreateModel(
            name='LegalHold',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('workspace_id', models.UUIDField(db_index=True)),
                ('on', models.BooleanField()),
                ('by', models.CharField(max_length=120)),
                ('reason_sha256', models.CharField(max_length=64)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'ordering': ['id'],
            },
        ),
    ]
