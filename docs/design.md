# Design

Status: plan only. Nothing here has been built or measured. Figures marked
"estimate" must be confirmed on hardware.

## System overview

```text
 mouthpiece (on a back molar)                iPhone
 +------------------------------+   BLE   +------------------------------+
 | vibration sensor -> MCU      | ------> | receive and decode audio     |
 | compress audio, stream only  |         | Whisper encoder              |
 | when triggered               |         | silent-speech adapter        |
 | protected cell, charger      |         | Whisper decoder              |
 +------------------------------+         | match to command list        |
                                          | run Shortcut / Home Assistant|
                                          +------------------------------+
```

The device does as little as possible: read the sensor, compress the audio and
send it over Bluetooth Low Energy (BLE). All recognition runs on the phone.
Training runs on a computer.

## Sensor

Knowles/Syntiant V2S200D voice vibration sensor, chosen because it is sold in
small quantities (the Sonion part used by InvisiSpeech is only available through
sales representatives).

| | V2S200D |
|---|---|
| Output | Digital PDM, like a digital microphone |
| Response | Within 3 dB up to 4 kHz; usable bandwidth 10 kHz |
| Noise density | 9 µg/√Hz |
| Size | 3.3 x 2.3 x 0.93 mm |
| Current | 290 µA low-power mode, 700 µA normal mode |
| PDM clock | 600 to 950 kHz low-power; 1.2 to 3.3 MHz normal |

Sources: [Syntiant datasheet](https://pub-6bab7784affa4e918cecdeaf9b754429.r2.dev/syntiant.com/products/sensors/v2s/Syntiant%2BV2S200D%2BDatasheet%2BRev%2BC.pdf),
[Knowles user guide](https://www.mouser.com/datasheet/2/218/v2s200d_user_guide-3179748.pdf).

The sample rate is set by the microcontroller, not the sensor. InvisiSpeech
streamed at an effective 8 kHz, keeping content up to 4 kHz.

To verify: whether the chosen microcontroller's PDM clock options reach the
sensor's low-power range.

## Microcontroller and radio

Target: Nordic nRF54L15. Bench prototypes may use nRF52840 development boards.

| | nRF54L15 | nRF52840 |
|---|---|---|
| BLE transmit, 0 dBm | 4.8 mA | 6.4 mA |
| BLE receive, 1 Mbps | 3.4 mA | 6.4 mA |
| Sleep | 0.7 to 2.9 µA | about 1 to 2.4 µA |

Source: [Nordic comparison](https://devzone.nordicsemi.com/nordic/nordic-blog/b/blog/posts/next-level-nrf54l-series-cutting-power-consumption-even-further).

Estimate: 1.5 to 3 mA total while streaming compressed audio, and tens of
microamps while connected and idle. InvisiSpeech measured 12 mA idle, far above
these chips' sleep current. That suggests its prototype rarely used a low-power
sleep state, in which case sleeping properly would provide most of the saving.
Confirm this by measurement.

The phone talks to the device over a custom BLE service using Core Bluetooth;
no Apple accessory certification is needed for this.

## Battery

| Cell (VARTA CoinPower) | Capacity | Size | Weight |
|---|---|---|---|
| CP7840 | 12 mAh | 7.8 x 4.0 mm | 0.5 g |
| CP9440 | 29 mAh | 9.4 x 4.0 mm | 0.8 g |
| CP1240 | 50 mAh | 12.1 x 4.0 mm | 1.3 g |

Source: [VARTA product overview](https://www.varta-ag.com/fileadmin/varta/industry/downloads/products/Product_Overview_2025_Web.pdf).

Starting choice: CP9440. At the estimated 2.5 mA while streaming it would give
about 11 hours of continuous streaming. A protection circuit is required (see
[safety.md](safety.md)). The circuit board and radio module, not the battery,
set the overall size.

## When the device streams

Streaming only when needed is the main power saving. In order of complexity:

1. **Push-to-talk from the phone or Apple Watch.** Lowest power. First version.
2. **A deliberate gesture in the mouth,** such as a tongue-pressed button or a
   double tooth click picked up by a low-power motion sensor. Untested idea.
3. **On-device activity detection,** keeping the sensor in low-power mode and
   streaming when vibration starts. Costs roughly 0.3 to 0.5 mA continuously
   (estimate).

## iPhone app

- Receives and decodes the audio.
- Runs Whisper with [WhisperKit](https://github.com/argmaxinc/WhisperKit), which
  runs the audio encoder and text decoder as separate Core ML models. The
  silent-speech adapter is inserted between them, which needs a small change to
  WhisperKit.
- Matches the text to the user's command list and runs the action (iPhone
  Shortcuts or Home Assistant).

Open risk: whether iOS lets the recognition model run while the app is in the
background. Test this early. Fallbacks are keeping the app open, an Apple Watch
app, or sending audio to the user's own server.

## Training

Train on a computer with PyTorch from pairs of silent and spoken recordings of
the same sentences, made with ToothSayer's own sensor. Convert the trained
adapter to Core ML for the app.

## Build stages

1. Bench rig: development board and sensor, wired, with recognition in Python
   on a computer.
2. iPhone app with on-phone recognition; background behavior tested.
3. Power work: sleep modes, push-to-talk, measured current.
4. Miniaturization: smallest module, protected cell, resin-filled molar mount,
   following the build order in [safety.md](safety.md).
