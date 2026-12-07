from django.test import TestCase
from django.db import IntegrityError
from modulos.operadores.models import Operador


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
