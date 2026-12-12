# Profile: Base_de_Datos_de_Inclusion_Financiera_202503.xlsx

- Sheet: `BD Infraestructura Edo` | sector block: `Banca múltiple`
- Rows: 34 (32 states + special rows) | columns: 16
- Row 'Nacional' present: True
- Row 'No identificado' present: True
- Duplicate `Clave Estado` among states: 0
- `Clave Estado` range among states: 1 to 32

## Columns

| column                                                | kind    | nulls   | non_numeric   | min      | max         | negatives   | distinct   |
|:------------------------------------------------------|:--------|:--------|:--------------|:---------|:------------|:------------|:-----------|
| Clave Estado                                          | numeric | 0       | 0             | 1        | 99          | 0           | 33         |
| Región                                                | text    | 0       |               |          |             |             | 7          |
| Estado                                                | text    | 0       |               |          |             |             | 33         |
| Número de municipios                                  | numeric | 0       | 0             | 0        | 570         | 0           | 29         |
| Población total                                       | numeric | 0       | 0             | 0        | 17,723,173  | 0           | 33         |
| Población adulta                                      | numeric | 0       | 0             | 0        | 13,749,538  | 0           | 33         |
| Población adulta Mujeres                              | numeric | 0       | 0             | 0        | 7,169,839   | 0           | 33         |
| Población adulta Hombres                              | numeric | 0       | 0             | 0        | 6,579,699   | 0           | 33         |
| % Población adulta                                    | numeric | 0       | 1             | 0.679533 | 0.839140    | 0           | 32         |
| Sucursales Número                                     | numeric | 0       | 0             | 1        | 1,589       | 0           | 32         |
| Cajeros automáticos Número                            | numeric | 0       | 0             | 8        | 8,600       | 0           | 33         |
| TPV Número                                            | numeric | 0       | 0             | 18       | 305,843     | 0           | 33         |
| Establecimientos con TPV Número                       | numeric | 0       | 0             | 9        | 152,064     | 0           | 33         |
| Cuentas que efectúan transacciones por celular Número | numeric | 0       | 0             | 26,430   | 23,694,492  | 0           | 33         |
| Transacciones en cajeros automáticos Número           | numeric | 0       | 0             | 20,276   | 24,048,298  | 0           | 33         |
| Transacciones en TPV Número                           | numeric | 0       | 0             | 14,691   | 164,465,205 | 0           | 33         |

## Non-numeric values in numeric columns

| column             | row             | value       |
|:-------------------|:----------------|:------------|
| % Población adulta | No identificado | 'No aplica' |

## Control total (rows vs. Nacional, additive metrics only)

|                                                       | sum_of_rows   | nacional    | difference   |
|:------------------------------------------------------|:--------------|:------------|:-------------|
| Número de municipios                                  | 2,475         | 2,475       | 0            |
| Población total                                       | 133,367,428   | 133,367,428 | 0            |
| Población adulta                                      | 101,638,943   | 101,638,943 | 0            |
| Población adulta Mujeres                              | 52,551,277    | 52,551,277  | 0            |
| Población adulta Hombres                              | 49,087,666    | 49,087,666  | 0            |
| Sucursales Número                                     | 11,817        | 11,817      | 0            |
| Cajeros automáticos Número                            | 65,234        | 65,234      | 0            |
| TPV Número                                            | 1,421,371     | 1,421,371   | 0            |
| Establecimientos con TPV Número                       | 769,009       | 769,009     | 0            |
| Cuentas que efectúan transacciones por celular Número | 96,147,234    | 96,147,234  | 0            |
| Transacciones en cajeros automáticos Número           | 183,914,595   | 183,914,595 | 0            |
| Transacciones en TPV Número                           | 371,925,213   | 371,925,213 | 0            |

## Derived columns (ratio = numerator / denominator)

| column             | formula                            | rows_checked   | max_abs_difference   | rows_over_tolerance   |
|:-------------------|:-----------------------------------|:---------------|:---------------------|:----------------------|
| % Población adulta | Población adulta / Población total | 33             | 0                    | 0                     |
