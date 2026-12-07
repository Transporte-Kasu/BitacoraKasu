# Gafete Único (GAF_CRUCE) en operadores y TAG de cruce (TAG_CRUCE) en tractocamiones

Fecha: 2026-12-07
Estado: propuesto, con preguntas abiertas al final
Specs relacionados:
- `docs/superpowers/specs/2026-11-24-integracion-patio-esperanza-v2-design.md` (punto 7, eventos a HAL9MIL)

## Objetivo

Guardar en Kasu los dos identificadores de cruce que usa el sistema CASA:

| Campo CASA | Tipo CASA | Dónde vive en Kasu |
| --- | --- | --- |
| `GAF_CRUCE` | VARCHAR(24) | `Operador.gafete_unico` |
| `TAG_CRUCE` | VARCHAR(24) | `Unidad.tag_cruce` |

`Unidad` representa solo tractocamiones (cajas secas, dollys y equipos viven en sus propias
apps: `caja_seca`, `dollys`, `equipos`), así que el TAG va directo en `Unidad` sin
distinguir tipo.

## Estado actual (verificado en el código)

- `Operador` (`modulos/operadores/models.py`) tiene `licencia`, `telefono`, `email`; nada de
  cruce.
- `Unidad` (`modulos/unidades/models.py`) tiene `numero_economico`, `placa`; nada de cruce.
- Hoy los datos de transporte salen a terceros solo como nombre del operador, número
  económico y placa: programa de despacho (`mensajes_whatsapp._bloque_maniobra`,
  `reportes._linea_unidad`) y, a futuro, `transporte` en el payload a Esperanza y
  `extraccion.asignada` a HAL9MIL (spec v2).

## Decisiones propuestas

### 1. Modelos

```python
# modulos/operadores/models.py, sección "Documentación"
gafete_unico = models.CharField(
    max_length=24,
    blank=True,
    verbose_name="Gafete Único (GAF_CRUCE)",
    help_text="Tal como está registrado en CASA",
)

# modulos/unidades/models.py, sección "Identificación"
tag_cruce = models.CharField(
    max_length=24,
    blank=True,
    verbose_name="TAG de cruce (TAG_CRUCE)",
    help_text="Tal como está registrado en CASA",
)
```

- `blank=True` y default `''` (no `null`): los registros existentes quedan vacíos y no se
  obliga a capturarlo para guardar.
- Unicidad solo cuando no está vacío, con `UniqueConstraint(fields=[...],
  condition=~Q(<campo>=''), name=...)` en cada `Meta`. Dos operadores no pueden traer el
  mismo gafete ni dos tractos el mismo TAG.
- `max_length=24` igual que CASA para que nunca se mande un valor que CASA trunque.

### 2. Normalización y validación (formularios)

En `OperadorForm.clean_gafete_unico` y `UnidadForm.clean_tag_cruce`:

- `strip()` y `upper()`; espacios internos se eliminan.
- Solo `A-Z`, `0-9` y `-` (ver pregunta abierta sobre el formato exacto).
- Si ya existe en otro registro: error "Este gafete ya está asignado a {operador}" /
  "Este TAG ya está asignado a la unidad {numero_economico}", en lugar del error genérico
  de la constraint.

La misma normalización se aplica en `save()` del modelo para que admin, carga masiva y API
no guarden variantes con minúsculas o espacios.

### 3. Pantallas

| Pantalla | Cambio |
| --- | --- |
| `operador_form.html` | Campo en la sección de documentación, junto a `licencia`, `maxlength=24`, placeholder "GAF_CRUCE de CASA" |
| `unidad_form.html` | Campo en la sección de identificación, junto a `placa`, `maxlength=24` |
| `operador_detail.html` / `unidad_detail.html` | Se muestra el valor o "Sin capturar" en gris |
| `operador_list.html` / `unidad_list.html` | El buscador también busca por gafete / TAG; badge "Sin gafete" / "Sin TAG" en activos que no lo tienen |
| Admin | `list_display` y `search_fields` incluyen el campo |

### 4. Uso en integraciones

- **HAL9MIL** (`extraccion.asignada`, spec v2 punto 7): el bloque `transporte` agrega
  `gaf_cruce` (`operador.gafete_unico`) y `tag_cruce` (`unidad.tag_cruce`), con los nombres
  de CASA para que HAL9MIL los pase al AVC sin traducir.
- **Patio Esperanza**: no se envía en esta fase (ver preguntas).
- **Programa de despacho**: no cambia en esta fase.
- Al pasar una modulación a `ASIGNADO` con destino que requiera cruce, si el operador o la
  unidad no tienen el dato se muestra una advertencia (no bloquea).

### 5. Carga inicial

- `load_operadores` y `load_unidades` aceptan columnas opcionales `GAF_CRUCE` y `TAG_CRUCE`.
- Comando nuevo `importar_cruce_casa <archivo.csv>`: columnas `numero_economico,TAG_CRUCE`
  o `nombre,GAF_CRUCE`; actualiza solo el campo de cruce, reporta los que no encontró y los
  duplicados. Sirve para poblar desde un export de CASA sin capturar a mano.

### 6. Migraciones

- `operadores/00XX_operador_gafete_unico.py`: `AddField` + `AddConstraint`.
- `unidades/00XX_unidad_tag_cruce.py`: `AddField` + `AddConstraint`.
- Sin migración de datos.

## Fuera de alcance

- Sincronización automática con CASA (lectura directa o API).
- Historial de cambios de gafete/TAG y copia del valor en cada `Modulacion`.
- Vigencia del gafete.

## Pruebas

- Guardar operador y unidad con y sin el campo.
- `" ab-12 34 "` se guarda como `"AB-1234"`.
- Valor de 25 caracteres rechazado por el formulario.
- Duplicado rechazado con el mensaje que nombra al otro registro; dos vacíos sí se permiten.
- Buscador de listas encuentra por gafete y por TAG.
- `importar_cruce_casa` actualiza, reporta no encontrados y no pisa duplicados.
- Payload `extraccion.asignada` incluye `gaf_cruce` y `tag_cruce` (cuando exista esa bandeja).

## Preguntas abiertas

- [ ] **Dirección del dato**: ¿Kasu captura el gafete y el TAG y se los pasa a CASA (vía
  HAL9MIL), o CASA ya los tiene y Kasu solo debe leerlos? La propuesta asume que se capturan
  en Kasu y se envían.
- [ ] **Formato**: ¿qué caracteres admite cada uno en CASA? ¿Tiene longitud fija o solo
  máximo 24?
- [ ] **Vigencia**: ¿el Gafete Único caduca y conviene guardar fecha de vencimiento con
  alerta, igual que licencia?
- [ ] **Unicidad**: ¿puede haber TAG compartido entre tractos (por ejemplo al transferir el
  dispositivo)? La propuesta lo prohíbe.
- [ ] ¿Debe imprimirse en el programa de despacho o enviarse a Patio Esperanza en
  `transporte`?
- [ ] ¿Se exige a todos los operadores o solo a `LOCAL` (los que cruzan a terminal)?
