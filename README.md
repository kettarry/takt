# Takt Glass

Takt Glass is a set of eight desktop widgets for Rainmeter 5 on Windows. The widget interface is in Russian. You can load each widget separately and choose a width of 224, 256, 320, or 400 pixels.

<img src="docs/preview.png" width="550" alt="CPU and GPU load, memory usage and a process ranking in a two-column grid with sample data">

*Offline demo of four 256 px widgets. All readings and process names are examples.*

## Install and load a widget

Install [Rainmeter 5](https://www.rainmeter.net/) first. To get the installer, open a successful **main** run in [Windows package](https://github.com/kettarry/takt/actions/workflows/windows.yml?query=branch%3Amain), download the **Takt-Glass** artifact and unzip it. GitHub requires a signed-in account for artifact downloads. You can also [build from source](#build-from-source).

1. Double-click `Takt-Glass-0.1.0-alpha.3.rmskin` in `dist/`.
2. In Rainmeter Skin Installer, keep the skins and the `Takt.dll` plugin selected. Click **Install**.
3. Open **Manage > Skins** in Rainmeter. Expand **Takt > Glass**.
4. Open a widget folder and select one `.ini` file. For example, `CPU-256.ini` gives you a 256 px CPU widget.
5. Click **Load**. Repeat for any other widgets you want.

## Widget folders

| Folder | What it shows |
| --- | --- |
| `Clock` | Local time, monthly calendar, and system uptime |
| `CPU` | Overall and per-core load, temperature, clock speed, and power |
| `GPU` | Load, video memory usage, temperature, clock speed, and power |
| `Memory` | Used and available RAM, cache, and page file usage |
| `Processes` | Top processes by CPU, RAM, or GPU usage |
| `Network` | Download and upload speeds, daily totals, and optional ping |
| `Disks` | Free space, activity, read and write speeds, and drive temperatures |
| `Cooling` | CPU and GPU temperatures when available |

## Set up your desktop

Every 256 px widget is 250 px tall, including Disks with one to three volumes and Cooling with the loop hidden. Arrange them in any order. With 10 px gaps, a two-column grid of eight widgets measures 522 × 1030 px before display scaling. Turn off **Snap to edges** if Rainmeter closes the gaps. Save the arrangement under **Manage > Layouts**.

The following files are under `Takt/@Resources/Glass/` in your Rainmeter skins folder. Edit them with a Unicode-aware editor, keep their encoding and refresh the affected widget. Back up changes before reinstalling.

- `Network/Settings.inc`: set `Link` to the Windows adapter name, such as `Wi-Fi` or `Ethernet`. Leave `PingTarget` empty to disable ping. If set, Rainmeter pings that host every ten seconds using the system route. Daily totals include LAN traffic and are stored locally under `%LOCALAPPDATA%\Takt`.
- `Disks/Settings.inc`: set `Count` to 1, 2 or 3 and enter the corresponding local drive letters in `Volume1` through `Volume3`. The defaults are `C:` and `D:`.

## Sensor limits in 0.1.0-alpha.3

**Cooling does not read all-in-one (AIO) liquid coolers.** Coolant temperature, pump and fan speeds, controller channels, motherboard temperature, and VRM temperature show dashes. A dash means no reading, not zero.

Use **64-bit Rainmeter** for per-core readings and HWiNFO data in the `CPU` widget. The 32-bit plugin does not provide these readings.

CPU package temperature (DTS), package power, average effective clock speed, and drive temperatures require matching sensors in HWiNFO64's Gadget export.

The `GPU` widget and the GPU temperature in `Cooling` require NVIDIA's NVML library to detect exactly one GPU. Takt does not report GPU hot spot temperature or fan RPM.

## Build from source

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

Use the installer in `dist/`, not the source folder: the packager connects the skins to the native plugin. It checks the reviewed plugin and skin hashes for this alpha. If you change those files, review the changes before updating the expected hashes.

## License

Takt is [MIT licensed](LICENSE). Keep the [runtime notices](notices/) with redistributions of the compiled plugins. Rainmeter and hardware monitoring software are not bundled.
