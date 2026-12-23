# Proyecto final de Power BI

Proyecto final de **Inteligencia de Negocio**, desarrollado con Microsoft Power BI durante el curso académico 2026/2027.

El informe analiza el archivo `SuperStoreOrders.csv`, que contiene líneas de pedidos internacionales entre 2011 y 2014. El resultado combina un modelo dimensional en estrella, medidas DAX, tablas calculadas y dos dashboards orientados al análisis de ventas.

## Contexto académico

- **Asignatura:** Inteligencia de Negocio
- **Titulación:** Ingeniería Informática
- **Centro:** Facultad de Ciencias Sociales y Tecnología de la Información
- **Universidad:** Universidad de Castilla-La Mancha (UCLM)
- **Campus:** Talavera de la Reina
- **Fecha:** Diciembre de 2026
- **Autores:** Carlos López Cabello y Pablo Rico Cabello

## Objetivo del proyecto

Construir un informe de Business Intelligence que permita:

- Transformar los datos originales en un modelo dimensional coherente.
- Analizar ventas, beneficios, descuentos, unidades y gastos de envío.
- Comparar resultados entre años, meses, categorías, subcategorías, regiones y mercados.
- Resolver consultas específicas mediante medidas DAX y una tabla calculada.
- Presentar los resultados en dos dashboards con una experiencia visual consistente.

## Captura del Dashboard 2

![Dashboard 2 - Cuadro de mandos](docs/img/dashboard2.png)

El **Dashboard 2** ofrece una visión global del negocio SuperStore: indicadores principales, ventas por categoría, comparación interanual, análisis por región, mapa mundial y medidores.

## Contenido del repositorio

| Ruta | Descripción |
| --- | --- |
| [`src/ProyectoBI.pbix`](src/ProyectoBI.pbix) | Informe de Power BI con el modelo, las medidas y los dashboards. |
| [`data/SuperStoreOrders.csv`](data/SuperStoreOrders.csv) | Archivo fuente con las líneas de pedido de 2011 a 2014. |
| [`docs/Documentacion.pdf`](docs/Documentacion.pdf) | Memoria técnica del proyecto. |
| [`docs/Memoria.docx`](docs/Memoria.docx) | Versión editable de la memoria. |
| [`docs/img/dashboard2.png`](docs/img/dashboard2.png) | Captura limpia del Dashboard 2 utilizada en este README. |

## Datos y proceso ETL

La fuente es `SuperStoreOrders.csv`, delimitado por comas y codificado en UTF-8. Cada fila representa una línea de pedido e incluye:

- Identificador y fechas del pedido y envío.
- Cliente, segmento y ubicación.
- Producto, categoría y subcategoría.
- Ventas, cantidad, descuento, beneficio y coste de envío.
- Modo de envío y prioridad del pedido.

En Power Query se realizaron estos pasos:

1. Importación del CSV mediante el conector de texto/CSV.
2. Promoción de la primera fila como encabezado.
3. Asignación de tipos: números decimales para ventas, descuento, beneficio y coste de envío; entero para cantidad.
4. Creación de dimensiones de cliente, producto y territorio mediante agrupación y claves subrogadas.
5. Generación de una dimensión de fecha diaria para el periodo 2011-2014.

## Modelo dimensional

El modelo sigue un **esquema en estrella**:

- **Tabla de hechos:** `FactSales`
- **Dimensiones:** `Customer`, `Product`, `Territory` y `Date`
- **Tabla auxiliar:** `_Medidas`

`FactSales` contiene las medidas de cada línea de pedido y las claves hacia las dimensiones. La relación con `Date` es doble:

- `OrderDateSK` utiliza la relación activa para analizar por fecha de pedido.
- `ShipDateSK` conserva una relación inactiva para análisis por fecha de envío.

Las jerarquías permiten navegar desde niveles generales a detalles:

- Producto: categoría → subcategoría → nombre del producto.
- Territorio: mercado → región → país → estado.
- Fecha: año → trimestre → mes.

## Medidas DAX

Las medidas principales se almacenan en `_Medidas`.

### Indicadores globales

- `Total Ventas`: suma de `FactSales[sales]`.
- `Beneficio Total`: suma de `FactSales[profit]`.
- `Unidades Vendidas`: suma de `FactSales[quantity]`.
- `Promedio de gastos de envío`: promedio de `FactSales[shipping_cost]`.
- `Margen %`: beneficio dividido por ventas.
- `Número pedidos`: número de pedidos distintos.

### Ranking de productos

```DAX
Ranking Productos =
IF(
    ISINSCOPE('Product'[product_name]),
    RANKX(
        ALL('Product'[product_name]),
        [Total Ventas],
        ,
        DESC,
        DENSE
    )
)
```

### Gastos de envío acumulados por trimestre

```DAX
Gastos de envio trimestres 2014 =
CALCULATE(
    TOTALQTD(SUM('FactSales'[shipping_cost]), 'Date'[Fecha]),
    KEEPFILTERS('Date'[Año] = 2014)
)
```

### Beneficio promedio de Art sin pedidos críticos

```DAX
Beneficio Promedio Art =
CALCULATE(
    AVERAGE('FactSales'[profit]),
    KEEPFILTERS('FactSales'[order_priority] <> "Critical"),
    KEEPFILTERS('Product'[sub_category] = "Art")
)
```

### Tabla calculada de clientes de Suiza

La tabla `Clientes Suiza` resume los clientes con ventas acumuladas superiores a 1.000 dólares y filtra únicamente el país Suiza.

### Descuento total

```DAX
Importe Total Descuento =
SUMX(
    FactSales,
    DIVIDE(
        'FactSales'[sales] * 'FactSales'[discount],
        1 - 'FactSales'[discount]
    )
)
```

## Dashboards

### Dashboard 1: representación de medidas DAX

Muestra los resultados del bloque de medidas:

- Ranking de productos más vendidos.
- Gastos de envío trimestrales de 2014.
- Beneficio promedio de productos de Art sin pedidos críticos.
- Clientes de Suiza con ventas acumuladas superiores a 1.000 dólares.

### Dashboard 2: cuadro de mandos general

El Dashboard 2 está diseñado para una lectura global del negocio:

- Tarjetas con ventas, beneficio, unidades, coste de envío, margen y crecimiento interanual.
- Ventas por categoría y mes en 2014.
- Comparación de ventas 2013 frente a 2012 para Labels, Copiers y Storage.
- Dispersión de ventas, beneficio y descuento por región.
- Mapa de ventas por país y mercado.
- Medidores de descuento, coste de envío y unidades vendidas.
- Segmentadores de país, categoría y año.

## Respuestas destacadas

| Consulta | Resultado |
| --- | --- |
| Producto en la quinta posición del ranking | CANON Image Class 2200 — 61.600 dólares |
| Gastos de envío acumulados en mayo de 2014 | 19.548,64 dólares |
| Año y mercado con menor beneficio | 2012, mercado EMEA — -2,49 dólares |
| Clientes de Suiza con ventas superiores a 1.000 dólares | 8 clientes |
| Cliente no profesional con mayor importe | Anne McFarland — 3.933 dólares |
| Mes con mayor promedio de gastos de envío | Agosto — 27,92 dólares |
| Mes de 2013 con mayor descenso de ventas | Abril, subcategoría Copiers — -9.816 dólares |
| Región con menor descuento acumulado | Canada — beneficio total 17.817,39 dólares |
| Descuento total de Furniture | 937.020 dólares |

## Cómo abrir el proyecto

1. Instalar **Microsoft Power BI Desktop**.
2. Abrir [`src/ProyectoBI.pbix`](src/ProyectoBI.pbix).
3. Revisar las páginas **Dashboard 1 - Medidas DAX** y **Dashboard 2 - Cuadro de mandos**.
4. Utilizar los segmentadores y los drill-down de las jerarquías para explorar el informe.

No es necesario restaurar dependencias externas: el archivo `.pbix` contiene el modelo y el informe. El CSV original también se incluye en [`data/SuperStoreOrders.csv`](data/SuperStoreOrders.csv) para consultar la fuente.
