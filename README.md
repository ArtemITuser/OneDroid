# OneDroid

## НА ДАННЫЙ МОМЕНТ МОЯ РАБОТА ПРЕКРАЩЕНА. РЕБЯТА ИЗ ОСНОВНОГО РЕПОЗИТОРИЯ  [iDroid](https://github.com/tiann/iDroid) ДОСТИГЛИ ОЧЕНЬ БОЛЬШИХ УСПЕХОВ, ЗА ЧТО ИМ ОГРОМНОЕ СПАСИБО. МНЕ НЕ УГНАТЬСЯ. ДАННЫЙ ФОРК БУДЕТ АРХИВИРОВАН. СЕЙЧАС В ВЕТКЕ РЕЛИЗОВ ЛИШЬ СОХРАНЯЮТСЯ СВЕЖИЕ CODE MILESTONES ИЗ ОСНОВНОГО РЕПО. ФОНАРИК, КАМЕРА И МОДЕМ УЖЕ РЕАЛИЗОВАНЫ В IdROID.
An independent experimental fork of [iDroid](https://github.com/tiann/iDroid), an arm64
compatibility project that runs unmodified iOS user space on Android.

OneDroid keeps the upstream GPL-3.0-or-later code and adds its own application identity,
hardware-bridge work and device-focused fixes. It is not affiliated with Apple, Google or
the upstream project's maintainers.

## Current development target

- Xiaomi 2510EPC8BG (flourite), Qualcomm SM7635
- Android 16 / API 36
- Linux 6.1.157
- Main source baseline: iDroid v0.4; upstream v0.5 is archived separately pending a reviewed port

## Hardware bridge status

| Component | State |
|---|---|
| Camera preview / capture | Preserved from upstream |
| Camera torch | Initial Camera2 + guest control bridge; requires on-device verification |
| Bluetooth LE / Classic | Not implemented yet |
| Wi-Fi interface in guest iOS | Not implemented; Android outbound network sharing is not a Wi-Fi device |
| Cellular status / data | Not implemented; modem and CommCenter integration remain open |

The torch bridge uses the active Camera2 session, advertises availability only when Android
reports a flash unit, and keeps command state per camera connection. Do not treat it as
verified until tested on the target phone.

## Upstream release archive

The `archive` branch is reserved for unmodified snapshots of stable upstream iDroid releases.
A scheduled GitHub Actions workflow checks upstream version tags, advances the branch to the
latest stable release, and keeps a separate `upstream-vX.Y` tag for each archived version.
This archive does not overwrite `main`, open pull requests, publish releases, or post
announcements. The normal OneDroid development line remains on `main`.

## Build

See docs/building.md for upstream build requirements. The guest camera provider requires
macOS and Xcode; the Android application requires Android SDK 36, NDK 29, Go, CMake and
Ninja. Hardware GPU libraries are built separately as described by the upstream docs.

## Upstream and licensing

- Upstream source: https://github.com/tiann/iDroid
- Upstream archive: branch `archive`, version tags `upstream-v*`
- Main source baseline: iDroid v0.4 (the v0.5 port is not yet merged into `main`)
- License: GPL-3.0-or-later (see LICENSE)
- Original contributors and copyright notices are retained.

OneDroid is an unofficial fork. Its name, Android package (`dev.onedroid.panel`), icon and
boot mark are distinct from the upstream project.
