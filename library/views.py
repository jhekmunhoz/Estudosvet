import hashlib
import json
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.db import transaction
from django.db.models import Q
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import EntryForm, PresentationForm, PresentationSet, ReviewForm, StudyForm
from .models import Entry, LoginWindow, Study
from .schema import EVIDENCE, KINDS, SPECIES, STATUSES
from .services import EditConflict, save_entry


def health(request):
    # Sondagens da hospedagem não devem manter o banco serverless ativo.
    # As migrações verificam a conexão antes de iniciar o servidor.
    return JsonResponse({'status': 'ok'})


class PrivateLoginView(LoginView):
    template_name = 'login.html'
    redirect_authenticated_user = True

    def post(self, request, *args, **kwargs):
        # A conta recebe um limite compartilhado entre dispositivos e servidores.
        name = request.POST.get('username', '').strip().casefold()[:150]
        key = hashlib.sha256(name.encode()).hexdigest()
        now = timezone.now()
        with transaction.atomic():
            window, _ = LoginWindow.objects.get_or_create(key=key, defaults={'started_at': now})
            window = LoginWindow.objects.select_for_update().get(pk=window.pk)
            if window.started_at < now - timedelta(minutes=15):
                window.started_at = now
                window.attempts = 0
            if window.attempts >= 8:
                response = render(request, 'login.html', {'form': self.get_form(), 'limited': True}, status=429)
                response['Retry-After'] = '900'
                return response
            window.attempts += 1
            window.save()
        LoginWindow.objects.filter(started_at__lt=now - timedelta(days=1)).delete()
        response = super().post(request, *args, **kwargs)
        if request.user.is_authenticated:
            LoginWindow.objects.filter(pk=key).delete()
        return response


@login_required
def home(request):
    entries = Entry.objects.filter(owner=request.user)
    favorites = entries.filter(study__user=request.user, study__favorite=True)[:4]
    return render(request, 'home.html', {
        'nav': 'home', 'recent': entries.order_by('-updated_at')[:4], 'favorites': favorites,
        'total': entries.count(), 'pending': entries.exclude(status='reviewed').count(),
        'notes': Study.objects.filter(user=request.user).exclude(notes='').count(),
    })


@login_required
def catalog(request):
    entries = Entry.objects.filter(owner=request.user)
    kind = request.GET.get('kind', '')
    species = request.GET.get('species', '')
    status = request.GET.get('status', '')
    system = request.GET.get('system', '')
    query = request.GET.get('q', '').strip()[:180]
    if kind:
        entries = entries.filter(kind=kind)
    if species:
        entries = entries.filter(species__in=[species, 'both'])
    if status:
        entries = entries.filter(status=status)
    if system:
        entries = entries.filter(system=system)
    if query:
        entries = entries.filter(Q(title__icontains=query) | Q(tags__icontains=query) | Q(summary__icontains=query) | Q(system__icontains=query))
    if request.GET.get('favorites'):
        entries = entries.filter(study__user=request.user, study__favorite=True)
    from django.core.paginator import Paginator
    page = Paginator(entries, 12).get_page(request.GET.get('page'))
    params = request.GET.copy()
    params.pop('page', None)
    return render(request, 'catalog.html', {
        'nav': 'favorites' if request.GET.get('favorites') else kind or 'catalog', 'page': page,
        'kind': kind, 'species': species, 'status': status, 'system': system, 'q': query,
        'title': 'Favoritos' if request.GET.get('favorites') else {'disease': 'Atlas de doenças', 'drug': 'Bulário', 'sign': 'Sinais e síndromes'}.get(kind, 'Biblioteca'),
        'kinds': KINDS, 'species_choices': SPECIES, 'statuses': STATUSES, 'params': params.urlencode(),
        'systems': Entry.objects.filter(owner=request.user).exclude(system='').values_list('system', flat=True).distinct().order_by('system'),
    })


def owned(request, pk):
    return get_object_or_404(Entry, pk=pk, owner=request.user)


@login_required
def detail(request, pk):
    entry = owned(request, pk)
    study = Study.objects.filter(entry=entry, user=request.user).first()
    related = Entry.objects.filter(owner=request.user, system=entry.system).exclude(pk=pk)[:4] if entry.system else []
    latest = entry.revisions.filter(version=entry.version).first()
    for section in entry.sections:
        section['evidence_label'] = dict(EVIDENCE).get(section.get('evidence'), 'Informação não verificada')
    product_fields = PresentationForm().fields
    products = []
    for product in entry.presentations:
        rows = []
        for key, value in product.items():
            if key in product_fields and value:
                if key == 'origin':
                    value = dict(product_fields[key].choices).get(value, value)
                rows.append((product_fields[key].label, value))
        products.append({'title': product.get('product'), 'rows': rows})
    return render(request, 'detail.html', {'entry': entry, 'nav': entry.kind, 'study_form': StudyForm(instance=study), 'related': related, 'products': products, 'review': latest.review if latest else {}})


@login_required
def edit(request, pk=None, kind=None):
    entry = owned(request, pk) if pk else Entry(kind=kind)
    if entry.kind not in dict(KINDS):
        raise Http404
    form = EntryForm(request.POST or None, instance=entry, kind=entry.kind)
    presentations = PresentationSet(request.POST or None, initial=entry.presentations, prefix='products') if entry.kind == 'drug' else None
    if request.method == 'POST' and form.is_valid() and (presentations is None or presentations.is_valid()):
        edited = form.save(commit=False)
        edited.sections = form.section_data()
        if presentations is not None:
            edited.presentations = []
            for product in presentations.cleaned_data:
                if not product or product.get('DELETE'):
                    continue
                item = {key: value for key, value in product.items() if key != 'DELETE'}
                if item['checked_on']:
                    item['checked_on'] = item['checked_on'].isoformat()
                edited.presentations.append(item)
        try:
            save_entry(edited, request.user, form.cleaned_data['version'] if pk else None)
        except EditConflict as error:
            form.add_error(None, str(error))
        else:
            messages.success(request, 'Ficha salva. O histórico mantém as versões anteriores.')
            return redirect('detail', pk=edited.pk)
    return render(request, 'edit.html', {'entry': entry, 'form': form, 'groups': form.bound_groups(), 'presentations': presentations, 'nav': entry.kind, 'is_new': pk is None})


@login_required
@require_POST
def save_study(request, pk):
    entry = owned(request, pk)
    study, _ = Study.objects.get_or_create(entry=entry, user=request.user)
    form = StudyForm(request.POST, instance=study)
    if form.is_valid():
        form.save()
        messages.success(request, 'Favorito e anotações salvos na sua conta.')
        return redirect('detail', pk=pk)
    return render(request, 'form.html', {'form': form, 'title': 'Minhas anotações'}, status=400)


@login_required
def review(request, pk):
    entry = owned(request, pk)
    form = ReviewForm(request.POST or None, initial={'version': entry.version})
    if request.method == 'POST' and form.is_valid():
        incomplete = [item['title'] for item in entry.sections if not all(item.get(key) for key in ['text', 'source_title', 'source_url', 'source_date', 'locator']) or item.get('evidence') == 'unverified']
        if not entry.sections or incomplete:
            form.add_error(None, 'Preencha e confira todas as seções, suas fontes, datas e classificação de evidência antes de registrar a revisão.')
        elif any(not all(product.get(key) for key in ['composition', 'routes', 'species', 'source', 'checked_on', 'form']) for product in entry.presentations):
            form.add_error(None, 'As apresentações precisam de composição, forma, vias, espécies, bula e data de conferência.')
        else:
            entry.status = 'reviewed'
            record = {key: value.isoformat() if hasattr(value, 'isoformat') else value for key, value in form.cleaned_data.items() if key != 'version'}
            try:
                save_entry(entry, request.user, form.cleaned_data['version'], review=record)
            except EditConflict as error:
                form.add_error(None, str(error))
            else:
                messages.success(request, 'Revisão técnica registrada nesta versão.')
                return redirect('detail', pk=pk)
    return render(request, 'form.html', {'form': form, 'title': 'Registrar revisão técnica', 'description': 'Use este registro apenas após uma revisão real. O parecer fica associado à versão e à sua conta.', 'nav': entry.kind})


@login_required
def history(request, pk):
    entry = owned(request, pk)
    return render(request, 'history.html', {'entry': entry, 'revisions': entry.revisions.all(), 'nav': entry.kind})


@login_required
def backup(request):
    return render(request, 'backup.html', {'nav': 'backup'})


@login_required
def export_data(request):
    entries = list(Entry.objects.filter(owner=request.user).values())
    revisions = list(Entry.objects.filter(owner=request.user).values_list('id', flat=True))
    from .models import Revision
    payload = {
        'format': 'estudosvet-personal-v1', 'exported_at': timezone.now().isoformat(),
        'entries': entries,
        'revisions': list(Revision.objects.filter(entry_id__in=revisions).values()),
        'study': list(Study.objects.filter(user=request.user).values()),
    }
    response = HttpResponse(json.dumps(payload, ensure_ascii=False, indent=2, default=str), content_type='application/json; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="estudosvet-{timezone.localdate()}.json"'
    return response
