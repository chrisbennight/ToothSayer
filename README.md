![ToothSayer — Speak Without Sound](branding/header-light.svg)

# ToothSayer

ToothSayer is a hobby project to build a small sensor that clips onto a back
molar and lets you give voice commands without making a sound. You form the
words with your tongue and breath, without voicing them. A vibration sensor
inside the mouth picks up the result and sends it over Bluetooth Low Energy to
an iPhone, which turns it into text and commands.

The design follows the InvisiSpeech research prototype from ETH Zurich and
Aarhus University:

- Paper: [InvisiSpeech: Making Silent Speech Invisible through a Miniature
  Intraoral Sensor](https://doi.org/10.1145/3830398.3830550) (ACM UIST 2026),
  [open PDF](https://static.siplab.org/papers/uist2026-invisispeech.pdf)
- Project page: <https://siplab.org/projects/InvisiSpeech>

ToothSayer is an independent project and is not affiliated with the authors.

## Status

Research and planning. No hardware, firmware or app has been built or tested.

## Planned system

- **Mouthpiece:** a sealed, resin-filled brace that hooks around a back molar.
  It holds a bone-conduction voice sensor, a low-power Bluetooth chip and a
  small rechargeable cell.
- **Firmware:** reads the sensor, compresses the audio and streams it to the
  phone only when asked to.
- **iPhone app:** receives the audio, runs a speech recognition model on the
  phone, and maps the result to commands.

## Safety

This is an experimental device, not a medical device. Putting electronics and a
lithium cell in your mouth carries real risks, including swallowing or choking
on a loose part, battery damage or leakage, and irritation from unsuitable
materials. The project plan is to:

- use only materials approved for long-term contact with teeth and gums;
- use protected, certified cells and fully seal and fill the housing;
- test fit with an empty dummy and work with a wired, tethered sensor before any
  battery goes in the mouth;
- never wear a prototype while eating or sleeping.

Do not build or wear anything from this repository unless you understand and
accept these risks. The full rules are in
[docs/safety.md](docs/safety.md).

## Repository layout

| Path | Contents |
|---|---|
| [docs/research.md](docs/research.md) | Summary of the research this project builds on |
| [docs/design.md](docs/design.md) | System design, parts and power plan |
| [docs/safety.md](docs/safety.md) | Safety rules for every design and build |
| [firmware/](firmware/README.md) | Device firmware |
| [host/](host/README.md) | Recording and training tools for a computer |
| [ios/](ios/README.md) | iPhone app |
| [hardware/](hardware/README.md) | Circuit board and mouthpiece designs |
| [branding/](branding/README.md) | Visual style reference, brand guide and README headers |

## License

[MIT](LICENSE)
