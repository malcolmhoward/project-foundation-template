# core/deprecations.py
# Register of deprecated names

"""
Deprecated names in Project Foundation Template, in one place.

WHAT: Each name that still works but is going away, what to use in its place, and the
      version that removes it.
WHY:  A deprecated name was once given a removal version in its own warning text only,
      and nothing checked that the removal happened. With one register, the warning, the
      documentation and a test read the same version, and the test fails when the removal
      is due (tests/test_deprecations.py).
HOW:  The module that used to define a name serves it through a module-level
      `__getattr__` (PEP 562), which warns with `deprecation_message(name)`. A deprecation
      may come in a minor release; a removal comes only in a major one, after a
      deprecation, except a removal for harm (SEMANTIC_VERSIONING.md, Urgent removals).

This module imports nothing from core, so any core module can import it.
"""

# name -> where it is served, its replacement, and the version that removes it
DEPRECATIONS = {
    "DEFAULT_PRESET": {
        "modules": ("core.presets", "core"),
        "replacement": "RECOMMENDED_PRESET",
        "removed_in": "4.0.0",
        "note": ("The generator never applied it as a default: with no --preset, "
                 "no preset is applied."),
        "remove": "the DEFAULT_PRESET branch of __getattr__ in core/presets/__init__.py "
                  "and core/__init__.py, and DEPRECATED_DEFAULT_PRESET_MESSAGE",
    },
    "PRESET_FEATURE_ARGS": {
        "modules": ("core.config",),
        "replacement": "the principle map in core.principles",
        "removed_in": "4.0.0",
        "note": "",
        "remove": "__getattr__ and _preset_feature_args in core/config.py",
    },
}


def deprecation_message(name: str) -> str:
    """The warning text for a deprecated name: what it is, when it goes, what replaces it."""
    entry = DEPRECATIONS[name]
    message = (f"{name} is deprecated and will be removed in v{entry['removed_in']}; "
               f"use {entry['replacement']}.")
    return f"{message} {entry['note']}" if entry["note"] else message
