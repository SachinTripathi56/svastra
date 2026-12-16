# Starts the Svastra patient app on http://127.0.0.1:8765
# All settings (Gemini symptom detection, demo passphrase) are in .env next to this file.
$env:CLARIO_MODE = 'patient'
uv --directory "$PSScriptRoot\backend" run python -m clario.app
