# Project Foundation Template (PFT)

**Educational templates for thoughtful software governance**

> **Governance**: The policies, processes, and documentation that guide project development, maintenance, and contributions. This includes contribution guidelines, security policies, codes of conduct, and architectural decision records. See [GLOSSARY.md](GLOSSARY.md) for more terms.

---

## What is This?

PFT helps you create well-organized projects with the right governance for your needs. Whether you're starting a personal project, launching open source software, or establishing enterprise-grade governance, this tool generates the foundational files you need while teaching you *why* each piece matters.

**Core Philosophy**: Education First — understand WHY before HOW.

### Audience

| You Are... | This Helps You... |
|------------|-------------------|
| **New Developer** | Learn project governance best practices |
| **Open Source Maintainer** | Set up professional project structure quickly |
| **Team Lead** | Establish consistent governance across projects |
| **Organization** | Scale governance standards while maintaining flexibility |
| **AI/LLM User** | Generate well-structured project foundations programmatically |

### Key Concepts

#### Education First

In interactive mode (without `--quiet`), before a run writes a principle's files, it explains:
- **WHY**: Why does it matter?
- **WHAT**: What does it do?
- **RISK**: What happens without it?

A preset's principles that produce no file are explained together, before the run writes `docs/PRINCIPLES.md`. HOW to apply a principle is the job of the implementation guides, which are reference content for now (see the note under Governance Presets).

#### Principle Zero: "Do No Harm, Allow No Harm"

This project is built on an ethical foundation. We don't just generate files — we help you understand governance so you can implement it meaningfully. Governance templates can be misused:

- To create false impressions of security
- To exploit trust through professional-looking facades
- To claim compliance without implementation

Governance templates carry responsibility, so PFT:

- **Teaches before it generates**: interactive mode explains WHY each principle it writes files for matters, WHAT it does, and the RISK of not having it
- **Requires acknowledgment**: you confirm that templates are starting points, not finished products
- **Marks templates as templates**: the generated README, CONTRIBUTING, LICENSE, Code of Conduct, security policy, MAINTAINERS, and `docs/PRINCIPLES.md` files carry a notice to customize them before use, and `FOUNDATION_NOTICE.md` repeats it for the run and records the generation date and PFT version
- **Logs usage locally**: each generation run appends one JSON line (time, version, project name, success, file count, duration, terms accepted, and whether the run was past the advisory date) to a dated file under `~/.project_foundation_logs/` on your machine. A run that fails while writing files is logged with `success` false; a run that crashes before writing, or is interrupted, is not logged. Runs that stop before generation (declined advisory or agreement, cancelled overwrite, missing arguments) and the `--list-*` and `--show-principle` commands write none. Nothing is sent anywhere
- **Expires gracefully**: an advisory date prompts you to check for updates instead of running outdated governance (it warns; in interactive mode you continue by acknowledging it)
- **Reviews its own changes**: every change to PFT requires a documented ethical review (see `ETHICS.md`)

Ethical review requirements scale based on a project's relationship to PFT:
- **Tier 1** (Core components): Full ethical review required
- **Tier 2** (Generated instances): Simplified review recommended
- **Tier 3** (Ecosystem coordinators): Inherit principles, lighter process

See [ETHICS.md](ETHICS.md) for the complete ethical framework and review templates.

#### Templates vs. Implementation

Templates are starting points, not finished products. Every generated file requires:
- Review and customization
- Understanding of its purpose
- Ongoing maintenance

### This Is Not

- A compliance shortcut (templates require understanding and customization)
- Instant security certification (security requires ongoing effort)
- A substitute for professional judgment (consult experts for legal/security matters)
- Copy-paste governance theater (files without understanding provide false confidence)

---

## Quick Start

PFT is tested only on Python 3.11 (the version CI runs, on Linux and macOS) and uses only the standard library. Clone the repository and run the commands from its root. `--output-dir` sets where files are written; it defaults to the current directory, which here is PFT itself, so always give it. A run whose output directory is PFT's own folder stops with exit code 2 before writing anything:

```bash
git clone https://github.com/malcolmhoward/project-foundation-template.git
cd project-foundation-template
```

> **Note**: The Quick Start, Governance Presets and principles sections describe what the generator writes into **your project**. For this repository's own documentation (ETHICS.md, ROADMAP.md, etc.), see [Documentation](#documentation).

### For New Users (Interactive Learning Mode)

```bash
python generate_foundation.py --project-name "MyProject" --author-name "Your Name" --output-dir ../MyProject
```

For each principle, before writing its files, interactive mode explains why the principle matters, what it does, and the risk without it, then asks whether you will customize the template.

### For Experienced Users (Preset Selection)

```bash
# Choose your governance level
python generate_foundation.py --preset minimal --project-name "MyProject" --author-name "Your Name" --output-dir ../MyProject
python generate_foundation.py --preset standard --project-name "MyProject" --author-name "Your Name" --output-dir ../MyProject  # Recommended
python generate_foundation.py --preset enterprise --project-name "MyProject" --author-name "Your Name" --output-dir ../MyProject
```

### For CI/CD Pipelines

```bash
python generate_foundation.py --non-interactive --accept-terms --preset standard \
  --project-name "MyProject" --author-name "Your Name" --output-dir ../MyProject
```

### Usage Scenarios

**Existing project**: target its directory; existing files that the run would write are not overwritten without confirmation, and files it does not generate are left alone. Non-interactive runs (`--non-interactive`) stop instead of asking: add `--force-overwrite` to replace the files listed. `--accept-terms` and `--force-overwrite` must be given on the command line; a config file cannot set them.

**Config file**: settings can come from a JSON object in the file named with `--config`. Without `--config`, the generator uses the first of `.foundationrc`, `.foundationrc.json`, and `foundationrc.json` that it finds in the current directory; with none of them, it uses the command line alone. Only that first file is read: when it is broken, the run stops, and the later file names are not tried. Options on the command line override the file. The run stops with exit code 2, before any file is written, in three cases. The `--config` file does not exist. The config file cannot be read, is not valid JSON, or is not a JSON object. The `"preset"` in the config file is not valid. In each case, the error names the file and the problem. `--help` shows the file format.

```bash
python /path/to/project-foundation-template/generate_foundation.py   --project-name "ExistingProject" --author-name "Your Name"   --output-dir /path/to/existing-project --preset standard
```

**Git submodule**: lock your project to a specific PFT version and update templates by updating the submodule.

```bash
cd your-project
git submodule add https://github.com/malcolmhoward/project-foundation-template.git tools/pft
python tools/pft/generate_foundation.py --project-name "YourProject" --author-name "Your Name"   --output-dir . --preset standard
```

**Monorepo**: generate governance for several packages from one checkout.

```bash
for project in frontend backend shared; do
  python /path/to/pft/generate_foundation.py --non-interactive --accept-terms --preset light     --project-name "$project" --author-name "Team" --output-dir "./packages/$project"
done
```

### Discover Available Options

```bash
python generate_foundation.py --list-presets      # Show all governance presets
python generate_foundation.py --list-principles   # Show all 30 principles, with their IDs
python generate_foundation.py --show-principle roadmap  # Show one principle's full explanation
python generate_foundation.py --list-guides       # Show all 25 implementation guides (reference content)
```

---

## Governance Presets

Choose the level of governance that matches your project's needs:

| Preset | Principles | Best For |
|--------|------------|----------|
| **minimal** | 3 | Personal projects, prototypes, learning exercises |
| **light** | 6 | Small open source projects, basic governance needs |
| **standard** | 9 | Active open source projects, professional teams (Recommended) |
| **strict** | 12 | Security-sensitive projects, compliance requirements |
| **enterprise** | 30 | Large organizations, regulated industries, maximum governance |

> **Not legal advice, and not compliance**: presets suggested for compliance needs or regulated industries give you starting points. Following them does not make a project compliant with GDPR, HIPAA, SOC 2, PCI-DSS or any other regulation; confirm that with qualified legal and compliance professionals.

### What Each Preset Includes

```
minimal (3)     → README + CONTRIBUTING + LICENSE
    ↓ adds
light (6)       → Code of Conduct + Security Policy + Changelog
    ↓ adds
standard (9)    → Issue Templates + PR Template + CI Workflow
    ↓ adds
strict (12)     → Enhanced Security + Secrets Detection + ADR
    ↓ adds
enterprise (30) → Glossary + Maintainers + docs/PRINCIPLES.md (a section for each of the 16 principles that produce no file)
```

> **Note**: A preset's count is the number of principles it lists, and that list decides what the preset generates ([ADR 0012](docs/adr/0012-guide-and-principle-delivery.md)).
> - **WHAT**: 14 principles produce a file, and a preset that lists one writes it. One file is shared: `security` and `enhanced-security` both write `SECURITY.md`, and when both are on (strict, enterprise, and `--all`), the enhanced policy replaces the basic one. The other 16 produce no file; a preset that lists any of them (today only enterprise) writes `docs/PRINCIPLES.md`, with one short section for each: its WHY, WHAT and RISK, and a prompt asking how your project applies it, or why it doesn't.
> - **WHY**: a principle that a preset lists should reach the project, and a short file with a prompt for each is something a project can answer. The longer explanation stays in PFT, so the prompts aren't buried.
> - **HOW**: `--show-principle <id>` prints a principle's full explanation, and `validate_customization.py` reports `docs/PRINCIPLES.md` until every prompt is answered. A run without a preset has no principle list, so it writes no `docs/PRINCIPLES.md`, even with `--all`.
>
> The 25 implementation guides are still reference content, available through `--list-guides` and the Python API but not yet written into generated projects; that is a later step of the same ADR ([#116](https://github.com/malcolmhoward/project-foundation-template/issues/116)).

### Without a Preset, or With Extra Files

No preset is applied unless you pass `--preset`. Without one, you get the core files (README, LICENSE, CONTRIBUTING, `.gitignore`, and FOUNDATION_NOTICE) plus whatever you ask for with `--include-*` flags or `--all`, so you can build your own selection. The run says so before writing anything, and names `--preset standard` as the recommended starting point. `--preset none` (or `"preset": "none"` in the config file) says that by name: it applies no preset. On the command line, it also overrides a `preset` set in the config file, which leaving out `--preset` does not:

```bash
# Core files plus a CI workflow and ADR templates, nothing else
python generate_foundation.py --include-ci --include-adr --project-name "MyProject" --author-name "Your Name" --output-dir ../MyProject
python generate_foundation.py --preset none --include-ci --include-adr --project-name "MyProject" --author-name "Your Name" --output-dir ../MyProject  # Same files; also cancels a preset set in the config file
```

If you're not sure which files your project needs, start from `standard`. `--list-presets` lists every `--include-*` flag with the files it adds.

A preset is a starting point, and `--include-*` flags add to it. A preset never turns off a file you requested:

```bash
# The standard files plus ADR templates, which standard leaves out
python generate_foundation.py --preset standard --include-adr --project-name "MyProject" --author-name "Your Name" --output-dir ../MyProject
```

---

## The 30 Governance Principles

Every principle includes **WHAT** (definition), **WHY** (importance), and **RISK** (what happens without it).

### Core (Always Included)
| Principle | Purpose |
|-----------|---------|
| `readme` | Project overview and getting started |
| `contributing` | How to contribute to the project |
| `license` | Legal terms for using the code |

### Governance
| Principle | Purpose |
|-----------|---------|
| `code-of-conduct` | Community behavior standards |
| `security` | Vulnerability reporting process |

### Security
| Principle | Purpose |
|-----------|---------|
| `enhanced-security` | Comprehensive security policies |
| `secrets-detection` | Prevent credential leaks via pre-commit hooks |

### Community
| Principle | Purpose |
|-----------|---------|
| `issue-templates` | Structured bug reports and feature requests |
| `pr-template` | Consistent pull request descriptions |
| `changelog` | Track changes across versions |

### Advanced
| Principle | Purpose |
|-----------|---------|
| `adr` | Document architectural decisions |
| `ci-workflow` | Automated testing with GitHub Actions |

### Quality
| Principle | Purpose |
|-----------|---------|
| `quality-assurance` | Testing and quality standards |
| `code-standards` | Coding style and conventions |
| `performance-standards` | Performance requirements and monitoring |

### Compliance
| Principle | Purpose |
|-----------|---------|
| `compliance-policy` | Starting points for documenting regulatory compliance (not legal advice) |
| `audit-logging` | Audit trail requirements |

### Infrastructure
| Principle | Purpose |
|-----------|---------|
| `versioning` | Semantic versioning practices |
| `dependency-scanning` | Dependency vulnerability monitoring |
| `container-support` | Docker and containerization standards |

### Inclusivity
| Principle | Purpose |
|-----------|---------|
| `internationalization` | Multi-language support (i18n) |
| `accessibility` | Accessibility standards (a11y) |

### Lifecycle
| Principle | Purpose |
|-----------|---------|
| `deprecation-policy` | How features are deprecated and removed |

### Documentation (v3.1.0+)
| Principle | Purpose |
|-----------|---------|
| `glossary` | Project terminology definitions |
| `maintainers` | Maintainer roles and responsibilities |

### Workflow (v3.3.0+)
| Principle | Purpose |
|-----------|---------|
| `roadmap` | Project direction and planning |
| `branch-naming` | Consistent branch naming conventions |
| `conventional-commits` | Structured commit messages |

### Tooling (v3.4.0+)
| Principle | Purpose |
|-----------|---------|
| `pre-commit-hooks` | Automated code quality checks |
| `error-handling` | Consistent error handling patterns |

---

## Project Structure

```
project-foundation-template/
│
├── generate_foundation.py       # Main entry point
├── setup_foundation_lite.py     # Deprecated shim: forwards to generate_foundation.py
├── validate_customization.py    # Checks generated files for unfilled placeholders
│
├── core/                        # Core modules
│   ├── __init__.py             # Package exports
│   ├── config.py               # Configuration management
│   ├── education.py            # Educational content
│   ├── ethics.py               # Ethical safeguards
│   ├── generator.py            # File generation engine
│   ├── generation_log.py       # Generation log (file provenance)
│   ├── utils.py                # Utility functions
│   │
│   ├── principles/             # 30 Governance Principles
│   │   ├── __init__.py         # Principle aggregation
│   │   ├── readme.py           # README principle
│   │   ├── contributing.py     # Contributing principle
│   │   ├── license.py          # License principle
│   │   └── ...                 # (27 more principles)
│   │
│   ├── guides/                 # 25 Implementation Guides
│   │   ├── __init__.py         # Guide aggregation
│   │   ├── versioning.py       # Versioning guide
│   │   ├── code_review.py      # Code review guide
│   │   └── ...                 # (23 more guides)
│   │
│   ├── presets/                # Governance Presets
│   │   ├── __init__.py         # Preset aggregation
│   │   ├── minimal.py          # 3 principles
│   │   ├── light.py            # 6 principles
│   │   ├── standard.py         # 9 principles (recommended)
│   │   ├── strict.py           # 12 principles
│   │   └── enterprise.py       # 30 principles
│   │
│   ├── programming_languages/  # 18 language configurations
│   ├── internationalization/   # 10 locale configurations
│   ├── templates/              # Text of the generated files
│   │
│   └── plugins/                # Plugin System
│       ├── __init__.py         # Plugin API
│       ├── base.py             # Base classes
│       ├── loader.py           # Plugin discovery
│       └── validator.py        # Plugin validation
│
├── examples/plugins/            # Example plugins
├── scripts/                     # Maintenance scripts
│
├── tests/                       # Test suite
│   ├── test_foundation_*.py    # Core module tests
│   └── ...
│
├── docs/                        # Documentation
│   └── adr/                    # Architecture Decision Records
│
├── CLAUDE.md                    # LLM integration guidance
├── ETHICS.md                    # Ethical framework
├── ROADMAP.md                   # Version roadmap
├── MIGRATION.md                 # Migration guide
├── CONTRIBUTING.md              # How to contribute
├── CHANGELOG.md                 # Version history
├── SECURITY.md                  # Security policy
├── CODE_OF_CONDUCT.md          # Community standards
└── LICENSE                      # Apache 2.0
```

---

## Documentation

| Document | Purpose |
|----------|---------|
| [CLAUDE.md](CLAUDE.md) | LLM/AI integration guidance |
| [ETHICS.md](ETHICS.md) | Ethical framework and Principle Zero |
| [GLOSSARY.md](GLOSSARY.md) | PFT terminology definitions |
| [ROADMAP.md](ROADMAP.md) | Version roadmap and future plans |
| [MIGRATION.md](MIGRATION.md) | Upgrading between versions |
| [CONTRIBUTING.md](CONTRIBUTING.md) | How to contribute |
| [CHANGELOG.md](CHANGELOG.md) | Version history |
| [ACKNOWLEDGMENTS.md](ACKNOWLEDGMENTS.md) | Credits for feature inspiration, under the [attribution policy](CONTRIBUTING.md#attribution-policy) |
| [SEMANTIC_VERSIONING.md](SEMANTIC_VERSIONING.md) | Versioning policy |
| [docs/adr/](docs/adr/) | Architecture Decision Records |

---

## Glossary

Key terms used in this project:

| Term | Definition |
|------|------------|
| **ADR** | Architecture Decision Record: a document capturing an important architectural decision |
| **CI/CD** | Continuous Integration / Continuous Deployment: automated build and release pipelines |
| **Governance** | The policies, processes, and documentation guiding project development and maintenance |
| **i18n** | Internationalization: designing software for multiple languages and regions |
| **a11y** | Accessibility: making software usable by people with disabilities |
| **Preset** | A predefined collection of governance principles bundled for common use cases |
| **Principle** | A governance concept that defines WHAT must be done, WHY it matters, and the RISK of omission |
| **Guide** | Implementation documentation explaining HOW to apply a principle |
| **SemVer** | Semantic Versioning: version numbers in MAJOR.MINOR.PATCH format |
| **Shim** | A small stand-in file that keeps an old command working by forwarding to its replacement |

For a comprehensive glossary of software development terms, see [GLOSSARY.md](GLOSSARY.md).

---

## Internationalization

PFT includes configurations for 10 locales in `core/internationalization/`: each has the
language's name, text direction, script, date and number formats, and translations of common,
governance and error text. The generator does not write locale files into projects yet (see
[ADR 0009](docs/adr/0009-internationalization-architecture.md)); the configurations are
available through the Python API:

```python
from core.internationalization import (
    generate_translation_template, get_supported_locales_table, is_rtl)

print(get_supported_locales_table())        # the table below, with more columns
print(is_rtl("ar"))                         # True
print(generate_translation_template("es"))  # Spanish translations as JSON, with their review status
```

On Windows, if you pipe or redirect this output, set `PYTHONIOENCODING=utf-8` first: the
table contains characters that the default console encoding cannot write.

| Code | Language | Direction | Translations |
|------|----------|-----------|--------------|
| en | English | LTR | source |
| es | Spanish | LTR | unreviewed |
| fr | French | LTR | unreviewed |
| de | German | LTR | unreviewed |
| pt | Portuguese | LTR | unreviewed |
| zh | Chinese | LTR | unreviewed |
| ja | Japanese | LTR | unreviewed |
| ko | Korean | LTR | unreviewed |
| ar | Arabic | RTL | unreviewed |
| hi | Hindi | LTR | unreviewed |

English is the source text. The other nine translations were drafted with an AI model and no
fluent speaker has reviewed them yet ([#122](https://github.com/malcolmhoward/project-foundation-template/issues/122)), so check them before use.
[Improving Translations](CONTRIBUTING.md#improving-translations) explains how to correct them.

---

## Extending with Plugins

Create custom principles and guides for your organization:

```bash
# Use plugins from a custom directory
python generate_foundation.py --plugins-dir ./my-plugins --project-name "MyProject" --author-name "Your Name" --output-dir ../MyProject
```

`--plugins-dir` is accepted but plugin loading is **not yet wired into the generator**; the plugin API in `core/plugins/` is available for experimentation. Plugins are Python code and run with your permissions, so only load plugins you trust. See [examples/plugins/](examples/plugins/) for examples.

---

## Version History

Versions 2.4.0 through 3.6.0 were development milestones, not separate releases; they shipped together in 3.7.0. The table shows the version that introduced each feature.

| Version | Introduced |
|---------|------------|
| v3.7.0 | Generation log, attribution policy, tiered ethical review |
| v3.6.0 | Internationalization support (10 locales) |
| v3.5.0 | Programming language support infrastructure (18 languages) |
| v3.4.0 | Advanced features - 30 principles, 25 guides |
| v3.3.0 | Extended governance principles (28 total) |
| v3.2.0 | Developer documentation guides |
| v3.1.0 | Onboarding files: glossary, maintainers, scaffold manifest (25 principles) |
| v3.0.0 | New entry point (`generate_foundation.py`) with `--preset` and the `--list-*` commands |
| v2.4.0 to v2.11.0 | 2.4.0 enhanced security and secrets detection; 2.5.0 ADR and CI templates; 2.6.0 `core/` package; 2.7.0 presets; 2.8.0 to 2.10.0 principle modules and guides; 2.11.0 plugin API (loading not yet wired) |
| v2.1.0-lite to v2.3.0-lite | Lite edition: core files, ethical use agreement, non-interactive mode, config file, JSON export, and issue, PR, and changelog templates |
| v2.1.0 (enterprise) | Original edition, before the lite rewrite; not in the CHANGELOG (see `MIGRATION.md`) |

See [CHANGELOG.md](CHANGELOG.md) for complete history.

---

## Contributing

We welcome contributions! See [CONTRIBUTING.md](CONTRIBUTING.md) for:
- Fork-first workflow
- Branch naming conventions
- Conventional commits
- Educational review criteria

---

## License

Licensed under the Apache License, Version 2.0. See [LICENSE](LICENSE) for details.

---

## Acknowledgments

This framework emerged from collaborative work between a human maintainer and AI assistants. It embodies **Mutual Fallibility** (see [ETHICS.md](ETHICS.md#mutual-fallibility)): both make mistakes, so PFT relies on structured verification (review, validation, and tests) rather than on either party being right.

---

**Version**: 3.7.0
**Status**: Active Development
**Repository**: [GitHub](https://github.com/malcolmhoward/project-foundation-template)
