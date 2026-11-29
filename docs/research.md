# Research summary

This summarizes the published work ToothSayer builds on. It links to sources
rather than copying them. The InvisiSpeech paper is licensed CC BY-NC-ND 4.0, so
its text and figures are not reproduced here.

## InvisiSpeech (the design we follow)

Yijing Jiang, Taiting Lu, Berken Utku Demirel, Zhipeng Li, Mahanth Gowda,
Michael Wessely and Christian Holz. *InvisiSpeech: Making Silent Speech
Invisible through a Miniature Intraoral Sensor.* ACM UIST 2026.
[DOI](https://doi.org/10.1145/3830398.3830550) ·
[open PDF](https://static.siplab.org/papers/uist2026-invisispeech.pdf) ·
[project page](https://siplab.org/projects/InvisiSpeech)

### How it works

The wearer keeps the lips slightly apart and forms words with the tongue and
breath without voicing them. A voice pickup unit (a bone-conduction vibration
sensor used in earbuds) inside the mouth picks up the resulting vibrations.
Sound leaking from the mouth measured 36.6 dB(A) on average at 30 cm, below
typical room noise.

In the authors' first comparison, the sensor inside the mouth gave a stronger,
steadier signal than the same sensor outside the mouth, and a cleaner signal
than an ordinary microphone inside the mouth.

### Hardware

- Sonion VPU14DB01A voice pickup unit with a digital (PDM) output.
- u-blox NINA-B306 Bluetooth Low Energy module (nRF52840 chip).
- TI BQ25180 charger with push-button power control; TI TPS71818-33 regulator.
- 35 mAh LIR1040 rechargeable coin cell; magnetic charging connector.
- Four-layer flexible circuit board.
- Measured current: 12 mA idle, 17.17 mA while streaming; about 2 hours of use.
- Firmware in Arduino C++. Audio is compressed with ADPCM (a simple audio
  compression method) to stream at an effective 8 kHz sample rate over Bluetooth.
- Parts cost: $18.98 retail, about $13.40 at wholesale volume.

### Mounting

- A rounded box, 22 x 14 x 11 mm with 0.5 mm walls, about 4.5 g, sits in the
  pocket between the cheek and the upper back teeth. A curved hook wraps around
  the back molar to hold it.
- One size for everyone. Of 15 participants, 4 found it slightly loose and 1
  tight; the authors suggest offering several sizes.
- Printed on a Formlabs Form 3B in BioMed Clear resin, then filled solid with
  dental resin, sealed around the charger and button, and UV cured.
- The 15-person study used a wired version: the sensor in the mouth, the
  electronics and power outside, connected by four thin wires that also acted
  as a tether.

### Recognition

Recognition runs on a paired phone or laptop. OpenAI's Whisper speech
recognition model is left unchanged. A small extra network (a residual layer
with a two-layer multilayer perceptron) sits between Whisper's encoder and
decoder and is trained on pairs of silent and spoken recordings of the same
sentence, so that silent speech looks like normal speech to Whisper. The output
text is matched to the closest command in a fixed list. Processing takes about
200 ms per command.

| Condition (50 fixed commands) | Accuracy |
|---|---|
| Unchanged Whisper | 52.3% |
| Trained on other people only | 78.9% |
| After calibrating on 5 of the user's sentences, seated | 91.5% |
| Same, with 70 dB(A) background noise | 86.3% |
| Same, while walking | 47.6% |

Free-form sentences (one person, ten sentences, no calibration) scored 62%.

The paper says the software stack is open source, but no code had been
published as of November 2026.

## MouthIO (fabrication and safety background)

Yijing Jiang and others. *MouthIO: Fabricating Customizable Oral User
Interfaces with Integrated Sensing and Actuation.* ACM UIST 2024.
[PDF](http://www.interactivematterlab.org/data/mouthio.pdf)

- Custom fit made at home: dental impression in alginate, plaster cast, phone
  scan with a coin for scale, then a Blender plugin to design the brace. About
  four hours including plaster curing.
- Printed in Formlabs Dental LT Clear resin.
- Bite tests: hollow housings broke at 87 to 143 N; resin-filled housings at
  662 to 2,173 N. Average human bite force is about 285 N.
- In a full-day study, 10 participants wore the brace for 6.9 hours on average.
  Most preferred a design that leaves the front teeth uncovered, because it
  causes less lisping.
- The authors warn that a one-sided molar-only design is a choking hazard unless
  permanently attached.

## Other approaches considered

- **Muscle sensing (EMG) on the face or neck:** works for about 8 to 12 fixed
  commands in wearable form, and accuracy drops each time the device is put back
  on. Open-vocabulary results need many electrodes on the face and hours of
  data from one person. Not chosen.
- **Murmur microphones behind the ear:** support dictation, but need some quiet
  sound. A possible later mode.
- **Radio sensing in glasses** (Subvocal) and **sonar glasses** (Cornell
  EchoSpeech): promising, but need hardware and data a hobby project cannot
  easily match.
- **Augmental MouthPad:** a shipping in-mouth tongue trackpad with a battery.
  It shows a battery-powered retainer can be made safe enough to sell, with
  certified cells and dental-grade manufacturing.
