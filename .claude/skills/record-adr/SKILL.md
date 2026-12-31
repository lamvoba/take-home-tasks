---
name: record-adr
description: Put an architecture decision to the developer and record it as an ADR (architecture decision record). Use when an approach has to be chosen between options, after a comparison such as linux-container-solutions, when the developer decides, confirms, rejects or reverses something that shapes the system, or when someone asks for an ADR, a decision log, or why something was built this way.
argument-hint: "[the decision, or the document that compares the options]"
---

# Step 4: Let the developer decide, and record it

**Needs:** the options, for a migration from `docs/migration/SOLUTIONS.md`. **Leaves:** an ADR in
`docs/adr/`. **Next:** `linux-container-implement` for a migration.

An ADR shows later who decided what, and why. It is only worth something if it is true, so the choice and
the reasons have to be the developer's own.

## 1. Ask

Ask one clear question with the real options, and one line each on what it means for them: what they will run,
what users will notice, and what it costs. Say which one you recommend. Use the question tool if you have one. If
you can't ask (for example as a subagent), stop and hand the question back to the caller.

**Keep the names and letters of the comparison.** If the document calls an option C, it is C in the question too,
even if you list it first. Otherwise the answer "A" gets recorded as the wrong decision. If an answer could still
mean two things, ask.

- Offer a mix of the options if the comparison found a good one.
- If they ask something back, answer it and ask again. A question isn't a choice.
- **Silence, "looks good" about a document, or your own recommendation is not a choice.**
- If they leave the choice to you, take your recommendation and record that they delegated it.
- If they choose something you advise against, say why once, then record and follow their choice.

After the choice, ask for the reason if they didn't give one. Once is enough.

## 2. Record

If the project already has ADRs, follow their folder, numbering and format. Otherwise copy
`${CLAUDE_SKILL_DIR}/assets/adr-template.md` to `docs/adr/NNNN-short-title.md`, starting at `0001`.

- **Quote the developer exactly** in "Decision".
- **Give only reasons that were stated.** Keep the developer's apart from your own. If they gave none, write
  "not stated". An invented reason falls apart when somebody asks about it.
- **Name the consequences they accepted**, the bad ones too.
- **List every end-to-end expectation that changes**, such as "printers returns 404 on Linux". Everything
  that isn't listed has to stay as it is.
- **Say how it will be checked.**

| Status | When |
| --- | --- |
| Proposed | Written down, but the developer hasn't chosen |
| Accepted | The developer chose, or explicitly delegated the choice |
| Rejected | Considered as its own proposal and turned down |
| Superseded by NNNN | A later ADR replaces it |

## 3. Keep it true

Don't rewrite an accepted ADR when the decision changes. Write a new one, link both, and set the old one to
superseded. Fixing a typo or adding a link is fine.

**What deserves an ADR:** something that would be costly to reverse, or that users or operators notice. That
includes dropping or changing a feature, a new server, service or paid product, a new major version of the
runtime, and moving data or secrets. Smaller choices go into the plan, marked as made by the agent.

## Finish

Show the developer the ADR's decision and consequences in a few lines, with the path, so that they can
correct it.
