# Crea el entorno virtual e instala las dependencias del reto 4.
# Uso (PowerShell, dentro de la carpeta reto4):  .\preparar_entorno.ps1
$ErrorActionPreference = "Stop"

# Compatible con Windows PowerShell 5.1 y PowerShell 7
if (Get-Command py -ErrorAction SilentlyContinue) { $py = "py -3.12" } else { $py = "python" }
Write-Host "Usando: $py"
Invoke-Expression "$py -m venv .venv"
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src\comprobar_entorno.py
