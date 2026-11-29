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

## Repository layout

| Path | Contents |
|---|---|
| [docs/research/](docs/research/README.md) | Summary of the research this project builds on |
| [docs/research/safety-findings-from-mouthio.md](docs/research/safety-findings-from-mouthio.md) | Safety findings from MouthIO and related research |
| [firmware/](firmware/README.md) | Device firmware |
| [host/](host/README.md) | Recording and training tools for a computer |
| [ios/](ios/README.md) | iPhone app |
| [hardware/](hardware/README.md) | Circuit board and mouthpiece designs |
| [branding/](branding/README.md) | Visual style reference, brand guide and README headers |

## License

[MIT](LICENSE)
