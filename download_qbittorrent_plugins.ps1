<#
.SYNOPSIS
Download .py plugin files linked from the qBittorrent wiki page and package them into a zip.

USAGE
Open PowerShell in the repository root and run:
  ./download_qbittorrent_plugins.ps1

This script creates:
- ./qbittorrent-plugins/  (downloaded .py files)
- ./qbittorrent-plugins.zip (archive)

Requires network access and PowerShell 5+ (Windows) or PowerShell 7+.
#>

Set-StrictMode -Version Latest
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$wikiUrl = 'https://github.com/qbittorrent/search-plugins/wiki/Unofficial-search-plugins'
 # Use the user's Downloads folder
 $downloadsRoot = Join-Path $env:USERPROFILE 'Downloads'
 $outDir = Join-Path -Path $downloadsRoot -ChildPath 'qbittorrent-plugins'
 $outZip = Join-Path -Path $downloadsRoot -ChildPath 'qbittorrent-plugins.zip'

If (-not (Test-Path $outDir)) { New-Item -ItemType Directory -Path $outDir | Out-Null }

Write-Host "Fetching wiki page: $wikiUrl"
try {
	$headers = @{ 'User-Agent' = 'PowerShell (qbittorrent-plugin-downloader)' }
	$resp = Invoke-WebRequest -Uri $wikiUrl -Headers $headers -UseBasicParsing -TimeoutSec 30
	$html = $resp.Content
} catch {
	Write-Error "Failed to fetch wiki page: $_"
	exit 1
}

# extract urls ending with .py
$regex = 'https?://[^\s\)\'"\>]+\.py'
$matches = [regex]::Matches($html, $regex, 'IgnoreCase') | ForEach-Object { $_.Value }
$urls = $matches | Select-Object -Unique

if (-not $urls -or $urls.Count -eq 0) {
	Write-Error "No .py links found on the page."
	exit 1
}

function Convert-ToRawGithub($u) {
	if ($u -match 'https?://github.com/.+/blob/.+') {
		# transform: github.com/user/repo/blob/branch/path -> raw.githubusercontent.com/user/repo/branch/path
		$after = $u -replace 'https?://github.com/',''
		$after = $after -replace '/blob/','/'
		return "https://raw.githubusercontent.com/$after"
	}
	return $u
}

$downloaded = @()
$failed = @()
$existing = [System.Collections.Generic.HashSet[string]]::new()

foreach ($u in $urls) {
	$uTrim = $u.TrimEnd(')''"')
	$uRaw = Convert-ToRawGithub $uTrim
	$fname = [System.IO.Path]::GetFileName([System.Uri]::new($uRaw).AbsolutePath)
	if (-not $fname) { $fname = 'plugin.py' }
	$base = [System.IO.Path]::GetFileNameWithoutExtension($fname)
	$ext = [System.IO.Path]::GetExtension($fname)
	$outName = $fname
	$i = 1
	while ($existing.Contains($outName)) {
		$outName = "$base-$i$ext"
		$i++
	}
	$existing.Add($outName) | Out-Null
	$dest = Join-Path $outDir $outName

	Write-Host "Downloading: $uRaw -> $dest"
	$tmp = [System.IO.Path]::GetTempFileName()
	try {
		Invoke-WebRequest -Uri $uRaw -Headers $headers -OutFile $tmp -TimeoutSec 30 -ErrorAction Stop
		# basic HTML heuristic: check first 512 chars for '<html' or '<!doctype html'
		$start = Get-Content -Path $tmp -Raw -TotalCount 1
		$startLow = $start.ToLower()
		if ($startLow -match '<html' -or $startLow -match '<!doctype html') {
			throw "Downloaded content appears to be HTML (not raw .py)"
		}
		Move-Item -Path $tmp -Destination $dest -Force
		$downloaded += @{ url = $uRaw; path = $dest }
	} catch {
		if (Test-Path $tmp) { Remove-Item $tmp -Force }
		$err = $_.Exception.Message
		Write-Warning "Failed: $uRaw  ($err)"
		$failed += @{ url = $uRaw; error = $err }
	}
}

# add a log file
$logFile = Join-Path $outDir 'download.log'
$sb = New-Object System.Text.StringBuilder
$sb.AppendLine(("Downloaded: {0} files" -f $downloaded.Count)) | Out-Null
$sb.AppendLine(("Failed: {0} files" -f $failed.Count)) | Out-Null
if ($downloaded.Count -gt 0) {
	$sb.AppendLine('Files:') | Out-Null
	foreach ($d in $downloaded) { $sb.AppendLine(("- {0} -> {1}" -f $d.url, $d.path)) | Out-Null }
}
if ($failed.Count -gt 0) {
	$sb.AppendLine('Failed:') | Out-Null
	foreach ($f in $failed) { $sb.AppendLine(("- {0} ({1})" -f $f.url, $f.error)) | Out-Null }
}
$sb.ToString() | Out-File -FilePath $logFile -Encoding UTF8

# create zip
if (Test-Path $outZip) { Remove-Item $outZip -Force }
try {
	Compress-Archive -Path (Join-Path $outDir '*') -DestinationPath $outZip -Force
	Write-Host "Zip archive created: $outZip"
} catch {
	Write-Warning "Failed to create zip archive: $_"
}

Write-Host "Summary:`nDownloaded: $($downloaded.Count) files`nFailed: $($failed.Count) files"
if ($failed.Count -gt 0) {
	Write-Host "Failed downloads:" -ForegroundColor Yellow
	foreach ($f in $failed) { Write-Host "- $($f.url)  ($($f.error))" }
}

Write-Host "Log saved to: $logFile"

# End
