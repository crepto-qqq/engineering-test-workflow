[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [string] $ProjectPath,

    [ValidateSet('Learning', 'Engineering')]
    [string] $Mode = 'Learning'
)

$ErrorActionPreference = 'Stop'
$skillPath = Split-Path -Parent $PSScriptRoot
$folder = if ($Mode -eq 'Learning') { 'assets/learning' } else { 'assets/templates' }
$templatePath = Join-Path $skillPath $folder
$projectDirectory = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($ProjectPath)
$projectDirectory = [System.IO.Path]::GetFullPath($projectDirectory)
$skillDirectory = [System.IO.Path]::GetFullPath($skillPath).TrimEnd('\', '/')
$comparisonPath = $projectDirectory.TrimEnd('\', '/')
$skillPrefix = $skillDirectory + [System.IO.Path]::DirectorySeparatorChar

if ($comparisonPath -eq $skillDirectory -or
    $comparisonPath.StartsWith($skillPrefix, [System.StringComparison]::OrdinalIgnoreCase)) {
    throw 'Choose a project directory outside the skill repository.'
}

$templates = @(Get-ChildItem -LiteralPath $templatePath -File -Filter '*.md' | Sort-Object Name)
if ($templates.Count -eq 0) {
    throw "No project templates found at $templatePath."
}

[System.IO.Directory]::CreateDirectory($projectDirectory) | Out-Null

foreach ($template in $templates) {
    $destination = Join-Path $projectDirectory $template.Name
    if ([System.IO.File]::Exists($destination)) {
        Write-Output "Kept $destination"
        continue
    }

    $temporaryFile = Join-Path $projectDirectory ('.template-' + [Guid]::NewGuid().ToString('N'))
    try {
        [System.IO.File]::Copy($template.FullName, $temporaryFile)
        try {
            [System.IO.File]::Move($temporaryFile, $destination)
            Write-Output "Created $destination"
        }
        catch [System.IO.IOException] {
            if (-not [System.IO.File]::Exists($destination)) {
                throw
            }
            Write-Output "Kept $destination"
        }
    }
    finally {
        [System.IO.File]::Delete($temporaryFile)
    }
}
