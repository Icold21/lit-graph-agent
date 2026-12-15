param(
    [string]$StartFile = "",
    [string]$DoneFile = "",
    [string]$Title = "LitGraphAgentDemo"
)

$ErrorActionPreference = "Continue"
$Host.UI.RawUI.WindowTitle = $Title
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new()
$OutputEncoding = [System.Text.UTF8Encoding]::new()

$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $Root
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONWARNINGS = "ignore"

Clear-Host
if ($StartFile) {
    while (-not (Test-Path $StartFile)) {
        Start-Sleep -Milliseconds 100
    }
}

function Type-Command([string]$text) {
    Write-Host ""
    Write-Host "PS> " -NoNewline -ForegroundColor DarkGray
    foreach ($ch in $text.ToCharArray()) {
        Write-Host $ch -NoNewline -ForegroundColor White
        Start-Sleep -Milliseconds 12
    }
    Write-Host ""
}

function Section([string]$title) {
    Write-Host ""
    Write-Host "--- $title ---" -ForegroundColor Cyan
}

Write-Host "  LitGraphAgent - live demo" -ForegroundColor Green
Write-Host "  Тема -> проверенные источники -> граф концептов -> библиография" -ForegroundColor DarkGray
Start-Sleep -Milliseconds 900

Section "Версия CLI"
Type-Command "litgraph --version"
litgraph --version 2>$null
Start-Sleep -Milliseconds 900

Section "Пять ролей и зоны ответственности"
Type-Command "litgraph --team"
litgraph --team 2>$null
Start-Sleep -Milliseconds 1800

Section "QA реального vault"
Type-Command "litgraph --check --id transformer_circuits"
litgraph --check --id transformer_circuits 2>$null
Start-Sleep -Milliseconds 1800

Section "Файлы vault и concept hub"
Type-Command "Get-ChildItem vaults\transformer_circuits | Select-Object Name"
Get-ChildItem vaults\transformer_circuits | Select-Object Name | Format-Table -AutoSize
Start-Sleep -Milliseconds 900
Type-Command "Get-Content 'vaults\transformer_circuits\Concepts\Mechanistic interpretability.md' -TotalCount 12"
Get-Content 'vaults\transformer_circuits\Concepts\Mechanistic interpretability.md' -TotalCount 12 -Encoding UTF8
Start-Sleep -Milliseconds 1800

Section "Тесты"
Type-Command "python -m pytest -q"
python -m pytest -q 2>$null
Start-Sleep -Milliseconds 1300

Section "Независимый пересчёт метрик"
Type-Command "python benchmarks\verify_metrics.py --bootstrap 5000"
python benchmarks\verify_metrics.py --bootstrap 5000 2>$null
Start-Sleep -Milliseconds 2200

Write-Host ""
Write-Host "Готово: CLI, реальный vault, 80 тестов и независимый пересчёт метрик." -ForegroundColor Green
Write-Host "Репозиторий: github.com/Icold21/lit-graph-agent" -ForegroundColor Cyan
if ($DoneFile) {
    Set-Content -Path $DoneFile -Value "done"
}
Start-Sleep -Seconds 2
