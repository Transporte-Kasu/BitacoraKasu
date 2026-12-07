# Gafete Único y TAG de Cruce Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement `gafete_unico` in `Operador` and `tag_cruce` in `Unidad` with validation, normalization, uniqueness constraints, UI screens, admin configuration, import commands, CSV loader updates, and HAL9MIL integration.

**Architecture:** Django models with conditional UniqueConstraints, ModelForms with strict normalization and clean validation, templates showing fields and badges, management commands and CSV loaders, and updated HAL9MIL extraction payload.

**Tech Stack:** Python 3.14, Django 5.2.7, PostgreSQL/SQLite.

## Global Constraints

- `blank=True`, default `''` (no `null`).
- Uniqueness when not empty (`condition=~Q(<campo>='')`).
- `max_length=24`.
- Normalization: `strip()`, `upper()`, remove internal spaces, allowed chars `A-Z`, `0-9`, `-`.
- Spanish UI and messages.

---

## Tasks

### Task 1: Models & Migrations (`operadores` and `unidades`)

**Files:**
- Modify: `modulos/operadores/models.py`
- Modify: `modulos/unidades/models.py`
- Create: `modulos/operadores/migrations/000X_operador_gafete_unico.py`
- Create: `modulos/unidades/migrations/000X_unidad_tag_cruce.py`
- Test: `modulos/operadores/tests.py` (or test file)
- Test: `modulos/unidades/tests.py` (or test file)

**Interfaces:**
- Produces: `Operador.gafete_unico`, `Unidad.tag_cruce`, model `save()` normalization.

- [ ] **Step 1: Write failing tests for model fields, constraints, and save normalization**
- [ ] **Step 2: Run test to verify it fails**
- [ ] **Step 3: Add fields and Meta constraints to `Operador` and `Unidad`, implement normalization in `save()`**
- [ ] **Step 4: Generate and run migrations (`makemigrations`, `migrate`)**
- [ ] **Step 5: Run tests and commit**

### Task 2: Forms & Validation (`OperadorForm` & `UnidadForm`)

**Files:**
- Modify: `modulos/operadores/forms.py`
- Modify: `modulos/unidades/forms.py`

**Interfaces:**
- Consumes: `Operador.gafete_unico`, `Unidad.tag_cruce`
- Produces: Custom cleaning (`clean_gafete_unico`, `clean_tag_cruce`) with format validation and friendly duplicate error messages.

- [ ] **Step 1: Write failing form validation tests**
- [ ] **Step 2: Implement clean methods in `OperadorForm` and `UnidadForm`**
- [ ] **Step 3: Run tests and verify PASS**
- [ ] **Step 4: Commit**

### Task 3: UI Screens & Admin

**Files:**
- Modify: `modulos/operadores/admin.py`
- Modify: `modulos/unidades/admin.py`
- Modify: templates (`operador_form.html`, `unidad_form.html`, `operador_detail.html`, `unidad_detail.html`, `operador_list.html`, `unidad_list.html`)

**Interfaces:**
- Produces: UI fields, detail displays, list search fields and status badges.

- [ ] **Step 1: Update templates and admin configurations**
- [ ] **Step 2: Test views and forms via Django test client**
- [ ] **Step 3: Commit**

### Task 4: Bulk CSV Loaders & New Management Command (`importar_cruce_casa`)

**Files:**
- Modify: CSV import functions in `operadores` and `unidades` (or respective services)
- Create: `modulos/operadores/management/commands/importar_cruce_casa.py` (or in unidades/operadores)

**Interfaces:**
- Produces: `importar_cruce_casa` command and updated CSV loaders.

- [ ] **Step 1: Implement `importar_cruce_casa` management command and CSV loader updates**
- [ ] **Step 2: Write tests for management command and CSV parsing**
- [ ] **Step 3: Run tests and commit**

### Task 5: HAL9MIL Integration & Modulación Warnings

**Files:**
- Modify: HAL9MIL payload builder (`modulos/modulacion/services_hal9mil.py` or equivalent)
- Modify: Modulación status change validation (warning if missing cruce data)

**Interfaces:**
- Produces: `gaf_cruce` and `tag_cruce` in `transporte` payload block.

- [ ] **Step 1: Add `gaf_cruce` and `tag_cruce` to HAL9MIL payload**
- [ ] **Step 2: Add warning check when modulating transport to `ASIGNADO`**
- [ ] **Step 3: Run test suite (`python manage.py test`)**
- [ ] **Step 4: Commit**
