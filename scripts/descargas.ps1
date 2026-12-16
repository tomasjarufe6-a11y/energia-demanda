<#
Descargas largas del Coordinador (reanudables): parar, seguir y ver el estado.

  powershell -File scripts\descargas.ps1 estado
  powershell -File scripts\descargas.ps1 parar
  powershell -File scripts\descargas.ps1 seguir

Cada descarga anota lo que ya bajó (caché por día y data/interim/bess/cmg_v2/_estado.jsonl), así que
"parar" no pierde nada y "seguir" retoma donde quedó. "seguir" lanza un corredor en segundo plano
que corre en orden (prioridad del Proyecto C primero):
  1. CMg v2 2023-01-01 → 2024-07-14 (8 barras)
  2. CMg v2 2018-01-01 → 2022-12-31 (8 barras; va de lo más reciente hacia atrás)
  3. Demanda v2 (real y programada) 2018 → hoy
Si ya hay una descarga corriendo, el corredor espera a que termine antes de empezar.
#>
param([Parameter(Mandatory = $true)][ValidateSet("estado", "parar", "seguir", "correr")][string]$Accion)

$Repo = Split-Path -Parent $PSScriptRoot
$Log = Join-Path $Repo "data\raw\coordinador\_descargas.log"
$Patron = 'energia\.ingest\.(cmg_v2|coordinador_v2|cmg_backfill)|descargas\.ps1.+correr'

function Get-Descargas {
    Get-CimInstance Win32_Process |
        Where-Object { $_.CommandLine -match $Patron -and $_.ProcessId -ne $PID }
}

function Stop-Arbol([int]$Id) {
    Get-CimInstance Win32_Process -Filter "ParentProcessId=$Id" | ForEach-Object { Stop-Arbol $_.ProcessId }
    Stop-Process -Id $Id -Force -ErrorAction SilentlyContinue
}

switch ($Accion) {
    "estado" {
        $p = @(Get-Descargas)
        if ($p.Count -eq 0) { "Ninguna descarga corriendo." }
        else { "Corriendo:"; $p | ForEach-Object { "  PID $($_.ProcessId): $($_.CommandLine)" } }
        $est = Join-Path $Repo "data\interim\bess\cmg_v2\_estado.jsonl"
        if (Test-Path $est) { "CMg v2: $((Get-Content $est | Measure-Object -Line).Lines) días listos (de ~2.386)" }
        foreach ($r in "demanda_sistema_real", "demanda_programada_sistema") {
            $d = Join-Path $Repo "data\raw\coordinador\v2\$r"
            if (Test-Path $d) { "Demanda v2 ${r}: $((Get-ChildItem $d -Filter *.json | Where-Object Name -notmatch 'meta').Count) días" }
        }
        if (Test-Path $Log) { "Últimas líneas del corredor:"; Get-Content $Log -Tail 3 }
    }
    "parar" {
        $p = @(Get-Descargas)
        if ($p.Count -eq 0) { "No había descargas corriendo."; break }
        # Primero el corredor (para que no lance la siguiente etapa), después el resto.
        $p | Sort-Object { $_.CommandLine -notmatch 'correr' } | ForEach-Object { Stop-Arbol $_.ProcessId }
        Start-Sleep -Seconds 2
        if (@(Get-Descargas).Count -eq 0) { "Descargas detenidas. Retoma con: scripts\descargas.ps1 seguir" }
        else { "Quedaron procesos vivos:"; Get-Descargas | ForEach-Object { "  PID $($_.ProcessId)" } }
    }
    "seguir" {
        if (@(Get-Descargas | Where-Object CommandLine -match 'correr').Count -gt 0) { "El corredor ya está corriendo."; break }
        Start-Process powershell -WindowStyle Hidden -ArgumentList @(
            "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", $PSCommandPath, "correr")
        "Corredor lanzado en segundo plano. Log: $Log"
    }
    "correr" {
        Set-Location $Repo
        # Espera a que terminen descargas lanzadas antes (fuera del corredor).
        while (@(Get-Descargas | Where-Object CommandLine -notmatch 'correr').Count -gt 0) { Start-Sleep -Seconds 60 }
        $etapas = @(
            @("energia.ingest.cmg_v2", "--start", "2023-01-01", "--end", "2024-07-14", "--max-calls", "20000"),
            @("energia.ingest.cmg_v2", "--start", "2018-01-01", "--end", "2022-12-31", "--max-calls", "20000"),
            @("energia.ingest.coordinador_v2", "--start", "2018-01-01", "--end", (Get-Date).AddDays(-1).ToString("yyyy-MM-dd"))
        )
        foreach ($e in $etapas) {
            "$(Get-Date -Format s) inicio: $($e -join ' ')" | Add-Content $Log
            & uv run python -m @e *>> $Log
            "$(Get-Date -Format s) fin ($LASTEXITCODE): $($e[0]) $($e[2])" | Add-Content $Log
        }
    }
}
