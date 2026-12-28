# ADR-0012: How Guides and Principles Reach Generated Projects

**Date**: 2026-12-28

**Status**: Proposed

**Deciders**: Malcolm Howard

## Context

PFT has 30 principles and 25 implementation guides, but a generated project receives only part of them ([#116](https://github.com/malcolmhoward/project-foundation-template/issues/116)). Figures below are from `main` at `b2e87bb`.

- **Presets ignore their principle lists.** `apply_preset_to_args` in `core/config.py` turns on a preset's `features` and never reads its `principles`. Strict lists 12 principles and enterprise lists 30, but their `features` are the same, so they write the same 18 files, identical apart from the timestamp in `FOUNDATION_NOTICE.md`.
- **Most principles have no output.** 14 principles produce a file: readme, contributing, license, code-of-conduct, security, enhanced-security, secrets-detection, changelog, issue-templates, pr-template, ci-workflow, adr, glossary, and maintainers. The generator shows a principle's education only before writing its file, so the other 16 are never shown, even in interactive mode, and never reach a project.
- **The map from principles to files isn't one-to-one.** issue-templates and pr-template share one argument (`include_github_templates`); enhanced-security writes a SECURITY.md that replaces security's; secrets-detection writes `.pre-commit-config.yaml`, while the pre-commit-hooks principle has no file; `.gitignore` is always written and has no principle. `PRESET_FEATURE_ARGS` in `core/config.py` maps features to arguments, but not glossary or maintainers.
- **No guide reaches a project.** The 25 guides in `core/guides/` hold about 7,300 lines of Markdown. Each declares the principles it relates to (`RELATED_PRINCIPLES`), but nothing in the generator reads them, and the scaffold manifest's guide list is always empty.
- **The glossary exists in three places.** The glossary guide defines 87 terms and the generated `GLOSSARY.md` template 34, with 23 in both and different wording for 11 of those; the repository's own `GLOSSARY.md` holds PFT's terms. [#126](https://github.com/malcolmhoward/project-foundation-template/issues/126) proposes terms defined in each module and a glossary built from them.

Forces:
- **Less is more** ([ADR 0001](0001-education-first.md)): a project should get governance in proportion to its needs, and adding complexity should be a conscious choice. Copying all 7,300 lines of guides into every enterprise project would work against this.
- **Templates are starting points, and safeguards are mandatory** (ADR 0001): the main generated documents say they need customizing, and `validate_customization.py` finds the files that still do. Not every generated file carries a marker today: 13 files in `--all` output, `GLOSSARY.md` among them, carry none. ADR 0001 also rules out bulk generation without acknowledgment.
- **Ethical considerations** ([ETHICS.md](../../ETHICS.md)): governance theater and mass generation of professional-looking repositories are among [the risks this project avoids](../../CLAUDE.md#identified-risks-to-avoid). A generated page that points to content the repository doesn't contain looks like governance without being any.
- **Claims in copied text:** a guide shown through PFT is PFT's reference material; a guide copied into a project reads as that project's policy. Some guide claims have been checked and recorded in [docs/sources.md](../sources.md), the compliance guide's among them, but not every guide's, and a later edit to a guide isn't re-checked automatically.
- **Interactive education:** each principle whose file is generated gets a WHY/WHAT/RISK block, a 3-second pause, and a question.
- **Versioning** ([SEMANTIC_VERSIONING.md](../../SEMANTIC_VERSIONING.md)): renamed generated files, changed default output, and a changed programmatic API require a major version; new templates and new optional features are minor.

## Decision

### 1. A preset's principle list decides what it generates

One map in `core/principles/`, from principle to the generator arguments it turns on, replaces `PRESET_FEATURE_ARGS`. issue-templates and pr-template both map to `include_github_templates`; enhanced-security maps to its own argument, and the generator keeps writing one SECURITY.md; glossary and maintainers map to `include_glossary` and `include_maintainers`; readme, contributing, and license, which are always written, are in the map with no argument. `.gitignore` stays a core file outside the map. The remaining principles, pre-commit-hooks among them, are listed as education-only. A test checks that every principle is in exactly one of the two.

A preset's `features` dictionary is computed from its principle list when `core/presets` is imported, with every key present (today's keys, `gitignore` among them, plus `glossary` and `maintainers`), so `get_preset`, the exported preset constants, and dictionaries that hold only `features` keep working. Under this rule, enterprise, which lists glossary and maintainers, also writes `GLOSSARY.md` and `MAINTAINERS.md`. Strict's output is unchanged, because each of its principles already has a file.

### 2. Education-only principles go into one short file

When a preset lists education-only principles, the generator writes `docs/PRINCIPLES.md`, starting with a `TEMPLATE NOTICE:` line. Each principle gets a section with its name, WHY, WHAT, and RISK, and a `[REPLACE: how this project applies it, or why it doesn't]` prompt. The longer education text stays in PFT; a new command, `--show-principle ID`, prints it. Each section is headed with the principle's name and ID, and keeps that heading across PFT versions, so links to it stay valid, and a project can later move a section into a page of its own and leave a link in its place. Today only enterprise lists such principles, so only enterprise writes the file. A run without a preset has no principle list and writes no `docs/PRINCIPLES.md`.

Before writing it, the generator shows the principles together:
- **Interactive:** each principle's WHY, WHAT, and RISK, a 3-second pause, and one question, as for the other principles.
- **Non-interactive:** one line per principle with its WHY, as other principles get today.
- **Quiet:** nothing, as today.

### 3. Guides are recommended to the person generating, and copied one at a time on request

- **Presets name their guides.** Each preset gets a `guides` list, alongside `principles`; `--list-presets` shows it. The lists start empty in this ADR's implementation; which guides each preset recommends is decided in a follow-up issue.
- **Recommendation, not a file.** At the end of a run, and in `SCAFFOLD_MANIFEST.md` when it is written, the generator lists the preset's guides, each with its purpose and the command that prints it, `--show-guide ID`. No file is written for a guide that isn't copied.
- **A copy on request.** `--include-guide ID`, which can be repeated, copies one guide into `docs/guides/<id>.md`, with or without a preset. Before writing it, the generator shows the guide's title and purpose; in interactive mode, it pauses and asks whether it will be adapted, as for principles. The copy starts with a `TEMPLATE NOTICE:` line, and each top-level section gets a `[REPLACE: adapt or delete this section]` prompt, so the validator reports every section left as it is.
- **Copies only of checked guides.** A guide can be copied once its claims have been checked against [Sources and Claims](../../CONTRIBUTING.md#sources-and-claims). The module records the check with the date and a hash of its content, and a test fails when the content changes without a new check. `--include-guide` refuses an unchecked guide and says why; `--show-guide` prints any guide.
- **Records:** the generation log and `FOUNDATION_NOTICE.md` include copied guides, as they include every written file; the scaffold manifest lists them, and its regenerate command keeps each `--include-guide ID` (today it keeps only arguments that are `True`, so a repeated flag needs handling of its own). The manifest's list of principles also includes those written to `docs/PRINCIPLES.md`, in a fixed order.
- **Not with `--all`.** `--all` turns on every file-generating argument, as today; it doesn't copy guides, because a copy is a choice per guide.

### 4. The glossary's source is decided in #126

[#116](https://github.com/malcolmhoward/project-foundation-template/issues/116)'s "one source for the glossary" item moves to [#126](https://github.com/malcolmhoward/project-foundation-template/issues/126), which decides how terms are defined and combined. Until then, the generated `GLOSSARY.md` and the glossary guide stay as they are, so `--include-glossary` output doesn't change here.

### 5. Version

These changes fit a minor release. No generated file is renamed or removed, output without a preset is unchanged, the preset API keeps its shape, and the CLI gains a flag and two commands. SEMANTIC_VERSIONING.md doesn't yet say how to classify a preset that gains files, so the implementing PR adds a row to its table: a preset that gains files is minor, and the CHANGELOG lists, for each preset, the files it now writes. A project that re-runs a preset sees them; in interactive mode the generator asks before overwriting an existing file, and a non-interactive run stops unless `--force-overwrite` is given.

### Out of scope

- Which principles and guides each preset lists: the membership requested in [#116](https://github.com/malcolmhoward/project-foundation-template/issues/116)'s "Added from the v3.7.0 milestone triage" section, the ROADMAP.md and REFS.md templates ([#45](https://github.com/malcolmhoward/project-foundation-template/issues/45), [#54](https://github.com/malcolmhoward/project-foundation-template/issues/54)), and the README link to `GLOSSARY.md` ([#36](https://github.com/malcolmhoward/project-foundation-template/issues/36)). They use this mechanism, but they are separate decisions about content, tracked in a follow-up issue.
- A customize notice in `GLOSSARY.md` and the other generated files that lack one ([#174](https://github.com/malcolmhoward/project-foundation-template/issues/174)).
- Config-file keys for the new flag; like `include_glossary` and `include_maintainers`, it is set on the command line.
- Translations: guides and principle text stay in English ([ADR 0009](0009-internationalization-architecture.md)).

## Consequences

### Positive
- Presets mean what they list, and a preset's files can't drift from its principle list.
- Every principle in a preset reaches the project, in one short file the project can edit.
- Guides reach a project only as a copy someone chose, so no page points to content the repository doesn't hold.
- A copied guide carries a prompt in every section, and its claims were checked before it could be copied.

### Negative
- Enterprise writes three more files: `GLOSSARY.md`, `MAINTAINERS.md`, and `docs/PRINCIPLES.md`.
- A guide can't be copied until its claims are checked, and every edit to it needs a new check.
- The recommended guides are visible to the person generating, not to the project's other readers, unless someone copies them.
- One flag, two commands, a map, and a content-hash test to document and maintain.

### Neutral
- Interactive enterprise runs gain one grouped block, and blocks for glossary and maintainers.
- [#116](https://github.com/malcolmhoward/project-foundation-template/issues/116)'s glossary item moves to [#126](https://github.com/malcolmhoward/project-foundation-template/issues/126).

## Alternatives Considered

Counts below are from `main` at `b2e87bb`, as in Context.

### Alternative 1: Copy every relevant guide by default
- **Pros**: everything a preset recommends is in the project, with no extra flag.
- **Cons**: enterprise would write most of the guides' lines (about 7,300) into every project, against ADR 0001's less is more; unchecked claims would read as the project's policy.

### Alternative 2: A guide index file, with guides printed by PFT
- **Pros**: the project records which guides apply.
- **Cons**: the index lists documents that aren't in the repository and that readers can open only by installing PFT, which looks like governance without being any.

### Alternative 3: Guide content as sections in existing files (for example, code review in CONTRIBUTING.md)
- **Pros**: no new files.
- **Cons**: long guides would bury the files they are added to, and a project couldn't drop a guide without editing a file it keeps.

### Alternative 4: Link to guides published in PFT's repository
- **Pros**: one copy, always current.
- **Cons**: the guides are Python strings, not published pages, so publishing them is a new task; a project's links would change meaning as PFT changes.

### Alternative 5: `--include-guides`, copying every guide a preset lists
- **Pros**: one flag instead of several.
- **Cons**: one file per guide the preset lists, up to every guide (25), at once, which is the bulk generation ADR 0001 rules out.

### Alternative 6: Derive each preset's guides from `RELATED_PRINCIPLES`
- **Pros**: no list to maintain.
- **Cons**: readme and contributing relate to most guides, so even light would recommend most of them.

### Alternative 7: Copy each principle's full education text into `docs/PRINCIPLES.md`
- **Pros**: the project has everything PFT says about the principle.
- **Cons**: about 500 lines of terminal-styled text for enterprise, growing with each principle, which buries the prompts the file exists for.

### Alternative 8: Keep `features` and add a test that it matches the principle list
- **Pros**: smallest code change.
- **Cons**: two lists to keep in step; the test passes for minimal, light, standard, and strict, but fails for enterprise, so it still needs the map this ADR adds.

### Alternative 9: Decide the glossary's source here
- **Pros**: closes [#116](https://github.com/malcolmhoward/project-foundation-template/issues/116)'s glossary item in one place.
- **Cons**: [#126](https://github.com/malcolmhoward/project-foundation-template/issues/126) already proposes per-module terms; choosing a central source here would reverse it, and rendering `GLOSSARY.md` from the guide would change `--include-glossary` output without a preset and add the guide's unsourced wording.

### Alternative 10: Two ADRs, one for presets and one for guides
- **Pros**: each could be accepted on its own.
- **Cons**: both answer [#116](https://github.com/malcolmhoward/project-foundation-template/issues/116)'s one question, how the library reaches projects, and `docs/PRINCIPLES.md` depends on the preset map.

### Alternative 11: An index page, with a page per principle
- **Pros**: each principle's page can grow on its own, with its own history and owner, and the index stays short.
- **Cons**: one file per education-only principle in the preset, plus the index (17 for enterprise), to customize, where most projects are likely to write a sentence or two per principle, and a page whose only content is that a principle isn't used; detail copied into the pages would freeze PFT's text in the project and need the same claim check as guides. Worth revisiting if projects write long sections, or if more presets list education-only principles; the stable section headings in Decision 2 let a project split the file itself.

## Principle Alignment

| Principle | Alignment |
|-----------|-----------|
| ADR | The design is recorded before the PRs that implement it |
| Contributing | Copied guides are starting points a project adapts, section by section |
| Readme | Each generated file says what it is and what to change |

## Implementation

Each step is its own PR, with its own Principle Zero assessment and Ethical Pause ([ETHICS.md](../../ETHICS.md)):

1. This ADR.
2. The principle map in place of `PRESET_FEATURE_ARGS`, computed `features`, `docs/PRINCIPLES.md`, the grouped education in all three modes (skipped in the generator's planning pass), `--show-principle`, a SEMANTIC_VERSIONING.md row, and the CHANGELOG's per-preset file list. Updates the tests that read preset features (`tests/test_foundation_presets.py`) and, in `tests/test_release_integrity.py`, the catalog test, whose pattern new `--list-*` output must not match, and the fixture that generates `--preset enterprise --all`.
3. Preset `guides` lists (empty), `--list-presets` showing them, the end-of-run and manifest recommendations, `--show-guide`, `--include-guide` with its education step and per-section prompts, the content-hash check, and the regenerate command. Includes the check of at least one guide, so the copy path is tested with a real guide.
4. Claim checks for the other guides, one PR per guide or small group.
5. The follow-up issue for preset membership, ROADMAP.md, REFS.md, and the README link.

Steps 2 and 3 also update every statement that says guides and principles don't reach projects: README.md's note on presets and its `--list-*` descriptions, CONTRIBUTING.md's "Adding New Principles" and "Adding New Guides", the `--list-guides` footer, and the `--help` text.

## References

- [#116](https://github.com/malcolmhoward/project-foundation-template/issues/116): the feature this ADR designs
- [#126](https://github.com/malcolmhoward/project-foundation-template/issues/126): terms defined where they are used, and the glossary
- [#127](https://github.com/malcolmhoward/project-foundation-template/issues/127): decision records in issue templates, which touches the same presets and tests
- [#162](https://github.com/malcolmhoward/project-foundation-template/issues/162): ADR template changes; its ADR guide reaches projects only as a copy once checked
- [ADR 0001](0001-education-first.md): education first, less is more
- [ADR 0005](0005-preset-system.md): the preset system this ADR changes
- [ADR 0007](0007-enterprise-feature-parity.md): returning the enterprise edition's guides
- [ADR 0009](0009-internationalization-architecture.md): translations
- [SEMANTIC_VERSIONING.md](../../SEMANTIC_VERSIONING.md): what counts as minor and major
- [CONTRIBUTING.md, Sources and Claims](../../CONTRIBUTING.md#sources-and-claims) and [docs/sources.md](../sources.md): how claims are checked and recorded

## Change History

| Date | Author | Change |
|------|--------|--------|
| 2026-12-28 | Malcolm Howard, with Claude Opus 5.5 | Initial draft |
