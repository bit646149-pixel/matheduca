# cursos/models.py
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from django.contrib.auth import get_user_model
from core.models import Competencia

Usuario = get_user_model()

class Curso(models.Model):
    """Modelo para cursos"""
    
    AREAS = [
        ('algebra', 'Álgebra'),
        ('geometria', 'Geometría'),
        ('aritmetica', 'Aritmética'),
        ('calculo', 'Cálculo'),
        ('estadistica', 'Estadística'),
        ('probabilidad', 'Probabilidad'),
        ('otros', 'Otros'),
    ]
    
    NIVELES_DIFICULTAD = [
        ('basico', 'Básico'),
        ('intermedio', 'Intermedio'),
        ('avanzado', 'Avanzado'),
    ]
    
    # Información básica
    codigo = models.CharField(
        max_length=20, 
        unique=True,
        verbose_name='Código del curso'
    )
    nombre = models.CharField(
        max_length=200,
        verbose_name='Nombre del curso'
    )
    descripcion = models.TextField(
        verbose_name='Descripción'
    )
    area = models.CharField(
        max_length=50, 
        choices=AREAS,
        verbose_name='Área matemática'
    )
    nivel = models.CharField(
        max_length=100,
        verbose_name='Nivel',
        help_text="Ej: 1er año, Intermedio, etc."
    )
    nivel_dificultad = models.CharField(
        max_length=20,
        choices=NIVELES_DIFICULTAD,
        default='intermedio',
        verbose_name='Nivel de dificultad'
    )
    
    # Información del profesor principal
    profesor = models.ForeignKey(
        Usuario,
        on_delete=models.CASCADE,
        limit_choices_to={'tipo_usuario': 'profesor'},
        related_name='cursos_impartidos',
        verbose_name='Profesor responsable'
    )
    
    # Configuración del curso
    activo = models.BooleanField(
        default=True,
        verbose_name='Curso activo'
    )
    publico = models.BooleanField(
        default=False,
        verbose_name='Curso público',
        help_text='Visible para todos los alumnos'
    )
    max_alumnos = models.PositiveIntegerField(
        default=30,
        verbose_name='Máximo de alumnos',
        help_text='0 para ilimitado'
    )
    duracion_semanas = models.PositiveIntegerField(
        default=12,
        verbose_name='Duración en semanas'
    )
    
    # Configuración de calificaciones
    calificacion_aprobatoria = models.FloatField(
        default=10.0,
        validators=[MinValueValidator(0), MaxValueValidator(20)],
        verbose_name='Calificación aprobatoria'
    )
    peso_tareas = models.FloatField(
        default=40.0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name='Peso de tareas (%)'
    )
    peso_examenes = models.FloatField(
        default=60.0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name='Peso de exámenes (%)'
    )
    
    # Metadatos
    imagen = models.ImageField(
        upload_to='cursos/',
        null=True,
        blank=True,
        verbose_name='Imagen del curso'
    )
    fecha_creacion = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de creación'
    )
    fecha_actualizacion = models.DateTimeField(
        auto_now=True,
        verbose_name='Fecha de actualización'
    )
    fecha_inicio = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de inicio'
    )
    fecha_fin = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de finalización'
    )
    
    class Meta:
        ordering = ['nivel', 'codigo']
        verbose_name = 'Curso'
        verbose_name_plural = 'Cursos'
        indexes = [
            models.Index(fields=['codigo']),
            models.Index(fields=['area']),
            models.Index(fields=['activo']),
        ]
    
    def __str__(self):
        return f"{self.codigo} - {self.nombre}"
    
    @property
    def cupos_disponibles(self):
        """Calcula cupos disponibles"""
        if self.max_alumnos == 0:
            return float('inf')
        
        inscritos = self.inscripciones.filter(estado='activo').count()
        return max(0, self.max_alumnos - inscritos)
    
    @property
    def tiene_cupos(self):
        """Verifica si hay cupos disponibles"""
        return self.cupos_disponibles > 0 or self.max_alumnos == 0
    
    @property
    def duracion_dias(self):
        """Duración del curso en días"""
        return self.duracion_semanas * 7
    
    @property
    def es_largo(self):
        """Indica si es un curso largo"""
        return self.duracion_semanas > 8
    
    @property
    def es_intensivo(self):
        """Indica si es un curso intensivo"""
        return self.duracion_semanas < 4
    
    def get_competencias(self):
        """Obtiene las competencias asociadas al curso"""
        return self.competencias_curso.all().order_by('orden')
    
    def get_alumnos_activos(self):
        """Obtiene los alumnos activos en el curso"""
        return Usuario.objects.filter(
            inscripciones__curso=self,
            inscripciones__estado='activo'
        ).distinct()
    
    def get_estadisticas(self):
        """Obtiene estadísticas del curso"""
        from django.db.models import Avg, Count, Max, Min
        
        inscripciones = self.inscripciones.all()
        
        return {
            'total_alumnos': inscripciones.count(),
            'alumnos_activos': inscripciones.filter(estado='activo').count(),
            'alumnos_completados': inscripciones.filter(estado='completado').count(),
            'alumnos_retirados': inscripciones.filter(estado='retirado').count(),
            'calificacion_promedio': inscripciones.filter(
                calificacion_final__isnull=False
            ).aggregate(promedio=Avg('calificacion_final'))['promedio'] or 0,
            'progreso_promedio': inscripciones.filter(
                estado='activo'
            ).aggregate(promedio=Avg('progreso_general'))['promedio'] or 0,
        }

class CursoCompetencia(models.Model):
    """Modelo intermedio para relacionar cursos con competencias"""
    
    curso = models.ForeignKey(
        Curso,
        on_delete=models.CASCADE,
        related_name='competencias_curso',
        verbose_name='Curso'
    )
    competencia = models.ForeignKey(
        Competencia,
        on_delete=models.CASCADE,
        related_name='cursos_asociados',
        verbose_name='Competencia'
    )
    orden = models.IntegerField(
        default=0,
        verbose_name='Orden de presentación'
    )
    peso = models.IntegerField(
        default=3,
        choices=[(i, str(i)) for i in range(1, 6)],
        verbose_name='Peso/importancia de la competencia (1-5)',
        help_text='1=Muy baja, 5=Muy alta'
    )
    
    # Metadatos adicionales
    objetivo = models.TextField(
        blank=True,
        verbose_name='Objetivo específico',
        help_text='Objetivo de esta competencia en el curso'
    )
    fecha_asignacion = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de asignación'
    )
    
    class Meta:
        ordering = ['orden']
        unique_together = ['curso', 'competencia']
        verbose_name = 'Competencia del curso'
        verbose_name_plural = 'Competencias del curso'
    
    def __str__(self):
        return f"{self.curso.nombre} - {self.competencia.nombre}"

class Inscripcion(models.Model):
    """Modelo para inscripciones de alumnos a cursos"""
    
    ESTADO_CHOICES = [
        ('activo', 'Activo'),
        ('completado', 'Completado'),
        ('retirado', 'Retirado'),
        ('suspendido', 'Suspendido'),
        ('pendiente', 'Pendiente de aprobación'),
    ]
    
    TIPO_INSCRIPCION_CHOICES = [
        ('normal', 'Normal'),
        ('especial', 'Especial'),
        ('reinscripcion', 'Reinscripción'),
    ]
    
    # Información básica
    alumno = models.ForeignKey(
        Usuario,
        on_delete=models.CASCADE,
        limit_choices_to={'tipo_usuario': 'alumno'},
        related_name='inscripciones',
        verbose_name='Alumno'
    )
    curso = models.ForeignKey(
        Curso,
        on_delete=models.CASCADE,
        related_name='inscripciones',
        verbose_name='Curso'
    )
    
    # Estado y calificación
    estado = models.CharField(
        max_length=20,
        choices=ESTADO_CHOICES,
        default='activo',
        verbose_name='Estado de inscripción'
    )
    tipo_inscripcion = models.CharField(
        max_length=20,
        choices=TIPO_INSCRIPCION_CHOICES,
        default='normal',
        verbose_name='Tipo de inscripción'
    )
    calificacion_final = models.FloatField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(20)],
        verbose_name='Calificación final'
    )
    
    # Progreso
    progreso_general = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name='Progreso general (%)'
    )
    asistencia_promedio = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name='Asistencia promedio (%)'
    )
    
    # Fechas importantes
    fecha_inscripcion = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de inscripción'
    )
    fecha_aceptacion = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Fecha de aceptación'
    )
    fecha_completado = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Fecha de completado'
    )
    fecha_retiro = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Fecha de retiro'
    )
    
    # Observaciones
    observaciones = models.TextField(
        blank=True,
        verbose_name='Observaciones',
        help_text='Notas adicionales sobre la inscripción'
    )
    
    # Configuración
    permite_certificado = models.BooleanField(
        default=True,
        verbose_name='Permite certificado',
        help_text='Indica si el alumno puede obtener certificado'
    )
    enviar_notificaciones = models.BooleanField(
        default=True,
        verbose_name='Enviar notificaciones',
        help_text='Recibir notificaciones sobre el curso'
    )
    
    class Meta:
        unique_together = ['alumno', 'curso']
        ordering = ['-fecha_inscripcion']
        verbose_name = 'Inscripción'
        verbose_name_plural = 'Inscripciones'
        indexes = [
            models.Index(fields=['alumno', 'curso']),
            models.Index(fields=['estado']),
            models.Index(fields=['fecha_inscripcion']),
        ]
    
    def __str__(self):
        return f"{self.alumno.get_full_name()} - {self.curso.nombre}"
    
    def save(self, *args, **kwargs):
        # Actualizar fecha de aceptación si es la primera vez que se activa
        if self.estado == 'activo' and not self.fecha_aceptacion:
            self.fecha_aceptacion = timezone.now()
        
        # Actualizar fecha de completado si se completa
        if self.estado == 'completado' and not self.fecha_completado:
            self.fecha_completado = timezone.now()
        
        # Actualizar fecha de retiro si se retira
        if self.estado == 'retirado' and not self.fecha_retiro:
            self.fecha_retiro = timezone.now()
        
        super().save(*args, **kwargs)
    
    @property
    def duracion_inscripcion(self):
        """Duración de la inscripción en días"""
        if self.estado == 'activo':
            fecha_fin = timezone.now()
        elif self.fecha_completado:
            fecha_fin = self.fecha_completado
        elif self.fecha_retiro:
            fecha_fin = self.fecha_retiro
        else:
            fecha_fin = timezone.now()
        
        inicio = self.fecha_aceptacion or self.fecha_inscripcion
        if inicio and fecha_fin:
            return (fecha_fin - inicio).days
        return 0
    
    @property
    def aprobado(self):
        """Indica si el curso fue aprobado"""
        if self.calificacion_final is None:
            return False
        return self.calificacion_final >= self.curso.calificacion_aprobatoria
    
    @property
    def puede_recibir_certificado(self):
        """Verifica si puede recibir certificado"""
        return (
            self.estado == 'completado' and
            self.aprobado and
            self.permite_certificado and
            self.progreso_general >= 80
        )
    
    def calcular_progreso(self):
        """Calcula el progreso general del alumno en el curso"""
        from actividades.models import EntregaTarea, ResultadoExamen
        
        try:
            # Calcular progreso en tareas
            tareas_curso = self.curso.tareas.all()
            tareas_completadas = EntregaTarea.objects.filter(
                alumno=self.alumno,
                tarea__in=tareas_curso
            ).count()
            
            # Calcular progreso en exámenes
            examenes_curso = self.curso.examenes.all()
            examenes_completados = ResultadoExamen.objects.filter(
                alumno=self.alumno,
                examen__in=examenes_curso,
                completado=True
            ).count()
            
            total_actividades = tareas_curso.count() + examenes_curso.count()
            
            if total_actividades > 0:
                progreso = ((tareas_completadas + examenes_completados) / total_actividades) * 100
                self.progreso_general = round(progreso, 2)
                self.save(update_fields=['progreso_general'])
        except:
            # Si hay error en los modelos relacionados, mantener progreso actual
            pass
        
        return self.progreso_general
    
    def calcular_calificacion(self):
        """Calcula la calificación final basada en actividades"""
        from actividades.models import EntregaTarea, ResultadoExamen
        from django.db.models import Avg
        
        try:
            # Calcular promedio de tareas
            tareas_promedio = EntregaTarea.objects.filter(
                alumno=self.alumno,
                tarea__curso=self.curso,
                calificada=True
            ).aggregate(promedio=Avg('calificacion'))['promedio'] or 0
            
            # Calcular promedio de exámenes
            examenes_promedio = ResultadoExamen.objects.filter(
                alumno=self.alumno,
                examen__curso=self.curso,
                completado=True
            ).aggregate(promedio=Avg('calificacion'))['promedio'] or 0
            
            # Calcular calificación ponderada
            calificacion = (
                (tareas_promedio * self.curso.peso_tareas / 100) +
                (examenes_promedio * self.curso.peso_examenes / 100)
            )
            
            self.calificacion_final = round(calificacion, 2)
            self.save(update_fields=['calificacion_final'])
        except:
            # Si hay error, mantener calificación actual
            pass
        
        return self.calificacion_final
    
    def get_estadisticas_detalladas(self):
        """Obtiene estadísticas detalladas de la inscripción"""
        from actividades.models import EntregaTarea, ResultadoExamen
        from django.db.models import Avg
        
        estadisticas = {
            'tareas': {
                'total': 0,
                'entregadas': 0,
                'calificacion_promedio': 0,
            },
            'examenes': {
                'total': 0,
                'realizados': 0,
                'calificacion_promedio': 0,
            },
        }
        
        try:
            # Estadísticas de tareas
            estadisticas['tareas']['total'] = self.curso.tareas.count()
            estadisticas['tareas']['entregadas'] = EntregaTarea.objects.filter(
                alumno=self.alumno,
                tarea__curso=self.curso
            ).count()
            estadisticas['tareas']['calificacion_promedio'] = EntregaTarea.objects.filter(
                alumno=self.alumno,
                tarea__curso=self.curso,
                calificada=True
            ).aggregate(promedio=Avg('calificacion'))['promedio'] or 0
            
            # Estadísticas de exámenes
            estadisticas['examenes']['total'] = self.curso.examenes.count()
            estadisticas['examenes']['realizados'] = ResultadoExamen.objects.filter(
                alumno=self.alumno,
                examen__curso=self.curso,
                completado=True
            ).count()
            estadisticas['examenes']['calificacion_promedio'] = ResultadoExamen.objects.filter(
                alumno=self.alumno,
                examen__curso=self.curso,
                completado=True
            ).aggregate(promedio=Avg('calificacion'))['promedio'] or 0
        except:
            pass
        
        return estadisticas

class AsignacionProfesor(models.Model):
    """Modelo para asignar múltiples profesores a un curso"""
    
    TIPO_ASIGNACION_CHOICES = [
        ('responsable', 'Profesor Responsable'),
        ('auxiliar', 'Profesor Auxiliar'),
        ('invitado', 'Profesor Invitado'),
        ('tutor', 'Tutor'),
    ]
    
    profesor = models.ForeignKey(
        Usuario,
        on_delete=models.CASCADE,
        limit_choices_to={'tipo_usuario': 'profesor'},
        related_name='asignaciones',
        verbose_name='Profesor'
    )
    curso = models.ForeignKey(
        Curso,
        on_delete=models.CASCADE,
        related_name='asignaciones',
        verbose_name='Curso'
    )
    
    # Configuración de la asignación
    tipo_asignacion = models.CharField(
        max_length=20,
        choices=TIPO_ASIGNACION_CHOICES,
        default='responsable',
        verbose_name='Tipo de asignación'
    )
    fecha_asignacion = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de asignación'
    )
    fecha_inicio = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de inicio de funciones'
    )
    fecha_fin = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de fin de funciones'
    )
    
    # Permisos específicos
    puede_editar = models.BooleanField(
        default=False,
        verbose_name='Puede editar curso',
        help_text='Puede modificar información del curso'
    )
    puede_calificar = models.BooleanField(
        default=True,
        verbose_name='Puede calificar',
        help_text='Puede calificar actividades de alumnos'
    )
    puede_gestionar_alumnos = models.BooleanField(
        default=False,
        verbose_name='Puede gestionar alumnos',
        help_text='Puede inscribir/retirar alumnos'
    )
    puede_crear_actividades = models.BooleanField(
        default=True,
        verbose_name='Puede crear actividades',
        help_text='Puede crear tareas, exámenes y materiales'
    )
    
    # Observaciones
    observaciones = models.TextField(
        blank=True,
        verbose_name='Observaciones',
        help_text='Detalles adicionales sobre la asignación'
    )
    activa = models.BooleanField(
        default=True,
        verbose_name='Asignación activa'
    )
    
    class Meta:
        unique_together = ['profesor', 'curso']
        ordering = ['-fecha_asignacion']
        verbose_name = 'Asignación de profesor'
        verbose_name_plural = 'Asignaciones de profesores'
        indexes = [
            models.Index(fields=['profesor', 'curso']),
            models.Index(fields=['tipo_asignacion']),
            models.Index(fields=['activa']),
        ]
    
    def __str__(self):
        return f"{self.profesor.get_full_name()} - {self.curso.nombre}"
    
    @property
    def es_responsable(self):
        return self.tipo_asignacion == 'responsable'
    
    @property
    def asignacion_activa(self):
        """Verifica si la asignación está activa según fechas"""
        if not self.activa:
            return False
        
        hoy = timezone.now().date()
        
        if self.fecha_inicio and hoy < self.fecha_inicio:
            return False
        
        if self.fecha_fin and hoy > self.fecha_fin:
            return False
        
        return True