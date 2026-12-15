param(
    [Parameter(Mandatory = $true)]
    [string]$ToolDirectory,
    [Parameter(Mandatory = $true)]
    [string]$BackupPath,
    [string]$Python = 'python'
)

$ErrorActionPreference = 'Stop'

$tool = (Resolve-Path -LiteralPath (Join-Path $ToolDirectory 'spd_dump.exe')).Path
$loader = (Resolve-Path -LiteralPath (Join-Path $ToolDirectory 'nor_fdl1.bin')).Path
$backup = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($BackupPath)
$inspector = Join-Path $PSScriptRoot 'inspect_firmware.py'
$null = Get-Command $Python -CommandType Application

if (Test-Path -LiteralPath $backup) {
    throw 'La copia de destino ya existe.'
}
if (!(Test-Path -LiteralPath (Split-Path -Parent $backup) -PathType Container)) {
    throw 'La carpeta de destino no existe.'
}
if ((Get-FileHash -LiteralPath $loader -Algorithm SHA256).Hash -ne '53a9c699d16b55413907d08b9c9a66899717b29c70b90113c22e2846970e29b1') {
    throw 'El cargador no coincide con el validado por el prototipo.'
}

$devices = @(Get-PnpDevice -PresentOnly | Where-Object InstanceId -like 'USB\VID_1782&PID_4D00\*')
if ($devices.Count -ne 1) {
    throw 'Conecta un único dispositivo de arranque 1782:4D00.'
}
if ($devices[0].Status -ne 'OK' -or $devices[0].Service -notin 'WinUSB', 'libusbK', 'libusb0') {
    throw 'Falta un controlador compatible con libusb para 1782:4D00.'
}

$temporaryDirectory = New-Item -ItemType Directory -Path (Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString()))
$partial = Join-Path $temporaryDirectory.FullName 'lectura.partial'
try {
    & $tool --wait 3 end_data 0 fdl $loader 0x40004000 read_flash 0x80000003 0 0x400000 $partial
    if ($LASTEXITCODE -ne 0 -or !(Test-Path -LiteralPath $partial -PathType Leaf) -or (Get-Item -LiteralPath $partial).Length -ne 4MB) {
        throw 'Lectura incompleta. No se ha generado una copia validada.'
    }

    & $Python $inspector $partial --copia $backup --menu
    if ($LASTEXITCODE -ne 0) {
        throw 'El inspector no pudo validar la lectura o guardar la copia.'
    }
} finally {
    if (Test-Path -LiteralPath $partial) {
        Remove-Item -LiteralPath $partial
    }
    Remove-Item -LiteralPath $temporaryDirectory.FullName
}
