# cursos/urls.py
from django.urls import path
from . import views

app_name = 'cursos'

urlpatterns = [
    path('', views.lista_cursos, name='lista_cursos'),
    path('crear/', views.crear_curso, name='crear_curso'),
    path('<int:curso_id>/', views.detalle_curso, name='detalle_curso'),
    path('<int:curso_id>/editar/', views.editar_curso, name='editar_curso'),
    path('<int:curso_id>/eliminar/', views.eliminar_curso, name='eliminar_curso'),
    
    # Inscripciones - IMPORTANTE: esta es la URL que usamos
    path('<int:curso_id>/inscripciones/', views.gestionar_inscripciones, name='gestionar_inscripciones'),
    path('<int:curso_id>/inscripciones/<int:inscripcion_id>/cambiar-estado/', 
         views.cambiar_estado_inscripcion, name='cambiar_estado_inscripcion'),
    path('<int:curso_id>/inscripciones/<int:inscripcion_id>/eliminar/', 
         views.eliminar_inscripcion, name='eliminar_inscripcion'),
    
    # Otras vistas
    path('<int:curso_id>/inscribirse/', views.inscribirse_curso, name='inscribirse_curso'),
    path('<int:curso_id>/desinscribirse/', views.desinscribirse_curso, name='desinscribirse_curso'),
    path('<int:curso_id>/competencias/', views.agregar_competencias_curso, name='agregar_competencias_curso'),
]