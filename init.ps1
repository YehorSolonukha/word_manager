$envFile = ".env"
# Updated keys to be more general
$requiredKeys = @("URL_DOC_1", "URL_DOC_2", "SYNC_BASE_NAME", "SYNC_FINAL_DIR", "SYNC_TEMP_DIR")

# 1. Create .env if it doesn't exist
if (-not (Test-Path $envFile)) {
    Write-Host "⚠️ Configuration file (.env) not found. Initializing setup..." -ForegroundColor Yellow
    New-Item -Path $envFile -ItemType File | Out-Null
}

# 2. Read existing keys
$envContent = Get-Content $envFile
$envDict = @{}
foreach ($line in $envContent) {
    if ($line -match "^(?<key>[^=]+)=(?<value>.*)$") {
        $envDict[$Matches.key.Trim()] = $Matches.value.Trim()
    }
}

# 3. Check/Prompt for missing fields
$updated = $false
foreach ($key in $requiredKeys) {
    if (-not $envDict.ContainsKey($key) -or [string]::IsNullOrWhitespace($envDict[$key])) {
        $val = Read-Host "Enter value for $key"
        $envDict[$key] = $val
        $updated = $true
    }
}

# 4. Save to .env if changes were made
if ($updated) {
    $newContent = @()
    foreach ($key in $envDict.Keys) {
        $newContent += "$key=$($envDict[$key])"
    }
    $newContent | Set-Content $envFile
    Write-Host ".env file updated." -ForegroundColor Green
}

# 5. Load Variables into current Session and Run Python
Write-Host "Loading environment and starting build..." -ForegroundColor Cyan
foreach ($key in $envDict.Keys) {
    [System.Environment]::SetEnvironmentVariable($key, $envDict[$key], "Process")
}

python main.py