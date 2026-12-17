class PgStackRecordMixin:
    def pgstack_changes(self, field_name=None):
        from .models import PgStackChange

        changes = PgStackChange.objects.filter(
            table=self._meta.db_table,
            primary_key=str(getattr(self, self._meta.pk.name))
        )
        if field_name:
            changes = changes.field_changed(self._meta.db_table, str(getattr(self, self._meta.pk.name)), field_name)
        return changes
