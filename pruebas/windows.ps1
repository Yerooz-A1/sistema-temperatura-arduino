$ErrorActionPreference = 'Stop'
$exe = (Resolve-Path '.\SistemaTemperatura-Instalador.exe').Path
$log = Join-Path $env:TEMP 'SistemaTemperatura-instalacion-v109.log'
$base = Join-Path $env:RUNNER_TEMP 'Prueba con espacios y tildes á\SistemaTemperatura'
if (Test-Path $base) { throw 'Usar una máquina de prueba sin instalación anterior.' }
foreach ($pass in 1,2) {
    Write-Output "Prueba de instalación $pass"
    $proc = Start-Process -FilePath $exe -ArgumentList ('--test "' + $base + '"') -PassThru
    try {
        if (-not $proc.WaitForExit(180000)) {
            $proc.Kill()
            throw 'Tiempo de instalación agotado'
        }
        if ($proc.ExitCode -ne 0) { throw "Instalador: $($proc.ExitCode)" }
    } finally {
        if (Test-Path $log) { Get-Content -LiteralPath $log -Tail 50 }
    }
    $py = @(Get-ChildItem -Path $base -Recurse -File -Filter python.exe | Where-Object { Test-Path (Join-Path $_.DirectoryName 'launcher.py') })
    if ($py.Count -ne 1) { throw 'No se encontró una instalación única' }
    $interpreter = $py[0].FullName
    & $interpreter -c "import PyQt5.QtWidgets, pyqtgraph, serial, pythoncom, xlwings"
    if ($LASTEXITCODE -ne 0) { throw 'Falló la comprobación original' }
    & $interpreter -X utf8 -u "$PSScriptRoot\validar.py"
    if ($LASTEXITCODE -ne 0) { throw 'Fallo de módulos o ventana' }
}
