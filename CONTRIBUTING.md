# Contributing to Project Foundation Template

Thank you for your interest in contributing! This document explains how to contribute effectively while maintaining our educational-first philosophy.

## Before You Start

### Understand Our Philosophy

This project prioritizes **education over automation**. Before contributing, please read:
- [ETHICS.md](ETHICS.md) - Our ethical framework and Principle Zero
- [docs/adr/0001-education-first.md](docs/adr/0001-education-first.md) - Why we chose this approach

### Key Principles

1. **Principle Zero**: "Do no harm, allow no harm" - All contributions must pass this test
2. **WHAT/WHY/HOW**: Documentation explains what something is, why it matters, then how to use it
3. **Education First**: Help users understand, do not just give them files
4. **No Governance Theater**: Substance over appearance

## Fork-First Workflow

All contributions must go through forks. Direct pushes to the main repository are not accepted.

### Setup

```bash
# 1. Fork the repository on GitHub

# 2. Clone your fork
git clone https://github.com/YOUR-USERNAME/project-foundation-template.git
cd project-foundation-template

# 3. Add upstream remote
git remote add upstream https://github.com/malcolmhoward/project-foundation-template.git

# 4. Verify remotes
git remote -v
# origin    https://github.com/YOUR-USERNAME/project-foundation-template.git (fetch)
# origin    https://github.com/YOUR-USERNAME/project-foundation-template.git (push)
# upstream  https://github.com/malcolmhoward/project-foundation-template.git (fetch)
# upstream  https://github.com/malcolmhoward/project-foundation-template.git (push)

# 5. Install development dependencies
pip install -r requirements-dev.txt
```

### Keeping Your Fork Updated

```bash
# Fetch upstream changes
git fetch upstream

# Merge upstream main into your main
git checkout main
git merge upstream/main

# Push to your fork
git push origin main
```

## Branch Naming Conventions

Use descriptive branch names following this pattern:

```
type/issue-number-short-description
```

### Types

| Type | Description | Example |
|------|-------------|---------|
| `feat` | New feature | `feat/42-add-docker-templates` |
| `fix` | Bug fix | `fix/17-config-parsing-error` |
| `docs` | Documentation only | `docs/23-improve-readme` |
| `chore` | Maintenance tasks | `chore/31-update-dependencies` |
| `refactor` | Code restructuring | `refactor/45-simplify-generator` |
| `test` | Adding tests | `test/28-add-unit-tests` |
| `style` | Formatting, no logic change | `style/12-fix-indentation` |

### Examples

```bash
# Good branch names
feat/15-add-issue-templates
fix/23-unicode-handling
docs/8-expand-ethics-section

# Bad branch names
my-changes
fix
update
```

## Conventional Commits

All commits must follow the [Conventional Commits](https://www.conventionalcommits.org/) specification.

### Format

```
type(scope): description

[optional body]

[optional footer(s)]
```

### Types

| Type | Description |
|------|-------------|
| `feat` | New feature for users |
| `fix` | Bug fix for users |
| `docs` | Documentation changes |
| `style` | Formatting, missing semicolons, etc. |
| `refactor` | Code change that neither fixes a bug nor adds a feature |
| `test` | Adding missing tests |
| `chore` | Maintenance tasks |

### Scopes

| Scope | Description |
|-------|-------------|
| `generator` | Changes to `generate_foundation.py` |
| `core` | Changes to the `core/` package |
| `principles` | Changes to governance principles |
| `guides` | Changes to documentation guides |
| `presets` | Changes to governance presets |
| `templates` | Changes to generated templates |
| `docs` | Documentation files |
| `ethics` | Ethical framework changes |
| `ci` | CI/CD configuration |
| `deps` | Dependency updates |
| `release` | Version, expiration date, and `CHANGELOG.md` entries |
| `contributing` | Changes to `CONTRIBUTING.md` |
| `pr-template` | Changes to the pull request template |
| `safeguards` | Changes to the ethical safeguards in code |

### Examples

```bash
# Good commits
feat(generator): add support for custom license headers
fix(templates): correct markdown formatting in README template
docs(ethics): clarify Principle Zero application
chore(ci): update the setup-python action version

# With body
feat(principles): add deprecation policy principle

Adds principle #21 for managing breaking changes and sunset features.
Includes educational content explaining WHAT/WHY/HOW of deprecation.

Closes #42

# Bad commits
fixed stuff
update
WIP
```

### Breaking Changes

For breaking changes, add `!` after the type/scope:

```bash
feat(generator)!: change default output directory structure

BREAKING CHANGE: Output files are now organized by category
instead of flat structure. Update any scripts that depend on
specific file paths.
```

## Educational Review Criteria

Pull requests are reviewed not just for code quality, but for educational value.

### Every PR Must Answer

1. **WHAT**: What does this change do?
2. **WHY**: Why is this change needed? What problem does it solve?
3. **HOW**: How does the implementation work?

### Review Checklist

Reviewers evaluate PRs against these criteria:

#### Ethical Alignment
- [ ] Passes Principle Zero ("Do no harm, allow no harm")
- [ ] Does not enable governance theater
- [ ] Considers potential for misuse
- [ ] Maintains educational focus

#### Educational Value
- [ ] Documentation explains WHAT/WHY/HOW
- [ ] Comments explain reasoning, not just mechanics
- [ ] Examples help users understand
- [ ] Complexity is justified by value

#### Code Quality
- [ ] Follows existing patterns
- [ ] No unnecessary complexity
- [ ] Appropriate error handling
- [ ] Clear variable/function names

#### Testing
- [ ] Generator still runs correctly
- [ ] Generated files are valid
- [ ] Edge cases considered
- [ ] Tests pass (`pytest`)

### Independent Review

**WHAT**: Every change is reviewed by someone other than its author before it merges. If an AI assistant helped write the change, "someone other than the author" means a person, or a different AI model working from a fresh context. The same assistant re-reading its own work, in the same conversation or a new one, does not count.

**WHY**: An author, human or AI, shares the assumptions that produced the change, so it tends to miss the same things twice. A reviewer who starts fresh with a different model, ideally from a different provider and not built on the same base model, sees different gaps. This is the [Mutual Fallibility](ETHICS.md#mutual-fallibility) design implication applied to review: redundant safeguards that assume both parties will make mistakes. A second opinion costs far less than a missed defect, so ask for it routinely, not only for large changes.

**HOW**:
- Match the review to the change:
  - code: a correctness review
  - code that handles credentials, personal data or untrusted input: also an adversarial security and privacy pass
  - documentation: a fact-check of claims, links, numbers and examples
  - a change to a command-line option, a config key, or a default: run each state in the PR's state table (see [step 6](#6-create-pull-request)), rather than reading only the diff
- Give the reviewer the change and the context it needs, not the author's conclusions about it.
- If the change was reviewed before you opened the PR (for example by a different AI model), say so in the PR description, for example "Independent review: a different AI model; findings addressed in the second commit". Otherwise the maintainer's review is the independent review.
- AI review supplements maintainer review; it does not replace it. A maintainer still approves and merges.
- The habit is useful beyond pull requests too: ask a different reviewer to challenge a plan, a design or an analysis before you act on it.

### Sources and Claims

**WHAT**: Every claim about the outside world cites a source a reader can check. That covers laws and regulations, standards, studies and statistics, claimed costs and effects ("reduces bugs", "improves retention"), and what a third party's service, tool or terms do.

**WHY**: PFT teaches governance, so an unsourced claim teaches readers to repeat it, and a wrong one can mislead them. AI assistants, which help write PFT, are known to produce plausible but unsupported content, including fabricated references ([Huang et al., ACM Transactions on Information Systems](https://doi.org/10.1145/3703155); [Walters & Wilder, Scientific Reports, 2023](https://doi.org/10.1038/s41598-023-41032-5)).

**HOW**:
- Separate claims about the world from the project's own advice. "Never commit secrets" is advice and needs no source; "committed secrets cause most breaches" is a claim and does.
- Link the primary source: the regulation itself (for EU law, EUR-Lex), the standard's publisher, the RFC, the study, the provider's own documentation, not a summary of it. Name the article, section or edition.
- Never cite from memory, including an AI assistant's: open the source and check that it says what the text claims.
- If you can't find a source, say less: describe what the practice does rather than what it achieves, or hedge ("can", "may").
- Label numbers that are your own choices (thresholds, response times, coverage targets) as examples or defaults.
- Words that usually signal a claim needing a source: "research shows", "studies", "proven", "leading cause", "industry standard", "most", "required", "legally", and any percentage or multiplier. In the project's own advice, "always" and "never" are fine.
- Record each external source in [docs/sources.md](docs/sources.md), with what it supports and when you checked it.
- `tests/test_sources_and_claims.py` fails on common unsourced phrases such as "research shows". If a sentence with one of them is sourced, add an entry to the test's `ALLOWED` dictionary: the key is a (path relative to the repository, lower-case phrase as matched) tuple, and the value is the source. The test scans only the Python modules under `core/`.

### What We Look For

**Good PR description** (abbreviated to show the tone; a real description follows the [PR template](.github/PULL_REQUEST_TEMPLATE.md), including its Reviewer Guide, Known Issues, and Ethical Review sections):
```markdown
## Summary
Adds Docker template generation for projects that need containerization.

## Why This Matters
Many projects need Docker support but do not know where to start.
This provides an educational foundation that explains:
- What Docker does and why it is useful
- Basic Dockerfile structure
- When to use vs. not use containers

## Changes
- Added Dockerfile and docker-compose templates, with educational comments, to the `container-support` principle
- Updated CLAUDE.md with Docker guidance

## Educational Approach
Templates include extensive comments explaining each directive.
Users learn Docker concepts while getting a working starting point.
```

**Not-so-good PR description:**
```markdown
Added docker stuff
```

## Pull Request Process

### 1. Create Your Branch

```bash
git checkout main
git pull upstream main
git checkout -b feat/42-your-feature
```

### 2. Make Your Changes

- Write code following our patterns
- Add educational documentation
- Test thoroughly

### 3. Run Tests

```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run specific test file
pytest tests/test_foundation_generator.py
```

### 4. Commit Your Changes

Stage the files you changed by name rather than with `git add .`, and check what is staged before you commit. `git add .` also stages files you didn't mean to include, such as local notes, generated output, or accidental deletions, which are easy to miss.

```bash
git add core/generator.py tests/test_foundation_generator.py
git status          # only the files you meant to change are staged
git commit -m "feat(scope): clear description"
```

### 5. Push to Your Fork

```bash
git push origin feat/42-your-feature
```

### 6. Create Pull Request

- Go to your fork on GitHub
- Click "Compare & pull request"
- Keep the title short enough that, with the " (#N)" GitHub adds, it fits in 72 characters (65 or fewer while PR numbers have three digits): it becomes the subject of the squash commit (see [Squash Commit Message](#squash-commit-message)), and changing that after the merge means rewriting `main`
- Fill out the PR template completely
- Fill in the Reviewer Guide: it tells a reviewer how big the change is, what to read first, and which points need their judgment, so the review starts from a map rather than the diff
- If the PR adds or changes a command-line option, a config key, or a default, add a state table under the Reviewer Guide's "Verify locally". Give it one row for each possible state: the option omitted, each explicit value, the value set in the config file, and combinations that change the output, such as `--quiet` or a run that stops on a check. Each row says what the user sees before the run (`--help`, listings), during it (console output), and after it (generated files and logs). For example, for `--preset`:

  | State | Before the run | During the run | After the run |
  |---|---|---|---|
  | `--preset` omitted | `--help`: "standard is recommended" | "No preset applied", then the recommended preset | the core files plus the flags given |
  | `--preset standard` | the same | "Applied preset: standard" | the standard preset's files |
  | `--preset standard --quiet` | the same | nothing about presets | the standard preset's files |

  Name the end-to-end test for each row, or say why it needs none. The row with the option omitted matters most: it is the most common state and tends to get the least feedback, and reading a diff checks wording, not states. When you claim the tool already says or does something, name the state and the command that showed it
- List every problem you found and didn't fix under Known Issues, each with a status. A **deferred** problem links the issue that will fix it and says why it is out of scope: `- Problem → #N: **deferred**; why`. An **accepted** problem says why it stays as it is: `- Problem → no issue: **accepted**; why`. Leaving something out is then a recorded decision rather than a silent one, and a deferred problem always has an issue, so it can't be forgotten
- Before you list a problem there, check whether this PR should fix it instead. Fix it in this PR when all four of these are true:
  1. **Same problem:** it shares the linked issue's cause or harm, so fixing it completes the issue rather than adding to it
  2. **Small and local:** it touches the same files, fits in the same review, and gets its own test
  3. **No new decision:** it needs no choice the issue didn't settle, such as a breaking change, a new design, or a policy question
  4. **Known wrong if shipped:** merging without it would leave something known to be wrong, especially a state in which the user sees nothing about the change

  Otherwise defer it, or accept it if the current state is the intended end state. That the linked issue didn't ask for the fix is not a reason on its own: grow the PR's scope and add the item to the issue's proposed fix, so the issue, the PR, and the squash message agree
- Link related issues
- If the change was independently reviewed before you opened the PR, say who or what reviewed it (see [Independent Review](#independent-review))

### 7. Address Review Feedback

- Respond to all comments
- Make requested changes
- Push additional commits (do not force-push during review)

### 8. Merge

A maintainer squash-merges the PR, so `main` gets one commit per PR, and that commit's message is the lasting record of the change. The PR's description stays on GitHub; the message is what `git log` shows.

#### Squash Commit Message

- **Subject:** the PR title, plus the " (#N)" that GitHub adds, 72 characters or fewer in total. GitHub fills the merge box's title field from the PR title, so a long title becomes a long subject, and fixing it after the merge would mean rewriting `main`.
- **Body:** a few prose paragraphs on what changed and why, not the PR's checklists. Write each paragraph as one unwrapped line, with a blank line between paragraphs: the merge box wraps text itself, so line breaks typed in advance show up in the middle of sentences.
- **Known limitations:** state each item from the PR's Known Issues section with its status: a deferred item with its tracking issue, in the issue's own terms, and an accepted item with its reason, so the commit, the PR, and the issue tell the same story.
- **Issue line:** `Closes #N` for an issue the PR completes and `Refs #N` for one it contributes to. Write each number out (`#1, #2, #3`, not `#1-#3`), because GitHub links each number on its own.
- **Trailer, last:** a `Co-authored-by:` line for each person or AI model that co-wrote the change.

[`25b6114`](https://github.com/malcolmhoward/project-foundation-template/commit/25b6114b013029eee542c20b5983a11961433cb5) (#136) is an example.

### 9. After the Merge

These checks are mostly the maintainer's; contributors do step 4. Before the next change starts, check that the merge did what the PR said:

1. **`main`:** the squash commit makes exactly the PR's change (`git diff --stat <squash>^ <squash>` matches the PR, and `git diff --stat --diff-filter=D <squash>^ <squash>` lists no deletion the PR didn't intend), its message is the one agreed on in the PR, and CI on `main` passes.
2. **Issues:** every issue named with `Closes` is closed; in a tracking issue, the item the PR completes is marked "→ #N (merged)"; a search of open issues finds anything else the PR resolves; and issues left open on purpose (`Refs`) are named.
3. **PR description:** links that point at commits on the PR's branch are repinned to the squash commit, which survives after the branch is deleted, where the linked lines are unchanged in it. Edit the current description, so the maintainer's ticks are kept.
4. **Branches:** delete your branch. Rebase any branch that was based on it with `git rebase --onto main <old tip of the merged branch>`, and check that its files are unchanged (see [Safe PR Chain Rebase](scripts/bulk-operations/safe-pr-chain-rebase.md)).
5. **Record:** the release's tracking issue says what merged and what remains.

An AI assistant doing these steps shows each public edit, to issues or PR descriptions, to the maintainer before posting it.

After the last PR of a release, the release PR changes the version, moves the advisory expiration date, and dates the CHANGELOG entry, once the [documentation check](#before-a-release) is done. After it merges: confirm the default branch is `main`, tag the release, close the tracking issue, and update the pins in any repository that includes this one as a submodule.

### Before a Release

**WHAT**: Before a version is tagged, the main documents are read against the code and for clarity, and every finding is fixed or tracked.

**WHY**: Each PR updates the documents it touches, but drift that no single PR causes still builds up between releases: a heading renamed in one PR, a default changed in another, a plan that has since been done or dropped. A test can check that a link resolves or a version number matches, but it can't tell whether a sentence is still true or clear.

**HOW**:
- At least two independent reviewers each read README.md, CONTRIBUTING.md, GLOSSARY.md, ROADMAP.md, and CLAUDE.md against the code. A reviewer is a person, or an AI model working from a fresh context, as [Independent Review](#independent-review) defines it; two AI reviewers count as two only if they are different models. They work separately, so one report doesn't shape another.
- Each reviewer reports, with file and line, statements that don't match the code and passages that could be clearer or shorter. Reviewers report only; they don't edit.
- Each finding is fixed before the tag or tracked in an issue that names it.
- The maintainer posts each report as a comment on the release's tracking issue (an AI assistant shows its report to the maintainer first), and the release PR links those comments, so a reader of the release PR can see that the check ran.
- The release PR changes `SCRIPT_VERSION` and `EXPIRATION_DATE` in `core/utils.py`, dates the CHANGELOG entry, and updates the version in README.md (the footer and the top row of Version History), CLAUDE.md (Version Information), and SECURITY.md (Supported Versions), all in one PR.
- `tests/test_docs_consistency.py` covers the mechanical part on every PR. It checks that links between the repository's own Markdown files resolve, that the issue and PR templates link with full addresses, and that the version in the places above matches `core/utils.py`. Where a document other than CHANGELOG.md quotes `SCRIPT_VERSION = "..."` or `date(Y, M, D)` for the current version, or without naming a version, it also checks that value. It doesn't check links to other sites, or dates written in other forms; the reviewers' read covers those.
- A prose linter may be added to these checks, but only after its documentation has been read and its license checked.

## Types of Contributions

### Documentation

- Fix typos and clarify language
- Add examples
- Improve educational content
- Expand WHAT/WHY/HOW explanations

### Bug Fixes

- Fix generator errors
- Correct template formatting
- Handle edge cases

### New Features

- Propose via issue first
- Include educational justification
- Assess priority based on impact, effort, and risk

### Tests

- Add test cases
- Improve coverage
- Test edge cases

## Adding New Principles

Want to add a new governance principle? Follow this process:

### 1. Propose the Principle

Open an issue with:
- **WHAT**: What is this principle?
- **WHY**: Why does it matter? What problem does it solve?
- **HOW**: How would users implement it?
- **Risks**: How could it be misused?

### 2. Create the Principle Module

Each principle is one module in `core/principles/`. Create `core/principles/new_principle.py`:

```python
# core/principles/new_principle.py
# New Principle (vX.Y.Z)

"""
New Principle.

One or two sentences on what this principle is and why it matters.

Introduced in vX.Y.Z.
"""

PRINCIPLE_ID = "new-principle"

PRINCIPLE = {
    "name": "New Principle Name",
    "why": "Why this principle matters and what problem it solves",
    "what": "What a project following it has or does",
    "risk": "What goes wrong without it",
}

EDUCATION = """
📚 LEARNING: One sentence a user should remember.

A short explanation of WHY and HOW. Cite a source for any statistic,
or leave the statistic out (see Sources and Claims, above).
"""
```

### 3. Register the Principle

In `core/principles/__init__.py`:

- import `PRINCIPLE` and `EDUCATION` from the new module;
- add them to `ALL_PRINCIPLES` and `ALL_EDUCATION` under the principle's ID;
- add the ID to the category list it belongs to (for example `QUALITY_PRINCIPLES`); a new
  category also needs a branch in `get_principles_by_category()`;
- add the ID and the version that introduces it to `PRINCIPLE_VERSIONS`.

### 4. Say How It Reaches Projects

Every principle must be in exactly one of two places in `core/principles/__init__.py` ([ADR 0012](docs/adr/0012-guide-and-principle-delivery.md)); a test fails if it is in neither or in both:

- **`EDUCATION_ONLY_PRINCIPLES`**, if it produces no file (education-only). A preset that lists it gives it a section in the generated `docs/PRINCIPLES.md`: its WHY, WHAT and RISK, and a prompt for the project to answer. `--show-principle <id>` prints its full education text. The section's heading is the principle's name and ID, and projects link to it, so don't rename a principle once it is released; add the heading to `PINNED_HEADINGS` in `tests/test_principle_delivery.py`.
- **`PRINCIPLE_ARGS`**, if it generates a file: map its ID to the generator arguments that write the file. That also needs a template in `core/templates/`, a step in `core/generator.py` and an `--include-*` option.

**WHY**: presets used to carry a hand-written list of files next to their principle list, and the two drifted apart, so a preset could list a principle that never reached the project. Now the principle list is the only list.

### 5. Add to Presets

Add the ID to the `principles` list of each preset in `core/presets/` that should include it. Don't add a `features` dictionary: it is computed from the principle list.

Adding a principle to a preset changes what the preset writes: a new file, or a new section in `docs/PRINCIPLES.md` (and the file itself, for a preset that had none). List the change for each preset in the CHANGELOG, as [SEMANTIC_VERSIONING.md](SEMANTIC_VERSIONING.md) asks.

Guides are not connected to generated output yet; that is a later step of ADR 0012 ([#116](https://github.com/malcolmhoward/project-foundation-template/issues/116)).

### 6. Add Tests

Add tests to `tests/test_foundation_principles.py`, for example that the principle is registered, belongs to a category, and has WHAT, WHY and RISK text. Existing tests check the total number of principles and each preset's list, so update those counts too.

### 7. Update Documentation

- Add the principle to the README's principles tables and counts
- Add an entry to CHANGELOG.md
- Update CLAUDE.md if the principle count changes

## Adding New Guides

Want to add a new documentation guide? Follow this process:

### 1. Propose the Guide

Open an issue with:
- **WHAT**: What is this guide about?
- **WHY**: Why would users need this guide?
- **HOW**: What will the guide teach?

### 2. Create the Guide Module

Each guide is one module in `core/guides/`. Create `core/guides/new_guide.py`:

```python
# core/guides/new_guide.py
# New Guide (vX.Y.Z)

"""
New Guide.

One or two sentences on what this guide teaches.

Introduced in vX.Y.Z.
"""

GUIDE_ID = "new-guide"

GUIDE = {
    "title": "New Guide Title",
    "purpose": "What a reader can do after reading it",
    "audience": "Who it is for",
    "complexity": "beginner",  # beginner, intermediate or advanced
}

RELATED_PRINCIPLES = ["contributing"]  # principle IDs from core/principles/

CONTENT = """
# New Guide Title

The guide itself, in Markdown, following WHAT / WHY / HOW.
"""
```

### 3. Register the Guide

In `core/guides/__init__.py`:

- import `GUIDE` and `CONTENT` from the new module;
- add them to `ALL_GUIDES` and `ALL_GUIDE_CONTENT` under the guide's ID;
- add the ID to its category list (for example `ONBOARDING_GUIDES`);
- add it to `GUIDE_COMPLEXITY` and, with the version that introduces it, to `GUIDE_VERSIONS`.

Guides appear in `--list-guides` and the Python API; they are not yet written into generated projects ([#116](https://github.com/malcolmhoward/project-foundation-template/issues/116)).

### 4. Add Tests

Add tests to `tests/test_foundation_guides.py`. A test there checks that every `RELATED_PRINCIPLES` entry is a real principle ID.

## Improving Translations

PFT includes translations for 10 locales in `core/internationalization/`. A wrong translation can mislead the people it is meant to help, so each locale records how far its translations can be trusted in its `translation_status`:

| Status | Meaning |
|--------|---------|
| `source` | The original text, from which the translations are made (English) |
| `unreviewed` | Not yet reviewed by a fluent speaker; may contain errors |
| `ai-reviewed` | Checked by an AI model, not a fluent speaker; may still contain errors |
| `reviewed` | Reviewed by a fluent speaker |

`ai-reviewed` and `reviewed` record who checked the locale and when, in `reviewed_by` and `reviewed_on`. Each locale also records where its translations came from in `translation_origin`: `source` (the original text), `ai-generated` (drafted with an AI model) or `human` (translated by a person). The nine non-English locales are `ai-generated`: they were drafted with an AI model when they were added in #85, whose commit is co-authored by Claude Opus 4.5.

The status and origin are shown wherever the translations are used: in `get_locale_metadata()`, in the supported-locales table and in every generated translation template (in its `_metadata`, or in `_translation_status` when the metadata is left out).

No locale has been reviewed yet: apart from English, every locale is `unreviewed`. Reviewing one is a good way to contribute if you are fluent in one of these languages.

### Reporting a Translation Problem

Open an issue titled "Translation: <language>" with the locale code, the key (for example `governance.code_of_conduct`), the current text, your suggested text, and why. You do not need to write code.

### Correcting a Translation

1. Edit the locale's file in `core/internationalization/` (for example `spanish.py`).
2. Keep every key: only the translated values change.
3. Open a PR that explains each change; a correction does not change the locale's status.

### Reviewing a Locale

A locale becomes `reviewed` only when a fluent speaker has checked **all** of its translations. A review by an AI model or a machine-translation tool can make a locale `ai-reviewed`, not `reviewed`: it can catch mistakes, but it cannot vouch for the result. For an AI review, use a model from a different provider that is not built on the same base model as the one that drafted the translations (for the nine current locales, not an Anthropic model; see the origin above): models from the same provider or with the same base architecture tend to make the same errors and to rate each other's output too highly ([Kim et al., ICML 2025](https://proceedings.mlr.press/v267/kim25e.html); see also [Panickssery et al., 2024](https://arxiv.org/abs/2404.13076)). Name the model and version in `reviewed_by`, so readers can judge how independent the check was.

1. Check every value in the locale's `translations`, and correct any that are wrong.
2. Set `"translation_status": "reviewed"` (or `"ai-reviewed"`) and add `"reviewed_by"` (your GitHub username, or the AI model and version) and `"reviewed_on": "YYYY-MM-DD"`.
3. Open a PR saying how you reviewed it (for example, how you know the language and how you checked each string). A maintainer who does not speak the language checks that the review is described, not the translations themselves.

If a reviewed locale later gets new keys, set it back to `unreviewed` until they are reviewed too. If you translate a locale yourself rather than correcting it, also set `"translation_origin": "human"`.

## Priority Assessment

Significant changes should include priority evaluation:

| Dimension | Your Assessment |
|-----------|-----------------|
| **Impact** | How much does this improve the template? |
| **Effort** | How realistic is implementation? What resources are needed? |
| **Risk** | What could go wrong? |
| **Alignment** | Does it support the educational mission? |
| **Priority** | High / Medium / Low |

## Code of Conduct

Our [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) sets behavioral expectations, and [ETHICS.md](ETHICS.md) explains the principles behind them. In summary:

- Be respectful and constructive
- Focus on education over ego
- Assume good faith
- Help others learn

## Getting Help

- **Questions**: Open an issue
- **Bugs**: Use the bug report template
- **Features**: Use the feature request template
- **Security**: Report privately as [SECURITY.md](SECURITY.md) describes, not in a public issue

## Recognition

Contributors are recognized in:
- Release notes
- README acknowledgments
- Git history

We value all contributions, from typo fixes to major features.

## Attribution Policy

When features are inspired by community feedback, project usage, or external suggestions, we follow this attribution approach:

### Default: Anonymous Attribution

By default, inspiration is acknowledged anonymously:

```markdown
Inspired by community feedback
```

This protects privacy and does not create implied obligations between projects.

### Opt-In Named Attribution

If you would like to be named for inspiring a feature:

1. Request named attribution when suggesting the feature, or
2. Request retroactive attribution via issue or PR

Named attribution appears in:
- Relevant commit messages
- ACKNOWLEDGMENTS.md (if the project maintains one)
- Release notes for the version introducing the feature

Example:
```markdown
Inspired by feedback from @username on Project XYZ
```

### Guidelines

- **No implied partnership**: Attribution does not create official relationships between projects
- **Retroactive attribution**: Can be added after initial release
- **Maintainer discretion**: Final attribution wording at maintainer discretion
- **Opt-out**: Previously named attributions can be anonymized upon request

### Why This Matters

This policy ensures:
- Contributors receive credit when desired
- Privacy is protected by default
- Projects remain independent
- The collaborative spirit of open source is maintained

---

## Related Documents

- [ETHICS.md](ETHICS.md) - Ethical framework
- [ROADMAP.md](ROADMAP.md) - Feature roadmap
- [SEMANTIC_VERSIONING.md](SEMANTIC_VERSIONING.md) - Versioning policy
- [CLAUDE.md](CLAUDE.md) - LLM integration guide

---

*Contributing is about more than code. It is about helping others learn. Thank you for being part of that mission.*
