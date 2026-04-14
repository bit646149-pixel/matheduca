# core/urls.py - Versión original restaurada
from django.urls import path
from django.views.generic import RedirectView
from . import views

app_name = 'core'  

urlpatterns = [
    # Redirigir la raíz al dashboard
    path('', RedirectView.as_view(url='/dashboard/', permanent=False)),
    
    # Dashboard principal (cualquier usuario autenticado)
    path('dashboard/', views.dashboard_principal, name='dashboard_principal'),
    
    # Competencias
    path('mis-competencias/', views.lista_competencias, name='mis_competencias'),  # ← CORREGIDO
    path('explorar-competencias/', views.explorar_competencias, name='explorar_competencias'),
    path('competencia/<int:pk>/', views.detalle_competencia, name='detalle_competencia'),  # ← CORREGIDO
    path('calendario-competencias/', views.calendario_competencias, name='calendario_competencias'),
    
    # Competencias (gestión)
    path('competencias/', views.lista_competencias, name='lista_competencias'),
    path('competencias/crear/', views.crear_competencia, name='crear_competencia'),
    path('competencias/<int:pk>/editar/', views.editar_competencia, name='editar_competencia'),
    path('competencias/<int:pk>/', views.detalle_competencia, name='detalle_competencia'),
 
    # Perfil y notificaciones
    path('perfil/', views.perfil_publico, name='perfil'),
    
    # Resumen integrado
    path('resumen/', views.resumen_integrado, name='resumen_integrado'),
    
    # APIs
    path('api/estadisticas-tiempo-real/', views.api_estadisticas_en_tiempo_real, name='api_estadisticas_en_tiempo_real'),
    path('api/obtener-progreso/', views.api_obtener_progreso, name='api_obtener_progreso'),
]