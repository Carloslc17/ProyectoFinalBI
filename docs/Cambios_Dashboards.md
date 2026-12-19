# Rediseño de los dashboards – SuperStore 2011-2014

Archivo modificado: `src/PracticaFinal2.pbix` (rama `feat/rediseno-dashboards`).
Las dos páginas están en **Full HD (1920 × 1080)**. El Dashboard 2 estaba a 2560 × 1440 y se ha reescalado.

| Dashboard 1 | Dashboard 2 |
|---|---|
| ![Dashboard 1](img/dashboard1.jpg) | ![Dashboard 2](img/dashboard2.jpg) |

---

## 1. Tema visual: oscuro

**Elección: tema oscuro ("SuperStore Dark").**

Por qué:
- El informe ya tenía una identidad oscura (azul marino con acentos de degradado). Mantenerla da continuidad y hacía falta menos trabajo para que quedara coherente.
- En un cuadro de mandos que se mira en pantalla o en un proyector, un fondo oscuro cansa menos la vista. Además, los colores de estado (verde/rojo), los KPI y las series resaltan mucho más.
- Con un fondo oscuro, el formato condicional (rojo y escala de verdes en la matriz, verde/rojo en la tabla de ventas) es lo primero que ve el usuario. Ese es justo el objetivo.

Qué incluye el tema (`Report/StaticResources/RegisteredResources/SuperStoreDark.json`):

| Rol | Color |
|---|---|
| Fondo de página | `#0B1124` → `#080B18` (degradado) |
| **Barra superior (cabecera)** | degradado índigo `#1B2658` → violeta `#2E2162` + línea de acento cian → violeta → ámbar |
| Tarjetas / visuales | `#141B38`, borde `#2A3566`, esquinas redondeadas de 14 px |
| Texto principal / secundario | `#E8ECF8` / `#9AA4C7` |
| Series (dataColors) | cian `#4CC9F0`, violeta `#9D7BFF`, verde `#3DDC97`, ámbar `#F7B267`, rosa `#FF6B9A`… |
| Positivo / negativo | `#3DDC97` / `#FF6B6B` |

- La **cabecera** es una franja de 104 px con un color distinto al del resto del fondo, rematada con una línea de acento. Contiene el título (24 pt, negrita) y el subtítulo (11 pt).
- El título y el subtítulo son **cuadros de texto editables**: ya no forman parte de la imagen de fondo como antes.
- La imagen de fondo nueva es `Fondo_SuperStore_1920x1080.png`. Es la misma en las dos páginas.

---

## 2. Medidas DAX creadas

Todas están en la tabla `_Medidas`. También se ha dado formato (separador de miles, %, decimales) a las medidas que ya existían.

### 2.1 `Color Beneficio Arte`
- **Qué calcula:** el color de fondo de cada celda de la matriz de Arte. Rojo si el beneficio es negativo y una escala de 4 verdes (del claro al oscuro) si es positivo. Los umbrales salen de la distribución real de los datos: mediana ≈ 9,7 y p75 ≈ 15,8.
- **Dónde se usa:** Dashboard 1 → matriz *Beneficio promedio de productos de Arte por mercado* → formato condicional → *Color de fondo* → *Valor del campo*.
```dax
Color Beneficio Arte =
VAR v = [Beneficio Promedio Art]
RETURN
    SWITCH(
        TRUE(),
        ISBLANK(v), BLANK(),
        v < 0,  "#F05252",
        v < 5,  "#C6F6D5",
        v < 10, "#86E3A8",
        v < 20, "#3FC97A",
        "#15A150"
    )
```

### 2.2 `Color Texto Beneficio Arte`
- **Qué calcula:** el color del texto de la misma matriz. Blanco sobre el rojo y el verde oscuro, azul marino sobre los verdes claros, para que siempre se lea bien.
- **Dónde se usa:** Dashboard 1 → matriz de Arte → *Color de fuente* → *Valor del campo*.
```dax
Color Texto Beneficio Arte =
VAR v = [Beneficio Promedio Art]
RETURN
    SWITCH(
        TRUE(),
        ISBLANK(v), BLANK(),
        v < 0,  "#FFFFFF",
        v >= 20, "#FFFFFF",
        "#0B1022"
    )
```

### 2.3 `% Variación Ventas`  (formato `+0.0%;-0.0%;0.0%`)
- **Qué calcula:** la variación porcentual de las ventas frente al mismo periodo del año anterior. En la tabla filtrada a 2013 equivale a la variación de 2013 respecto a 2012.
- **Dónde se usa:** Dashboard 2 → tabla *Ventas 2013 vs 2012 por subcategoría* → nueva columna **% Variación**.
```dax
% Variación Ventas =
DIVIDE([Diferencia Ventas], [Ventas Año Anterior])
```

### 2.4 `Color Variación Ventas`
- **Qué calcula:** verde si la diferencia de ventas es positiva y rojo si es negativa.
- **Dónde se usa:** Dashboard 2 → tabla 2013 vs 2012 → *Color de fuente* de las columnas **Diferencia** y **% Variación**.
```dax
Color Variación Ventas =
VAR d = [Diferencia Ventas]
RETURN
    SWITCH(
        TRUE(),
        ISBLANK(d), BLANK(),
        d > 0, "#3DDC97",
        d < 0, "#FF6B6B",
        "#E8ECF8"
    )
```

### 2.5 `Crec. Ventas vs Año Ant.`  (formato `+0.0%;-0.0%;0.0%`)
- **Qué calcula:** el crecimiento de las ventas del año seleccionado (o del último año, 2014, si no hay ninguno seleccionado) frente al año anterior. Respeta el resto de filtros (país, categoría).
- **Dónde se usa:** Dashboard 2 → tarjeta de KPIs → *Crec. ventas vs año ant.*
```dax
Crec. Ventas vs Año Ant. =
VAR anio = MAX('Date'[Año])
VAR actual = CALCULATE([Total Ventas], REMOVEFILTERS('Date'), 'Date'[Año] = anio)
VAR anterior = CALCULATE([Total Ventas], REMOVEFILTERS('Date'), 'Date'[Año] = anio - 1)
RETURN
    DIVIDE(actual - anterior, anterior)
```

### 2.6 `Nº Pedidos`  (formato `#,0`)
- **Qué calcula:** el número de pedidos distintos.
- **Dónde se usa:** Dashboard 2 → tarjeta de KPIs → *Nº Pedidos*.
```dax
Nº Pedidos =
DISTINCTCOUNT(FactSales[order_id])
```

### 2.7 Tabla calculada `Clientes Suiza` (modificada)
Se añade `'Customer'[segment]` al `SUMMARIZE` para poder mostrar el **Segmento** en la tabla de clientes de Suiza:
```dax
Clientes Suiza =
CALCULATETABLE(
    FILTER(
        ADDCOLUMNS(
            SUMMARIZE('FactSales', 'Customer'[CustomerSK], 'Customer'[customer_name], 'Customer'[segment]),
            "Importe acumulado", CALCULATE(SUM('FactSales'[sales]))
        ),
        [Importe acumulado] > 1000
    ),
    'Territory'[country] = "Switzerland"
)
```

---

## 3. Dashboard 1 – "Dashboard 1 - Medidas DAX"

- **Cabecera:** título y subtítulo pedidos.
- **Matriz de beneficio de Arte:**
  - Formato condicional en el fondo de las celdas (y en los totales): rojo si es negativo y verdes según el valor si es positivo (medidas 2.1 y 2.2).
  - Jerarquía de filas **Año → Trimestre → Mes**. Al abrir solo se ve el nivel Año, con botones **+** para desplegar y **–** para contraer.
- **Tabla de clientes de Suiza:** nueva columna **Segmento** y formato de miles en las ventas.
- **Diseño:** los cuatro visuales están en tarjetas redondeadas y alineadas en una rejilla de 24 px. Todos tienen títulos y subtítulos que explican qué muestran (por ejemplo, que la medida de Arte excluye los pedidos *Critical*). Las tablas usan filas alternas y cabeceras resaltadas, y el gráfico de líneas lleva colores cian y ámbar.

## 4. Dashboard 2 – "Dashboard 2 - Cuadro de mandos general"

- **Cabecera:** título, subtítulo y los segmentadores colocados en la propia barra.
- **Segmentador de categorías:** desplegable con las tres categorías (Furniture, Office Supplies, Technology). Tiene **exactamente el mismo estilo** que el de países, que también se ha rediseñado. Se ha quitado la opción "(En blanco)".
- **Tabla de ventas 2013 vs 2012:**
  - Columnas renombradas: Mes, Subcategoría, Ventas 2013, Ventas 2012, Diferencia y **% Variación** (nueva, medida 2.3).
  - Texto **verde** si el valor es positivo y **rojo** si es negativo en Diferencia y % Variación (medida 2.4).
  - Orden cronológico por mes, números alineados a la derecha con separador de miles, filas alternas y fila de totales resaltada.
- **Diseño:** la página pasa de 2560 × 1440 a 1920 × 1080 con una rejilla de 3 columnas, la misma estética de tarjetas y medidores con un color propio cada uno.

## 5. Sugerencias para el Dashboard 2

| # | Elemento | Por qué | Estado |
|---|---|---|---|
| 1 | **Segmentador de Año** en la cabecera | Permite analizar cualquier año sin editar filtros. Con *Editar interacciones* no afecta a los dos visuales que tienen el año fijo (gráfico 2014 y tabla 2013 vs 2012), así que siguen siendo correctos. | ✅ Hecho |
| 2 | **KPI "Crec. ventas vs año ant."** | El panel mostraba volúmenes pero no la tendencia. Este KPI dice de un vistazo si el negocio crece. Ejemplo: +26,3 % en 2014 y +18,5 % si se elige 2012. | ✅ Hecho |
| 3 | **KPI "Nº Pedidos"** | Pone en contexto las ventas: ayuda a saber si crecen por más pedidos o por pedidos más grandes. | ✅ Hecho |
| 4 | **"Ventas por mercado" (barras) en lugar del mapa** | El mapa clásico aparecía vacío porque los objetos visuales de mapa están deshabilitados en Power BI Desktop. Las barras ordenadas comparan mercados con más precisión y en la información sobre herramientas muestran el beneficio y el margen. | ✅ Hecho |
| 5 | **Página de obtención de detalles (drill-through) por país** | Al hacer clic derecho en un país o mercado se abriría una página con sus clientes, productos y la evolución mensual. *Cómo hacerlo:* nueva página → arrastrar `Territory[country]` al campo *Obtener detalles* → añadir tabla de clientes, gráfico de líneas mensual y KPIs. | Propuesta |
| 6 | **Información sobre herramientas en el gráfico de dispersión** | Al pasar por una región se vería un minigráfico de su evolución anual. *Cómo hacerlo:* nueva página de tipo *Información sobre herramientas* (tamaño pequeño) con un gráfico de líneas de `Total Ventas` por `Año` → asignarla en *Formato → Información sobre herramientas → Página* del gráfico de dispersión. | Propuesta |

---

## 6. Cómo se aplicaron los cambios (reproducible)

- `tools/medidas_dax.ps1`: se conecta al motor local de Power BI Desktop (TOM) con el archivo abierto, crea las medidas, aplica los formatos y modifica la tabla calculada. Después hay que guardar desde Desktop.
- `tools/rediseno_report.py`: reescribe el informe (formato PBIR dentro del `.pbix`): tema, fondo 1920 × 1080, cabeceras, visuales y segmentadores. Necesita Python con `Pillow`.
  Uso: `python tools/rediseno_report.py <entrada.pbix> <salida.pbix> [pbix_con_modelo]`.
