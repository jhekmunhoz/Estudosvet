import io
import json
import tempfile
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from .forms import EntryForm
from .models import Entry, Revision, Study
from .schema import SECTIONS
from .services import EditConflict, save_entry


@override_settings(STORAGES={'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'}, 'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}})
class PersonalLibraryTests(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user('estudante', password='Example-test-password-2026')
        self.other = get_user_model().objects.create_user('outra', password='Other-test-password-2026')
        self.entry = save_entry(Entry(title='Ficha de teste', kind='sign', sections=self.sections()), self.owner)
        self.client.force_login(self.owner)

    def sections(self, complete=False):
        return [{'title': title, 'text': 'Texto de teste', 'source_title': 'Documento de teste',
                 'source_url': 'https://example.org/fonte', 'source_date': '2026-01-01' if complete else None,
                 'locator': 'Seção 1', 'evidence': 'limited' if complete else 'unverified', 'off_label': False}
                for title in SECTIONS['sign']]

    def edit_payload(self, entry):
        form = EntryForm(instance=entry, kind=entry.kind)
        payload = {name: form[name].value() or '' for name in form.fields}
        for key in list(payload):
            if key.endswith('_off_label'):
                payload.pop(key)
        return payload

    def test_login_required_and_other_accounts_are_isolated(self):
        self.client.logout()
        self.assertEqual(self.client.get('/').status_code, 302)
        self.client.force_login(self.other)
        for suffix in ['', 'editar/', 'historico/', 'revisar/']:
            self.assertEqual(self.client.get(f'/ficha/{self.entry.pk}/{suffix}').status_code, 404)
        self.assertNotContains(self.client.get('/biblioteca/'), 'Ficha de teste')
        self.assertEqual(self.client.get('/backup/baixar/').json()['entries'], [])

    def test_health_probe_does_not_wake_database(self):
        anonymous = Client()
        with self.assertNumQueries(0):
            response = anonymous.get('/saude/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'status': 'ok'})

    def test_all_normal_pages_render(self):
        for path in ['/', '/biblioteca/', '/backup/', '/senha/', f'/ficha/{self.entry.pk}/',
                     f'/ficha/{self.entry.pk}/editar/', f'/ficha/{self.entry.pk}/historico/', '/ficha/nova/drug/']:
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)

    def test_edit_and_stale_submission_preserve_history(self):
        payload = self.edit_payload(self.entry)
        payload['title'] = 'Edição recente'
        url = reverse('edit', args=[self.entry.pk])
        self.assertEqual(self.client.post(url, payload).status_code, 302)
        payload['title'] = 'Edição antiga'
        self.assertContains(self.client.post(url, payload), 'outro dispositivo')
        self.entry.refresh_from_db()
        self.assertEqual(self.entry.title, 'Edição recente')
        self.assertEqual(self.entry.version, 2)
        self.assertEqual(self.entry.revisions.count(), 2)

    def test_create_drug_with_specific_presentation(self):
        entry = Entry(kind='drug')
        payload = self.edit_payload(entry)
        payload.update({'title': 'Fármaco de teste', 'species': 'cat', 'status': 'draft',
                        'products-TOTAL_FORMS': '1', 'products-INITIAL_FORMS': '0',
                        'products-0-product': 'Apresentação de teste', 'products-0-origin': 'unknown',
                        'products-0-form': 'Solução', 'products-0-composition': 'Informação não verificada'})
        response = self.client.post('/ficha/nova/drug/', payload)
        self.assertEqual(response.status_code, 302)
        created = Entry.objects.get(title='Fármaco de teste')
        self.assertEqual(created.presentations[0]['product'], 'Apresentação de teste')
        self.assertContains(self.client.get(response.url), 'Informação não verificada')

    def test_personal_notes_and_favorites_persist(self):
        response = self.client.post(reverse('study', args=[self.entry.pk]), {'favorite': 'on', 'notes': 'Minha dúvida'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Study.objects.get(user=self.owner).notes, 'Minha dúvida')
        self.assertContains(self.client.get('/biblioteca/?favorites=1'), self.entry.title)
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(reverse('study', args=[self.entry.pk]), {'notes': 'alteração'}).status_code, 404)

    def test_csrf_and_html_escaping(self):
        protected = Client(enforce_csrf_checks=True)
        protected.force_login(self.owner)
        self.assertEqual(protected.post(reverse('study', args=[self.entry.pk]), {'notes': 'teste'}).status_code, 403)
        self.entry.title = '<script>alert(1)</script>'
        self.entry.save()
        response = self.client.get(reverse('detail', args=[self.entry.pk]))
        self.assertContains(response, '&lt;script&gt;')
        self.assertNotContains(response, '<script>alert(1)</script>')
        self.assertEqual(response.headers['Cache-Control'], 'no-store')

    def test_review_requires_sources_and_resets_after_edit(self):
        payload = {'version': 1, 'reviewer': 'Profissional de teste', 'registration': 'Identificação de teste',
                   'reviewed_on': '2026-01-01', 'report': 'Parecer de teste', 'confirmed': 'on'}
        url = reverse('review', args=[self.entry.pk])
        self.assertContains(self.client.post(url, payload), 'Preencha e confira')
        self.entry.sections = self.sections(complete=True)
        self.entry.save()
        self.assertEqual(self.client.post(url, payload).status_code, 302)
        self.entry.refresh_from_db()
        self.assertEqual(self.entry.status, 'reviewed')
        self.assertEqual(self.entry.revisions.get(version=2).review['reviewer'], 'Profissional de teste')
        edit = self.edit_payload(self.entry)
        self.assertEqual(edit['status'], 'pending')
        self.assertEqual(self.client.post(reverse('edit', args=[self.entry.pk]), edit).status_code, 302)
        self.entry.refresh_from_db()
        self.assertEqual(self.entry.status, 'pending')

    def test_export_restore_roundtrip_and_no_overwrite(self):
        Study.objects.create(entry=self.entry, user=self.owner, notes='Preservar', favorite=True)
        payload = self.client.get('/backup/baixar/').content
        pk = self.entry.pk
        self.entry.delete()
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / 'backup.json'
            file.write_bytes(payload)
            call_command('restore_backup', str(file), username=self.owner.username, stdout=io.StringIO())
            self.assertEqual(Entry.objects.get(pk=pk).title, 'Ficha de teste')
            self.assertEqual(Study.objects.get(entry_id=pk).notes, 'Preservar')
            call_command('restore_backup', str(file), username=self.owner.username, stdout=io.StringIO())
            self.assertEqual(Revision.objects.filter(entry_id=pk).count(), 1)

    def test_restore_rejects_unsafe_source_atomically(self):
        from django.core.management.base import CommandError
        payload = self.client.get('/backup/baixar/').json()
        self.entry.delete()
        payload['entries'][0]['sections'][0]['source_url'] = 'javascript:alert(1)'
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / 'invalid.json'
            file.write_text(json.dumps(payload), encoding='utf-8')
            with self.assertRaises(CommandError):
                call_command('restore_backup', str(file), username=self.owner.username)
        self.assertFalse(Entry.objects.exists())

    def test_login_attempts_are_limited(self):
        self.client.logout()
        for _ in range(8):
            self.assertEqual(self.client.post('/entrar/', {'username': 'estudante', 'password': 'errada'}).status_code, 200)
        response = self.client.post('/entrar/', {'username': 'estudante', 'password': 'errada'})
        self.assertEqual(response.status_code, 429)

    def test_unsafe_source_is_rejected_by_editor(self):
        payload = self.edit_payload(self.entry)
        payload['section_0_source_url'] = 'javascript:alert(1)'
        response = self.client.post(reverse('edit', args=[self.entry.pk]), payload)
        self.assertEqual(response.status_code, 200)
        self.entry.refresh_from_db()
        self.assertEqual(self.entry.version, 1)
