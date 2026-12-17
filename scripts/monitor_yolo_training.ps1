param(
    [string]$Run = "ai_models\yolov11\runs\mushroom_detector_gpu",
    [int]$TotalEpochs = 20,
    [int]$RefreshSeconds = 10
)

$resultsFile = Join-Path $Run "results.csv"

while ($true) {
    Clear-Host
    $completedEpochs = 0
    $lastLine = $null

    if (Test-Path $resultsFile) {
        $lines = Get-Content $resultsFile
        $completedEpochs = [math]::Max(0, $lines.Count - 1)
        if ($lines.Count -gt 1) {
            $lastLine = $lines[-1].Split(',')
        }
    }

    $percent = [math]::Min(100, [math]::Round(($completedEpochs / $TotalEpochs) * 100, 1))
    $trainingProcess = Get-Process python -ErrorAction SilentlyContinue | Where-Object {
        $_.Path -like "*Python*"
    }
    $bestModel = Join-Path $Run "weights\best.pt"

    Write-Host "MUSHROOM YOLO TRAINING MONITOR" -ForegroundColor Cyan
    Write-Host "Run: $Run"
    Write-Host "Progress: $completedEpochs / $TotalEpochs epochs ($percent%)" -ForegroundColor Green
    Write-Host "Model checkpoint exists: $(Test-Path $bestModel)"
    Write-Host "Training process detected: $([bool]$trainingProcess)"

    if ($lastLine) {
        Write-Host "Latest epoch: $($lastLine[0])"
        Write-Host "Precision: $($lastLine[5])"
        Write-Host "Recall: $($lastLine[6])"
        Write-Host "mAP50: $($lastLine[7])"
        Write-Host "mAP50-95: $($lastLine[8])"
    }

    $gpu = nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total --format=csv,noheader 2>$null
    if ($gpu) {
        Write-Host "GPU: $gpu"
    } else {
        Write-Host "GPU: unavailable"
    }

    if ($completedEpochs -ge $TotalEpochs -and (Test-Path $bestModel)) {
        Write-Host "Training complete. Press Ctrl+C to close the monitor." -ForegroundColor Green
    } else {
        Write-Host "Refreshing in $RefreshSeconds seconds... Press Ctrl+C to stop." -ForegroundColor DarkGray
    }
    Start-Sleep -Seconds $RefreshSeconds
}