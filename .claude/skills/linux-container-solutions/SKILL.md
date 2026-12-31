---
name: linux-container-solutions
description: Work out how a Windows-bound application can move to a Linux container by comparing three approaches - split the app and leave the rest on Windows, run the app fully on Linux with a Windows server behind it, or convert everything and replace the Windows parts (for example CUPS instead of the print spooler). Use when someone asks how to get an app off Windows, which migration option to take, whether a Windows feature has a Linux replacement, or after explore-windows-coupling. It prepares the choice; the developer makes it.
argument-hint: "[path to the code]"
---

# Step 3: Find the solution

**Needs:** `docs/migration/CURRENT_STATE.md`; if it is missing, do `explore-windows-coupling` first.
**Leaves:** `docs/migration/SOLUTIONS.md`. **Next:** `record-adr`, where the developer chooses.

This choice decides what the developer will run, pay for and maintain for years. Prepare it so well that
they can make it in five minutes, and don't make it for them.

## The three approaches

| | A. Split | B. Linux app, Windows behind it | C. Fully Linux |
| --- | --- | --- | --- |
| Idea | Endpoints that can run on Linux move to a container. The rest stays in the Windows application. | The whole application runs in the container and calls a small Windows service for what only Windows can do. | The application runs in the container and every Windows feature gets a replacement. |
| Example | Items on Linux, printers on Windows | The container sends a print job to a Windows server that uses the spooler | CUPS instead of the spooler |
| Clients | Need a router, or two addresses | One address | One address |
| Windows server | Yes, with the complete application | Yes, with a small service | **No** |
| New code | Least | A service, and the calls to it | A replacement for each feature |
| If Windows is down | Only its own endpoints fail | Only the features that need it fail | Does not apply |
| Rollback | Send all traffic to Windows | Previous image, or the old application | The old application, if it is kept |
| Main risk | Two things to deploy, routes that drift apart | Network, login and timeouts between the two | Different output or behaviour, found late |

The application code that is only accidentally tied to Windows gets fixed in the same way in all three.
Only the **real** findings make the difference.

## Think like a lazy senior developer

The best code is the code never written. Design every approach as the least new code that solves the whole problem.

- **Know the reach first.** List what the change touches: callers, tests, configuration, existing installations. That is
  the scope. Extra features aren't.
- **Take the first option that fully works:** leave it out, reuse what the codebase has, use the platform or standard
  library, use a dependency that is already there, and only then write new code.
- **Nothing "for later".** No layer, option, package or service that nobody asked for. Deleting beats adding, and the
  existing structure stays.
- **Lazy about the solution, never about the problem.** Don't cut validation, security, error handling that prevents
  data loss, what real devices need, or anything the developer asked for.
- **Say what you left out.** End each approach with one or two lines: what was skipped or not checked, and the risk the
  developer must know. For a known limit, say when it stops being good enough.

When an approach is written down, read it once more with these rules and cut.

## 1. Ask for the facts that decide

Some facts aren't in the code, and one answer can rule an approach out. Ask only what you can't find out,
all at once, before you compare:

- Does the Windows server stay anyway, for other software?
- How is the device attached: network, or a cable to that server?
- Who calls the application, and can they use a second address?
- May the output look different, such as a document rendered by another library?

If nobody can answer now, state your assumption, and what would change if it is wrong.

## 2. Work out all three for this application

Always do all three, even if one looks unlikely. The developer needs to see why it is out.

Make a table with one row per **real** finding and one column per approach: what would happen to exactly
this feature. For C, name the concrete replacement and what changes for users. Read
`${CLAUDE_SKILL_DIR}/references/windows-features.md` for replacements, ways to reach Windows, and traps.

For each approach, give:

- what runs where, as a small diagram, and new packages or services
- which end-to-end tests keep passing, and which expectation would have to change
- what clients see when a part is down
- rollback, the amount of new code, and running cost such as a Windows license
- what existing installations must do

**The approaches can be mixed per feature**, for example C for documents and B for printers. Offer a mix
only if it is better than each pure one.

**Special cases**

- No real finding: A and B are pointless. Say so, and C is just the cleaned-up application.
- .NET Framework, WebForms or WCF: porting comes before any of the three. Estimate it separately.
- A desktop application, or almost everything is real: a Linux container may be the wrong goal. Say so.

## 3. Try what the comparison depends on

If a claim would decide the choice, prototype it in a scratch copy: the replacement library with a real
example, the call to a second service, the base image. A replacement that was only read about is a guess,
so mark it as one.

## 4. Write SOLUTIONS.md

1. **The question** in two sentences, with a link to `CURRENT_STATE.md`.
2. **The comparison:** the three approaches side by side, then the table per real finding.
3. **Recommendation:** one approach, the main reason, and what would change your mind.
4. **Each approach** in half a page, ending with what was left out and the main risk.
5. **Evidence:** what you ran, what comes from documentation, and what is only reasoned.

Mark the recommendation as open. Don't write that something was decided.

## Finish: stop here

Show the developer a short comparison, your recommendation, and any open question. Then continue with
`record-adr`. **Don't change the application until they have chosen.** That also holds if one approach
looks obvious to you: they know things about their servers, customers and plans that the code doesn't show.
