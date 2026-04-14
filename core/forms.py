# core/forms.py
from django import forms
from .models import Competencia

class CompetenciaForm(forms.ModelForm):
    """Formulario para crear y editar competencias"""
    
    class Meta:
        model = Competencia
        fields = ['codigo', 'nombre', 'descripcion', 'nivel', 'area', 'nivel_dificultad', 'padre', 'color', 'icono', 'activa']
        widgets = {
            'codigo': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: COMP-MAT-001'
            }),
            'nombre': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: Pensamiento Algebraico'
            }),
            'descripcion': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Describe la competencia...'
            }),
            'nivel': forms.Select(attrs={'class': 'form-select'}),
            'area': forms.Select(attrs={'class': 'form-select'}),
            'nivel_dificultad': forms.Select(attrs={'class': 'form-select'}),
            'padre': forms.Select(attrs={'class': 'form-select'}),
            'color': forms.TextInput(attrs={
                'class': 'form-control',
                'type': 'color'
            }),
            'icono': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'fas fa-bullseye'
            }),
            'activa': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        labels = {
            'codigo': 'Código',
            'nombre': 'Nombre',
            'descripcion': 'Descripción',
            'nivel': 'Nivel educativo',
            'area': 'Área de conocimiento',
            'nivel_dificultad': 'Nivel de dificultad',
            'padre': 'Competencia Padre',
            'color': 'Color identificador',
            'icono': 'Icono (Font Awesome)',
            'activa': 'Competencia Activa',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Hacer que el campo padre no sea requerido
        self.fields['padre'].required = False
        self.fields['color'].required = False
        self.fields['icono'].required = False
        
        # Filtrar competencias padre
        if self.instance and self.instance.pk:
            # Si estamos editando, excluir la competencia actual
            self.fields['padre'].queryset = Competencia.objects.filter(
                activa=True
            ).exclude(pk=self.instance.pk)
        else:
            self.fields['padre'].queryset = Competencia.objects.filter(activa=True)
    
    def clean_codigo(self):
        """Validar que el código sea único"""
        codigo = self.cleaned_data.get('codigo')
        qs = Competencia.objects.filter(codigo__iexact=codigo)
        if self.instance and self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError('Ya existe una competencia con este código.')
        return codigo.upper()