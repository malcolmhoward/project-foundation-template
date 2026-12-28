# core/presets/minimal.py
# Minimal preset - Core essentials only

"""
Minimal preset for Project Foundation Template.

The absolute essentials for any open source project:
- README for project overview
- LICENSE for legal clarity
- CONTRIBUTING for collaboration basics
- .gitignore for clean repositories

This preset is for:
- Personal projects
- Quick prototypes
- Learning exercises
- Projects with minimal external collaboration
"""

MINIMAL_PRESET = {
    "name": "minimal",
    "description": "Core essentials only - README, LICENSE, CONTRIBUTING, .gitignore",
    "principles": [
        "readme",
        "contributing",
        "license",
    ],
    # "features" is not written here: core/presets computes it from the principle
    # list above when the package is imported (ADR 0012).
    "recommended_for": [
        "Personal projects",
        "Prototypes",
        "Learning exercises",
        "Internal tools",
    ],
}
