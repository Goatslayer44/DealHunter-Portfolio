# Setup-KalshiRecorder.ps1
#
# One-time setup for Colton Thorpe's Kalshi KXBTC15M price recorder.
# Run it once in your own PowerShell:
#   powershell -ExecutionPolicy Bypass -File "C:\Users\ColtonThorpe\Trading Bot Lab\DealHunter-Portfolio\agent4-prompts\Setup-KalshiRecorder.ps1"
#
# What it does:
#   1. Writes watchdog.ps1 into the kalshi-pattern-paper-bot folder. The
#      watchdog loops forever: every 5 minutes it checks whether
#      recorder.py is running from that folder, and relaunches it if not.
#   2. Registers (or replaces) a Task Scheduler task named
#      "KalshiRecorderWatchdog" that starts the watchdog at logon.
#   3. Starts the task right away, so the recorder begins accruing
#      real_prices.jsonl rows without waiting for a reboot.
#
# Paper research only: the recorder reads public Kalshi data. No account,
# no API keys, no orders, no money. This script never touches the paper /
# paper-v2 bot folders.
#
# Safe to re-run: the watchdog file is rewritten and the task is replaced.

$ErrorActionPreference = 'Stop'

$botDir  = 'C:\Users\ColtonThorpe\Trading Bot Lab\kalshi-pattern-paper-bot'
$taskName = 'KalshiRecorderWatchdog'

Write-Host ''
Write-Host '=== Kalshi Recorder setup ==='
Write-Host "Bot folder: $botDir"

# --- 1. Sanity check: the recorder must already be in place -----------------
$recorderPath = Join-Path $botDir 'recorder.py'
if (-not (Test-Path -LiteralPath $recorderPath -PathType Leaf)) {
    Write-Host ''
    Write-Host "STOP: recorder.py was not found at:"
    Write-Host "  $recorderPath"
    Write-Host 'Nothing was changed. Copy the kalshi-pattern-paper-bot folder into'
    Write-Host 'the Trading Bot Lab folder first, then run this setup again.'
    exit 1
}
Write-Host 'recorder.py found.'

# Warn (but continue) if no Python is visible right now; the watchdog
# resolves Python again on every check, so installing Python later is fine.
if (-not (Get-Command python.exe -ErrorAction SilentlyContinue)) {
    Write-Host 'WARNING: no python.exe found on PATH right now.'
    Write-Host 'The watchdog will keep checking, but the recorder cannot start'
    Write-Host 'until Python is installed and on PATH.'
}

# --- 2. Write the watchdog into the bot folder ------------------------------
$watchdogPath = Join-Path $botDir 'watchdog.ps1'

$watchdogTemplate = @'
# watchdog.ps1 - keeps recorder.py running. Written by Setup-KalshiRecorder.ps1.
# Loop forever: every 5 minutes, if no python process is running
# recorder.py from this folder, start it again with python.exe
# (Start-Process, hidden window). Recorder stdout goes to
# recorder.out.log and stderr to recorder.err.log in this folder;
# watchdog events go to recorder.log. Paper research only.

$botDir   = '__BOTDIR__'
$recorder = Join-Path $botDir 'recorder.py'
$logFile  = Join-Path $botDir 'recorder.log'
$outLog   = Join-Path $botDir 'recorder.out.log'
$errLog   = Join-Path $botDir 'recorder.err.log'

function Write-WatchdogLog([string]$message) {
    $line = '{0} [watchdog] {1}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $message
    Add-Content -LiteralPath $logFile -Value $line -Encoding UTF8
}

function Get-RecorderProcess {
    Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
        Where-Object {
            ($_.Name -eq 'python.exe' -or $_.Name -eq 'pythonw.exe') -and
            $_.CommandLine -and
            ($_.CommandLine -match 'recorder\.py') -and
            ($_.CommandLine -like "*$botDir*")
        }
}

function Start-Recorder {
    $pyCmd = Get-Command python.exe -ErrorAction SilentlyContinue
    if (-not $pyCmd) {
        Write-WatchdogLog 'no python.exe on PATH; cannot start recorder.'
        return
    }
    $py = $pyCmd.Source
    # Start-Process with python.exe, hidden. Start-Process redirection
    # overwrites its target files, so the recorder's stdout/stderr get
    # their own logs (recorder.out.log / recorder.err.log), separate
    # from the watchdog's recorder.log.
    Start-Process -FilePath $py -ArgumentList ('"{0}"' -f $recorder) `
        -WorkingDirectory $botDir -WindowStyle Hidden `
        -RedirectStandardOutput $outLog -RedirectStandardError $errLog
    Write-WatchdogLog ("started recorder with {0}" -f $py)
}

Write-WatchdogLog 'watchdog started.'
$seenAlive = $false
while ($true) {
    try {
        if (Get-RecorderProcess) {
            $seenAlive = $true
        } else {
            if ($seenAlive) {
                Write-WatchdogLog 'recorder was running but is now gone; restarting it.'
                $seenAlive = $false
            }
            Start-Recorder
        }
    } catch {
        Write-WatchdogLog ("check failed: {0}" -f $_.Exception.Message)
    }
    Start-Sleep -Seconds 300
}
'@

$watchdogContent = $watchdogTemplate.Replace('__BOTDIR__', $botDir)
Set-Content -LiteralPath $watchdogPath -Value $watchdogContent -Encoding UTF8
Write-Host "Watchdog written: $watchdogPath"

# --- 3. Register (or replace) the logon task --------------------------------
$action = New-ScheduledTaskAction -Execute 'powershell.exe' `
    -Argument "-WindowStyle Hidden -ExecutionPolicy Bypass -File `"$watchdogPath`"" `
    -WorkingDirectory $botDir

$trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME

$principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" `
    -LogonType Interactive -RunLevel Limited

$settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit ([TimeSpan]::Zero) `
    -MultipleInstances IgnoreNew `
    -RestartCount 3 `
    -RestartInterval (New-TimeSpan -Minutes 1)

Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger `
    -Principal $principal -Settings $settings -Force | Out-Null
Write-Host "Scheduled task registered: $taskName (at logon, runs watchdog.ps1)"

# --- 4. Start it now ---------------------------------------------------------
Start-ScheduledTask -TaskName $taskName
Write-Host 'Task started. Waiting a few seconds for the recorder to come up...'
Start-Sleep -Seconds 15

# --- 5. Report ---------------------------------------------------------------
$running = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
    Where-Object {
        ($_.Name -eq 'python.exe' -or $_.Name -eq 'pythonw.exe') -and
        $_.CommandLine -and
        ($_.CommandLine -match 'recorder\.py') -and
        ($_.CommandLine -like "*$botDir*")
    }

Write-Host ''
Write-Host '=== Setup complete ==='
Write-Host "Task name: $taskName"
if ($running) {
    Write-Host 'Recorder process running: YES'
    Write-Host 'Price rows are now accruing in real_prices.jsonl in the bot folder.'
} else {
    Write-Host 'Recorder process running: NOT YET'
    Write-Host 'The watchdog checks every 5 minutes and will start it. If it is'
    Write-Host 'still not running after 10 minutes, open recorder.log in the bot'
    Write-Host 'folder - the watchdog writes what happened there.'
}
Write-Host 'Safe to re-run this setup any time; it just refreshes the same task.'
