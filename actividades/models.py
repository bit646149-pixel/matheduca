from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from authentication.models import Usuario
from cursos.models import Curso  # CAMBIADO: de core.models a cursos.models
from core.models import Competencia  # Esta se mantiene igual
import json

class MaterialDidactico(models.Model):
    TIPO_CHOICES = [
        ('teoria', 'Teoría'),
        ('ejemplo', 'Ejemplo'),
        ('video', 'Video'),
        ('simulacion', 'Simulación'),
        ('enlace', 'Enlace externo'),
        ('guia_estudio', 'Guía de Estudio'),
        ('presentacion', 'Presentación'),
        ('articulo', 'Artículo'),
        ('infografia', 'Infografía'),
    ]
    
    titulo = models.CharField(max_length=200)
    contenido = models.TextField()
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES)
    curso = models.ForeignKey(Curso, on_delete=models.CASCADE)
    competencia = models.ForeignKey(Competencia, on_delete=models.CASCADE, null=True, blank=True)
    autor = models.ForeignKey(Usuario, on_delete=models.CASCADE, limit_choices_to={'tipo_usuario': 'profesor'})
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    nivel_dificultad = models.IntegerField(
        default=1,
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    activo = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['-fecha_creacion']
        verbose_name = 'Material Didáctico'
        verbose_name_plural = 'Materiales Didácticos'
    
    def __str__(self):
        return self.titulo

class Ejercicio(models.Model):
    TIPO_CHOICES = [
        ('opcion_multiple', 'Opción Múltiple'),
        ('verdadero_falso', 'Verdadero/Falso'),
        ('desarrollo', 'Desarrollo'),
        ('numerico', 'Numérico'),
        ('texto_libre', 'Texto Libre'),
    ]
    
    enunciado = models.TextField()
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES)
    curso = models.ForeignKey(Curso, on_delete=models.CASCADE)
    competencia = models.ForeignKey(Competencia, on_delete=models.CASCADE, null=True, blank=True)
    opciones = models.JSONField(null=True, blank=True)  # Para opciones múltiples
    respuesta_correcta = models.TextField()
    explicacion = models.TextField(blank=True)
    nivel_dificultad = models.IntegerField(
        default=1,
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    puntos = models.IntegerField(default=1)
    autor = models.ForeignKey(Usuario, on_delete=models.CASCADE, limit_choices_to={'tipo_usuario': 'profesor'})
    generado_ia = models.BooleanField(default=False)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    activo = models.BooleanField(default=True)
    
    def set_opciones(self, opciones_list):
        self.opciones = json.dumps(opciones_list)
    
    def get_opciones(self):
        if self.opciones:
            return json.loads(self.opciones)
        return []
    
    class Meta:
        ordering = ['nivel_dificultad', '-fecha_creacion']
    
    def __str__(self):
        return f"Ejercicio: {self.enunciado[:50]}..."

class Tarea(models.Model):
    titulo = models.CharField(max_length=200)
    descripcion = models.TextField()
    curso = models.ForeignKey(Curso, on_delete=models.CASCADE)
    ejercicios = models.ManyToManyField(Ejercicio, through='TareaEjercicio')
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_limite = models.DateTimeField()
    puntos_totales = models.IntegerField(default=10)
    activa = models.BooleanField(default=True)
    creada_por = models.ForeignKey(
        Usuario, 
        on_delete=models.CASCADE, 
        limit_choices_to={'tipo_usuario': 'profesor'},
        related_name='tareas_creadas',
        null=True,  # AÑADIDO
        blank=True  # AÑADIDO
    )
    
    class Meta:
        ordering = ['-fecha_creacion']
    
    def __str__(self):
        return self.titulo
    
    def get_ejercicios_count(self):
        return self.ejercicios.count()
    
    def get_puntos_disponibles(self):
        return self.ejercicios.aggregate(total=models.Sum('puntos'))['total'] or 0

class TareaEjercicio(models.Model):
    tarea = models.ForeignKey(Tarea, on_delete=models.CASCADE)
    ejercicio = models.ForeignKey(Ejercicio, on_delete=models.CASCADE)
    orden = models.IntegerField(default=0)
    puntos = models.IntegerField(default=1)
    
    class Meta:
        ordering = ['orden']
        unique_together = ['tarea', 'ejercicio']

class Examen(models.Model):
    titulo = models.CharField(max_length=200)
    descripcion = models.TextField()
    curso = models.ForeignKey(Curso, on_delete=models.CASCADE)
    ejercicios = models.ManyToManyField(Ejercicio, through='ExamenEjercicio')
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_inicio = models.DateTimeField()
    fecha_fin = models.DateTimeField()
    duracion_minutos = models.IntegerField(default=60)
    intentos_permitidos = models.IntegerField(default=1)
    mostrar_resultados = models.BooleanField(default=False)
    creado_por = models.ForeignKey(
        Usuario,
        on_delete=models.CASCADE,
        limit_choices_to={'tipo_usuario': 'profesor'},
        related_name='examenes_creados',
        null=True,  # AÑADIDO
        blank=True  # AÑADIDO
    )
    
    class Meta:
        ordering = ['-fecha_creacion']
        verbose_name_plural = 'Exámenes'
    
    def __str__(self):
        return self.titulo
    
    def esta_activo(self):
        from django.utils import timezone
        ahora = timezone.now()
        return self.fecha_inicio <= ahora <= self.fecha_fin
    
    def get_ejercicios_count(self):
        return self.ejercicios.count()
    
    def get_puntos_totales(self):
        return self.ejercicios.aggregate(total=models.Sum('puntos'))['total'] or 0

class ExamenEjercicio(models.Model):
    examen = models.ForeignKey(Examen, on_delete=models.CASCADE)
    ejercicio = models.ForeignKey(Ejercicio, on_delete=models.CASCADE)
    orden = models.IntegerField(default=0)
    puntos = models.IntegerField(default=1)
    
    class Meta:
        ordering = ['orden']
        unique_together = ['examen', 'ejercicio']

class RespuestaAlumno(models.Model):
    alumno = models.ForeignKey(Usuario, on_delete=models.CASCADE, limit_choices_to={'tipo_usuario': 'alumno'})
    ejercicio = models.ForeignKey(Ejercicio, on_delete=models.CASCADE)
    respuesta = models.TextField()
    es_correcta = models.BooleanField(default=False)
    puntos_obtenidos = models.FloatField(default=0)
    fecha_respuesta = models.DateTimeField(auto_now_add=True)
    feedback_ia = models.TextField(blank=True, null=True)
    
    class Meta:
        ordering = ['-fecha_respuesta']
    
    def __str__(self):
        return f"Respuesta de {self.alumno.username}"

class EntregaTarea(models.Model):
    alumno = models.ForeignKey(Usuario, on_delete=models.CASCADE, limit_choices_to={'tipo_usuario': 'alumno'})
    tarea = models.ForeignKey(Tarea, on_delete=models.CASCADE)
    fecha_entrega = models.DateTimeField(auto_now_add=True)
    fecha_limite_entrega = models.DateTimeField()
    respuestas = models.ManyToManyField(RespuestaAlumno)
    calificacion = models.FloatField(null=True, blank=True, validators=[MinValueValidator(0), MaxValueValidator(20)])
    retroalimentacion = models.TextField(blank=True)
    entregado = models.BooleanField(default=True)
    calificada = models.BooleanField(default=False)
    
    class Meta:
        unique_together = ['alumno', 'tarea']
        ordering = ['-fecha_entrega']
    
    def __str__(self):
        return f"Entrega: {self.alumno.username} - {self.tarea.titulo}"
    
    def calcular_puntaje(self):
        """Calcula el puntaje total basado en las respuestas"""
        total = 0
        for respuesta in self.respuestas.all():
            total += respuesta.puntos_obtenidos
        return total

class ResultadoExamen(models.Model):
    alumno = models.ForeignKey(Usuario, on_delete=models.CASCADE, limit_choices_to={'tipo_usuario': 'alumno'})
    examen = models.ForeignKey(Examen, on_delete=models.CASCADE)
    fecha_inicio = models.DateTimeField(auto_now_add=True)
    fecha_fin = models.DateTimeField(null=True, blank=True)
    respuestas = models.ManyToManyField(RespuestaAlumno)
    calificacion = models.FloatField(null=True, blank=True, validators=[MinValueValidator(0), MaxValueValidator(20)])
    completado = models.BooleanField(default=False)
    intento = models.IntegerField(default=1)
    tiempo_utilizado = models.IntegerField(default=0, help_text="Tiempo utilizado en segundos")
    
    class Meta:
        unique_together = ['alumno', 'examen', 'intento']
        ordering = ['-fecha_inicio']
    
    def __str__(self):
        return f"Resultado: {self.alumno.username} - {self.examen.titulo} (Intento {self.intento})"
    
    def calcular_calificacion(self):
        """Calcula la calificación basada en las respuestas"""
        total_puntos = 0
        max_puntos = 0
        
        for respuesta in self.respuestas.all():
            total_puntos += respuesta.puntos_obtenidos
            max_puntos += respuesta.ejercicio.puntos
        
        if max_puntos > 0:
            return (total_puntos / max_puntos) * 20
        return 0