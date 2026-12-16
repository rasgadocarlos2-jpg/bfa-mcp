param(
    [Parameter(Mandatory=$true)][string]$Version,
    [string]$Title
)

$ErrorActionPreference = "Stop"

if ($Version -notmatch '^v\d+\.\d+(\.\d+)?$') {
    throw "Version must look like v1.3 or v1.3.0"
}

$lastTag = git describe --tags --abbrev=0 2>$null
if (-not $lastTag) { $range = "HEAD" } else { $range = "$lastTag..HEAD" }

Write-Host "Commits since $lastTag :" -ForegroundColor Cyan
$log = git log $range --pretty=format:"- %s"
if (-not $log) { throw "No commits since $lastTag — nothing to release." }
$log | Write-Host

$notesFile = Join-Path $env:TEMP "release-$Version.md"
$titleLine = if ($Title) { $Title } else { $Version }
"## $titleLine`n`n$log" | Set-Content -Path $notesFile -Encoding utf8

git tag $Version
git push origin $Version

gh release create $Version --title $titleLine --notes-file $notesFile
Write-Host "Published $Version" -ForegroundColor Green
