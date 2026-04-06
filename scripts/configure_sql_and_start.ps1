# Script para configurar SQL y reiniciar backend
# Ejecutar: .\scripts\configure_sql_and_start.ps1

Write-Host "======================================" -ForegroundColor Cyan
Write-Host "Configurando SQL Context Service" -ForegroundColor Cyan
Write-Host "======================================" -ForegroundColor Cyan

$envFile = ".env"

# Verificar si .env existe
if (-not (Test-Path $envFile)) {
    Write-Host "[ERROR] Archivo .env no encontrado" -ForegroundColor Red
    exit 1
}

# Leer contenido actual
$content = Get-Content $envFile -Raw

# Configuración SQL
$sqlConfig = @"

# ========================================
# AZURE SQL DATABASE CONFIGURATION
# ========================================
DB_ENABLED=true
DB_SERVER=serversql-coa-dev-westus-02.database.windows.net
DB_NAME=sqldb-est-proy-dev-eastus-001
DB_USER=omarmvmcoadb
DB_PASSWORD=Klj?2026#SqlCoA
DB_DRIVER=ODBC Driver 18 for SQL Server
DB_PORT=1433
DB_TIMEOUT=30
"@

# Verificar si ya existe configuración SQL
if ($content -match "DB_ENABLED=") {
    Write-Host "[INFO] Configuración SQL ya existe en .env" -ForegroundColor Yellow
    
    # Actualizar DB_ENABLED a true si está en false
    if ($content -match "DB_ENABLED=false") {
        $content = $content -replace "DB_ENABLED=false", "DB_ENABLED=true"
        Set-Content $envFile -Value $content -NoNewline
        Write-Host "[OK] DB_ENABLED cambiado a true" -ForegroundColor Green
    } else {
        Write-Host "[OK] DB_ENABLED ya está en true" -ForegroundColor Green
    }
} else {
    # Agregar configuración SQL al final del archivo
    Add-Content $envFile -Value $sqlConfig
    Write-Host "[OK] Configuración SQL agregada a .env" -ForegroundColor Green
}

Write-Host ""
Write-Host "======================================" -ForegroundColor Cyan
Write-Host "Verificando variables SQL" -ForegroundColor Cyan
Write-Host "======================================" -ForegroundColor Cyan

$envContent = Get-Content $envFile
$envContent | Select-String -Pattern "^DB_" | ForEach-Object {
    $line = $_.Line
    # Ocultar password
    if ($line -match "DB_PASSWORD=") {
        $line = "DB_PASSWORD=***"
    }
    Write-Host "  $line" -ForegroundColor Gray
}

Write-Host ""
Write-Host "======================================" -ForegroundColor Cyan
Write-Host "Listo para iniciar backend" -ForegroundColor Cyan
Write-Host "======================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "El backend se iniciará con SQL Context habilitado." -ForegroundColor Green
Write-Host "Busca en los logs:" -ForegroundColor Yellow
Write-Host "  - 'Historical SQL context service enabled'" -ForegroundColor Gray
Write-Host "  - '[SQL CONTEXT] Searching for similar projects...'" -ForegroundColor Gray
Write-Host "  - '[SQL CONTEXT] Found X similar projects'" -ForegroundColor Gray
Write-Host ""
Write-Host "Presiona Enter para continuar o Ctrl+C para cancelar..."
$null = Read-Host

Write-Host ""
Write-Host "Iniciando backend en modo desarrollo..." -ForegroundColor Cyan
Write-Host "URL: http://localhost:8000" -ForegroundColor Green
Write-Host "Docs: http://localhost:8000/docs" -ForegroundColor Green
Write-Host ""

# Activar entorno virtual e iniciar backend
cd C:\Users\omar.vargas\Documents\Global_mvm\tool-estimacion
.\.venv\Scripts\Activate.ps1
python -m uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000
