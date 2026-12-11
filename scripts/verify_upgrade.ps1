# Run on a disposable Windows VM with no existing PromptBuilder installation.
param(
    [Parameter(Mandatory=$true)][string]$PreviousInstaller,
    [Parameter(Mandatory=$true)][string]$CurrentInstaller,
    [string]$Python = "python"
)
$ErrorActionPreference = 'Stop'
$previous = (Resolve-Path -LiteralPath $PreviousInstaller).Path
$current = (Resolve-Path -LiteralPath $CurrentInstaller).Path
$uninstallKey = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{A49E7C2B-5D81-4F0A-9B3E-11C0DE210000}_is1'
if ((Test-Path "HKCU:\$uninstallKey") -or (Test-Path "HKLM:\$uninstallKey") -or
    (Get-Process PromptBuilder -ErrorAction SilentlyContinue)) {
    throw 'Use a clean VM: PromptBuilder is already installed or running.'
}
if ((Get-FileHash $previous).Hash -eq (Get-FileHash $current).Hash) { throw 'Installers must differ.' }

$tmp = Join-Path $env:TEMP ('pb-upgrade-' + [guid]::NewGuid().ToString('N'))
$app = Join-Path $tmp 'Program'
$data = Join-Path $tmp 'Profile'
$exe = Join-Path $app 'PromptBuilder.exe'
$originalProfile = $env:PROMPTBUILDER_DATA_DIR

function Run-Checked([string]$File, [string[]]$ArgsList) {
    $p = Start-Process -FilePath $File -ArgumentList $ArgsList -PassThru -Wait
    if ($p.ExitCode -ne 0) { throw "Exit $($p.ExitCode): $File" }
}
function Check-Windows([string]$Label) {
    $report = Join-Path $tmp "$Label.json"
    Run-Checked $exe @('--verify-ui', "`"$report`"")
    if (-not ((Get-Content -Raw -Encoding UTF8 $report | ConvertFrom-Json).pages_ok)) {
        throw "Window load failed: $Label"
    }
}
function Install([string]$File, [string]$Label) {
    Run-Checked $File @('/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/TASKS=""',
                        "/DIR=`"$app`"", "/LOG=`"$tmp\$Label.log`"")
    if (-not (Test-Path $exe)) { throw "Expected executable not found: $exe" }
}

try {
    New-Item -ItemType Directory $data -Force | Out-Null
    $env:PROMPTBUILDER_DATA_DIR = $data
    Install $previous 'previous-install'
    Check-Windows 'previous'
    $oldAppHash = (Get-FileHash $exe).Hash
    & $Python -X utf8 -c @'
import json, os
from pathlib import Path

root = Path(os.environ['PROMPTBUILDER_DATA_DIR'])
path = root / 'prompts.json'
db = json.loads(path.read_text(encoding='utf-8-sig'))
builtin = next(p for p in db['prompts'] if p['id'] == 'bp-4ec624ab46')
user = {'id': 'upgrade-fixture', 'name': 'Upgrade fixture', 'body': '{{Name}}',
        'role_id': 'role-mine', 'category_id': 'cat-mine-uncat'}
for prompt in (user, builtin):
    prompt.update(favorite=True, test_values={'Name': 'saved'}, cases=[
        {'id': 'upgrade-case', 'name': 'First case', 'values': {'Name': 'example'},
         'check': 'contains', 'expect': 'hello'}])
db['prompts'].append(user)
path.write_text(json.dumps(db, ensure_ascii=False), encoding='utf-8')
settings_path = root / 'settings.json'
settings = json.loads(settings_path.read_text(encoding='utf-8-sig'))
settings['theme'] = 'light'
settings_path.write_text(json.dumps(settings, ensure_ascii=False), encoding='utf-8')
'@
    if ($LASTEXITCODE -ne 0) { throw 'Previous profile seed failed.' }
    Install $current 'current-install'
    if ((Get-FileHash $exe).Hash -eq $oldAppHash) { throw 'Executable was not upgraded.' }
    Check-Windows 'current'
    & $Python -X utf8 -c @'
import json, os
from pathlib import Path

root = Path(os.environ['PROMPTBUILDER_DATA_DIR'])
db = json.loads((root / 'prompts.json').read_text(encoding='utf-8-sig'))
prompts = {p['id']: p for p in db['prompts']}
for pid in ('upgrade-fixture', 'bp-4ec624ab46'):
    p = prompts[pid]
    assert p['favorite'] and p['test_values'] == {'Name': 'saved'}, pid
    assert p['cases'][0]['values'] == {'Name': 'example'}, pid
assert prompts['upgrade-fixture']['body'] == '{{Name}}'
assert '{{' in prompts['bp-4ec624ab46']['body']
assert json.loads((root / 'settings.json').read_text(encoding='utf-8-sig'))['theme'] == 'light'
'@
    if ($LASTEXITCODE -ne 0) { throw 'Upgraded profile check failed.' }
    $db = Join-Path $data 'prompts.json'
    $profileHash = (Get-FileHash $db).Hash
    $uninstaller = Get-ChildItem -Path $app -Filter 'unins*.exe' | Select-Object -First 1
    if (-not $uninstaller) { throw 'Uninstaller missing.' }
    Run-Checked $uninstaller.FullName @('/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART')
    if ((Test-Path $exe) -or (Get-FileHash $db).Hash -ne $profileHash) {
        throw 'Uninstall removed or changed unexpected files.'
    }
    Write-Output 'In-place upgrade, both windows, profile data and uninstall passed.'
    Remove-Item -Recurse -Force $tmp
} catch {
    Write-Warning "Upgrade verification files: $tmp"
    throw
} finally {
    $env:PROMPTBUILDER_DATA_DIR = $originalProfile
}
