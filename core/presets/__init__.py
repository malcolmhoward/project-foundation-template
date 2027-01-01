# core/presets/__init__.py
# Preset configurations for different governance levels

"""
Presets module for Project Foundation Template.

Provides 5 governance presets with different levels of features:
    - minimal: Core essentials only (3 principles)
    - light: Basic governance (6 principles)
    - standard: Recommended starting point (9 principles)
    - strict: Comprehensive governance (12 principles)
    - enterprise: Full governance suite (all 30 principles)

Each preset lists its principles, and the list decides what the preset generates
(ADR 0012). A preset's "features" dictionary is computed from that list when this
package is imported, through the principle map in core/principles, so the two can't
drift apart. Principles that produce no file (education-only) get a section in
the generated docs/PRINCIPLES.md.

The --preset option also accepts NO_PRESET ("none"). It is not a preset: it applies
nothing, so only the core files and the --include-* flags or --all given are
generated. On the command line it also overrides a "preset" set in the config file,
which leaving --preset out does not. It is a named choice so that the custom route
shows up in --help and --list-presets.
"""

from .minimal import MINIMAL_PRESET
from .light import LIGHT_PRESET
from .standard import STANDARD_PRESET
from .strict import STRICT_PRESET
from .enterprise import ENTERPRISE_PRESET

from core.deprecations import deprecation_message
from core.principles import PRINCIPLE_ARGS

# Mapping of preset names to configurations
PRESETS = {
    "minimal": MINIMAL_PRESET,
    "light": LIGHT_PRESET,
    "standard": STANDARD_PRESET,
    "strict": STRICT_PRESET,
    "enterprise": ENTERPRISE_PRESET,
}


def feature_name(principle_id: str) -> str:
    """The `features` key for a principle: its ID with underscores ("ci-workflow" -> "ci_workflow")."""
    return principle_id.replace("-", "_")


def features_for_principles(principle_ids) -> dict:
    """Compute a preset's `features` dictionary from its principle list (ADR 0012).

    WHAT: One key for every principle that has a file (the keys of PRINCIPLE_ARGS), True
          when the list names that principle, plus "gitignore", which is always True
          because .gitignore is a core file with no principle.
    WHY:  `features` used to be written by hand next to `principles`, and only `features`
          was read, so a preset could list a principle and not generate its file (#116).
          Every key is always present, so code that reads `features[...]` keeps working.
    """
    listed = set(principle_ids)
    features = {feature_name(pid): pid in listed for pid in PRINCIPLE_ARGS}
    features["gitignore"] = True
    return features


# Computed here, and not in each preset module, so that every way of reaching a preset
# (PRESETS, get_preset, the exported constants, or importing core.presets.<name>, which
# runs this package first) sees the same dictionary.
for _preset in PRESETS.values():
    _preset["features"] = features_for_principles(_preset["principles"])
del _preset

# The recommended starting point, named in --help and --list-presets. The generator does
# not apply it automatically: with no --preset, only the core files and the --include-*
# flags given are generated.
RECOMMENDED_PRESET = "standard"

# DEFAULT_PRESET was the old name of RECOMMENDED_PRESET. It suggested a fallback the
# generator never applied (#168). It still works until v4.0.0, because core exported it,
# but each use warns: a deprecated name that stays silent gives no sign it is going (#170).
# The text and the removal version come from the register in core/deprecations.py.
DEPRECATED_DEFAULT_PRESET_MESSAGE = deprecation_message("DEFAULT_PRESET")


def __getattr__(name):
    """Serve the deprecated DEFAULT_PRESET with a DeprecationWarning (PEP 562)."""
    if name == "DEFAULT_PRESET":
        import warnings
        warnings.warn(DEPRECATED_DEFAULT_PRESET_MESSAGE, DeprecationWarning, stacklevel=2)
        return RECOMMENDED_PRESET
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

# The --preset choice that applies no preset. Given on the command line, it also
# overrides a "preset" set in the config file; leaving --preset out does not.
# It is deliberately not a key of PRESETS: get_preset() returns {} for it, and
# list_presets() names only the five real presets.
NO_PRESET = "none"

# Every value --preset and the "preset" config key accept, in lowercase. Both
# accept any letter case (`--preset NONE`, `"preset": "Standard"`) and lowercase
# the value before checking it against this list. The config key also has
# surrounding spaces stripped; --preset does not.
PRESET_CHOICES = list(PRESETS) + [NO_PRESET]


def get_preset(name: str) -> dict:
    """Get a preset configuration by name.

    Args:
        name: Preset name (minimal, light, standard, strict, enterprise)

    Returns:
        Preset configuration dict, or empty dict if not found
    """
    return PRESETS.get(name.lower(), {})


def list_presets() -> list:
    """List all available preset names.

    Returns:
        List of preset names (not NO_PRESET, which applies no preset)
    """
    return list(PRESETS.keys())


def get_preset_description(name: str) -> str:
    """Get a human-readable description of a preset.

    Args:
        name: Preset name

    Returns:
        Description string
    """
    preset = get_preset(name)
    if not preset:
        return ""
    return preset.get("description", "")


__all__ = [
    "PRESETS",
    "RECOMMENDED_PRESET",
    "NO_PRESET",
    "PRESET_CHOICES",
    "MINIMAL_PRESET",
    "LIGHT_PRESET",
    "STANDARD_PRESET",
    "STRICT_PRESET",
    "ENTERPRISE_PRESET",
    "get_preset",
    "list_presets",
    "get_preset_description",
    "feature_name",
    "features_for_principles",
]
