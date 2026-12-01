import uuid
from django.conf import settings
from django.db import models
from .schema import KINDS, SPECIES, STATUSES


class Entry(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    kind = models.CharField(max_length=12, choices=KINDS)
    title = models.CharField(max_length=180)
    species = models.CharField(max_length=8, choices=SPECIES, default='both')
    system = models.CharField(max_length=100, blank=True)
    tags = models.CharField(max_length=250, blank=True)
    summary = models.TextField(blank=True, max_length=1000)
    sections = models.JSONField(default=list, blank=True)
    presentations = models.JSONField(default=list, blank=True)
    status = models.CharField(max_length=12, choices=STATUSES, default='draft')
    version = models.PositiveIntegerField(default=1)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['title']


class Revision(models.Model):
    entry = models.ForeignKey(Entry, on_delete=models.CASCADE, related_name='revisions')
    version = models.PositiveIntegerField()
    snapshot = models.JSONField()
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)
    review = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ['-version']
        constraints = [models.UniqueConstraint(fields=['entry', 'version'], name='unique_entry_version')]


class Study(models.Model):
    entry = models.ForeignKey(Entry, on_delete=models.CASCADE)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    favorite = models.BooleanField(default=False)
    notes = models.TextField(blank=True, max_length=20000)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['entry', 'user'], name='unique_personal_study')]


class LoginWindow(models.Model):
    key = models.CharField(max_length=64, primary_key=True)
    attempts = models.PositiveIntegerField(default=0)
    started_at = models.DateTimeField()
