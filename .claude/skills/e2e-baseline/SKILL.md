---
name: e2e-baseline
description: Make sure an application has end-to-end tests that check its behaviour from the user's side, and create the missing ones from the original behaviour before anything is changed. Use before a refactoring, migration, port, containerization or framework upgrade, when someone asks for e2e, acceptance, smoke or regression tests of an API, CLI or service, or when existing tests pass although the application doesn't work.
argument-hint: "[path to the code]"
---

# Step 2: Pin today's behaviour with end-to-end tests

**Needs:** the list of endpoints or commands, from `docs/migration/CURRENT_STATE.md` or read from the code.
**Leaves:** a suite that can judge any version of the application, and `docs/migration/E2E_BASELINE.md`.
**Next:** `linux-container-solutions` for a migration.

These tests are the only proof, later on, that users still get what they get today. So they are written
from the original, before the change, and they see only what a user sees.

## 1. Look at what exists

Run the existing tests and read what they check. Tests of names, constants or mocks can pass while the
application crashes at startup. Then make a table: every endpoint or command, and which test checks its
**data**. Keep good end-to-end tests and add only what is missing.

## 2. Write what is missing

Use the project's own test framework and language. If it has none, take the usual one for its stack.

- **Only the public interface:** HTTP, command line, files. Don't reference the application's code, so
  that the same suite can judge the original, the new version and the container.
- **Compare the data, not only the status.** A 200 can carry an error, an empty list or a blank image.
- **Cover what changes silently:** a formatted price, a local time in summer and in winter, a name with an
  umlaut, sorting, a generated file.
- **Cover errors users can cause:** an invalid ID, a missing record.
- **Cover today's behaviour completely,** including features that need Windows. What happens to them is
  decided later, so mark them (`needs Windows`) and don't leave them out.
- **Don't trigger real effects** such as printing, sending or paying. Test up to that point, or against a
  stand-in, and say so.

The suite takes its target from outside:

| Variable | Meaning |
| --- | --- |
| `E2E_BASE_URL` | Address of a running application. If it isn't set, the suite starts the application itself on a free port. |
| `E2E_TARGET` | `windows` or `linux`, for the few expectations that differ |

If the suite starts the application itself, wait until it answers, stop waiting when the process exits, and
show the process output in the error. Otherwise a crash at startup looks like a timeout.

A test that doesn't apply to the target is reported as skipped, not left out.

Give tests names that say what they check, and put explanations into `E2E_BASELINE.md`. Don't add comments to the test
code, unless the project's own convention asks for them.

## 3. Take the expected values from the original

In this order of preference:

1. Run the suite against the unchanged application where it works, usually Windows. If you can't, give the
   developer the exact command and ask them to run it.
2. Run the original on Linux in a scratch copy with only the blockers replaced.
3. Derive the values from the source.

Write down which one it was for each group of tests. Values from 2 and 3 are assumptions until someone
runs the suite on the original.

If the original can't start on Linux, its tests fail there for now. Leave them failing and say why. A
skipped test would hide that the application doesn't run.

## 4. Prove that the tests can fail

In a scratch copy, break the application once per kind of test: return an error with status 200, drop a
record, change a value, blank the image. Each break must fail the matching test.

## 5. Write E2E_BASELINE.md

Short: the coverage table with the source of each expected value, how to run the suite against a local
process and against a running address, the results so far on each system, and what isn't covered.

## Finish

Tell the developer what is covered, what the baseline was verified against, and the command to run on
Windows if that is still open.

**From here on, expectations are fixed.** If a later change needs a different one, the developer decides
it, and the decision record names it.
