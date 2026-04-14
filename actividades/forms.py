# actividades/forms.py - VERSIÓN CORREGIDA
from django import forms
from django.utils import timezone
from django.core.exceptions import ValidationError
from .models import Ejercicio, Tarea, Examen, MaterialDidactico
from cursos.models import Curso  # ¡IMPORTANTE: Curso ahora viene de cursos.models!
from core.models import Competencia  # Competencia se mantiene igual
from authentication.models import Usuario

class EjercicioForm(forms.ModelForm):
    """Formulario para crear/editar ejercicios"""
    
    class Meta:
        model = Ejercicio
        fields = ['enunciado', 'tipo', 'curso', 'competencia', 'opciones', 
                 'respuesta_correcta', 'explicacion', 'nivel_dificultad', 'puntos']
        
        widgets = {
            'enunciado': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Describe el ejercicio...'
            }),
            'tipo': forms.Select(attrs={'class': 'form-control'}),
            'curso': forms.Select(attrs={'class': 'form-control'}),
            'competencia': forms.Select(attrs={'class': 'form-control'}),
            'respuesta_correcta': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Respuesta correcta...'
            }),
            'explicacion': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Explicación de la solución...'
            }),
            'nivel_dificultad': forms.Select(attrs={'class': 'form-control'}),
            'puntos': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 1,
                'max': 10
            }),
        }
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        if self.user and self.user.tipo_usuario == 'profesor':
            # Filtrar cursos del profesor
            self.fields['curso'].queryset = Curso.objects.filter(profesor=self.user)
            
            # Filtrar competencias relacionadas con los cursos del profesor
            cursos_profesor = Curso.objects.filter(profesor=self.user)
            competencias_ids = cursos_profesor.values_list('competencias__id', flat=True).distinct()
            self.fields['competencia'].queryset = Competencia.objects.filter(id__in=competencias_ids)

class EjercicioGenerarForm(forms.Form):
    """Formulario para generar ejercicios con IA"""
    
    tema = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ej: Derivadas, Fracciones, Ecuaciones...'
        }),
        label='Tema'
    )
    
    cantidad = forms.IntegerField(
        min_value=1,
        max_value=20,
        initial=5,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'min': 1,
            'max': 20
        }),
        label='Cantidad de ejercicios'
    )
    
    nivel_dificultad = forms.ChoiceField(
        choices=[(1, 'Básico'), (2, 'Intermedio'), (3, 'Avanzado')],
        initial=2,
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Nivel de dificultad'
    )
    
    tipo_ejercicio = forms.ChoiceField(
        choices=[
            ('opcion_multiple', 'Opción Múltiple'),
            ('verdadero_falso', 'Verdadero/Falso'),
            ('desarrollo', 'Desarrollo'),
            ('numerico', 'Numérico')
        ],
        initial='opcion_multiple',
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Tipo de ejercicio'
    )
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        if self.user:
            # Campo de curso solo para profesores
            self.fields['curso'] = forms.ModelChoiceField(
                queryset=Curso.objects.filter(profesor=self.user),
                widget=forms.Select(attrs={'class': 'form-control'}),
                label='Curso',
                required=False
            )

class TareaForm(forms.ModelForm):
    """Formulario para crear/editar tareas"""
    
    class Meta:
        model = Tarea
        fields = ['titulo', 'descripcion', 'curso', 'fecha_limite', 'puntos_totales']
        
        widgets = {
            'titulo': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Título de la tarea...'
            }),
            'descripcion': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Descripción detallada...'
            }),
            'curso': forms.Select(attrs={'class': 'form-control'}),
            'fecha_limite': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
            'puntos_totales': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 1,
                'max': 100
            }),
        }
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        if self.user and self.user.tipo_usuario == 'profesor':
            self.fields['curso'].queryset = Curso.objects.filter(profesor=self.user)
    
    def clean_fecha_limite(self):
        fecha_limite = self.cleaned_data['fecha_limite']
        if fecha_limite < timezone.now():
            raise ValidationError('La fecha límite no puede ser en el pasado.')
        return fecha_limite

class ExamenForm(forms.ModelForm):
    """Formulario para crear/editar exámenes"""
    
    class Meta:
        model = Examen
        fields = ['titulo', 'descripcion', 'curso', 'fecha_inicio', 'fecha_fin', 
                 'duracion_minutos', 'intentos_permitidos', 'mostrar_resultados']
        
        widgets = {
            'titulo': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Título del examen...'
            }),
            'descripcion': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Descripción del examen...'
            }),
            'curso': forms.Select(attrs={'class': 'form-control'}),
            'fecha_inicio': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
            'fecha_fin': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
            'duracion_minutos': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 10,
                'max': 180
            }),
            'intentos_permitidos': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 1,
                'max': 5
            }),
            'mostrar_resultados': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        if self.user and self.user.tipo_usuario == 'profesor':
            self.fields['curso'].queryset = Curso.objects.filter(profesor=self.user)
    
    def clean(self):
        cleaned_data = super().clean()
        fecha_inicio = cleaned_data.get('fecha_inicio')
        fecha_fin = cleaned_data.get('fecha_fin')
        duracion = cleaned_data.get('duracion_minutos')
        
        if fecha_inicio and fecha_fin:
            if fecha_inicio >= fecha_fin:
                raise ValidationError('La fecha de inicio debe ser anterior a la fecha de fin.')
            
            if duracion:
                duracion_real = (fecha_fin - fecha_inicio).total_seconds() / 60
                if duracion_real < duracion:
                    raise ValidationError(f'La duración programada ({duracion_real:.0f} minutos) es menor que la duración especificada ({duracion} minutos).')
        
        return cleaned_data

class RespuestaForm(forms.ModelForm):
    """Formulario para responder ejercicios"""
    
    class Meta:
        model = Ejercicio
        fields = []
    
    respuesta = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Escribe tu respuesta aquí...'
        }),
        label='Tu respuesta'
    )
    
    def __init__(self, *args, **kwargs):
        self.ejercicio = kwargs.pop('ejercicio', None)
        super().__init__(*args, **kwargs)
        
        if self.ejercicio:
            if self.ejercicio.tipo == 'opcion_multiple':
                opciones = self.ejercicio.get_opciones()
                self.fields['respuesta'] = forms.ChoiceField(
                    choices=[(op, op) for op in opciones],
                    widget=forms.RadioSelect(attrs={'class': 'form-check-input'}),
                    label='Selecciona la opción correcta'
                )
            elif self.ejercicio.tipo == 'verdadero_falso':
                self.fields['respuesta'] = forms.ChoiceField(
                    choices=[('Verdadero', 'Verdadero'), ('Falso', 'Falso')],
                    widget=forms.RadioSelect(attrs={'class': 'form-check-input'}),
                    label='Selecciona Verdadero o Falso'
                )
            elif self.ejercicio.tipo == 'numerico':
                self.fields['respuesta'] = forms.DecimalField(
                    widget=forms.NumberInput(attrs={
                        'class': 'form-control',
                        'step': '0.01',
                        'placeholder': 'Ingresa un número...'
                    }),
                    label='Respuesta numérica'
                )

class MaterialDidacticoForm(forms.ModelForm):
    """Formulario para crear/editar materiales didácticos"""
    
    class Meta:
        model = MaterialDidactico
        fields = ['titulo', 'contenido', 'tipo', 'curso', 'competencia', 'nivel_dificultad']
        
        widgets = {
            'titulo': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Título del material...'
            }),
            'contenido': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 8,
                'placeholder': 'Contenido del material...'
            }),
            'tipo': forms.Select(attrs={'class': 'form-control'}),
            'curso': forms.Select(attrs={'class': 'form-control'}),
            'competencia': forms.Select(attrs={'class': 'form-control'}),
            'nivel_dificultad': forms.Select(attrs={'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        if self.user and self.user.tipo_usuario == 'profesor':
            self.fields['curso'].queryset = Curso.objects.filter(profesor=self.user)
            
            # Filtrar competencias relacionadas
            cursos_profesor = Curso.objects.filter(profesor=self.user)
            competencias_ids = cursos_profesor.values_list('competencias__id', flat=True).distinct()
            self.fields['competencia'].queryset = Competencia.objects.filter(id__in=competencias_ids)
 



class ConceptoExplicarForm(forms.Form):
    """Formulario para explicar conceptos con IA"""
    
    concepto = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ej: Derivada, Integral, Matriz, Estadística...'
        }),
        label='Concepto a explicar'
    )
    
    nivel = forms.ChoiceField(
        choices=[('basico', 'Básico'), ('intermedio', 'Intermedio'), ('avanzado', 'Avanzado')],
        initial='intermedio',
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Nivel de explicación'
    )

class PreguntaIAForm(forms.Form):
    """Formulario para hacer preguntas al asistente IA"""
    
    pregunta = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 4,
            'placeholder': 'Escribe tu pregunta aquí...'
        }),
        label='Tu pregunta'
    )
    
    contexto = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 2,
            'placeholder': 'Contexto adicional (opcional)...'
        }),
        label='Contexto',
        required=False
    )

# Formulario para búsqueda y filtros
class BuscarEjerciciosForm(forms.Form):
    """Formulario para buscar y filtrar ejercicios"""
    
    curso = forms.ModelChoiceField(
        queryset=Curso.objects.all(),
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Curso',
        required=False
    )
    
    competencia = forms.ModelChoiceField(
        queryset=Competencia.objects.all(),
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Competencia',
        required=False
    )
    
    tipo = forms.ChoiceField(
        choices=[('', 'Todos')] + Ejercicio.TIPO_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Tipo de ejercicio',
        required=False
    )
    
    nivel_dificultad = forms.ChoiceField(
        choices=[('', 'Todos'), (1, 'Básico'), (2, 'Intermedio'), (3, 'Avanzado')],
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Nivel de dificultad',
        required=False
    )