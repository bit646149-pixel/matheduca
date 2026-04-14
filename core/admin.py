# core/admin.py - VERSIÓN CORRECTA (SOLO COMPETENCIAS)
from django.contrib import admin
from .models import Competencia, ProgresoCompetencia, EvaluacionCompetencia

@admin.register(Competencia)
class CompetenciaAdmin(admin.ModelAdmin):
    """Admin para Competencias"""
    
    list_display = ('codigo', 'nombre', 'nivel', 'area', 'nivel_dificultad', 'activa', 'creada_por', 'fecha_creacion')
    list_filter = ('nivel', 'area', 'nivel_dificultad', 'activa')
    search_fields = ('codigo', 'nombre', 'descripcion')
    list_editable = ('activa', 'nivel_dificultad')
    ordering = ('nivel', 'orden', 'codigo')
    
    fieldsets = (
        ('Información básica', {
            'fields': ('codigo', 'nombre', 'descripcion', 'nivel', 'area', 'nivel_dificultad')
        }),
        ('Jerarquía', {
            'fields': ('orden', 'padre'),
            'classes': ('collapse',)
        }),
        ('Apariencia', {
            'fields': ('color', 'icono'),
            'classes': ('collapse',)
        }),
        ('Metadatos', {
            'fields': ('creada_por', 'activa'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ('fecha_creacion', 'fecha_actualizacion')
    
    def get_queryset(self, request):
        """Optimizar consultas"""
        return super().get_queryset(request).select_related('padre', 'creada_por')
    
    def get_subcompetencias(self, obj):
        """Método personalizado para mostrar subcompetencias"""
        return obj.subcompetencias.count()
    get_subcompetencias.short_description = 'Subcompetencias'
    
    def get_cursos_count(self, obj):
        """Número de cursos que usan esta competencia"""
        try:
            return obj.cursos_asociados.count()
        except:
            return 0
    get_cursos_count.short_description = 'Cursos'

@admin.register(ProgresoCompetencia)
class ProgresoCompetenciaAdmin(admin.ModelAdmin):
    """Admin para Progreso de Competencias"""
    
    list_display = ('alumno', 'competencia', 'nivel_dominio', 'porcentaje_completado', 'calificacion', 'completado', 'fecha_actualizacion')
    list_filter = ('completado', 'nivel_dominio', 'certificado_obtenido')
    search_fields = ('alumno__username', 'alumno__email', 'competencia__codigo', 'competencia__nombre')
    list_editable = ('nivel_dominio', 'porcentaje_completado', 'completado')
    ordering = ('-fecha_actualizacion',)
    
    fieldsets = (
        ('Relación', {
            'fields': ('alumno', 'competencia')
        }),
        ('Progreso', {
            'fields': ('nivel_dominio', 'porcentaje_completado', 'calificacion')
        }),
        ('Actividades', {
            'fields': ('actividades_completadas', 'total_actividades'),
            'classes': ('collapse',)
        }),
        ('Fechas', {
            'fields': ('fecha_inicio', 'fecha_completado'),
            'classes': ('collapse',)
        }),
        ('Estado', {
            'fields': ('completado', 'certificado_obtenido', 'observaciones')
        }),
    )
    
    readonly_fields = ('fecha_actualizacion',)
    
    def get_queryset(self, request):
        """Optimizar consultas"""
        return super().get_queryset(request).select_related('alumno', 'competencia')
    
    def porcentaje_progreso_display(self, obj):
        """Mostrar porcentaje de progreso formateado"""
        return f"{obj.porcentaje_progreso:.1f}%"
    porcentaje_progreso_display.short_description = 'Progreso real'
    
    def necesita_reforzamiento_display(self, obj):
        """Indicar si necesita reforzamiento"""
        return "Sí" if obj.necesita_reforzamiento else "No"
    necesita_reforzamiento_display.short_description = '¿Reforzamiento?'

@admin.register(EvaluacionCompetencia)
class EvaluacionCompetenciaAdmin(admin.ModelAdmin):
    """Admin para Evaluaciones de Competencias"""
    
    list_display = ('nombre', 'competencia', 'tipo_evaluacion', 'puntaje_maximo', 'activa', 'disponible', 'creada_por', 'fecha_creacion')
    list_filter = ('tipo_evaluacion', 'activa')
    search_fields = ('nombre', 'descripcion', 'competencia__codigo', 'competencia__nombre')
    list_editable = ('activa', 'puntaje_maximo')
    ordering = ('-fecha_creacion',)
    
    fieldsets = (
        ('Información básica', {
            'fields': ('nombre', 'descripcion', 'competencia', 'tipo_evaluacion')
        }),
        ('Configuración', {
            'fields': ('puntaje_maximo', 'tiempo_limite')
        }),
        ('Control de acceso', {
            'fields': ('activa', 'fecha_disponible_desde', 'fecha_disponible_hasta')
        }),
        ('Metadatos', {
            'fields': ('creada_por',),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ('fecha_creacion',)
    
    def get_queryset(self, request):
        """Optimizar consultas"""
        return super().get_queryset(request).select_related('competencia', 'creada_por')
    
    def disponible(self, obj):
        """Mostrar si está disponible"""
        return obj.disponible
    disponible.boolean = True
    disponible.short_description = 'Disponible'

# Inline para mostrar subcompetencias
class CompetenciaInline(admin.TabularInline):
    """Inline para mostrar subcompetencias"""
    model = Competencia
    fk_name = 'padre'  # Campo que relaciona con el padre
    extra = 1
    verbose_name = 'Subcompetencia'
    verbose_name_plural = 'Subcompetencias'
    fields = ('codigo', 'nombre', 'nivel', 'orden', 'activa')
    show_change_link = True

# Versión alternativa de CompetenciaAdmin con inlines
class CompetenciaAdminConInlines(admin.ModelAdmin):
    """Admin para Competencias con subcompetencias como inlines"""
    
    list_display = ('codigo', 'nombre', 'nivel', 'area', 'nivel_dificultad', 'activa')
    list_filter = ('nivel', 'area', 'activa')
    search_fields = ('codigo', 'nombre', 'descripcion')
    
    fieldsets = (
        ('Información básica', {
            'fields': ('codigo', 'nombre', 'descripcion', 'nivel', 'area', 'nivel_dificultad')
        }),
        ('Configuración', {
            'fields': ('orden', 'color', 'icono', 'activa')
        }),
        ('Jerarquía', {
            'fields': ('padre', 'creada_por'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ('fecha_creacion', 'fecha_actualizacion')
    
    # Agregar inlines para subcompetencias
    inlines = [CompetenciaInline]
    
    def get_queryset(self, request):
        """Mostrar solo competencias raíz por defecto"""
        qs = super().get_queryset(request)
        if 'padre__isnull' not in request.GET:
            return qs.filter(padre__isnull=True)
        return qs

# Opción: Registrar la versión con inlines en lugar de la básica
# admin.site.unregister(Competencia)
# admin.site.register(Competencia, CompetenciaAdminConInlines)

# Acciones personalizadas para el admin
def activar_competencias(modeladmin, request, queryset):
    """Activar competencias seleccionadas"""
    queryset.update(activa=True)
    modeladmin.message_user(request, f"{queryset.count()} competencias activadas")
activar_competencias.short_description = "Activar competencias seleccionadas"

def desactivar_competencias(modeladmin, request, queryset):
    """Desactivar competencias seleccionadas"""
    queryset.update(activa=False)
    modeladmin.message_user(request, f"{queryset.count()} competencias desactivadas")
desactivar_competencias.short_description = "Desactivar competencias seleccionadas"

def marcar_como_basicas(modeladmin, request, queryset):
    """Marcar competencias como nivel básico"""
    queryset.update(nivel_dificultad=1)
    modeladmin.message_user(request, f"{queryset.count()} competencias marcadas como básicas")
marcar_como_basicas.short_description = "Marcar como nivel básico"

def marcar_como_avanzadas(modeladmin, request, queryset):
    """Marcar competencias como nivel avanzado"""
    queryset.update(nivel_dificultad=3)
    modeladmin.message_user(request, f"{queryset.count()} competencias marcadas como avanzadas")
marcar_como_avanzadas.short_description = "Marcar como nivel avanzado"

# Agregar acciones al admin de Competencia
CompetenciaAdmin.actions = [activar_competencias, desactivar_competencias, 
                            marcar_como_basicas, marcar_como_avanzadas]

# Agregar acciones al admin de ProgresoCompetencia
def marcar_como_completados(modeladmin, request, queryset):
    """Marcar progresos como completados"""
    queryset.update(completado=True, fecha_completado=timezone.now())
    modeladmin.message_user(request, f"{queryset.count()} progresos marcados como completados")
marcar_como_completados.short_description = "Marcar como completados"

ProgresoCompetenciaAdmin.actions = [marcar_como_completados]