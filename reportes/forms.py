from django import forms
from core.models import Curso
from datetime import date

class ReporteFechaForm(forms.Form):
    fecha_inicio = forms.DateField(
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control'
        }),
        initial=date.today().replace(day=1)
    )
    fecha_fin = forms.DateField(
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control'
        }),
        initial=date.today()
    )
    curso = forms.ModelChoiceField(
        queryset=Curso.objects.all(),
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )

class FiltroAlumnoForm(forms.Form):
    curso = forms.ModelChoiceField(
        queryset=Curso.objects.all(),
        widget=forms.Select(attrs={'class': 'form-control'})
    )