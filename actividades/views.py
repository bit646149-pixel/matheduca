# actividades/views.py - VERSIÓN COMPLETAMENTE CORREGIDA
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.contrib import messages
from django.utils import timezone
from django.core.paginator import Paginator
from django.db.models import Avg, Q, Count
from django.http import JsonResponse
from django.conf import settings
import json
import re
import math
import time
import sympy as sp
from sympy import oo, log, ln, exp, sin, cos, tan, asin, acos, atan, pi, E, sqrt, cbrt, factorial
import random
import io
import logging
from collections import Counter
import os
import sys
import asyncio
from django.core.files.base import ContentFile
import requests
import base64

USE_AI_EXPLANATIONS = getattr(settings, 'USE_AI_EXPLANATIONS', False)
AI_MODEL_TYPE = getattr(settings, 'AI_MODEL_TYPE', 'phi-3-mini')

# Importar modelos
from actividades.models import (
    MaterialDidactico, Ejercicio, RespuestaAlumno, Tarea, 
    EntregaTarea, Examen, ResultadoExamen, TareaEjercicio, ExamenEjercicio
)
from cursos.models import Curso, Inscripcion
from django.contrib.auth import get_user_model

User = get_user_model()

# Importar formularios
from actividades.forms import (
    MaterialDidacticoForm,
    EjercicioForm, RespuestaForm, EjercicioGenerarForm,
    TareaForm, ExamenForm
)

# Configurar logging
logger = logging.getLogger(__name__)

# ========== CONFIGURACIÓN DE IA ==========
  

# ========== SERVICIO DE IA MATEMÁTICA LOCAL ==========

class MathAIService:
    """Servicio de IA matemática local usando SymPy"""
    
    @staticmethod
    def es_texto_matematico_valido(texto):
        """Verifica si el texto parece una expresión matemática válida"""
        if not texto or len(texto.strip()) < 3:
            return False, "Texto demasiado corto"
        
        texto_lower = texto.lower()
        
        palabras_clave = [
            'deriva', 'integral', 'ecuacion', 'sistema', 'area', 'volumen',
            'perimetro', 'sen', 'sin', 'cos', 'tan', 'log', 'ln', 'raiz', 'sqrt',
            'factoriza', 'simplifica', 'resuelve', 'calcula', 'limite', 'lim'
        ]
        
        simbolos = ['∫', '∂', '√', '∞', '∑', '∏', '≈', '≠', '≤', '≥', '×', '÷', '°', 'π', 'lim']
        
        for simbolo in simbolos:
            if simbolo in texto:
                return True, f"Contiene símbolo matemático: {simbolo}"
        
        for palabra in palabras_clave:
            if palabra in texto_lower:
                return True, f"Contiene palabra clave: {palabra}"
        
        patrones_matematicos = [
            r'\d+\s*[\+\-\*\/]\s*\d+',
            r'x\s*[\+\-\*\/\^]\s*\d+',
            r'\d+\s*[\+\-\*\/\^]\s*x',
            r'x\s*\^\s*\d+',
            r'=\s*\d+',
            r'∫',
            r'∂',
            r'√',
            r'[\(\).]',
        ]
        
        for patron in patrones_matematicos:
            if re.search(patron, texto):
                return True, f"Coincide con patrón: {patron}"
        
        tiene_numero = any(c.isdigit() for c in texto)
        tiene_operador = any(op in texto for op in ['+', '-', '*', '/', '=', '^'])
        tiene_variable = any(var in texto_lower for var in ['x', 'y', 'z'])
        
        if tiene_numero and (tiene_operador or tiene_variable):
            return True, "Contiene números y operadores/variables"
        
        return False, "No se detectaron elementos matemáticos"
    
    @staticmethod
    def _balancear_parentesis(expresion):
        """Balancea los paréntesis en una expresión"""
        if not expresion:
            return expresion
        
        open_parens = expresion.count('(')
        close_parens = expresion.count(')')
        
        if open_parens > close_parens:
            expresion += ')' * (open_parens - close_parens)
        
        for func in ['sin(', 'cos(', 'tan(', 'log(', 'ln(', 'sqrt(']:
            if func in expresion:
                pos = 0
                while True:
                    pos = expresion.find(func, pos)
                    if pos == -1:
                        break
                    paren_pos = pos + len(func)
                    if paren_pos < len(expresion):
                        rest = expresion[paren_pos:]
                        if '(' in rest and ')' not in rest[:rest.find('(')+1]:
                            expresion += ')'
                    pos += 1
        
        return expresion
    
    @staticmethod
    def _normalizar_expresion(expresion):
        """Normaliza la expresión matemática para SymPy"""
        if not expresion:
            return expresion
        
        expresion = expresion.strip()
        expresion = expresion.replace('^', '**')
        expresion = expresion.replace('sen', 'sin')
        expresion = expresion.replace('cos', 'cos')
        expresion = expresion.replace('tan', 'tan')
        expresion = expresion.replace('csc', 'csc')
        expresion = expresion.replace('sec', 'sec')
        expresion = expresion.replace('cot', 'cot')
        expresion = expresion.replace('arcsen', 'asin')
        expresion = expresion.replace('arcsin', 'asin')
        expresion = expresion.replace('arccos', 'acos')
        expresion = expresion.replace('arctan', 'atan')
        expresion = expresion.replace('log10', 'log')
        expresion = expresion.replace('ln', 'log')
        expresion = re.sub(r'√\(([^)]+)\)', r'sqrt(\1)', expresion)
        expresion = re.sub(r'√([a-zA-Z0-9]+)', r'sqrt(\1)', expresion)
        expresion = re.sub(r'∛\(([^)]+)\)', r'cbrt(\1)', expresion)
        expresion = re.sub(r'∛([a-zA-Z0-9]+)', r'cbrt(\1)', expresion)
        expresion = re.sub(r'(\d+)([a-zA-Z])', r'\1*\2', expresion)
        expresion = re.sub(r'([a-zA-Z])(\d+)', r'\1*\2', expresion)
        expresion = re.sub(r'(\))(\()', r'\1*\2', expresion)
        expresion = re.sub(r'(\d)(\()', r'\1*\2', expresion)
        expresion = re.sub(r'(\))(\d)', r'\1*\2', expresion)
        expresion = MathAIService._balancear_parentesis(expresion)
        
        return expresion
    
    @staticmethod
    def _identificar_tipo_problema(problema):
        """Identifica el tipo de problema matemático"""
        problema_lower = problema.lower()
        
        if '∫' in problema:
            return "integral"
        if '∂' in problema:
            return "derivada"
        if 'd/dx' in problema_lower:
            return "derivada"
        if 'lim' in problema_lower:
            return "limite"
        
        derivada_palabras = ['deriva', 'derivada', 'derivar', 'dy/dx', "f'"]
        if any(palabra in problema_lower for palabra in derivada_palabras):
            return "derivada"
        
        integral_palabras = ['integra', 'integral', 'integral de']
        if any(palabra in problema_lower for palabra in integral_palabras):
            return "integral"
        
        limite_palabras = ['limite', 'límite', 'lim']
        if any(palabra in problema_lower for palabra in limite_palabras):
            return "limite"
        
        geometria_palabras = [
            'círculo', 'circulo', 'triángulo', 'triangulo', 'rectángulo', 'rectangulo',
            'esfera', 'cubo', 'cono', 'cilindro', 'prisma', 'pirámide', 'piramide',
            'área', 'area', 'volumen', 'perímetro', 'perimetro', 'radio', 'diámetro',
            'diametro', 'altura', 'base', 'hipotenusa', 'cateto', 'apotema'
        ]
        if any(palabra in problema_lower for palabra in geometria_palabras):
            return "geometria"
        
        trigonometria_palabras = [
            'sen', 'sin', 'cos', 'tan', 'cot', 'sec', 'csc',
            'trigonometría', 'trigonometria', 'ángulo', 'angulo',
            'seno', 'coseno', 'tangente', 'arco'
        ]
        if any(palabra in problema_lower for palabra in trigonometria_palabras):
            return "trigonometria"
        
        logaritmo_palabras = ['log', 'ln', 'logaritmo', 'logaritmo natural', 'log10']
        if any(palabra in problema_lower for palabra in logaritmo_palabras):
            return "logaritmo"
        
        if '=' in problema and ('x' in problema or 'y' in problema or 'z' in problema):
            if ';' in problema or ('y' in problema_lower.split('=')[1] if '=' in problema_lower else False):
                return "sistema_ecuaciones"
            return "ecuacion"
        
        algebra_palabras = [
            'factoriza', 'simplifica', 'expande', 'desarrolla',
            'polinomio', 'binomio', 'trinomio', 'coeficiente'
        ]
        if any(palabra in problema_lower for palabra in algebra_palabras):
            return "algebra"
        
        if '/' in problema and any(c.isdigit() for c in problema.split('/')[0] if '/' in problema):
            return "fraccion"
        
        if '%' in problema or 'por ciento' in problema_lower or 'porcentaje' in problema_lower:
            return "porcentaje"
        
        if any(word in problema_lower for word in ['probabilidad', 'estadística', 'media', 'mediana', 'moda']):
            return "probabilidad" if 'probabilidad' in problema_lower else "estadistica"
        
        return "generico"
    
    @staticmethod
    def _extraer_expresion_matematica(texto):
        """Extrae la expresión matemática del texto"""
        if not texto:
            return ""
        
        patrones = [
            (r'∂/∂x\s*\((.+)\)', 'derivada'),
            (r'd/dx\s*\((.+)\)', 'derivada'),
            (r'deriva\s*:\s*(.+)', 'derivada'),
            (r"f'\(x\)\s*=\s*(.+)", 'derivada'),
            (r'∫\s*\(([^)]+)\)\s*d\s*x', 'integral'),
            (r'∫\s*([^d]+?)\s*d\s*x', 'integral'),
            (r'integral\s*:\s*(.+)', 'integral'),
            (r'integra\s*:\s*(.+)', 'integral'),
            (r'lim\s*\((.+)\)', 'limite'),
            (r'lim\s*([a-z])->([0-9]+)\s+(.+)', 'limite'),
            (r'([^=]+)=([^=]+)', 'ecuacion'),
            (r'√\s*\(([^)]+)\)', 'raiz'),
            (r'√([a-zA-Z0-9]+)', 'raiz'),
            (r'∛\s*\(([^)]+)\)', 'raiz_cubica'),
            (r'∛([a-zA-Z0-9]+)', 'raiz_cubica'),
        ]
        
        for patron, tipo in patrones:
            match = re.search(patron, texto)
            if match:
                expr = match.group(1).strip() if len(match.groups()) >= 1 else match.group(0).strip()
                if expr:
                    return expr
        
        texto_limpio = re.sub(r'[^\w\d\+\-\*\/\^\(\)\s]', ' ', texto)
        texto_limpio = re.sub(r'\s+', ' ', texto_limpio).strip()
        
        return texto_limpio
    
    @staticmethod
    def resolver_problema_matematico(problema, incluir_explicacion=False):
        """Resuelve problemas matemáticos usando SymPy"""
        
        print(f"🔍 Texto original: '{problema}'")
        
        if not problema or len(problema.strip()) < 3:
            resultado = """❌ **PROBLEMA DEMASIADO CORTO**

Escribe un problema matemático válido.

**Ejemplos:**
- 2x + 5 = 13
- deriva: x^2 + 3x
- ∫ x^2 dx
- ∂/∂x (x^2 + sin(x))
- área círculo radio=7
- sen(45°)
- lim x->0 sin(x)/x
"""
            return {
                'resultado': resultado,
                'explicacion': None,
                'tiene_explicacion': False
            }
        
        try:
            problema_tipo = MathAIService._identificar_tipo_problema(problema)
            print(f"📌 Tipo detectado: {problema_tipo}")
            
            if problema_tipo == "derivada":
                resultado = MathAIService._resolver_derivada(problema)
            elif problema_tipo == "integral":
                resultado = MathAIService._resolver_integral(problema)
            elif problema_tipo == "limite":
                resultado = MathAIService._resolver_limite(problema)
            elif problema_tipo == "geometria":
                resultado = MathAIService._resolver_geometria(problema)
            elif problema_tipo == "trigonometria":
                resultado = MathAIService._resolver_trigonometria(problema)
            elif problema_tipo == "algebra":
                resultado = MathAIService._resolver_algebra(problema)
            elif problema_tipo == "logaritmo":
                resultado = MathAIService._resolver_logaritmos(problema)
            elif problema_tipo == "ecuacion":
                resultado = MathAIService._resolver_ecuacion(problema)
            elif problema_tipo == "sistema_ecuaciones":
                resultado = MathAIService._resolver_sistema_ecuaciones(problema)
            elif problema_tipo == "fraccion":
                resultado = MathAIService._resolver_fracciones(problema)
            elif problema_tipo == "porcentaje":
                resultado = MathAIService._resolver_porcentajes(problema)
            elif problema_tipo == "probabilidad":
                resultado = MathAIService._resolver_probabilidad(problema)
            elif problema_tipo == "estadistica":
                resultado = MathAIService._resolver_estadistica(problema)
            else:
                resultado = MathAIService._resolver_generico(problema)
            
            explicacion = None
            if incluir_explicacion and USE_AI_EXPLANATIONS:
                explicacion = _generar_explicacion_ia(problema, resultado)
            
            return {
                'resultado': resultado,
                'explicacion': explicacion,
                'tiene_explicacion': explicacion is not None
            }
                
        except Exception as e:
            logger.error(f"Error en MathAIService: {e}")
            return {
                'resultado': MathAIService._generar_respuesta_error(e, problema),
                'explicacion': None,
                'tiene_explicacion': False
            }
    
    @staticmethod
    def _resolver_derivada(problema):
        """Resuelve derivadas"""
        try:
            print(f"🔍 Resolviendo derivada de: '{problema}'")
            
            funcion_str = ""
            
            patron_parte = r'∂/∂x\s*\((.+)\)'
            match = re.search(patron_parte, problema)
            if match:
                funcion_str = match.group(1).strip()
            
            if not funcion_str:
                patron_ddx = r'd/dx\s*\((.+)\)'
                match = re.search(patron_ddx, problema)
                if match:
                    funcion_str = match.group(1).strip()
            
            if not funcion_str:
                patron_deriva = r'deriva\s*:\s*(.+)'
                match = re.search(patron_deriva, problema, re.IGNORECASE)
                if match:
                    funcion_str = match.group(1).strip()
            
            if not funcion_str:
                patron_parte_sin = r'∂/∂x\s+(.+)'
                match = re.search(patron_parte_sin, problema)
                if match:
                    funcion_str = match.group(1).strip()
            
            if not funcion_str:
                patron_ddx_sin = r'd/dx\s+(.+)'
                match = re.search(patron_ddx_sin, problema)
                if match:
                    funcion_str = match.group(1).strip()
            
            if not funcion_str:
                funcion_str = problema
                palabras_a_eliminar = ['deriva', 'derivar', 'derivada', '∂/∂x', 'd/dx', 'de']
                for palabra in palabras_a_eliminar:
                    funcion_str = re.sub(palabra, '', funcion_str, flags=re.IGNORECASE)
                funcion_str = funcion_str.strip()
                if funcion_str.startswith('(') and funcion_str.endswith(')'):
                    if not re.match(r'[a-z]+\(', funcion_str[:5]):
                        funcion_str = funcion_str[1:-1].strip()
            
            funcion_str = MathAIService._balancear_parentesis(funcion_str)
            funcion_str = MathAIService._normalizar_expresion(funcion_str)
            
            if not funcion_str or len(funcion_str) < 1:
                return """❌ **No se pudo identificar la función a derivar**

**Formatos válidos:**
- `deriva: x^2`
- `∂/∂x (x^2 + sin(x))`
- `d/dx (x^2)`
"""
            
            x = sp.symbols('x')
            
            try:
                funcion = sp.sympify(funcion_str)
            except:
                try:
                    from sympy.parsing.sympy_parser import parse_expr, standard_transformations, implicit_multiplication_application
                    transformations = standard_transformations + (implicit_multiplication_application,)
                    funcion = parse_expr(funcion_str, transformations=transformations)
                except Exception as e:
                    return f"""❌ **Error interpretando la función**

**Función:** `{funcion_str}`
**Error:** {str(e)}
"""
            
            derivada = sp.diff(funcion, x)
            derivada_simplificada = sp.simplify(derivada)
            
            respuesta = f"""📈 **DERIVADA**

**Problema original:** {problema}
**Función interpretada:** f(x) = {sp.latex(funcion)}

**DERIVADA:**
f'(x) = {sp.latex(derivada_simplificada)}
∂/∂x ({sp.latex(funcion)}) = {sp.latex(derivada_simplificada)}

**VERIFICACIÓN EN PUNTOS:**
"""
            puntos = [-2, -1, 0, 1, 2]
            for punto in puntos:
                try:
                    valor_funcion = float(funcion.subs(x, punto))
                    valor_derivada = float(derivada.subs(x, punto))
                    respuesta += f"- f({punto}) = {valor_funcion:.4f}, f'({punto}) = {valor_derivada:.4f}\n"
                except:
                    pass
            
            return respuesta
            
        except Exception as e:
            logger.error(f"Error en _resolver_derivada: {e}")
            return f"""❌ **Error calculando derivada**

**Problema:** {problema}

**Detalle:** {str(e)}
"""
    
    @staticmethod
    def _resolver_limite(problema):
        """Resuelve límites"""
        try:
            print(f"🔍 Resolviendo límite de: '{problema}'")
            
            match = re.search(r'lim\s+([a-z])\s*->\s*([0-9]+(?:\.[0-9]+)?)\s+(.+)', problema, re.IGNORECASE)
            
            if not match:
                match = re.search(r'lim\s*\(([a-z])\s*->\s*([0-9]+(?:\.[0-9]+)?)\)\s+(.+)', problema, re.IGNORECASE)
            
            if not match:
                match = re.search(r'l[ií]mite\s+cuando\s+([a-z])\s+tiende\s+a\s+([0-9]+(?:\.[0-9]+)?)\s+de\s+(.+)', problema, re.IGNORECASE)
            
            if match:
                variable = match.group(1)
                punto = float(match.group(2))
                expresion_str = match.group(3).strip()
                
                expresion_str = MathAIService._normalizar_expresion(expresion_str)
                
                x = sp.symbols(variable)
                expr = sp.sympify(expresion_str)
                limite = sp.limit(expr, x, punto)
                limite_simplificado = sp.simplify(limite)
                
                limite_izq = sp.limit(expr, x, punto, dir='-')
                limite_der = sp.limit(expr, x, punto, dir='+')
                
                respuesta = f"""📊 **LÍMITE**

**Problema original:** {problema}
**Expresión:** {sp.latex(expr)}
**Variable:** {variable} → {punto}

**RESULTADO:**
lim_{{{variable} → {punto}}} {sp.latex(expr)} = {sp.latex(limite_simplificado)}

"""
                if limite_izq != limite_der:
                    respuesta += f"""
**LÍMITES LATERALES:**
- Por izquierda: {sp.latex(limite_izq)}
- Por derecha: {sp.latex(limite_der)}
- El límite NO existe (diferentes laterales)
"""
                else:
                    respuesta += f"""
**LÍMITES LATERALES:**
- Izquierda: {sp.latex(limite_izq)}
- Derecha: {sp.latex(limite_der)}
- Coinciden → El límite existe
"""
                
                return respuesta
            else:
                return """❌ **Formato de límite no reconocido**

**Formatos válidos:**
- `lim x->0 sin(x)/x`
- `lim(x->0) sin(x)/x`
- `límite cuando x tiende a 0 de sin(x)/x`
"""
                
        except Exception as e:
            logger.error(f"Error en _resolver_limite: {e}")
            return f"""❌ **Error calculando límite**

**Problema:** {problema}

**Detalle:** {str(e)}
"""
    
    @staticmethod
    def _resolver_integral(problema):
        """Resuelve integrales"""
        try:
            print(f"🔍 Resolviendo integral de: '{problema}'")
            
            funcion_str = ""
            
            patron_int = r'∫\s*\(?([^d]+?)\)?\s*d\s*x'
            match = re.search(patron_int, problema)
            if match:
                funcion_str = match.group(1).strip()
            
            if not funcion_str:
                patron_int_texto = r'integral\s*:\s*(.+)'
                match = re.search(patron_int_texto, problema, re.IGNORECASE)
                if match:
                    funcion_str = match.group(1).strip()
            
            if not funcion_str:
                patron_integra = r'integra\s*:\s*(.+)'
                match = re.search(patron_integra, problema, re.IGNORECASE)
                if match:
                    funcion_str = match.group(1).strip()
            
            if not funcion_str:
                funcion_str = problema
                palabras_a_eliminar = ['integral', 'integra', 'de', '∫']
                for palabra in palabras_a_eliminar:
                    funcion_str = re.sub(palabra, '', funcion_str, flags=re.IGNORECASE)
                funcion_str = funcion_str.strip()
                if funcion_str.endswith('dx'):
                    funcion_str = funcion_str[:-2].strip()
            
            funcion_str = MathAIService._balancear_parentesis(funcion_str)
            funcion_str = MathAIService._normalizar_expresion(funcion_str)
            
            if not funcion_str:
                return "No se pudo identificar la función a integrar."
            
            x = sp.symbols('x')
            
            try:
                funcion = sp.sympify(funcion_str)
            except:
                try:
                    from sympy.parsing.sympy_parser import parse_expr, standard_transformations, implicit_multiplication_application
                    transformations = standard_transformations + (implicit_multiplication_application,)
                    funcion = parse_expr(funcion_str, transformations=transformations)
                except Exception as e:
                    return f"Error interpretando la función: {str(e)}"
            
            integral = sp.integrate(funcion, x)
            integral_simplificada = sp.simplify(integral)
            
            respuesta = f"""📊 **INTEGRAL**

**Problema original:** {problema}
**Función:** f(x) = {sp.latex(funcion)}

**INTEGRAL INDEFINIDA:**
∫ f(x) dx = {sp.latex(integral_simplificada)} + C

**INTEGRALES DEFINIDAS (ejemplos):**
"""
            limites = [(0, 1), (0, 2), (-1, 1)]
            for a, b in limites:
                try:
                    valor = float(sp.integrate(funcion, (x, a, b)))
                    respuesta += f"- ∫[{a}→{b}] f(x) dx = {valor:.4f}\n"
                except:
                    pass
            
            return respuesta
            
        except Exception as e:
            return f"❌ Error calculando integral: {str(e)}"
    
    @staticmethod
    def _resolver_geometria(problema):
        """Resuelve problemas de geometría"""
        problema_lower = problema.lower()
        numeros = MathAIService._extraer_numeros(problema)
        
        respuesta = f"""📐 **GEOMETRÍA**

**Problema:** {problema}

**DATOS IDENTIFICADOS:**
- Números encontrados: {numeros}

"""
        
        try:
            if any(palabra in problema_lower for palabra in ['círculo', 'circulo']):
                if len(numeros) >= 1:
                    radio = numeros[0]
                    diametro = 2 * radio
                    circunferencia = 2 * math.pi * radio
                    area = math.pi * radio**2
                    
                    respuesta += f"""
**CÍRCULO (Radio = {radio}):**
- Diámetro: d = 2 × r = {diametro}
- Circunferencia: C = 2πr = {circunferencia:.4f}
- Área: A = πr² = {area:.4f}
"""
            
            elif any(palabra in problema_lower for palabra in ['triángulo', 'triangulo']):
                if len(numeros) >= 2:
                    base = numeros[0]
                    altura = numeros[1] if len(numeros) > 1 else base * math.sqrt(3)/2
                    area = 0.5 * base * altura
                    respuesta += f"""
**TRIÁNGULO:**
- Base: b = {base}
- Altura: h = {altura}
- Área: A = (b × h)/2 = {area:.4f}
"""
            
            elif any(palabra in problema_lower for palabra in ['rectángulo', 'rectangulo']):
                if len(numeros) >= 2:
                    largo = numeros[0]
                    ancho = numeros[1]
                    perimetro = 2 * (largo + ancho)
                    area = largo * ancho
                    diagonal = math.sqrt(largo**2 + ancho**2)
                    
                    respuesta += f"""
**RECTÁNGULO:**
- Largo: L = {largo}
- Ancho: A = {ancho}
- Perímetro: P = 2(L + A) = {perimetro}
- Área: A_total = L × A = {area}
- Diagonal: d = √(L² + A²) = {diagonal:.4f}
"""
            
            elif 'esfera' in problema_lower:
                if len(numeros) >= 1:
                    radio = numeros[0]
                    volumen = (4/3) * math.pi * radio**3
                    area_superficial = 4 * math.pi * radio**2
                    
                    respuesta += f"""
**ESFERA:**
- Radio: r = {radio}
- Diámetro: d = 2r = {2*radio}
- Volumen: V = (4/3)πr³ = {volumen:.4f}
- Área superficial: A = 4πr² = {area_superficial:.4f}
"""
            
            elif 'cilindro' in problema_lower:
                if len(numeros) >= 2:
                    radio = numeros[0]
                    altura = numeros[1]
                    volumen = math.pi * radio**2 * altura
                    area_lateral = 2 * math.pi * radio * altura
                    area_total = 2 * math.pi * radio * (radio + altura)
                    
                    respuesta += f"""
**CILINDRO:**
- Radio base: r = {radio}
- Altura: h = {altura}
- Volumen: V = πr²h = {volumen:.4f}
- Área lateral: A_lateral = 2πrh = {area_lateral:.4f}
- Área total: A_total = 2πr(r + h) = {area_total:.4f}
"""
            
            else:
                respuesta += """
**FÓRMULAS GEOMÉTRICAS BÁSICAS:**

**FIGURAS PLANAS:**
1. Triángulo: A = (b × h)/2
2. Cuadrado: A = L², P = 4L
3. Rectángulo: A = L × A, P = 2(L + A)
4. Círculo: A = πr², C = 2πr

**SÓLIDOS:**
1. Cubo: V = L³, A = 6L²
2. Cilindro: V = πr²h, A_lateral = 2πrh
3. Esfera: V = (4/3)πr³, A = 4πr²
4. Cono: V = (1/3)πr²h
"""
            
            return respuesta
            
        except Exception as e:
            return f"Error en geometría: {str(e)}"
    
    @staticmethod
    def _resolver_trigonometria(problema):
        """Resuelve problemas de trigonometría"""
        try:
            respuesta = f"""📐 **TRIGONOMETRÍA**

**Problema:** {problema}

"""
            
            angulo_match = re.search(r'(\d+(?:\.\d+)?)\s*°', problema)
            angulo_rad_match = re.search(r'(\d+(?:\.\d+)?)\s*rad', problema)
            
            if angulo_match:
                angulo_grados = float(angulo_match.group(1))
                angulo_radianes = math.radians(angulo_grados)
            elif angulo_rad_match:
                angulo_radianes = float(angulo_rad_match.group(1))
                angulo_grados = math.degrees(angulo_radianes)
            else:
                numeros = MathAIService._extraer_numeros(problema)
                if numeros:
                    angulo_grados = numeros[0]
                    angulo_radianes = math.radians(angulo_grados)
                else:
                    angulo_grados = 30
                    angulo_radianes = math.radians(angulo_grados)
            
            sen_val = math.sin(angulo_radianes)
            cos_val = math.cos(angulo_radianes)
            tan_val = math.tan(angulo_radianes) if cos_val != 0 else float('inf')
            
            respuesta += f"""
**ÁNGULO: {angulo_grados:.2f}° = {angulo_radianes:.4f} rad**

**VALORES:**
- sen({angulo_grados:.2f}°) = {sen_val:.6f}
- cos({angulo_grados:.2f}°) = {cos_val:.6f}
- tan({angulo_grados:.2f}°) = {tan_val:.6f}
- cosec = {1/sen_val:.6f if sen_val != 0 else '∞'}
- sec = {1/cos_val:.6f if cos_val != 0 else '∞'}
- cot = {1/tan_val:.6f if tan_val not in [0, float('inf')] else '∞'}

**IDENTIDADES:**
1. sen²θ + cos²θ = {sen_val**2 + cos_val**2:.10f}
2. sen(2θ) = {math.sin(2*angulo_radianes):.6f}
3. cos(2θ) = {math.cos(2*angulo_radianes):.6f}
"""
            
            return respuesta
            
        except Exception as e:
            return f"Error en trigonometría: {str(e)}"
    
    @staticmethod
    def _resolver_logaritmos(problema):
        """Resuelve problemas de logaritmos"""
        try:
            numeros = MathAIService._extraer_numeros(problema)
            respuesta = f"""📊 **LOGARITMOS**

**Problema:** {problema}

"""
            
            if numeros:
                x = numeros[0]
                if 'ln' in problema.lower() or 'logaritmo natural' in problema.lower():
                    resultado = math.log(x)
                    respuesta += f"""
**LOGARITMO NATURAL:**
ln({x}) = {resultado:.6f}

**Propiedades:**
- ln(e) = 1
- ln(1) = 0
- ln(e^x) = x
"""
                else:
                    resultado = math.log10(x)
                    respuesta += f"""
**LOGARITMO BASE 10:**
log10({x}) = {resultado:.6f}
"""
            
            respuesta += """
**PROPIEDADES:**
1. log_b(xy) = log_b(x) + log_b(y)
2. log_b(x/y) = log_b(x) - log_b(y)
3. log_b(x^n) = n·log_b(x)
4. log_b(b) = 1
5. log_b(1) = 0
"""
            
            return respuesta
            
        except Exception as e:
            return f"Error en logaritmos: {str(e)}"
    
    @staticmethod
    def _resolver_algebra(problema):
        """Resuelve problemas de álgebra"""
        try:
            respuesta = f"""📊 **ÁLGEBRA**

**Problema:** {problema}

"""
            x = sp.symbols('x')
            
            try:
                expr = sp.sympify(problema)
                respuesta += f"""
**EXPRESIÓN:**
{sp.latex(expr)}

**SIMPLIFICADA:**
{sp.latex(sp.simplify(expr))}

**EXPANDIDA:**
{sp.latex(sp.expand(expr))}
"""
                try:
                    factorizada = sp.factor(expr)
                    if factorizada != expr:
                        respuesta += f"\n**FACTORIZADA:**\n{sp.latex(factorizada)}"
                except:
                    pass
                
            except:
                if '=' in problema:
                    partes = problema.split('=')
                    if len(partes) == 2:
                        lado_izq = sp.sympify(partes[0].strip())
                        lado_der = sp.sympify(partes[1].strip())
                        ecuacion = sp.Eq(lado_izq, lado_der)
                        soluciones = sp.solve(ecuacion, x)
                        if soluciones:
                            respuesta += "**SOLUCIONES:**\n"
                            for sol in soluciones:
                                respuesta += f"- x = {sp.latex(sol)}\n"
            
            return respuesta
            
        except Exception as e:
            return f"Error en álgebra: {str(e)}"
    
    @staticmethod
    def _resolver_ecuacion(problema):
        """Resuelve ecuaciones"""
        try:
            if '=' not in problema:
                return "No es una ecuación (no contiene '=')"
            
            x = sp.symbols('x')
            partes = problema.split('=')
            
            if len(partes) != 2:
                return "Formato de ecuación incorrecto. Usa: 'expresión = expresión'"
            
            lado_izq_str = MathAIService._normalizar_expresion(partes[0].strip())
            lado_der_str = MathAIService._normalizar_expresion(partes[1].strip())
            
            lado_izq = sp.sympify(lado_izq_str)
            lado_der = sp.sympify(lado_der_str)
            ecuacion = sp.Eq(lado_izq, lado_der)
            
            soluciones = sp.solve(ecuacion, x)
            
            respuesta = f"""📝 **ECUACIÓN**

**Ecuación:** {problema}

**SOLUCIONES:**
"""
            if soluciones:
                for sol in soluciones:
                    respuesta += f"- x = {sp.latex(sol)}"
                    try:
                        if sol.is_number:
                            respuesta += f" ≈ {float(sol):.4f}"
                    except:
                        pass
                    respuesta += "\n"
            else:
                respuesta += "No se encontraron soluciones reales.\n"
            
            return respuesta
            
        except Exception as e:
            return f"Error resolviendo ecuación: {str(e)}"
    
    @staticmethod
    def _resolver_sistema_ecuaciones(problema):
        """Resuelve sistemas de ecuaciones"""
        try:
            ecuaciones_str = problema.split(';') if ';' in problema else [problema]
            ecuaciones = []
            
            for eq in ecuaciones_str:
                eq = eq.strip()
                if '=' in eq:
                    partes = eq.split('=')
                    izq = sp.sympify(partes[0].strip())
                    der = sp.sympify(partes[1].strip())
                    ecuaciones.append(sp.Eq(izq, der))
            
            variables = set()
            for eq in ecuaciones:
                variables.update([str(sym) for sym in eq.free_symbols])
            
            vars_sym = sp.symbols(' '.join(variables))
            soluciones = sp.solve(ecuaciones, vars_sym, dict=True)
            
            respuesta = f"""🔢 **SISTEMA DE ECUACIONES**

**Ecuaciones:**
"""
            for i, eq in enumerate(ecuaciones, 1):
                respuesta += f"{i}. {sp.latex(eq)}\n"
            
            respuesta += f"\n**Variables:** {', '.join(variables)}\n"
            respuesta += "**Soluciones:**\n"
            
            if soluciones:
                for sol in soluciones:
                    for var, valor in sol.items():
                        respuesta += f"- {var} = {sp.latex(valor)}\n"
            else:
                respuesta += "El sistema no tiene solución.\n"
            
            return respuesta
            
        except Exception as e:
            return f"Error en sistema: {str(e)}"
    
    @staticmethod
    def _resolver_fracciones(problema):
        """Resuelve fracciones"""
        try:
            expr = sp.sympify(problema)
            simplificado = sp.simplify(expr)
            
            return f"""➗ **FRACCIONES**

**Expresión:** {problema}

**RESULTADO:**
{sp.latex(simplificado)} = {float(simplificado.evalf()):.6f}
"""
        except Exception as e:
            return f"Error en fracciones: {str(e)}"
    
    @staticmethod
    def _resolver_porcentajes(problema):
        """Resuelve porcentajes"""
        numeros = MathAIService._extraer_numeros(problema)
        respuesta = f"""📊 **PORCENTAJES**

**Problema:** {problema}

"""
        if numeros:
            if len(numeros) >= 2:
                porcentaje = numeros[0]
                numero = numeros[1]
                resultado = (porcentaje / 100) * numero
                respuesta += f"{porcentaje}% de {numero} = {resultado:.2f}"
            else:
                numero = numeros[0]
                respuesta += f"""
10% = {0.1 * numero:.2f}
25% = {0.25 * numero:.2f}
50% = {0.5 * numero:.2f}
75% = {0.75 * numero:.2f}
100% = {numero:.2f}
"""
        return respuesta
    
    @staticmethod
    def _resolver_probabilidad(problema):
        """Resuelve probabilidad básica"""
        return f"""🎲 **PROBABILIDAD**

**Problema:** {problema}

**DEFINICIÓN:**
P(E) = Casos favorables / Casos posibles

**PROPIEDADES:**
1. 0 ≤ P(E) ≤ 1
2. P(Ω) = 1
3. P(A ∪ B) = P(A) + P(B) - P(A ∩ B)
"""
    
    @staticmethod
    def _resolver_estadistica(problema):
        """Resuelve estadística básica"""
        numeros = MathAIService._extraer_numeros(problema)
        
        if not numeros:
            return f"""📈 **ESTADÍSTICA**

**Problema:** {problema}

Para calcular estadísticas, proporciona una lista de números.
Ejemplo: "media de 2,4,6,8"
"""
        
        n = len(numeros)
        media = sum(numeros) / n
        numeros_ordenados = sorted(numeros)
        
        if n % 2 == 1:
            mediana = numeros_ordenados[n // 2]
        else:
            mediana = (numeros_ordenados[n//2 - 1] + numeros_ordenados[n//2]) / 2
        
        varianza = sum((x - media)**2 for x in numeros) / n
        desviacion = math.sqrt(varianza)
        
        return f"""📈 **ESTADÍSTICA**

**Datos:** {numeros}
**n =** {n}

**Tendencia central:**
- Media: {media:.4f}
- Mediana: {mediana:.4f}

**Dispersión:**
- Varianza: {varianza:.4f}
- Desviación estándar: {desviacion:.4f}
"""
    
    @staticmethod
    def _resolver_generico(problema):
        """Resolución genérica"""
        try:
            expr = sp.sympify(problema)
            return f"""🔍 **CÁLCULO**

**Problema:** {problema}

**EXPRESIÓN:**
{sp.latex(expr)}

**VALOR NUMÉRICO:** {expr.evalf():.6f}
"""
        except:
            return f"""🤔 **NO SE PUDO INTERPRETAR**

**Problema:** {problema}

**Formatos válidos:**
- Cálculos: '15 ÷ 3 + 4 × 2'
- Ecuaciones: '2x + 5 = 13'
- Derivadas: 'deriva: x^2' o '∂/∂x (x^2)'
- Integrales: '∫ x^2 dx'
- Límites: 'lim x->0 sin(x)/x'
- Geometría: 'área círculo radio=7'
"""
    
    @staticmethod
    def _extraer_numeros(texto):
        """Extrae números de un texto"""
        numeros = []
        matches = re.findall(r'\d+\.?\d*', texto)
        for match in matches:
            try:
                numeros.append(float(match))
            except:
                pass
        return numeros
    
    @staticmethod
    def _generar_respuesta_error(error, problema):
        """Genera respuesta de error"""
        return f"""❌ **ERROR**

**Problema:** {problema}

**Detalle:** {str(error)}

**SUGERENCIAS:**
1. Verifica la sintaxis de la expresión
2. Usa `deriva: x**2` para derivadas
3. Usa `∫ x**2 dx` para integrales
4. Usa `lim x->0 sin(x)/x` para límites
5. Usa `2*x + 5 = 13` para ecuaciones
"""


# ========== VISTA RESOLVER DIRECTO ==========

@login_required
def resolver_directo(request):
    """Vista principal para resolver problemas matemáticos"""
    solucion = None
    explicacion = None
    problema = ""
    tiempo_procesamiento = 0
    tiene_explicacion = False
    
    ejemplos = [
        "∫ x^2 dx", 
        "∂/∂x (x^2 + sin(x))", 
        "2x + 5 = 13", 
        "deriva: x^2 + 3x", 
        "lim x->0 sin(x)/x",
        "área círculo radio=7", 
        "sen(45°) + cos(45°)",
        "log10(100) + ln(e^2)",
        "√(16) + ∛(27)",
    ]
    
    if request.method == 'POST':
        inicio = time.time()
        problema = request.POST.get('problema', '').strip()
        incluir_explicacion = request.POST.get('incluir_explicacion', 'false') == 'true'
        
        if problema:
            try:
                resultado = MathAIService.resolver_problema_matematico(
                    problema, 
                    incluir_explicacion=incluir_explicacion
                )
                solucion = resultado['resultado']
                explicacion = resultado.get('explicacion')
                tiene_explicacion = resultado.get('tiene_explicacion', False)
                messages.success(request, '✅ Problema resuelto')
            except Exception as e:
                logger.error(f"Error resolviendo problema: {e}")
                messages.error(request, f'❌ Error: {str(e)}')
        
        tiempo_procesamiento = round(time.time() - inicio, 2)
    
    elif request.method == 'GET' and 'ejemplo' in request.GET:
        problema = request.GET.get('ejemplo', '').strip()
        if problema:
            resultado = MathAIService.resolver_problema_matematico(problema, incluir_explicacion=False)
            solucion = resultado['resultado']
    
    return render(request, 'actividades/resolver_directo.html', {
        'solucion': solucion,
        'explicacion': explicacion,
        'problema': problema, 
        'ejemplos': ejemplos,
        'tiempo_procesamiento': tiempo_procesamiento,
        'tiene_explicacion': tiene_explicacion,
        'use_ai_explanations': USE_AI_EXPLANATIONS,
        'titulo': 'Resolvedor Matemático',
    })


# ========== CHAT CON IA ==========

@login_required
def chat_ia(request):
    """Chat interactivo con IA para consultas matemáticas"""
    return render(request, 'actividades/chat_ia.html', {
        'titulo': 'Chat con Asistente IA',
        'bienvenida': "¡Hola! Soy tu asistente educativo. Puedo ayudarte con problemas matemáticos, resolver dudas y explicar conceptos paso a paso."
    })


@login_required
def chat_ia_api(request):
    """API para chat con IA"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            mensaje = data.get('mensaje', '')
            incluir_explicacion = data.get('incluir_explicacion', True)
            
            if not mensaje:
                return JsonResponse({'error': 'Mensaje vacío'}, status=400)
            
            es_matematico, razon = MathAIService.es_texto_matematico_valido(mensaje)
            
            if es_matematico:
                resultado = MathAIService.resolver_problema_matematico(
                    mensaje, 
                    incluir_explicacion=incluir_explicacion and USE_AI_EXPLANATIONS
                )
                
                return JsonResponse({
                    'success': True,
                    'respuesta': resultado['resultado'],
                    'explicacion': resultado.get('explicacion'),
                    'tiene_explicacion': resultado.get('tiene_explicacion', False),
                    'tipo': 'matematico',
                    'razon': razon
                })
            else:
                respuesta = f"""🤔 **No detecté un problema matemático**

**Tu mensaje:** {mensaje}

**¿Qué puedes preguntar?**
- 📐 **Derivadas:** `deriva: x^2 + 3x` o `∂/∂x (sin(x))`
- 📊 **Integrales:** `∫ x^2 dx` o `integral: x^2`
- 📈 **Límites:** `lim x->0 sin(x)/x`
- 📝 **Ecuaciones:** `2x + 5 = 13`
- 🔺 **Geometría:** `área círculo radio=7`
- 📐 **Trigonometría:** `sen(45°)`
- 📊 **Logaritmos:** `log10(100)`

**Ejemplo:** escribe `deriva: x^2` y te mostraré el resultado paso a paso.
"""
                
                return JsonResponse({
                    'success': True,
                    'respuesta': respuesta,
                    'tipo': 'ayuda',
                    'es_matematico': False
                })
            
        except Exception as e:
            logger.error(f"Error en chat_ia_api: {e}")
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)
    
    return JsonResponse({'error': 'Método no permitido'}, status=405)


# ========== DASHBOARD ==========

@login_required
def dashboard_actividades(request):
    """Dashboard principal de actividades matemáticas"""
    
    ejercicios_resueltos = RespuestaAlumno.objects.filter(
        alumno=request.user
    ).count()
    
    tareas_entregadas = EntregaTarea.objects.filter(
        alumno=request.user
    ).count()
    
    ultimos_materiales = MaterialDidactico.objects.all().order_by('-fecha_creacion')[:5]
    
    proximas_tareas = []
    
    if request.user.tipo_usuario == 'alumno':
        cursos_inscritos_ids = Inscripcion.objects.filter(
            alumno=request.user,
            estado='activo'
        ).values_list('curso_id', flat=True)
        
        proximas_tareas = Tarea.objects.filter(
            curso_id__in=cursos_inscritos_ids,
            fecha_limite__gte=timezone.now(),
            activa=True
        ).order_by('fecha_limite')[:5]
        
    elif request.user.tipo_usuario == 'profesor':
        proximas_tareas = Tarea.objects.filter(
            curso__profesor=request.user,
            fecha_limite__gte=timezone.now(),
            activa=True
        ).order_by('fecha_limite')[:5]
    
    herramientas_destacadas = [
        {
            'nombre': 'Resolvedor Matemático',
            'url': 'actividades:resolver_directo',
            'icono': 'fa-calculator',
            'descripcion': 'Resuelve problemas matemáticos',
            'color': 'primary'
        },
        {
            'nombre': 'Chat con IA',
            'url': 'actividades:chat_ia',
            'icono': 'fa-robot',
            'descripcion': 'Conversa con el asistente educativo',
            'color': 'info'
        },
        {
            'nombre': 'Materiales Didácticos',
            'url': 'lista_materiales',
            'icono': 'fa-book',
            'descripcion': 'Gestiona tus materiales',
            'color': 'success'
        },
        {
            'nombre': 'Ejercicios',
            'url': 'lista_ejercicios',
            'icono': 'fa-pencil-alt',
            'descripcion': 'Realiza ejercicios prácticos',
            'color': 'warning'
        },
        {
            'nombre': 'Tareas',
            'url': 'lista_tareas',
            'icono': 'fa-tasks',
            'descripcion': 'Gestiona tus tareas',
            'color': 'danger'
        },
    ]
    
    context = {
        'titulo': 'Dashboard de Actividades',
        'ejercicios_resueltos': ejercicios_resueltos,
        'tareas_entregadas': tareas_entregadas,
        'ultimos_materiales': ultimos_materiales,
        'proximas_tareas': proximas_tareas,
        'herramientas_destacadas': herramientas_destacadas,
        'es_profesor': request.user.tipo_usuario == 'profesor',
        'use_ai_explanations': USE_AI_EXPLANATIONS,
    }
    
    return render(request, 'actividades/dashboard_actividades.html', context)


# ========== MATERIALES DIDÁCTICOS ==========

@login_required
def lista_materiales(request):
    """Lista de materiales didácticos"""
    es_profesor = request.user.tipo_usuario == 'profesor'
    
    if es_profesor:
        materiales = MaterialDidactico.objects.filter(
            autor=request.user
        ).order_by('-fecha_creacion')
    else:
        try:
            cursos_estudiante_ids = Curso.objects.filter(
                inscripciones__alumno=request.user,
                inscripciones__estado='activo'
            ).values_list('id', flat=True)
            
            materiales = MaterialDidactico.objects.filter(
                curso_id__in=cursos_estudiante_ids
            ).order_by('-fecha_creacion')
        except Exception as e:
            materiales = MaterialDidactico.objects.filter(
                publico=True
            ).order_by('-fecha_creacion')
    
    context = {
        'titulo': 'Materiales Didácticos',
        'materiales': materiales,
        'es_profesor': es_profesor,
    }
    return render(request, 'actividades/lista_materiales.html', context)

 

@login_required
def crear_material(request):
    """Crear material didáctico manualmente"""
    if request.method == 'POST':
        form = MaterialDidacticoForm(request.POST, request.FILES)
        if form.is_valid():
            material = form.save(commit=False)
            material.autor = request.user
            material.save()
            messages.success(request, 'Material creado exitosamente')
            return redirect('lista_materiales')
    else:
        form = MaterialDidacticoForm()
    
    return render(request, 'actividades/crear_material.html', {
        'titulo': 'Crear Material Didáctico',
        'form': form,
    })


# ========== EJERCICIOS ==========

@login_required
def lista_ejercicios(request):
    """Lista de ejercicios disponibles"""
    ejercicios = Ejercicio.objects.all().order_by('-fecha_creacion')
    
    context = {
        'titulo': 'Ejercicios Disponibles',
        'ejercicios': ejercicios,
    }
    return render(request, 'actividades/lista_ejercicios.html', context)


@login_required
def crear_ejercicio(request):
    """Crear ejercicio manualmente"""
    if request.method == 'POST':
        form = EjercicioForm(request.POST)
        if form.is_valid():
            ejercicio = form.save(commit=False)
            ejercicio.autor = request.user
            ejercicio.save()
            messages.success(request, 'Ejercicio creado exitosamente')
            return redirect('lista_ejercicios')
    else:
        form = EjercicioForm()
    
    return render(request, 'actividades/crear_ejercicio.html', {
        'titulo': 'Crear Ejercicio',
        'form': form,
    })


@login_required
def generar_ejercicios(request):
    """Generar ejercicios"""
    if request.method == 'POST':
        form = EjercicioGenerarForm(request.POST)
        if form.is_valid():
            tema = form.cleaned_data['tema']
            cantidad = form.cleaned_data['cantidad']
            nivel = form.cleaned_data['nivel']
            
            ejercicios_generados = []
            for i in range(1, cantidad + 1):
                ejercicio = {
                    'titulo': f'Ejercicio {i} sobre {tema}',
                    'enunciado': f'Resuelve el siguiente problema de {tema} (nivel {nivel}):\nProblema {i}...',
                    'solucion': f'Solución del ejercicio {i}...',
                }
                ejercicios_generados.append(ejercicio)
            
            messages.success(request, f'{cantidad} ejercicios generados sobre "{tema}"')
            return render(request, 'actividades/generar_ejercicios.html', {
                'titulo': 'Ejercicios Generados',
                'form': form,
                'ejercicios_generados': ejercicios_generados,
                'tema': tema,
                'nivel': nivel,
            })
    else:
        form = EjercicioGenerarForm()
    
    return render(request, 'actividades/generar_ejercicios.html', {
        'titulo': 'Generar Ejercicios',
        'form': form,
    })


@login_required
def resolver_ejercicio(request, ejercicio_id=None):
    """Resolver un ejercicio específico"""
    if ejercicio_id:
        ejercicio = get_object_or_404(Ejercicio, id=ejercicio_id)
    else:
        ejercicio = Ejercicio.objects.order_by('?').first()
        if not ejercicio:
            messages.info(request, 'No hay ejercicios disponibles')
            return redirect('lista_ejercicios')
    
    if request.method == 'POST':
        form = RespuestaForm(request.POST)
        if form.is_valid():
            respuesta = form.save(commit=False)
            respuesta.ejercicio = ejercicio
            respuesta.alumno = request.user
            respuesta.save()
            
            messages.success(request, 'Respuesta enviada correctamente')
            
            return redirect('resolver_ejercicio', ejercicio_id=ejercicio.id)
    else:
        form = RespuestaForm()
    
    context = {
        'titulo': f'Resolver: {ejercicio.titulo}',
        'ejercicio': ejercicio,
        'form': form,
    }
    return render(request, 'actividades/resolver_ejercicio.html', context)


# ========== TAREAS ==========

@login_required
def lista_tareas(request):
    """Lista de tareas para el estudiante"""
    if request.user.tipo_usuario not in ['alumno', 'profesor']:
        messages.error(request, 'No tienes acceso a esta sección.')
        return redirect('core:dashboard_principal')
    
    cursos_inscritos = Inscripcion.objects.filter(
        alumno=request.user,
        estado='activo'
    ).values_list('curso_id', flat=True)
    
    tareas = Tarea.objects.filter(
        curso_id__in=cursos_inscritos,
        activa=True
    ).order_by('fecha_limite')
    
    entregadas_ids = EntregaTarea.objects.filter(
        alumno=request.user
    ).values_list('tarea_id', flat=True)
    
    for tarea in tareas:
        tarea.entregada = tarea.id in entregadas_ids
    
    context = {
        'titulo': 'Mis Tareas',
        'tareas': tareas,
        'now': timezone.now(),
    }
    return render(request, 'actividades/lista_tareas.html', context)


@login_required
def lista_tareas_profesor(request):
    """Lista de tareas para el profesor"""
    if request.user.tipo_usuario != 'profesor':
        messages.error(request, 'No tienes permiso para acceder a esta página.')
        return redirect('core:dashboard_principal')
    
    tareas = Tarea.objects.filter(
        curso__profesor=request.user
    ).order_by('-fecha_creacion')
    
    context = {
        'titulo': 'Tareas - Profesor',
        'tareas': tareas,
        'now': timezone.now(),
    }
    return render(request, 'actividades/lista_tareas_profesor.html', context)


@login_required
def crear_tarea(request):
    """Crear una nueva tarea"""
    if request.user.tipo_usuario != 'profesor':
        messages.error(request, 'Solo los profesores pueden crear tareas.')
        return redirect('core:dashboard_principal')
    
    if request.method == 'POST':
        form = TareaForm(request.POST)
        if form.is_valid():
            tarea = form.save(commit=False)
            tarea.profesor = request.user
            tarea.save()
            messages.success(request, 'Tarea creada exitosamente')
            return redirect('lista_tareas_profesor')
    else:
        form = TareaForm()
    
    return render(request, 'actividades/crear_tarea.html', {
        'titulo': 'Crear Tarea',
        'form': form,
    })


@login_required
def entregar_tarea(request, tarea_id):
    """Entregar una tarea"""
    tarea = get_object_or_404(Tarea, id=tarea_id)
    
    inscrito = Inscripcion.objects.filter(
        curso=tarea.curso,
        alumno=request.user,
        estado='activo'
    ).exists()
    
    if not inscrito:
        messages.error(request, 'No estás inscrito en este curso.')
        return redirect('lista_tareas')
    
    if request.method == 'POST':
        archivo = request.FILES.get('archivo')
        comentario = request.POST.get('comentario', '')
        
        if archivo:
            entrega = EntregaTarea(
                tarea=tarea,
                alumno=request.user,
                archivo=archivo,
                comentario=comentario
            )
            entrega.save()
            messages.success(request, 'Tarea entregada exitosamente')
            return redirect('lista_tareas')
        else:
            messages.error(request, 'Debes subir un archivo')
    
    return render(request, 'actividades/entregar_tarea.html', {
        'titulo': f'Entregar: {tarea.titulo}',
        'tarea': tarea,
    })


# ========== EXÁMENES ==========

@login_required
def lista_examenes(request):
    """Lista de exámenes para el estudiante"""
    cursos_inscritos = Inscripcion.objects.filter(
        alumno=request.user,
        estado='activo'
    ).values_list('curso_id', flat=True)
    
    examenes = Examen.objects.filter(
        curso_id__in=cursos_inscritos,
        fecha_fin__gte=timezone.now()
    ).order_by('fecha_inicio')
    
    realizados_ids = ResultadoExamen.objects.filter(
        alumno=request.user
    ).values_list('examen_id', flat=True)
    
    for examen in examenes:
        examen.realizado = examen.id in realizados_ids
    
    context = {
        'titulo': 'Mis Exámenes',
        'examenes': examenes,
        'now': timezone.now(),
    }
    return render(request, 'actividades/lista_examenes.html', context)


@login_required
def lista_examenes_profesor(request):
    """Lista de exámenes para el profesor"""
    if request.user.tipo_usuario != 'profesor':
        messages.error(request, 'No tienes permiso para acceder a esta página.')
        return redirect('core:dashboard_principal')
    
    examenes = Examen.objects.filter(
        curso__profesor=request.user
    ).order_by('-fecha_creacion')
    
    context = {
        'titulo': 'Exámenes - Profesor',
        'examenes': examenes,
    }
    return render(request, 'actividades/lista_examenes_profesor.html', context)

@login_required
def crear_examen(request):
    """Crear un nuevo examen"""
    if request.user.tipo_usuario != 'profesor':
        messages.error(request, 'Solo los profesores pueden crear exámenes.')
        return redirect('core:dashboard_principal')
    
    if request.method == 'POST':
        form = ExamenForm(request.POST)
        if form.is_valid():
            examen = form.save(commit=False)
            examen.profesor = request.user
            examen.save()
            messages.success(request, 'Examen creado exitosamente')
            # ✅ CORREGIDO: Redirección CON namespace
            return redirect('actividades/lista_examenes_profesor')
    else:
        form = ExamenForm()
    
    # ✅ CORREGIDO: Template SIN namespace (ruta de archivo)
    return render(request, 'actividades:crear_examen.html', {
        'titulo': 'Crear Examen',
        'form': form,
    })


@login_required
def realizar_examen(request, examen_id):
    """Realizar un examen"""
    examen = get_object_or_404(Examen, id=examen_id)
    
    inscrito = Inscripcion.objects.filter(
        curso=examen.curso,
        alumno=request.user,
        estado='activo'
    ).exists()
    
    if not inscrito:
        messages.error(request, 'No estás inscrito en este curso.')
        return redirect('lista_examenes')
    
    ahora = timezone.now()
    if ahora < examen.fecha_inicio:
        messages.error(request, 'El examen no ha comenzado')
        return redirect('lista_examenes')
    elif ahora > examen.fecha_fin:
        messages.error(request, 'El examen ha finalizado')
        return redirect('lista_examenes')
    
    if ResultadoExamen.objects.filter(examen=examen, alumno=request.user).exists():
        messages.info(request, 'Ya has realizado este examen')
        return redirect('lista_examenes')
    
    if request.method == 'POST':
        puntaje = random.randint(60, 100)
        
        resultado = ResultadoExamen(
            examen=examen,
            alumno=request.user,
            calificacion=puntaje,
            completado=True
        )
        resultado.save()
        
        messages.success(request, f'Examen completado. Puntaje: {puntaje}/100')
        return redirect('lista_examenes')
    
    context = {
        'titulo': f'Examen: {examen.titulo}',
        'examen': examen,
        'tiempo_restante': (examen.fecha_fin - ahora).total_seconds(),
    }
    return render(request, 'actividades/realizar_examen.html', context)


# ========== RESULTADOS Y PROGRESO ==========


# Añade esto a tu archivo actividades/views.py

@login_required
def resultados_examen(request, examen_id):
    """Muestra los resultados detallados de un examen específico"""
    if request.user.tipo_usuario != 'profesor':
        messages.error(request, 'No tienes permiso para ver esta página.')
        return redirect('dashboard_actividades')
    
    examen = get_object_or_404(Examen, id=examen_id)
    
    # Verificar que el examen pertenece al profesor
    if examen.curso.profesor != request.user:
        raise PermissionDenied("No tienes permiso para ver los resultados de este examen.")
    
    # Obtener todos los resultados de los alumnos para este examen
    resultados = ResultadoExamen.objects.filter(examen=examen).select_related('alumno')
    
    # Estadísticas
    promedio = resultados.aggregate(prom=Avg('calificacion'))['prom'] or 0
    aprobados = resultados.filter(calificacion__gte=11).count()
    reprobados = resultados.filter(calificacion__lt=11).count()
    
    context = {
        'titulo': f'Resultados: {examen.titulo}',
        'examen': examen,
        'resultados': resultados,
        'promedio': round(promedio, 1),
        'aprobados': aprobados,
        'reprobados': reprobados,
        'total_alumnos': resultados.count(),
    }
    return render(request, 'actividades/resultados_examen.html', context)


@login_required
def editar_examen(request, examen_id):
    """Editar un examen existente"""
    if request.user.tipo_usuario != 'profesor':
        messages.error(request, 'No tienes permiso para editar exámenes.')
        return redirect('dashboard_actividades')
    
    examen = get_object_or_404(Examen, id=examen_id)
    
    if examen.curso.profesor != request.user:
        raise PermissionDenied("No puedes editar exámenes de otros profesores.")
    
    if request.method == 'POST':
        form = ExamenForm(request.POST, instance=examen)
        if form.is_valid():
            form.save()
            messages.success(request, 'Examen actualizado exitosamente')
            return redirect('lista_examenes_profesor')
    else:
        form = ExamenForm(instance=examen)
    
    return render(request, 'actividades/editar_examen.html', {
        'titulo': f'Editar: {examen.titulo}',
        'form': form,
        'examen': examen,
    })


@login_required
def detalle_examen(request, examen_id):
    """Ver detalle de un examen"""
    examen = get_object_or_404(Examen, id=examen_id)
    
    # Si es profesor, verificar que sea su examen
    if request.user.tipo_usuario == 'profesor' and examen.curso.profesor != request.user:
        raise PermissionDenied("No tienes permiso para ver este examen.")
    
    # Si es alumno, verificar que esté inscrito
    if request.user.tipo_usuario == 'alumno':
        inscrito = Inscripcion.objects.filter(
            curso=examen.curso,
            alumno=request.user,
            estado='activo'
        ).exists()
        if not inscrito:
            raise PermissionDenied("No estás inscrito en este curso.")
    
    context = {
        'titulo': f'Examen: {examen.titulo}',
        'examen': examen,
        'es_profesor': request.user.tipo_usuario == 'profesor',
    }
    return render(request, 'actividades/detalle_examen.html', context)


# actividades/views.py - CORREGIDO
@login_required
def resultados_generales(request):
    """Resultados generales del estudiante"""
    from django.db.models import Avg, Max, Min, Count
    
    # CORREGIDO: Usar 'fecha_inicio' en lugar de 'fecha_realizacion'
    resultados_examenes = ResultadoExamen.objects.filter(
        alumno=request.user
    ).order_by('-fecha_inicio')  # ← Cambiado de fecha_realizacion a fecha_inicio
    
    respuestas = RespuestaAlumno.objects.filter(
        alumno=request.user
    ).order_by('-fecha_respuesta')
    
    # Estadísticas adicionales
    total_examenes = resultados_examenes.count()
    promedio_calificacion = resultados_examenes.aggregate(
        promedio=Avg('calificacion')
    )['promedio'] or 0
    
    # Exámenes aprobados (calificación >= 11 en escala 0-20, o 60% asumiendo 60%)
    # Ajusta según tu criterio
    aprobados = resultados_examenes.filter(calificacion__gte=11).count()
    reprobados = resultados_examenes.filter(calificacion__lt=11, calificacion__isnull=False).count()
    
    # Mejor y peor calificación
    mejor_calificacion = resultados_examenes.aggregate(
        max=Max('calificacion')
    )['max'] or 0
    
    peor_calificacion = resultados_examenes.aggregate(
        min=Min('calificacion')
    )['min'] or 0
    
    # Ejercicios correctos vs incorrectos
    ejercicios_correctos = respuestas.filter(es_correcta=True).count()
    ejercicios_incorrectos = respuestas.filter(es_correcta=False).count()
    total_ejercicios = ejercicios_correctos + ejercicios_incorrectos
    
    porcentaje_acierto = 0
    if total_ejercicios > 0:
        porcentaje_acierto = (ejercicios_correctos / total_ejercicios) * 100
    
    # Exámenes por rango de calificación
    excelentes = resultados_examenes.filter(calificacion__gte=18).count()
    muy_buenos = resultados_examenes.filter(calificacion__gte=15, calificacion__lt=18).count()
    buenos = resultados_examenes.filter(calificacion__gte=12, calificacion__lt=15).count()
    suficientes = resultados_examenes.filter(calificacion__gte=11, calificacion__lt=12).count()
    insuficientes = resultados_examenes.filter(calificacion__lt=11, calificacion__isnull=False).count()
    
    context = {
        'titulo': 'Mis Resultados',
        'resultados_examenes': resultados_examenes,
        'respuestas': respuestas[:20],  # Limitar a 20 respuestas recientes
        'total_examenes': total_examenes,
        'promedio_calificacion': round(promedio_calificacion, 1),
        'aprobados': aprobados,
        'reprobados': reprobados,
        'mejor_calificacion': mejor_calificacion,
        'peor_calificacion': peor_calificacion,
        'ejercicios_correctos': ejercicios_correctos,
        'ejercicios_incorrectos': ejercicios_incorrectos,
        'total_ejercicios': total_ejercicios,
        'porcentaje_acierto': round(porcentaje_acierto, 1),
        'excelentes': excelentes,
        'muy_buenos': muy_buenos,
        'buenos': buenos,
        'suficientes': suficientes,
        'insuficientes': insuficientes,
    }
    return render(request, 'actividades/resultados_generales.html', context)

@login_required
def perfil_progreso(request):
    """Perfil y progreso del estudiante"""
    from cursos.models import Inscripcion
    from actividades.models import Tarea, EntregaTarea, Examen, ResultadoExamen, RespuestaAlumno
    
    # Obtener cursos activos
    cursos_inscritos = Inscripcion.objects.filter(
        alumno=request.user,
        estado='activo'
    ).select_related('curso')
    
    cursos_activos = cursos_inscritos.count()
    
    # Progreso por curso
    progreso_cursos = []
    for inscripcion in cursos_inscritos:
        curso = inscripcion.curso
        total_tareas = Tarea.objects.filter(curso=curso).count()
        tareas_entregadas = EntregaTarea.objects.filter(
            tarea__curso=curso,
            alumno=request.user
        ).count()
        
        porcentaje = (tareas_entregadas / total_tareas * 100) if total_tareas > 0 else 0
        
        progreso_cursos.append({
            'curso': curso.nombre,
            'completadas': tareas_entregadas,
            'total': total_tareas,
            'porcentaje': round(porcentaje, 1)
        })
    
    # Estadísticas
    tareas_completadas = EntregaTarea.objects.filter(alumno=request.user).count()
    examenes_realizados = ResultadoExamen.objects.filter(alumno=request.user).count()
    
    # Promedio general
    promedio_examenes = ResultadoExamen.objects.filter(
        alumno=request.user
    ).aggregate(Avg('calificacion'))['calificacion__avg'] or 0
    
    # Actividades recientes
    actividades_recientes = []
    respuestas = RespuestaAlumno.objects.filter(
        alumno=request.user
    ).order_by('-fecha_respuesta')[:5]
    
    for resp in respuestas:
        actividades_recientes.append({
            'icono': 'fa-calculator',
            'color': 'primary',
            'descripcion': f'Ejercicio: {resp.ejercicio.titulo[:30]}...',
            'fecha': resp.fecha_respuesta
        })
    
    context = {
        'titulo': 'Mi Progreso',
        'cursos_activos': cursos_activos,
        'tareas_completadas': tareas_completadas,
        'examenes_realizados': examenes_realizados,
        'promedio_general': round(promedio_examenes, 1),
        'progreso_cursos': progreso_cursos,
        'actividades_recientes': actividades_recientes,
        'competencias': [],  # Puedes agregar competencias después
    }
    
    return render(request, 'actividades/perfil_progreso.html', context)


# ========== AYUDA ==========

@login_required
def ayuda_actividades(request):
    """Página de ayuda"""
    return render(request, 'actividades/ayuda.html', {
        'titulo': 'Ayuda - Actividades'
    })