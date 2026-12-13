# Data dictionary: `cnbv_infrastructure_commercial_banking`

- **Owner:** Adrián Yeudiel Galindo Gómez
- **Source file profiled:** `cnbv_infrastructure_commercial_banking_202603.csv`
- **Drafted by:** gemini-3.8-flash (2026-12-13T04:16:32+00:00)
- **Reviewed and approved by:** Adrián Yeudiel Galindo Gómez

AI-drafted descriptions are published only after human approval.

## `period`

- **Type:** text (YYYYMM) | **Unit:** YYYYMM
- **Description:** Reporting period of the data in YYYYMM format, representing the specific year and month (quarter-end).
- **Descripción:** Periodo de reporte de la información en formato YYYYMM, representando el año y mes correspondiente al cierre de trimestre.
- **Sample values:** 202603

## `Clave Estado`

- **Type:** integer | **Unit:** code
- **Description:** Official numerical identifier of the Mexican federal entity (state code), with 99 representing unidentified.
- **Descripción:** Identificador numérico oficial de la entidad federativa (clave de estado), con 99 para no identificados.
- **Sample values:** 1, 2, 3, 4, 5

## `Región`

- **Type:** text | **Unit:** text
- **Description:** Geographical region to which the federal entity belongs according to CNBV regional classification.
- **Descripción:** Región geográfica a la que pertenece la entidad federativa según la clasificación regional de la CNBV.
- **Sample values:** Occidente y Bajío, Noroeste, Sur, Noreste, Ciudad de México

## `Estado`

- **Type:** text | **Unit:** text
- **Description:** Name of the Mexican federal entity (state), unassigned category ('No identificado'), or national aggregate ('Nacional').
- **Descripción:** Nombre de la entidad federativa, categoría no asignada ('No identificado') o agregado nacional ('Nacional').
- **Sample values:** Aguascalientes, Baja California, Baja California Sur, Campeche, Coahuila

## `Número de municipios`

- **Type:** integer | **Unit:** count
- **Description:** Total number of municipalities or administrative demarcations in the state.
- **Descripción:** Número total de municipios o demarcaciones territoriales en la entidad federativa.
- **Sample values:** 11, 7, 5, 13, 38

## `Población total`

- **Type:** integer | **Unit:** people
- **Description:** Total population of the state as published in the CNBV database. The population source is not documented in the workbook.
- **Descripción:** Población total en la entidad federativa o región agregada.
- **Sample values:** 1567559, 4189285, 921734, 962014, 3440385

## `Población adulta`

- **Type:** integer | **Unit:** people
- **Description:** Adult population of the state as published by the CNBV. Equals Población adulta Mujeres + Población adulta Hombres (verified for 2026-03). The age range is not documented in the workbook's technical note; pending confirmation.
- **Descripción:** Población adulta de la entidad federativa según la CNBV. Es igual a Población adulta Mujeres + Población adulta Hombres (verificado para 2026-03) . El rango de edad no está documentado en la ficha técnica del archivo; pendiente de confirmar.
- **Sample values:** 1176993, 3310264, 713524, 737281, 2599083

## `Población adulta Mujeres`

- **Type:** integer | **Unit:** people
- **Description:** Adult female population of the state. Uses the same adult definition as 'Población adulta' (age range pending confirmation).
- **Descripción:** Población adulta femenina de la entidad federativa. Usa la misma definición de adulto que 'Población adulta' (rango de edad pendiente de confirmar).
- **Sample values:** 607608, 1631231, 349638, 380200, 1310381

## `Población adulta Hombres`

- **Type:** integer | **Unit:** people
- **Description:** Adult male population of the state. Uses the same adult definition as 'Población adulta' (age range pending confirmation).
- **Descripción:** Población adulta masculina de la entidad federativa. Usa la misma definición de adulto que 'Población adulta' (rango de edad pendiente de confirmar)
- **Sample values:** 569385, 1679033, 363886, 357081, 1288702

## `% Población adulta`

- **Type:** ratio | **Unit:** ratio 0-1
- **Description:** Proportion of the total population that is of adult age, expressed as a ratio between 0 and 1.
- **Descripción:** Proporción de la población total que es adulta, expresada como una razón entre 0 y 1.
- **Sample values:** 0.7508444658223391, 0.790173979569306, 0.7741105351435447, 0.76639321257279, 0.7554628333747531

## `Sucursales Número`

- **Type:** integer | **Unit:** count
- **Description:** Total number of commercial banking branch offices in the state.
- **Descripción:** Número total de sucursales de la banca múltiple en la entidad federativa.
- **Sample values:** 129, 356, 116, 83, 333

## `Cajeros automáticos Número`

- **Type:** integer | **Unit:** count
- **Description:** Total number of automated teller machines (ATMs) operated by commercial banks in the state.
- **Descripción:** Número total de cajeros automáticos (ATM) operados por la banca múltiple en la entidad federativa.
- **Sample values:** 832, 2831, 710, 417, 2208

## `TPV Número`

- **Type:** integer | **Unit:** count
- **Description:** Total number of point-of-sale (POS/TPV) terminals installed in the state.
- **Descripción:** Número total de terminales punto de venta (TPV) instaladas en la entidad federativa.
- **Sample values:** 20413, 50883, 20406, 7211, 40245

## `Establecimientos con TPV Número`

- **Type:** integer | **Unit:** count
- **Description:** Total number of commercial establishments that have at least one point-of-sale terminal.
- **Descripción:** Número total de establecimientos comerciales que cuentan con al menos una terminal punto de venta.
- **Sample values:** 14058, 27779, 11664, 4701, 24329

## `Cuentas que efectúan transacciones por celular Número`

- **Type:** integer | **Unit:** count
- **Description:** Number of bank accounts that perform financial transactions via mobile devices.
- **Descripción:** Número de cuentas bancarias que realizan transacciones financieras a través de telefonía móvil.
- **Sample values:** 1041091, 3095001, 742577, 697184, 2551855

## `Transacciones en cajeros automáticos Número`

- **Type:** integer | **Unit:** count
- **Description:** Total number of transactions executed at automated teller machines during the reporting period.
- **Descripción:** Número total de transacciones realizadas en cajeros automáticos durante el periodo de reporte.
- **Sample values:** 2219320, 6595942, 1337543, 1287938, 5424283

## `Transacciones en TPV Número`

- **Type:** integer | **Unit:** count
- **Description:** Total number of transactions processed through point-of-sale (POS) terminals during the reporting period.
- **Descripción:** Número total de transacciones procesadas mediante terminales punto de venta (TPV) durante el periodo de reporte.
- **Sample values:** 3558931, 17238435, 3959236, 1337617, 10622534
