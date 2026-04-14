# cursos/views.py - VERSIÓN COMPLETA
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.core.paginator import Paginator
from .models import Curso, Inscripcion, CursoCompetencia
from .forms import CrearCursoForm, CompetenciasCursoForm, InscripcionNuevoAlumnoForm

# ========== VISTAS DE CURSOS ==========

@login_required
def lista_cursos(request):
    """Lista todos los cursos según el tipo de usuario"""
    if request.user.tipo_usuario == 'profesor':
        cursos = Curso.objects.filter(profesor=request.user).prefetch_related('competencias_curso__competencia')
    elif request.user.tipo_usuario == 'alumno':
        cursos = Curso.objects.filter(
            inscripciones__alumno=request.user,
            inscripciones__estado='activo'
        ).prefetch_related('competencias_curso__competencia').distinct()
    else:
        cursos = Curso.objects.all().prefetch_related('competencias_curso__competencia')
    
    # Paginación
    paginator = Paginator(cursos, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'cursos': page_obj,
        'es_profesor': request.user.tipo_usuario == 'profesor',
        'es_alumno': request.user.tipo_usuario == 'alumno',
    }
    return render(request, 'cursos/lista.html', context)


@login_required
def crear_curso(request):
    """Crear un nuevo curso"""
    if request.user.tipo_usuario != 'profesor':
        raise PermissionDenied("Solo los profesores pueden crear cursos")
    
    if request.method == 'POST':
        form = CrearCursoForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            curso = form.save()
            messages.success(request, f'Curso "{curso.nombre}" creado exitosamente')
            return redirect('cursos:agregar_competencias_curso', curso_id=curso.id)
    else:
        form = CrearCursoForm(user=request.user)
    
    context = {
        'form': form,
        'titulo': 'Crear Nuevo Curso',
    }
    return render(request, 'cursos/crear.html', context)


@login_required
def editar_curso(request, curso_id):
    """Editar un curso existente"""
    curso = get_object_or_404(Curso, id=curso_id)
    
    if request.user.tipo_usuario != 'profesor' or curso.profesor != request.user:
        raise PermissionDenied("No tienes permiso para editar este curso")
    
    if request.method == 'POST':
        form = CrearCursoForm(request.POST, request.FILES, instance=curso, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, f'Curso "{curso.nombre}" actualizado exitosamente')
            return redirect('cursos:detalle_curso', curso_id=curso.id)
    else:
        form = CrearCursoForm(instance=curso, user=request.user)
    
    context = {
        'form': form,
        'curso': curso,
        'titulo': f'Editar Curso: {curso.nombre}',
        'editar': True,
    }
    return render(request, 'cursos/crear.html', context)


@login_required
def detalle_curso(request, curso_id):
    """Ver detalles de un curso"""
    curso = get_object_or_404(Curso, id=curso_id)
    
    # Verificar permisos
    if request.user.tipo_usuario == 'alumno':
        inscripcion = Inscripcion.objects.filter(alumno=request.user, curso=curso).first()
        if not inscripcion or inscripcion.estado != 'activo':
            inscrito = False
            puede_inscribirse = True
        else:
            inscrito = True
            puede_inscribirse = False
    elif request.user.tipo_usuario == 'profesor' and curso.profesor != request.user:
        raise PermissionDenied("No eres el profesor de este curso")
    
    # Obtener estadísticas
    num_alumnos = Inscripcion.objects.filter(curso=curso, estado='activo').count()
    
    # Obtener competencias asociadas
    competencias = CursoCompetencia.objects.filter(
        curso=curso
    ).select_related('competencia').order_by('orden')
    
    # Verificar si el usuario está inscrito (para alumnos)
    inscrito = False
    puede_inscribirse = False
    if request.user.tipo_usuario == 'alumno':
        inscripcion = Inscripcion.objects.filter(
            alumno=request.user, 
            curso=curso
        ).first()
        if inscripcion:
            inscrito = inscripcion.estado == 'activo'
            puede_inscribirse = inscripcion.estado == 'inactivo'
        else:
            puede_inscribirse = True
    
    context = {
        'curso': curso,
        'num_alumnos': num_alumnos,
        'competencias': competencias,
        'inscrito': inscrito,
        'puede_inscribirse': puede_inscribirse,
        'es_profesor': request.user.tipo_usuario == 'profesor' and curso.profesor == request.user,
        'es_alumno': request.user.tipo_usuario == 'alumno',
    }
    return render(request, 'cursos/detalle.html', context)


@login_required
def eliminar_curso(request, curso_id):
    """Eliminar un curso (solo profesor)"""
    curso = get_object_or_404(Curso, id=curso_id)
    
    if request.user.tipo_usuario != 'profesor' or curso.profesor != request.user:
        raise PermissionDenied("No tienes permiso para eliminar este curso")
    
    if request.method == 'POST':
        nombre_curso = curso.nombre
        curso.delete()
        messages.success(request, f'Curso "{nombre_curso}" eliminado exitosamente')
        return redirect('cursos:lista_cursos')
    
    context = {
        'curso': curso,
        'num_alumnos': Inscripcion.objects.filter(curso=curso, estado='activo').count()
    }
    return render(request, 'cursos/eliminar_confirmar.html', context)


# ========== VISTAS DE INSCRIPCIONES ==========

@login_required
def gestionar_inscripciones(request, curso_id):
    """Gestionar inscripciones - Permite crear nuevos alumnos e inscribirlos"""
    curso = get_object_or_404(Curso, id=curso_id)
    
    # Verificar que sea el profesor del curso
    if request.user.tipo_usuario != 'profesor' or curso.profesor != request.user:
        raise PermissionDenied("Solo el profesor puede gestionar inscripciones")
    
    # Procesar el formulario
    if request.method == 'POST':
        form = InscripcionNuevoAlumnoForm(request.POST)
        if form.is_valid():
            try:
                # Crear alumno e inscribir
                inscripcion = form.crear_alumno_e_inscribir(curso)
                messages.success(
                    request, 
                    f'¡Éxito! Se ha creado el alumno "{inscripcion.alumno.get_full_name()}" '
                    f'y se ha inscrito en el curso "{curso.nombre}"'
                )
                return redirect('cursos:gestionar_inscripciones', curso_id=curso.id)
            except Exception as e:
                messages.error(request, f'Error al crear el alumno: {str(e)}')
        else:
            # Mostrar errores del formulario
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{field}: {error}')
    else:
        form = InscripcionNuevoAlumnoForm()
    
    # Obtener todas las inscripciones
    inscripciones = Inscripcion.objects.filter(curso=curso).select_related('alumno').order_by('-fecha_inscripcion')
    
    # Estadísticas
    total_activos = inscripciones.filter(estado='activo').count()
    total_pendientes = inscripciones.filter(estado='pendiente').count()
    total_inactivos = inscripciones.filter(estado='inactivo').count()
    
    # Paginación
    paginator = Paginator(inscripciones, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'curso': curso,
        'form': form,
        'inscripciones': page_obj,
        'total_inscritos': inscripciones.count(),
        'total_activos': total_activos,
        'total_pendientes': total_pendientes,
        'total_inactivos': total_inactivos,
    }
    return render(request, 'cursos/inscripciones.html', context)


@login_required
def cambiar_estado_inscripcion(request, curso_id, inscripcion_id):
    """Cambiar estado de una inscripción"""
    curso = get_object_or_404(Curso, id=curso_id)
    inscripcion = get_object_or_404(Inscripcion, id=inscripcion_id, curso=curso)
    
    if request.user.tipo_usuario != 'profesor' or curso.profesor != request.user:
        raise PermissionDenied("No tienes permiso para cambiar el estado")
    
    if request.method == 'POST':
        nuevo_estado = request.POST.get('estado')
        # Validar estado
        estados_validos = [choice[0] for choice in Inscripcion.ESTADO_CHOICES]
        if nuevo_estado in estados_validos:
            inscripcion.estado = nuevo_estado
            inscripcion.save()
            messages.success(request, f'Estado actualizado a {inscripcion.get_estado_display()}')
        else:
            messages.error(request, "Estado inválido")
    
    return redirect('cursos:gestionar_inscripciones', curso_id=curso.id)


@login_required
def eliminar_inscripcion(request, curso_id, inscripcion_id):
    """Eliminar una inscripción"""
    curso = get_object_or_404(Curso, id=curso_id)
    inscripcion = get_object_or_404(Inscripcion, id=inscripcion_id, curso=curso)
    
    if request.user.tipo_usuario != 'profesor' or curso.profesor != request.user:
        raise PermissionDenied("No tienes permiso para eliminar esta inscripción")
    
    if request.method == 'POST':
        nombre_alumno = inscripcion.alumno.get_full_name()
        inscripcion.delete()
        messages.success(request, f'Inscripción de {nombre_alumno} eliminada exitosamente')
    
    return redirect('cursos:gestionar_inscripciones', curso_id=curso.id)


@login_required
def inscribirse_curso(request, curso_id):
    """Vista para que un alumno se inscriba a un curso"""
    if request.user.tipo_usuario != 'alumno':
        raise PermissionDenied("Solo los alumnos pueden inscribirse a cursos")
    
    curso = get_object_or_404(Curso, id=curso_id, activo=True)
    
    # Verificar si ya está inscrito
    if Inscripcion.objects.filter(curso=curso, alumno=request.user).exists():
        messages.warning(request, f"Ya estás inscrito en el curso '{curso.nombre}'")
        return redirect('cursos:detalle_curso', curso_id=curso.id)
    
    # Verificar capacidad máxima
    if curso.max_alumnos and curso.max_alumnos > 0:
        num_inscritos = Inscripcion.objects.filter(curso=curso, estado='activo').count()
        if num_inscritos >= curso.max_alumnos:
            messages.error(request, f"El curso '{curso.nombre}' ha alcanzado su capacidad máxima")
            return redirect('cursos:detalle_curso', curso_id=curso.id)
    
    # Crear inscripción
    Inscripcion.objects.create(
        curso=curso,
        alumno=request.user,
        estado='activo'
    )
    
    messages.success(request, f"¡Te has inscrito exitosamente en '{curso.nombre}'!")
    return redirect('cursos:detalle_curso', curso_id=curso.id)


@login_required
def desinscribirse_curso(request, curso_id):
    """Vista para que un alumno se desinscriba de un curso"""
    if request.user.tipo_usuario != 'alumno':
        raise PermissionDenied("Solo los alumnos pueden desinscribirse")
    
    curso = get_object_or_404(Curso, id=curso_id)
    
    # Buscar inscripción
    inscripcion = get_object_or_404(
        Inscripcion, 
        curso=curso, 
        alumno=request.user,
        estado='activo'
    )
    
    # Cambiar estado a inactivo
    inscripcion.estado = 'inactivo'
    inscripcion.save()
    
    messages.success(request, f"Te has desinscrito del curso '{curso.nombre}'")
    return redirect('cursos:lista_cursos')


# ========== VISTAS DE COMPETENCIAS ==========

@login_required
def agregar_competencias_curso(request, curso_id):
    """Agregar o editar competencias de un curso"""
    curso = get_object_or_404(Curso, id=curso_id)
    
    if request.user.tipo_usuario != 'profesor' or curso.profesor != request.user:
        raise PermissionDenied("Solo el profesor del curso puede gestionar competencias")
    
    if request.method == 'POST':
        form = CompetenciasCursoForm(request.POST, curso=curso)
        if form.is_valid():
            competencias_seleccionadas = form.cleaned_data['competencias']
            
            # Eliminar relaciones existentes
            CursoCompetencia.objects.filter(curso=curso).delete()
            
            # Crear nuevas relaciones
            for idx, competencia in enumerate(competencias_seleccionadas):
                CursoCompetencia.objects.create(
                    curso=curso,
                    competencia=competencia,
                    orden=idx + 1,
                    peso=3
                )
            
            messages.success(request, f'Competencias actualizadas para "{curso.nombre}"')
            return redirect('cursos:detalle_curso', curso_id=curso.id)
    else:
        form = CompetenciasCursoForm(curso=curso)
    
    context = {
        'curso': curso,
        'form': form,
        'competencias_actuales': CursoCompetencia.objects.filter(curso=curso).select_related('competencia')
    }
    return render(request, 'cursos/agregar_competencias.html', context)