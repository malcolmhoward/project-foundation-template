"""
Deprecated names (SEMANTIC_VERSIONING.md, Deprecations).

WHAT: Tests for the register in core/deprecations.py and the names it lists.
WHY:  A deprecation may come in a minor release, a removal only in a major one, and each
      deprecated name states its removal version. Without a check, a name can outlive the
      version that was to remove it, or be removed early.

Run with: pytest tests/test_deprecations.py -v
"""

import importlib
import sys
import warnings
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.deprecations import DEPRECATIONS, deprecation_message  # noqa: E402
from core.utils import SCRIPT_VERSION  # noqa: E402


def version_tuple(version):
    """'3.7.0' or '3.7.0-lite' -> (3, 7, 0)."""
    return tuple(int(part) for part in version.split("-")[0].split(".")[:3])


def served(module_name, name):
    """True if the module still serves the name (the warning it raises is not the point here)."""
    module = importlib.import_module(module_name)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return hasattr(module, name)


def overdue(current_version, register):
    """The (name, module) pairs still served at or past their removal version."""
    return [(name, module_name)
            for name, entry in register.items()
            if version_tuple(current_version) >= version_tuple(entry["removed_in"])
            for module_name in entry["modules"]
            if served(module_name, name)]


class TestRegister:
    def test_lists_the_deprecated_names(self):
        assert set(DEPRECATIONS) == {"DEFAULT_PRESET", "PRESET_FEATURE_ARGS"}

    @pytest.mark.parametrize("name", list(DEPRECATIONS))
    def test_each_entry_names_a_replacement_and_a_major_removal_version(self, name):
        entry = DEPRECATIONS[name]
        assert entry["replacement"] and entry["modules"] and entry["remove"]
        major, minor, patch = version_tuple(entry["removed_in"])
        assert (minor, patch) == (0, 0), "a removal comes only in a major release"
        assert entry["removed_in"] == "4.0.0"

    @pytest.mark.parametrize("name", list(DEPRECATIONS))
    def test_each_name_is_served_with_the_registers_message(self, name):
        message = deprecation_message(name)
        assert message.startswith(
            f"{name} is deprecated and will be removed in v{DEPRECATIONS[name]['removed_in']}; "
            f"use {DEPRECATIONS[name]['replacement']}.")
        for module_name in DEPRECATIONS[name]["modules"]:
            module = importlib.import_module(module_name)
            with pytest.warns(DeprecationWarning) as caught:
                getattr(module, name)
            assert [str(w.message) for w in caught] == [message]
            assert caught[0].filename == __file__, "stacklevel=2: the warning names the caller"
            assert name not in getattr(module, "__all__", [])

    def test_exact_messages(self):
        assert deprecation_message("PRESET_FEATURE_ARGS") == (
            "PRESET_FEATURE_ARGS is deprecated and will be removed in v4.0.0; "
            "use the principle map in core.principles.")
        assert deprecation_message("DEFAULT_PRESET") == (
            "DEFAULT_PRESET is deprecated and will be removed in v4.0.0; use RECOMMENDED_PRESET. "
            "The generator never applied it as a default: with no --preset, no preset is applied.")


class TestRemovalIsNotForgotten:
    def test_no_deprecated_name_is_served_at_or_past_its_removal_version(self):
        """Fails in the release that was to remove a name, and says what to remove."""
        late = overdue(SCRIPT_VERSION, DEPRECATIONS)
        assert not late, "\n".join(
            f"{name} was to be removed in v{DEPRECATIONS[name]['removed_in']}, and "
            f"{module_name} still serves it at v{SCRIPT_VERSION}. Remove "
            f"{DEPRECATIONS[name]['remove']}, and its entry in core/deprecations.py."
            for name, module_name in late)

    @pytest.mark.parametrize("version", ["4.0.0", "4.0.1", "4.1.0", "5.0.0"])
    def test_the_guard_fires_from_the_removal_version_on(self, version):
        assert sorted(overdue(version, DEPRECATIONS)) == [
            ("DEFAULT_PRESET", "core"), ("DEFAULT_PRESET", "core.presets"),
            ("PRESET_FEATURE_ARGS", "core.config")]

    @pytest.mark.parametrize("version", ["3.7.0", "3.8.0", "3.99.9"])
    def test_the_guard_is_silent_before_it(self, version):
        assert overdue(version, DEPRECATIONS) == []


class TestPresetFeatureArgs:
    # The dictionary as core/config.py defined it before the principle map replaced it.
    OLD_PAIRS = {
        "code_of_conduct": "include_coc",
        "security": "include_security",
        "changelog": "include_changelog",
        "issue_templates": "include_github_templates",
        "pr_template": "include_github_templates",
        "enhanced_security": "include_enhanced_security",
        "secrets_detection": "include_secrets_detection",
        "adr": "include_adr",
        "ci_workflow": "include_ci",
    }

    def test_warns_and_returns_the_old_pairs(self):
        import core.config
        with pytest.warns(DeprecationWarning, match=r"removed in v4\.0\.0; use the principle map"):
            pairs = core.config.PRESET_FEATURE_ARGS
        assert pairs == self.OLD_PAIRS

    def test_import_form_warns_too(self):
        with pytest.warns(DeprecationWarning):
            exec("from core.config import PRESET_FEATURE_ARGS", {})

    def test_other_names_do_not_warn_and_missing_ones_raise(self):
        import core.config
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            core.config.preset_enabled_args({})
        with pytest.raises(AttributeError):
            core.config.NO_SUCH_NAME


class TestDocuments:
    def test_semantic_versioning_states_the_rule(self):
        text = (ROOT / "SEMANTIC_VERSIONING.md").read_text(encoding="utf-8")
        section = text.split("### Deprecations", 1)[1].split("\n### ", 1)[0]
        assert "MINOR" in section and "only in a MAJOR" in section
        assert "core/deprecations.py" in section

    def test_changelog_lists_both_names_under_deprecated(self):
        text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        unreleased = text.split("## [Unreleased]", 1)[1].split("\n## [", 1)[0]
        deprecated = unreleased.split("### Deprecated", 1)[1].split("\n### ", 1)[0]
        assert "PRESET_FEATURE_ARGS" in deprecated and "DEFAULT_PRESET" in deprecated
        assert deprecated.count("v4.0.0") >= 2
        assert "after v3.8.0" not in unreleased and "through v3.8.0" not in unreleased
