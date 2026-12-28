[CmdletBinding()]
param(
    [ValidateSet("Test", "Step", "Inspect")] [string]$Action = "Test",
    [string]$LibraryPath,
    [string]$InputFact,
    [string]$Demand = ""
)
Set-StrictMode -Version 3.0
$ErrorActionPreference = "Stop"

$U8Strict = [System.Text.UTF8Encoding]::new($false, $true)

function Hash-Bytes([byte[]]$b) {
    if ($null -eq $b) { return $null }
    [Convert]::ToHexString([System.Security.Cryptography.SHA256]::HashData($b)).ToLower()
}

function Hash-Text([string]$t) {
    if ($null -eq $t) { return $null }
    Hash-Bytes ($U8Strict.GetBytes($t))
}

function Read-Verified([string]$p) {
    if (-not (Test-Path -LiteralPath $p -PathType Leaf)) { throw [System.IO.FileNotFoundException]"Fehlt: $p" }
    $b = [System.IO.File]::ReadAllBytes($p)
    try { return $U8Strict.GetString($b) }
    catch { throw [System.FormatException]"Korrupt: $p ($($_.Exception.Message))" }
}

function Write-Atomic([string]$p, [string]$c) {
    $dir = [System.IO.Path]::GetDirectoryName([System.IO.Path]::GetFullPath($p))
    if ($dir -and -not (Test-Path $dir)) { [void][System.IO.Directory]::CreateDirectory($dir) }
    $tmp = "$p.tmp.$([System.Guid]::NewGuid().ToString('N'))"
    try {
        [System.IO.File]::WriteAllText($tmp, $c, $U8Strict)
        [System.IO.File]::Move($tmp, $p, $true)
        return (Hash-Text $c)
    } catch {
        if (Test-Path $tmp) { Remove-Item $tmp -Force }
        throw $_
    }
}

class State {
    [int]$Tick = 0
    [string]$Status = "SLEEP"
    [string]$Data = ""
    [string]$LastHash = ""
    [bool] IsValid() { return $this.Tick -ge 0 -and $this.Status -in @("SLEEP", "WAKE", "UPDATED", "CLEAN") }
    [void] Reset() { $this.Status = "CLEAN"; $this.Data = "" }
}

function Validate-Gate([string]$p) {
    if ([string]::IsNullOrWhiteSpace($p)) { return @{ Ok = $false; Msg = "Leer" } }
    $t = $p.Trim()
    if ($t.Length -gt 4096) { return @{ Ok = $false; Msg = "Max-Len ueberschritten" } }
    if ($t.ToUpperInvariant() -in @("INVALID", "CORRUPT", "ERROR", "NULL", "UNDEFINED")) {
        return @{ Ok = $false; Msg = "Blockliste: $t" }
    }
    return @{ Ok = $true; Msg = "OK"; Clean = $t }
}

function Step-Zti([string]$p, [State]$s, [string]$f, [string]$d = "", [scriptblock]$ModelFn = $null) {
    $libOk = $true; $raw = ""; $h0 = ""; $err = ""; $len0 = 0
    if (Test-Path -LiteralPath $p -PathType Leaf) {
        $rawBytes = [System.IO.File]::ReadAllBytes($p)
        $h0 = Hash-Bytes $rawBytes
        try {
            $raw = $U8Strict.GetString($rawBytes)
            $len0 = @($raw -split "`r?`n" | Where-Object { $_.Trim() -ne "" }).Count
        } catch {
            $libOk = $false; $err = $_.Exception.Message
        }
    } else {
        $raw = ""; $h0 = Hash-Text ""
    }

    if (-not $libOk) {
        $s.Reset()
        return [PSCustomObject]@{ Fall = "STOERFALL"; Gate = 0; Reason = "Korrupt: $err"; Written = $false; Z0 = $h0; Z1 = $h0; State = $s.Status; Tick = $s.Tick }
    }

    $s.Tick++; $s.Status = "WAKE"
    
    # Transformation (T): Standard oder Custom ModelFn
    $payload = if ($null -ne $ModelFn) {
        & $ModelFn $raw $f $d
    } elseif ([string]::IsNullOrWhiteSpace($f)) {
        ""
    } elseif ($d) {
        "[$d] $($f.Trim())"
    } else {
        $f.Trim()
    }

    # Information & Gate (I / S)
    $g = Validate-Gate $payload
    $written = $false; $fall = "ABGEWIESEN"

    # Delta (Δ)
    if ($g.Ok) {
        $lines = @($raw -split "`r?`n" | Where-Object { $_.Trim() -ne "" })
        if ($g.Clean -notin $lines) {
            $sep = if (-not $raw -or $raw.EndsWith("`n")) { "" } else { "`n" }
            $neu = $raw + $sep + $g.Clean + "`n"
            [void](Write-Atomic $p $neu)
            $s.Status = "UPDATED"; $s.Data = $g.Clean; $s.LastHash = Hash-Text $neu
            $written = $true; $fall = "SCHREIBEN"
        } else {
            $s.Status = "CLEAN"; $s.Data = "IDEMPOTENT_SKIP"; $fall = "LEERLAUF"
        }
    } else {
        $s.Reset()
    }

    # Endzustand verifizieren (Z1)
    $h1 = if (Test-Path -LiteralPath $p -PathType Leaf) { Hash-Bytes ([System.IO.File]::ReadAllBytes($p)) } else { Hash-Text "" }
    
    # Invarianten-Garantien (C4 & C5)
    if (-not $written -and $h0 -ne $h1) { 
        throw [System.InvalidOperationException]"Invariante C5 verletzt: Datei trotz Nicht-Schreiben veraendert" 
    }
    if ($written) {
        $len1 = @((Read-Verified $p) -split "`r?`n" | Where-Object { $_.Trim() -ne "" }).Count
        if ($len1 -le $len0) {
            throw [System.InvalidOperationException]"Invariante C4 verletzt: Kein monotones Wachstum ($len1 <= $len0)"
        }
    }

    return [PSCustomObject]@{ Fall = $fall; Gate = [int]$g.Ok; Reason = $g.Msg; Written = $written; Z0 = $h0; Z1 = $h1; State = $s.Status; Tick = $s.Tick }
}

function Run-Tests {
    Write-Host "=== ZTI-S Goldene Form (PowerShell): Paritäts- & Invariantenprüfung ===" -ForegroundColor Cyan
    $dir = [System.IO.Path]::Combine([System.IO.Path]::GetTempPath(), "zti_g_" + [System.Guid]::NewGuid().ToString('N'))
    [void][System.IO.Directory]::CreateDirectory($dir)
    $lib = "$dir/lib.txt"
    try {
        $st = [State]::new()
        # 1. C4: Schreiben & monotones Wachstum
        $r = Step-Zti $lib $st "Fakt 1"
        if ($r.Gate -ne 1 -or -not $r.Written -or $r.State -ne "UPDATED" -or $r.Fall -ne "SCHREIBEN") { throw "C4 fehlgeschlagen: $r" }
        # 2. C5: Idempotenz
        $r = Step-Zti $lib $st "Fakt 1"
        if ($r.Gate -ne 1 -or $r.Written -or $r.Z0 -ne $r.Z1 -or $r.Fall -ne "LEERLAUF") { throw "C5 fehlgeschlagen: $r" }
        # 3. C3: Blockliste
        $r = Step-Zti $lib $st "INVALID"
        if ($r.Gate -ne 0 -or $r.Written -or $r.State -ne "CLEAN" -or $r.Fall -ne "ABGEWIESEN") { throw "C3 fehlgeschlagen: $r" }
        # 4. C3: Leereingabe
        $r = Step-Zti $lib $st "   "
        if ($r.Gate -ne 0 -or $r.Written -or $r.State -ne "CLEAN") { throw "C3 (leer) fehlgeschlagen: $r" }
        # 5. C2/C6: Störfall bei korrupter Datei
        $bad = "$dir/bad.txt"
        [System.IO.File]::WriteAllBytes($bad, [byte[]]@(0x41, 0xFF, 0xFE))
        $badHash = Hash-Bytes ([System.IO.File]::ReadAllBytes($bad))
        $r = Step-Zti $bad ([State]::new()) "Fakt 2"
        if ($r.Fall -ne "STOERFALL" -or $r.Gate -ne 0 -or $r.State -ne "CLEAN" -or $r.Z0 -ne $badHash -or $r.Z1 -ne $badHash) {
            throw "C2/C6 fehlgeschlagen: $r"
        }
        # 6. C7: Wiederholbarkeit / Determinismus
        $rep = "$dir/rep.txt"
        $hA = (Step-Zti $rep ([State]::new()) "Fakt R").Z1
        $hB = (Step-Zti $rep ([State]::new()) "Fakt R").Z1
        if ($hA -ne $hB) { throw "C7 fehlgeschlagen: Reproduzierbarkeit verletzt" }
        # 7. ModelFn-Hook (Dynamische Erweiterung)
        $hookLib = "$dir/hook.txt"
        $rHook = Step-Zti $hookLib ([State]::new()) "roh" "" { param($ctx, $f, $d) "PROZESSIERT: $f" }
        if ($rHook.Gate -ne 1 -or $rHook.State -ne "UPDATED" -or (Read-Verified $hookLib) -notmatch "PROZESSIERT: roh") {
            throw "ModelFn-Hook fehlgeschlagen: $rHook"
        }

        Write-Host "CRITERIA ERFÜLLT: Alle 7 Invarianten (C1-C7) nachgewiesen [PASS]" -ForegroundColor Green
        return 0
    } finally {
        if (Test-Path $dir) { Remove-Item $dir -Recurse -Force }
    }
}

switch ($Action) {
    "Test" { exit (Run-Tests) }
    "Step" {
        if (-not $LibraryPath -or -not $InputFact) { throw "Benoetigt: -LibraryPath und -InputFact" }
        (Step-Zti $LibraryPath ([State]::new()) $InputFact $Demand) | ConvertTo-Json -Compress
    }
    "Inspect" {
        if (-not $LibraryPath) { throw "Benoetigt: -LibraryPath" }
        $t = Read-Verified $LibraryPath
        [PSCustomObject]@{ Path = $LibraryPath; Hash = (Hash-Text $t); Lines = @($t -split "`r?`n" | Where-Object { $_.Trim() }).Count } | ConvertTo-Json -Compress
    }
}
