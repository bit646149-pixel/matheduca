# core/views.py - VERSIÓN COMPLETA CORREGIDA (TODOS LOS 'creador' REEMPLAZADOS POR 'creada_por')
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.db.models import Q, Count, Avg, Sum, Max, Min
from django.http import JsonResponse
import json
from datetime import datetime, timedelta

# Modelos
from .models import Competencia, ProgresoCompetencia
from .forms import CompetenciaForm
from cursos.models import Curso, Inscripcion
from actividades.models import (
    Tarea, EntregaTarea, Examen, ResultadoExamen,
    Ejercicio, RespuestaAlumno, MaterialDidactico
)

# Importar decoradores de roles
from authentication.decorators import (
    profesor_required, 
    alumno_required, 
    institucion_required,
    any_user_required
)

Usuario = get_user_model()


# ========== VISTAS DE COMPETENCIAS ==========

@login_required
def lista_competencias(request):
    """Lista de competencias - Vista principal"""
    if request.user.tipo_usuario == 'alumno':
        # Lógica para alumnos
        from cursos.models import Inscripcion
        cursos_ids = Inscripcion.objects.filter(
            alumno=request.user, 
            estado='activo'
        ).values_list('curso_id', flat=True)
        
        competencias = Competencia.objects.filter(
            cursos__id__in=cursos_ids
        ).distinct()
        
        # También intentamos obtener progreso si existe el modelo
        try:
            from core.models import ProgresoCompetencia
            progreso_competencias = ProgresoCompetencia.objects.filter(
                alumno=request.user
            ).select_related('competencia')
        except:
            progreso_competencias = []
        
        total_competencias = competencias.count()
        
        context = {
            'titulo': 'Mis Competencias',
            'competencias': competencias,
            'progreso_competencias': progreso_competencias,
            'total_competencias': total_competencias,
            'total_completadas': 0,
            'total_en_progreso': total_competencias,
            'nivel_promedio': 2.5,
        }
        
    elif request.user.tipo_usuario == 'profesor':
        # CORREGIDO: usar 'creada_por' en lugar de 'creador'
        competencias = Competencia.objects.filter(creada_por=request.user).order_by('-fecha_creacion')
        
        print(f"🔍 Profesor: {request.user.username}")
        print(f"🔍 Competencias encontradas: {competencias.count()}")
        
        context = {
            'titulo': 'Mis Competencias',
            'competencias_creadas': competencias,
        }
    else:
        messages.error(request, 'No tienes permiso para ver esta página.')
        return redirect('core:dashboard_principal')
    
    return render(request, 'core/mis_competencias.html', context)


@login_required
def crear_competencia(request):
    """Crear una nueva competencia"""
    if request.user.tipo_usuario != 'profesor':
        messages.error(request, 'Solo los profesores pueden crear competencias.')
        return redirect('core:mis_competencias')
    
    if request.method == 'POST':
        form = CompetenciaForm(request.POST)
        if form.is_valid():
            competencia = form.save(commit=False)
            competencia.creada_por = request.user  # CORREGIDO
            competencia.save()
            messages.success(request, '✅ Competencia creada exitosamente.')
            return redirect('core:mis_competencias')
    else:
        form = CompetenciaForm()
    
    return render(request, 'core/crear_competencia.html', {
        'titulo': 'Crear Competencia',
        'form': form,
    })


@login_required
def editar_competencia(request, pk):
    """Editar una competencia existente"""
    competencia = get_object_or_404(Competencia, pk=pk)
    
    # CORREGIDO: usar 'creada_por' en lugar de 'creador'
    if request.user.tipo_usuario != 'profesor' or competencia.creada_por != request.user:
        messages.error(request, 'No tienes permiso para editar esta competencia.')
        return redirect('core:lista_competencias')
    
    if request.method == 'POST':
        form = CompetenciaForm(request.POST, instance=competencia)
        if form.is_valid():
            form.save()
            messages.success(request, '✅ Competencia actualizada exitosamente.')
            return redirect('core:mis_competencias')
    else:
        form = CompetenciaForm(instance=competencia)
    
    return render(request, 'core/editar_competencia.html', {
        'titulo': f'Editar: {competencia.nombre}',
        'form': form,
        'competencia': competencia,
    })


@login_required
def detalle_competencia(request, pk):
    """Ver detalle de una competencia"""
    competencia = get_object_or_404(Competencia, pk=pk)
    
    context = {
        'titulo': competencia.nombre,
        'competencia': competencia,
    }
    
    return render(request, 'core/detalle_competencia.html', context)


# Alias para mantener compatibilidad con URLs antiguas
mis_competencias = lista_competencias


# ========== DASHBOARD PRINCIPAL ==========

@any_user_required
def dashboard_principal(request):
    """
    Dashboard principal que integra competencias, cursos y actividades
    """
    user = request.user
    context = {
        'page_title': 'Dashboard Principal',
        'user_type': user.tipo_usuario if hasattr(user, 'tipo_usuario') else 'alumno'
    }
    
    try:
        # Información básica del usuario
        context['usuario'] = user
        context['hora_actual'] = timezone.now()
        
        # Estadísticas rápidas
        context['estadisticas'] = obtener_estadisticas_rapidas(user)
        
        # ========== DASHBOARD PARA ALUMNOS ==========
        if context['user_type'] == 'alumno':
            progreso_competencias = ProgresoCompetencia.objects.filter(
                alumno=user
            ).select_related('competencia').order_by('-fecha_actualizacion')[:5]
            
            cursos_inscritos = Curso.objects.filter(
                inscripciones__alumno=user,
                inscripciones__estado='activo'
            ).order_by('-fecha_creacion')[:5]
            
            tareas_pendientes = obtener_tareas_pendientes(user)
            examenes_proximos = obtener_examenes_proximos(user)
            
            ejercicios_recientes = RespuestaAlumno.objects.filter(
                alumno=user
            ).select_related('ejercicio').order_by('-fecha_respuesta')[:5]
            
            progreso_general = calcular_progreso_general_alumno(user)
            
            context.update({
                'progreso_competencias': progreso_competencias,
                'cursos_inscritos': cursos_inscritos,
                'tareas_pendientes': tareas_pendientes,
                'examenes_proximos': examenes_proximos,
                'ejercicios_recientes': ejercicios_recientes,
                'progreso_general': progreso_general,
                'modo_alumno': True,
            })
        
        # ========== DASHBOARD PARA PROFESORES ==========
        elif context['user_type'] == 'profesor':
            cursos_dictados = Curso.objects.filter(profesor=user).order_by('-fecha_creacion')[:5]
            competencias_creadas = Competencia.objects.filter(creada_por=user).order_by('-fecha_creacion')[:5]  # CORREGIDO
            tareas_recientes = Tarea.objects.filter(curso__profesor=user).order_by('-fecha_creacion')[:5]
            examenes_recientes = Examen.objects.filter(curso__profesor=user).order_by('-fecha_creacion')[:5]
            materiales_recientes = MaterialDidactico.objects.filter(autor=user).order_by('-fecha_creacion')[:5]
            estadisticas_detalladas = obtener_estadisticas_profesor(user)
            
            context.update({
                'cursos_dictados': cursos_dictados,
                'competencias_creadas': competencias_creadas,
                'tareas_recientes': tareas_recientes,
                'examenes_recientes': examenes_recientes,
                'materiales_recientes': materiales_recientes,
                'estadisticas_detalladas': estadisticas_detalladas,
                'modo_profesor': True,
            })
        
        # ========== DASHBOARD PARA INSTITUCIONES ==========
        elif context['user_type'] == 'institucion':
            estadisticas_institucion = obtener_estadisticas_institucion(user)
            
            profesores_institucion = Usuario.objects.filter(
                tipo_usuario='profesor',
                institucion=user.institucion if hasattr(user, 'institucion') else ''
            ).count() if hasattr(user, 'institucion') else 0
            
            alumnos_institucion = Usuario.objects.filter(
                tipo_usuario='alumno',
                institucion=user.institucion if hasattr(user, 'institucion') else ''
            ).count() if hasattr(user, 'institucion') else 0
            
            context.update({
                'estadisticas_institucion': estadisticas_institucion,
                'total_profesores': profesores_institucion,
                'total_alumnos': alumnos_institucion,
                'modo_institucion': True,
            })
        
        # Actividades recientes
        context['actividades_recientes'] = obtener_actividades_recientes(user, context['user_type'])
        
        # Datos para gráficos
        if request.GET.get('datos_graficos'):
            context['datos_graficos'] = obtener_datos_graficos(user, context['user_type'])
        
        # Calendario de eventos
        context['eventos_calendario'] = obtener_eventos_calendario(user, context['user_type'])
        
        # Recomendaciones
        context['recomendaciones'] = obtener_recomendaciones(user, context['user_type'])
    
    except Exception as e:
        messages.error(request, f'Error al cargar el dashboard: {str(e)}')
        context['error'] = str(e)
    
    return render(request, 'core/dashboard_principal.html', context)


# ========== FUNCIONES AUXILIARES ==========

def obtener_estadisticas_rapidas(user):
    """Obtiene estadísticas rápidas según tipo de usuario"""
    if not hasattr(user, 'tipo_usuario'):
        return {}
    
    if user.tipo_usuario == 'alumno':
        cursos_activos = Inscripcion.objects.filter(alumno=user, estado='activo').count()
        tareas_pendientes = Tarea.objects.filter(
            curso__inscripciones__alumno=user,
            curso__inscripciones__estado='activo',
            fecha_limite__gt=timezone.now()
        ).count()
        examenes_proximos = Examen.objects.filter(
            curso__inscripciones__alumno=user,
            curso__inscripciones__estado='activo',
            fecha_inicio__gt=timezone.now()
        ).count()
        progreso_competencias = ProgresoCompetencia.objects.filter(alumno=user, completado=True).count()
        
        return {
            'cursos_activos': cursos_activos,
            'tareas_pendientes': tareas_pendientes,
            'examenes_proximos': examenes_proximos,
            'competencias_completadas': progreso_competencias,
        }
    
    elif user.tipo_usuario == 'profesor':
        cursos_dictados = Curso.objects.filter(profesor=user).count()
        total_alumnos = Inscripcion.objects.filter(curso__profesor=user, estado='activo').count()
        tareas_creadas = Tarea.objects.filter(curso__profesor=user).count()
        examenes_creados = Examen.objects.filter(curso__profesor=user).count()
        
        return {
            'cursos_dictados': cursos_dictados,
            'total_alumnos': total_alumnos,
            'tareas_creadas': tareas_creadas,
            'examenes_creados': examenes_creados,
        }
    
    elif user.tipo_usuario == 'institucion':
        profesores = Usuario.objects.filter(
            tipo_usuario='profesor',
            institucion=user.institucion if hasattr(user, 'institucion') else ''
        ).count() if hasattr(user, 'institucion') else 0
        
        alumnos = Usuario.objects.filter(
            tipo_usuario='alumno',
            institucion=user.institucion if hasattr(user, 'institucion') else ''
        ).count() if hasattr(user, 'institucion') else 0
        
        cursos = Curso.objects.filter(
            profesor__institucion=user.institucion if hasattr(user, 'institucion') else ''
        ).count() if hasattr(user, 'institucion') else 0
        
        return {
            'total_profesores': profesores,
            'total_alumnos': alumnos,
            'total_cursos': cursos,
        }
    
    return {}


def obtener_tareas_pendientes(user):
    """Obtiene tareas pendientes para alumnos"""
    ahora = timezone.now()
    
    tareas_entregadas_ids = EntregaTarea.objects.filter(alumno=user).values_list('tarea_id', flat=True)
    
    tareas = Tarea.objects.filter(
        curso__inscripciones__alumno=user,
        curso__inscripciones__estado='activo',
        activa=True
    ).exclude(
        id__in=tareas_entregadas_ids
    ).filter(
        fecha_limite__gt=ahora
    ).order_by('fecha_limite')[:10]
    
    for tarea in tareas:
        diferencia = tarea.fecha_limite - ahora
        tarea.dias_restantes = diferencia.days
        tarea.estado = 'pendiente' if diferencia.days > 1 else 'urgente'
        tarea.estado_color = 'warning' if diferencia.days <= 2 else 'primary'
    
    return tareas


def obtener_examenes_proximos(user):
    """Obtiene exámenes próximos para alumnos"""
    ahora = timezone.now()
    
    examenes = Examen.objects.filter(
        curso__inscripciones__alumno=user,
        curso__inscripciones__estado='activo'
    ).filter(
        fecha_inicio__gt=ahora
    ).order_by('fecha_inicio')[:10]
    
    for examen in examenes:
        diferencia = examen.fecha_inicio - ahora
        examen.dias_restantes = diferencia.days
        examen.estado = 'pendiente' if diferencia.days > 2 else 'próximo'
        examen.estado_color = 'info' if diferencia.days > 2 else 'warning'
    
    return examenes


def calcular_progreso_general_alumno(user):
    """Calcula el progreso general del alumno"""
    progreso_competencias = ProgresoCompetencia.objects.filter(alumno=user)
    total_competencias = progreso_competencias.count()
    completadas = progreso_competencias.filter(completado=True).count()
    
    tareas_completadas = EntregaTarea.objects.filter(alumno=user).count()
    
    promedio_tareas = EntregaTarea.objects.filter(
        alumno=user,
        calificada=True
    ).aggregate(Avg('calificacion'))['calificacion__avg'] or 0
    
    promedio_examenes = ResultadoExamen.objects.filter(
        alumno=user,
        completado=True
    ).aggregate(Avg('calificacion'))['calificacion__avg'] or 0
    
    ejercicios_resueltos = RespuestaAlumno.objects.filter(alumno=user).count()
    
    return {
        'competencias_completadas': completadas,
        'total_competencias': total_competencias,
        'tareas_completadas': tareas_completadas,
        'promedio_tareas': round(promedio_tareas, 1),
        'promedio_examenes': round(promedio_examenes, 1),
        'ejercicios_resueltos': ejercicios_resueltos,
        'progreso_porcentaje': round((completadas / total_competencias * 100) if total_competencias > 0 else 0, 1)
    }


def obtener_estadisticas_profesor(user):
    """Obtiene estadísticas detalladas para profesores"""
    cursos = Curso.objects.filter(profesor=user)
    
    total_alumnos = Inscripcion.objects.filter(curso__profesor=user, estado='activo').count()
    tareas_creadas = Tarea.objects.filter(curso__profesor=user).count()
    examenes_creados = Examen.objects.filter(curso__profesor=user).count()
    
    promedio_tareas = EntregaTarea.objects.filter(
        tarea__curso__profesor=user,
        calificada=True
    ).aggregate(Avg('calificacion'))['calificacion__avg'] or 0
    
    promedio_examenes = ResultadoExamen.objects.filter(
        examen__curso__profesor=user,
        completado=True
    ).aggregate(Avg('calificacion'))['calificacion__avg'] or 0
    
    competencias_creadas = Competencia.objects.filter(creada_por=user).count()  # CORREGIDO
    
    tareas_con_entregas = Tarea.objects.filter(
        curso__profesor=user
    ).annotate(
        num_entregas=Count('entregatarea')
    ).filter(num_entregas__gt=0).count()
    
    return {
        'total_cursos': cursos.count(),
        'total_alumnos': total_alumnos,
        'tareas_creadas': tareas_creadas,
        'examenes_creados': examenes_creados,
        'promedio_tareas': round(promedio_tareas, 1),
        'promedio_examenes': round(promedio_examenes, 1),
        'competencias_creadas': competencias_creadas,
        'tareas_con_entregas': tareas_con_entregas,
        'porcentaje_participacion': round((tareas_con_entregas / tareas_creadas * 100) if tareas_creadas > 0 else 0, 1)
    }


def obtener_estadisticas_institucion(user):
    """Obtiene estadísticas para instituciones"""
    if not hasattr(user, 'institucion') or not user.institucion:
        return {}
    
    institucion_nombre = user.institucion
    
    profesores = Usuario.objects.filter(tipo_usuario='profesor', institucion=institucion_nombre).count()
    alumnos = Usuario.objects.filter(tipo_usuario='alumno', institucion=institucion_nombre).count()
    cursos = Curso.objects.filter(profesor__institucion=institucion_nombre).count()
    tareas = Tarea.objects.filter(curso__profesor__institucion=institucion_nombre).count()
    examenes = Examen.objects.filter(curso__profesor__institucion=institucion_nombre).count()
    competencias = Competencia.objects.filter(creada_por__institucion=institucion_nombre).count()  # CORREGIDO
    
    return {
        'profesores': profesores,
        'alumnos': alumnos,
        'cursos': cursos,
        'tareas': tareas,
        'examenes': examenes,
        'competencias': competencias,
        'total_usuarios': profesores + alumnos,
        'nombre_institucion': institucion_nombre
    }


def obtener_actividades_recientes(user, user_type):
    """Obtiene actividades recientes según tipo de usuario"""
    actividades = []
    
    if user_type == 'alumno':
        ejercicios = RespuestaAlumno.objects.filter(
            alumno=user
        ).select_related('ejercicio').order_by('-fecha_respuesta')[:5]
        
        for ejercicio in ejercicios:
            actividades.append({
                'tipo': 'ejercicio',
                'titulo': f'Ejercicio: {ejercicio.ejercicio.titulo[:50]}...',
                'descripcion': f'Resuelto el {ejercicio.fecha_respuesta.strftime("%d/%m %H:%M")}',
                'icono': 'fa-calculator',
                'color': 'info',
                'fecha': ejercicio.fecha_respuesta,
                'url': '#'
            })
        
        entregas = EntregaTarea.objects.filter(
            alumno=user
        ).select_related('tarea').order_by('-fecha_entrega')[:3]
        
        for entrega in entregas:
            actividades.append({
                'tipo': 'tarea',
                'titulo': f'Tarea: {entrega.tarea.titulo[:50]}...',
                'descripcion': f'Entregada el {entrega.fecha_entrega.strftime("%d/%m")}',
                'icono': 'fa-tasks',
                'color': 'success' if entrega.calificada else 'warning',
                'fecha': entrega.fecha_entrega,
                'url': '#'
            })
    
    elif user_type == 'profesor':
        tareas = Tarea.objects.filter(curso__profesor=user).order_by('-fecha_creacion')[:5]
        
        for tarea in tareas:
            actividades.append({
                'tipo': 'tarea',
                'titulo': f'Nueva tarea: {tarea.titulo[:50]}...',
                'descripcion': f'Creada para {tarea.curso.nombre}',
                'icono': 'fa-tasks',
                'color': 'primary',
                'fecha': tarea.fecha_creacion,
                'url': '#'
            })
        
        examenes = Examen.objects.filter(curso__profesor=user).order_by('-fecha_creacion')[:3]
        
        for examen in examenes:
            actividades.append({
                'tipo': 'examen',
                'titulo': f'Nuevo examen: {examen.titulo[:50]}...',
                'descripcion': f'Creado para {examen.curso.nombre}',
                'icono': 'fa-file-alt',
                'color': 'info',
                'fecha': examen.fecha_creacion,
                'url': '#'
            })
    
    return actividades[:8]


def obtener_datos_graficos(user, user_type):
    """Obtiene datos para gráficos según tipo de usuario"""
    ahora = timezone.now()
    ultimo_mes = ahora - timedelta(days=30)
    
    if user_type == 'alumno':
        datos_progreso = []
        for i in range(7, 0, -1):
            fecha = ahora - timedelta(days=i)
            inicio_dia = fecha.replace(hour=0, minute=0, second=0, microsecond=0)
            fin_dia = fecha.replace(hour=23, minute=59, second=59, microsecond=999999)
            
            ejercicios_dia = RespuestaAlumno.objects.filter(
                alumno=user,
                fecha_respuesta__range=(inicio_dia, fin_dia)
            ).count()
            
            datos_progreso.append({
                'fecha': fecha.strftime('%d/%m'),
                'ejercicios': ejercicios_dia
            })
        
        tipos_ejercicios = RespuestaAlumno.objects.filter(
            alumno=user
        ).values('ejercicio__tipo').annotate(total=Count('id'))
        
        return {
            'progreso_diario': datos_progreso,
            'tipos_ejercicios': list(tipos_ejercicios),
            'modo': 'alumno'
        }
    
    elif user_type == 'profesor':
        cursos = Curso.objects.filter(profesor=user)
        datos_participacion = []
        
        for curso in cursos:
            entregas_curso = EntregaTarea.objects.filter(
                tarea__curso=curso,
                fecha_entrega__gte=ultimo_mes
            ).count()
            
            datos_participacion.append({
                'curso': curso.nombre[:20],
                'entregas': entregas_curso,
                'alumnos': Inscripcion.objects.filter(curso=curso, estado='activo').count()
            })
        
        datos_calificaciones = []
        for curso in cursos:
            promedio = EntregaTarea.objects.filter(
                tarea__curso=curso,
                calificada=True
            ).aggregate(Avg('calificacion'))['calificacion__avg'] or 0
            
            if promedio > 0:
                datos_calificaciones.append({
                    'curso': curso.nombre[:20],
                    'promedio': round(promedio, 1)
                })
        
        return {
            'participacion_cursos': datos_participacion[:10],
            'calificaciones_cursos': datos_calificaciones[:10],
            'modo': 'profesor'
        }
    
    return {}


def obtener_eventos_calendario(user, user_type):
    """Obtiene eventos para el calendario"""
    ahora = timezone.now()
    proximo_mes = ahora + timedelta(days=30)
    eventos = []
    
    if user_type == 'alumno':
        tareas = Tarea.objects.filter(
            curso__inscripciones__alumno=user,
            curso__inscripciones__estado='activo',
            fecha_limite__range=(ahora, proximo_mes)
        )[:5]
        
        for tarea in tareas:
            eventos.append({
                'titulo': f'Tarea: {tarea.titulo[:30]}...',
                'fecha': tarea.fecha_limite,
                'tipo': 'tarea',
                'color': '#FFC107',
                'icono': 'fa-tasks'
            })
        
        examenes = Examen.objects.filter(
            curso__inscripciones__alumno=user,
            curso__inscripciones__estado='activo',
            fecha_inicio__range=(ahora, proximo_mes)
        )[:5]
        
        for examen in examenes:
            eventos.append({
                'titulo': f'Examen: {examen.titulo[:30]}...',
                'fecha': examen.fecha_inicio,
                'tipo': 'examen',
                'color': '#0D6EFD',
                'icono': 'fa-file-alt'
            })
    
    elif user_type == 'profesor':
        tareas = Tarea.objects.filter(
            curso__profesor=user,
            fecha_limite__range=(ahora, proximo_mes)
        )[:5]
        
        for tarea in tareas:
            eventos.append({
                'titulo': f'Límite: {tarea.titulo[:30]}...',
                'fecha': tarea.fecha_limite,
                'tipo': 'tarea',
                'color': '#DC3545',
                'icono': 'fa-clock'
            })
    
    return eventos[:10]


def obtener_recomendaciones(user, user_type):
    """Obtiene recomendaciones personalizadas"""
    recomendaciones = []
    
    if user_type == 'alumno':
        competencias_bajo_progreso = ProgresoCompetencia.objects.filter(
            alumno=user,
            porcentaje_completado__lt=50
        ).select_related('competencia')[:3]
        
        for competencia in competencias_bajo_progreso:
            recomendaciones.append({
                'tipo': 'competencia',
                'titulo': f'Mejorar {competencia.competencia.nombre}',
                'descripcion': f'Progreso actual: {competencia.porcentaje_completado}%',
                'accion': 'Practicar ejercicios',
                'color': 'warning'
            })
        
        cursos_inactivos = Curso.objects.filter(
            inscripciones__alumno=user,
            inscripciones__estado='activo'
        ).annotate(
            ultima_actividad=Max('tarea__fecha_limite')
        ).filter(
            ultima_actividad__lt=timezone.now() - timedelta(days=14)
        )[:2]
        
        for curso in cursos_inactivos:
            recomendaciones.append({
                'tipo': 'curso',
                'titulo': f'Revisar {curso.nombre}',
                'descripcion': 'Sin actividad reciente',
                'accion': 'Ver materiales',
                'color': 'info'
            })
    
    elif user_type == 'profesor':
        cursos_baja_participacion = Curso.objects.filter(
            profesor=user
        ).annotate(
            participacion=Count('tarea__entregatarea')
        ).filter(participacion__lt=5)[:3]
        
        for curso in cursos_baja_participacion:
            recomendaciones.append({
                'tipo': 'curso',
                'titulo': f'Motivar participación en {curso.nombre}',
                'descripcion': f'Solo {curso.participacion} entregas recientes',
                'accion': 'Crear actividades',
                'color': 'warning'
            })
        
        # CORREGIDO: usar 'creada_por' en lugar de 'creador'
        competencias_sin_uso = Competencia.objects.filter(
            creada_por=user
        ).exclude(
            id__in=Curso.objects.filter(profesor=user).values('competencias_curso__competencia')
        )[:2]
        
        for competencia in competencias_sin_uso:
            recomendaciones.append({
                'tipo': 'competencia',
                'titulo': f'Utilizar {competencia.nombre}',
                'descripcion': 'No está siendo usada en ningún curso',
                'accion': 'Asignar a curso',
                'color': 'info'
            })
    
    if not recomendaciones:
        if user_type == 'alumno':
            recomendaciones.append({
                'tipo': 'general',
                'titulo': '¡Comienza ahora!',
                'descripcion': 'Explora las herramientas de IA para mejorar en matemáticas',
                'accion': 'Usar resolutor IA',
                'color': 'success'
            })
        elif user_type == 'profesor':
            recomendaciones.append({
                'tipo': 'general',
                'titulo': 'Crear nuevo material',
                'descripcion': 'Usa la IA para generar ejercicios y materiales didácticos',
                'accion': 'Generar con IA',
                'color': 'success'
            })
    
    return recomendaciones[:5]


# ========== VISTAS DE CALENDARIO Y EXPLORACIÓN ==========

@any_user_required
def calendario_competencias(request):
    """Vista del calendario de actividades relacionadas con competencias"""
    context = {'page_title': 'Calendario de Competencias'}
    
    try:
        user = request.user
        user_type = user.tipo_usuario if hasattr(user, 'tipo_usuario') else 'alumno'
        
        eventos = []
        ahora = timezone.now()
        proximo_mes = ahora + timedelta(days=30)
        
        if user_type == 'alumno':
            tareas = Tarea.objects.filter(
                curso__inscripciones__alumno=user,
                curso__inscripciones__estado='activo',
                fecha_limite__range=(ahora, proximo_mes)
            ).select_related('curso')[:10]
            
            for tarea in tareas:
                eventos.append({
                    'titulo': f'Tarea: {tarea.titulo}',
                    'fecha': tarea.fecha_limite,
                    'tipo': 'tarea',
                    'color': '#FFC107',
                    'competencia': tarea.curso.nombre
                })
        
        elif user_type == 'profesor':
            tareas = Tarea.objects.filter(
                curso__profesor=user,
                fecha_limite__range=(ahora, proximo_mes)
            ).select_related('curso')[:10]
            
            for tarea in tareas:
                eventos.append({
                    'titulo': f'Límite: {tarea.titulo}',
                    'fecha': tarea.fecha_limite,
                    'tipo': 'revision',
                    'color': '#DC3545',
                    'competencia': tarea.curso.nombre
                })
        
        context['eventos'] = eventos
        
    except Exception as e:
        messages.error(request, f'Error cargando calendario: {str(e)}')
        context['error'] = str(e)
    
    return render(request, 'core/calendario_competencias.html', context)


@any_user_required
def explorar_competencias(request):
    """Vista para explorar todas las competencias disponibles"""
    context = {'page_title': 'Explorar Competencias'}
    
    try:
        nivel = request.GET.get('nivel', '')
        area = request.GET.get('area', '')
        dificultad = request.GET.get('dificultad', '')
        
        competencias = Competencia.objects.filter(activa=True)
        
        if nivel:
            competencias = competencias.filter(nivel=nivel)
        
        orden = request.GET.get('orden', 'codigo')
        if orden in ['codigo', 'nombre', 'fecha_creacion']:
            competencias = competencias.order_by(orden)
        
        competencias_por_nivel = {}
        for competencia in competencias:
            if competencia.nivel not in competencias_por_nivel:
                competencias_por_nivel[competencia.nivel] = []
            competencias_por_nivel[competencia.nivel].append(competencia)
        
        context.update({
            'competencias': competencias,
            'competencias_por_nivel': competencias_por_nivel,
            'filtros': {
                'nivel': nivel,
                'area': area,
                'dificultad': dificultad,
                'orden': orden,
            },
            'total_competencias': competencias.count(),
        })
        
    except Exception as e:
        messages.error(request, f'Error cargando competencias: {str(e)}')
        context['error'] = str(e)
    
    return render(request, 'core/explorar_competencias.html', context)


# ========== VISTAS DE API ==========

@any_user_required
def api_estadisticas_en_tiempo_real(request):
    """API para obtener estadísticas en tiempo real (AJAX)"""
    if not request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({'error': 'Solo peticiones AJAX'}, status=400)
    
    try:
        user = request.user
        user_type = user.tipo_usuario if hasattr(user, 'tipo_usuario') else 'alumno'
        ahora = timezone.now()
        datos = {}
        
        if user_type == 'alumno':
            inicio_hoy = ahora.replace(hour=0, minute=0, second=0, microsecond=0)
            ejercicios_hoy = RespuestaAlumno.objects.filter(
                alumno=user,
                fecha_respuesta__gte=inicio_hoy
            ).count()
            
            proximas_48h = ahora + timedelta(hours=48)
            tareas_proximas = Tarea.objects.filter(
                curso__inscripciones__alumno=user,
                curso__inscripciones__estado='activo',
                fecha_limite__range=(ahora, proximas_48h)
            ).count()
            
            datos = {
                'ejercicios_hoy': ejercicios_hoy,
                'tareas_proximas': tareas_proximas,
                'hora_actual': ahora.strftime('%H:%M'),
                'estado': 'activo'
            }
        
        elif user_type == 'profesor':
            ultima_hora = ahora - timedelta(hours=1)
            entregas_recientes = EntregaTarea.objects.filter(
                tarea__curso__profesor=user,
                fecha_entrega__gte=ultima_hora
            ).count()
            
            tareas_por_calificar = EntregaTarea.objects.filter(
                tarea__curso__profesor=user,
                calificada=False
            ).count()
            
            datos = {
                'entregas_recientes': entregas_recientes,
                'tareas_por_calificar': tareas_por_calificar,
                'hora_actual': ahora.strftime('%H:%M'),
                'estado': 'activo'
            }
        
        return JsonResponse({
            'success': True,
            'datos': datos,
            'timestamp': ahora.isoformat()
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@any_user_required
def api_obtener_progreso(request):
    """API para obtener progreso detallado (AJAX)"""
    if not request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({'error': 'Solo peticiones AJAX'}, status=400)
    
    try:
        user = request.user
        user_type = user.tipo_usuario if hasattr(user, 'tipo_usuario') else 'alumno'
        datos = {}
        
        if user_type == 'alumno':
            progreso_competencias = ProgresoCompetencia.objects.filter(
                alumno=user
            ).values('competencia__nombre', 'porcentaje_completado').order_by('-porcentaje_completado')[:10]
            
            progreso_cursos = []
            cursos = Curso.objects.filter(
                inscripciones__alumno=user,
                inscripciones__estado='activo'
            )
            
            for curso in cursos:
                tareas_curso = Tarea.objects.filter(curso=curso).count()
                entregas_curso = EntregaTarea.objects.filter(
                    tarea__curso=curso,
                    alumno=user
                ).count()
                
                progreso = (entregas_curso / tareas_curso * 100) if tareas_curso > 0 else 0
                
                progreso_cursos.append({
                    'curso': curso.nombre,
                    'progreso': round(progreso, 1),
                    'tareas': tareas_curso,
                    'entregas': entregas_curso
                })
            
            datos = {
                'progreso_competencias': list(progreso_competencias),
                'progreso_cursos': progreso_cursos
            }
        
        elif user_type == 'profesor':
            participacion_cursos = []
            cursos = Curso.objects.filter(profesor=user)
            
            for curso in cursos:
                total_alumnos = Inscripcion.objects.filter(curso=curso, estado='activo').count()
                tareas_curso = Tarea.objects.filter(curso=curso).count()
                entregas_totales = EntregaTarea.objects.filter(tarea__curso=curso).count()
                
                if total_alumnos > 0 and tareas_curso > 0:
                    max_entregas = total_alumnos * tareas_curso
                    participacion = (entregas_totales / max_entregas * 100) if max_entregas > 0 else 0
                else:
                    participacion = 0
                
                participacion_cursos.append({
                    'curso': curso.nombre,
                    'participacion': round(participacion, 1),
                    'alumnos': total_alumnos,
                    'tareas': tareas_curso,
                    'entregas': entregas_totales
                })
            
            datos = {'participacion_cursos': participacion_cursos}
        
        return JsonResponse({'success': True, 'datos': datos})
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


# ========== VISTAS DE PERFIL Y RESUMEN ==========

@any_user_required
def perfil_publico(request):
    """Vista para ver perfil público enfocado en competencias"""
    try:
        user = request.user
        context = {
            'page_title': 'Mi Perfil',
            'usuario': user,
            'tipo_usuario_display': user.get_tipo_usuario_display() if hasattr(user, 'get_tipo_usuario_display') else user.tipo_usuario
        }
        
        if hasattr(user, 'tipo_usuario'):
            if user.tipo_usuario == 'alumno':
                progreso_competencias = ProgresoCompetencia.objects.filter(alumno=user)
                context['total_competencias'] = progreso_competencias.count()
                context['competencias_completadas'] = progreso_competencias.filter(completado=True).count()
                context['nivel_promedio'] = progreso_competencias.aggregate(
                    promedio=Avg('nivel_dominio')
                )['promedio'] or 0
            
            elif user.tipo_usuario == 'profesor':
                competencias_creadas = Competencia.objects.filter(creada_por=user)  # CORREGIDO
                context['total_competencias_creadas'] = competencias_creadas.count()
                context['competencias_activas'] = competencias_creadas.filter(activa=True).count()
                
                competencias_populares = competencias_creadas.annotate(
                    num_usos=Count('cursos')
                ).order_by('-num_usos')[:3]
                context['competencias_populares'] = competencias_populares
    
    except Exception as e:
        messages.error(request, f'Error cargando perfil: {str(e)}')
        context['error'] = str(e)
    
    return render(request, 'authentication/perfil.html', context)


@any_user_required
def resumen_integrado(request):
    """Vista de resumen que muestra todos los datos integrados"""
    user = request.user
    context = {
        'page_title': 'Resumen Integrado',
        'user_type': user.tipo_usuario if hasattr(user, 'tipo_usuario') else 'alumno'
    }
    
    try:
        if context['user_type'] == 'alumno':
            cursos = Curso.objects.filter(
                inscripciones__alumno=user,
                inscripciones__estado='activo'
            )
            context['cursos_completos'] = cursos
            
            progreso_competencias = ProgresoCompetencia.objects.filter(
                alumno=user
            ).select_related('competencia')
            context['progreso_competencias_completo'] = progreso_competencias
            
            tareas = Tarea.objects.filter(
                curso__inscripciones__alumno=user,
                curso__inscripciones__estado='activo'
            )
            context['tareas_completas'] = tareas
            
            examenes = Examen.objects.filter(
                curso__inscripciones__alumno=user,
                curso__inscripciones__estado='activo'
            )
            context['examenes_completos'] = examenes
            
            context['estadisticas_completas'] = {
                'cursos': cursos.count(),
                'competencias': progreso_competencias.count(),
                'tareas': tareas.count(),
                'examenes': examenes.count(),
                'entregas': EntregaTarea.objects.filter(alumno=user).count(),
                'examenes_realizados': ResultadoExamen.objects.filter(alumno=user).count(),
            }
        
        elif context['user_type'] == 'profesor':
            cursos = Curso.objects.filter(profesor=user)
            context['cursos_completos'] = cursos
            
            competencias = Competencia.objects.filter(creada_por=user)  # CORREGIDO
            context['competencias_completas'] = competencias
            
            tareas = Tarea.objects.filter(curso__profesor=user)
            context['tareas_completas'] = tareas
            
            examenes = Examen.objects.filter(curso__profesor=user)
            context['examenes_completos'] = examenes
            
            context['estadisticas_completas'] = {
                'cursos': cursos.count(),
                'competencias': competencias.count(),
                'tareas': tareas.count(),
                'examenes': examenes.count(),
                'alumnos': Inscripcion.objects.filter(curso__profesor=user, estado='activo').count(),
                'entregas': EntregaTarea.objects.filter(tarea__curso__profesor=user).count(),
            }
    
    except Exception as e:
        messages.error(request, f'Error cargando resumen: {str(e)}')
        context['error'] = str(e)
    
    return render(request, 'core/resumen_integrado.html', context)