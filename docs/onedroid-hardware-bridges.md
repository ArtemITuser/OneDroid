# OneDroid hardware bridge roadmap

## Torch

The first implementation extends the existing camera socket command channel:

- 1: still capture (existing command)
- 2: torch on
- 3: torch off

Android applies torch state through the active Camera2 preview request with
FLASH_MODE_TORCH; it does not open a second camera session. The guest provider exposes
TorchAvailable, TorchMode and TorchActive on its capture device and can establish a
torch-only Camera2 session when iOS requests the torch without a video output.

The capability is advertised from CameraCharacteristics.FLASH_INFO_AVAILABLE, not guessed.
The change still needs Xcode compilation and testing on the target phone, including repeated
on/off, app backgrounding, camera close, permission denial and a camera without flash.

## Bluetooth

The v0.4 logs show bluetoothd stopping at guest brk instructions; the first captured
message is CoreFoundation (ipc/rcv) invalid name. The available log does not symbolicate
the guest address, so it does not yet identify a specific missing HCI call or driver.

A real implementation needs a host Bluetooth transport and a guest IOKit/HCI provider.
Adding Android permissions alone is not sufficient. BLE should be brought up first, then
Classic profiles.

## Wi-Fi and Cellular

iDroid's existing network sharing provides outbound connectivity through Android; it does not
make Android's Wi-Fi chipset appear as an iOS Wi-Fi interface. A real Wi-Fi integration needs
a guest network-interface provider and a bidirectional packet transport. An Android VPN/TUN
path is a possible host-side mechanism but would require explicit user consent and careful
routing.

Cellular status requires a telephony bridge and a guest-facing service. Modem control,
baseband firmware and full CommCenter behavior are separate work and must not be simulated
with static IOKit properties.
