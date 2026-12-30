# Takt Glass

![Takt Glass · Виджеты мониторинга для Rainmeter в Windows](docs/media/banner.svg)

[![Latest release](https://img.shields.io/github/v/release/kettarry/takt?display_name=tag&sort=date&style=flat)](https://github.com/kettarry/takt/releases/latest)
[![CI](https://img.shields.io/github/actions/workflow/status/kettarry/takt/ci.yml?branch=main&label=CI&style=flat)](https://github.com/kettarry/takt/actions/workflows/ci.yml?query=branch%3Amain)
[![License](https://img.shields.io/github/license/kettarry/takt?style=flat)](LICENSE)

[English](README.md) · **Русский** | **[Скачать .rmskin](https://github.com/kettarry/takt/releases/latest/download/Takt-Glass.rmskin)** · [Виджеты](docs/guide.ru.md) · [Релизы](https://github.com/kettarry/takt/releases) · [Сообщить о проблеме](https://github.com/kettarry/takt/issues/new/choose)

Проверьте, какой процесс нагружает процессор и как греется видеокарта во время игры. Оставьте на рабочем столе только нужные виджеты или соберите все восемь в сетку.

**Windows · Rainmeter 5 · Виджеты на русском**

[![Виджеты процессора и видеокарты: нагрузка, температура и графики за минуту на демонстрационных данных](docs/media/cpu-gpu.png)](docs/preview.png)

*Показания для примера. [Посмотреть раскладку с памятью и процессами](docs/preview.png).*

Для мониторинга видеокарты библиотека NVML должна обнаружить ровно одну карту NVIDIA. Чтобы видеть температуру процессора, Hot Spot и обороты вентиляторов видеокарты, [настройте HWiNFO](docs/guide.ru.md#датчики). Прочерк означает, что данных нет. Это не ноль.

## Как вывести первый виджет

1. Установите [Rainmeter 5](https://www.rainmeter.net/) для Windows. Для нагрузки по ядрам и показаний датчиков процессора нужна 64-битная версия.
2. Если обновляете Takt, сначала сохраните копию своих настроек. Откройте [Takt-Glass.rmskin](https://github.com/kettarry/takt/releases/latest/download/Takt-Glass.rmskin), оставьте отмеченными скины и `Takt.dll`, нажмите **Install**.
3. В Rainmeter откройте **Manage → Skins → Takt → Glass → CPU**. Выберите `CPU-256.ini` и нажмите **Load**. На рабочем столе появится виджет процессора.

[Выберите другие виджеты](docs/guide.ru.md#папки-виджетов) шириной 224, 256, 320 или 400 пикселей. При ширине 256 пикселей все карточки одной высоты. Можно менять их местами, не сдвигая следующий ряд.

[Раскладка, сеть и диски](docs/guide.ru.md#настройка-рабочего-стола) · [Сборка из исходников (EN)](BUILDING.md) · [Лицензия MIT](LICENSE) · [Лицензии сторонних компонентов](notices/)

При распространении плагинов приложите файлы из `notices/`. Rainmeter и программы для мониторинга в комплект не входят.