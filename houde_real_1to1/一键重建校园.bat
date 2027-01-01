@echo off
chcp 65001 >nul
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$dir=(Get-Location).Path; $b='C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'; if(-not (Test-Path $b)){ $b=(Get-ChildItem 'C:\Program Files\Blender Foundation','D:\','E:\' -Filter 'blender.exe' -Recurse -Depth 3 -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty FullName) }; if(-not $b){ Write-Host 'blender.exe not found!' -ForegroundColor Red; exit 1 }; Write-Host ('Using Blender: ' + $b) -ForegroundColor Cyan; Write-Host 'Rebuilding campus (textures + PBR + roads + trees)...' -ForegroundColor Green; & $b --background --python (Join-Path $dir 'rebuild_all_campus.py') 2>&1 | Tee-Object -FilePath (Join-Path $dir 'rebuild_log.txt')"
echo.
pause
