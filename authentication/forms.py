# authentication/forms.py
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError
from .models import Usuario

class RegistroForm(UserCreationForm):
    """Formulario para registrar profesores"""
    
    class Meta:
        model = Usuario
        fields = [
            'username', 'first_name', 'last_name', 'email',
            'password1', 'password2', 'telefono', 'institucion'
        ]  # ✅ ELIMINADO 'tipo_usuario'
        widgets = {
            'username': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre de usuario',
                'required': 'required'
            }),
            'first_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre',
                'required': 'required'
            }),
            'last_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Apellidos',
                'required': 'required'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'Correo electrónico',
                'required': 'required'
            }),
            'telefono': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Teléfono (opcional)'
            }),
            'institucion': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Institución (opcional)'
            }),
        }
    
    password1 = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Mínimo 8 caracteres',
            'required': 'required'
        }),
        label='Contraseña'
    )
    
    password2 = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Repite la contraseña',
            'required': 'required'
        }),
        label='Confirmar Contraseña'
    )
    
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email and Usuario.objects.filter(email=email).exists():
            raise ValidationError('Este correo electrónico ya está registrado.')
        return email
    
    def clean_username(self):
        username = self.cleaned_data.get('username')
        if username and Usuario.objects.filter(username=username).exists():
            raise ValidationError('Este nombre de usuario ya está en uso.')
        return username
    
    def save(self, commit=True):
        """Sobrescribir save para forzar tipo_usuario = 'profesor'"""
        user = super().save(commit=False)
        user.tipo_usuario = 'profesor'  # ✅ Forzar tipo profesor
        if commit:
            user.save()
        return user
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Hacer campos opcionales
        self.fields['telefono'].required = False
        self.fields['institucion'].required = False
        
        # Personalizar mensajes de error
        self.fields['username'].error_messages = {
            'unique': 'Este nombre de usuario ya está en uso.',
            'required': 'El nombre de usuario es requerido.'
        }
        self.fields['first_name'].error_messages = {
            'required': 'El nombre es requerido.'
        }
        self.fields['last_name'].error_messages = {
            'required': 'Los apellidos son requeridos.'
        }
        self.fields['email'].error_messages = {
            'required': 'El correo electrónico es requerido.',
            'invalid': 'Ingresa un correo electrónico válido.'
        }


class LoginForm(forms.Form):
    """Formulario de inicio de sesión"""
    username = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Usuario o correo electrónico'
        }),
        label='Usuario'
    )
    
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Contraseña'
        }),
        label='Contraseña'
    )
    
    remember_me = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        }),
        label='Recordar sesión'
    )