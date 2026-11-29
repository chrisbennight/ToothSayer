# Safety findings from MouthIO

This page collects what published research and part datasheets report about
the safety of electronics worn in the mouth. It is background reading, not
ToothSayer's safety rules. The project has not written its own safety protocols
yet.

The main source is the MouthIO paper. A few related findings from InvisiSpeech
and the battery maker are included where they cover the same questions. Full
references for the papers are in the [research summary](../research.md); the
battery source is linked where it is cited.

## Materials

- MouthIO printed its braces in Formlabs Dental LT Clear, a resin approved for
  long-term contact with teeth and gums. InvisiSpeech used Formlabs BioMed
  Clear.
- Participants in the MouthIO study reported tongue irritation from sharp edges.

## Housing strength and sealing

- In MouthIO's bite tests, hollow housings broke at 87 to 143 newtons, below the
  average human bite force of about 285 newtons. Housings filled solid with
  resin broke at 662 newtons or more.
- InvisiSpeech filled its housing solid with dental resin and sealed around the
  charging connector and button.

## Choking and swallowing

- The MouthIO authors called a one-sided molar design "small enough to be a
  potential choking hazard if not permanently affixed to the teeth".
- InvisiSpeech's 15-person study used a wired version: the sensor in the mouth
  and the electronics and power outside, connected by thin wires that also
  acted as a tether.
- Of InvisiSpeech's 15 participants, 4 found its one-size mount slightly loose.

## Batteries

- VARTA's CoinPower data sheets state that the cell "must not be used without
  external safety electronics". VARTA's
  [Handling Precautions and Prohibitions for CoinPower cells](https://www.varta-ag.com/fileadmin/varta/industry/downloads/products/lithium-ion-cells/CoinPower_Handling_Precautions_and_Prohibitions_01.pdf)
  require a protection circuit that prevents overcharging, over-discharging and
  excess current.
