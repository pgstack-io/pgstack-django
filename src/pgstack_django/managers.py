from django.db import models
from .querysets import PgStackChangeQuerySet

PgStackChangeManager = models.Manager.from_queryset(PgStackChangeQuerySet)
