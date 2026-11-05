# Start the Augur NPU service on 127.0.0.1:8790 (foreground; Ctrl+C stops it).
# Installs nothing and changes no Windows settings. Autostart: see README.md in this folder.
$env:RYZEN_AI_INSTALLATION_PATH = 'C:\Program Files\RyzenAI\1.7.1\'
$python = if ($env:AUGUR_NPU_PYTHON) { $env:AUGUR_NPU_PYTHON } else { "$env:USERPROFILE\anaconda3\envs\ryzen-ai-1.7.1\python.exe" }
& $python "$PSScriptRoot\npu_service.py" @args
