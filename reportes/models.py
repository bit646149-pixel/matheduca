# reportes/models.py - VERSIÓN COMPLETA CORREGIDA
from django.db import models
from authentication.models import Usuario
from cursos.models import Curso  # ¡IMPORTANTE: Curso ahora viene de cursos.models!
from core.models import Competencia  # Competencia se mantiene igual

class RegistroTiempo(models.Model):
    """Registro de tiempo dedicado por usuarios"""
    
    usuario = models.ForeignKey(
        Usuario, 
        on_delete=models.CASCADE,
        verbose_name='Usuario'
    )
    curso = models.ForeignKey(
        Curso, 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True,
        verbose_name='Curso'
    )
    competencia = models.ForeignKey(
        Competencia, 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True,
        verbose_name='Competencia'
    )
    fecha = models.DateField(
        verbose_name='Fecha'
    )
    tiempo_minutos = models.IntegerField(
        default=0,
        verbose_name='Tiempo en minutos'
    )
    tipo_actividad = models.CharField(
        max_length=50,
        verbose_name='Tipo de actividad'
    )
    
    class Meta:
        unique_together = ['usuario', 'fecha', 'tipo_actividad']
        ordering = ['-fecha', 'usuario']
        verbose_name = 'Registro de tiempo'
        verbose_name_plural = 'Registros de tiempo'
    
    def __str__(self):
        return f"{self.usuario} - {self.fecha}: {self.tiempo_minutos} min ({self.tipo_actividad})"
    
    @property
    def tiempo_horas(self):
        """Convierte minutos a horas con decimales"""
        return self.tiempo_minutos / 60
    
    @property
    def es_largo(self):
        """Determina si fue una sesión larga (más de 30 minutos)"""
        return self.tiempo_minutos > 30

class RachaLogueo(models.Model):
    """Registro de rachas de logueo consecutivo de usuarios"""
    
    usuario = models.ForeignKey(
        Usuario, 
        on_delete=models.CASCADE,
        verbose_name='Usuario'
    )
    fecha_inicio = models.DateField(
        verbose_name='Fecha de inicio'
    )
    fecha_fin = models.DateField(
        null=True, 
        blank=True,
        verbose_name='Fecha de fin'
    )
    dias_consecutivos = models.IntegerField(
        default=1,
        verbose_name='Días consecutivos'
    )
    activa = models.BooleanField(
        default=True,
        verbose_name='Activa'
    )
    
    class Meta:
        ordering = ['-fecha_inicio']
        verbose_name = 'Racha de logueo'
        verbose_name_plural = 'Rachas de logueo'
    
    def __str__(self):
        estado = "activa" if self.activa else "finalizada"
        return f"Racha de {self.usuario}: {self.dias_consecutivos} días ({estado})"
    
    @property
    def duracion(self):
        """Calcula la duración de la racha en días"""
        from django.utils import timezone
        
        if self.activa:
            fin = timezone.now().date()
        elif self.fecha_fin:
            fin = self.fecha_fin
        else:
            fin = timezone.now().date()
        
        return (fin - self.fecha_inicio).days + 1
    
    @property
    def es_larga(self):
        """Determina si es una racha larga (más de 7 días)"""
        return self.dias_consecutivos > 7

class Logro(models.Model):
    """Modelo para logros y reconocimientos"""
    
    TIPO_CHOICES = [
        ('tiempo', 'Tiempo de Uso'),
        ('ejercicios', 'Ejercicios Completados'),
        ('rachas', 'Rachas'),
        ('calificaciones', 'Calificaciones'),
        ('cursos', 'Cursos Completados'),
        ('competencias', 'Competencias Dominadas'),
    ]
    
    nombre = models.CharField(
        max_length=100,
        verbose_name='Nombre del logro'
    )
    descripcion = models.TextField(
        verbose_name='Descripción'
    )
    tipo = models.CharField(
        max_length=20, 
        choices=TIPO_CHOICES,
        verbose_name='Tipo de logro'
    )
    condicion = models.JSONField(
        verbose_name='Condiciones'
    )  # Condiciones para obtener el logro
    icono = models.CharField(
        max_length=50, 
        default='fas fa-trophy',
        verbose_name='Icono'
    )
    puntos = models.IntegerField(
        default=10,
        verbose_name='Puntos'
    )
    nivel_dificultad = models.IntegerField(
        default=1,
        choices=[(1, 'Fácil'), (2, 'Medio'), (3, 'Difícil')],
        verbose_name='Nivel de dificultad'
    )
    
    class Meta:
        ordering = ['nivel_dificultad', 'tipo', 'nombre']
        verbose_name = 'Logro'
        verbose_name_plural = 'Logros'
    
    def __str__(self):
        return f"{self.nombre} ({self.get_tipo_display()})"
    
    @property
    def icono_html(self):
        """Retorna el icono en formato HTML"""
        return f'<i class="{self.icono}"></i>'
    
    @property
    def es_avanzado(self):
        """Determina si es un logro avanzado"""
        return self.nivel_dificultad == 3

class LogroUsuario(models.Model):
    """Relación entre usuarios y logros obtenidos"""
    
    usuario = models.ForeignKey(
        Usuario, 
        on_delete=models.CASCADE,
        related_name='logros_obtenidos',
        verbose_name='Usuario'
    )
    logro = models.ForeignKey(
        Logro, 
        on_delete=models.CASCADE,
        related_name='usuarios_con_logro',
        verbose_name='Logro'
    )
    fecha_obtencion = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de obtención'
    )
    detalles = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Detalles de obtención'
    )
    
    class Meta:
        unique_together = ['usuario', 'logro']
        ordering = ['-fecha_obtencion']
        verbose_name = 'Logro obtenido'
        verbose_name_plural = 'Logros obtenidos'
    
    def __str__(self):
        return f"{self.usuario} - {self.logro}"
    
    @property
    def tiempo_obtencion(self):
        """Tiempo transcurrido desde la obtención"""
        from django.utils import timezone
        from datetime import timedelta
        
        diferencia = timezone.now() - self.fecha_obtencion
        
        if diferencia.days > 0:
            return f"Hace {diferencia.days} días"
        elif diferencia.seconds > 3600:
            horas = diferencia.seconds // 3600
            return f"Hace {horas} horas"
        else:
            minutos = diferencia.seconds // 60
            return f"Hace {minutos} minutos"

# Modelos adicionales para reportes estadísticos
class EstadisticaUsuario(models.Model):
    """Estadísticas acumuladas por usuario"""
    
    usuario = models.OneToOneField(
        Usuario,
        on_delete=models.CASCADE,
        related_name='estadisticas',
        verbose_name='Usuario'
    )
    total_minutos = models.IntegerField(
        default=0,
        verbose_name='Total de minutos'
    )
    total_ejercicios = models.IntegerField(
        default=0,
        verbose_name='Total de ejercicios'
    )
    racha_maxima = models.IntegerField(
        default=0,
        verbose_name='Racha máxima'
    )
    logros_obtenidos = models.IntegerField(
        default=0,
        verbose_name='Logros obtenidos'
    )
    puntos_totales = models.IntegerField(
        default=0,
        verbose_name='Puntos totales'
    )
    fecha_actualizacion = models.DateTimeField(
        auto_now=True,
        verbose_name='Fecha de actualización'
    )
    
    class Meta:
        verbose_name = 'Estadística de usuario'
        verbose_name_plural = 'Estadísticas de usuarios'
    
    def __str__(self):
        return f"Estadísticas de {self.usuario}"
    
    @property
    def total_horas(self):
        """Total de horas acumuladas"""
        return self.total_minutos / 60
    
    @property
    def nivel_experiencia(self):
        """Calcula el nivel de experiencia basado en puntos"""
        if self.puntos_totales < 100:
            return "Novato"
        elif self.puntos_totales < 500:
            return "Aprendiz"
        elif self.puntos_totales < 1000:
            return "Avanzado"
        else:
            return "Experto"

class ResumenDiario(models.Model):
    """Resumen diario de actividad"""
    
    usuario = models.ForeignKey(
        Usuario,
        on_delete=models.CASCADE,
        related_name='resumenes_diarios',
        verbose_name='Usuario'
    )
    fecha = models.DateField(
        verbose_name='Fecha'
    )
    minutos_estudio = models.IntegerField(
        default=0,
        verbose_name='Minutos de estudio'
    )
    ejercicios_completados = models.IntegerField(
        default=0,
        verbose_name='Ejercicios completados'
    )
    logros_obtenidos = models.IntegerField(
        default=0,
        verbose_name='Logros obtenidos'
    )
    cursos_activos = models.IntegerField(
        default=0,
        verbose_name='Cursos activos'
    )
    
    class Meta:
        unique_together = ['usuario', 'fecha']
        ordering = ['-fecha']
        verbose_name = 'Resumen diario'
        verbose_name_plural = 'Resúmenes diarios'
    
    def __str__(self):
        return f"{self.usuario} - {self.fecha}"
    
    @property
    def productividad(self):
        """Calcula un índice de productividad"""
        if self.minutos_estudio == 0:
            return 0
        return (self.ejercicios_completados * 10) / self.minutos_estudio