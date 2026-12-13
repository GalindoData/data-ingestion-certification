# Certificación de Ingestas y Catálogo de Datos

[![CI](https://github.com/GalindoData/data-ingestion-certification/actions/workflows/ci.yml/badge.svg)](https://github.com/GalindoData/data-ingestion-certification/actions/workflows/ci.yml)

*[English version](README.md)*

Pipeline en Python que decide si un archivo de datos externo es apto para
entrar a un Data Lake: perfila la fuente, certifica cada carga contra reglas de
calidad declarativas, deja una bitácora de auditoría y publica un diccionario
de datos redactado con la API de Gemini y aprobado por una persona. Corre con
datos públicos reales de la Comisión Nacional Bancaria y de Valores (CNBV).

## Por qué

Los archivos externos cambian sin aviso: una columna que se mueve, un trimestre
repetido, un total que ya no cuadra. Si se cargan tal como llegan, el error
llega a todos los reportes que se construyen encima. Este proyecto pone una
compuerta antes del Data Lake: una carga solo se publica si pasa las reglas, y
cada decisión queda registrada.

## Qué hace

```mermaid
flowchart LR
    A[Libro de la CNBV<br>data/raw] --> B[Profiling]
    B --> C[Certificación<br>9 checks]
    C -->|CERTIFIED| D[data/certified<br>CSV tipado]
    C -->|REJECTED| E[data/rejected<br>cuarentena]
    C --> F[logs/audit_log.jsonl]
    D --> G[Borrador del catálogo<br>API de Gemini]
    G --> H[Revisión humana]
    H --> I[catalog/data_dictionary.md]
```

1. **Dictamen de la fuente.** Profiling de cinco trimestres y un dictamen de
   viabilidad por escrito: [reports/source_assessment.md](reports/source_assessment.md).
2. **Reglas como configuración.** Esquema, llaves, rangos, nulos y totales de
   control viven en [config/rules.yaml](config/rules.yaml), no en el código.
3. **Certificación.** Cada libro recibe uno de tres estados:
   - `CERTIFIED`: pasa los 9 checks; un CSV tipado va a `data/certified/`.
   - `REJECTED`: falla algún check; el archivo se copia a `data/rejected/`
     (cuarentena) con un reporte de las reglas que fallaron.
   - `DUPLICATE`: el mismo archivo (mismo SHA-256) ya se había certificado; no
     se vuelve a procesar.
4. **Bitácora de auditoría.** Cada decisión se agrega a `logs/audit_log.jsonl`:
   hora, hash del archivo, hash de las reglas, URL de origen, estado y reglas
   fallidas.
5. **Catálogo asistido por IA.** La API de Gemini propone la descripción de
   cada campo; una persona revisa y aprueba cada uno antes de publicar el
   diccionario: [catalog/data_dictionary.md](catalog/data_dictionary.md).

## Resultados con datos reales

- Cinco trimestres (2025-03 a 2026-03) de la Base de Datos de Inclusión
  Financiera de la CNBV, sector banca múltiple: todos **CERTIFIED**. Correr el
  pipeline otra vez devuelve cinco `DUPLICATE` y no escribe nada nuevo
  (idempotencia).
- Las filas de detalle cuadran exactamente con el total nacional en las 12
  métricas aditivas, en todos los trimestres.
- Al leer la bitácora apareció un bug: las entradas `DUPLICATE` no guardaban la
  URL de origen. Se corrigió, se cubrió con una prueba de regresión y las líneas
  anteriores se dejaron como estaban (append-only).
- Las notas técnicas del proveedor muestran salvedades que ningún check
  automático puede detectar, como las transacciones en cajeros de un banco
  descartadas en todos los trimestres y las terminales punto de venta de otro
  banco repetidas del trimestre anterior. Están documentadas en la sección 8
  del [dictamen](reports/source_assessment.md).

## Inicio rápido

Requiere [uv](https://docs.astral.sh/uv/). uv instala Python 3.14 si hace falta.

```bash
git clone https://github.com/GalindoData/data-ingestion-certification.git
cd data-ingestion-certification
uv sync
uv run pytest            # 13 pruebas con libros sintéticos, sin descargar nada
```

Para correrlo con datos reales, descarga uno o más libros trimestrales de la
[página de la CNBV](https://www.gob.mx/cnbv/acciones-y-programas/bases-de-datos-de-inclusion-financiera)
en `data/raw/`, con su nombre original, y luego:

```bash
uv run dic run           # profiling + certificación; exit code 1 si alguna carga se rechaza
uv run dic --help        # todos los comandos
```

Los comandos del catálogo (`dic catalog-draft`, `dic catalog-publish`) quedan
fuera de `dic run` a propósito: entre uno y otro, una persona debe revisar el
borrador. El borrador necesita la variable de entorno `GEMINI_API_KEY`.

## Decisiones de diseño

- **Compuerta, no corrector.** El pipeline nunca corrige datos: los acepta o
  los rechaza y explica por qué.
- **Idempotente.** Las cargas se identifican por su SHA-256, así que correrlo
  dos veces es seguro.
- **Un certificador no debe tronar.** Cualquier error de extracción se vuelve
  un estado `REJECTED` con su motivo.
- **Exit codes para automatizar.** `dic run` devuelve 0 o 1 para que un
  orquestador o un job de CI actúe según el resultado.
- **Los datos crudos no se versionan.** La trazabilidad viene de la URL de
  origen y el hash del archivo en la bitácora. Las pruebas construyen libros
  sintéticos con el layout real, así que la CI no necesita datos externos.

```
config/rules.yaml        reglas de calidad
src/                     profiling, extracción, certificación, catálogo, CLI
tests/                   pruebas con pytest y libros sintéticos
reports/                 dictamen, reportes de profiling y de certificación
catalog/                 diccionario de datos (YAML para revisión, Markdown publicado)
logs/audit_log.jsonl     bitácora de auditoría append-only
data/raw|certified|rejected   no se versionan
```

## Política de uso de IA

- A la API de Gemini solo se envían metadatos y valores de muestra públicos
  (nombres de columna, tipos y algunos valores de datos públicos agregados).
  Nunca archivos crudos ni datos personales.
- El modelo solo propone descripciones, con salida estructurada validada con
  Pydantic. Cada campo empieza como `proposed`.
- La publicación se bloquea hasta que una persona identificada marque cada
  campo como `approved`.
- La API key se lee de una variable de entorno y nunca se guarda en el
  repositorio.

## Alineación con BCBS 239

[BCBS 239](https://www.bis.org/publ/bcbs239.htm) define principios para la
agregación de datos de riesgo en los bancos. Este es un proyecto de portafolio
pequeño, así que está **alineado con** algunos de esos principios; no cumple
con el estándar:

- **Gobierno (principio 1):** dictamen de la fuente por escrito, reglas como
  configuración versionada y diccionario de datos con aprobación humana.
- **Arquitectura de datos (principio 2):** un solo punto de entrada y
  definiciones compartidas de cada campo en el catálogo.
- **Exactitud e integridad (principio 3):** checks de esquema y tipos, cuadre
  contra totales de control y un proceso automatizado en lugar de ediciones
  manuales.
- **Completitud (principio 4):** conteo de filas, filas especiales
  obligatorias y checks de nulos, además de huecos del proveedor documentados.
- **Oportunidad (principio 5):** validación del periodo de cada archivo,
  detección de duplicados y casos documentados de datos repetidos de un
  trimestre anterior.

## Limitaciones y siguientes pasos

- El servidor de la CNBV tiene una cadena de certificados TLS incompleta, así
  que los archivos se descargan a mano. Nunca se desactiva la verificación TLS.
- Las salvedades del proveedor requieren revisar a mano sus notas técnicas en
  cada carga.
- Siguiente: convertir la estructura en una plantilla reutilizable, y explorar
  Pandera para validar esquemas y dbt Core con DuckDB para la capa certificada.

## Roadmap

- [x] Etapa 0: Configuración del proyecto (uv, Git, estructura de carpetas)
- [x] Etapa 1: Dictamen de la fuente: profiling y viabilidad
- [x] Etapa 2: Reglas de extracción y calidad en YAML
- [x] Etapa 3: Certificación de ingestas (CERTIFIED / REJECTED) con bitácora de auditoría
- [x] Etapa 4: Diccionario de datos redactado con la API de Gemini y aprobado por una persona
- [x] Etapa 5: Ejecución con un comando, CI con GitHub Actions y documentación

## Autor

Adrián Yeudiel Galindo Gómez · [GitHub](https://github.com/GalindoData)
