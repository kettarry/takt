# Takt Glass

![Takt Glass · Desktop monitoring for Rainmeter on Windows](docs/media/banner.svg)

[![Latest release](https://img.shields.io/github/v/release/kettarry/takt?display_name=tag&sort=date&style=flat)](https://github.com/kettarry/takt/releases/latest)
[![CI](https://img.shields.io/github/actions/workflow/status/kettarry/takt/ci.yml?branch=main&label=CI&style=flat)](https://github.com/kettarry/takt/actions/workflows/ci.yml?query=branch%3Amain)
[![License](https://img.shields.io/github/license/kettarry/takt?style=flat)](LICENSE)

**English** · [Русский](README.ru.md) | **[Download .rmskin](https://github.com/kettarry/takt/releases/latest/download/Takt-Glass.rmskin)** · [Widget guide](docs/guide.md) · [Releases](https://github.com/kettarry/takt/releases) · [Report an issue](https://github.com/kettarry/takt/issues/new/choose)

See which process is using your CPU or how hot your GPU gets while you play. Keep just the widgets you need on your desktop, or line up all eight in a grid.

**Windows · Rainmeter 5 · Russian widget labels**

[![CPU and GPU widgets showing load, temperature and a minute of history with sample readings](docs/media/cpu-gpu.png)](docs/preview.png)

*Sample readings. [See the layout with memory and processes](docs/preview.png).*

GPU monitoring requires exactly one NVIDIA GPU detected by NVML. For CPU temperature, GPU hot spot and fan speed, [set up HWiNFO](docs/guide.md#sensor-setup). A dash means no reading, not zero.

## Load your first widget

1. Install [Rainmeter 5](https://www.rainmeter.net/) for Windows. Choose 64-bit for per-core load and CPU sensor readings.
2. If you’re updating, back up your settings first. Open [Takt-Glass.rmskin](https://github.com/kettarry/takt/releases/latest/download/Takt-Glass.rmskin), leave the skins and `Takt.dll` selected and click **Install**.
3. In Rainmeter, open **Manage → Skins → Takt → Glass → CPU**. Select `CPU-256.ini` and click **Load**. The CPU widget appears on your desktop.

[Choose another widget](docs/guide.md#widget-folders) in 224, 256, 320 or 400 px. All 256 px widgets are the same height, so you can swap them without moving the next row.

[Desktop layout, network and disks](docs/guide.md#set-up-your-desktop) · [Build from source](BUILDING.md) · [MIT license](LICENSE) · [Runtime notices](notices/)

Keep the runtime notices with redistributed plugins. Rainmeter and hardware monitoring software are not bundled.