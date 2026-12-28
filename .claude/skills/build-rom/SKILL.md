---
name: build-rom
description: Use when someone asks whether their TV box is suitable, wants to build, port or install an Android TV ROM or GSI for a TV box, asks where to start, or returns to a box that is half done. Start here for any Amlogic TV box ROM request. Vietnamese - box có hợp không, làm ROM, build ROM cho box, làm tiếp.
---

# Build a ROM for an Amlogic TV box

The entry point. This skill only finds the current step and hands over to the right skill.

## Start

1. Look at `boxes/*/progress.md`. If a box is in progress, read the file, say which step it is at, and continue there.
2. New box: ask for its name and use a directory name like `my-box`. Create `boxes/<name>/progress.md` from the template below.
3. If the user only wants to know whether their box is suitable, do steps 1 and 2: they are read only and change nothing on the box. Say so: it is a good place to begin for anyone who is unsure.
4. Before step 3, say once: *flashing erases everything on the box, and there is always a risk of breaking it*. If the user agrees, write the date in the file.

## Steps

| Step | Skill | Done when |
|---|---|---|
| 1. Check the computer | `python3 scripts/hostcheck.py 1` | prints `READY` |
| 2. Read the box, rule it out early | `check-box` | the user confirmed the device, `compat.py` does not print `DO NOT PROCEED` |
| 3. Rescue `.img` | `rescue-file` | `verify` prints `PASS` and flashing mode is known to work |
| 4. Check compatibility | `check-box` | `OK TO TRY`, or `UNSURE` and the user accepted every reason |
| 5. Try a prebuilt ROM | `try-gsi` | the box shows a picture |
| 6. Build your own ROM | `build-source` | `rc=0` |
| 7. Pack and flash | `pack-and-flash` | `PASS`, and the box shows a picture |
| 8. Fix problems | `fix-problems` | the problem is gone, with evidence |

Do not skip steps. If the user plans to build (step 6), run `python3 scripts/hostcheck.py 2` at the start as well, so they know early whether the computer is strong enough. Step 5 is far cheaper than step 6: a box that shows nothing with a prebuilt ROM usually shows nothing with your own.

## Progress file template

```markdown
# <box name>
Accepted data loss: <date>
Current step: <number>
Rescue file: <path> sha256 <hash>  | How to enter flashing mode: <how>
## Log
- <date time> <what was done> → <result, evidence>
## Not verified
```

Write it in the user's language, right after every step, including failed ones.
