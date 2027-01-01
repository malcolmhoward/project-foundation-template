# ADR 0005: Governance Preset System

## Status

Accepted (implemented with two differences; see the notes below)

**Implementation note (v3.7.0):** the generator does not apply `standard` when
`--preset` is left out. With no preset, it writes the core files plus the `--include-*`
flags given, so the "Use default preset" example and the `DEFAULT_PRESET` fallback under
Implementation below describe the original design, not the code. `RECOMMENDED_PRESET`
(called `DEFAULT_PRESET` until #168, which keeps the old name as a deprecated alias that
warns on each use, until v4.0.0 removes it; see #170) names
the recommended preset. A preset also never turns off a feature requested with an
`--include-*` flag, `--all`, or the config file; flags add to the preset's files.

**Implementation note (2026-11-21, #137):** `--preset` also accepts `none`
(`NO_PRESET` in `core/presets/__init__.py`), and so does `"preset"` in the config file
(`.foundationrc` or the `--config` file). It applies no preset: the generator writes the
core files plus the `--include-*` flags or `--all` given. On the command line, it also
overrides a `preset` set in the config file, which leaving `--preset` out does not. Both
places accept any letter case. Spaces around the config file's value are stripped; spaces
around the `--preset` value on the command line are not. An invalid `"preset"` in the
config file stops the run with exit code 2 and a message that lists the valid choices.
`none` is a named choice, not a sixth preset: it is not in `PRESETS` or `list_presets()`,
and it exists so that the build-your-own route shows in `--help` and `--list-presets`.
This does not reverse Alternative 4 below: presets stay the curated path, and the `none`
entry in `--list-presets` points to `standard` as the recommended starting point and lists
what each `--include-*` flag adds. The scaffold manifest names `none` and keeps
`--preset none` in its regenerate command.

## Date

2026-01-18

## Context

As the Project Foundation Template evolved from a minimal "lite" edition toward the full v3.0.0 vision, we faced a challenge: how do users select the appropriate level of governance for their projects?

### The Problem

Different projects have different governance needs:

| Project Type | Governance Needs |
|-------------|------------------|
| Personal hobby project | Minimal (README, LICENSE) |
| Small open source library | Light (+ CONTRIBUTING, Code of Conduct) |
| Active community project | Standard (+ issue templates, CI) |
| Enterprise software | Strict (+ security policies, ADRs) |
| Regulated industry | Enterprise (full governance suite) |

### Previous Approach

The original enterprise edition had a `--preset` flag, but:
- Presets were hardcoded in the main script
- Adding new presets required modifying core logic
- No clear documentation of what each preset included
- Users couldn't easily customize preset contents

### Requirements

1. **Clear progression**: Users should understand the path from minimal → enterprise
2. **Discoverability**: Easy to see what each preset includes
3. **Extensibility**: Add new presets without touching core code
4. **Education**: Each preset should explain WHY it includes certain features

## Decision

We implement a **modular preset system** with the following architecture:

### Package Structure

```
core/
└── presets/
    ├── __init__.py      # Registry and helper functions
    ├── minimal.py       # 3 principles
    ├── light.py         # 6 principles
    ├── standard.py      # 9 principles (recommended)
    ├── strict.py        # 12 principles
    └── enterprise.py    # All 30 principles
```

### Preset Definition

Each preset is a dictionary with:

```python
STANDARD_PRESET = {
    "name": "standard",
    "description": "Recommended starting point - adds GitHub templates and CI",
    "principles": [
        "readme",
        "contributing",
        "license",
        "code-of-conduct",
        "security",
        "changelog",
        "issue-templates",
        "pr-template",
        "ci-workflow",
    ],
    # "features" is no longer written by hand: since ADR 0012 it is computed
    # from the principle list above when core/presets is imported.
    "recommended_for": [
        "Active open source projects",
        "Projects with regular contributions",
    ],
}
```

### Preset Progression

| Preset | Principles | Target Audience |
|--------|------------|-----------------|
| minimal | 3 | Personal projects, learning |
| light | 6 | Small libraries, utilities |
| standard | 9 | Active open source (recommended) |
| strict | 12 | Enterprise, security-focused |
| enterprise | 30 | Regulated industries, large orgs |

### API

```python
from core.presets import get_preset, list_presets, RECOMMENDED_PRESET

# Get preset configuration
config = get_preset("standard")

# List available presets
presets = list_presets()  # ["minimal", "light", "standard", "strict", "enterprise"]
```

## Consequences

### Positive

1. **Clear mental model**: Users understand the governance spectrum
2. **Self-documenting**: Each preset file explains its purpose
3. **Extensible**: Add custom presets without modifying core code
4. **Testable**: Each preset can be independently tested
5. **Educational**: Preset files teach WHY features are grouped together

### Negative

1. **More files**: Package has multiple small files instead of one configuration
2. **Learning curve**: Users must understand the preset system
3. **Maintenance**: Changes to features may require updates to multiple presets

### Neutral

1. **Opinionated recommendation**: "standard" as the recommended preset may not suit everyone
2. **Fixed progression**: The 5-tier system is somewhat arbitrary

## Alternatives Considered

### 1. Interactive Questionnaire
Ask users questions to determine appropriate governance level.

**Rejected because**: Adds friction, hard to automate, users may not know their needs.

### 2. Single Configuration File
One YAML/JSON file with all presets.

**Rejected because**: Less self-documenting, harder to extend, no educational comments.

### 3. Feature-Based Selection
Let users pick individual features, auto-suggest preset.

**Rejected because**: Too granular for most users, loses the "curated experience" benefit.

### 4. No Presets (All Manual)
Users explicitly enable each feature they want.

**Rejected because**: Requires too much knowledge upfront, loses educational structure.

## Implementation

### Usage in CLI

```bash
# Use default preset (standard)
python generate_foundation.py --project-name "MyProject" --author-name "Me"

# Explicitly select preset
python generate_foundation.py --preset minimal --project-name "MyProject" --author-name "Me"

# List available presets
python generate_foundation.py --list-presets
```

### Integration with Generator

```python
class EthicalFoundationGenerator:
    def __init__(self, args):
        preset_name = getattr(args, 'preset', DEFAULT_PRESET)
        self.preset = get_preset(preset_name)
        # Use preset to determine which features to generate
```

## Related Decisions

- [ADR 0001: Education-First Approach](0001-education-first.md) (v2.1.0)
- [ADR 0002: Semantic Versioning Strategy](0002-semantic-versioning-strategy.md) (v2.6.0)
- [ADR 0003: Advisory Expiration System](0003-advisory-expiration.md) (v2.6.0)
- [ADR 0004: Modular Package Architecture](0004-modular-package-architecture.md) (v2.6.0)
- [ADR 0006: Plugin Architecture](0006-plugin-architecture.md) (v2.11.0)
- [ADR 0012: How Guides and Principles Reach Generated Projects](0012-guide-and-principle-delivery.md)

## References

- [ROADMAP.md](../../ROADMAP.md) - Preset system in version roadmap
- `core/presets/` - Implementation
- `tests/test_foundation_presets.py` - Test suite

---

*The preset system embodies our education-first philosophy: rather than overwhelming users with choices, we offer curated paths that teach appropriate governance levels.*
