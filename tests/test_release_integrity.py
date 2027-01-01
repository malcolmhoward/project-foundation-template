"""
Release-integrity tests.

WHAT: Regression tests for problems found in the review of the v2.6.0 -> v3.7.0 PR chain (#86).
WHY: Each of these shipped to a release branch unnoticed because no test covered it; two were
     reintroduced silently by stale commits during cascade rebases.
HOW: Every subprocess runs with a temporary home directory, so tests never write to the real
     ~/.project_foundation_logs.

Run with: pytest tests/test_release_integrity.py -v
"""

import json
import os
import re
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def run(script, *args, home, cwd=None):
    """Run a PFT script with an isolated home directory, in `cwd` when one is given."""
    env = dict(os.environ, PYTHONIOENCODING="utf-8", HOME=str(home), USERPROFILE=str(home))
    return subprocess.run(
        [sys.executable, str(ROOT / script), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, cwd=cwd,
    )


@pytest.fixture
def home(tmp_path):
    h = tmp_path / "home"
    h.mkdir()
    return h


def generate(out, home, *extra, script="generate_foundation.py", cwd=None):
    return run(script, "--project-name", "Demo", "--author-name", "Example Author",
               "--non-interactive", "--accept-terms", "--output-dir", str(out), *extra, home=home,
               cwd=cwd)


# ---------------------------------------------------------------- advisory expiration (ADR 0003)

class TestAdvisoryExpiration:
    def test_window_covers_latest_release(self):
        """The advisory date must be set relative to a release, about 6 months after it.

        Tied to the newest dated CHANGELOG release rather than to today, so the test does not
        start failing on its own; it fails when a release is dated without moving the date.
        """
        from core.utils import EXPIRATION_DATE
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        dates = re.findall(r"^## \[[^\]]+\] - (\d{4}-\d{2}-\d{2})", changelog, re.M)
        latest = max(date.fromisoformat(d) for d in dates)
        assert EXPIRATION_DATE >= latest + timedelta(days=150), (
            f"EXPIRATION_DATE {EXPIRATION_DATE} is less than ~5 months after release {latest}"
        )


# ---------------------------------------------------------------- legacy entry point

class TestLegacyShim:
    def test_is_thin_and_defines_nothing_of_its_own(self):
        src = (ROOT / "setup_foundation_lite.py").read_text(encoding="utf-8")
        assert len(src.splitlines()) < 100, "the shim has grown back into a second generator"
        assert "import generate_foundation" in src
        assert "EXPIRATION_DATE" not in src and "SCRIPT_VERSION" not in src

    def test_reports_the_same_version(self, home):
        legacy = run("setup_foundation_lite.py", "--version", home=home)
        current = run("generate_foundation.py", "--version", home=home)
        assert legacy.returncode == 0, legacy.stderr
        assert legacy.stdout.split()[-1] == current.stdout.split()[-1]

    def test_generates_the_same_files(self, tmp_path, home):
        a, b = tmp_path / "legacy", tmp_path / "current"
        assert generate(a, home, "--preset", "light", script="setup_foundation_lite.py").returncode == 0
        assert generate(b, home, "--preset", "light").returncode == 0
        files = lambda d: sorted(p.relative_to(d).as_posix() for p in d.rglob("*") if p.is_file())
        assert files(a) == files(b)


# ---------------------------------------------------------------- documentation

class TestDocumentedCommands:
    @pytest.mark.parametrize("doc", ["README.md", "MIGRATION.md", "CLAUDE.md", "CONTRIBUTING.md"])
    def test_scripts_named_in_docs_exist(self, doc):
        text = (ROOT / doc).read_text(encoding="utf-8")
        for name in sorted(set(re.findall(r"python3? ([A-Za-z_]\w*\.py)", text))):
            assert (ROOT / name).exists(), f"{doc} runs {name}, which does not exist"


# ---------------------------------------------------------------- generation log

class TestGenerationLog:
    def test_generated_log_passes_strict_validation(self, tmp_path, home):
        from validate_customization import scan_file
        out = tmp_path / "out"
        r = generate(out, home, "--preset", "minimal", "--include-generation-log", "--log-format", "both")
        assert r.returncode == 0, r.stderr
        for name in ("GENERATION_LOG.md", "GENERATION_LOG.json"):
            assert scan_file(out / name) == [], f"{name} trips validate_customization"

    def test_nested_files_recorded_with_their_paths(self, tmp_path, home):
        out = tmp_path / "out"
        r = generate(out, home, "--include-ci", "--include-generation-log", "--log-format", "json")
        assert r.returncode == 0, r.stderr
        recorded = {f["file"] for f in json.loads((out / "GENERATION_LOG.json").read_text(encoding="utf-8"))["files"]}
        assert ".github/workflows/ci.yml" in recorded
        assert "ci.yml" not in recorded

    def test_log_to_md_with_both_formats_appends_existing_json(self, tmp_path, home):
        out = tmp_path / "out"
        out.mkdir()
        (out / "GENERATION_LOG.json").write_text(json.dumps({"version": "1.0", "files": [{"file": "KEEP.md"}]}),
                                                 encoding="utf-8")
        r = generate(out, home, "--preset", "minimal", "--include-generation-log", "--log-format", "both",
                     "--log-to", str(out / "GENERATION_LOG.md"))
        assert r.returncode == 0, r.stderr
        recorded = [f["file"] for f in json.loads((out / "GENERATION_LOG.json").read_text(encoding="utf-8"))["files"]]
        assert "KEEP.md" in recorded and "README.md" in recorded

    def test_json_log_without_files_key_is_extended(self):
        from core.generation_log import generate_log_json
        merged = json.loads(generate_log_json("Demo", [{"file": "README.md"}], '{"version": "1.0"}'))
        assert merged["files"] == [{"file": "README.md"}]

    def test_unreadable_json_log_is_backed_up_not_discarded(self, tmp_path):
        from core.generation_log import write_generation_log
        log = tmp_path / "GENERATION_LOG.json"
        log.write_text("{ not json", encoding="utf-8")
        created, ok = write_generation_log(tmp_path, "Demo", ["README.md"], log_format="json",
                                           log_to=str(log), interactive=False)
        assert ok
        assert (tmp_path / "GENERATION_LOG.json.bak").read_text(encoding="utf-8") == "{ not json"
        assert json.loads(log.read_text(encoding="utf-8"))["files"][0]["file"] == "README.md"


# ---------------------------------------------------------------- presets and catalog listings

class TestPresetsAndListings:
    def test_enterprise_enables_every_principle(self):
        from core.presets import get_preset
        from core.principles import ALL_PRINCIPLES
        principles = get_preset("enterprise")["principles"]
        assert set(principles) == set(ALL_PRINCIPLES)
        assert len(principles) == len(set(principles))

    @pytest.mark.parametrize("flag,catalog", [("--list-principles", "ALL_PRINCIPLES"),
                                                ("--list-guides", "ALL_GUIDES")])
    def test_list_commands_show_the_whole_catalog(self, home, flag, catalog):
        import core.guides
        import core.principles
        expected = getattr(core.principles, catalog, None) or getattr(core.guides, catalog)
        out = run("generate_foundation.py", flag, home=home).stdout
        # Catalog entries are the only lines indented four spaces before "- ". Footers
        # (such as the --show-principle hint, ADR 0012) must not use that shape, or they
        # would be read as entries here.
        listed = re.findall(r"^    - ([a-z0-9-]+)", out, re.M)
        assert sorted(listed) == sorted(expected)

    def test_list_principles_footer_names_show_principle(self, home):
        """The footer points to the command that prints a principle's full text (ADR 0012)."""
        out = run("generate_foundation.py", "--list-principles", home=home).stdout
        footer = out.split("Total principles:", 1)[1]
        assert "python generate_foundation.py --show-principle <id>" in footer

    def test_flags_add_to_a_preset(self, tmp_path, home):
        """Standard leaves ADR off; `--include-adr` used to be overridden by the preset."""
        out = tmp_path / "out"
        r = generate(out, home, "--quiet", "--preset", "standard", "--include-adr")
        assert r.returncode == 0, r.stdout + r.stderr
        assert (out / "docs" / "adr").is_dir()
        assert (out / ".github" / "workflows" / "ci.yml").exists()

    def test_no_preset_generates_only_what_is_asked_for(self, tmp_path, home):
        """Leaving out --preset applies no preset: core files plus the --include-* flags given."""
        out = tmp_path / "out"
        r = generate(out, home, "--quiet", "--include-ci")
        assert r.returncode == 0, r.stdout + r.stderr
        assert (out / ".github" / "workflows" / "ci.yml").exists()
        assert not (out / "CODE_OF_CONDUCT.md").exists()

    # Lines that differ between any two runs (timestamps), and the scaffold manifest lines
    # that record the run as requested, so they name `--preset none` on purpose.
    _RUN_SPECIFIC_LINES = re.compile(
        r"^This project foundation was generated on "
        r"|^\| \*\*Generated At\*\* \|"
        r"|^\*\*Last Updated\*\*"
        r"|^\| \*\*Preset Used\*\* \|"
        r"|^\| `preset` \|"
        r"|^\s*python generate_foundation\.py .*--output-dir \./temp-foundation$")

    @classmethod
    def _contents(cls, out):
        """Every generated file's text, without the lines that are meant to differ."""
        return {
            p.relative_to(out).as_posix(): [
                line for line in p.read_text(encoding="utf-8").splitlines()
                if not cls._RUN_SPECIFIC_LINES.match(line)]
            for p in out.rglob("*") if p.is_file()}

    @pytest.mark.parametrize("flags", [(), ("--include-ci",), ("--all",)])
    def test_preset_none_generates_the_same_files_as_no_preset(self, tmp_path, home, flags):
        """Without a config file, `--preset none` writes what leaving --preset out does (#137).

        File contents are compared, not only names. The lines left out are timestamps and
        the manifest's record of the preset, which `test_with_preset_none_it_names_it_and_
        keeps_the_flags` covers.
        """
        omitted, none = tmp_path / "omitted", tmp_path / "none"
        assert generate(omitted, home, "--quiet", *flags).returncode == 0
        r = generate(none, home, "--preset", "none", *flags)
        assert r.returncode == 0, r.stdout + r.stderr
        assert "No preset applied: core files plus the --include-* flags or --all given." \
            in r.stdout
        assert "Applied preset" not in r.stdout
        omitted_contents, none_contents = self._contents(omitted), self._contents(none)
        assert sorted(none_contents) == sorted(omitted_contents)
        assert "README.md" in none_contents
        for name, lines in omitted_contents.items():
            assert none_contents[name] == lines, f"{name} differs with --preset none"

    def test_run_specific_lines_are_the_only_ones_ignored(self, tmp_path, home):
        """The comparison above must not hide more than the lines it names."""
        out = tmp_path / "out"
        assert generate(out, home, "--quiet", "--preset", "none", "--all").returncode == 0
        ignored = sum(
            1 for p in out.rglob("*") if p.is_file()
            for line in p.read_text(encoding="utf-8").splitlines()
            if self._RUN_SPECIFIC_LINES.match(line))
        # FOUNDATION_NOTICE timestamp, plus four manifest lines: Generated At, Preset Used,
        # the `preset` configuration row, and the regenerate command.
        assert ignored == 5

    @staticmethod
    def _config(tmp_path, preset):
        config = tmp_path / ".foundationrc"
        config.write_text(json.dumps({"preset": preset}), encoding="utf-8")
        return str(config)

    @pytest.mark.parametrize("value", ["none", "NONE", "None"])
    def test_preset_none_in_config_file(self, tmp_path, home, value):
        """`"preset": "none"` in .foundationrc, in any case, applies nothing (#137)."""
        out = tmp_path / "out"
        r = generate(out, home, "--config", self._config(tmp_path, value))
        assert r.returncode == 0, r.stdout + r.stderr
        # The message proves `none` was recognized as the no-preset choice.
        assert "No preset applied" in r.stdout
        assert "Applied preset" not in r.stdout
        assert (out / "README.md").exists()
        assert not (out / "CODE_OF_CONDUCT.md").exists()

    def test_preset_none_on_the_command_line_overrides_the_config_file(self, tmp_path, home):
        """Leaving --preset out applies the config file's preset; `--preset none` cancels it."""
        config = self._config(tmp_path, "standard")
        omitted, none = tmp_path / "omitted", tmp_path / "none"
        r = generate(omitted, home, "--config", config)
        assert r.returncode == 0, r.stdout + r.stderr
        assert "Applied preset: standard" in r.stdout
        assert (omitted / ".github" / "workflows" / "ci.yml").exists()
        r = generate(none, home, "--config", config, "--preset", "none")
        assert r.returncode == 0, r.stdout + r.stderr
        assert "No preset applied" in r.stdout and "Applied preset" not in r.stdout
        assert (none / "README.md").exists()
        assert not (none / ".github" / "workflows" / "ci.yml").exists()
        assert not (none / "CODE_OF_CONDUCT.md").exists()

    @pytest.mark.parametrize("value", ["NONE", "None"])
    def test_preset_none_on_the_command_line_in_any_case(self, tmp_path, home, value):
        """`--list-presets` prints the heading NONE, so `--preset NONE` is accepted (#137)."""
        out = tmp_path / "out"
        r = generate(out, home, "--preset", value, "--include-ci", "--export-json")
        assert r.returncode == 0, r.stdout + r.stderr
        assert "No preset applied" in r.stdout
        assert (out / ".github" / "workflows" / "ci.yml").exists()
        assert not (out / "CODE_OF_CONDUCT.md").exists()
        exported = json.loads(r.stdout.split("--- JSON OUTPUT ---", 1)[1])
        assert exported["preset"] == "none"

    def test_export_json_reports_null_when_no_preset_is_named(self, tmp_path, home):
        r = generate(tmp_path / "out", home, "--quiet", "--export-json")
        assert r.returncode == 0, r.stdout + r.stderr
        assert json.loads(r.stdout.split("--- JSON OUTPUT ---", 1)[1])["preset"] is None

    _HINT = "To start from the recommended preset instead, use --preset standard."

    def test_leaving_preset_out_says_so_and_names_the_recommended_preset(self, tmp_path, home):
        """A user who expected standard to apply by itself learns that it didn't (#168)."""
        r = generate(tmp_path / "out", home)
        assert r.returncode == 0, r.stdout + r.stderr
        lines = r.stdout.splitlines()
        assert "No preset applied: core files plus the --include-* flags or --all given." in lines
        assert self._HINT in lines
        # Printed before any file is written.
        assert lines.index(self._HINT) < next(
            i for i, line in enumerate(lines) if "Generated:" in line)

    @pytest.mark.parametrize("extra", [("--preset", "none"), ("--preset", "standard"),
                                       ("--quiet",)])
    def test_hint_only_when_preset_is_left_out(self, tmp_path, home, extra):
        """--preset none is a choice, a named preset applies, and --quiet prints neither."""
        r = generate(tmp_path / "out", home, *extra)
        assert r.returncode == 0, r.stdout + r.stderr
        assert self._HINT not in r.stdout

    @pytest.mark.parametrize("value", ["none", "NONE"])
    def test_no_hint_for_preset_none_in_config_file(self, tmp_path, home, value):
        """`"preset": "none"` in the config file is a choice too."""
        r = generate(tmp_path / "out", home, "--config", self._config(tmp_path, value))
        assert r.returncode == 0, r.stdout + r.stderr
        assert "No preset applied" in r.stdout
        assert self._HINT not in r.stdout

    def test_no_hint_when_the_run_stops_on_missing_arguments(self, tmp_path, home):
        """A run that stops before generating doesn't end with advice about presets."""
        r = run("generate_foundation.py", "--project-name", "Demo", "--non-interactive",
                "--accept-terms", "--output-dir", str(tmp_path / "out"), home=home)
        assert r.returncode == 1, r.stdout + r.stderr
        assert "Missing required arguments" in r.stdout
        assert self._HINT not in r.stdout

    def test_preset_in_config_file_in_any_case(self, tmp_path, home):
        out = tmp_path / "out"
        r = generate(out, home, "--config", self._config(tmp_path, "Standard"))
        assert r.returncode == 0, r.stdout + r.stderr
        assert "Applied preset: standard" in r.stdout
        assert (out / ".github" / "workflows" / "ci.yml").exists()

    def test_invalid_preset_in_config_file_stops_with_the_valid_choices(self, tmp_path, home):
        """A misspelled preset used to be ignored, and only the core files were written."""
        from core.presets import PRESET_CHOICES
        out = tmp_path / "out"
        config = self._config(tmp_path, "standrad")
        r = generate(out, home, "--config", config)
        assert r.returncode == 2, r.stdout + r.stderr
        choices = ", ".join(f"'{choice}'" for choice in PRESET_CHOICES)
        assert r.stderr.strip() == (
            f"Error: Invalid preset 'standrad' in the config file '{config}'. "
            f"Valid choices (in any letter case): {choices}.")
        assert "Traceback" not in r.stderr
        # "Loaded config" would say the file was accepted, just before the error.
        assert "Loaded config" not in r.stdout
        assert not out.exists()

    def test_invalid_preset_in_auto_found_config_file_names_the_file(self, tmp_path, home):
        out, cwd = tmp_path / "out", tmp_path / "cwd"
        cwd.mkdir()
        (cwd / ".foundationrc").write_text('{"preset": 3}', encoding="utf-8")
        r = generate(out, home, cwd=cwd)
        assert r.returncode == 2, r.stdout + r.stderr
        assert ("Error: Invalid preset '3' (a JSON number) in the config file "
                "'.foundationrc'. Valid choices") in r.stderr
        assert "Loaded config" not in r.stdout
        assert not out.exists()

    @pytest.mark.parametrize("value", ["", "  "])
    def test_empty_preset_in_config_file_means_no_preset(self, tmp_path, home, value):
        """`"preset": ""` is unset, as JSON null is, and as it was before #137."""
        out = tmp_path / "out"
        r = generate(out, home, "--config", self._config(tmp_path, value), "--export-json")
        assert r.returncode == 0, r.stdout + r.stderr
        assert "Applied preset" not in r.stdout
        assert "No preset applied" in r.stdout
        assert self._HINT in r.stdout
        assert json.loads(r.stdout.split("--- JSON OUTPUT ---", 1)[1])["preset"] is None
        assert (out / "README.md").exists()
        assert not (out / "CODE_OF_CONDUCT.md").exists()

    def test_list_presets_shows_none(self, home):
        """`none` is listed after the presets, points to standard, and lists the flags (#137)."""
        from core.config import include_option_help
        out = run("generate_foundation.py", "--list-presets", home=home).stdout
        assert re.search(r"^  NONE$", out, re.M)
        none = re.split(r"^  NONE$", out, maxsplit=1, flags=re.M)[1]
        assert re.search(r"Start from 'standard'.*\brecommended\b", none, re.S)
        assert "--include-* flags or --all" in none
        assert "overrides a preset" in none and "set in the config file" in none
        assert "same as leaving" not in none
        listed = re.findall(r"^ +(--[a-z-]+) +\S", none, re.M)
        options = [option for option, _ in include_option_help()]
        assert len(options) > 10 and "--all" in options
        assert sorted(listed) == sorted(options)
        assert listed[0] == "--all"
        # Long help text is wrapped, as the hand-written lines above it are.
        assert max(len(line) for line in none.splitlines() if "--include-" in line
                   or line.startswith(" " * 40)) <= 88


# ---------------------------------------------------------------- plugin safety

PLUGIN_TEMPLATE = '''
from core.plugins import PrinciplePlugin


class Example(PrinciplePlugin):
    PRINCIPLE_ID = "{pid}"
    PRINCIPLE = {{
        "name": "Example {pid}",
        "why": "Demonstrates plugin loading in a test",
        "what": "A principle supplied by a test plugin",
        "risk": "None; this exists only for tests",
    }}
    EDUCATION = """
## Example

This education text exists only to exercise plugin loading in tests. It is long enough to
satisfy the validator and says nothing else of interest.
"""
'''


@pytest.fixture
def plugins_state():
    import core.plugins as plugins
    yield plugins
    plugins.discover_plugins(plugin_dirs=[], reload=True)  # leave no plugins loaded for other tests


class TestPluginSafety:
    def test_current_directory_is_not_searched_by_default(self, plugins_state):
        assert Path.cwd() / "plugins" not in plugins_state.get_plugin_dirs()

    def test_plugin_cannot_replace_a_builtin_by_default(self, tmp_path, plugins_state):
        from core.principles import ALL_PRINCIPLES
        (tmp_path / "shadow.py").write_text(PLUGIN_TEMPLATE.format(pid="security"), encoding="utf-8")
        plugins_state.discover_plugins(plugin_dirs=[tmp_path], reload=True)
        assert plugins_state.get_all_principles()["security"] == ALL_PRINCIPLES["security"]

    def test_same_named_plugin_files_do_not_collide(self, tmp_path, plugins_state):
        for sub, pid in (("a", "plugin-one"), ("b", "plugin-two")):
            d = tmp_path / sub
            d.mkdir()
            (d / "team.py").write_text(PLUGIN_TEMPLATE.format(pid=pid), encoding="utf-8")
        before = {k for k in sys.modules if k.startswith("foundation_plugin_team")}
        plugins_state.discover_plugins(plugin_dirs=[tmp_path / "a", tmp_path / "b"], reload=True)
        ids = set(plugins_state.get_all_principles(include_builtin=False))
        assert {"plugin-one", "plugin-two"} <= ids
        # Each file must get its own module entry; a shared name means the second replaced the first.
        added = {k for k in sys.modules if k.startswith("foundation_plugin_team")} - before
        assert len(added) == 2, f"plugin modules collided: {sorted(added)}"


# ---------------------------------------------------------------- config file failures (#150)

class TestConfigFileFailures:
    """A config file that can't be used stops the run with exit code 2 and writes nothing.

    WHY: These runs used to continue without the file's settings; a broken file found in
         the current directory was skipped without any message.
    """

    @staticmethod
    def _assert_stopped(r, out, home, *expected):
        assert r.returncode == 2, r.stdout + r.stderr
        assert r.stderr.startswith("Error: "), r.stderr
        for text in expected:
            assert text in r.stderr, r.stderr
        assert "Traceback" not in r.stdout + r.stderr
        assert "Loaded config" not in r.stdout
        assert not out.exists(), "files were written before the config error"
        assert not any(home.iterdir()), "the usage log was written before the config error"

    def test_missing_explicit_config_file(self, tmp_path, home):
        out, missing = tmp_path / "out", tmp_path / "missing.json"
        r = generate(out, home, "--preset", "standard", "--config", str(missing))
        self._assert_stopped(r, out, home, f"Config file not found: '{missing}'.")

    def test_explicit_config_file_with_invalid_json(self, tmp_path, home):
        out, config = tmp_path / "out", tmp_path / "broken.json"
        config.write_text('{"preset": "standard",', encoding="utf-8")
        r = generate(out, home, "--config", str(config))
        self._assert_stopped(r, out, home, f"The config file '{config}' is not valid JSON: ")

    def test_explicit_config_file_nested_too_deeply(self, tmp_path, home):
        """The parser's RecursionError used to end the run with a traceback and exit code 1."""
        out, config = tmp_path / "out", tmp_path / "deep.json"
        config.write_text("[" * 100000 + "]" * 100000, encoding="utf-8")
        r = generate(out, home, "--config", str(config))
        self._assert_stopped(r, out, home, f"Cannot read the config file '{config}': its arrays "
                                           "or objects are nested too deeply.")

    @pytest.mark.skipif(not getattr(sys, "get_int_max_str_digits", lambda: 0)(),
                        reason="this Python has no limit on the digits in an integer")
    def test_explicit_config_file_with_an_integer_of_too_many_digits(self, tmp_path, home):
        """The parser's ValueError does not name the file, so the error must."""
        out, config = tmp_path / "out", tmp_path / "big.json"
        config.write_text('{"preset": ' + "9" * (sys.get_int_max_str_digits() + 1) + "}",
                          encoding="utf-8")
        r = generate(out, home, "--config", str(config))
        self._assert_stopped(r, out, home, f"The config file '{config}' holds a number too long to read.")

    @pytest.mark.parametrize("content", [b"", b"  \r\n\t", b"\xef\xbb\xbf"])
    def test_empty_config_file(self, tmp_path, home, content):
        """An empty file used to report "Expecting value: line 1 column 1 (char 0)"."""
        out, cwd = tmp_path / "out", tmp_path / "cwd"
        cwd.mkdir()
        (cwd / ".foundationrc").write_bytes(content)
        r = generate(out, home, cwd=cwd)
        self._assert_stopped(r, out, home, "The config file '.foundationrc' is empty. "
                                           "Write {} in it, or delete it.")
        assert "Expecting value" not in r.stderr

    def test_config_file_with_a_utf8_byte_order_mark_applies(self, tmp_path, home):
        """Some Windows editors start a UTF-8 file with a byte-order mark."""
        out, cwd = tmp_path / "out", tmp_path / "cwd"
        cwd.mkdir()
        (cwd / ".foundationrc").write_bytes(b'\xef\xbb\xbf{"preset": "standard"}')
        r = generate(out, home, cwd=cwd)
        assert r.returncode == 0, r.stdout + r.stderr
        assert "Applied preset: standard" in r.stdout
        assert (out / ".github" / "workflows" / "ci.yml").exists()

    @pytest.mark.parametrize("text,kind", [('["standard"]', "array"), ('"standard"', "string"),
                                           ("7", "number"), ("null", "null")])
    def test_explicit_config_file_that_is_not_a_json_object(self, tmp_path, home, text, kind):
        out, config = tmp_path / "out", tmp_path / "config.json"
        config.write_text(text, encoding="utf-8")
        r = generate(out, home, "--config", str(config))
        self._assert_stopped(r, out, home, f"The config file '{config}' must hold a JSON object",
                             f"it holds a JSON {kind}")

    def test_explicit_config_file_that_is_a_directory(self, tmp_path, home):
        """Opening a directory gives "[Errno 13] Permission denied" on Windows."""
        out, config = tmp_path / "out", tmp_path / "config-dir"
        config.mkdir()
        r = generate(out, home, "--config", str(config))
        self._assert_stopped(r, out, home,
                             f"The config file '{config}' is not a file; it is a directory.")
        assert "Errno" not in r.stderr

    def test_explicit_config_file_that_cannot_be_read(self, tmp_path, home):
        """Bytes that are not UTF-8 can't be read as text, on every platform."""
        out, config = tmp_path / "out", tmp_path / "latin1.json"
        config.write_bytes(b'{"project_name": "caf\xe9"}')
        r = generate(out, home, "--config", str(config))
        self._assert_stopped(r, out, home, f"Cannot read the config file '{config}': ")

    @pytest.mark.parametrize("name", [".foundationrc", ".foundationrc.json", "foundationrc.json"])
    def test_auto_found_config_file_with_invalid_json(self, tmp_path, home, name):
        """This case used to be skipped without a message."""
        out, cwd = tmp_path / "out", tmp_path / "cwd"
        cwd.mkdir()
        (cwd / name).write_text("{ not json", encoding="utf-8")
        r = generate(out, home, cwd=cwd)
        self._assert_stopped(r, out, home, f"The config file '{name}' is not valid JSON: ")

    def test_auto_found_config_file_that_is_not_a_json_object(self, tmp_path, home):
        out, cwd = tmp_path / "out", tmp_path / "cwd"
        cwd.mkdir()
        (cwd / ".foundationrc").write_text("[]", encoding="utf-8")
        r = generate(out, home, cwd=cwd)
        self._assert_stopped(r, out, home,
                             "The config file '.foundationrc' must hold a JSON object",
                             "it holds a JSON array")

    def test_auto_found_config_file_that_is_a_directory(self, tmp_path, home):
        out, cwd = tmp_path / "out", tmp_path / "cwd"
        (cwd / ".foundationrc").mkdir(parents=True)
        r = generate(out, home, cwd=cwd)
        self._assert_stopped(
            r, out, home, "The config file '.foundationrc' is not a file; it is a directory.")
        assert "Errno" not in r.stderr

    @pytest.mark.parametrize("name", [".foundationrc", ".foundationrc.json", "foundationrc.json"])
    def test_auto_found_symlink_with_a_missing_target(self, tmp_path, home, name):
        """`Path.exists()` is False for such a link, so it used to be skipped silently."""
        out, cwd = tmp_path / "out", tmp_path / "cwd"
        cwd.mkdir()
        try:
            os.symlink(cwd / "missing-target", cwd / name)
        except (OSError, NotImplementedError) as error:
            pytest.skip(f"cannot create symbolic links here: {error}")
        r = generate(out, home, cwd=cwd)
        self._assert_stopped(r, out, home, f"Cannot read the config file '{name}': it is a "
                                           "symbolic link, and its target does not exist.")

    def test_broken_auto_found_config_file_is_not_replaced_by_the_next_name(self, tmp_path, home):
        out, cwd = tmp_path / "out", tmp_path / "cwd"
        cwd.mkdir()
        (cwd / ".foundationrc").write_text("{ not json", encoding="utf-8")
        (cwd / "foundationrc.json").write_text('{"preset": "standard"}', encoding="utf-8")
        r = generate(out, home, cwd=cwd)
        self._assert_stopped(r, out, home, "The config file '.foundationrc' is not valid JSON: ")

    def test_no_config_file_still_runs(self, tmp_path, home):
        out, cwd = tmp_path / "out", tmp_path / "cwd"
        cwd.mkdir()
        r = generate(out, home, "--quiet", cwd=cwd)
        assert r.returncode == 0, r.stdout + r.stderr
        assert "Loaded config" not in r.stdout
        assert (out / "README.md").exists()

    def test_valid_auto_found_config_file_still_applies(self, tmp_path, home):
        out, cwd = tmp_path / "out", tmp_path / "cwd"
        cwd.mkdir()
        (cwd / ".foundationrc").write_text('{"preset": "standard"}', encoding="utf-8")
        r = generate(out, home, cwd=cwd)
        assert r.returncode == 0, r.stdout + r.stderr
        assert "Loaded config from: .foundationrc" in r.stdout
        assert "Applied preset: standard" in r.stdout
        assert (out / ".github" / "workflows" / "ci.yml").exists()

    def test_list_commands_do_not_read_the_config_file(self, tmp_path, home):
        """Discovery commands return before the config file is loaded, so they still work."""
        cwd = tmp_path / "cwd"
        cwd.mkdir()
        (cwd / ".foundationrc").write_text("{ not json", encoding="utf-8")
        assert run("generate_foundation.py", "--list-presets", home=home, cwd=cwd).returncode == 0


# ---------------------------------------------------------------- the generator's own folder (#164)

class TestGeneratorFolderRefused:
    """A run whose output directory is the generator's own folder stops before writing.

    WHY: --output-dir defaults to the current directory, and the README leaves a new user
         in the clone. The overwrite check asks whether files may be replaced, not whether
         this is the right place, and --force-overwrite skips it.
    HOW: Each test runs a copy of the generator in a temporary folder, so a broken check
         can never write into this repository.
    """

    @staticmethod
    def _copy(tmp_path):
        import shutil
        copy = tmp_path / "pft-copy"
        shutil.copytree(ROOT / "core", copy / "core",
                        ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy2(ROOT / "generate_foundation.py", copy)
        return copy

    @staticmethod
    def _run_copy(copy, *args, home, cwd=None):
        env = dict(os.environ, PYTHONIOENCODING="utf-8", HOME=str(home), USERPROFILE=str(home))
        return subprocess.run(
            [sys.executable, str(copy / "generate_foundation.py"), "--project-name", "Demo",
             "--author-name", "Example Author", "--non-interactive", "--accept-terms", *args],
            capture_output=True, text=True, encoding="utf-8", errors="replace", env=env,
            cwd=cwd)

    @staticmethod
    def _files(folder):
        return sorted(p.relative_to(folder).as_posix() for p in folder.rglob("*")
                      if "__pycache__" not in p.parts)

    def _assert_refused(self, r, copy, before, home):
        assert r.returncode == 2, r.stdout + r.stderr
        assert r.stderr.startswith("Error: the output directory is the folder that holds "
                                   "the generator"), r.stderr
        assert "--output-dir ../MyProject" in r.stderr
        assert "Traceback" not in r.stdout + r.stderr
        assert "generating ethical project governance" not in r.stdout, "the banner was shown"
        assert "recommended preset" not in r.stdout, "the preset hint was shown (#168)"
        assert self._files(copy) == before, "files were written into the generator's folder"
        assert not any(home.iterdir()), "the usage log was written before the refusal"

    @pytest.mark.parametrize("extra", [(), ("--force-overwrite",)])
    def test_output_dir_naming_the_generator_folder(self, tmp_path, home, extra):
        copy = self._copy(tmp_path)
        before = self._files(copy)
        r = self._run_copy(copy, "--output-dir", str(copy), *extra, home=home)
        self._assert_refused(r, copy, before, home)

    def test_another_spelling_of_the_generator_folder(self, tmp_path, home):
        copy = self._copy(tmp_path)
        before = self._files(copy)
        r = self._run_copy(copy, "--output-dir", str(copy / "core" / ".."), home=home)
        self._assert_refused(r, copy, before, home)

    def test_default_output_dir_inside_the_generator_folder(self, tmp_path, home):
        """No --output-dir, run from the clone: the case the README's Quick Start sets up."""
        copy = self._copy(tmp_path)
        before = self._files(copy)
        r = self._run_copy(copy, home=home, cwd=copy)
        self._assert_refused(r, copy, before, home)

    def test_output_dir_from_a_config_file(self, tmp_path, home):
        copy = self._copy(tmp_path)
        config = tmp_path / "foundationrc.json"
        config.write_text(json.dumps({"output_dir": str(copy)}), encoding="utf-8")
        before = self._files(copy)
        r = self._run_copy(copy, "--config", str(config), home=home)
        self._assert_refused(r, copy, before, home)

    def test_subfolder_of_the_generator_folder_is_allowed(self, tmp_path, home):
        """The dogfooding procedure generates into ./pft-dogfood-output inside the clone."""
        copy = self._copy(tmp_path)
        r = self._run_copy(copy, "--output-dir", "pft-dogfood-output", home=home, cwd=copy)
        assert r.returncode == 0, r.stdout + r.stderr
        assert (copy / "pft-dogfood-output" / "README.md").is_file()

    def test_project_root_above_a_kept_copy_is_allowed(self, tmp_path, home):
        """A project that keeps PFT in tools/pft/ generates into its own root."""
        project = tmp_path / "project"
        copy = self._copy(project / "tools")
        r = self._run_copy(copy, "--output-dir", str(project), home=home)
        assert r.returncode == 0, r.stdout + r.stderr
        assert (project / "README.md").is_file()


# ---------------------------------------------------------------- command-line-only safeguards (#93, #113)

class TestCommandLineOnlySafeguards:
    def test_config_file_cannot_accept_the_agreement(self, tmp_path, home):
        """A .foundationrc that sets accept_terms must not skip the ethical agreement (#93)."""
        out = tmp_path / "out"
        config = tmp_path / "foundationrc.json"
        config.write_text(json.dumps({"project_name": "Demo", "author_name": "Example Author",
                                      "non_interactive": True, "accept_terms": True}), encoding="utf-8")
        r = run("generate_foundation.py", "--config", str(config), "--output-dir", str(out), "--quiet", home=home)
        assert r.returncode == 1
        assert "--accept-terms" in r.stdout + r.stderr
        assert not out.exists() or not any(out.iterdir()), "files were generated without accepting the agreement"

    def test_non_interactive_run_does_not_overwrite_without_force(self, tmp_path, home):
        """Existing files survive a non-interactive rerun unless --force-overwrite is given (#113)."""
        out = tmp_path / "out"
        assert generate(out, home, "--quiet").returncode == 0
        readme = out / "README.md"
        readme.write_text(readme.read_text(encoding="utf-8") + "\nLOCAL-EDIT\n", encoding="utf-8")

        r = generate(out, home, "--quiet")
        assert r.returncode == 1
        assert "--force-overwrite" in r.stdout
        assert "LOCAL-EDIT" in readme.read_text(encoding="utf-8")

        r = generate(out, home, "--quiet", "--force-overwrite")
        assert r.returncode == 0, r.stderr
        assert "LOCAL-EDIT" not in readme.read_text(encoding="utf-8")

    def test_existing_generation_log_alone_does_not_block(self, tmp_path, home):
        """Logs are appended to, so an existing log must not stop a non-interactive run."""
        out = tmp_path / "out"
        out.mkdir()
        (out / "GENERATION_LOG.md").write_text("# Generation Log" + chr(10), encoding="utf-8")
        r = generate(out, home, "--quiet", "--include-generation-log")
        assert r.returncode == 0, r.stdout + r.stderr

    @pytest.mark.parametrize("flags", [[], ["--all"], ["--include-ci", "--include-adr"]])
    def test_overwrite_check_covers_every_generated_file(self, tmp_path, monkeypatch, flags):
        """The files checked before overwriting are exactly the files the run writes (#114)."""
        from core.config import parse_arguments
        from core.generator import EthicalFoundationGenerator
        out = tmp_path / "out"
        monkeypatch.setattr(sys, "argv", ["generate_foundation.py", "--project-name", "Demo",
                                          "--author-name", "Example Author", "--non-interactive",
                                          "--accept-terms", "--quiet", "--output-dir", str(out), *flags])
        generator = EthicalFoundationGenerator(parse_arguments())
        planned = generator.planned_files()
        assert not out.exists(), "planning wrote to the output directory"
        assert generator.generate_foundation()
        assert set(planned) == set(generator.generated_files)
        written = {p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()}
        assert set(planned) == written

    def test_files_the_run_will_not_write_do_not_block_it(self, tmp_path, home):
        """A repository's own CHANGELOG.md must not stop a run that does not generate one (#114)."""
        out = tmp_path / "out"
        out.mkdir()
        (out / "CHANGELOG.md").write_text("# Our own changelog\n", encoding="utf-8")
        r = generate(out, home, "--quiet")
        assert r.returncode == 0, r.stdout + r.stderr
        assert (out / "CHANGELOG.md").read_text(encoding="utf-8") == "# Our own changelog\n"

        r = generate(out, home, "--quiet", "--include-changelog")
        assert r.returncode == 1
        assert "CHANGELOG.md" in r.stdout and "README.md" in r.stdout


# ---------------------------------------------------------------- generated security and CI files (#94, #95, #96)

def _find_bash():
    """Git's bash, or any bash that is not the WSL launcher (which cannot see Windows temp paths)."""
    if os.environ.get("PFT_TEST_BASH"):  # e.g. /bin/bash on macOS, to test bash 3.2
        return os.environ["PFT_TEST_BASH"]
    import shutil
    bash = shutil.which("bash")
    if bash and sys.platform == "win32" and ("system32" in bash.lower() or "windowsapps" in bash.lower()):
        return None
    return bash


BASH = _find_bash()
needs_bash = pytest.mark.skipif(BASH is None or not __import__("shutil").which("git"),
                                reason="needs bash and git")

# One sample per detector, built at run time so this file holds no secret-shaped strings
# (hosting providers' push protection scans for them).
SECRET_SAMPLES = {
    "Private keys (PEM)": "-----BEGIN " + "RSA PRIVATE KEY-----",
    "AWS access key IDs": "AKIA" + "ABCDEFGHIJKLMNOP",
    "AWS secret access keys assigned in code or config": 'aws_secret_access_key = "' + "A1b2" * 10 + '"',
    "Azure storage account keys in connection strings":
        "DefaultEndpointsProtocol=https;AccountName=demo;AccountKey=" + "A" * 86 + "==",
    "Google API keys": "AIza" + "B" * 35,
    "Google Cloud service account key files": '{"type": "service_account", "project_id": "demo"}',
    "GitHub tokens": "gh" + "p_" + "C" * 36,
    "OpenAI-style API keys (sk-...)": "s" + "k-" + "D" * 24,
    "JSON Web Tokens (JWTs)": "eyJ" + "hbGciOiJIUzI1NiJ9" + ".eyJ" + "zdWIiOiIxIn0" + ".c2lnbmF0dXJl",
    "Database connection strings that include a password":
        "postgres://" + "app:" + "hunter2pass" + "@db.example.com/app",
    "Quoted API keys, secrets, tokens and passwords assigned in code or config":
        'password = "' + "correct-horse" + '"',
}


def _git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True)


def _run_hook(repo):
    return subprocess.run([BASH, ".hooks/detect-secrets.sh"], cwd=repo, capture_output=True,
                          text=True, encoding="utf-8", errors="replace")


@pytest.fixture
def generated_repo(tmp_path, home):
    """A fully generated project in a new git repository, with everything staged.

    `--preset enterprise --all` writes every file the generator can: --all turns on each
    file-generating argument, and the preset adds docs/PRINCIPLES.md, which only a preset
    that lists education-only principles writes (ADR 0012).
    """
    repo = tmp_path / "repo"
    assert generate(repo, home, "--quiet", "--preset", "enterprise", "--all",
                    "--include-generation-log").returncode == 0
    for path in ("docs/PRINCIPLES.md", "GLOSSARY.md", "MAINTAINERS.md", "SCAFFOLD_MANIFEST.md"):
        assert (repo / path).exists(), path
    _git(repo, "init", "-q")
    _git(repo, "add", "-A")
    return repo


@pytest.fixture
def hook_repo(tmp_path):
    """A new git repository holding only the generated hook, staged."""
    from core.templates.advanced import generate_detect_secrets_script
    repo = tmp_path / "hook-repo"
    (repo / ".hooks").mkdir(parents=True)
    (repo / ".hooks" / "detect-secrets.sh").write_text(generate_detect_secrets_script(),
                                                       encoding="utf-8", newline="\n")
    _git(repo, "init", "-q")
    _git(repo, "add", "-A")
    return repo


class TestGeneratedSecretsHook:
    def test_every_detector_has_a_sample(self):
        from core.utils import SECRET_DETECTORS
        assert set(SECRET_SAMPLES) == {description for description, _ in SECRET_DETECTORS}

    def test_documented_patterns_match_their_samples(self):
        """Python check of the same patterns the hook uses with grep -iE."""
        from core.utils import SECRET_DETECTORS
        for description, pattern in SECRET_DETECTORS:
            assert re.search(pattern, SECRET_SAMPLES[description], re.IGNORECASE), description

    @needs_bash
    def test_hook_passes_on_freshly_generated_files(self, generated_repo):
        """The hook must not block committing the files PFT just generated, itself included (#94)."""
        r = _run_hook(generated_repo)
        assert r.returncode == 0, r.stdout + r.stderr

    @needs_bash
    @pytest.mark.parametrize("description", sorted(SECRET_SAMPLES))
    def test_hook_detects_each_documented_secret_type(self, hook_repo, description):
        """Every type SECURITY.md lists is caught, in a staged file whose name has a space (#94)."""
        sample = hook_repo / "app config.txt"
        sample.write_text(f"setting\n{SECRET_SAMPLES[description]}\n", encoding="utf-8")
        _git(hook_repo, "add", "app config.txt")
        r = _run_hook(hook_repo)
        assert r.returncode == 1, f"{description} not detected:\n{r.stdout}{r.stderr}"
        assert "app config.txt" in r.stdout

    @needs_bash
    def test_hook_scans_the_staged_version(self, hook_repo):
        """A secret removed from the working copy but still staged is still caught."""
        sample = hook_repo / "settings.txt"
        sample.write_text(SECRET_SAMPLES["GitHub tokens"] + "\n", encoding="utf-8")
        _git(hook_repo, "add", "settings.txt")
        sample.write_text("cleaned\n", encoding="utf-8")
        r = _run_hook(hook_repo)
        assert r.returncode == 1
        assert "settings.txt" in r.stdout

    @needs_bash
    def test_hook_scans_renamed_files(self, hook_repo):
        """A secret added while renaming a file must not slip through as a rename."""
        original = hook_repo / "notes.txt"
        original.write_text("".join(f"line {i}\n" for i in range(40)), encoding="utf-8")
        _git(hook_repo, "add", "notes.txt")
        _git(hook_repo, "-c", "user.name=Example", "-c", "user.email=user@example.com",
             "commit", "-q", "--no-verify", "-m", "initial")
        _git(hook_repo, "mv", "notes.txt", "renamed.txt")
        with open(hook_repo / "renamed.txt", "a", encoding="utf-8") as f:
            f.write(SECRET_SAMPLES["AWS access key IDs"] + "\n")
        _git(hook_repo, "add", "renamed.txt")
        assert "R" in _git(hook_repo, "diff", "--cached", "--name-status").stdout
        assert _run_hook(hook_repo).returncode == 1

    @needs_bash
    def test_hook_ignores_common_harmless_lines(self, hook_repo):
        """Lines that look like secrets only by accident should not block a commit."""
        (hook_repo / "harmless.txt").write_text("\n".join([
            "See the risk-assessment-framework-overview and disk-usage-monitoring-service docs.",
            '"node_modules/@scope/task-runner-configuration-helper": {',
            "class AsiaPacificRegionalSettings:",
            'password = "${DB_PASSWORD}"',
            'token: "<your token>"',
        ]) + "\n", encoding="utf-8")
        _git(hook_repo, "add", "harmless.txt")
        r = _run_hook(hook_repo)
        assert r.returncode == 0, r.stdout

    @needs_bash
    def test_hook_says_when_nothing_is_staged(self, tmp_path):
        """With nothing staged (e.g. pre-commit run --all-files), it must not claim a clean scan."""
        from core.templates.advanced import generate_detect_secrets_script
        repo = tmp_path / "empty"
        (repo / ".hooks").mkdir(parents=True)
        (repo / ".hooks" / "detect-secrets.sh").write_text(generate_detect_secrets_script(),
                                                           encoding="utf-8", newline="\n")
        _git(repo, "init", "-q")
        r = _run_hook(repo)
        assert r.returncode == 0
        assert "No staged files to scan" in r.stdout and "No secrets detected" not in r.stdout

    @needs_bash
    def test_hook_prints_no_raw_color_codes(self, hook_repo):
        """Color codes were printed literally as \\033[...; output that is not a terminal has none."""
        r = _run_hook(hook_repo)
        assert "\\033" not in r.stdout and "\x1b" not in r.stdout


class TestGeneratedSecurityPolicy:
    def test_claims_match_the_hook_when_it_is_generated(self, tmp_path, home):
        from core.utils import SECRET_DETECTORS
        out = tmp_path / "out"
        assert generate(out, home, "--quiet", "--include-enhanced-security",
                        "--include-secrets-detection").returncode == 0
        policy = (out / "SECURITY.md").read_text(encoding="utf-8")
        for description, _ in SECRET_DETECTORS:
            assert f"- {description}" in policy
        assert "Cloud service credentials (AWS, Azure, GCP)" not in policy

    def test_no_detection_claims_without_the_hook(self, tmp_path, home):
        """Enhanced security alone must not say a hook protects the project (#94)."""
        out = tmp_path / "out"
        assert generate(out, home, "--quiet", "--include-enhanced-security").returncode == 0
        assert not (out / ".hooks").exists()
        policy = (out / "SECURITY.md").read_text(encoding="utf-8")
        assert "Secrets Management" in policy
        assert "pre-commit hook" not in policy and "What the Hook Detects" not in policy

    def test_all_writes_security_policy_once(self, tmp_path, home):
        """--all wrote the basic and then the enhanced SECURITY.md to the same path (#95)."""
        out = tmp_path / "out"
        r = generate(out, home, "--all", "--export-json")
        assert r.returncode == 0, r.stderr
        files = json.loads(r.stdout.split("--- JSON OUTPUT ---", 1)[1])["files_generated"]
        assert files.count("SECURITY.md") == 1
        assert len(files) == len(set(files)), "a file was written twice"
        assert "Reporting a Vulnerability" in (out / "SECURITY.md").read_text(encoding="utf-8")


class TestGeneratedCiWorkflow:
    @staticmethod
    def _code_lines():
        from core.templates.github import generate_ci_workflow_content
        return [l for l in generate_ci_workflow_content().splitlines() if not l.lstrip().startswith("#")]

    def test_no_check_can_pass_when_it_fails(self):
        """continue-on-error kept the run green when lint, test or build failed (#96)."""
        assert not [l for l in self._code_lines() if "continue-on-error" in l]

    def test_unconfigured_workflow_fails_and_says_why(self):
        """Until the placeholder step is replaced, the run fails instead of passing with no checks."""
        code = "\n".join(self._code_lines())
        step = code.split("- name: Run checks", 1)[1]
        assert "::error::" in step and "exit 1" in step
        assert "examples are in the comments above the step" in step
        assert "npm" not in code, "a language-specific command runs by default"

    def test_generation_warns_that_ci_fails_until_configured(self, tmp_path, home):
        """The first sign must not be a failing check after the first push, even with --quiet."""
        r = generate(tmp_path / "with-ci", home, "--quiet", "--include-ci")
        assert r.returncode == 0, r.stderr
        assert "ci.yml fails until you replace its 'Run checks' step" in r.stdout

        r = generate(tmp_path / "without-ci", home, "--quiet")
        assert r.returncode == 0, r.stderr
        assert "Run checks" not in r.stdout

    def test_workflow_is_valid_yaml(self):
        yaml = pytest.importorskip("yaml")
        from core.templates.github import generate_ci_workflow_content
        steps = yaml.safe_load(generate_ci_workflow_content())["jobs"]["build"]["steps"]
        assert [s.get("name") for s in steps] == ["Checkout code", "Run checks"]


# ---------------------------------------------------------------- manifest, translation YAML, log backups (#103, #104, #105)

class TestScaffoldManifest:
    def _manifest(self, out, home, *flags):
        r = generate(out, home, "--quiet", "--include-manifest", *flags)
        assert r.returncode == 0, r.stdout + r.stderr
        return (out / "SCAFFOLD_MANIFEST.md").read_text(encoding="utf-8")

    def test_without_a_preset_it_suggests_the_options_used(self, tmp_path, home):
        """With no preset, the manifest suggested `--preset None`, which the command rejects (#103)."""
        manifest = self._manifest(tmp_path / "out", home, "--include-ci")
        assert "--preset None" not in manifest
        assert "None (individual options)" in manifest
        assert "python generate_foundation.py --include-ci --include-manifest --output-dir" in manifest

    def test_suggested_command_runs(self, tmp_path, home):
        manifest = self._manifest(tmp_path / "out", home, "--include-ci")
        line = next(l.strip() for l in manifest.splitlines()
                    if l.strip().startswith("python generate_foundation.py --include"))
        args = line.split()[2:]
        args[args.index("--output-dir") + 1] = str(tmp_path / "again")
        r = generate(tmp_path / "unused", home, "--quiet", *args)
        assert r.returncode == 0, r.stdout + r.stderr
        assert (tmp_path / "again" / ".github" / "workflows" / "ci.yml").exists()

    def test_with_a_preset_it_suggests_the_preset(self, tmp_path, home):
        manifest = self._manifest(tmp_path / "out", home, "--preset", "standard")
        assert "python generate_foundation.py --preset standard --include-manifest --output-dir" in manifest

    def test_with_a_preset_it_keeps_flags_the_preset_does_not_set(self, tmp_path, home):
        """Presets do not set the glossary flag, so dropping it would not reproduce the run."""
        manifest = self._manifest(tmp_path / "out", home, "--preset", "minimal", "--include-glossary")
        assert ("python generate_foundation.py --preset minimal --include-glossary "
                "--include-manifest --output-dir") in manifest

    def test_with_a_preset_it_keeps_flags_the_preset_turns_off(self, tmp_path, home):
        """Standard leaves ADR off; the flag adds it, so the manifest has to keep it."""
        manifest = self._manifest(tmp_path / "out", home, "--preset", "standard", "--include-adr")
        assert ("python generate_foundation.py --preset standard --include-adr "
                "--include-manifest --output-dir") in manifest

    def test_with_preset_none_it_names_it_and_keeps_the_flags(self, tmp_path, home):
        """`--preset none` is named, and its regenerate command keeps it (#137)."""
        manifest = self._manifest(tmp_path / "out", home, "--preset", "none", "--include-ci")
        assert "| **Preset Used** | none (no preset" in manifest
        line = next(l.strip() for l in manifest.splitlines()
                    if l.strip().startswith("python generate_foundation.py --preset none"))
        assert line.startswith("python generate_foundation.py --preset none --include-ci "
                               "--include-manifest --output-dir")
        args = line.split()[2:]
        args[args.index("--output-dir") + 1] = str(tmp_path / "again")
        r = generate(tmp_path / "unused", home, "--quiet", *args)
        assert r.returncode == 0, r.stdout + r.stderr
        assert (tmp_path / "again" / ".github" / "workflows" / "ci.yml").exists()
        assert not (tmp_path / "again" / "CODE_OF_CONDUCT.md").exists()

    def test_with_all_it_suggests_all(self, tmp_path, home):
        manifest = self._manifest(tmp_path / "out", home, "--all")
        assert "python generate_foundation.py --all --include-manifest --output-dir" in manifest

    def test_guides_section_says_why_it_is_empty(self, tmp_path, home):
        """It listed no guides with no explanation (#103); guides are not generated yet (#101)."""
        manifest = self._manifest(tmp_path / "out", home)
        guides = manifest.split("## Guides Included", 1)[1].split("---", 1)[0]
        assert "not generated into projects yet" in guides and "--list-guides" in guides


class TestTranslationYaml:
    AWKWARD = {
        "yes": "no", "On": "off", "anchor": "*a", "at": "@user", "quote": 'say "hi"',
        "backslash": "back\\slash", "colon": "a: b", "hash": "x # y", "empty": "",
        "unicode": "ação", "number": 3, "flag": True, "1st": "first", "two words": "x",
        "nested": {"null": "~", "inner": {}},
        "breaks": "a b c\x85d\x7fe",
    }

    def test_awkward_values_are_quoted(self):
        """Checked without PyYAML, so it runs wherever the suite runs (#104)."""
        from core.internationalization import _dict_to_yaml
        out = _dict_to_yaml({"yes": "no", "anchor": "*a", "quote": 'a"b', "plain": "x",
                             "separator": "a b"}).splitlines()
        assert out == ['"yes": "no"', 'anchor: "*a"', 'quote: "a\\"b"', 'plain: "x"',
                       'separator: "a\\u2028b"']

    def test_awkward_values_load_back_unchanged(self):
        """Values and keys YAML would misread (#104) round-trip exactly."""
        yaml = pytest.importorskip("yaml")
        from core.internationalization import _dict_to_yaml
        assert yaml.safe_load(_dict_to_yaml(self.AWKWARD)) == self.AWKWARD

    def test_every_locale_matches_its_json_template(self):
        yaml = pytest.importorskip("yaml")
        from core.internationalization import ALL_LOCALES, generate_translation_template
        for locale in ALL_LOCALES:
            from_yaml = yaml.safe_load(generate_translation_template(locale, format="yaml"))
            from_json = json.loads(generate_translation_template(locale, format="json"))
            assert from_yaml == from_json, locale

    def test_generated_by_names_the_current_version(self):
        """`generated_by` was hard-coded to v3.6.0 (#104)."""
        from core.internationalization import generate_translation_template
        from core.utils import SCRIPT_VERSION
        metadata = json.loads(generate_translation_template("en"))["_metadata"]
        assert metadata["generated_by"] == f"Project Foundation Template v{SCRIPT_VERSION}"


class TestGenerationLogBackups:
    def test_force_overwrite_keeps_the_old_log(self, tmp_path):
        """--force-overwrite replaced the log without a backup (#105)."""
        from core.generation_log import write_generation_log
        log = tmp_path / "GENERATION_LOG.md"
        log.write_text("# Generation Log\n\nOUR NOTES\n", encoding="utf-8")
        _, ok = write_generation_log(tmp_path, "Demo", ["README.md"], log_format="md",
                                     interactive=False, force_overwrite=True)
        assert ok
        assert "OUR NOTES" not in log.read_text(encoding="utf-8")
        assert "OUR NOTES" in (tmp_path / "GENERATION_LOG.md.bak").read_text(encoding="utf-8")

    def test_interactive_overwrite_keeps_the_old_log(self, tmp_path, monkeypatch):
        """Choosing "overwrite" at the prompt also keeps a backup."""
        from core.generation_log import write_generation_log
        log = tmp_path / "GENERATION_LOG.md"
        log.write_text("# Generation Log\n\nOUR NOTES\n", encoding="utf-8")
        answers = iter(["o", "y"])
        monkeypatch.setattr("builtins.input", lambda prompt="": next(answers))
        _, ok = write_generation_log(tmp_path, "Demo", ["README.md"], log_format="md", interactive=True)
        assert ok
        assert "OUR NOTES" in (tmp_path / "GENERATION_LOG.md.bak").read_text(encoding="utf-8")

    def test_backups_never_replace_earlier_backups(self, tmp_path):
        """A second replacement wrote over the first `.bak` (#105)."""
        from core.generation_log import write_generation_log
        log = tmp_path / "GENERATION_LOG.json"
        for content in ("{ first", "{ second"):
            log.write_text(content, encoding="utf-8")
            _, ok = write_generation_log(tmp_path, "Demo", ["README.md"], log_format="json",
                                         log_to=str(log), interactive=False)
            assert ok
        assert (tmp_path / "GENERATION_LOG.json.bak").read_text(encoding="utf-8") == "{ first"
        assert (tmp_path / "GENERATION_LOG.json.bak.1").read_text(encoding="utf-8") == "{ second"

    def test_force_overwrite_from_the_command_line_keeps_the_old_log(self, tmp_path, home):
        out = tmp_path / "out"
        assert generate(out, home, "--quiet", "--include-generation-log").returncode == 0
        first = (out / "GENERATION_LOG.md").read_text(encoding="utf-8")
        r = generate(out, home, "--quiet", "--include-generation-log", "--force-overwrite")
        assert r.returncode == 0, r.stdout + r.stderr
        assert (out / "GENERATION_LOG.md.bak").read_text(encoding="utf-8") == first
        assert "GENERATION_LOG.md.bak" in r.stdout
