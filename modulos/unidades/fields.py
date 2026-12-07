import re

from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models

validar_formato_cruce = RegexValidator(
    r'^[A-Z0-9-]+$',
    'Solo se permiten letras, números y guiones.',
)


def normalizar_codigo_cruce(valor):
    """Mayúsculas y sin espacios. No borra otros caracteres: esos se rechazan."""
    if not valor:
        return ''
    return re.sub(r'\s+', '', str(valor)).upper()


def codigo_cruce_valido(valor):
    """Normaliza y valida un valor de carga masiva. Lanza ValidationError si no sirve."""
    valor = normalizar_codigo_cruce(valor)
    if valor:
        validar_formato_cruce(valor)
        if len(valor) > 24:
            raise ValidationError('Máximo 24 caracteres.')
    return valor


class CodigoCruceField(models.CharField):
    """
    Identificador de cruce de CASA (GAF_CRUCE / TAG_CRUCE).
    Normaliza en to_python (antes de validadores y restricciones de full_clean)
    y en pre_save (para guardados que no pasan por full_clean).
    """
    default_validators = [validar_formato_cruce]

    def to_python(self, value):
        return normalizar_codigo_cruce(super().to_python(value))

    def pre_save(self, model_instance, add):
        valor = normalizar_codigo_cruce(getattr(model_instance, self.attname))
        setattr(model_instance, self.attname, valor)
        return valor
