# Firmware

Device firmware for the mouthpiece, built with the nRF Connect SDK (Zephyr).
Not started yet.

Planned behavior, described in [docs/design.md](../docs/design.md):

- Read the vibration sensor over PDM and compress the audio.
- Stream over a custom Bluetooth Low Energy service only when triggered.
- Sleep at all other times.
- Keep battery and charger protection within datasheet limits, as required by
  [docs/safety.md](../docs/safety.md).

Targets: nRF52840 development boards for bench work, nRF54L15 for the device.
