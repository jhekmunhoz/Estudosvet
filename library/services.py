from django.db import transaction
from django.utils import timezone
from .models import Entry, Revision


class EditConflict(Exception):
    pass


def snapshot(entry):
    return {key: getattr(entry, key) for key in ['kind', 'title', 'species', 'system', 'tags', 'summary', 'sections', 'presentations', 'status']}


@transaction.atomic
def save_entry(entry, user, expected_version=None, review=None):
    values = snapshot(entry)
    if expected_version is None:
        entry.owner = user
        entry.save(force_insert=True)
    else:
        changed = Entry.objects.filter(pk=entry.pk, owner=user, version=expected_version).update(
            **values, version=expected_version + 1, updated_at=timezone.now())
        if not changed:
            raise EditConflict('Esta ficha foi alterada em outro dispositivo. Abra a versão atual antes de salvar novamente.')
        entry.refresh_from_db()
    Revision.objects.create(entry=entry, version=entry.version, snapshot=values, author=user, review=review or {})
    return entry
