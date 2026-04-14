from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils.translation import gettext_lazy as _

class UsuarioManager(BaseUserManager):
    """Manager personalizado para el modelo Usuario"""
    
    def create_user(self, username, email=None, password=None, **extra_fields):
        if not username:
            raise ValueError('El nombre de usuario es obligatorio')
        
        email = self.normalize_email(email)
        user = self.model(username=username, email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    
    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('tipo_usuario', 'profesor')
        
        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser debe tener is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser debe tener is_superuser=True.')
        
        return self.create_user(username, email, password, **extra_fields)


class Usuario(AbstractUser):
    TIPO_USUARIO_CHOICES = [
        ('alumno', 'Alumno'),
        ('profesor', 'Profesor'),
        ('institucion', 'Institución'),
    ]
    
    tipo_usuario = models.CharField(
        max_length=20, 
        choices=TIPO_USUARIO_CHOICES,
        default='alumno'
    )
    fecha_nacimiento = models.DateField(null=True, blank=True)
    telefono = models.CharField(max_length=15, blank=True)
    institucion = models.CharField(max_length=200, blank=True)
    codigo_estudiante = models.CharField(max_length=50, blank=True, unique=True, null=True)
    es_activo = models.BooleanField(default=True)
    fecha_registro = models.DateTimeField(auto_now_add=True)
    
    # Usar nuestro manager personalizado
    objects = UsuarioManager()
    
    # Campos requeridos para AbstractUser
    email = models.EmailField(_('email address'), unique=True, blank=False)
    
    class Meta:
        db_table = 'usuarios'
        verbose_name = 'Usuario'
        verbose_name_plural = 'Usuarios'
    
    def __str__(self):
        if self.get_full_name():
            return f"{self.get_full_name()} ({self.get_tipo_usuario_display()})"
        return f"{self.username} ({self.get_tipo_usuario_display()})"
    
    def get_tipo_usuario_display(self):
        """Obtener el nombre legible del tipo de usuario"""
        return dict(self.TIPO_USUARIO_CHOICES).get(self.tipo_usuario, self.tipo_usuario)
    
    @property
    def nombre_completo(self):
        """Propiedad para obtener nombre completo"""
        if self.get_full_name():
            return self.get_full_name()
        return self.username