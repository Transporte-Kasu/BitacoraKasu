from django.test import TestCase
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.forms import modelform_factory
from modulos.operadores.models import Operador
from modulos.operadores.forms import OperadorForm
from modulos.unidades.models import Unidad


class OperadorGafeteUnicoTests(TestCase):
    def test_gafete_unico_normalization(self):
        op = Operador.objects.create(
            nombre='Juan Test',
            tipo='LOCAL',
            gafete_unico='  gafete-123  abc  '
        )
        self.assertEqual(op.gafete_unico, 'GAFETE-123ABC')

    def test_save_no_borra_caracteres_invalidos(self):
        # save() solo normaliza; los caracteres inválidos los rechaza full_clean
        op = Operador(nombre='Juan Test', tipo='LOCAL', gafete_unico='ab_12')
        with self.assertRaises(ValidationError) as ctx:
            op.full_clean()
        self.assertIn('gafete_unico', ctx.exception.message_dict)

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
        self.assertEqual(form.save().gafete_unico, 'GAFETE-123ABC')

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


class LoadOperadoresCommandTests(TestCase):
    def test_load_operadores_with_gaf_cruce(self):
        import tempfile
        from django.core.management import call_command
        from io import StringIO
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write("nombre,tipo,licencia,telefono,email,activo,GAF_CRUCE\n")
            f.write("Operador Test 1,LOCAL,LIC123,5551234567,test@example.com,TRUE,GAF-TEST-1\n")
            temp_path = f.name
        try:
            out = StringIO()
            call_command('load_operadores', temp_path, stdout=out)
            op = Operador.objects.get(nombre='Operador Test 1')
            self.assertEqual(op.gafete_unico, 'GAF-TEST-1')
        finally:
            import os
            os.unlink(temp_path)


class ImportarCruceCasaCommandTests(TestCase):
    def test_importar_cruce_casa_command(self):
        import tempfile
        from django.core.management import call_command
        from io import StringIO
        from decimal import Decimal
        op = Operador.objects.create(nombre='Juan Perez', tipo='LOCAL')
        u = Unidad.objects.create(
            numero_economico='ECO-999',
            placa='PL-999',
            tipo='LOCAL',
            año=2021,
            capacidad_combustible=Decimal('200.00'),
            rendimiento_esperado=Decimal('3.00')
        )
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write("numero_economico,TAG_CRUCE,nombre,GAF_CRUCE\n")
            f.write("ECO-999,TAG-NEW-1,, \n")
            f.write(",,Juan Perez,GAF-NEW-2\n")
            temp_path = f.name
        try:
            out = StringIO()
            call_command('importar_cruce_casa', temp_path, stdout=out)
            u.refresh_from_db()
            op.refresh_from_db()
            self.assertEqual(u.tag_cruce, 'TAG-NEW-1')
            self.assertEqual(op.gafete_unico, 'GAF-NEW-2')
        finally:
            import os
            os.unlink(temp_path)

    def test_importar_cruce_casa_duplicate_and_not_found(self):
        import tempfile
        from django.core.management import call_command
        from io import StringIO
        from decimal import Decimal
        Unidad.objects.create(
            numero_economico='ECO-1',
            placa='PL-1',
            tipo='LOCAL',
            año=2020,
            capacidad_combustible=Decimal('200.00'),
            rendimiento_esperado=Decimal('3.00'),
            tag_cruce='TAG-EXIST'
        )
        Unidad.objects.create(
            numero_economico='ECO-2',
            placa='PL-2',
            tipo='LOCAL',
            año=2020,
            capacidad_combustible=Decimal('200.00'),
            rendimiento_esperado=Decimal('3.00')
        )
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write("numero_economico,TAG_CRUCE\n")
            f.write("ECO-NOTFOUND,TAG-X\n")
            f.write("ECO-2,TAG-EXIST\n")
            temp_path = f.name
        try:
            out = StringIO()
            call_command('importar_cruce_casa', temp_path, stdout=out)
            output = out.getvalue()
            self.assertIn('no encontrada', output)
            self.assertIn('ya está asignado', output)
        finally:
            import os
            os.unlink(temp_path)



class OperadorAdminFormTests(TestCase):
    """El admin usa un ModelForm sin clean_gafete_unico: todo lo valida el modelo."""

    def _form(self, gafete):
        Form = modelform_factory(Operador, fields=['nombre', 'tipo', 'activo', 'gafete_unico'])
        return Form(data={'nombre': 'Juan 2', 'tipo': 'LOCAL', 'activo': True, 'gafete_unico': gafete})

    def test_duplicado_sin_normalizar_da_error_y_no_500(self):
        Operador.objects.create(nombre='Juan 1', tipo='LOCAL', gafete_unico='GAF001')
        form = self._form('gaf 001')
        self.assertFalse(form.is_valid())
        self.assertIn('ya está asignado a Juan 1', str(form.errors['gafete_unico']))

    def test_caracteres_invalidos_se_rechazan(self):
        form = self._form('ab_12')
        self.assertFalse(form.is_valid())
        self.assertIn('letras, números y guiones', str(form.errors['gafete_unico']))


def _csv(contenido):
    import tempfile
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
        f.write(contenido)
        return f.name


class CargasNoBorranCruceTests(TestCase):
    def test_load_operadores_update_sin_columna_conserva_gafete(self):
        import os
        from io import StringIO
        from django.core.management import call_command
        Operador.objects.create(nombre='Juan Perez', tipo='LOCAL', gafete_unico='GAF-1')
        path = _csv("nombre,tipo,licencia,telefono,email,activo\nJuan Perez,LOCAL,LIC9,5551234567,,TRUE\n")
        try:
            call_command('load_operadores', path, update=True, stdout=StringIO())
        finally:
            os.unlink(path)
        op = Operador.objects.get(nombre='Juan Perez')
        self.assertEqual(op.licencia, 'LIC9')
        self.assertEqual(op.gafete_unico, 'GAF-1')

    def test_load_operadores_fila_con_error_no_descarta_las_demas(self):
        import os
        from io import StringIO
        from django.core.management import call_command
        Operador.objects.create(nombre='Existente', tipo='LOCAL', gafete_unico='GAF-1')
        path = _csv(
            "nombre,tipo,activo,GAF_CRUCE\n"
            "Duplicado,LOCAL,TRUE,GAF-1\n"
            "Nuevo,LOCAL,TRUE,GAF-2\n"
        )
        try:
            out = StringIO()
            call_command('load_operadores', path, stdout=out)
        finally:
            os.unlink(path)
        self.assertFalse(Operador.objects.filter(nombre='Duplicado').exists())
        self.assertEqual(Operador.objects.get(nombre='Nuevo').gafete_unico, 'GAF-2')

    def test_importar_cruce_casa_celda_vacia_conserva_valor(self):
        import os
        from io import StringIO
        from django.core.management import call_command
        Operador.objects.create(nombre='Juan Perez', tipo='LOCAL', gafete_unico='GAF-1')
        path = _csv("nombre,GAF_CRUCE\nJuan Perez,\n")
        try:
            call_command('importar_cruce_casa', path, stdout=StringIO())
        finally:
            os.unlink(path)
        self.assertEqual(Operador.objects.get(nombre='Juan Perez').gafete_unico, 'GAF-1')

    def test_importar_cruce_casa_rechaza_invalidos_sin_recortarlos(self):
        import os
        from io import StringIO
        from django.core.management import call_command
        Operador.objects.create(nombre='Juan Perez', tipo='LOCAL')
        path = _csv("nombre,GAF_CRUCE\nJuan Perez,AB_12\n")
        try:
            out = StringIO()
            call_command('importar_cruce_casa', path, stdout=out)
        finally:
            os.unlink(path)
        self.assertEqual(Operador.objects.get(nombre='Juan Perez').gafete_unico, '')
        self.assertIn('Valor inválido', out.getvalue())
