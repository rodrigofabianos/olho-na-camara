# Instalador do Olho na Câmara (Windows PowerShell). Só biblioteca padrão do Python.
# Uso: .\install.ps1 [-Completo] [-Cidade para-de-minas]
param(
    [switch]$Completo,
    [string]$Cidade = "para-de-minas"
)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$Python = $null
foreach ($candidato in @("py", "python", "python3")) {
    if (Get-Command $candidato -ErrorAction SilentlyContinue) { $Python = $candidato; break }
}
if (-not $Python) {
    Write-Error "Python não encontrado. Instale o Python 3.11 ou mais novo (python.org) e rode de novo."
}
& $Python -c "import sys; assert sys.version_info >= (3, 11), 'Python 3.11+ é necessário'; print('Python', sys.version.split()[0], 'OK.')"

New-Item -ItemType Directory -Force dados, site, cache | Out-Null

if ($Completo) {
    Write-Host "Coleta completa da cidade '$Cidade' (pode levar alguns minutos)..."
    & $Python -m olho_na_camara atualizar --cidade $Cidade
} elseif ((Test-Path "dados\olho-na-camara.sqlite3") -or (Test-Path "dados\olho-na-camara.sqlite3.b64")) {
    Write-Host "Banco de demonstração encontrado: gerando o site sem coletar de novo."
    & $Python -m olho_na_camara gerar --cidade $Cidade
} else {
    Write-Host "Coleta de teste limitada (2 páginas por endpoint)..."
    & $Python -m olho_na_camara atualizar --cidade $Cidade --limite-paginas 2
}

Write-Host ""
Write-Host "Pronto. Abra o site em: site\$Cidade\index.html"
Write-Host "Para pré-visualizar: $Python -m olho_na_camara servir --cidade $Cidade"
Write-Host "Para atualizar e republicar: $Python -m olho_na_camara atualizar --cidade $Cidade"
