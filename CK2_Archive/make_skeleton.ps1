<#
.SYNOPSIS
    Lightweight CK2 modding copy ("skeleton"): full structure and all significant
    files kept, heavy media replaced by valid tiny placeholders (1x1 image /
    silence), never by zero bytes.
.DESCRIPTION
    Rules by folder and extension:
      COPY        all scripts/texts (.txt .csv .gfx .gui .lua .info .map .dlc .ini .xml ...),
                  root exe/dll, models (.mesh/.xsm/.xac), fonts under gfx/fonts*,
                  root map data map\*.bmp (provinces/topology/rivers/terrain/height),
                  folders pdx_browser, launcher, tutorial, connectui - intact,
                  files at or below the placeholder threshold - intact.
      PLACEHOLDER .dds/.tga/.bmp/.png images and .wav/.ogg/.mp3 audio above the
                  threshold become a valid 1x1 / silent file of the same format
                  (49..4640 bytes instead of megabytes). Name and path preserved.
      EXCLUDE     soundtrack\, gfx\videos\, *.pdb, and dlc\*.zip (depending on -DlcZips).
      DLC TEXT    separately, only text entries are extracted from dlc\*.zip into
                  DLC_text_reference\<zip>\<inside path> - a modding reference,
                  the game does not load it.
    Output layout:
      <Out>\game\                 the light game copy (CK2game.exe runs as usual)
      <Out>\DLC_text_reference\   text-only extraction of the DLC zips, per archive
      <Out>\Reports\              per-file manifest and summary
    The source game folder is NEVER modified. If the output folder is not empty,
    the script refuses to run unless -Force is given, and -Force works only when
    the skeleton marker file is present (foreign folders are never deleted).
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\make_skeleton.ps1 -DryRun
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\make_skeleton.ps1
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\make_skeleton.ps1 -DlcZips hardlink
#>
param(
    [string]$Root = "C:\Games\Crusader Kings II",
    [string]$Out = "",
    [ValidateSet("none", "copy", "hardlink")]
    [string]$DlcZips = "none",
    [int]$Threshold = 4096,
    [switch]$Force,
    [switch]$DryRun
)

$ErrorActionPreference = "Continue"
Add-Type -AssemblyName System.IO.Compression.FileSystem
$scriptSep = [System.IO.Path]::DirectorySeparatorChar

$MARKER = "CK2_SKELETON_MARKER.txt"

$rootPath = (Resolve-Path -LiteralPath $Root -ErrorAction Stop).Path
if (-not $Out) { $Out = Join-Path (Get-Location) "CK2_modding_skeleton" }
if (-not [System.IO.Path]::IsPathRooted($Out)) { $Out = Join-Path (Get-Location) $Out }
$outPath = [System.IO.Path]::GetFullPath($Out).TrimEnd('\')
$gameOut = Join-Path $outPath "game"
$refOut = Join-Path $outPath "DLC_text_reference"
$reportsOut = Join-Path $outPath "Reports"

if (-not $DryRun) {
    if ((Test-Path -LiteralPath $outPath -PathType Leaf)) {
        throw "Output path is occupied by a file: $outPath"
    }
    if ((Test-Path -LiteralPath $outPath) -and (Get-ChildItem -LiteralPath $outPath -Force | Select-Object -First 1)) {
        if (-not $Force) {
            throw "Output folder is not empty: $outPath (choose another -Out, or remove it manually, or use -Force)"
        }
        $markerPath = Join-Path $outPath $MARKER
        if (-not (Test-Path -LiteralPath $markerPath)) {
            throw "No marker file $MARKER in $outPath - refusing to delete a foreign folder."
        }
        Write-Host "Force: removing previous skeleton $outPath"
        Remove-Item -LiteralPath $outPath -Recurse -Force
    }
}

Write-Host "Source: $rootPath"
Write-Host "Skeleton output: $outPath$(if ($DryRun) { ' (DRY RUN - nothing will be written)' })"
Write-Host "DLC zips mode: $DlcZips  Placeholder threshold: $Threshold bytes"

# Valid tiny placeholders (1x1 image / silence). Preferred source: template
# files in the placeholder_templates folder next to this script (kept in the kit zip).
# Fallbacks for .dds/.tga/.bmp/.png/.wav are constructed in code below, so the
# script also works when copied alone. .ogg/.mp3 cannot be synthesized here:
# without their template files they are simply copied at full size (with a warning).
$placeholders = @{}
$tplDir = ""
if ($PSScriptRoot) { $tplDir = Join-Path $PSScriptRoot "placeholder_templates" }
$tplNames = @{
    ".dds" = "black1x1.dds"
    ".tga" = "black1x1.tga"
    ".bmp" = "black1x1.bmp"
    ".png" = "pixel1x1.png"
    ".wav" = "silent.wav"
    ".ogg" = "silent.ogg"
    ".mp3" = "silent.mp3"
}
foreach ($extKey in @($tplNames.Keys)) {
    if ($tplDir) {
        $tplPath = Join-Path $tplDir $tplNames[$extKey]
        if (Test-Path -LiteralPath $tplPath) {
            try { $placeholders[$extKey] = [System.IO.File]::ReadAllBytes($tplPath) } catch { }
        }
    }
}
function Set-U32($arr, $offset, $val) {
    $u = [System.BitConverter]::GetBytes([uint32]$val)
    for ($i = 0; $i -lt 4; $i++) { $arr[$offset + $i] = $u[$i] }
}
function Copy-Ascii($arr, $offset, $text) {
    $bytes = [System.Text.Encoding]::ASCII.GetBytes($text)
    [System.Array]::Copy($bytes, 0, $arr, $offset, $bytes.Length)
}
if (-not $placeholders.ContainsKey(".dds")) {
    $b = New-Object byte[] 132
    $b[0] = 68; $b[1] = 68; $b[2] = 83; $b[3] = 32
    Set-U32 $b 4 124; Set-U32 $b 8 4103; Set-U32 $b 12 1; Set-U32 $b 16 1; Set-U32 $b 20 4
    Set-U32 $b 80 32; Set-U32 $b 84 65; Set-U32 $b 96 32
    Set-U32 $b 100 16711680; Set-U32 $b 104 65280; Set-U32 $b 108 255; Set-U32 $b 112 4278190080
    Set-U32 $b 116 4096
    $b[131] = 255
    $placeholders[".dds"] = $b
}
if (-not $placeholders.ContainsKey(".tga")) {
    $b = New-Object byte[] 49
    $b[2] = 2; $b[12] = 1; $b[14] = 1; $b[16] = 32; $b[17] = 8; $b[21] = 255
    Copy-Ascii $b 30 "TRUEVISION-XFILE.*"
    $placeholders[".tga"] = $b
}
if (-not $placeholders.ContainsKey(".bmp")) {
    $b = New-Object byte[] 58
    $b[0] = 66; $b[1] = 77
    Set-U32 $b 2 58; Set-U32 $b 10 54; Set-U32 $b 14 40; Set-U32 $b 18 1; Set-U32 $b 22 1
    $b[26] = 1; $b[28] = 24
    Set-U32 $b 34 4; Set-U32 $b 38 2835; Set-U32 $b 42 2835
    $placeholders[".bmp"] = $b
}
if (-not $placeholders.ContainsKey(".png")) {
    $placeholders[".png"] = [byte[]]@(
        137, 80, 78, 71, 13, 10, 26, 10, 0, 0, 0, 13, 73, 72, 68, 82, 0, 0, 0, 1, 0, 0, 0, 1, 8, 6, 0, 0, 0, 31, 21, 196, 137,
        0, 0, 0, 11, 73, 68, 65, 84, 120, 156, 99, 96, 0, 2, 0, 0, 5, 0, 1, 122, 94, 171, 63, 0, 0, 0, 0,
        73, 69, 78, 68, 174, 66, 96, 130)
}
if (-not $placeholders.ContainsKey(".wav")) {
    $b = New-Object byte[] 2248
    Copy-Ascii $b 0 "RIFF"; Copy-Ascii $b 8 "WAVE"; Copy-Ascii $b 12 "fmt "; Copy-Ascii $b 36 "data"
    Set-U32 $b 4 2240
    Set-U32 $b 16 16
    $b[20] = 1; $b[22] = 1
    Set-U32 $b 24 22050; Set-U32 $b 28 44100
    $b[32] = 2; $b[34] = 16
    Set-U32 $b 40 2204
    $placeholders[".wav"] = $b
}
$missingAudioTpl = @()
foreach ($extKey in @(".ogg", ".mp3")) {
    if (-not $placeholders.ContainsKey($extKey)) { $missingAudioTpl += $extKey }
}
if ($missingAudioTpl.Count -gt 0) {
    Write-Host "WARNING: placeholder_templates not found next to the script; .ogg/.mp3 files will be copied at full size. Keep the placeholder_templates folder next to make_skeleton.ps1 (it is included in the kit zip)."
}

$textExts = @{}
foreach ($e in @(".txt", ".csv", ".gfx", ".gui", ".lua", ".info", ".map", ".xml", ".html", ".fxh", ".ini", ".dlc", ".sfx", ".yml")) {
    $textExts[$e] = $true
}
$intactPrefixes = @("pdx_browser/", "launcher/", "tutorial/", "connectui/")
$fontPrefixes = @("gfx/fonts/", "gfx/eurfonts/", "gfx/polishfonts/")

function Get-ExtLower($path) {
    $dot = $path.LastIndexOf(".")
    $slash = $path.LastIndexOf("/")
    if ($dot -gt $slash) { return $path.Substring($dot).ToLowerInvariant() }
    return ""
}

function Classify($rel, $size) {
    $p = $rel.ToLowerInvariant()
    $ext = Get-ExtLower $rel
    if ($p.StartsWith("soundtrack/")) { return "exclude" }
    if ($p -eq "gfx/videos" -or $p.StartsWith("gfx/videos/")) { return "exclude" }
    if ($ext -eq ".pdb") { return "exclude" }
    if ($p.StartsWith("dlc/") -and $ext -eq ".zip") {
        if ($DlcZips -eq "copy") { return "zip-copy" }
        if ($DlcZips -eq "hardlink") { return "zip-hardlink" }
        return "exclude"
    }
    foreach ($pre in $intactPrefixes) {
        if ($p.StartsWith($pre)) { return "copy" }
    }
    foreach ($pre in $fontPrefixes) {
        if ($p.StartsWith($pre)) { return "copy" }
    }
    if ($p.StartsWith("map/") -and (-not $p.Substring(4).Contains("/")) -and $ext -eq ".bmp") { return "copy" }
    if ($placeholders.ContainsKey($ext) -and $size -gt $Threshold) { return "placeholder" }
    return "copy"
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

# ---------- Plan over game files ----------
Write-Host "Scanning source files..."
$plan = New-Object System.Collections.ArrayList
$totalOrigSize = [int64]0
$scanIdx = 0
foreach ($f in [System.IO.Directory]::EnumerateFiles($rootPath, "*", [System.IO.SearchOption]::AllDirectories)) {
    $scanIdx++
    if (($scanIdx % 2000) -eq 0) { Write-Host "  ...scanned $scanIdx files" }
    $rel = $f.Substring($rootPath.Length)
    while ($rel.StartsWith('\') -or $rel.StartsWith('/')) { $rel = $rel.Substring(1) }
    $rel = $rel.Replace($scriptSep, '/')
    $size = [int64]0
    try { $size = (New-Object System.IO.FileInfo $f).Length } catch { $size = 0 }
    $ext = Get-ExtLower $rel
    $action = Classify $rel $size
    $outSize = $size
    if ($action -eq "placeholder") { $outSize = $placeholders[$ext].Length }
    elseif ($action -eq "exclude") { $outSize = 0 }
    [void]$plan.Add([pscustomobject][ordered]@{
        Rel     = $rel
        Ext     = $ext
        Size    = $size
        Action  = $action
        OutSize = $outSize
        Src     = $f
    })
    $totalOrigSize += $size
}

# ---------- DLC zip text plan (header read only) ----------
$dlcDir = Join-Path $rootPath "dlc"
$zipItems = @()
if (Test-Path -LiteralPath $dlcDir) {
    $zipItems = @(Get-ChildItem -LiteralPath $dlcDir -Filter "*.zip" -File | Sort-Object Name)
}
$zipErrors = New-Object System.Collections.ArrayList
$refTextCount = 0
$refTextBytes = [int64]0
$refTotalEntries = 0
foreach ($zipItem in $zipItems) {
    try {
        $zip = [System.IO.Compression.ZipFile]::OpenRead($zipItem.FullName)
        try {
            foreach ($entry in $zip.Entries) {
                $entryPath = $entry.FullName.Replace($scriptSep, '/')
                if ($entryPath.EndsWith("/")) { continue }
                $refTotalEntries++
                $ext = Get-ExtLower $entryPath
                if ($textExts.ContainsKey($ext)) {
                    $refTextCount++
                    $refTextBytes += $entry.Length
                }
            }
        } finally { $zip.Dispose() }
    } catch {
        [void]$zipErrors.Add([pscustomobject]@{ Path = $zipItem.Name; Error = $_.Exception.Message })
    }
}

# ---------- Totals ----------
$actCount = @{}
$actSize = @{}
foreach ($a in @("copy", "placeholder", "zip-copy", "zip-hardlink", "exclude")) {
    $actCount[$a] = 0
    $actSize[$a] = [int64]0
}
$gameOutSize = [int64]0
$byTop = @{}
foreach ($r in $plan) {
    $actCount[$r.Action] = $actCount[$r.Action] + 1
    if ($r.Action -eq "exclude") {
        $actSize[$r.Action] = $actSize[$r.Action] + $r.Size
    } else {
        $actSize[$r.Action] = $actSize[$r.Action] + $r.OutSize
        $gameOutSize += $r.OutSize
    }
    $top = $r.Rel.Split("/")[0]
    if ($r.Rel.Contains("/")) { $top = $r.Rel.Split("/")[0] } else { $top = "(root)" }
    if (-not $byTop.ContainsKey($top)) {
        $byTop[$top] = [pscustomobject]@{ Top = $top; OrigFiles = 0; OrigSize = [int64]0; OutFiles = 0; OutSize = [int64]0 }
    }
    $row = $byTop[$top]
    $row.OrigFiles = $row.OrigFiles + 1
    $row.OrigSize = $row.OrigSize + $r.Size
    if ($r.Action -ne "exclude") {
        $row.OutFiles = $row.OutFiles + 1
        $row.OutSize = $row.OutSize + $r.OutSize
    }
}
$byTopRows = @($byTop.Values | Sort-Object OrigSize -Descending)

Write-Host ""
Write-Host ("Source files: {0:N0} ({1})" -f $plan.Count, (Human $totalOrigSize))
foreach ($a in @("copy", "placeholder", "zip-copy", "zip-hardlink", "exclude")) {
    if ($actCount[$a] -gt 0) {
        Write-Host ("  {0,-14} {1,6:N0} files, in skeleton {2}" -f $a, $actCount[$a], (Human $actSize[$a]))
    }
}
Write-Host ("Game copy (logical size): {0}; DLC text: {1:N0} entries, {2}" -f (Human $gameOutSize), $refTextCount, (Human $refTextBytes))

if ($DryRun) {
    Write-Host ""
    Write-Host "DRY RUN finished: nothing was written."
    return
}

# ---------- Build ----------
New-Item -ItemType Directory -Force -Path $gameOut | Out-Null
New-Item -ItemType Directory -Force -Path $refOut | Out-Null
New-Item -ItemType Directory -Force -Path $reportsOut | Out-Null
$markerText = "CK2 modding skeleton created by make_skeleton.ps1`nSource: $rootPath`nCreated: $(Get-Date -Format 'yyyy-MM-ddTHH:mm:ss')"
Set-Content -LiteralPath (Join-Path $outPath $MARKER) -Value $markerText -Encoding UTF8

$copied = 0
$placed = 0
$excluded = 0
$zipLinked = 0
$zipCopiedAct = 0
$copyErrors = 0
$ci = 0
foreach ($r in $plan) {
    $ci++
    if (($ci % 2000) -eq 0) { Write-Host "  ...copied $ci / $($plan.Count)" }
    if ($r.Action -eq "exclude") { $excluded++; continue }
    $dest = [System.IO.Path]::Combine($gameOut, $r.Rel.Replace('/', $scriptSep))
    try {
        [void][System.IO.Directory]::CreateDirectory([System.IO.Path]::GetDirectoryName($dest))
        if ($r.Action -eq "copy" -or $r.Action -eq "zip-copy") {
            [System.IO.File]::Copy($r.Src, $dest, $true)
            try {
                $sfi = New-Object System.IO.FileInfo $r.Src
                [System.IO.File]::SetLastWriteTime($dest, $sfi.LastWriteTime)
            } catch { }
            if ($r.Action -eq "copy") { $copied++ } else { $zipCopiedAct++ }
        } elseif ($r.Action -eq "zip-hardlink") {
            try {
                New-Item -ItemType HardLink -Path $dest -Target $r.Src -Force -ErrorAction Stop | Out-Null
            } catch {
                [System.IO.File]::Copy($r.Src, $dest, $true)
            }
            $zipLinked++
        } elseif ($r.Action -eq "placeholder") {
            [System.IO.File]::WriteAllBytes($dest, $placeholders[$r.Ext])
            try {
                $sfi2 = New-Object System.IO.FileInfo $r.Src
                [System.IO.File]::SetLastWriteTime($dest, $sfi2.LastWriteTime)
            } catch { }
            $placed++
        }
    } catch {
        $copyErrors++
        [void]$zipErrors.Add([pscustomobject]@{ Path = $r.Rel; Error = $_.Exception.Message })
    }
}

# ---------- Extract text from DLC zips into the reference folder ----------
$refWritten = 0
$refWrittenBytes = [int64]0
$refSkippedUnsafe = 0
$refRows = New-Object System.Collections.ArrayList
foreach ($zipItem in $zipItems) {
    $zipBase = [System.IO.Path]::GetFileNameWithoutExtension($zipItem.Name)
    $destRootFull = [System.IO.Path]::GetFullPath((Join-Path $refOut $zipBase))
    try {
        $zip = [System.IO.Compression.ZipFile]::OpenRead($zipItem.FullName)
        try {
            foreach ($entry in $zip.Entries) {
                $entryPath = $entry.FullName.Replace($scriptSep, '/')
                if ($entryPath.EndsWith("/")) { continue }
                while ($entryPath.StartsWith("/")) { $entryPath = $entryPath.Substring(1) }
                if (-not $entryPath) { continue }
                $ext = Get-ExtLower $entryPath
                if (-not $textExts.ContainsKey($ext)) { continue }
                $destFull = [System.IO.Path]::GetFullPath([System.IO.Path]::Combine($destRootFull, $entryPath.Replace('/', $scriptSep)))
                if (-not $destFull.StartsWith($destRootFull + $scriptSep, [System.StringComparison]::OrdinalIgnoreCase)) {
                    $refSkippedUnsafe++
                    continue
                }
                try {
                    [void][System.IO.Directory]::CreateDirectory([System.IO.Path]::GetDirectoryName($destFull))
                    $inStream = $entry.Open()
                    try {
                        $outStream = [System.IO.File]::Create($destFull)
                        try { $inStream.CopyTo($outStream) } finally { $outStream.Dispose() }
                    } finally { $inStream.Dispose() }
                    $refWritten++
                    $refWrittenBytes += $entry.Length
                    [void]$refRows.Add([pscustomobject][ordered]@{ Zip = $zipItem.Name; EntryPath = $entryPath; Size = $entry.Length })
                } catch {
                    $copyErrors++
                    [void]$zipErrors.Add([pscustomobject]@{ Path = "$($zipItem.Name)!$entryPath"; Error = $_.Exception.Message })
                }
            }
        } finally { $zip.Dispose() }
    } catch {
        [void]$zipErrors.Add([pscustomobject]@{ Path = $zipItem.Name; Error = $_.Exception.Message })
    }
}

# ---------- Self-check against the manifest ----------
$expected = @{}
foreach ($r in $plan) {
    if ($r.Action -ne "exclude") { $expected[$r.Rel] = $r.OutSize }
}
$found = @{}
if (Test-Path -LiteralPath $gameOut) {
    foreach ($f2 in [System.IO.Directory]::EnumerateFiles($gameOut, "*", [System.IO.SearchOption]::AllDirectories)) {
        $rel2 = $f2.Substring($gameOut.Length)
        while ($rel2.StartsWith('\') -or $rel2.StartsWith('/')) { $rel2 = $rel2.Substring(1) }
        $rel2 = $rel2.Replace($scriptSep, '/')
        $found[$rel2] = (New-Object System.IO.FileInfo $f2).Length
    }
}
$missing = 0
$wrongSize = 0
foreach ($k in @($expected.Keys)) {
    if (-not $found.ContainsKey($k)) { $missing++ }
    elseif ($found[$k] -ne $expected[$k]) { $wrongSize++ }
}
$extra = 0
foreach ($k in @($found.Keys)) {
    if (-not $expected.ContainsKey($k)) { $extra++ }
}
$checkOk = ($missing -eq 0 -and $wrongSize -eq 0 -and $extra -eq 0)
Write-Host ""
Write-Host ("Self-check: files in skeleton {0:N0}; missing {1}, wrong size {2}, extra {3} -> {4}" -f $found.Count, $missing, $wrongSize, $extra, $(if ($checkOk) { "OK" } else { "MISMATCHES FOUND" }))

# ---------- Reports ----------
$manifestRows = New-Object System.Collections.ArrayList
foreach ($r in $plan) {
    [void]$manifestRows.Add([pscustomobject][ordered]@{
        RelativePath  = $r.Rel
        Action        = $r.Action
        Extension     = $r.Ext
        OriginalSize  = $r.Size
        SkeletonSize  = $r.OutSize
    })
}
$manifestRows | Export-Csv -LiteralPath (Join-Path $reportsOut "skeleton_manifest.csv") -NoTypeInformation -Encoding UTF8
if ($refRows.Count -gt 0) {
    $refRows | Export-Csv -LiteralPath (Join-Path $reportsOut "dlc_text_manifest.csv") -NoTypeInformation -Encoding UTF8
} else {
    Set-Content -LiteralPath (Join-Path $reportsOut "dlc_text_manifest.csv") -Value "Zip,EntryPath,Size" -Encoding UTF8
}
if ($zipErrors.Count -gt 0) {
    $zipErrors | Export-Csv -LiteralPath (Join-Path $reportsOut "errors.csv") -NoTypeInformation -Encoding UTF8
}

$lines = New-Object System.Collections.ArrayList
[void]$lines.Add("# CK2 modding skeleton - build summary")
[void]$lines.Add("")
[void]$lines.Add(("- Source: {0}" -f $rootPath))
[void]$lines.Add(("- Built: {0}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')))
[void]$lines.Add(("- DLC zips mode in the game copy: {0}; placeholder threshold: {1} bytes" -f $DlcZips, $Threshold))
[void]$lines.Add("")
[void]$lines.Add("## Sizes")
[void]$lines.Add("")
[void]$lines.Add("| | Files | Size |")
[void]$lines.Add("|---|---:|---:|")
[void]$lines.Add(("| Original | {0:N0} | {1} |" -f $plan.Count, (Human $totalOrigSize)))
[void]$lines.Add(("| Skeleton: game folder | {0:N0} | {1} (logical size) |" -f $found.Count, (Human $gameOutSize)))
[void]$lines.Add(("| Skeleton: DLC_text_reference folder | {0:N0} | {1} |" -f $refWritten, (Human $refWrittenBytes)))
if ($DlcZips -eq "hardlink") {
    [void]$lines.Add("| Note | | Hardlinked zips take no extra space on the same disk; the logical size above includes their size |")
}
[void]$lines.Add("")
[void]$lines.Add("## Actions per file")
[void]$lines.Add("")
[void]$lines.Add("| Action | Files | Size in skeleton (original size for excluded) |")
[void]$lines.Add("|---|---|")
foreach ($a in @("copy", "placeholder", "zip-copy", "zip-hardlink", "exclude")) {
    if ($actCount[$a] -gt 0) {
        [void]$lines.Add(("| {0} | {1:N0} | {2} |" -f $a, $actCount[$a], (Human $actSize[$a])))
    }
}
[void]$lines.Add("")
[void]$lines.Add("## By top-level folder")
[void]$lines.Add("")
[void]$lines.Add("| Folder | Was files | Was | Became files | Became |")
[void]$lines.Add("|---|---:|---:|---:|---:|")
foreach ($row in $byTopRows) {
    [void]$lines.Add(("| {0} | {1:N0} | {2} | {3:N0} | {4} |" -f $row.Top, $row.OrigFiles, (Human $row.OrigSize), $row.OutFiles, (Human $row.OutSize)))
}
[void]$lines.Add("")
[void]$lines.Add("## Rules")
[void]$lines.Add("")
[void]$lines.Add("- Copied as-is: all scripts/texts; root exe/dll; fonts under gfx/fonts*; root map bmp data; folders pdx_browser, launcher, tutorial, connectui intact; files at or below the threshold.")
[void]$lines.Add("- Placeholders instead of media: .dds/.tga/.bmp/.png become a valid 1x1 file; .wav/.ogg/.mp3 become valid silence. Name and path are preserved.")
[void]$lines.Add("- Not copied: soundtrack, gfx/videos, *.pdb, dlc zips (in none mode) - see the manifest, every file has its action.")
[void]$lines.Add("- DLC_text_reference contains only text extracted from the DLC zips, per archive; the game does not load it - it is a reference.")
[void]$lines.Add("")
[void]$lines.Add("## Check and errors")
[void]$lines.Add("")
[void]$lines.Add(("- Manifest vs disk check: {0} (missing {1}, wrong size {2}, extra {3})" -f $(if ($checkOk) { "OK" } else { "MISMATCHES" }), $missing, $wrongSize, $extra))
[void]$lines.Add(("- Build errors: {0}" -f $copyErrors))
[void]$lines.Add(("- Unsafe zip entries skipped: {0}" -f $refSkippedUnsafe))
[void]$lines.Add("")
[void]$lines.Add("## Launch")
[void]$lines.Add("")
[void]$lines.Add("- Game: game\\CK2game.exe in this skeleton folder (same launcher; user mods are taken from the usual Documents profile folder).")
[void]$lines.Add("- With DLC zips mode none, launcher entries for DLC exist (.dlc manifests were copied) but there are no archives behind them, so that content will not load. Rebuild with -DlcZips copy or -DlcZips hardlink if you need it.")
$lines -join "`n" | Set-Content -LiteralPath (Join-Path $reportsOut "skeleton_summary.md") -Encoding UTF8

Write-Host ""
Write-Host "Done."
Write-Host ("Copied {0:N0}, placeholders {1:N0}, zip links/copies {2:N0}, excluded {3:N0}, errors {4:N0}" -f $copied, $placed, ($zipLinked + $zipCopiedAct), $excluded, $copyErrors)
Write-Host ("DLC text: {0:N0} files ({1}), unsafe skipped {2}" -f $refWritten, (Human $refWrittenBytes), $refSkippedUnsafe)
Write-Host "Reports: $reportsOut"
Write-Host "Skeleton game: $(Join-Path $gameOut 'CK2game.exe')"
