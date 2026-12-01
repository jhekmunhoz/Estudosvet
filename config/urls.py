from django.contrib.auth import views as auth_views
from django.urls import path
from library import views

urlpatterns = [
    path('saude/', views.health, name='health'),
    path('entrar/', views.PrivateLoginView.as_view(), name='login'),
    path('sair/', auth_views.LogoutView.as_view(), name='logout'),
    path('senha/', auth_views.PasswordChangeView.as_view(template_name='form.html', success_url='/'), name='password'),
    path('', views.home, name='home'),
    path('biblioteca/', views.catalog, name='catalog'),
    path('ficha/nova/<str:kind>/', views.edit, name='new'),
    path('ficha/<uuid:pk>/', views.detail, name='detail'),
    path('ficha/<uuid:pk>/editar/', views.edit, name='edit'),
    path('ficha/<uuid:pk>/estudo/', views.save_study, name='study'),
    path('ficha/<uuid:pk>/revisar/', views.review, name='review'),
    path('ficha/<uuid:pk>/historico/', views.history, name='history'),
    path('backup/', views.backup, name='backup'),
    path('backup/baixar/', views.export_data, name='export'),
]
