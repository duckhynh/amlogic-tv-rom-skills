# Build an Android TV ROM for Amlogic TV boxes

People who use this repo usually know little about building ROMs. **Always answer in the user's own language**, in short sentences, and explain a technical word the first time you use it. The tools print English: explain their output, do not just paste it. Start everything with the `build-rom` skill.

Every box is its own case. Never assume a value, fix or result from another box, even with the same chip.

## Rules

1. **Have a rescue `.img` for this exact box before touching the box.** Without it, stop at the step of finding the file.
2. **Say it first, then do it.** Before each step: what you will do, which commands, what will be lost. Wait for a yes. One yes covers one step.
3. **Data:** building a ROM means accepting the loss of all data on the box. Say so once at the start and write it in the progress file; do not ask again at every flash.
4. **Never write** bootloader, env, tee or factory on their own. Never unlock the bootloader with a command.
5. **When flashing choose `Normal Erase`.** `Erase All(INCL UnifyKey)` and `Erase Key` delete keys unique to each box, and the rescue file may not bring them back.
6. **Numbers come from the tools**, not from memory and not from another box. If something could not be read, say so.
7. **"Done" needs evidence:** a check printed `PASS`, or the user saw it on the TV. Everything else is "not verified".
8. **Stop on errors**, save the log, and find the cause with the `fix-problems` skill. Never try several things at once.
9. **No other heavy work during a build**, including packing and copying large files.
10. **Downloads:** name the site and size first. Only use the official site of a project or a source the user picked.
11. **Never put on git or send away:** `boxes/`, firmware, ROMs, Google apps, signing keys, IP addresses, accounts.

`DO NOT PROCEED` from `compat.py` is a real stop. If the user still wants to go on, explain why not; do not look for a way around it.

Run the tool tests: `python3 -m unittest discover tests`
