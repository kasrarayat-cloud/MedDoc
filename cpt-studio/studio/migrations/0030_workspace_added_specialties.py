# D572 (the owner's direction of 2026-12-03; the build specification DESIGN.md 2.1 and 2.3): the specialties a practice
# codes beside its first, on studio_workspace alone.
#
# Workspace.added_specialties (JSON) is a list of category slugs, in the order an operator added them on the console
# (studio.specialty.change, its one writer); NULL: the practice codes its first specialty alone. Workspace.category stays
# the first specialty, never moved, so release 4.1 - which reads only it - runs on this schema unchanged, and its own
# inserts (console.create_workspace, manage.py provision) leave the column NULL (nullable, no database default:
# ops/install.py migration_verdict reads "nullable"). No foreign key and no index: the migration locks one table
# (ops/test_install_fk_targets.py), and the column is read with the workspace row, never searched.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('studio', '0029_r4_billing'),
    ]

    operations = [
        migrations.AddField(
            model_name='workspace',
            name='added_specialties',
            field=models.JSONField(blank=True, null=True),
        ),
    ]
