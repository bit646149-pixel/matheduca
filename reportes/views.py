# reportes/views.py - VERSIÓN COMPLETA CORREGIDA
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Avg, Count, Sum, Q
from django.utils import timezone
from django.contrib import messages
from datetime import timedelta, datetime

# IMPORTACIONES CORREGIDAS
from actividades.models import RespuestaAlumno, EntregaTarea, ResultadoExamen, Ejercicio, Tarea, Examen
from cursos.models import Inscripcion, Curso  # ¡IMPORTANTE: Curso ahora viene de cursos.models!
from core.models import Competencia  # Competencia se mantiene igual
from reportes.models import RegistroTiempo, RachaLogueo, LogroUsuario, Logro
from authentication.models import Usuario

@login_required
def avance_competencia(request):
    """Reporte de avance por competencia para alumnos"""
    if request.user.tipo_usuario != 'alumno':
        raise PermissionDenied("Esta vista es solo para alumnos")
    
    # Obtener inscripciones activas
    inscripciones = Inscripcion.objects.filter(
        alumno=request.user,
        estado='activo'
    ).select_related('curso')
    
    # Calcular avance por competencia
    avance_data = []
    for inscripcion in inscripciones:
        curso = inscripcion.curso
        
        # Obtener competencias del curso
        competencias_curso = curso.competencias.all()
        
        for competencia in competencias_curso:
            # Contar ejercicios resueltos en esta competencia
            ejercicios_resueltos = RespuestaAlumno.objects.filter(
                alumno=request.user,
                ejercicio__competencia=competencia,
                ejercicio__curso=curso
            ).count()
            
            # Total de ejercicios en la competencia
            total_ejercicios = Ejercicio.objects.filter(
                competencia=competencia,
                curso=curso,
                activo=True
            ).count()
            
            # Calcular porcentaje
            porcentaje = (ejercicios_resueltos / total_ejercicios * 100) if total_ejercicios > 0 else 0
            
            # Calificar desempeño
            respuestas_correctas = RespuestaAlumno.objects.filter(
                alumno=request.user,
                ejercicio__competencia=competencia,
                ejercicio__curso=curso,
                es_correcta=True
            ).count()
            
            desempeno = (respuestas_correctas / ejercicios_resueltos * 100) if ejercicios_resueltos > 0 else 0
            
            # Determinar nivel de dominio
            nivel_dominio = "Iniciando"
            if porcentaje >= 80:
                nivel_dominio = "Dominado"
            elif porcentaje >= 50:
                nivel_dominio = "Progresando"
            elif porcentaje > 0:
                nivel_dominio = "Iniciando"
            else:
                nivel_dominio = "No iniciado"
            
            avance_data.append({
                'curso': curso.nombre,
                'curso_codigo': curso.codigo,
                'competencia': competencia.nombre,
                'competencia_codigo': competencia.codigo,
                'ejercicios_resueltos': ejercicios_resueltos,
                'total_ejercicios': total_ejercicios,
                'porcentaje': round(porcentaje, 1),
                'desempeno': round(desempeno, 1),
                'nivel_dominio': nivel_dominio,
                'nivel_dificultad': competencia.get_nivel_dificultad_display() if hasattr(competencia, 'get_nivel_dificultad_display') else competencia.nivel,
                'color': competencia.color if hasattr(competencia, 'color') else '#3498db'
            })
    
    # Ordenar por porcentaje descendente
    avance_data.sort(key=lambda x: x['porcentaje'], reverse=True)
    
    # Estadísticas generales
    total_competencias = len(avance_data)
    competencias_dominadas = sum(1 for item in avance_data if item['porcentaje'] >= 80)
    competencias_en_progreso = sum(1 for item in avance_data if 50 <= item['porcentaje'] < 80)
    competencias_iniciando = sum(1 for item in avance_data if 0 < item['porcentaje'] < 50)
    
    estadisticas = {
        'total_competencias': total_competencias,
        'competencias_dominadas': competencias_dominadas,
        'competencias_en_progreso': competencias_en_progreso,
        'competencias_iniciando': competencias_iniciando,
        'porcentaje_dominadas': round(competencias_dominadas / total_competencias * 100, 1) if total_competencias > 0 else 0,
        'promedio_general': round(sum(item['porcentaje'] for item in avance_data) / total_competencias, 1) if total_competencias > 0 else 0,
    }
    
    return render(request, 'reportes/avance_competencia.html', {
        'avance_data': avance_data,
        'estadisticas': estadisticas,
        'titulo': 'Mi Avance por Competencia'
    })

@login_required
def notas_alumno(request):
    """Reporte de notas para alumnos"""
    if request.user.tipo_usuario != 'alumno':
        raise PermissionDenied("Esta vista es solo para alumnos")
    
    # Obtener todas las calificaciones
    notas = []
    
    # Tareas
    entregas = EntregaTarea.objects.filter(
        alumno=request.user,
        calificada=True
    ).select_related('tarea', 'tarea__curso')
    
    for entrega in entregas:
        notas.append({
            'tipo': 'Tarea',
            'nombre': entrega.tarea.titulo,
            'curso': entrega.tarea.curso.nombre,
            'curso_codigo': entrega.tarea.curso.codigo,
            'calificacion': entrega.calificacion,
            'fecha': entrega.fecha_entrega,
            'maximo': 20,
            'estado': 'Calificada' if entrega.calificada else 'Pendiente',
            'color': 'success' if entrega.calificacion and entrega.calificacion >= 11 else 'danger' if entrega.calificacion else 'warning'
        })
    
    # Exámenes
    resultados = ResultadoExamen.objects.filter(
        alumno=request.user,
        completado=True
    ).select_related('examen', 'examen__curso')
    
    for resultado in resultados:
        notas.append({
            'tipo': 'Examen',
            'nombre': resultado.examen.titulo,
            'curso': resultado.examen.curso.nombre,
            'curso_codigo': resultado.examen.curso.codigo,
            'calificacion': resultado.calificacion,
            'fecha': resultado.fecha_fin or resultado.fecha_inicio,
            'maximo': 20,
            'estado': 'Completado',
            'color': 'success' if resultado.calificacion and resultado.calificacion >= 11 else 'danger' if resultado.calificacion else 'info'
        })
    
    # Ordenar por fecha
    notas.sort(key=lambda x: x['fecha'], reverse=True)
    
    # Calcular promedios por curso
    promedios = {}
    for nota in notas:
        if nota['calificacion']:
            curso_key = f"{nota['curso']} ({nota['curso_codigo']})"
            if curso_key not in promedios:
                promedios[curso_key] = {'calificaciones': [], 'tipo': nota['tipo']}
            promedios[curso_key]['calificaciones'].append(nota['calificacion'])
    
    promedios_calculados = {}
    for curso, data in promedios.items():
        if data['calificaciones']:
            promedios_calculados[curso] = {
                'promedio': round(sum(data['calificaciones']) / len(data['calificaciones']), 1),
                'cantidad': len(data['calificaciones']),
                'tipo': data['tipo']
            }
    
    # Estadísticas generales
    total_calificaciones = sum(len(data['calificaciones']) for data in promedios.values())
    promedio_general = round(sum(sum(data['calificaciones']) for data in promedios.values()) / total_calificaciones, 1) if total_calificaciones > 0 else 0
    aprobadas = sum(1 for nota in notas if nota['calificacion'] and nota['calificacion'] >= 11)
    
    estadisticas = {
        'total_calificaciones': total_calificaciones,
        'promedio_general': promedio_general,
        'aprobadas': aprobadas,
        'reprobadas': total_calificaciones - aprobadas,
        'porcentaje_aprobadas': round(aprobadas / total_calificaciones * 100, 1) if total_calificaciones > 0 else 0,
    }
    
    return render(request, 'reportes/notas.html', {
        'notas': notas[:50],  # Mostrar solo las últimas 50
        'promedios': promedios_calculados,
        'estadisticas': estadisticas,
        'titulo': 'Mis Calificaciones'
    })

@login_required
def reporte_profesor(request, curso_id):
    """Reporte detallado del curso para profesores"""
    curso = get_object_or_404(Curso, id=curso_id)
    
    if request.user.tipo_usuario != 'profesor' or curso.profesor != request.user:
        raise PermissionDenied("No tienes permiso para ver este reporte")
    
    # Obtener todos los alumnos inscritos
    inscripciones = Inscripcion.objects.filter(
        curso=curso,
        estado='activo'
    ).select_related('alumno')
    
    reporte_alumnos = []
    
    for inscripcion in inscripciones:
        alumno = inscripcion.alumno
        
        # Calificaciones del alumno
        entregas = EntregaTarea.objects.filter(
            alumno=alumno,
            tarea__curso=curso,
            calificada=True
        )
        
        examenes = ResultadoExamen.objects.filter(
            alumno=alumno,
            examen__curso=curso,
            completado=True
        )
        
        # Calcular promedio
        calificaciones = []
        calificaciones.extend([e.calificacion for e in entregas if e.calificacion])
        calificaciones.extend([e.calificacion for e in examenes if e.calificacion])
        
        promedio = sum(calificaciones) / len(calificaciones) if calificaciones else 0
        
        # Avance por competencia
        avance_competencias = []
        for competencia in curso.competencias.all():
            ejercicios_resueltos = RespuestaAlumno.objects.filter(
                alumno=alumno,
                ejercicio__competencia=competencia,
                ejercicio__curso=curso
            ).count()
            
            total_ejercicios = Ejercicio.objects.filter(
                competencia=competencia,
                curso=curso,
                activo=True
            ).count()
            
            porcentaje = (ejercicios_resueltos / total_ejercicios * 100) if total_ejercicios > 0 else 0
            
            # Determinar estado
            estado = "danger"
            if porcentaje >= 80:
                estado = "success"
            elif porcentaje >= 50:
                estado = "warning"
            elif porcentaje > 0:
                estado = "info"
            
            avance_competencias.append({
                'competencia': competencia.nombre,
                'competencia_codigo': competencia.codigo,
                'porcentaje': round(porcentaje, 1),
                'ejercicios_resueltos': ejercicios_resueltos,
                'total_ejercicios': total_ejercicios,
                'estado': estado
            })
        
        # Tiempo de uso
        tiempo_total = RegistroTiempo.objects.filter(
            usuario=alumno,
            curso=curso
        ).aggregate(total=Sum('tiempo_minutos'))['total'] or 0
        
        # Asistencia y participación
        tareas_completadas = entregas.filter(entregado=True).count()
        total_tareas = Tarea.objects.filter(curso=curso, activa=True).count()
        porcentaje_tareas = (tareas_completadas / total_tareas * 100) if total_tareas > 0 else 0
        
        examenes_completados = examenes.filter(completado=True).count()
        total_examenes = Examen.objects.filter(curso=curso).count()
        porcentaje_examenes = (examenes_completados / total_examenes * 100) if total_examenes > 0 else 0
        
        reporte_alumnos.append({
            'alumno': alumno,
            'inscripcion': inscripcion,
            'promedio': round(promedio, 1),
            'avance_competencias': avance_competencias,
            'tiempo_total': tiempo_total,
            'tiempo_horas': round(tiempo_total / 60, 1),
            'entregas_completadas': tareas_completadas,
            'total_tareas': total_tareas,
            'porcentaje_tareas': round(porcentaje_tareas, 1),
            'examenes_completados': examenes_completados,
            'total_examenes': total_examenes,
            'porcentaje_examenes': round(porcentaje_examenes, 1),
            'estado_general': 'success' if promedio >= 11 else 'danger' if promedio > 0 else 'warning'
        })
    
    # Ordenar por promedio descendente
    reporte_alumnos.sort(key=lambda x: x['promedio'], reverse=True)
    
    # Estadísticas generales del curso
    estadisticas = {
        'total_alumnos': len(reporte_alumnos),
        'promedio_general': round(sum(a['promedio'] for a in reporte_alumnos) / len(reporte_alumnos), 1) if reporte_alumnos else 0,
        'mejor_promedio': reporte_alumnos[0]['promedio'] if reporte_alumnos else 0,
        'peor_promedio': reporte_alumnos[-1]['promedio'] if reporte_alumnos else 0,
        'tiempo_promedio': round(sum(a['tiempo_total'] for a in reporte_alumnos) / len(reporte_alumnos) if reporte_alumnos else 0),
        'tareas_promedio': round(sum(a['porcentaje_tareas'] for a in reporte_alumnos) / len(reporte_alumnos), 1) if reporte_alumnos else 0,
        'examenes_promedio': round(sum(a['porcentaje_examenes'] for a in reporte_alumnos) / len(reporte_alumnos), 1) if reporte_alumnos else 0,
    }
    
    return render(request, 'reportes/reporte_profesor.html', {
        'curso': curso,
        'reporte_alumnos': reporte_alumnos,
        'estadisticas': estadisticas,
        'titulo': f'Reporte del Curso: {curso.nombre}'
    })

@login_required
def rachas_alumno(request):
    """Reporte de rachas de logueo para alumnos"""
    if request.user.tipo_usuario != 'alumno':
        raise PermissionDenied("Esta vista es solo para alumnos")
    
    rachas = RachaLogueo.objects.filter(
        usuario=request.user
    ).order_by('-fecha_inicio')
    
    racha_activa = rachas.filter(activa=True).first()
    
    # Estadísticas de rachas
    racha_maxima = rachas.aggregate(maxima=Max('dias_consecutivos'))['maxima'] or 0
    racha_actual = racha_activa.dias_consecutivos if racha_activa else 0
    total_rachas = rachas.count()
    
    # Logros relacionados con rachas
    logros_rachas = LogroUsuario.objects.filter(
        usuario=request.user,
        logro__tipo='rachas'
    ).select_related('logro')
    
    return render(request, 'reportes/rachas.html', {
        'rachas': rachas,
        'racha_activa': racha_activa,
        'racha_maxima': racha_maxima,
        'racha_actual': racha_actual,
        'total_rachas': total_rachas,
        'logros_rachas': logros_rachas,
        'titulo': 'Mis Rachas de Actividad'
    })

@login_required
def tiempo_uso(request):
    """Reporte de tiempo de uso para alumnos"""
    if request.user.tipo_usuario != 'alumno':
        raise PermissionDenied("Esta vista es solo para alumnos")
    
    # Tiempo total
    tiempo_total = RegistroTiempo.objects.filter(
        usuario=request.user
    ).aggregate(total=Sum('tiempo_minutos'))['total'] or 0
    
    # Tiempo por curso
    tiempo_por_curso = RegistroTiempo.objects.filter(
        usuario=request.user
    ).exclude(curso__isnull=True).values('curso__nombre', 'curso__codigo').annotate(
        total=Sum('tiempo_minutos')
    ).order_by('-total')
    
    # Tiempo por tipo de actividad
    tiempo_por_actividad = RegistroTiempo.objects.filter(
        usuario=request.user
    ).values('tipo_actividad').annotate(
        total=Sum('tiempo_minutos')
    ).order_by('-total')
    
    # Últimos 7 días
    hoy = timezone.now().date()
    siete_dias_atras = hoy - timedelta(days=7)
    
    tiempo_ultima_semana = RegistroTiempo.objects.filter(
        usuario=request.user,
        fecha__gte=siete_dias_atras
    ).order_by('fecha')
    
    # Datos para gráfico
    datos_semana = []
    for i in range(7):
        fecha = hoy - timedelta(days=6-i)
        registros_dia = tiempo_ultima_semana.filter(fecha=fecha)
        tiempo_dia = sum(r.tiempo_minutos for r in registros_dia)
        datos_semana.append({
            'fecha': fecha,
            'dia': fecha.strftime('%a'),
            'tiempo': tiempo_dia,
            'formateado': f"{tiempo_dia//60}h {tiempo_dia%60}m" if tiempo_dia >= 60 else f"{tiempo_dia}m"
        })
    
    # Logros relacionados con tiempo
    logros_tiempo = LogroUsuario.objects.filter(
        usuario=request.user,
        logro__tipo='tiempo'
    ).select_related('logro')
    
    return render(request, 'reportes/tiempo_uso.html', {
        'tiempo_total': tiempo_total,
        'tiempo_horas': round(tiempo_total / 60, 1),
        'tiempo_por_curso': tiempo_por_curso,
        'tiempo_por_actividad': tiempo_por_actividad,
        'datos_semana': datos_semana,
        'logros_tiempo': logros_tiempo,
        'titulo': 'Mi Tiempo de Estudio'
    })

@login_required
def dashboard_reportes(request):
    """Dashboard principal de reportes"""
    if request.user.tipo_usuario == 'alumno':
        return render(request, 'reportes/dashboard_alumno.html', {
            'titulo': 'Mis Reportes',
            'secciones': [
                {'nombre': 'Avance por Competencia', 'url': 'avance_competencia', 'icono': 'chart-line', 'descripcion': 'Ver tu progreso en cada competencia'},
                {'nombre': 'Calificaciones', 'url': 'notas_alumno', 'icono': 'star', 'descripcion': 'Ver todas tus calificaciones'},
                {'nombre': 'Tiempo de Estudio', 'url': 'tiempo_uso', 'icono': 'clock', 'descripcion': 'Analizar tu tiempo de estudio'},
                {'nombre': 'Rachas de Actividad', 'url': 'rachas_alumno', 'icono': 'fire', 'descripcion': 'Ver tus rachas de actividad'},
            ]
        })
    elif request.user.tipo_usuario == 'profesor':
        # Obtener cursos del profesor
        cursos = Curso.objects.filter(profesor=request.user, activo=True)
        
        return render(request, 'reportes/dashboard_profesor.html', {
            'titulo': 'Reportes del Profesor',
            'cursos': cursos,
            'secciones': [
                {'nombre': 'Reportes por Curso', 'url': '#cursos', 'icono': 'chalkboard-teacher', 'descripcion': 'Ver reportes específicos de cada curso'},
            ]
        })
    else:
        return render(request, 'reportes/dashboard_general.html', {
            'titulo': 'Reportes del Sistema',
            'secciones': [
                {'nombre': 'Reportes Generales', 'url': '#', 'icono': 'chart-bar', 'descripcion': 'Reportes estadísticos del sistema'},
            ]
        })

@login_required
def logros_alumno(request):
    """Reporte de logros obtenidos por el alumno"""
    if request.user.tipo_usuario != 'alumno':
        raise PermissionDenied("Esta vista es solo para alumnos")
    
    logros = LogroUsuario.objects.filter(
        usuario=request.user
    ).select_related('logro').order_by('-fecha_obtencion')
    
    # Agrupar por tipo
    logros_por_tipo = {}
    for logro_usuario in logros:
        tipo = logro_usuario.logro.get_tipo_display()
        if tipo not in logros_por_tipo:
            logros_por_tipo[tipo] = []
        logros_por_tipo[tipo].append(logro_usuario)
    
    # Estadísticas
    total_logros = logros.count()
    total_puntos = sum(lu.logro.puntos for lu in logros)
    logros_por_nivel = {
        'Fácil': sum(1 for lu in logros if lu.logro.nivel_dificultad == 1),
        'Medio': sum(1 for lu in logros if lu.logro.nivel_dificultad == 2),
        'Difícil': sum(1 for lu in logros if lu.logro.nivel_dificultad == 3),
    }
    
    return render(request, 'reportes/logros.html', {
        'logros_por_tipo': logros_por_tipo,
        'total_logros': total_logros,
        'total_puntos': total_puntos,
        'logros_por_nivel': logros_por_nivel,
        'titulo': 'Mis Logros y Reconocimientos'
    })