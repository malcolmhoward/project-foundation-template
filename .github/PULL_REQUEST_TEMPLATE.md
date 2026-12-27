## Summary
<!-- Brief description of changes -->

## Reviewer Guide
*A short map for whoever reviews this PR, person or AI model. Keep every heading; under one that doesn't apply, write "Not applicable: …" with the reason.*

- **Size:** <!-- files, additions and deletions by category (code, tests, docs, config), and commits, taken from `git diff --stat` against the base branch, not estimated -->
- **Shape:** <!-- what kind of change this is, and how much of it is moved or renamed rather than new -->
- **Reading order:** <!-- the files or sections to read, in order, with links -->
- **Needs judgment:** <!-- decisions the maintainer should make or confirm, as opposed to facts they can check -->
- **Verify locally:** <!-- commands a reviewer can run, and what they should show. For an option, a config key, or a default, add a state table (CONTRIBUTING.md, step 6) -->
- **Not covered:** <!-- what this PR deliberately leaves out, with the issue that tracks it -->

## Known Issues
*Every problem found while writing or reviewing this PR, and not fixed in it: one line each, with a status. **Deferred** links the issue that will fix it and says why it is out of scope here; **accepted** says why it stays as it is, so no issue is needed. Fix a problem in this PR instead when all four of these are true: (1) it shares the linked issue's cause; (2) it fits in this review, with a test of its own; (3) it needs no new decision; (4) without it, the PR would ship something known to be wrong. "The issue didn't ask for it" isn't a reason to defer. Write "None." if there are none.*

<!-- - Problem → #issue: **deferred**; why it is out of scope here -->
<!-- - Problem → no issue: **accepted**; why it stays as it is -->

## Type of Change
- [ ] Bug fix (non-breaking change that fixes an issue)
- [ ] New feature (non-breaking change that adds functionality)
- [ ] Breaking change (fix or feature that would cause existing functionality to change)
- [ ] Documentation update

## Related Issues
<!-- "Closes #123" for an issue this PR completes; "Refs #456" for one it contributes to -->

## Educational Context
<!-- Explain WHY these changes matter, not just WHAT they do -->

---

## Ethical Review

*Principle Zero and the Ethical Pause are defined in [ETHICS.md](https://github.com/malcolmhoward/project-foundation-template/blob/main/ETHICS.md).*

### Contributor Self-Assessment
*Required: Check each box that is fully true and provide documentation below*

- [ ] Principle Zero test completed with documented considerations (in linked issue or below)
- [ ] Ethical Pause taken with documented analysis (in linked issue or below)
- [ ] Identified risks have mitigations OR documented acceptable risk justification

**New concerns found during implementation**: <!-- "None", or list each one with its tracking issue -->

**Summary of Ethical Considerations**:
<!-- Briefly summarize key ethical considerations from the linked issue -->

**Link to Ethical Review**: <!-- Link to issue with completed Principle Zero and Ethical Pause sections, OR complete sections below for PRs without issues -->

<details>
<summary>Ethical Review Details (expand if not in linked issue)</summary>

#### Principle Zero Assessment

**Direct Harm Considerations**:
<!-- What potential direct harms were considered? -->

**Enabling Harm Considerations**:
<!-- What misuse potential was considered? -->

**Passive Harm Considerations**:
<!-- What passive harm risks were considered? Include what the change leaves out: if content was removed or not added (for example, a claim that couldn't be verified), say what readers lose, and whether that is mitigated or accepted, and why. -->

#### Ethical Pause Answers

1. **Who could be harmed?**
<!-- Answer -->

2. **How could this be misused?**
<!-- Answer -->

3. **What if this scaled 1000x?**
<!-- Answer -->

4. **News headline test?**
<!-- Answer -->

</details>

---

### Reviewer Verification
*Required: A maintainer completes this section before merge. These boxes record the reviewer's judgement; the ethical-review check confirms only that the sections are present, because the PR's author can edit this description. Merging into `main` requires an approving review; when an administrator merges without one, these boxes are the record of the review.*

> Notes under each item are pre-review evidence prepared by the PR's author (or the AI assistant that helped), not a sign-off; the maintainer ticks each box. A box that is only partly true stays unticked, with a note naming what is missing; a tick records that the statement is fully true at merge time.

- [ ] The Principle Zero and Ethical Pause sections are complete
  - Evidence: <!-- where each section is answered -->
- [ ] Every identified risk has a mitigation or a documented justification, and no critical risk is accepted without a mitigation
  - Evidence: <!-- After this comment, on this line, give the totals: how many risks are mitigated, how many are accepted, and whether any is critical. Below, give each risk named above its own line, in whichever of the two forms fits it, including risks from what the change leaves out. Delete the example lines you don't use, or write "No risks identified." -->
    - **Risk:** <!-- what could go wrong, in one sentence --> **Mitigated:** <!-- what prevents or limits it, with a link to the code, test, or doc -->
    - **Risk:** <!-- what could go wrong, in one sentence --> **Accepted. Justification:** <!-- why it is acceptable without a mitigation -->
- [ ] Educational value preserved
  - Evidence: <!-- what the change still teaches, and where -->
- [ ] Independently reviewed by someone other than the author: a person, or a different AI model from a fresh context (see CONTRIBUTING.md, Independent Review)
  - Evidence: <!-- who or what reviewed it (for an AI model: model and version, fresh context, effort if known); what it checked; what it found and where that was fixed; its limits (for example, same provider as the author) -->

**Reviewer**: @<!-- GitHub username -->
**Review Date**: <!-- YYYY-MM-DD -->
**Notes**:
<!-- Any additional ethical considerations, concerns, or observations -->

---

*In the three checklists below (Reviewer Verification above is ticked only by the maintainer), tick an item only when it was checked, and say how after it ("Verified: …"). For an item that doesn't apply, write "Not applicable: …" after it and leave it unticked.*

## Code Quality Checklist
- [ ] Code follows existing patterns
- [ ] Comments explain the WHY, not the WHAT
- [ ] No unnecessary complexity added

## Testing Checklist
- [ ] Generator runs without errors
- [ ] Generated files are valid
- [ ] Ethical safeguards function correctly

## Documentation Checklist
- [ ] README updated (if needed)
- [ ] CLAUDE.md updated (if needed)
- [ ] Version updated (if applicable)

---
*This project prioritizes education over automation. PRs should help users understand better, not just do more.*
*See [Ethical Review Process](https://github.com/malcolmhoward/project-foundation-template/blob/main/docs/ethical-review/README.md) for guidance on completing the ethical review.*
