# Safety rules

ToothSayer puts electronics, and eventually a lithium cell, inside the mouth.
These rules apply to every design and build in this repository. They come from
the InvisiSpeech and MouthIO research papers (see [research.md](research.md))
and from the battery maker's datasheet requirements.

This is not a medical device and nothing here has been tested for safety. Do not
build or wear anything from this repository unless you understand and accept
the risks.

## Materials

- Anything that touches the mouth is printed in a resin approved for long-term
  contact with teeth and gums (for example Formlabs Dental LT Clear or BioMed
  Clear), washed and cured exactly as its maker specifies. Ordinary hobby resins
  and filaments are not acceptable.
- Edges are polished smooth. Participants in the MouthIO study reported tongue
  irritation from sharp edges.

## Housing strength and sealing

- The electronics housing is filled solid with resin before it is worn. In the
  MouthIO tests, hollow housings broke at 87 to 143 newtons, below the average
  human bite force of about 285 newtons; resin-filled housings broke at 662
  newtons or more.
- The housing is fully sealed. Openings for a charging connector or button are
  sealed around with resin.
- The housing sits beside the teeth, away from the biting surfaces.

## Choking and swallowing

- A small device clipped to one side of the teeth can come loose. The MouthIO
  authors called a one-sided molar design "small enough to be a potential
  choking hazard if not permanently affixed to the teeth".
- A device that holds onto a single molar, such as the InvisiSpeech hook, is
  only ever worn tethered: wired to electronics outside the mouth, or attached
  to a cord that leaves the mouth, so it cannot be swallowed or inhaled if it
  comes loose. Passing a fit trial does not make a single-molar clip safe to
  wear untethered.
- Untethered wear requires a custom-fitted brace that grips several teeth,
  made from an impression or scan of the wearer's own teeth.
- Never wear a prototype while eating, drinking anything except water, or
  sleeping.

## Batteries

- Use only a certified rechargeable cell with a protection circuit. VARTA's
  CoinPower datasheet states the cell "must not be used without external safety
  electronics".
- Keep charge and discharge current, voltage and temperature within the cell
  and charger datasheet limits, including the cell's minimum (cut-off) voltage
  during use. Charge only when the device is out of the mouth.
- Prefer the smallest cell that meets the runtime need. Less stored energy means
  less harm if a cell fails.
- Firmware never disables charger or battery protection and powers down on any
  fault.

## Build order

1. An empty, resin-filled dummy mouthpiece to test fit and comfort.
2. A tethered, wired sensor with all electronics and power outside the mouth.
3. Electronics and battery in the mouth, only after steps 1 and 2 have worked,
   and untethered only in a brace that grips several teeth.

## Hygiene

Clean the mouthpiece as you would a dental retainer (retainer-cleaning tablets
or isopropyl alcohol). Do not share a mouthpiece between people. Do not wear one
during dental treatment or with dental disease.
