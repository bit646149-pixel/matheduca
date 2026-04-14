from django.urls import path
from . import views

app_name = 'reportes'

urlpatterns = [
    path('avance/', views.avance_competencia, name='avance_competencia'),
    path('notas/', views.notas_alumno, name='notas_alumno'),
    path('curso/<int:curso_id>/', views.reporte_profesor, name='reporte_profesor'),
    path('rachas/', views.rachas_alumno, name='rachas_alumno'),
    path('tiempo/', views.tiempo_uso, name='tiempo_uso')
]