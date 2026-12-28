[![English](https://img.shields.io/badge/English-selected-2ea44f?style=for-the-badge)](README.md) [![Tiếng Việt](https://img.shields.io/badge/Ti%E1%BA%BFng_Vi%E1%BB%87t-xem-555555?style=for-the-badge)](README.vi.md)

# Build an Android TV ROM for your Amlogic TV box

Skills for [Claude Code](https://claude.com/claude-code) that work from **your** box: they read it, tell you whether it is suitable, and guide you step by step, in your own language, to a ROM you can flash. You do not need to know how ROMs are built.

## Check your box first, nothing gets changed

Not sure? Start here. This part **only reads** your box. Nothing is flashed, erased or installed on it, and you can stop at any time. You need a Linux computer with Claude Code, `git` and `adb`.

```bash
git clone https://github.com/duckhynh/amlogic-tv-rom-skills.git
cd amlogic-tv-rom-skills
claude
```

Then type: **is my box suitable?**

You turn on debugging (ADB) in the settings of the box, and get an answer like this:

| Your box | What you are told |
|---|---|
| Amlogic, Android 11 or newer, with Treble | Which system type fits it (32 or 64-bit) and which firmware file to look for |
| Something is doubtful, such as older drivers (Android 9 or 10) | Every doubt is explained; you decide |
| Another chip, or no Treble | `DO NOT PROCEED`, before you spend time or money |

When you want to go on, type **build a ROM for my box**. You are asked before every step, and can type **continue** another day.

## Before you flash

- **Flashing erases all data on the box and can break it.** You do this at your own risk.
- That is why nothing is flashed until you have a stock `.img` for your exact box **and** have tried entering flashing mode. That file is your way back.
- Files for another chip or board, damaged files and unsuitable firmware are refused.
- Distilled from making one real ROM for an Amlogic box. Other boxes are not verified yet, and the kit as a whole has not yet been run from start to finish.

## What you need

- A TV box with an **Amlogic** chip and working settings, so debugging (ADB) can be turned on. Rockchip and Allwinner are not supported.
- **A stock `.img` firmware for your exact box.** It is your way back if something breaks, and the base of the new ROM. If you do not have it, you are told what to look for.
- A Linux computer, see below.
- A Windows computer and a USB cable with type A on both ends, for flashing with USB Burning Tool.

## Build computer requirements

| | Trying a prebuilt ROM only | Building your own: **minimum** | Building your own: **recommended** |
|---|---|---|---|
| CPU | Any 64-bit x86 | 64-bit x86, 6 cores | 8 cores / 16 threads or more |
| RAM | 8 GB | 24 GB, plus swap for about 64 GB in total | 64 GB, plus swap |
| Free disk | 20 GB | 300 GB SSD | 500 GB or more, NVMe SSD |
| System | 64-bit Linux, Python 3.10+ | 64-bit Linux, glibc 2.17+, Python 3.10+ | Ubuntu 24.04 or Linux Mint 22 |
| Internet | Download of about 0.6 GB | Unmetered, source is over 100 GB on disk | Fast and unmetered |

- **Where these numbers come from:** a real Android TV 16 build on an 8-core i7-11800H laptop with 24 GB of RAM plus swap, on Linux Mint 22.3. Source and build output took about 180 GB. The 6-core minimum has not been tested by us.
- **Google asks for more:** [at least 64 GB of RAM and 400 GB of free disk](https://source.android.com/docs/setup/start/requirements), and mentions about 6 hours for a full build on 6 cores with 64 GB. With less RAM expect it to take longer.
- With less than 64 GB of RAM, swap is required. Without it the computer can freeze.
- macOS, Windows, WSL and virtual machines have not been tested.

Check your computer with `python3 scripts/hostcheck.py 2`.

## Steps

1. Check the computer
2. Read the box details (changes nothing on the box)
3. Get a rescue `.img` for this exact box. **Without it, it stops here**
4. Compare the box with the file: OK to try, unsure, or do not proceed
5. Try a prebuilt ROM to see whether the box shows a picture
6. Download the source and build the Android TV ROM
7. Pack, check and flash
8. Fix problems

## Not possible yet

- Repartitioning when the stock ROM leaves too little room for the system, and turning off boot signature checks (AVB). Both are detected, and it stops.
- Detecting a mix-up of 32-bit and 64-bit system files. There is only a table for choosing the right one.
- Flashing from Linux.
- Google apps are not included. The built ROM uses the simple AOSP home screen.

The build configuration is made from the details of your box, 32 or 64-bit. Both templates load in the build system, but **neither has been built completely in this form**. The 64-bit one has never run on a box.

## In this repo

| Path | Content |
|---|---|
| `.claude/skills/` | 7 skills, found automatically when the repo is opened |
| `scripts/` | The tools; run them with `--help` |
| [`docs/troubleshooting.md`](docs/troubleshooting.md) | Fixes by symptom: how to check, try and keep each one |
| `templates/` | Android TV configuration template |
| `fixes/` | Optional fixes, used only when your box shows the symptom |

Your own box data stays in `boxes/` and `build/` and never goes to git. Run the tests with `python3 -m unittest discover tests`.

## Contributing

Every box report helps the next owner. Whether it worked or stopped halfway, [send a box report](https://github.com/duckhynh/amlogic-tv-rom-skills/issues/new?template=box-report.yml). Do not send firmware, apps or logs with private information. Run `python3 scripts/scan_private.py` before opening a pull request.

## License

Apache-2.0. The patch in `fixes/` changes AOSP code and is also Apache-2.0. This repo contains no vendor firmware and no links to it.
