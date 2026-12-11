# OneDroid

An independent experimental fork of [iDroid](https://github.com/tiann/iDroid), an arm64
compatibility project that runs unmodified iOS user space on Android.

OneDroid keeps the upstream GPL-3.0-or-later code and adds its own application identity,
hardware-bridge work and device-focused fixes. It is not affiliated with Apple, Google or
the upstream project's maintainers.

## Current development target

- Xiaomi 2510EPC8BG (flourite), Qualcomm SM7635
- Android 16 / API 36
- Linux 6.1.157
- Android application ID: `dev.onedroid.panel`

## Source status

- `main` remains the stable OneDroid v0.4-based development line.
- `onedroid/v0.5-port` is the integration branch for upstream iDroid v0.5.
- The unmodified upstream releases are stored in the `archive` branch under
  `releases/vX.Y/`, with `upstream-vX.Y` tags.

The v0.5 port brings upstream work on graphics and GPU handling, audio, motion sensors,
haptics, Android Back navigation, firmware downloads and kernel compatibility. OneDroid's
package identity, logo, boot mark and hardware-bridge modifications are kept separate from
the original project.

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

Upstream v0.5 still documents iOS reporting Wi-Fi off and no cellular service even when
outbound Internet sharing works. OneDroid's guest network and cellular bridges remain
separate work.

## Build

See [docs/building.md](docs/building.md) for requirements. The guest camera provider requires
macOS and Xcode; the Android application requires Android SDK 36, NDK 29, Go, CMake and
Ninja. Hardware GPU libraries are built separately as described in [gpu/README.md](gpu/README.md).

The build uses the upstream GPL-3.0-or-later sources and a OneDroid-specific application ID.
See [TRADEMARKS.md](TRADEMARKS.md) for branding and [LICENSE](LICENSE) for licensing.

## Upstream

- Source: https://github.com/tiann/iDroid
- Upstream v0.5: https://github.com/tiann/iDroid/releases/tag/v0.5
- Archive: branch `archive`, tags `upstream-v*`
- OneDroid's Android application ID: `dev.onedroid.panel`

OneDroid is an unofficial fork and is not affiliated with Apple, Google or the upstream
project's maintainers.
