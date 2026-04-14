# -*- coding: utf-8 -*-
from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate, logout, get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import RegistroForm

User = get_user_model()  # Obtiene el modelo de usuario personalizado

def registro(request):
    """Vista para registro de usuarios - SOLO PROFESORES pueden registrar estudiantes"""
    # Verificar si el usuario está autenticado y es profesor
    if request.user.is_authenticated and request.user.tipo_usuario != 'profesor':
        messages.error(request, 'Solo los profesores pueden registrar estudiantes.')
        return redirect('core:dashboard_principal')
    
    if request.method == 'POST':
        form = RegistroForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            # Forzar que los nuevos usuarios sean alumnos
            user.tipo_usuario = 'alumno'
            user.save()
            
            messages.success(request, f'✅ Estudiante {user.get_full_name() or user.username} registrado exitosamente.')
            return redirect('authentication:lista_estudiantes')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field}: {error}")
    else:
        form = RegistroForm()
    
    return render(request, 'authentication/registro.html', {
        'form': form,
        'titulo': 'Registrar Nuevo Estudiante'
    })


def login_view(request):
    """Vista para inicio de sesión"""
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()
        
        if username and password:
            user = authenticate(request, username=username, password=password)
            if user is not None:
                login(request, user)
                if user.get_full_name():
                    messages.success(request, f'¡Bienvenido/a de nuevo {user.get_full_name()}!')
                else:
                    messages.success(request, f'¡Bienvenido/a de nuevo {user.username}!')
                
                # Obtener la URL next si existe
                next_url = request.GET.get('next', '')
                if next_url:
                    return redirect(next_url)
                
                # Todos los usuarios van al mismo dashboard
                return redirect('core:dashboard_principal')
            else:
                messages.error(request, 'Usuario o contraseña incorrectos. Por favor, inténtalo de nuevo.')
        else:
            messages.error(request, 'Por favor ingresa usuario y contraseña.')
    
    return render(request, 'authentication/login.html')


def logout_view(request):
    """Vista para cerrar sesión"""
    logout(request)
    messages.info(request, 'Has cerrado sesión exitosamente.')
    return redirect('authentication:login')


@login_required
def perfil(request):
    """Vista para editar perfil del usuario actual"""
    if request.method == 'POST':
        try:
            # Validaciones básicas
            first_name = request.POST.get('first_name', '').strip()
            last_name = request.POST.get('last_name', '').strip()
            email = request.POST.get('email', '').strip()
            telefono = request.POST.get('telefono', '').strip()
            institucion = request.POST.get('institucion', '').strip()
            
            # Validar email
            if email and '@' not in email:
                messages.error(request, 'Por favor ingresa un email válido.')
                return redirect('authentication:perfil')
            
            # Actualizar perfil del usuario
            if first_name:
                request.user.first_name = first_name
            if last_name:
                request.user.last_name = last_name
            if email:
                request.user.email = email
            if telefono:
                request.user.telefono = telefono
            if institucion:
                request.user.institucion = institucion
            
            request.user.save()
            messages.success(request, '✅ Perfil actualizado correctamente.')
            
        except Exception as e:
            messages.error(request, f'Error al actualizar perfil: {str(e)}')
        
        return redirect('authentication:perfil')
    
    context = {
        'user': request.user,
        'titulo': 'Mi Perfil',
    }
    return render(request, 'authentication/perfil.html', context)


@login_required
def lista_estudiantes(request):
    """Vista para que los profesores vean la lista de estudiantes registrados"""
    if request.user.tipo_usuario != 'profesor':
        messages.error(request, 'Solo los profesores pueden ver la lista de estudiantes.')
        return redirect('core:dashboard_principal')
    
    # Obtener todos los estudiantes (usuarios con tipo 'alumno')
    estudiantes = User.objects.filter(tipo_usuario='alumno').order_by('-date_joined')
    
    # Filtros opcionales
    buscar = request.GET.get('buscar', '')
    if buscar:
        estudiantes = estudiantes.filter(
            Q(username__icontains=buscar) |
            Q(first_name__icontains=buscar) |
            Q(last_name__icontains=buscar) |
            Q(email__icontains=buscar)
        )
    
    # Paginación
    from django.core.paginator import Paginator
    paginator = Paginator(estudiantes, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'titulo': 'Lista de Estudiantes',
        'estudiantes': page_obj,
        'buscar': buscar,
    }
    return render(request, 'authentication/lista_estudiantes.html', context)


@login_required
def detalle_estudiante(request, pk):
    """Vista para ver detalles de un estudiante (solo profesores)"""
    if request.user.tipo_usuario != 'profesor':
        messages.error(request, 'Solo los profesores pueden ver detalles de estudiantes.')
        return redirect('core:dashboard_principal')
    
    estudiante = get_object_or_404(User, pk=pk, tipo_usuario='alumno')
    
    # Obtener estadísticas del estudiante
    from cursos.models import Inscripcion
    from actividades.models import EntregaTarea, ResultadoExamen, RespuestaAlumno
    
    cursos_inscritos = Inscripcion.objects.filter(alumno=estudiante, estado='activo')
    tareas_entregadas = EntregaTarea.objects.filter(alumno=estudiante)
    examenes_realizados = ResultadoExamen.objects.filter(alumno=estudiante, completado=True)
    ejercicios_resueltos = RespuestaAlumno.objects.filter(alumno=estudiante)
    
    # Promedio de calificaciones
    promedio_tareas = tareas_entregadas.filter(calificada=True).aggregate(Avg('calificacion'))['calificacion__avg'] or 0
    promedio_examenes = examenes_realizados.aggregate(Avg('calificacion'))['calificacion__avg'] or 0
    
    context = {
        'titulo': f'Estudiante: {estudiante.get_full_name() or estudiante.username}',
        'estudiante': estudiante,
        'cursos_inscritos': cursos_inscritos,
        'total_cursos': cursos_inscritos.count(),
        'tareas_entregadas': tareas_entregadas.count(),
        'examenes_realizados': examenes_realizados.count(),
        'ejercicios_resueltos': ejercicios_resueltos.count(),
        'promedio_tareas': round(promedio_tareas, 1),
        'promedio_examenes': round(promedio_examenes, 1),
    }
    return render(request, 'authentication/detalle_estudiante.html', context)


@login_required
def editar_estudiante(request, pk):
    """Vista para editar información de un estudiante (solo profesores)"""
    if request.user.tipo_usuario != 'profesor':
        messages.error(request, 'Solo los profesores pueden editar estudiantes.')
        return redirect('core:dashboard_principal')
    
    estudiante = get_object_or_404(User, pk=pk, tipo_usuario='alumno')
    
    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip()
        telefono = request.POST.get('telefono', '').strip()
        institucion = request.POST.get('institucion', '').strip()
        is_active = request.POST.get('is_active') == 'on'
        
        estudiante.first_name = first_name
        estudiante.last_name = last_name
        estudiante.email = email
        estudiante.telefono = telefono
        estudiante.institucion = institucion
        estudiante.is_active = is_active
        estudiante.save()
        
        messages.success(request, f'✅ Estudiante {estudiante.get_full_name() or estudiante.username} actualizado correctamente.')
        return redirect('authentication:detalle_estudiante', pk=estudiante.pk)
    
    context = {
        'titulo': f'Editar: {estudiante.get_full_name() or estudiante.username}',
        'estudiante': estudiante,
    }
    return render(request, 'authentication/editar_estudiante.html', context)


# Importaciones adicionales para las nuevas vistas
from django.shortcuts import get_object_or_404
from django.db.models import Q, Avg