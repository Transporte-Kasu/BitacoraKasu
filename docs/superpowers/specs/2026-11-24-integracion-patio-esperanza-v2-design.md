# Integración v2: expediente de Loginco, destino del contenedor, Patio Esperanza y seguimiento

Fecha: 2026-11-24 (revisado el mismo día con las respuestas de Tony)
Estado: propuesto, con preguntas abiertas al final
Reemplaza: `docs/superpowers/plans/2026-10-26-integracion-patio-esperanza.md`
Specs relacionados:
- `Proyecto_HAL9MIL`: `docs/superpowers/specs/2026-11-24-aviso-cruce-avc-y-expediente-design.md`
  y `docs/superpowers/specs/2026-11-24-datos-para-patio-esperanza-design.md`
- `ProyectoPatioEsperanza`: `docs/superpowers/specs/2026-11-24-api-socios-solicitud-ingreso-design.md`

## Flujo completo

1. HAL9MIL agrupa DODA y AVC por contenedor en un **expediente** y lo empuja a
   `POST /modulacion/api/recibir/`. Llega desde el primer documento y se actualiza cuando
   cambia su estado documental.
2. Kasu elige el **destino** del contenedor: Patio Esperanza, domicilio del cliente u otro.
3. Kasu asigna unidad y operador → `ASIGNADO`. Se avisa a HAL9MIL (correo al ejecutivo).
   Si el destino es el patio, se pide la entrada a Esperanza y se recibe el PIN.
4. El PIN aparece en el **programa de despacho** (WhatsApp y Excel), que queda como registro.
5. El operador extrae el contenedor. Kasu registra el semáforo; al salir de la terminal se
   avisa a HAL9MIL.
6. El guardia de Esperanza valida PIN, placas y operador. Esperanza avisa a Kasu por webhook;
   la modulación pasa a `EN_PATIO_ESPERANZA` y Kasu reenvía el evento a HAL9MIL.
7. Cuando el contenedor sale del patio, Esperanza avisa a Kasu y Kasu reenvía a HAL9MIL.

## Estado actual (verificado en el código)

`services_patio.py` y la vista `enviar_a_patio_esperanza` existen, pero la integración con
Esperanza **no puede funcionar** hoy:

| # | Problema | Dónde |
| --- | --- | --- |
| 1 | Llama a `POST /api/v1/contenedores`, ruta que no existe en Esperanza (404) | `services_patio.py` |
| 2 | Usa `Bearer` con un token fijo; Esperanza solo acepta JWT de usuario que caduca a las 4 horas | `services_patio.py` |
| 3 | La única alta que existiría crea el contenedor sin PIN; el guardia no podría darle entrada | lado Esperanza |
| 4 | Manda `observaciones` como `sellos` | `services_patio.py` |
| 5 | Se dispara a mano y al final, no al asignar; no hay destino, así que no se sabe qué contenedores van al patio | `views.py`, `models.py` |
| 6 | La llamada HTTP corre dentro de `transaction.atomic()` con la fila bloqueada, sin reintento | `views.py` |
| 7 | El botón genérico de avance permite pasar a `EN_PATIO_ESPERANZA` sin avisar a Esperanza (no está en `TRANSICIONES_CON_FLUJO_DEDICADO`) | `models.py` |
| 8 | Las pruebas de `tests_estados.py` simulan `requests.post` y solo revisan el estado final; no validan URL, encabezados ni payload | `tests_estados.py` |
| 9 | `recibir_modulacion` deduplica por `num_doda + contenedor`. Un DODA de reemplazo crea una **segunda** modulación del mismo contenedor | `views_api.py` |
| 10 | `idempotency_key` de HAL9MIL se ignora y no se guarda; Kasu no tiene con qué avisarle de vuelta | `views_api.py` |

**Peso.** `peso_toneladas` guarda en realidad **kilos**: HAL9MIL manda `PES_BRUT`, que está en
kilos, el `verbose_name` dice "Peso (kg)" y el programa de despacho imprime
`"{peso_toneladas} kg"`. Por eso `services_patio.py` hace bien en no multiplicar. Lo que falta
es lo que Kasu necesita: ver el peso en **toneladas** para asignar unidad y armar equipos.

## Decisiones propuestas

### 1. Recepción por expediente

`recibir_modulacion` acepta los campos nuevos de HAL9MIL (todos opcionales, para seguir
aceptando el contrato actual):

| Campo nuevo en `Modulacion` | Origen |
| --- | --- |
| `clave_expediente` (único cuando no está vacío) | `clave_expediente` |
| `estado_documental` | `FALTA_AVC`, `FALTA_DODA`, `COMPLETO`, `AVC_VENCIDO`, `CANCELADO` |
| `acuse_avc`, `fecha_vigencia_avc` | AVC |
| `peso_kg` (entero) | `peso_kg`; si no viene, `peso_toneladas` (que trae kilos) |
| `peso_confirmado` | `peso_confirmado` |
| `num_refe`, `cliente_rfc` | Referencia de Loginco y RFC del importador |

- Si trae `clave_expediente`: busca por esa clave y **actualiza** (DODA, AVC, estado
  documental, peso). Si no la trae: comportamiento actual por `num_doda + contenedor`.
- Migración de datos: `peso_kg = peso_toneladas` para todos los registros existentes, después
  de revisar si hay capturas manuales que se hicieron en toneladas (ver preguntas).
- Propiedad `peso_t` = `peso_kg / 1000` con un decimal. Se usa en el detalle, la lista, la
  asignación de unidad, el armado de FULL y el programa de despacho. `peso_toneladas` se
  deja de usar y se elimina en una segunda migración.
- El detalle y la lista muestran el estado documental. Un contenedor `FALTA_AVC` o
  `AVC_VENCIDO` se marca en rojo en el programa de despacho.

### 2. Destino del contenedor

Campo nuevo `destino` en `Modulacion`:

| Valor | Efecto |
| --- | --- |
| `PATIO_ESPERANZA` | Al quedar `ASIGNADO`, se pide la entrada a Esperanza |
| `DOMICILIO_CLIENTE` | Flujo actual de `ENVIADO_BITACORA`; no toca Esperanza |
| `OTRO` | Exige `destino_detalle` (texto); no toca Esperanza |

- Se captura en el formulario de asignación de unidad y operador y es **obligatorio** para
  pasar a `ASIGNADO`.
- Cambiar el destino después de que ya se pidió la entrada al patio cancela esa solicitud
  en Esperanza. Cambiarlo a `PATIO_ESPERANZA` después de asignar la pide.

### 3. Cliente del patio

Con destino `PATIO_ESPERANZA`, el formulario pide **quién es el cliente del patio** para ese
contenedor:

| Campo | Notas |
| --- | --- |
| `cliente_patio_tipo` | `IMPORTADOR`, `AGENCIA_ADUANAL`, `NAVIERA` |
| `cliente_patio_rfc`, `cliente_patio_nombre` | Prellenados con el importador (`cliente_rfc` de HAL9MIL) |

Si se elige agencia, se prellena con la `Agencia` (se agrega `rfc` a `Agencia`). La naviera
se captura a mano; ver pregunta abierta.

### 4. Bandeja de salida a Esperanza (`EnvioPatioEsperanza`)

Uno por `Modulacion` (OneToOne): `estado` (`PENDIENTE`, `ENVIADO`, `ERROR`, `CANCELADO`),
`intentos`, `siguiente_intento_en`, `ultimo_error`, `esperanza_contenedor_id`, `pin`,
`ingreso_confirmado_en`, `placas_coinciden`, `salida_en`.

- Al quedar `ASIGNADO` con destino `PATIO_ESPERANZA` se crea en `PENDIENTE` y se programa con
  `transaction.on_commit`. La request del usuario no espera a Esperanza.
- Un job de `django-apscheduler` (ya instalado) reintenta cada minuto con espera creciente.
  Después de 10 intentos queda `ERROR` y alerta al administrador por WAHA.
- El detalle muestra el estado, el PIN y "Reintentar ahora".

Cliente HTTP nuevo (`services_patio.py`):

- `POST {PATIO_ESPERANZA_URL}/api/socios/v1/solicitudes-ingreso` con
  `Authorization: ApiKey <PATIO_ESPERANZA_API_KEY>`.

| Campo Esperanza | Origen en Kasu |
| --- | --- |
| `idempotency_key` | `f"kasu:modulacion:{pk}"` |
| `referencia_externa` | `folio` |
| `patio_id` | `PATIO_ESPERANZA_DEFAULT_PATIO_ID` |
| `numero_contenedor`, `tipo_iso` | `contenedor`, `tipo_contenedor` |
| `tipo`, `tamano` | `"lleno"`; `"20"`, `"40"` o `"45"` según `tipo_contenedor` |
| `peso_kg` | `peso_kg` (0 si `peso_confirmado` es falso) |
| `sellos` | `null`; lo captura el guardia |
| `cliente` | `{tipo, rfc, nombre}` del punto 3 |
| `aduana` | agencia, `num_refe`, `num_pedimento`, `num_doda`, `acuse_avc`, terminal |
| `transporte` | `operador.nombre`, `operador.telefono`, `unidad.placa`, `unidad.numero_economico` |
| `fecha_estimada_llegada` | `hora_carga` si existe |

Respuestas: 201/200 guarda id y PIN; 409 (ya activo) queda `ERROR` sin reintento; otro 4xx
queda `ERROR` sin reintento; 5xx o red, reintento.

- Reasignar unidad u operador con el envío `ENVIADO`: `PATCH` con el nuevo `transporte`.
- Terminar sin pasar por el patio, cambiar el destino o eliminar: `.../cancelar`.

### 5. PIN en el programa de despacho

En `mensajes_whatsapp._bloque_maniobra` y en el Excel de `reportes.py`, para maniobras con
destino `PATIO_ESPERANZA`:

```
🅿️ Destino Patio Esperanza · PIN 4821
```

Para los demás destinos se imprime `🏠 Destino Domicilio cliente` u `📍 {destino_detalle}`.
Si el PIN todavía no llega (envío `PENDIENTE` o `ERROR`), se imprime `PIN PENDIENTE` para
que no salga un operador sin él. Se agregan también las columnas `Destino` y `PIN` al Excel.

Nota: el programa de despacho se manda al grupo del cliente, así que el PIN queda visible
para ese grupo. Es el registro que se pidió; el patio valida además placas y operador.

### 6. Webhook de Esperanza

`POST /modulacion/api/patio-esperanza/eventos/` (sin sesión, `csrf_exempt`):

- Verifica `X-Esperanza-Firma` (HMAC-SHA256 con `PATIO_ESPERANZA_WEBHOOK_SECRET`); firma
  inválida, 401. Descarta repetidos por `X-Esperanza-Evento-Id`.
- `contenedor.ingresado`: llena `ingreso_confirmado_en` y `placas_coinciden`; pasa a
  `EN_PATIO_ESPERANZA` con nota "Confirmado por Patio Esperanza". Puede hacerlo desde
  `ASIGNADO`, `INGRESADO` o cualquiera de los estados aduanales, y deja en la nota los
  estados que se saltaron: si llegó al patio, ya salió de la aduana.
- `contenedor.rechazado`: nota en el seguimiento y alerta.
- `contenedor.despachado`: llena `salida_en` y deja nota.

`EN_PATIO_ESPERANZA` se agrega a `TRANSICIONES_CON_FLUJO_DEDICADO`. Queda una acción
"Marcar en patio sin confirmación" solo para superusuario, con nota obligatoria, para cuando
Esperanza esté caído.

### 7. Eventos a HAL9MIL (`EventoHal9mil`)

Bandeja de salida con el mismo patrón (estado, intentos, reintento por el job). Solo para
modulaciones con `clave_expediente` (las que vienen de HAL9MIL).

| Disparo en Kasu | Evento |
| --- | --- |
| Pasa a `ASIGNADO` | `extraccion.asignada` (unidad, placas, operador, destino) |
| Pasa a `DESADUANAMIENTO_LIBRE` o `VERIFICACION_EN_TRANSPORTE` | `extraccion.confirmada` |
| Pasa a `RECONOCIMIENTO_ADUANAL` o `RETENIDO` | `extraccion.reconocimiento` |
| Webhook `contenedor.ingresado` | `patio.ingreso` |
| Webhook `contenedor.despachado` | `patio.salida` (con días de estancia) |

`POST {HAL9MIL_URL}/api/integracion/eventos-contenedor/` con `Authorization: Token
<HAL9MIL_EVENTOS_TOKEN>` y `evento_id = f"kasu:modulacion:{pk}:{tipo}"`. Un 404 (expediente
aún no sincronizado en HAL9MIL) se reintenta.

### 8. Settings

| Variable | Notas |
| --- | --- |
| `PATIO_ESPERANZA_URL` | Sin default a `localhost` en producción |
| `PATIO_ESPERANZA_API_KEY` | Reemplaza `PATIO_ESPERANZA_TOKEN` |
| `PATIO_ESPERANZA_DEFAULT_PATIO_ID` | Igual que hoy |
| `PATIO_ESPERANZA_WEBHOOK_SECRET` | Nuevo |
| `HAL9MIL_URL`, `HAL9MIL_EVENTOS_TOKEN` | Nuevos |

## Fuera de alcance

- Pedir la salida del patio por API (el cliente la pide en el portal de Esperanza).
- Pantalla para administrar navieras como catálogo.

## Pruebas

- `recibir_modulacion` con `clave_expediente`: el primer push crea y el segundo actualiza
  (`FALTA_AVC` a `COMPLETO`) sin duplicar; sin la clave, el comportamiento anterior.
- DODA de reemplazo con la misma clave: una sola modulación.
- No se puede pasar a `ASIGNADO` sin destino; con `PATIO_ESPERANZA` se crea el envío y no se
  llama a la red dentro de la request.
- Payload a Esperanza validado campo por campo: URL, `ApiKey`, `peso_kg`, cliente, transporte.
- 201 guarda PIN; 409 sin reintento; 503 reintenta; 10 fallas alertan.
- Cambiar destino o reasignar llama a cancelar o al PATCH.
- Programa de despacho: PIN, `PIN PENDIENTE` y destinos distintos al patio.
- Webhook: firma inválida 401; repetido no duplica; `ingresado` desde `ASIGNADO` termina en
  `EN_PATIO_ESPERANZA` y crea un `EventoHal9mil`.
- Cada transición de la tabla del punto 7 crea su evento; las modulaciones manuales sin
  clave no crean eventos.

## Preguntas abiertas

- [ ] ¿Hay modulaciones capturadas a mano o de LCTPC con el peso en **toneladas**? Hay que
  saberlo antes de copiar `peso_toneladas` a `peso_kg`.
- [ ] ¿De dónde sale la naviera (nombre y RFC)? HAL9MIL no la sincroniza hoy; ¿se captura en
  Kasu o se agrega a la extracción de CASA?
- [ ] ¿Qué estado de Kasu significa "confirmó la extracción"? La propuesta usa la salida de
  la terminal (`DESADUANAMIENTO_LIBRE` o `VERIFICACION_EN_TRANSPORTE`).
- [ ] El formulario de asignación hoy solo ofrece operadores `LOCAL`. ¿Los `ESPERANZA` y
  `FORANEO` también se asignan aquí?
