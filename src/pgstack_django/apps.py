from django.apps import AppConfig


class PgStackConfig(AppConfig):
    name = "pgstack_django"
    label = "bemi"  # Keep the existing Django migration graph.
    verbose_name = "PgStack Audit"
