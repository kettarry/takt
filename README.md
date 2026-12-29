# Takt Glass

Takt Glass is a set of eight desktop widgets for Rainmeter 5 on Windows. The widget interface is in Russian. You can load each widget separately and choose a width of 224, 256, 320, or 400 pixels.

## Install

1. Install [Rainmeter 5 for Windows](https://www.rainmeter.net/) (64-bit recommended).
2. **[Download Takt Glass (.rmskin)](https://github.com/kettarry/takt/releases/latest/download/Takt-Glass.rmskin)** and double-click the downloaded file. Leave the skins and `Takt.dll` selected and click **Install**.
3. In Rainmeter, open **Manage → Skins → Takt → Glass → CPU**. Select `CPU-256.ini` and click **Load**. The CPU widget appears on your desktop.

Load other widgets the same way. Choose the `-256.ini` files for a grid of equal-sized cards. For temperatures, clock speed and fan readings, see [Sensor setup](#sensor-setup).

<img src="docs/preview.png" width="550" alt="CPU and GPU load, memory usage and a process ranking in a two-column grid with sample data">

*Offline demo of four 256 px widgets. All readings and process names are examples.*

## Widget folders

| Folder | What it shows |
| --- | --- |
| `Clock` | Local time, monthly calendar, and system uptime |
| `CPU` | Overall and per-core load, temperature, clock speed, and power |
| `GPU` | Load, video memory usage, temperature, clock speed, power, optional hot spot and fan RPM |
| `Memory` | Used and available RAM, cache, and page file usage |
| `Processes` | Top processes by CPU, RAM, or GPU usage |
| `Network` | Download and upload speeds, daily totals, and optional ping |
| `Disks` | Used and total space, activity, read and write speeds, and drive temperatures |
| `Cooling` | CPU and GPU temperatures when available |

## Set up your desktop

Every 256 px widget is 250 px tall, including Disks with one to three volumes and Cooling with the loop hidden. Arrange them in any order. With 10 px gaps, a two-column grid of eight widgets measures 522 × 1030 px before display scaling. Turn off **Snap to edges** if Rainmeter closes the gaps. Save the arrangement under **Manage > Layouts**.

The following files are under `Takt/@Resources/Glass/` in your Rainmeter skins folder. Edit them with a Unicode-aware editor, keep their encoding and refresh the affected widget. Back up changes before reinstalling.

- `Network/Settings.inc`: set `Link` to the Windows adapter name, such as `Wi-Fi` or `Ethernet`. Leave `PingTarget` empty to disable ping. If set, Rainmeter pings that host every ten seconds using the system route. Daily totals include LAN traffic and are stored locally under `%LOCALAPPDATA%\Takt`.
- `Disks/Settings.inc`: set `Count` to 1, 2 or 3 and enter the corresponding local drive letters in `Volume1` through `Volume3`. The defaults are `C:` and `D:`.

## Sensor setup

A dash means no reading, not zero. For CPU temperature, power and clock speed, SSD temperatures or GPU hot spot and fan speed, open [HWiNFO64](https://www.hwinfo.com/download/) → **Sensors → Settings → HWiNFO Gadget**. Enable reporting and check **Report value in Gadget** for each reading you want. Click **OK** and keep Sensors running. You can minimize the window.

- CPU: select `CPU Package` in DTS, `CPU Package Power` in Enhanced and `Average Effective Clock` (MHz) in the main CPU group. Use 64-bit Rainmeter for these readings and per-core load.
- NVMe SSDs: select `Drive Temperature` (°C) under each S.M.A.R.T. group. Takt requires a unique model match to a Windows disk.
- GPU: select `GPU Hot Spot Temperature` (°C) and the `GPU Fan` tachometers (RPM, not %). Takt matches one NVIDIA Gadget group to the NVML model and averages exported RPM channels numbered consecutively from 1. Missing or ambiguous readings stay blank (—).

The GPU widget and the GPU temperature in Cooling require NVIDIA's NVML library to detect exactly one GPU. Cooling does not yet read liquid coolers, motherboard temperatures or VRM temperatures. Those fields show dashes even with HWiNFO running.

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

Use `dist/Takt-Glass.rmskin`, not the source folder: the packager connects the skins to the native plugin. It checks the reviewed plugin and skin hashes for this release. If you change those files, review the changes before updating the expected hashes.

## License

Takt is [MIT licensed](LICENSE). Keep the [runtime notices](notices/) with redistributions of the compiled plugins. Rainmeter and hardware monitoring software are not bundled.
