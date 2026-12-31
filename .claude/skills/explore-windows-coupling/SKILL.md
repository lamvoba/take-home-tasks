---
name: explore-windows-coupling
description: Explore an unfamiliar codebase and record its current state, above all what ties it to Windows and whether each tie is real. Use this first whenever someone wants to move, port, containerize or dockerize an application from Windows to Linux, asks why a service won't start on Linux or in Docker, asks what an app needs from Windows, or has inherited code that uses the registry, Event Log, GDI+, printers, COM, DPAPI, IIS, Windows services, net4x or net*-windows targets, pywin32 or C:\ paths. Changes no source code.
argument-hint: "[path to the code]"
---

# Step 1: Explore the current state

**Needs:** the code. **Leaves:** `docs/migration/CURRENT_STATE.md`. **Next:** `e2e-baseline`.

The aim is a record that someone can decide from: what the application does, what it needs from Windows,
and which of those needs are real. Most Windows references turn out to be configuration, logging or a
file in the wrong project.

Don't change source, tests or build files in this step, and don't start on a solution. Remove code to see
what breaks only in a scratch copy.

## 1. Read the source

Read the project's instructions and README for constraints, but verify every claim you repeat against
the code. Then find the entry points, the build files, how the parts reference each other, and every
endpoint or command a user can call.

Run the scanner:

```sh
python3 ${CLAUDE_SKILL_DIR}/scripts/scan_coupling.py PATH
```

It only matches text, so treat its output as a reading list. Open every file it names, and read what it
can't judge: startup code, dependency wiring, installers, deployment scripts.

## 2. Judge every finding

Ask **what the application wants, not which API it calls**:

| Verdict | Meaning | Example |
| --- | --- | --- |
| Accidental | It wants something every system has | A registry read that is only configuration |
| Misplaced | It needs nothing from Windows but sits in a Windows project | A statistics module next to the printer module |
| Real | The Windows feature is the point | Listing the printers installed on the machine |
| Silent | It runs on Linux but may answer differently | Currency formats, time zones, file name case |

Read `${CLAUDE_SKILL_DIR}/references/coupling.md` before judging. It lists the common dependencies with
their usual verdict, replacement and trap.

Look at the direction of references too: one composition file that constructs a Windows type can force a
whole library onto Windows.

## 3. Try it on Linux

Build and start the unchanged code in a Linux container and note the first failure. In a scratch copy,
remove that blocker and start again, until it runs. The first crash hides the next one, and this shows
how deep the problem goes. Then call every endpoint or command.

Silent findings don't crash, so call those endpoints too and look at the data.

## 4. Write CURRENT_STATE.md

Use the project's own place for documents if it has one. Leave out sections that would be empty.

1. **Summary:** does it run on Linux today, and how deep is the coupling? Three or four sentences.
2. **What users can call:** every endpoint or command, and whether it works on Linux. The end-to-end
   tests are built from this list.
3. **How it fits together:** projects or packages, their targets, who references whom.
4. **Where the coupling is:** location with line number, what it uses, what the application wants from it,
   verdict.
5. **What happens on Linux:** build, tests, and each start attempt with its error.
6. **Findings that affect the work:** outdated runtime, tests that prove little, documents that contradict
   the code, no login on an API that is about to be reachable.
7. **Questions only people can answer:** who calls it, how a device is attached, what runs on that server
   besides this application, whether the installed version matches the code.
8. **Not checked.**

## Finish

Tell the developer in a few lines what really needs Windows, what doesn't, and the questions from
section 7. Don't recommend a solution yet: that is step 3, `linux-container-solutions`, and it needs the
tests from `e2e-baseline` to be trustworthy.
