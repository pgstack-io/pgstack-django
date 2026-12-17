from django.db import migrations
from pgstack_django import PgStack

class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.RunSQL(
            sql=PgStack.migration_up(),
            reverse_sql=PgStack.migration_down()
        ),
    ]
