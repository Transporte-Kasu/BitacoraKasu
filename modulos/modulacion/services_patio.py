import logging
import requests
from django.conf import settings

logger = logging.getLogger('modulos.modulacion')


class PatioEsperanzaError(Exception):
    pass


def enviar_contenedor_patio_esperanza(modulacion):
    """
    Envía un contenedor modulado a Proyecto Patio Esperanza mediante su API REST.
    Endpoint: POST /api/v1/contenedores
    """
    base_url = settings.PATIO_ESPERANZA_URL.rstrip('/')
    url = f"{base_url}/api/v1/contenedores"
    token = settings.PATIO_ESPERANZA_TOKEN
    patio_id = settings.PATIO_ESPERANZA_DEFAULT_PATIO_ID

    if not token or not patio_id:
        raise PatioEsperanzaError("Falta configurar PATIO_ESPERANZA_TOKEN o PATIO_ESPERANZA_DEFAULT_PATIO_ID en settings.")

    tipo_cont = 'lleno'
    tamano_cont = '40'
    tipo_str = str(modulacion.tipo_contenedor or '').upper()
    if '20' in tipo_str:
        tamano_cont = '20'
    elif '45' in tipo_str:
        tamano_cont = '45'
    else:
        tamano_cont = '40'

    peso_kg = int(float(modulacion.peso_toneladas or 0) * 1000)

    payload = {
        "numero_contenedor": modulacion.contenedor,
        "tipo": tipo_cont,
        "tamano": tamano_cont,
        "patio_id": patio_id,
        "peso_kg": peso_kg,
        "sellos": modulacion.observaciones or None,
    }

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    try:
        response = requests.post(url, json=payload, headers=headers, timeout=10)
        if response.status_code not in (200, 201):
            raise PatioEsperanzaError(f"Error Patio Esperanza ({response.status_code}): {response.text}")
        return response.json()
    except requests.RequestException as exc:
        raise PatioEsperanzaError(f"Error de red al conectar con Patio Esperanza: {exc}")
