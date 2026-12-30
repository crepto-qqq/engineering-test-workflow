# Retain the original entry point and its eight engineering templates.
[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [string] $ProjectPath
)

& (Join-Path $PSScriptRoot 'Initialize-Project.ps1') -ProjectPath $ProjectPath -Mode Engineering
