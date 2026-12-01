import json
from uuid import UUID
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import URLValidator
from django.db import transaction
from django.utils.dateparse import parse_datetime
from library.models import Entry, Revision, Study
from library.schema import SECTIONS, EVIDENCE


def validate_sections(sections, kind):
    if not isinstance(sections, list) or [s.get('title') for s in sections] != SECTIONS[kind]:
        raise ValueError('Seções incompatíveis com o tipo de ficha.')
    for section in sections:
        if section.get('evidence') not in dict(EVIDENCE):
            raise ValueError('Classificação de evidência inválida.')
        for key in ['text', 'source_title', 'source_url', 'locator']:
            if not isinstance(section.get(key), str) or len(section[key]) > 15000:
                raise ValueError('Campo de seção inválido.')
        if section['source_url']:
            URLValidator(schemes=['http', 'https'])(section['source_url'])


class Command(BaseCommand):
    help = 'Restaura um backup exportado pela aplicação, preservando fichas já existentes.'

    def add_arguments(self, parser):
        parser.add_argument('file')
        parser.add_argument('--username', required=True)

    def handle(self, *args, **options):
        try:
            path = Path(options['file'])
            if path.stat().st_size > 25 * 1024 * 1024:
                raise ValueError('O arquivo excede 25 MB.')
            payload = json.loads(path.read_text(encoding='utf-8'))
            user = get_user_model().objects.get(username=options['username'])
            with transaction.atomic():
                count = self.restore(payload, user)
        except (ValueError, KeyError, TypeError, AttributeError, OSError, ValidationError, get_user_model().DoesNotExist) as error:
            raise CommandError(f'Backup não importado. {error}') from error
        self.stdout.write(f'{count} fichas restauradas. Fichas existentes foram preservadas.')

    def restore(self, payload, user):
        if payload.get('format') != 'estudosvet-personal-v1':
            raise ValueError('Formato de backup não reconhecido.')
        restored = set()
        fields = ['kind', 'title', 'species', 'system', 'tags', 'summary', 'sections', 'presentations', 'status', 'version']
        for row in payload['entries']:
            pk = UUID(row['id'])
            if Entry.objects.filter(pk=pk).exists():
                continue
            validate_sections(row['sections'], row['kind'])
            if not isinstance(row['presentations'], list):
                raise ValueError('Apresentações inválidas.')
            for product in row['presentations']:
                if not isinstance(product, dict):
                    raise ValueError('Apresentação inválida.')
            entry = Entry(id=pk, owner=user, **{key: row[key] for key in fields})
            entry.full_clean()
            entry.save(force_insert=True)
            date = parse_datetime(row['updated_at'])
            if not date:
                raise ValueError('Data da ficha inválida.')
            Entry.objects.filter(pk=pk).update(updated_at=date)
            restored.add(str(pk))
        for row in payload['revisions']:
            if row['entry_id'] not in restored:
                continue
            data = row['snapshot']
            validate_sections(data['sections'], data['kind'])
            revision = Revision(entry_id=row['entry_id'], version=row['version'], snapshot=data, author=user, review=row['review'])
            revision.full_clean()
            revision.save()
            date = parse_datetime(row['created_at'])
            if not date:
                raise ValueError('Data da versão inválida.')
            Revision.objects.filter(pk=revision.pk).update(created_at=date)
        for pk in restored:
            entry = Entry.objects.get(pk=pk)
            if not entry.revisions.filter(version=entry.version).exists():
                raise ValueError('O histórico da ficha está incompleto.')
        for row in payload['study']:
            if row['entry_id'] not in restored:
                continue
            study = Study(entry_id=row['entry_id'], user=user, favorite=row['favorite'], notes=row['notes'])
            study.full_clean()
            study.save()
        return len(restored)
