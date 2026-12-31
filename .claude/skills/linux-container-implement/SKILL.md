---
name: linux-container-implement
description: Carry out an accepted decision to move an application from Windows to a Linux container - refactor the code, write the Dockerfile, and prove the result with the end-to-end tests that were written before the change. Use after the developer has chosen an approach (accepted ADR), to continue such a migration, or to write or harden a Dockerfile for an app that came from Windows and check the image.
argument-hint: "[path to the ADR or the code]"
---

# Step 5: Implement the decision and verify it

**Needs:** an **accepted** ADR, and the suite from `e2e-baseline`. **Leaves:** the changed code, a tested
image, `docs/migration/PLAN.md`, `README.md` and `RUNBOOK.md`. **Next:** only if the developer or the task
asks for it, `github-actions-pipeline` and `helm-chart`.

If there is no accepted ADR, stop and use `record-adr`; don't start from your own recommendation. If there is
no end-to-end suite, do `e2e-baseline` first, because afterwards nobody can tell what the original did.

## 1. Plan

Check that the code still matches `CURRENT_STATE.md`. Then write `PLAN.md`, so that a fresh session could do
the work: the target design, and ordered tasks, each with the exact change, the command that checks it, and
"done when". List smaller choices you made yourself, marked as not confirmed.

**Come back to the developer** if the approach doesn't work as decided, an expectation has to change that the
ADR doesn't list, or you would need a new server, service, paid product or major version. Record the answer
with `record-adr`.

## 2. Change the code

For every approach:

- **Turn the references around.** Shared code knows nothing about Windows; each host picks its own modules.
  Done well, the build itself rejects a Windows reference from the Linux side.
- **No `#if`, no stub, no operating system check that hides a missing feature.** An absent route tells the
  client the truth; an empty list doesn't.
- **Configuration** comes from the environment or the framework's standard mechanism. If a required setting is
  missing, stop at startup and name it. No silent fallback to the old source.
- **Logs** go to standard output. **Listen on all interfaces:** an app bound to `localhost` can't be reached
  from outside its container.
- **Write the least code that fully works.** No packages, layers or options that nobody asked for.
- **Explain in the documents.** Don't add comments to source or configuration files, unless the project's own
  convention asks for them.

For the chosen approach:

| Approach | Do | Watch for |
| --- | --- | --- |
| **A. Split** | A new Linux host with the portable modules. The Windows host keeps its name and **all** modules. | Endpoints that stay on Windows are absent on Linux (404). Describe the router; build it only if asked. |
| **B. Windows behind it** | The Linux app calls a small Windows service that hosts the existing Windows code. | A time limit, clear errors (502, 504), a login between the two. Without the address of the service, stop or leave the routes out, as the ADR says. |
| **C. Replacement** | The replacement sits behind the same public interface. | "The service is down" must not look like "nothing found". Test with a real document or device, or say that you didn't. |

Keep the Windows build working for as long as the ADR needs it, for rollback too.

## 3. Build the image

Read `${CLAUDE_SKILL_DIR}/references/container.md` first. Choose the base image from the silent findings in
`CURRENT_STATE.md`: the smallest images often have no culture or time zone data, and then prices and times fail
while the health check stays green.

## 4. Verify with the end-to-end tests

Use the suite from step 2 **as it was**. Only expectations that the ADR lists may change.

1. The new version as a local process on Linux.
2. The running container, through `E2E_BASE_URL`.
3. The Windows build, on Windows. If you can't, give the developer the command and ask for the result.
4. For A, both hosts, and through the router if there is one. For B, with the Windows service running, stopped
   and slow. For C, with the replacement running and stopped.

Then check the image:

```sh
python3 ${CLAUDE_SKILL_DIR}/scripts/check_container.py IMAGE --port 8080 --health /healthz \
  --env NAME=fake-value --required NAME --break-env PORT_SETTING=9090 --forbid 'WINDOWS|FILE|NAMES'
```

It checks the user, start with a read-only file system and no capabilities, health, a health check that can
also fail, missing settings, baked-in values, leftover Windows files and a clean stop. Fix a failure at its
cause. If a check doesn't apply, say why.

If `explore-windows-coupling` is installed, run its scanner on the Linux side again. Any `api` hit left there
needs an explanation.

## 5. Hand over

- **`README.md`**, half a page: what runs where and why, a link to the ADR, configuration and secrets, the main
  trade-off, what production would still need, what isn't done.
- **`RUNBOOK.md`**, for someone who has never seen the project: settings, build, run, verify with expected
  output, roll back (also for the first release, which has no earlier image), what existing Windows
  installations must do **before** the update, symptoms and fixes, and which parts were run as written.

If one of these files exists, extend it. Pass secrets with `-e NAME` without a value, so that they stay out of
the command history, and use an obviously fake value in examples.

## Finish

Tell the developer: what runs on Linux and what on Windows, the test results per system, what wasn't checked,
and which of your own choices they haven't confirmed. Commit, push or publish only when asked.
