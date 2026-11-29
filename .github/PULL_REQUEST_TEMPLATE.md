## Change type

- [ ] Firmware
- [ ] Host tools (recording, training)
- [ ] iOS app
- [ ] Hardware (circuit board, battery, mouthpiece)
- [ ] Safety rules
- [ ] Workflow / CI
- [ ] Dependency update
- [ ] Documentation only

## Design goal

What this change achieves and why.

## Acceptance criteria

- Observable behavior that defines success.

## Change narrative

Describe what changed and why.

## Verification performed

- [ ] `python3 scripts/check_docs.py`
- [ ] `python3 -m unittest discover -s scripts/tests`
- [ ] Component-specific build and tests (list them)
- [ ] Bench measurement on hardware, if behavior depends on it (describe setup and results)

## Safety and privacy

For firmware and hardware changes, describe effects on battery charging and
protection, sealing, materials in contact with the mouth, mechanical strength,
heat, and swallowing or choking risk. For software, describe where recorded
speech or sensor data goes. State `Not applicable` if none.

## Open questions

List unresolved assumptions or state `None`.

## Non-goals

State what this pull request deliberately leaves out.
