$bin="C:\Program Files\Microsoft Power BI Desktop\bin"
Add-Type -Path "$bin\Microsoft.PowerBI.Tabular.dll"
$port = (Get-ChildItem "$env:LOCALAPPDATA\Microsoft\Power BI Desktop\AnalysisServicesWorkspaces" -Recurse -Filter msmdsrv.port.txt | Sort-Object LastWriteTime -Descending | Select-Object -First 1 | % { [IO.File]::ReadAllText($_.FullName,[Text.Encoding]::Unicode) }).Trim()
$srv = New-Object Microsoft.AnalysisServices.Tabular.Server
$srv.Connect("Data Source=localhost:$port")
$m = $srv.Databases[0].Model
$t = $m.Tables["_Medidas"]
@($t.Measures | ? { $_.Name -match "Ã|Â" }) | % { [void]$t.Measures.Remove($_) }

function Set-Measure($name, $expr, $fmt, $desc, $folder) {
  $ms = $t.Measures[$name]
  if ($ms -eq $null) { $ms = New-Object Microsoft.AnalysisServices.Tabular.Measure; $ms.Name = $name; $t.Measures.Add($ms) }
  $ms.Expression = $expr
  if ($fmt) { $ms.FormatString = $fmt }
  if ($desc) { $ms.Description = $desc }
  if ($folder) { $ms.DisplayFolder = $folder }
}

# --- Nuevas medidas ---
Set-Measure "% Variación Ventas" "DIVIDE([Diferencia Ventas], [Ventas Año Anterior])" "+0.0%;-0.0%;0.0%" "Variación porcentual de las ventas respecto al mismo periodo del año anterior." "Variación"
Set-Measure "Color Variación Ventas" @"
VAR d = [Diferencia Ventas]
RETURN
    SWITCH(
        TRUE(),
        ISBLANK(d), BLANK(),
        d > 0, "#3DDC97",
        d < 0, "#FF6B6B",
        "#E8ECF8"
    )
"@ $null "Color de texto (verde/rojo) según el signo de la diferencia de ventas. Formato condicional de la tabla 2013 vs 2012." "Formato condicional"
Set-Measure "Color Beneficio Arte" @"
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
"@ $null "Color de fondo de la matriz de Arte: rojo si el beneficio es negativo, escala de verdes si es positivo." "Formato condicional"
Set-Measure "Color Texto Beneficio Arte" @"
VAR v = [Beneficio Promedio Art]
RETURN
    SWITCH(
        TRUE(),
        ISBLANK(v), BLANK(),
        v < 0,  "#FFFFFF",
        v >= 20, "#FFFFFF",
        "#0B1022"
    )
"@ $null "Color del texto de la matriz de Arte para mantener contraste con el fondo condicional." "Formato condicional"
Set-Measure "Crec. Ventas vs Año Ant." @"
VAR anio = MAX('Date'[Año])
VAR actual = CALCULATE([Total Ventas], REMOVEFILTERS('Date'), 'Date'[Año] = anio)
VAR anterior = CALCULATE([Total Ventas], REMOVEFILTERS('Date'), 'Date'[Año] = anio - 1)
RETURN
    DIVIDE(actual - anterior, anterior)
"@ "+0.0%;-0.0%;0.0%" "Crecimiento de ventas del último año del contexto (o del año seleccionado) frente al año anterior. KPI del Dashboard 2." "Variación"
Set-Measure "Nº Pedidos" "DISTINCTCOUNT(FactSales[order_id])" "#,0" "Número de pedidos distintos. KPI del Dashboard 2." $null

# --- Formatos de las medidas existentes ---
$fmts = @{ "Total Ventas"="#,0"; "Ventas Año Anterior"="#,0"; "Diferencia Ventas"="+#,0;-#,0;0"; "Beneficio Total"="#,0";
  "Margen %"="0.0%"; "Promedio de gastos de envío"="#,0.00"; "Beneficio Promedio Art"="#,0.00"; "Total Gastos Envio"="#,0";
  "Importe Total Descuento"="#,0"; "Gastos de envio trimestres 2014"="#,0"; "Unidades Vendidas"="#,0" }
foreach ($k in $fmts.Keys) { $t.Measures[$k].FormatString = $fmts[$k] }

# --- Tabla calculada Clientes Suiza con Segmento ---
$ct = $m.Tables["Clientes Suiza"]
$ct.Partitions[0].Source.Expression = @"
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
"@
$ct.RequestRefresh([Microsoft.AnalysisServices.Tabular.RefreshType]::Calculate)
$r = $m.SaveChanges()
"Saved. Columns: " + (($ct.Columns | % Name) -join ", ")
$srv.Disconnect()
