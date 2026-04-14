# actividades/urls.py
from django.urls import path
from . import views

app_name = 'actividades'

urlpatterns = [
    # ========== DASHBOARD Y PRINCIPAL ==========
    path('', views.dashboard_actividades, name='dashboard_actividades'),
    
    # ========== RESOLUCIÓN DIRECTA CON OCR ==========
    path('resolver-directo/', views.resolver_directo, name='resolver_directo'),
    
    # ========== MATERIALES DIDÁCTICOS ==========
    path('materiales/', views.lista_materiales, name='lista_materiales'),
     
    path('materiales/crear/', views.crear_material, name='crear_material'),
    
    # ========== EJERCICIOS ==========
    path('ejercicios/', views.lista_ejercicios, name='lista_ejercicios'),
    path('ejercicios/crear/', views.crear_ejercicio, name='crear_ejercicio'),
    path('ejercicios/generar/', views.generar_ejercicios, name='generar_ejercicios'),
    path('ejercicios/<int:ejercicio_id>/', views.resolver_ejercicio, name='resolver_ejercicio'),
    path('ejercicios/resolver/', views.resolver_ejercicio, name='resolver_ejercicio_lista'),
    
    # ========== TAREAS ==========
    path('tareas/', views.lista_tareas, name='lista_tareas'),
    path('tareas/profesor/', views.lista_tareas_profesor, name='lista_tareas_profesor'),
    path('tareas/crear/', views.crear_tarea, name='crear_tarea'),
    path('tareas/<int:tarea_id>/entregar/', views.entregar_tarea, name='entregar_tarea'),
    
    # ========== EXÁMENES ==========
    path('examenes/', views.lista_examenes, name='lista_examenes'),
    path('examenes/profesor/', views.lista_examenes_profesor, name='lista_examenes_profesor'),
    path('examenes/crear/', views.crear_examen, name='crear_examen'),
    path('examenes/<int:examen_id>/realizar/', views.realizar_examen, name='realizar_examen'),
    
    # ========== NUEVAS RUTAS PARA EXÁMENES ==========
    path('examenes/<int:examen_id>/resultados/', views.resultados_examen, name='resultados_examen'),
    path('examenes/<int:examen_id>/editar/', views.editar_examen, name='editar_examen'),
    path('examenes/<int:examen_id>/detalle/', views.detalle_examen, name='detalle_examen'),
    
    # ========== GESTIÓN ==========
    path('resultados/', views.resultados_generales, name='resultados_generales'),
    path('progreso/', views.perfil_progreso, name='perfil_progreso'),
    
    # ========== AYUDA ==========
    path('ayuda/', views.ayuda_actividades, name='ayuda_actividades'),
]