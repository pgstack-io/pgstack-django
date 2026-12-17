from django.db import migrations

from pgstack_django import PgStack


class Migration(migrations.Migration):
    dependencies = [("bemi", "0002_bemichange")]

    operations = [
        migrations.RunSQL(PgStack.migration_up(), migrations.RunSQL.noop),
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.RenameModel("BemiChange", "PgStackChange"),
            ],
        ),
    ]
