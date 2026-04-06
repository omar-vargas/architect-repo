# Script de inicio rápido para el frontend Streamlit
# Uso: .\start_frontend.ps1

Write-Host "==================================" -ForegroundColor Cyan
Write-Host "  Frontend Streamlit - PoC EPM  " -ForegroundColor Cyan
Write-Host "==================================" -ForegroundColor Cyan
Write-Host ""

# Verificar si estamos en la carpeta correcta
if (-not (Test-Path ".\frontend_streamlit\app.py")) {
    Write-Host "Error: Ejecuta este script desde la raíz del proyecto" -ForegroundColor Red
    Write-Host "Ubicación esperada: tool-estimacion\" -ForegroundColor Yellow
    exit 1
}

# Navegar a la carpeta del frontend
Set-Location .\frontend_streamlit

Write-Host "1. Verificando entorno virtual..." -ForegroundColor Yellow

# Verificar si existe el entorno virtual
if (-not (Test-Path ".\.venv\Scripts\Activate.ps1")) {
    Write-Host "   No se encontró entorno virtual. Creándolo..." -ForegroundColor Yellow
    python -m venv .venv
    
    if ($LASTEXITCODE -ne 0) {
        Write-Host "   Error al crear el entorno virtual" -ForegroundColor Red
        exit 1
    }
    
    Write-Host "   Entorno virtual creado" -ForegroundColor Green
}

# Activar entorno virtual
Write-Host "2. Activando entorno virtual..." -ForegroundColor Yellow
& .\.venv\Scripts\Activate.ps1

# Instalar dependencias
Write-Host "3. Instalando dependencias..." -ForegroundColor Yellow
pip install -r requirements.txt --quiet

if ($LASTEXITCODE -ne 0) {
    Write-Host "   Error al instalar dependencias" -ForegroundColor Red
    exit 1
}

Write-Host "   Dependencias instaladas" -ForegroundColor Green

# Iniciar Streamlit
Write-Host ""
Write-Host "==================================" -ForegroundColor Cyan
Write-Host "  Iniciando Streamlit...         " -ForegroundColor Cyan
Write-Host "==================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "URL: http://localhost:8501" -ForegroundColor Green
Write-Host "Presiona Ctrl+C para detener" -ForegroundColor Yellow
Write-Host ""

streamlit run app.py
