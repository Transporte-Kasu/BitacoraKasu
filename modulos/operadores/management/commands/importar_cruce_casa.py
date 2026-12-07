"""
Comando de Django para importar tags de cruce (unidades) y gafetes únicos (operadores) desde un archivo CSV (CASA).
Ubicación: modulos/operadores/management/commands/importar_cruce_casa.py
"""

import csv
import os
import re
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from modulos.unidades.models import Unidad
from modulos.operadores.models import Operador


class Command(BaseCommand):
    help = 'Importa TAG_CRUCE para unidades y GAF_CRUCE para operadores desde un archivo CSV'

    def add_arguments(self, parser):
        parser.add_argument(
            'csv_file',
            type=str,
            help='Ruta al archivo CSV con los datos de cruce (CASA)'
        )

    def _normalize_tag(self, val):
        if not val:
            return ''
        val = str(val).strip().upper()
        val = re.sub(r'\s+', '', val)
        val = re.sub(r'[^A-Z0-9\-]', '', val)
        return val

    def handle(self, *args, **options):
        csv_file = options['csv_file']

        if not os.path.exists(csv_file):
            raise CommandError(f'El archivo "{csv_file}" no existe')

        unidades_updated = 0
        unidades_not_found = 0
        unidades_duplicate = 0

        operadores_updated = 0
        operadores_not_found = 0
        operadores_duplicate = 0

        errors_count = 0

        self.stdout.write(self.style.WARNING(f'Importando datos de cruce desde: {csv_file}'))

        try:
            with open(csv_file, 'r', encoding='utf-8') as file:
                reader = csv.DictReader(file)

                with transaction.atomic():
                    for row_num, row in enumerate(reader, start=2):
                        try:
                            # Normalizar claves de la fila a minúsculas y limpiar valores
                            row_lower = {k.strip().lower(): (v.strip() if v else '') for k, v in row.items() if k}

                            # Comprobar si es registro de Unidad
                            numero_economico = (
                                row_lower.get('numero_economico') or
                                row_lower.get('numero') or
                                row_lower.get('eco') or
                                ''
                            )
                            tag_raw = (
                                row_lower.get('tag_cruce') or
                                row_lower.get('tag') or
                                ''
                            )

                            # Comprobar si es registro de Operador
                            nombre = (
                                row_lower.get('nombre') or
                                row_lower.get('nombre_completo') or
                                row_lower.get('operador') or
                                ''
                            )
                            gafete_raw = (
                                row_lower.get('gafete_unico') or
                                row_lower.get('gaf_cruce') or
                                row_lower.get('gafete') or
                                ''
                            )

                            processed = False

                            if numero_economico:
                                processed = True
                                unidad = Unidad.objects.filter(numero_economico__iexact=numero_economico).first()
                                if not unidad:
                                    unidades_not_found += 1
                                    self.stdout.write(
                                        self.style.WARNING(f'Fila {row_num}: Unidad "{numero_economico}" no encontrada.')
                                    )
                                else:
                                    normalized_tag = self._normalize_tag(tag_raw)
                                    if normalized_tag:
                                        # Verificar duplicado en otra unidad
                                        dup = Unidad.objects.filter(tag_cruce=normalized_tag).exclude(pk=unidad.pk).first()
                                        if dup:
                                            unidades_duplicate += 1
                                            self.stdout.write(
                                                self.style.ERROR(
                                                    f'Fila {row_num}: TAG de cruce "{normalized_tag}" ya está asignado a la unidad {dup.numero_economico}.'
                                                )
                                            )
                                            continue

                                    unidad.tag_cruce = tag_raw
                                    unidad.save()
                                    unidades_updated += 1
                                    self.stdout.write(
                                        self.style.SUCCESS(f'Fila {row_num}: Unidad {unidad.numero_economico} actualizada con TAG "{unidad.tag_cruce}".')
                                    )

                            if nombre:
                                processed = True
                                operador = Operador.objects.filter(nombre__iexact=nombre).first()
                                if not operador:
                                    operadores_not_found += 1
                                    self.stdout.write(
                                        self.style.WARNING(f'Fila {row_num}: Operador "{nombre}" no encontrado.')
                                    )
                                else:
                                    normalized_gafete = self._normalize_tag(gafete_raw)
                                    if normalized_gafete:
                                        # Verificar duplicado en otro operador
                                        dup = Operador.objects.filter(gafete_unico=normalized_gafete).exclude(pk=operador.pk).first()
                                        if dup:
                                            operadores_duplicate += 1
                                            self.stdout.write(
                                                self.style.ERROR(
                                                    f'Fila {row_num}: Gafete único "{normalized_gafete}" ya está asignado al operador {dup.nombre}.'
                                                )
                                            )
                                            continue

                                    operador.gafete_unico = gafete_raw
                                    operador.save()
                                    operadores_updated += 1
                                    self.stdout.write(
                                        self.style.SUCCESS(f'Fila {row_num}: Operador {operador.nombre} actualizado con gafete "{operador.gafete_unico}".')
                                    )

                            if not processed:
                                errors_count += 1
                                self.stdout.write(
                                    self.style.WARNING(f'Fila {row_num}: Fila sin datos válidos de unidad o operador.')
                                )

                        except Exception as e:
                            errors_count += 1
                            self.stdout.write(
                                self.style.ERROR(f'Fila {row_num}: Error - {str(e)}')
                            )

            # Resumen final
            self.stdout.write('\n' + '='*60)
            self.stdout.write(self.style.SUCCESS('RESUMEN DE IMPORTACIÓN CRUCE CASA'))
            self.stdout.write('='*60)
            self.stdout.write(f'Unidades actualizadas:    {unidades_updated}')
            self.stdout.write(f'Unidades no encontradas:  {unidades_not_found}')
            self.stdout.write(f'Unidades duplicadas:      {unidades_duplicate}')
            self.stdout.write(f'Operadores actualizados:  {operadores_updated}')
            self.stdout.write(f'Operadores no encontrados:{operadores_not_found}')
            self.stdout.write(f'Operadores duplicados:    {operadores_duplicate}')
            self.stdout.write(f'Errores generales:        {errors_count}')
            self.stdout.write('='*60)

        except Exception as e:
            raise CommandError(f'Error al procesar el archivo CSV: {str(e)}')
