# Integración Bitácora Kasu Modulación con Proyecto Patio Esperanza Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Conectar el módulo de modulación en Bitácora Kasu con el API de Proyecto Patio Esperanza para enviar contenedores automáticamente al hacer clic en "Enviar a Patio Esperanza".

**Architecture:** Crear `modulos/modulacion/services_patio.py` para realizar la petición HTTP POST autenticada con Bearer Token a Proyecto Patio Esperanza (`/api/v1/contenedores`). Actualizar settings, vista `enviar_a_patio_esperanza`, y añadir pruebas unitarias con mock de `requests.post`.

**Tech Stack:** Python 3.14, Django 5.2.7, requests, pytest/TestCase

## Global Constraints
- No emojis, no markdown art. Plain hyphens and straight quotes.
- Spanish language for comments/UI as per project rules.
- Test coverage for success and failure cases.

---

### Task 1: Add Settings and Config for Patio Esperanza

**Files:**
- Modify: `BitacoraKasu/config/settings.py:290-297`

**Interfaces:**
- Produces: `PATIO_ESPERANZA_URL`, `PATIO_ESPERANZA_TOKEN`, `PATIO_ESPERANZA_DEFAULT_PATIO_ID` settings.

- [ ] **Step 1: Add settings to `config/settings.py`**

```python
# ---------------------------------------------------------------------------
# Proyecto Patio Esperanza — Integración de modulación
# ---------------------------------------------------------------------------
PATIO_ESPERANZA_URL = env.str('PATIO_ESPERANZA_URL', default='http://localhost:8001')
PATIO_ESPERANZA_TOKEN = env.str('PATIO_ESPERANZA_TOKEN', default='')
PATIO_ESPERANZA_DEFAULT_PATIO_ID = env.str('PATIO_ESPERANZA_DEFAULT_PATIO_ID', default='')
```

- [ ] **Step 2: Commit changes**

```bash
git add config/settings.py
git commit -m "feat(modulacion): add patio esperanza settings"
```

---

### Task 2: Create Patio Esperanza Service (`services_patio.py`)

**Files:**
- Create: `BitacoraKasu/modulos/modulacion/services_patio.py`
- Test: `BitacoraKasu/modulos/modulacion/tests.py`

**Interfaces:**
- Consumes: `Modulacion` model instance, `settings.PATIO_ESPERANZA_URL`, `settings.PATIO_ESPERANZA_TOKEN`, `settings.PATIO_ESPERANZA_DEFAULT_PATIO_ID`
- Produces: `enviar_contenedor_patio_esperanza(modulacion)` function returning dict or raising Exception on error.

- [ ] **Step 1: Create `services_patio.py`**

```python
import logging
import requests
from django.conf import settings

logger = class_logger = logging.getLogger('modulos.modulacion')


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

    # Mapeo de tipo de contenedor y tamaño (ej: '40HC' -> tipo='SECO', tamano='40' o similar según esquema de Patio Esperanza)
    # Segun esquemas de Patio Esperanza: tipo ('LLENO'/'VACIO'), tamano ('20'/'40'/'45')
    tipo_cont = 'LLENO' # Por defecto en importacion/modulacion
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
```

- [ ] **Step 2: Commit `services_patio.py`**

```bash
git add modulos/modulacion/services_patio.py
git commit -m "feat(modulacion): add servicios_patio.py for Patio Esperanza integration"
```

---

### Task 3: Update `enviar_a_patio_esperanza` View and Tests

**Files:**
- Modify: `BitacoraKasu/modulos/modulacion/views.py:348-359`
- Modify: `BitacoraKasu/modulos/modulacion/tests.py`

**Interfaces:**
- Consumes: `enviar_contenedor_patio_esperanza` from `.services_patio`

- [ ] **Step 1: Update view `enviar_a_patio_esperanza` in `modulos/modulacion/views.py`**

```python
@login_required
@require_POST
def enviar_a_patio_esperanza(request, pk):
    modulacion = get_object_or_404(Modulacion, pk=pk)
    try:
        enviar_contenedor_patio_esperanza(modulacion)
        modulacion.transicionar('EN_PATIO_ESPERANZA', usuario=request.user)
    except (PatioEsperanzaError, TransicionInvalida) as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, f'Modulación {modulacion.folio} enviada exitosamente al Patio Esperanza.')
    return redirect(reverse('modulacion:detail', kwargs={'pk': modulacion.pk}))
```

- [ ] **Step 2: Add unit tests for Patio Esperanza integration in `tests.py`**

```python
    @patch('modulos.modulacion.services_patio.requests.post')
    def test_enviar_a_patio_esperanza_exitoso(self, mock_post):
        mock_post.return_value.status_code = 201
        mock_post.return_value.json.return_value = {'id': 'some-uuid'}
        
        with self.settings(PATIO_ESPERANZA_TOKEN='test-token', PATIO_ESPERANZA_DEFAULT_PATIO_ID='123e4567-e89b-12d3-a456-426614174000'):
            url = reverse('modulacion:enviar_a_patio_esperanza', kwargs={'pk': self.modulacion.pk})
            response = self.client.post(url)
            self.assertEqual(response.status_code, 302)
            self.modulacion.refresh_from_db()
            self.assertEqual(self.modulacion.estado, 'EN_PATIO_ESPERANZA')
            self.assertIsNotNone(self.modulacion.fecha_patio_esperanza)
```

- [ ] **Step 3: Run tests**

```bash
python manage.py test modulos.modulacion
```

- [ ] **Step 4: Commit changes**

```bash
git add modulos/modulacion/views.py modulos/modulacion/tests.py
git commit -m "feat(modulacion): integrate enviar_a_patio_esperanza view with Patio Esperanza API and tests"
```
