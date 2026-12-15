# Data Warehouse de indicadores socioeconómicos mundiales

Proyecto académico de almacenamiento y análisis de datos históricos reales. Implementa un modelo dimensional en estrella, un proceso ETL reproducible con Python y una base de datos analítica SQLite.

## 1. Objetivo y alcance

Integrar indicadores de población, esperanza de vida al nacer y PIB por habitante para comparar la evolución histórica de los países y continentes incluidos en Gapminder.

| Característica | Valor |
|---|---:|
| Registros en la tabla de hechos | 1,704 |
| Países y territorios | 142 |
| Continentes (clasificación de la fuente) | 5 |
| Periodo histórico | 1952–2007 |
| Frecuencia | Cada 5 años (12 observaciones por país) |
| Motor | SQLite |

Los datos no son simulados. Se utiliza el extracto histórico de Gapminder distribuido con Plotly Express (`plotly.express.data.gapminder()`). No se pretende representar todos los países del mundo ni describir la situación actual.

**Fuentes:** [Gapminder](https://www.gapminder.org/data/), [documentación del conjunto histórico](https://jennybc.github.io/gapminder/reference/gapminder.html), [paquete Gapminder en CRAN](https://cran.r-project.org/package=gapminder) y [dataset de Plotly](https://github.com/plotly/datasets/blob/master/gapminderDataFiveYear.csv). El CSV incluido procede de la copia instalada de Plotly y conserva sus ocho columnas originales.

## 2. Arquitectura

```mermaid
flowchart LR
    A[CSV histórico Gapminder] --> B[Extracción Python]
    B --> C[Transformación y validación]
    C --> D[(Data Warehouse SQLite)]
    D --> E[Consultas SQL analíticas]
    E --> F[Resultados CSV]
```

- **Extracción:** lectura del archivo fuente CSV.
- **Transformación:** conversión de tipos, limpieza de texto, validación de valores, claves de negocio y panel histórico completo. Se corrigen los códigos de Corea del Norte: la copia original comparte KOR/410 con Corea del Sur; se asigna PRK/408 de acuerdo con [ONU M49](https://unstats.un.org/unsd/methodology/m49/overview/). No se modifican los valores de los indicadores.
- **Carga:** generación de claves sustitutas e inserción de dimensiones y hechos en SQLite. Se comprueba la integridad referencial y física de la base. El proceso puede volver a ejecutarse sin duplicar datos (reconstrucción completa).

## 3. Modelo dimensional en estrella

**Granularidad:** una fila de hechos representa un país o territorio en un año de observación.

```mermaid
erDiagram
    DIM_PAIS ||--o{ FACT_INDICADORES : clasifica
    DIM_TIEMPO ||--o{ FACT_INDICADORES : fecha
    DIM_PAIS {
        INTEGER pais_id PK
        TEXT pais
        TEXT continente
        TEXT iso_alpha
        INTEGER iso_num
    }
    DIM_TIEMPO {
        INTEGER tiempo_id PK
        INTEGER anio
        INTEGER decada
    }
    FACT_INDICADORES {
        INTEGER pais_id PK,FK
        INTEGER tiempo_id PK,FK
        INTEGER poblacion
        REAL esperanza_vida
        REAL pib_per_capita
    }
```

El continente es un atributo de la dimensión geográfica, no una tabla separada; esto mantiene el modelo en estrella. La dimensión tiempo tiene granularidad anual. La tabla de hechos contiene una clave primaria compuesta y dos claves foráneas.

### Diccionario de métricas

| Campo | Descripción | Unidad / agregación |
|---|---|---|
| `poblacion` | Población total del país en el año | Personas; suma entre países del mismo año, no entre años |
| `esperanza_vida` | Esperanza de vida al nacer | Años; media simple entre países si se indica, no suma |
| `pib_per_capita` | PIB por habitante histórico según Gapminder | Dólares estadounidenses ajustados por inflación según la documentación del extracto; media ponderada por población para agregación geográfica |

Las medias continentales simples de esperanza de vida otorgan el mismo peso a cada país; no representan directamente la esperanza de vida de toda la población continental. La cobertura de países es parcial y la clasificación histórica de la fuente se conserva.

## 4. Estructura del repositorio

```text
.
├── README.md
├── etl.py
├── consultar.py
├── validar.py
├── data/
│   ├── raw/gapminder.csv
│   └── warehouse/gapminder.sqlite
├── sql/
│   ├── esquema.sql
│   └── consultas.sql
└── resultados/
    └── consulta_01.csv … consulta_06.csv
```

## 5. Ejecución

Requisitos: Python 3.8 o posterior. No se necesita servidor, conexión a Internet ni instalar paquetes externos. La base de datos y los resultados ya están incluidos.

Desde la raíz del repositorio:

```bash
python etl.py
python validar.py
python consultar.py
```

En Windows también puede utilizarse `py` en lugar de `python`. La base puede abrirse con [DB Browser for SQLite](https://sqlitebrowser.org/) para inspeccionar las tablas y ejecutar SQL gráficamente.

## 6. Consultas analíticas y resultados

Las seis consultas disponibles en `sql/consultas.sql` responden a las siguientes preguntas:

1. ¿Cómo evolucionaron la población, el PIB por habitante y la esperanza de vida en México?
2. ¿Qué continentes tuvieron mayor esperanza de vida media entre los países incluidos en 2007?
3. ¿Cuáles fueron los diez países con mayor PIB por habitante en 2007?
4. ¿Cómo evolucionó la población agregada de los países incluidos por continente?
5. ¿Cuál fue el PIB por habitante ponderado por población por año y continente?
6. ¿Qué países registraron el mayor incremento de esperanza de vida entre 1952 y 2007?

### Ejemplo SQL: México

```sql
SELECT anio, poblacion, esperanza_vida, pib_per_capita
FROM vw_indicadores
WHERE iso_alpha = 'MEX'
ORDER BY anio;
```

| Indicador de México | 1952 | 2007 |
|---|---:|---:|
| Población | 30,144,317 | 108,700,891 |
| Esperanza de vida | 50.79 | 76.19 |
| PIB por habitante | 3,478.13 | 11,977.57 |

La esperanza de vida de México aumentó aproximadamente 25.40 años entre ambos puntos históricos, según el conjunto utilizado. Estos resultados no establecen relaciones causales.

### Esperanza de vida media simple en 2007

| Continente | Países | Media (años) |
|---|---:|---:|
| Oceanía | 2 | 80.72 |
| Europa | 30 | 77.65 |
| América | 25 | 73.61 |
| Asia | 33 | 70.73 |
| África | 52 | 54.81 |

Los resultados completos, generados por `consultar.py`, están en `resultados/`.

## 7. Conclusión y limitaciones

El modelo dimensional permite consultar información histórica por país, continente, año y década sin repetir atributos descriptivos en la tabla de hechos. El ETL documenta y valida la calidad del conjunto antes de su almacenamiento. Se trata de un data warehouse académico local de pequeña escala, con una fuente histórica y carga por lotes; no es un sistema de actualización en tiempo real.
