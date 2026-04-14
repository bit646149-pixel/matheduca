# core/models.py - VERSIÓN CORRECTA (SOLO COMPETENCIAS)
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from django.contrib.auth import get_user_model

Usuario = get_user_model()

# ========== COMPETENCIA ==========
class Competencia(models.Model):
    """Modelo para competencias - Versión simplificada"""
    
    NIVEL_CHOICES = [
        ('primaria', 'Primaria'),
        ('secundaria', 'Secundaria'),
        ('superior', 'Superior'),
    ]
    
    AREA_CHOICES = [
        ('matematicas', 'Matemáticas'),
        ('ciencias', 'Ciencias'),
        ('letras', 'Letras'),
        ('tecnologia', 'Tecnología'),
        ('artes', 'Artes'),
        ('deportes', 'Deportes'),
        ('idiomas', 'Idiomas'),
        ('sociales', 'Ciencias Sociales'),
        ('profesional', 'Formación Profesional'),
        ('otra', 'Otra'),
    ]
    
    NIVEL_DIFICULTAD_CHOICES = [
        (1, 'Nivel 1 - Básico'),
        (2, 'Nivel 2 - Intermedio'),
        (3, 'Nivel 3 - Avanzado'),
        (4, 'Nivel 4 - Experto'),
        (5, 'Nivel 5 - Maestría'),
    ]
    
    # Campos principales
    codigo = models.CharField(
        max_length=20, 
        unique=True,
        verbose_name='Código'
    )
    nombre = models.CharField(
        max_length=200,
        verbose_name='Nombre'
    )
    descripcion = models.TextField(
        verbose_name='Descripción'
    )
    nivel = models.CharField(
        max_length=20, 
        choices=NIVEL_CHOICES,
        verbose_name='Nivel educativo'
    )
    area = models.CharField(
        max_length=50,
        choices=AREA_CHOICES,
        default='matematicas',
        verbose_name='Área de conocimiento'
    )
    nivel_dificultad = models.IntegerField(
        choices=NIVEL_DIFICULTAD_CHOICES,
        default=1,
        verbose_name='Nivel de dificultad'
    )
    
    # Jerarquía
    orden = models.IntegerField(
        default=0,
        verbose_name='Orden'
    )
    padre = models.ForeignKey(
        'self', 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True,
        related_name='subcompetencias',
        verbose_name='Competencia padre'
    )
    
    # Apariencia
    color = models.CharField(
        max_length=7,
        default='#3498db',
        verbose_name='Color identificador'
    )
    icono = models.CharField(
        max_length=50,
        default='fas fa-bullseye',
        verbose_name='Icono'
    )
    
    # Metadatos
    creada_por = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='competencias_creadas',
        verbose_name='Creada por'
    )
    fecha_creacion = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de creación'
    )
    fecha_actualizacion = models.DateTimeField(
        auto_now=True,
        verbose_name='Fecha de actualización'
    )
    activa = models.BooleanField(
        default=True,
        verbose_name='Activa'
    )
    
    class Meta:
        ordering = ['nivel', 'orden', 'codigo']
        verbose_name = 'Competencia'
        verbose_name_plural = 'Competencias'
        indexes = [
            models.Index(fields=['codigo']),
            models.Index(fields=['nivel']),
            models.Index(fields=['area']),
            models.Index(fields=['activa']),
        ]
    
    def __str__(self):
        return f"{self.codigo} - {self.nombre}"
    
    @property
    def es_competencia_raiz(self):
        """Indica si es una competencia raíz (sin padre)"""
        return self.padre is None
    
    @property
    def tiene_subcompetencias(self):
        """Indica si tiene subcompetencias"""
        return self.subcompetencias.exists()
    
    @property
    def nivel_jerarquico(self):
        """Calcula el nivel jerárquico (0 para raíz, 1 para hijos, etc.)"""
        if self.padre is None:
            return 0
        return self.padre.nivel_jerarquico + 1
    
    @property
    def get_color_css(self):
        """Devuelve el color en formato CSS"""
        return f'color: {self.color};'
    
    @property
    def get_background_css(self):
        """Devuelve el color de fondo en formato CSS"""
        return f'background-color: {self.color}20;'
    
    def get_ruta_jerarquica(self):
        """Obtiene la ruta jerárquica completa"""
        ruta = []
        competencia_actual = self
        while competencia_actual:
            ruta.insert(0, competencia_actual)
            competencia_actual = competencia_actual.padre
        return ruta
    
    def get_total_cursos(self):
        """Obtiene el total de cursos que usan esta competencia"""
        try:
            # Asumiendo que hay una relación inversa desde cursos
            return self.cursos_asociados.count()
        except:
            return 0
    
    def get_cursos_relacionados(self):
        """Obtiene todos los cursos que usan esta competencia"""
        try:
            # Asumiendo que hay una relación inversa desde cursos
            return self.cursos_asociados.all()
        except:
            return []
    
    def get_alumnos_con_competencias(self, nivel_minimo=3):
        """Obtiene alumnos que han alcanzado esta competencia"""
        # Este método podría conectarse con un modelo de progreso de competencias
        # Por ahora es un placeholder
        return []
    
    def get_estadisticas(self):
        """Obtiene estadísticas de la competencia"""
        return {
            'es_raiz': self.es_competencia_raiz,
            'tiene_subcompetencias': self.tiene_subcompetencias,
            'nivel_jerarquico': self.nivel_jerarquico,
            'total_subcompetencias': self.subcompetencias.count(),
            'total_cursos': self.get_total_cursos(),
        }

# ========== PROGRESO COMPETENCIA ==========
class ProgresoCompetencia(models.Model):
    """Modelo para rastrear el progreso de un alumno en una competencia"""
    
    NIVEL_DOMINIO_CHOICES = [
        (1, 'Conoce'),
        (2, 'Comprende'),
        (3, 'Aplica'),
        (4, 'Analiza'),
        (5, 'Evalúa'),
        (6, 'Crea'),
    ]
    
    alumno = models.ForeignKey(
        Usuario,
        on_delete=models.CASCADE,
        limit_choices_to={'tipo_usuario': 'alumno'},
        related_name='progreso_competencias',
        verbose_name='Alumno'
    )
    competencia = models.ForeignKey(
        Competencia,
        on_delete=models.CASCADE,
        related_name='progreso_alumnos',
        verbose_name='Competencia'
    )
    
    # Nivel de dominio
    nivel_dominio = models.IntegerField(
        choices=NIVEL_DOMINIO_CHOICES,
        default=1,
        verbose_name='Nivel de dominio'
    )
    
    # Calificación
    calificacion = models.FloatField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(20)],
        verbose_name='Calificación'
    )
    
    # Progreso
    porcentaje_completado = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name='Porcentaje completado'
    )
    
    # Actividades relacionadas
    actividades_completadas = models.IntegerField(
        default=0,
        verbose_name='Actividades completadas'
    )
    total_actividades = models.IntegerField(
        default=0,
        verbose_name='Total de actividades'
    )
    
    # Fechas
    fecha_inicio = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Fecha de inicio'
    )
    fecha_completado = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Fecha de completado'
    )
    fecha_actualizacion = models.DateTimeField(
        auto_now=True,
        verbose_name='Fecha de actualización'
    )
    
    # Meta información
    completado = models.BooleanField(
        default=False,
        verbose_name='Completado'
    )
    certificado_obtenido = models.BooleanField(
        default=False,
        verbose_name='Certificado obtenido'
    )
    observaciones = models.TextField(
        blank=True,
        verbose_name='Observaciones'
    )
    
    class Meta:
        unique_together = ['alumno', 'competencia']
        ordering = ['-fecha_actualizacion']
        verbose_name = 'Progreso de competencia'
        verbose_name_plural = 'Progresos de competencias'
        indexes = [
            models.Index(fields=['alumno', 'competencia']),
            models.Index(fields=['completado']),
            models.Index(fields=['nivel_dominio']),
        ]
    
    def __str__(self):
        return f"{self.alumno} - {self.competencia}"
    
    @property
    def porcentaje_progreso(self):
        """Porcentaje de progreso calculado"""
        if self.total_actividades == 0:
            return 0
        return (self.actividades_completadas / self.total_actividades) * 100
    
    @property
    def necesita_reforzamiento(self):
        """Indica si necesita reforzamiento"""
        return self.nivel_dominio < 3 and self.porcentaje_completado > 50
    
    @property
    def dominio_suficiente(self):
        """Indica si tiene dominio suficiente"""
        return self.nivel_dominio >= 3 and self.porcentaje_completado >= 70
    
    def actualizar_progreso(self, actividades_completadas=0, total_actividades=0):
        """Actualiza el progreso basado en actividades"""
        if total_actividades > 0:
            self.actividades_completadas = actividades_completadas
            self.total_actividades = total_actividades
            self.porcentaje_completado = self.porcentaje_progreso
            
            # Marcar como completado si alcanza 100%
            if self.porcentaje_completado >= 100 and not self.completado:
                self.completado = True
                self.fecha_completado = timezone.now()
            
            self.save()
    
    def actualizar_nivel_dominio(self, nuevo_nivel):
        """Actualiza el nivel de dominio"""
        if 1 <= nuevo_nivel <= 6:
            self.nivel_dominio = nuevo_nivel
            self.save()
    
    def obtener_recomendaciones(self):
        """Obtiene recomendaciones basadas en el progreso"""
        recomendaciones = []
        
        if self.necesita_reforzamiento:
            recomendaciones.append("Necesita reforzamiento en conceptos básicos")
        
        if self.porcentaje_completado < 50:
            recomendaciones.append("Debe completar más actividades")
        
        if self.nivel_dominio >= 4:
            recomendaciones.append("Puede avanzar a competencias más complejas")
        
        return recomendaciones

# ========== EVALUACIÓN COMPETENCIA ==========
class EvaluacionCompetencia(models.Model):
    """Modelo para evaluaciones específicas de competencias"""
    
    TIPO_EVALUACION_CHOICES = [
        ('diagnostica', 'Evaluación Diagnóstica'),
        ('formativa', 'Evaluación Formativa'),
        ('sumativa', 'Evaluación Sumativa'),
        ('autoevaluacion', 'Autoevaluación'),
        ('coevaluacion', 'Coevaluación'),
    ]
    
    competencia = models.ForeignKey(
        Competencia,
        on_delete=models.CASCADE,
        related_name='evaluaciones',
        verbose_name='Competencia'
    )
    
    # Información de la evaluación
    nombre = models.CharField(
        max_length=200,
        verbose_name='Nombre de la evaluación'
    )
    descripcion = models.TextField(
        verbose_name='Descripción'
    )
    tipo_evaluacion = models.CharField(
        max_length=20,
        choices=TIPO_EVALUACION_CHOICES,
        default='formativa',
        verbose_name='Tipo de evaluación'
    )
    
    # Configuración
    puntaje_maximo = models.IntegerField(
        default=20,
        validators=[MinValueValidator(1), MaxValueValidator(100)],
        verbose_name='Puntaje máximo'
    )
    tiempo_limite = models.IntegerField(
        null=True,
        blank=True,
        help_text='Tiempo límite en minutos (opcional)',
        verbose_name='Tiempo límite'
    )
    
    # Control de acceso
    activa = models.BooleanField(
        default=True,
        verbose_name='Activa'
    )
    fecha_disponible_desde = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Disponible desde'
    )
    fecha_disponible_hasta = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Disponible hasta'
    )
    
    # Metadatos
    creada_por = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='evaluaciones_creadas',
        verbose_name='Creada por'
    )
    fecha_creacion = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de creación'
    )
    
    class Meta:
        ordering = ['-fecha_creacion']
        verbose_name = 'Evaluación de competencia'
        verbose_name_plural = 'Evaluaciones de competencias'
    
    def __str__(self):
        return f"{self.nombre} - {self.competencia}"
    
    @property
    def disponible(self):
        """Verifica si la evaluación está disponible"""
        ahora = timezone.now()
        
        if not self.activa:
            return False
        
        if self.fecha_disponible_desde and ahora < self.fecha_disponible_desde:
            return False
        
        if self.fecha_disponible_hasta and ahora > self.fecha_disponible_hasta:
            return False
        
        return True