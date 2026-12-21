$m3uPath      = "D:\APKs\Laptop APKs\M3U\11222026.pre_ytae.m3u"
$dir          = "D:\IA\YT_Shia4"
$lines        = @(Get-Content -LiteralPath $m3uPath -Encoding UTF8)
$text         = Get-Content -LiteralPath $m3uPath -Raw -Encoding UTF8
$ytCoreRegex  = '(?i)(youtube\.com|youtu\.be|YT_Shia|YT_Shia4|D:\\IA\\YT_Shia4)'
$excludeRegex = '(?i)(\.m3u8(\?|$)|VOD\s+Shorts|almaareftv\.net)'

$findings = New-Object System.Collections.Generic.List[object]

for ($i = 0; $i -lt ($lines.Count - 1); $i++) {
    $c = $lines[$i].Trim()
    $n = $lines[$i + 1].Trim()
    if ($c -match $excludeRegex -or $n -match $excludeRegex) { continue }
    if (-not (($c -match $ytCoreRegex) -or ($n -match $ytCoreRegex))) { continue }

    $cIsEx = $c.StartsWith("#EXTINF:", [System.StringComparison]::OrdinalIgnoreCase)
    $cIsTg = (-not [string]::IsNullOrWhiteSpace($c)) -and (-not $c.StartsWith("#"))
    $nIsEx = $n.StartsWith("#EXTINF:", [System.StringComparison]::OrdinalIgnoreCase)
    $nIsTg = (-not [string]::IsNullOrWhiteSpace($n)) -and (-not $n.StartsWith("#"))

    if ($cIsTg -and $nIsEx) {
        $findings.Add([PSCustomObject]@{ Kind = "InvertedTargetThenExtInf"; Line = ($i + 1); NextLine = ($i + 2); Value = $c })
    }
    elseif ($cIsTg -and $nIsTg) {
        $findings.Add([PSCustomObject]@{ Kind = "ConsecutiveTargetsNoExtInf"; Line = ($i + 1); NextLine = ($i + 2); Value = $c })
    }
    elseif ($cIsEx -and $nIsEx) {
        $findings.Add([PSCustomObject]@{ Kind = "ConsecutiveExtInfNoTarget"; Line = ($i + 1); NextLine = ($i + 2); Value = $c })
    }
}

$localFiles = @(Get-ChildItem -LiteralPath $dir -File -ErrorAction SilentlyContinue | Where-Object { $_.Extension -in @(".mp4", ".webm") })
$matched    = @($localFiles | Where-Object { $text.IndexOf($_.Name, [System.StringComparison]::OrdinalIgnoreCase) -ge 0 }).Count

[PSCustomObject]@{
    Playlist            = $m3uPath
    TotalLines          = $lines.Count
    MatchedYtShia4Files = "$matched / $($localFiles.Count)"
} | Format-Table -AutoSize

$findings | Group-Object Kind | Select-Object @{Name="IssueType";Expression={$_.Name}}, Count | Format-Table -AutoSize
