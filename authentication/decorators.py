# authentication/decorators.py
from django.contrib.auth import REDIRECT_FIELD_NAME
from django.contrib.auth.decorators import user_passes_test
from django.core.exceptions import PermissionDenied
from functools import wraps

def profesor_required(function=None, redirect_field_name=REDIRECT_FIELD_NAME, login_url='login'):
    """
    Decorator para vistas que sólo pueden acceder profesores
    """
    actual_decorator = user_passes_test(
        lambda u: u.is_authenticated and hasattr(u, 'tipo_usuario') and u.tipo_usuario == 'profesor',
        login_url=login_url,
        redirect_field_name=redirect_field_name
    )
    if function:
        return actual_decorator(function)
    return actual_decorator

def alumno_required(function=None, redirect_field_name=REDIRECT_FIELD_NAME, login_url='login'):
    """
    Decorator para vistas que sólo pueden acceder alumnos
    """
    actual_decorator = user_passes_test(
        lambda u: u.is_authenticated and hasattr(u, 'tipo_usuario') and u.tipo_usuario == 'alumno',
        login_url=login_url,
        redirect_field_name=redirect_field_name
    )
    if function:
        return actual_decorator(function)
    return actual_decorator

def institucion_required(function=None, redirect_field_name=REDIRECT_FIELD_NAME, login_url='login'):
    """
    Decorator para vistas que sólo pueden acceder instituciones
    """
    actual_decorator = user_passes_test(
        lambda u: u.is_authenticated and hasattr(u, 'tipo_usuario') and u.tipo_usuario == 'institucion',
        login_url=login_url,
        redirect_field_name=redirect_field_name
    )
    if function:
        return actual_decorator(function)
    return actual_decorator

def login_required_with_redirect(function=None, redirect_field_name=REDIRECT_FIELD_NAME, login_url='login'):
    """
    Decorator para vistas que requieren autenticación (cualquier usuario autenticado)
    Similar a @login_required pero con nuestra lógica personalizada
    """
    actual_decorator = user_passes_test(
        lambda u: u.is_authenticated,
        login_url=login_url,
        redirect_field_name=redirect_field_name
    )
    if function:
        return actual_decorator(function)
    return actual_decorator

# Alias para mantener compatibilidad
any_user_required = login_required_with_redirect