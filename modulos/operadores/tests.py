from django.test import TestCase
from django.db import IntegrityError
from modulos.operadores.models import Operador
from modulos.operadores.forms import OperadorForm


class OperadorGafeteUnicoTests(TestCase):
    def test_gafete_unico_normalization(self):
        op = Operador.objects.create(
            nombre='Juan Test',
            tipo='LOCAL',
            gafete_unico='  gafete-123  abc!  '
        )
        self.assertEqual(op.gafete_unico, 'GAFETE-123ABC')

    def test_gafete_unico_unique_constraint(self):
        Operador.objects.create(
            nombre='Juan 1',
            tipo='LOCAL',
            gafete_unico='GAF-001'
        )
        with self.assertRaises(IntegrityError):
            Operador.objects.create(
                nombre='Juan 2',
                tipo='LOCAL',
                gafete_unico='GAF-001'
            )

    def test_gafete_unico_empty_allows_multiple(self):
        Operador.objects.create(
            nombre='Juan 1',
            tipo='LOCAL',
            gafete_unico=''
        )
        op2 = Operador.objects.create(
            nombre='Juan 2',
            tipo='LOCAL',
            gafete_unico=''
        )
        self.assertEqual(op2.gafete_unico, '')


class OperadorFormTests(TestCase):
    """Tests for OperadorForm validation of gafete_unico field"""

    def test_clean_gafete_unico_normalization(self):
        """Test that gafete_unico is normalized (strip, upper, remove spaces)"""
        form = OperadorForm(data={
            'nombre': 'Juan Test',
            'tipo': 'LOCAL',
            'activo': True,
            'gafete_unico': '  gafete-123  abc  ',
        })
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['gafete_unico'], 'GAFETE-123ABC')

    def test_clean_gafete_unico_invalid_chars(self):
        """Test that invalid characters raise ValidationError"""
        form = OperadorForm(data={
            'nombre': 'Juan Test',
            'tipo': 'LOCAL',
            'activo': True,
            'gafete_unico': 'GAF@ETE#123$',
        })
        self.assertFalse(form.is_valid())
        self.assertIn('gafete_unico', form.errors)
        self.assertIn('letras, números y guiones', str(form.errors['gafete_unico']))

    def test_clean_gafete_unico_max_length(self):
        """Test that max length (24) is enforced"""
        form = OperadorForm(data={
            'nombre': 'Juan Test',
            'tipo': 'LOCAL',
            'activo': True,
            'gafete_unico': 'A' * 25,
        })
        self.assertFalse(form.is_valid())
        self.assertIn('gafete_unico', form.errors)

    def test_clean_gafete_unico_duplicate_raises_friendly_error(self):
        """Test that duplicate gafete_unico raises a friendly error message with operador name"""
        Operador.objects.create(
            nombre='Juan 1',
            tipo='LOCAL',
            gafete_unico='GAF-001'
        )
        form = OperadorForm(data={
            'nombre': 'Juan 2',
            'tipo': 'LOCAL',
            'activo': True,
            'gafete_unico': 'GAF-001'
        })
        self.assertFalse(form.is_valid())
        self.assertIn('gafete_unico', form.errors)
        error_msg = str(form.errors['gafete_unico'])
        self.assertIn('ya está asignado', error_msg)
        self.assertIn('Juan 1', error_msg)

    def test_clean_gafete_unico_empty_allows_multiple(self):
        """Test that empty gafete_unico allows multiple operadores"""
        Operador.objects.create(
            nombre='Juan 1',
            tipo='LOCAL',
            gafete_unico=''
        )
        form = OperadorForm(data={
            'nombre': 'Juan 2',
            'tipo': 'LOCAL',
            'activo': True,
            'gafete_unico': ''
        })
        self.assertTrue(form.is_valid())

    def test_clean_gafete_unico_widget_placeholder(self):
        """Test that widget has the expected placeholder and max_length"""
        form = OperadorForm()
        widget = form.fields['gafete_unico'].widget
        self.assertEqual(widget.attrs.get('maxlength'), '24')
        self.assertIn('GAF_CRUCE', widget.attrs.get('placeholder', ''))
