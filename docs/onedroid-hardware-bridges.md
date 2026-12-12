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

## Upstream v0.5 networking baseline

The v0.5 port improves BSD socket compatibility (including local datagram behavior,
`SCM_RIGHTS` descriptor passing, socket options and Network.framework/NECP path handling).
This makes more guest networking code work over Android's existing outbound connection.

It does **not** create a physical Wi-Fi interface in the guest:

- `kernel/iokit.cpp` publishes an `IONetworkStack` service so configd can initialise
  network configuration promptly, but does not publish an `IONetworkInterface` or
  `IOEthernetController` for the phone's radio.
- `kernel/bsd_net.cpp` reports a compatibility interface named `en0` (index 4, MTU 1500)
  and a NECP route when the Android host has an IPv4 route. This is synthetic interface
  metadata, not a packet device or a radio-backed interface.
- DNS and ordinary outbound sockets can use Android's host-side network path. That does not
  provide guest Wi-Fi association state, SSID, signal, scanning, or control.

Upstream v0.5 still lists iOS showing Wi-Fi off and no cellular service as a known issue
even when Internet access through Android works. It also explicitly notes that the guest has
no cellular modem. The guest Wi-Fi interface and cellular status/data bridges therefore
remain unimplemented in OneDroid.

## Next network implementation boundary

A real Wi-Fi bridge needs a guest-facing network interface (IOKit service plus BSD
interface/packet path) connected to a bidirectional host transport. An Android VPN/TUN
endpoint is one possible host-side transport, subject to explicit user consent and careful
routing to avoid loops. Static registry properties alone would only change what Settings
displays; they would not transmit packets or implement scanning/association.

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
