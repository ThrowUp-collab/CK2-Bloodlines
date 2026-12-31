<#
.SYNOPSIS
    Full inventory of files in a directory (e.g. C:\Games\Crusader Kings II).
.DESCRIPTION
    Recursively walks ALL files (including hidden and system) and collects:
    path, name, extension, size, dates (creation/modification/access), attributes.
    Optionally computes SHA-256 hash of every file (duplicate search).
    Output: inventory.csv + inventory_report.html (summary, top extensions/folders/files, duplicates).
    NOTE: This script is intentionally pure ASCII so Windows PowerShell 5.1
    parses it correctly regardless of file encoding (no BOM required).
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\ck2_inventory.ps1 -Root "C:\Games\Crusader Kings II"
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\ck2_inventory.ps1 -Root "C:\Games\Crusader Kings II" -Hash
#>
param(
    [Parameter(Mandatory = $true)]
    [string]$Root,
    [string]$OutDir = "",
    [switch]$Hash
)

$ErrorActionPreference = "Continue"
$root = (Resolve-Path -LiteralPath $Root -ErrorAction Stop).Path
if (-not $OutDir) { $OutDir = Join-Path (Get-Location) "ck2_inventory_output" }
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

Write-Host "Inventory: $root"
$sw = [System.Diagnostics.Stopwatch]::StartNew()

$files = New-Object System.Collections.ArrayList
$errors = New-Object System.Collections.ArrayList

# Recursive walk with handling of inaccessible folders
$stack = New-Object System.Collections.Stack
$stack.Push($root)
while ($stack.Count -gt 0) {
    $dir = $stack.Pop()
    try {
        foreach ($f in [System.IO.Directory]::EnumerateFiles($dir)) {
            try {
                $info = New-Object System.IO.FileInfo $f
                $rec = [ordered]@{
                    RelativePath   = $info.FullName.Substring($root.Length).TrimStart('\')
                    FullName       = $info.FullName
                    Name           = $info.Name
                    Extension      = $info.Extension.ToLower()
                    Size           = $info.Length
                    CreationTime   = $info.CreationTime.ToString("yyyy-MM-dd HH:mm:ss")
                    LastWriteTime  = $info.LastWriteTime.ToString("yyyy-MM-dd HH:mm:ss")
                    LastAccessTime = $info.LastAccessTime.ToString("yyyy-MM-dd HH:mm:ss")
                    Attributes     = $info.Attributes.ToString()
                    IsHidden       = [bool]($info.Attributes -band [System.IO.FileAttributes]::Hidden)
                    IsSystem       = [bool]($info.Attributes -band [System.IO.FileAttributes]::System)
                    IsReadOnly     = $info.IsReadOnly
                }
                if ($Hash) {
                    try {
                        $h = Get-FileHash -LiteralPath $f -Algorithm SHA256 -ErrorAction Stop
                        $rec["SHA256"] = $h.Hash
                    } catch {
                        $rec["SHA256"] = ""
                    }
                }
                [void]$files.Add([pscustomobject]$rec)
            } catch {
                [void]$errors.Add([pscustomobject]@{ Path = $f; Error = $_.Exception.Message })
            }
        }
        foreach ($d in [System.IO.Directory]::EnumerateDirectories($dir)) {
            $stack.Push($d)
        }
    } catch {
        [void]$errors.Add([pscustomobject]@{ Path = $dir; Error = "folder inaccessible: $($_.Exception.Message)" })
    }
}

$totalSize = ($files | Measure-Object -Property Size -Sum).Sum
if ($null -eq $totalSize) { $totalSize = 0 }
$elapsed = $sw.Elapsed
Write-Host ("Files found: {0:N0}  ({1:N0} bytes), errors: {2}, elapsed: {3:N1}s" -f $files.Count, $totalSize, $errors.Count, $elapsed.TotalSeconds)

# CSV (UTF-8 with BOM in PS 5.1, so Excel opens Cyrillic paths correctly)
$csv = Join-Path $OutDir "inventory.csv"
$files | Export-Csv -LiteralPath $csv -NoTypeInformation -Encoding UTF8
Write-Host "CSV: $csv"

# Summary data
$byExt = $files | Group-Object Extension | ForEach-Object {
    [pscustomobject]@{
        Extension = if ($_.Name) { $_.Name } else { "(no extension)" }
        Count     = $_.Count
        Size      = ($_.Group | Measure-Object -Property Size -Sum).Sum
    }
} | Sort-Object Size -Descending

$byFolder = $files | ForEach-Object {
    $top = ($_.RelativePath -split '\\')[0]
    [pscustomobject]@{ Folder = $top; Size = $_.Size }
} | Group-Object Folder | ForEach-Object {
    [pscustomobject]@{ Folder = $_.Name; Count = $_.Count; Size = ($_.Group | Measure-Object -Property Size -Sum).Sum }
} | Sort-Object Size -Descending

$largest = $files | Sort-Object Size -Descending | Select-Object -First 20
$oldest  = $files | Sort-Object LastWriteTime | Select-Object -First 10
$newest  = $files | Sort-Object LastWriteTime -Descending | Select-Object -First 10

$dupGroups = @()
$dupWasted = 0
if ($Hash) {
    $dupGroups = @($files | Where-Object { $_.SHA256 -and $_.Size -gt 0 } | Group-Object -Property SHA256, Size |
        Where-Object { $_.Count -gt 1 })
    foreach ($g in $dupGroups) { $dupWasted += ($g.Count - 1) * $g.Group[0].Size }
}

# --- HTML report ---
function Esc($s) {
    if ($null -eq $s) { return "" }
    $s = [string]$s
    $s = $s -replace '&', '&amp;'
    $s = $s -replace '<', '&lt;'
    $s = $s -replace '>', '&gt;'
    $s = $s -replace '"', '&quot;'
    return $s
}
function Human($n) {
    if ($null -eq $n) { $n = 0 }
    $units = @("B", "KB", "MB", "GB", "TB")
    $s = [double]$n
    foreach ($u in $units) {
        if ($s -lt 1024 -or $u -eq $units[-1]) {
            if ($u -eq "B") { return ("{0:N0} {1}" -f $s, $u) }
            return ("{0:N2} {1}" -f $s, $u)
        }
        $s /= 1024.0
    }
}

$css = @"
body{font-family:Segoe UI,Arial,sans-serif;margin:24px;color:#222}
h1{border-bottom:2px solid #444;padding-bottom:8px}
h2{margin-top:28px}
table{border-collapse:collapse;margin:10px 0}
td,th{border:1px solid #bbb;padding:4px 12px;text-align:left}
th{background:#eee}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums}
.meta{background:#f5f5f5;border:1px solid #ddd;padding:12px 16px;display:inline-block}
code{background:#f0f0f0;padding:1px 4px}
"@

$html = New-Object System.Collections.ArrayList
[void]$html.Add("<!DOCTYPE html><html lang=`"en`"><head><meta charset=`"utf-8`"><title>Inventory</title><style>$css</style></head><body>")
[void]$html.Add("<h1>File inventory</h1>")
[void]$html.Add("<div class=`"meta`">")
[void]$html.Add("<b>Directory:</b> <code>$(Esc $root)</code><br>")
[void]$html.Add("<b>Scan date:</b> $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')<br>")
[void]$html.Add(("<b>Total files:</b> {0:N0}<br>" -f $files.Count))
[void]$html.Add(("<b>Total size:</b> {0} ({1:N0} bytes)<br>" -f (Human $totalSize), $totalSize))
[void]$html.Add("<b>Hashing:</b> $(if ($Hash) { 'SHA-256' } else { 'off' })<br>")
[void]$html.Add(("<b>Access errors:</b> {0:N0}<br>" -f $errors.Count))
[void]$html.Add("</div>")

[void]$html.Add("<h2>Top 30 extensions</h2><table><tr><th>Extension</th><th class=`"num`">Files</th><th class=`"num`">Size</th></tr>")
foreach ($e in ($byExt | Select-Object -First 30)) {
    [void]$html.Add(("<tr><td><code>{0}</code></td><td class=`"num`">{1:N0}</td><td class=`"num`">{2}</td></tr>" -f (Esc $e.Extension), $e.Count, (Human $e.Size)))
}
[void]$html.Add("</table>")

[void]$html.Add("<h2>By top-level folder</h2><table><tr><th>Folder</th><th class=`"num`">Files</th><th class=`"num`">Size</th></tr>")
foreach ($f in $byFolder) {
    [void]$html.Add(("<tr><td><code>{0}</code></td><td class=`"num`">{1:N0}</td><td class=`"num`">{2}</td></tr>" -f (Esc $f.Folder), $f.Count, (Human $f.Size)))
}
[void]$html.Add("</table>")

[void]$html.Add("<h2>20 largest files</h2><table><tr><th class=`"num`">Size</th><th>File</th></tr>")
foreach ($f in $largest) {
    [void]$html.Add(("<tr><td class=`"num`">{0}</td><td><code>{1}</code></td></tr>" -f (Human $f.Size), (Esc $f.RelativePath)))
}
[void]$html.Add("</table>")

[void]$html.Add("<h2>10 oldest by modification date</h2><ul>")
foreach ($f in $oldest) { [void]$html.Add(("<li>{0} - <code>{1}</code></li>" -f $f.LastWriteTime, (Esc $f.RelativePath))) }
[void]$html.Add("</ul><h2>10 newest by modification date</h2><ul>")
foreach ($f in $newest) { [void]$html.Add(("<li>{0} - <code>{1}</code></li>" -f $f.LastWriteTime, (Esc $f.RelativePath))) }
[void]$html.Add("</ul>")

if ($Hash) {
    [void]$html.Add("<h2>Duplicates (same SHA-256 and size)</h2>")
    [void]$html.Add(("<p>Duplicate groups: <b>{0:N0}</b>, wasted space: <b>{1}</b></p>" -f $dupGroups.Count, (Human $dupWasted)))
    foreach ($g in ($dupGroups | Select-Object -First 30)) {
        $paths = (($g.Group | ForEach-Object { "<code>$(Esc $_.RelativePath)</code>" }) -join "<br>")
        [void]$html.Add(("<p><code>{0}</code> x{1}:<br>{2}</p>" -f (Human $g.Group[0].Size), $g.Count, $paths))
    }
}

if ($errors.Count -gt 0) {
    [void]$html.Add("<h2>Access errors</h2><table><tr><th>Path</th><th>Error</th></tr>")
    foreach ($e in ($errors | Select-Object -First 100)) {
        [void]$html.Add("<tr><td><code>$(Esc $e.Path)</code></td><td>$(Esc $e.Error)</td></tr>")
    }
    [void]$html.Add("</table>")
}

[void]$html.Add("</body></html>")
$htmlPath = Join-Path $OutDir "inventory_report.html"
$html -join "`n" | Set-Content -LiteralPath $htmlPath -Encoding UTF8
Write-Host "Report: $htmlPath"
Write-Host "Done."
