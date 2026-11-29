# ToothSayer Brand and Style Guide

This directory holds the locked-in visual style reference and brand guidelines
for ToothSayer. All logos, app icons, documentation graphics, and hardware
markings should follow this guide.

## Style reference

![ToothSayer style reference](style-reference.jpg)

`style-reference.jpg` is the visual source of truth for the ToothSayer brand.

## Brand personality and voice

ToothSayer is an open-hardware, open-source silent-speech wearable designed as
an everyday input device for ordinary people. The name is a light play on
*soothsayer*—a quiet whisperer tucked out of sight.

- **Approachable and human.** Warm, clear, and inviting rather than cold or
  clinical.
- **Clever, not gimmicky.** The visual wit sits in small, deliberate details
  (the speech-bubble tail on the tooth, the quiet spark) rather than loud
  effects.
- **Plain and honest.** Match the rest of the repository: use clear, standard
  English, avoid hype, and never present the device as medical or dental gear.

### Name and tagline

- **Project name:** `ToothSayer` — always one word with capital `T` and capital
  `S`. Do not write `Tooth Sayer`, `toothsayer`, or `TOOTHSAYER` in body copy.
- **Primary tagline:** `SPEAK WITHOUT SOUND` — set in uppercase with generous
  letter spacing when paired below the wordmark.

## Logo mark

The mark combines three simple shapes into one friendly emblem:

1. **Rounded molar silhouette:** Soft, friendly curves with a small highlight
   arc on the upper-left crown. Never use anatomical or clinical tooth shapes.
2. **Speech-bubble tail:** The bottom-right root curves gently outward into a
   subtle speech-bubble pointer, signaling speech without needing a separate
   bubble.
3. **Whisper spark and ripple:** A four-point warm amber spark at the upper
   right, surrounded by faint concentric rings that suggest silent vibration and
   wireless transmission.

### Lockups and variants

- **Primary horizontal lockup (light background):** Midnight Indigo mark with
  Whisper Amber spark, paired with the `ToothSayer` serif wordmark and
  `SPEAK WITHOUT SOUND` tagline on Warm Ivory (`#FAF8F5`).
- **Inverted banner / dark lockup:** White mark inside a rounded Whisper Amber
  (`#F97316`) app tile, paired with a white `ToothSayer` wordmark on Midnight
  Indigo (`#1E1B4B`).
- **App icon:** Rounded square tile in Whisper Amber (`#F97316`) with the mark
  in white and a crisp white spark.
- **One-color / silkscreen mark:** For tiny sizes (under 24 px), favicons, or
  circuit-board silkscreen printing, simplify to a solid one-color molar +
  speech-bubble silhouette and solid four-point spark, dropping the fine ripple
  rings so they do not blur or disappear.

## Color palette

| Role | Name | Hex | RGB | Use |
|---|---|---|---|---|
| Light surface | Warm Ivory | `#FAF8F5` | `250, 248, 245` | Primary light background, docs, cards |
| Primary ink & dark surface | Midnight Indigo | `#1E1B4B` | `30, 27, 75` | Logo mark, wordmark, headings, dark banners |
| Primary accent | Whisper Amber | `#F97316` | `249, 115, 22` | Whisper spark, app icon tile, primary buttons |
| Secondary accent | Soft Violet | `#6366F1` | `99, 102, 241` | Links, focus states, interactive highlights |

### Contrast and color rules

- Keep body text and primary marks in **Midnight Indigo** (`#1E1B4B`) on **Warm
  Ivory** (`#FAF8F5`) for strong readability.
- On **Midnight Indigo** backgrounds, use pure white (`#FFFFFF`) or Warm Ivory
  (`#FAF8F5`) for text and marks.
- Use **Whisper Amber** (`#F97316`) sparingly as a focal accent (the spark, the
  app icon tile, or a single primary action). Avoid setting small body text in
  Whisper Amber on Warm Ivory.
- Use **Soft Violet** (`#6366F1`) for secondary UI accents such as links,
  active states, and diagrams so it complements Midnight Indigo without
  competing with Whisper Amber.

## Typography

- **Wordmark (`ToothSayer`):** A sturdy, warm editorial serif with clear,
  slightly playful curves and tight-to-normal tracking (similar in spirit to
  Fraunces, Newsreader, or Playfair Display in SemiBold/Bold).
- **Tagline (`SPEAK WITHOUT SOUND`) and small labels:** A clean geometric
  sans-serif in uppercase with wide letter spacing (similar to Inter, Plus
  Jakarta Sans, or SF Pro in SemiBold).
- **Body text (docs and iOS app):** System sans-serif (SF Pro on iOS, Inter or
  standard sans-serif on the web) for legibility.
- **Technical values, code, and part numbers:** Standard monospace (SF Mono or
  JetBrains Mono).

## Usage guardrails

**Do:**

- Leave clear space around the logo equal to at least the width of the four-point
  spark on all sides.
- Keep the speech-bubble tail and the whisper spark proportional to the molar
  silhouette.
- Use the flat vector aesthetic shown in `style-reference.jpg` for icons,
  banners, and documentation.

**Do not:**

- Stretch, skew, rotate, or add heavy drop shadows or glossy gradients to the
  mark.
- Replace the stylized molar with a realistic, anatomical, or dental-clinic
  tooth.
- Place the Midnight Indigo mark on a dark background without switching to the
  white/inverted variant.
- Recolor the spark in arbitrary colors outside the palette above.

## README headers and files

Lightweight vector headers in this folder follow the palette and mark above.
`header-light.svg` is used at the top of the root `README.md`; the remaining
variants are available for dark surfaces or minimal lockups:

| File | Description |
|---|---|
| `style-reference.jpg` | Locked-in visual style reference board |
| `header-light.svg` | Compact Warm Ivory card banner (used at the top of root `README.md`) |
| `header-dark.svg` | Compact Midnight Indigo card banner with Whisper Amber app tile |
| `header-minimal.svg` | Transparent floating horizontal lockup for light backgrounds |
| `header-minimal-dark.svg` | Transparent floating horizontal lockup for dark backgrounds |

## Planned deliverables

Next production assets to derive from `style-reference.jpg`:

- Standalone mark-only SVGs (`mark.svg`, `mark-mono.svg`)
- GitHub social preview banner (`1280x640`)
- iOS app icon set (`1024x1024`) for `ios/`
- Simplified one-color silkscreen footprint for `hardware/`
