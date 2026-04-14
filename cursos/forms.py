# cursos/forms.py - VERSIÓN COMPLETA CON NUEVA FUNCIONALIDAD
from django import forms
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from .models import Curso, Inscripcion, CursoCompetencia
from core.models import Competencia

Usuario = get_user_model()

# ========== FORMULARIOS PARA COMPETENCIAS ==========

class CompetenciaForm(forms.ModelForm):
    """Formulario para crear/editar competencias"""
    
    class Meta:
        model = Competencia
        fields = ['codigo', 'nombre', 'descripcion', 'nivel', 'orden', 'padre']
        widgets = {
            'codigo': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: MAT-001',
                'autocomplete': 'off'
            }),
            'nombre': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: Resolución de Problemas',
                'autocomplete': 'off'
            }),
            'descripcion': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Describe la competencia...'
            }),
            'nivel': forms.Select(attrs={'class': 'form-control'}),
            'orden': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 0
            }),
            'padre': forms.Select(attrs={
                'class': 'form-control',
                'required': False
            }),
        }
        help_texts = {
            'codigo': 'Código único para identificar la competencia',
            'nivel': 'Nivel educativo al que aplica',
            'orden': 'Orden de presentación (mayor número = más abajo)',
            'padre': 'Competencia padre (opcional, para jerarquías)',
        }
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        if self.instance.pk:
            self.fields['padre'].queryset = Competencia.objects.exclude(
                pk=self.instance.pk
            ).exclude(padre=self.instance)
    
    def clean_codigo(self):
        codigo = self.cleaned_data.get('codigo')
        if codigo:
            qs = Competencia.objects.filter(codigo__iexact=codigo)
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise ValidationError('Ya existe una competencia con este código.')
        return codigo
    
    def clean(self):
        cleaned_data = super().clean()
        padre = cleaned_data.get('padre')
        if padre and padre.padre:
            raise ValidationError('No se permiten más de 2 niveles de jerarquía.')
        return cleaned_data


# ========== FORMULARIOS PARA CURSOS ==========

class CrearCursoForm(forms.ModelForm):
    """Formulario simplificado para crear curso"""
    
    class Meta:
        model = Curso
        fields = ['codigo', 'nombre', 'descripcion', 'area', 'nivel', 'activo']
        widgets = {
            'codigo': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'MAT-101'
            }),
            'nombre': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Álgebra Básica'
            }),
            'descripcion': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Descripción del curso...'
            }),
            'area': forms.Select(attrs={'class': 'form-control'}),
            'nivel': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: 1er año, Intermedio, etc.'
            }),
            'activo': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        if not self.instance.pk:
            self.fields['activo'].widget = forms.HiddenInput()
            self.fields['activo'].initial = True
    
    def save(self, commit=True):
        curso = super().save(commit=False)
        if self.user and self.user.tipo_usuario == 'profesor':
            curso.profesor = self.user
        if commit:
            curso.save()
        return curso
    
    def clean_codigo(self):
        codigo = self.cleaned_data.get('codigo')
        if codigo:
            qs = Curso.objects.filter(codigo__iexact=codigo)
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise ValidationError('Ya existe un curso con este código.')
        return codigo


class CursoForm(forms.ModelForm):
    """Formulario completo para crear/editar cursos"""
    
    class Meta:
        model = Curso
        fields = ['codigo', 'nombre', 'descripcion', 'area', 'nivel', 'profesor', 'activo', 
                 'publico', 'max_alumnos', 'duracion_semanas', 'calificacion_aprobatoria',
                 'peso_tareas', 'peso_examenes', 'imagen']
        widgets = {
            'codigo': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'MAT-101'}),
            'nombre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Álgebra Básica'}),
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'area': forms.Select(attrs={'class': 'form-control'}),
            'nivel': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: 1er año'}),
            'profesor': forms.Select(attrs={'class': 'form-control'}),
            'activo': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'publico': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'max_alumnos': forms.NumberInput(attrs={'class': 'form-control', 'min': 0, 'step': 1}),
            'duracion_semanas': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 52}),
            'calificacion_aprobatoria': forms.NumberInput(attrs={'class': 'form-control', 'min': 0, 'max': 20, 'step': 0.5}),
            'peso_tareas': forms.NumberInput(attrs={'class': 'form-control', 'min': 0, 'max': 100, 'step': 5}),
            'peso_examenes': forms.NumberInput(attrs={'class': 'form-control', 'min': 0, 'max': 100, 'step': 5}),
            'imagen': forms.FileInput(attrs={'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        self.fields['profesor'].queryset = Usuario.objects.filter(tipo_usuario='profesor')
        if self.user and self.user.tipo_usuario == 'profesor' and not self.instance.pk:
            self.fields['profesor'].initial = self.user
    
    def clean(self):
        cleaned_data = super().clean()
        peso_tareas = cleaned_data.get('peso_tareas', 0)
        peso_examenes = cleaned_data.get('peso_examenes', 0)
        if peso_tareas and peso_examenes and peso_tareas + peso_examenes != 100:
            raise ValidationError('La suma de los pesos debe ser 100%.')
        return cleaned_data
    
    def clean_codigo(self):
        codigo = self.cleaned_data.get('codigo')
        if codigo:
            qs = Curso.objects.filter(codigo__iexact=codigo)
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise ValidationError('Ya existe un curso con este código.')
        return codigo


# ========== FORMULARIO PARA INSCRIPCIONES CON CREACIÓN DE NUEVO ALUMNO ==========

class InscripcionForm(forms.Form):
    """Formulario para inscribir alumnos (con opción de crear nuevo alumno)"""
    
    # Opción 1: Seleccionar alumno existente
    alumno_existente = forms.ModelChoiceField(
        queryset=Usuario.objects.filter(tipo_usuario='alumno').order_by('first_name', 'last_name'),
        required=False,
        label="Seleccionar alumno existente",
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    # Opción 2: Crear nuevo alumno
    nuevo_nombre = forms.CharField(
        required=False,
        label="Nombre",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Juan'})
    )
    nuevo_apellido = forms.CharField(
        required=False,
        label="Apellido",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Pérez'})
    )
    nuevo_email = forms.EmailField(
        required=False,
        label="Correo electrónico",
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'ejemplo@dominio.com'})
    )
    nuevo_username = forms.CharField(
        required=False,
        label="Nombre de usuario",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: juan.perez'})
    )
    nueva_password = forms.CharField(
        required=False,
        label="Contraseña",
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Mínimo 6 caracteres'})
    )
    
    estado = forms.ChoiceField(
        choices=[('activo', 'Activo'), ('pendiente', 'Pendiente'), ('inactivo', 'Inactivo')],
        initial='activo',
        label="Estado de inscripción",
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    def clean(self):
        cleaned_data = super().clean()
        alumno_existente = cleaned_data.get('alumno_existente')
        nuevo_nombre = cleaned_data.get('nuevo_nombre')
        nuevo_username = cleaned_data.get('nuevo_username')
        nueva_password = cleaned_data.get('nueva_password')
        nuevo_email = cleaned_data.get('nuevo_email')
        
        # Validar que se seleccione una opción
        if not alumno_existente and not nuevo_nombre:
            raise ValidationError("Debes seleccionar un alumno existente o completar los datos para uno nuevo.")
        
        # Validar datos del nuevo alumno
        if nuevo_nombre:
            if not nuevo_username:
                raise ValidationError("Debes proporcionar un nombre de usuario para el nuevo alumno.")
            if not nueva_password:
                raise ValidationError("Debes proporcionar una contraseña para el nuevo alumno.")
            if not nuevo_email:
                raise ValidationError("Debes proporcionar un correo electrónico para el nuevo alumno.")
            if len(nueva_password) < 6:
                raise ValidationError("La contraseña debe tener al menos 6 caracteres.")
            if Usuario.objects.filter(username=nuevo_username).exists():
                raise ValidationError(f"El nombre de usuario '{nuevo_username}' ya existe.")
        
        return cleaned_data
    
    def save(self, curso):
        """Guarda la inscripción, creando un nuevo alumno si es necesario"""
        alumno = self.cleaned_data.get('alumno_existente')
        
        # Si no se seleccionó alumno existente, crear uno nuevo
        if not alumno:
            alumno = Usuario.objects.create_user(
                username=self.cleaned_data['nuevo_username'],
                password=self.cleaned_data['nueva_password'],
                email=self.cleaned_data['nuevo_email'],
                first_name=self.cleaned_data['nuevo_nombre'],
                last_name=self.cleaned_data.get('nuevo_apellido', ''),
            )
            alumno.tipo_usuario = 'alumno'
            alumno.save()
        
        # Crear o actualizar inscripción
        inscripcion, created = Inscripcion.objects.get_or_create(
            curso=curso,
            alumno=alumno,
            defaults={'estado': self.cleaned_data['estado']}
        )
        
        if not created:
            inscripcion.estado = self.cleaned_data['estado']
            inscripcion.save()
        
        return inscripcion


# ========== OTROS FORMULARIOS ==========

class CursoCompetenciaForm(forms.ModelForm):
    class Meta:
        model = CursoCompetencia
        fields = ['competencia', 'peso', 'orden']
        widgets = {
            'competencia': forms.Select(attrs={'class': 'form-control'}),
            'peso': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 5}),
            'orden': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
        }


class CompetenciasCursoForm(forms.Form):
    competencias = forms.ModelMultipleChoiceField(
        queryset=Competencia.objects.all(),
        widget=forms.SelectMultiple(attrs={'class': 'form-control', 'size': 10}),
        required=False,
        label='Competencias disponibles'
    )
    
    def __init__(self, *args, **kwargs):
        curso = kwargs.pop('curso', None)
        super().__init__(*args, **kwargs)
        if curso:
            competencias_asignadas = CursoCompetencia.objects.filter(
                curso=curso
            ).values_list('competencia_id', flat=True)
            self.fields['competencias'].initial = competencias_asignadas


class InscripcionNuevoAlumnoForm(forms.Form):
    """Formulario para inscribir alumnos - PERMITE CREAR NUEVOS ALUMNOS"""
    
    # Datos del alumno
    nombre = forms.CharField(
        max_length=100,
        required=True,
        label="Nombre del alumno",
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ej: Juan Carlos'
        })
    )
    apellido = forms.CharField(
        max_length=100,
        required=True,
        label="Apellido del alumno",
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ej: Pérez Gómez'
        })
    )
    email = forms.EmailField(
        required=True,
        label="Correo electrónico",
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'juan.perez@ejemplo.com'
        })
    )
    username = forms.CharField(
        max_length=150,
        required=True,
        label="Nombre de usuario",
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'juan.perez'
        })
    )
    password = forms.CharField(
        required=True,
        label="Contraseña",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Mínimo 6 caracteres'
        })
    )
    confirmar_password = forms.CharField(
        required=True,
        label="Confirmar contraseña",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Repite la contraseña'
        })
    )
    
    # Datos de inscripción
    estado = forms.ChoiceField(
        choices=[
            ('activo', 'Activo'),
            ('pendiente', 'Pendiente'),
            ('inactivo', 'Inactivo')
        ],
        initial='activo',
        label="Estado de inscripción",
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    def clean_username(self):
        username = self.cleaned_data.get('username')
        if Usuario.objects.filter(username=username).exists():
            raise ValidationError(f'El usuario "{username}" ya existe. Por favor, elige otro.')
        return username
    
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if Usuario.objects.filter(email=email).exists():
            raise ValidationError(f'El email "{email}" ya está registrado.')
        return email
    
    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirmar_password = cleaned_data.get('confirmar_password')
        
        if password and confirmar_password and password != confirmar_password:
            raise ValidationError('Las contraseñas no coinciden.')
        
        if password and len(password) < 6:
            raise ValidationError('La contraseña debe tener al menos 6 caracteres.')
        
        return cleaned_data
    
    def crear_alumno_e_inscribir(self, curso):
        """Crea un nuevo alumno y lo inscribe en el curso"""
        # Crear el usuario alumno
        alumno = Usuario.objects.create_user(
            username=self.cleaned_data['username'],
            password=self.cleaned_data['password'],
            email=self.cleaned_data['email'],
            first_name=self.cleaned_data['nombre'],
            last_name=self.cleaned_data['apellido']
        )
        alumno.tipo_usuario = 'alumno'
        alumno.save()
        
        # Crear la inscripción
        inscripcion = Inscripcion.objects.create(
            curso=curso,
            alumno=alumno,
            estado=self.cleaned_data['estado']
        )
        
        return inscripcion




class EditarInscripcionForm(forms.ModelForm):
    class Meta:
        model = Inscripcion
        fields = ['estado', 'calificacion_final', 'progreso_general', 'observaciones', 'permite_certificado']
        widgets = {
            'estado': forms.Select(attrs={'class': 'form-control'}),
            'calificacion_final': forms.NumberInput(attrs={'class': 'form-control', 'min': 0, 'max': 20, 'step': 0.5}),
            'progreso_general': forms.NumberInput(attrs={'class': 'form-control', 'min': 0, 'max': 100}),
            'observaciones': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'permite_certificado': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }