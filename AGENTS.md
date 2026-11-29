# Repository guidance

## Scope

This repository holds everything for ToothSayer, a hobby silent-speech input
device that clips onto a back molar and streams to an iPhone:

- `firmware/`: device firmware (nRF Connect SDK / Zephyr).
- `host/`: Python tools for recording sensor data and training the recognition
  model on a computer.
- `ios/`: the iPhone app that receives audio, runs recognition and acts on
  commands.
- `hardware/`: circuit board and mouthpiece designs.
- `docs/`: research summary, design and safety rules.

Use an isolated worktree under `.worktrees/` for every change. Search before
adding a module or dependency. Keep each pull request behaviorally complete and
small enough to review.

## Design goal

A small, low-power device worn in the mouth that lets its user give commands
without audible speech, with recognition running on the user's own phone. The
completion signal for a change is that it moves the device toward being usable
and safe to wear. Do not trade the core capability away to satisfy a stylistic
or speculative concern.

## Safety boundary

[docs/safety.md](docs/safety.md) is the source of truth. In short:

- Parts that touch the mouth use only materials approved for long-term contact
  with teeth and gums, fully sealed, with the housing filled solid.
- Lithium cells have protection circuitry and stay within datasheet charge,
  discharge and temperature limits. Firmware never disables protection and
  fails safe on a fault.
- Wired, tethered prototypes come before any battery is worn in the mouth.
- Never present an untested design as safe to wear. Say what was measured and
  what was not.

## Privacy

Recorded speech and sensor data are personal data. Keep them on the user's
devices unless the user explicitly sends them elsewhere. Recorded data and
trained models stay out of Git (see `.gitignore`).

## Required verification

Before every commit or push, run the steps of the `checks` job in
`.github/workflows/ci.yml` (a secret scan and an offline check of Markdown
links and heading anchors; both need Docker) and read an explicit zero exit
status for each. The workflow is the single source for the exact commands and
pinned tool versions.

Each component adds its own build and test commands here when its code
arrives. Every behavior change needs a test that fails when the change is
reverted. Tests use fakes and recorded fixtures and never require a person to
wear hardware.

After moving or renaming anything, search Markdown and comments for stale
references. Link to files and headings, never line numbers.

## Pull requests and AERB

GitHub Actions runs the `checks` job on pull requests. Request an AERB review
of each pull request and require `pr-review/gate` on the current head. A missing
AERB status is an enrollment failure, not a reason to skip review. Fill in the
pull request template, including the design goal and acceptance criteria.

## Writing

Use plain, standard English. Explain technical terms the first time they appear
in user-facing documents. Do not cite plan, ticket or review numbers in source
comments.
