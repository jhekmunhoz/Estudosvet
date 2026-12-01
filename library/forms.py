from django import forms
from django.core.validators import URLValidator
from .models import Entry, Study
from .schema import SECTIONS, EVIDENCE


class EntryForm(forms.ModelForm):
    version = forms.IntegerField(widget=forms.HiddenInput)

    class Meta:
        model = Entry
        fields = ['title', 'species', 'system', 'tags', 'summary', 'status']
        labels = {'title': 'Título', 'species': 'Espécie', 'system': 'Sistema ou especialidade',
                  'tags': 'Termos de busca e sinônimos', 'summary': 'Resumo para o catálogo', 'status': 'Estado editorial'}
        widgets = {'summary': forms.Textarea(attrs={'rows': 3})}

    def __init__(self, *args, kind, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['status'].choices = [('draft', 'Rascunho'), ('pending', 'Aguardando revisão'), ('outdated', 'Desatualizado')]
        self.initial['version'] = self.instance.version
        if self.instance.status == 'reviewed':
            self.initial['status'] = 'pending'
        self.groups = []
        for index, title in enumerate(SECTIONS[kind]):
            existing = next((item for item in self.instance.sections if item['title'] == title), {})
            fields = {
                'text': forms.CharField(label='Conteúdo', required=False, max_length=15000, widget=forms.Textarea(attrs={'rows': 4})),
                'source_title': forms.CharField(label='Título e autoria da fonte', required=False, max_length=400),
                'source_url': forms.URLField(label='Link da fonte', required=False, validators=[URLValidator(schemes=['https', 'http'])]),
                'source_date': forms.DateField(label='Data da fonte (se informada)', required=False, widget=forms.DateInput(attrs={'type': 'date'})),
                'locator': forms.CharField(label='Página, seção ou tabela da fonte', required=False, max_length=400),
                'evidence': forms.ChoiceField(label='Classificação da evidência', choices=EVIDENCE, initial='unverified'),
                'off_label': forms.BooleanField(label='O conteúdo descreve uso extrabula', required=False),
            }
            names = []
            for key, field in fields.items():
                name = f'section_{index}_{key}'
                self.fields[name] = field
                self.initial[name] = existing.get(key, field.initial)
                names.append(name)
            self.groups.append((title, names))

    def section_data(self):
        sections = []
        for title, names in self.groups:
            section = {'title': title}
            for name in names:
                value = self.cleaned_data[name]
                if hasattr(value, 'isoformat'):
                    value = value.isoformat()
                section[name.split('_', 2)[2]] = value
            sections.append(section)
        return sections

    def bound_groups(self):
        return [(title, [self[name] for name in names]) for title, names in self.groups]


class PresentationForm(forms.Form):
    product = forms.CharField(label='Nome comercial', max_length=180)
    manufacturer = forms.CharField(label='Fabricante / responsável pelo registro', required=False, max_length=250)
    origin = forms.ChoiceField(label='Tipo de produto', choices=[('unknown', 'Não conferido'), ('vet', 'Veterinário'), ('human', 'Humano')])
    form = forms.CharField(label='Forma farmacêutica', required=False, max_length=100)
    composition = forms.CharField(label='Composição e concentração de CADA princípio ativo, incluindo sal e unidade', required=False, max_length=1500, widget=forms.Textarea(attrs={'rows': 2}))
    package = forms.CharField(label='Volume ou quantidade na embalagem', required=False, max_length=200)
    routes = forms.CharField(label='Vias autorizadas em bula', required=False, max_length=200)
    species = forms.CharField(label='Espécies indicadas em bula', required=False, max_length=200)
    restrictions = forms.CharField(label='Restrições, fracionamento e advertências específicas', required=False, max_length=2000, widget=forms.Textarea(attrs={'rows': 2}))
    registration = forms.CharField(label='País, número e situação do registro (se verificáveis)', required=False, max_length=300)
    source = forms.URLField(label='Link da bula', required=False, validators=[URLValidator(schemes=['https', 'http'])])
    checked_on = forms.DateField(label='Data da conferência documental', required=False, widget=forms.DateInput(attrs={'type': 'date'}))


PresentationSet = forms.formset_factory(PresentationForm, extra=1, can_delete=True, max_num=10, validate_max=True, absolute_max=12)


class StudyForm(forms.ModelForm):
    class Meta:
        model = Study
        fields = ['favorite', 'notes']
        labels = {'favorite': 'Salvar nos favoritos', 'notes': 'Minhas anotações'}
        widgets = {'notes': forms.Textarea(attrs={'rows': 7, 'placeholder': 'Registre suas dúvidas e pontos para revisar…'})}


class ReviewForm(forms.Form):
    version = forms.IntegerField(widget=forms.HiddenInput)
    reviewer = forms.CharField(label='Nome do médico-veterinário responsável pela revisão', max_length=180)
    registration = forms.CharField(label='Identificação profissional (CRMV e UF, ou equivalente)', max_length=150)
    reviewed_on = forms.DateField(label='Data da revisão técnica', widget=forms.DateInput(attrs={'type': 'date'}))
    report = forms.CharField(label='Parecer e limitações da revisão', max_length=6000, widget=forms.Textarea(attrs={'rows': 5}))
    confirmed = forms.BooleanField(label='Confirmo que esta revisão foi efetivamente realizada pelo profissional identificado e cobre esta versão inteira, incluindo fontes e apresentações.')

    def clean_reviewed_on(self):
        from django.utils import timezone
        value = self.cleaned_data['reviewed_on']
        if value > timezone.localdate():
            raise forms.ValidationError('A revisão precisa ter sido realizada. Confira a data.')
        return value
