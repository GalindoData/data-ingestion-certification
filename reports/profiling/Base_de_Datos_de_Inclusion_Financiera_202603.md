# Profile: Base_de_Datos_de_Inclusion_Financiera_202603.xlsx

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
| Número de municipios                                  | numeric | 0       | 0             | 0        | 570         | 0           | 30         |
| Población total                                       | numeric | 0       | 0             | 0        | 17,822,420  | 0           | 33         |
| Población adulta                                      | numeric | 0       | 0             | 0        | 13,906,481  | 0           | 33         |
| Población adulta Mujeres                              | numeric | 0       | 0             | 0        | 7,252,708   | 0           | 33         |
| Población adulta Hombres                              | numeric | 0       | 0             | 0        | 6,653,773   | 0           | 33         |
| % Población adulta                                    | numeric | 0       | 1             | 0.682661 | 0.843830    | 0           | 32         |
| Sucursales Número                                     | numeric | 0       | 0             | 0        | 1,456       | 0           | 33         |
| Cajeros automáticos Número                            | numeric | 0       | 0             | 0        | 8,391       | 0           | 33         |
| TPV Número                                            | numeric | 0       | 0             | 0        | 283,092     | 0           | 33         |
| Establecimientos con TPV Número                       | numeric | 0       | 0             | 0        | 156,805     | 0           | 33         |
| Cuentas que efectúan transacciones por celular Número | numeric | 0       | 0             | 0        | 34,688,450  | 0           | 33         |
| Transacciones en cajeros automáticos Número           | numeric | 0       | 0             | 0        | 23,546,875  | 0           | 33         |
| Transacciones en TPV Número                           | numeric | 0       | 0             | 0        | 113,429,926 | 0           | 33         |

## Non-numeric values in numeric columns

| column             | row             | value       |
|:-------------------|:----------------|:------------|
| % Población adulta | No identificado | 'No aplica' |

## Control total (rows vs. Nacional, additive metrics only)

|                                                       | sum_of_rows   | nacional    | difference   |
|:------------------------------------------------------|:--------------|:------------|:-------------|
| Número de municipios                                  | 2,478         | 2,478       | 0            |
| Población total                                       | 134,407,258   | 134,407,258 | 0            |
| Población adulta                                      | 102,992,063   | 102,992,063 | 0            |
| Población adulta Mujeres                              | 53,235,734    | 53,235,734  | 0            |
| Población adulta Hombres                              | 49,756,329    | 49,756,329  | 0            |
| Sucursales Número                                     | 11,377        | 11,377      | 0            |
| Cajeros automáticos Número                            | 64,721        | 64,721      | 0            |
| TPV Número                                            | 1,414,804     | 1,414,804   | 0            |
| Establecimientos con TPV Número                       | 802,528       | 802,528     | 0            |
| Cuentas que efectúan transacciones por celular Número | 116,459,944   | 116,459,944 | 0            |
| Transacciones en cajeros automáticos Número           | 180,396,272   | 180,396,272 | 0            |
| Transacciones en TPV Número                           | 340,200,370   | 340,200,370 | 0            |

## Derived columns (ratio = numerator / denominator)

| column             | formula                            | rows_checked   | max_abs_difference   | rows_over_tolerance   |
|:-------------------|:-----------------------------------|:---------------|:---------------------|:----------------------|
| % Población adulta | Población adulta / Población total | 33             | 0                    | 0                     |
