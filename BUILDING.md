# Build Takt Glass from source

[Install the release](README.md#load-your-first-widget) · [Установка готовой версии](README.ru.md#как-вывести-первый-виджет)

Use a Windows x64 machine with Python 3.14 and the standard Windows fonts. From the repository root, install the pinned LLVM-MinGW kit once. If you already have this exact kit under `$HOME\Tools`, skip the download.

```powershell
$kit = Get-Content Native/toolchain.lock.json -Raw | ConvertFrom-Json
$archive = Join-Path $env:TEMP 'takt-llvm-mingw.zip'
Invoke-WebRequest -Uri $kit.url -OutFile $archive
if ((Get-FileHash $archive -Algorithm SHA256).Hash -ne $kit.sha256) { throw 'Checksum mismatch' }
Expand-Archive -LiteralPath $archive -DestinationPath "$HOME/Tools"
```

Build both plugins, package the widgets and run the offline tests:

```powershell
py -3.14 -m venv .venv
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install --only-binary=:all: -r requirements.txt
& $python Native/build.py
& $python package.py
& $python verify.py
```

Use `dist/Takt-Glass.rmskin`, not the source folder: the packager connects the skins to the native plugin. It checks the reviewed plugin and skin hashes for this release. If you change those files, review the changes before updating the expected hashes.
