import os
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from library.models import Entry
from library.schema import SECTIONS
from library.services import save_entry


class Command(BaseCommand):
    help = 'Cria uma conta inicial pelas variáveis de ambiente e adiciona rascunhos de estudo.'

    @transaction.atomic
    def handle(self, *args, **options):
        username = os.environ.get('INITIAL_USERNAME', '').strip()
        password = os.environ.get('INITIAL_PASSWORD', '')
        User = get_user_model()
        if User.objects.exists():
            self.stdout.write('A conta existente foi preservada.')
            return
        if not username or not password:
            raise CommandError('Defina INITIAL_USERNAME e INITIAL_PASSWORD na hospedagem para criar seu acesso.')
        user = User(username=username, is_staff=True, is_superuser=True)
        user.full_clean(exclude=['password'])
        validate_password(password, user)
        user.set_password(password)
        user.save()
        source = {
            'source_title': 'IRIS — Chronic kidney disease, informação para tutores',
            'source_url': 'https://www.iris-kidney.com/services-sales-page-3',
            'source_date': None,
            'locator': 'Introduction; Signs of chronic kidney disease. Consulta documental em 30/11/2026.',
            'evidence': 'unverified', 'off_label': False,
        }
        drafts = [
            ('disease', 'Doença renal crônica', 'Nefrologia', 'DRC, rins, creatinina, SDMA, poliúria, polidipsia',
             'Roteiro inicial para estudar doença renal crônica em cães e gatos.',
             {'Definição': 'A doença renal crônica pode envolver perda progressiva de função renal. A investigação e o acompanhamento dependem do contexto clínico e da avaliação veterinária.',
              'Sinais clínicos': 'Aumento do consumo de água e do volume urinário, perda de peso e redução do apetite podem ser observados. Este resumo introdutório precisa de revisão técnica.'}),
            ('sign', 'Poliúria e polidipsia', 'Nefrologia', 'PU PD, sede, urina, água',
             'Organize a investigação do aumento do volume urinário e da ingestão de água.',
             {'Definição': 'Poliúria corresponde ao aumento do volume de urina. Polidipsia descreve aumento de sede e consumo de água.',
              'Contexto e investigação': 'A IRIS descreve esses achados no contexto da doença renal crônica. A lista completa de hipóteses e os critérios de investigação desta ficha aguardam elaboração e revisão.'}),
            ('drug', 'Telmisartana', 'Nefrologia', 'telmisartan',
             'Ficha de estudo em elaboração. Posologia e apresentações aguardam conferência documental.', {}),
        ]
        for kind, title, system, tags, summary, texts in drafts:
            sections = []
            for section_title in SECTIONS[kind]:
                item = {'title': section_title, 'text': texts.get(section_title, ''),
                        'source_title': '', 'source_url': '', 'source_date': None,
                        'locator': '', 'evidence': 'unverified', 'off_label': False}
                if item['text']:
                    item.update(source)
                sections.append(item)
            save_entry(Entry(kind=kind, title=title, system=system, tags=tags, summary=summary, sections=sections), user)
        self.stdout.write('Conta inicial e três rascunhos de estudo criados.')
