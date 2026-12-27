"""
Documentation consistency tests.

WHAT: The mechanical part of the documentation check before each release (#153): links between
      the repository's own Markdown files resolve, the issue and PR templates use full addresses,
      and the documents that state the current version agree with core/utils.py.
WHY: Drift between the docs and the code builds up between releases when no single PR causes it.
     A test can't tell whether a sentence is still true or clear; that is left to the reviewers'
     read before each release (CONTRIBUTING.md, Before a Release). It can catch a renamed file,
     a changed heading, or a version number left behind.
HOW: Reads the Markdown files that git tracks. Links are read outside fenced code blocks and
     inline code; version and date values outside fenced code blocks. Links to other sites
     (http, https, mailto) are not checked: that needs network access, and the reviewers' read
     covers them. Not handled: indented code blocks and raw HTML other than href and src.

Run with: pytest tests/test_docs_consistency.py -v
"""

import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.utils import EXPIRATION_DATE, SCRIPT_VERSION  # noqa: E402


def tracked_markdown():
    """Markdown files that git tracks, so local scratch files are never checked."""
    try:
        out = subprocess.run(["git", "-c", "core.quotepath=false", "ls-files", "-z", "*.md"],
                             cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                             check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("git is not available to list the tracked Markdown files")
    return [ROOT / p for p in out.split("\0") if p and (ROOT / p).exists()]


FENCE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
INLINE_CODE = re.compile(r"`[^`\n]*`")


def lines_outside_fences(path):
    """(line number, text) for each line outside fenced code blocks.

    A fence closes only on the same character, at least as long as the one that opened it, so
    a ``` line inside a ~~~ block stays code.
    """
    fence = None
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        m = FENCE.match(line)
        if fence is None and m:
            fence = m.group(1)
            continue
        if fence is not None:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) \
                    and not line.strip()[len(m.group(1)):].strip():
                fence = None
            continue
        yield n, line


# ---------------------------------------------------------------- links

TARGET = r"(?:<([^>\n]+)>|((?:[^()\s]|\([^()\s]*\))+))"    # <with spaces> or one level of (...)
LINK = re.compile(r"\]\(\s*" + TARGET + r"(?:\s+\"[^\"]*\")?\s*\)")
REF_DEF = re.compile(r"^\s{0,3}\[[^\]]+\]:\s+<?([^\s>]+)>?(?:\s|$)")
HTML_LINK = re.compile(r"""\b(?:href|src)=["']([^"']+)["']""", re.I)
EXTERNAL = re.compile(r"^[a-z][a-z0-9+.-]*:", re.I)        # http:, https:, mailto:, ...
HTML_ID = re.compile(r"""<a\s+(?:name|id)=["']([^"']+)["']""", re.I)
ATX = re.compile(r"^\s{0,3}#{1,6}\s+(.*?)(?:\s+#+)?\s*$")
SETEXT = re.compile(r"^\s{0,3}(=+|-+)\s*$")


def github_slug(heading):
    """The anchor GitHub gives a heading: lower case, punctuation dropped, spaces to hyphens.

    Text inside backticks is kept, as GitHub keeps it; only the backticks go.
    """
    text = re.sub(r"<[^>]+>", "", heading)                    # inline HTML
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)   # links keep their text
    text = text.strip().lower()
    text = re.sub(r"[^\w\- ]", "", text)                      # \w keeps letters in any script
    return text.replace(" ", "-")


def link_targets(line):
    prose = INLINE_CODE.sub("", line)
    targets = [a or b for a, b in LINK.findall(prose)]
    targets += HTML_LINK.findall(prose)
    ref = REF_DEF.match(prose)
    if ref:
        targets.append(ref.group(1))
    return targets


def headings(path):
    """Heading texts: ATX (# Title), setext (Title over === or ---), also inside blockquotes."""
    previous = ""
    for _, line in lines_outside_fences(path):
        line = re.sub(r"^(\s*>)+\s?", "", line)
        m = ATX.match(line)
        if m:
            yield m.group(1)
        elif SETEXT.match(line) and previous.strip() and \
                not re.match(r"^\s*([-*+|>#]|\d+[.)])", previous):
            yield previous.strip()
        previous = "" if m else line


def anchors(path, _cache={}):
    if path not in _cache:
        found, seen = set(), {}
        for heading in headings(path):
            slug = github_slug(heading)
            count = seen.get(slug, 0)
            seen[slug] = count + 1
            found.add(slug if count == 0 else f"{slug}-{count}")
        for _, line in lines_outside_fences(path):
            found.update(HTML_ID.findall(line))
        _cache[path] = found
    return _cache[path]


def exists_exactly(root, relative):
    """Whether `relative` names a file or folder under `root`, with letter case as written.

    Windows and macOS ignore case, but GitHub and Linux don't, so a link that only differs in
    case would pass locally and break on the site.
    """
    here = root
    for part in relative.parts:
        if part == "..":
            here = here.parent
            continue
        if part == "." or not part:
            continue
        if not here.is_dir() or part not in os.listdir(here):
            return False
        here = here / part
    return True


def broken_links(path, root=ROOT):
    problems = []
    for n, line in lines_outside_fences(path):
        for target in link_targets(line):
            if EXTERNAL.match(target) or target.startswith("//"):
                continue
            file_part, _, fragment = target.partition("#")
            file_part = unquote(file_part.split("?", 1)[0])
            where = f"{path.relative_to(root).as_posix()}:{n}: {target}"
            if "\\" in file_part:
                problems.append(f"{where} (use / in paths; GitHub and Linux don't read \\)")
                continue
            if not file_part:
                dest = path
            else:
                base = root if file_part.startswith("/") else path.parent
                relative = Path(os.path.relpath(base, root)) / file_part.lstrip("/")
                dest = (root / relative).resolve()
                if not dest.is_relative_to(root.resolve()):
                    problems.append(f"{where} (outside the repository)")
                    continue
                if not exists_exactly(root, relative):
                    problems.append(f"{where} (no such file)")
                    continue
            if fragment and dest.suffix.lower() == ".md" and \
                    unquote(fragment).lower() not in anchors(dest):
                problems.append(f"{where} (no heading with this anchor)")
    return problems


# Files whose text GitHub copies into an issue or PR body, where a relative link resolves
# against the issue's or PR's own address and so points nowhere.
BODY_TEMPLATES = re.compile(r"^\.github/(ISSUE_TEMPLATE/|PULL_REQUEST_TEMPLATE)", re.I)


class TestInternalLinks:
    def test_slug_matches_github(self):
        assert github_slug("9. After the Merge") == "9-after-the-merge"
        assert github_slug("Sources and Claims") == "sources-and-claims"
        assert github_slug("Principle Zero: \"Do No Harm\"") == "principle-zero-do-no-harm"
        assert github_slug("[ETHICS.md](ETHICS.md) review") == "ethicsmd-review"
        assert github_slug("Generator Flag (`--ethical-tier`)") == "generator-flag---ethical-tier"
        assert github_slug("Use `x_y` here") == "use-x_y-here"

    def test_every_relative_link_resolves(self):
        problems = [p for path in tracked_markdown() for p in broken_links(path)]
        assert not problems, "Broken links:\n" + "\n".join(problems)

    def test_issue_and_pr_templates_use_full_addresses(self):
        problems = []
        for path in tracked_markdown():
            rel = path.relative_to(ROOT).as_posix()
            if not BODY_TEMPLATES.match(rel):
                continue
            for n, line in lines_outside_fences(path):
                for target in link_targets(line):
                    if not EXTERNAL.match(target) and not target.startswith("#"):
                        problems.append(f"{rel}:{n}: {target}")
        assert not problems, ("Relative links in issue or PR templates point nowhere once "
                              "copied into an issue or PR; use the full address:\n"
                              + "\n".join(problems))

    def test_the_check_catches_what_it_should(self, tmp_path):
        """Guards the check itself, with good links that must pass and bad ones that must fail."""
        (tmp_path / "sub").mkdir()
        (tmp_path / "Top.md").write_text("Setext Title\n===\n", encoding="utf-8")
        (tmp_path / "sub" / "f(1).md").write_text("# x\n", encoding="utf-8")
        doc = tmp_path / "sub" / "doc.md"
        doc.write_text(
            "# Title\n"
            "## Use `x_y` here\n"
            "> ## Quoted\n"
            "## Title\n"
            "\n"
            "[ok1](#title) [ok2](#title-1) [ok3](#use-x_y-here) [ok4](#quoted)\n"
            "[ok5](../Top.md#setext-title) [ok6](/Top.md) [ok7](f(1).md) [ok8](<f(1).md>)\n"
            "[ok9](doc.md?plain=1) [ok10](https://example.com/x) <a href=\"../Top.md\">ok11</a>\n"
            "[bad1](missing.md) [bad2](#nope) [bad3](../top.md) [bad4](/sub/../../x.md) [bad5](..\\Top.md)\n"
            "<img src=\"gone.png\"> `[code](ignored.md)`\n"
            "~~~\n```\n[in fence](also-ignored.md)\n~~~\n",
            encoding="utf-8")
        found = broken_links(doc, root=tmp_path)
        assert found == [
            "sub/doc.md:9: missing.md (no such file)",
            "sub/doc.md:9: #nope (no heading with this anchor)",
            "sub/doc.md:9: ../top.md (no such file)",
            "sub/doc.md:9: /sub/../../x.md (outside the repository)",
            "sub/doc.md:9: ..\\Top.md (use / in paths; GitHub and Linux don't read \\)",
            "sub/doc.md:10: gone.png (no such file)",
        ]


# ---------------------------------------------------------------- version and expiration date

def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def stated(name, pattern, where):
    """The version a document states at `pattern`, failing clearly if the statement is gone."""
    match = re.search(pattern, read(name), re.M)
    assert match, f"{name}: {where} not found; update this test if it moved"
    return match.group(1)


class TestCurrentVersionStatements:
    """Each place that states the current version must match SCRIPT_VERSION.

    The release PR changes SCRIPT_VERSION, dates the CHANGELOG entry, and updates these
    statements together (CONTRIBUTING.md, Before a Release), so they agree on every commit.
    """

    @pytest.mark.parametrize("name, pattern, where, expected", [
        ("CHANGELOG.md", r"^## \[(\d[^\]]*)\] - \d{4}-\d{2}-\d{2}", "newest dated release", None),
        ("README.md", r"^\*\*Version\*\*: (\S+)", "the **Version** footer", None),
        ("README.md", r"^## Version History\n(?:.*\n)*?\| v(\S+) \|", "Version History top row",
         None),
        ("CLAUDE.md", r"^- \*\*Current\*\*: v(\S+)", "Version Information, **Current**", None),
        ("SECURITY.md", r"^\| (\S+)\s*\| Yes\s*\| Current release", "Supported Versions row",
         "major.minor.x"),
    ])
    def test_matches_script_version(self, name, pattern, where, expected):
        want = SCRIPT_VERSION
        if expected == "major.minor.x":
            want = ".".join(SCRIPT_VERSION.split(".")[:2]) + ".x"
        found = stated(name, pattern, where)
        assert found == want, f"{name}, {where}: {found}; core/utils.py gives {want}"


VERSION_LABEL = re.compile(r"\bv?(\d+\.\d+\.\d+(?:-[\w.]+)?)\b")
VERSION_VALUE = re.compile(r"SCRIPT_VERSION = \"(\d[^\"]*)\"")  # not placeholders like "..."
DATE_VALUE = re.compile(r"date\(\s*(\d{4}),\s*(\d{1,2}),\s*(\d{1,2})\s*\)")


def stated_values(path):
    """(line, kind, value, label) for each SCRIPT_VERSION or date(...) value written in prose.

    `label` is the version named nearest the value in the same paragraph, which says which
    release the value describes ("`date(2027, 5, 1)` in v3.7.0"); None if the paragraph names
    none. Values in fenced code are samples and are skipped. Only these two code forms are
    found: a date written in words or as 2027-05-01 is left to the reviewers' read.
    """
    paragraph, results = [], []

    def flush():
        if not paragraph:
            return
        text = "\n".join(line for _, line in paragraph)
        starts = [0]
        for _, line in paragraph:
            starts.append(starts[-1] + len(line) + 1)
        # Blank out the values themselves, so "3.7.0" inside SCRIPT_VERSION = "3.7.0" is not
        # taken for a label; positions stay the same.
        masked = VERSION_VALUE.sub(lambda m: " " * len(m.group(0)), text)
        labels = [(m.start(), m.group(1)) for m in VERSION_LABEL.finditer(masked)]
        for kind, pattern in (("SCRIPT_VERSION", VERSION_VALUE), ("EXPIRATION_DATE", DATE_VALUE)):
            for m in pattern.finditer(text):
                value = m.group(1) if kind == "SCRIPT_VERSION" else \
                    "%04d-%02d-%02d" % tuple(int(g) for g in m.groups())
                label = min(labels, key=lambda lab: abs(lab[0] - m.start()))[1] if labels \
                    else None
                line_no = paragraph[max(i for i, s in enumerate(starts[:-1]) if s <= m.start())][0]
                results.append((line_no, kind, value, label))
        paragraph.clear()

    for n, line in lines_outside_fences(path):
        if line.strip():
            paragraph.append((n, line))
        else:
            flush()
    flush()
    return results


class TestStatedValues:
    def test_values_for_the_current_version_match_the_code(self):
        """A value tied to the current version, or to none, must be the code's value.

        Values tied to an older version ("the sample shows v2.6.0") are history and are left
        alone; CHANGELOG.md is history throughout.
        """
        current = {"SCRIPT_VERSION": SCRIPT_VERSION, "EXPIRATION_DATE": EXPIRATION_DATE.isoformat()}
        problems = []
        for path in tracked_markdown():
            if path.name == "CHANGELOG.md":
                continue
            for n, kind, value, label in stated_values(path):
                if label in (None, SCRIPT_VERSION) and value != current[kind]:
                    problems.append(f"{path.relative_to(ROOT).as_posix()}:{n}: {kind} {value}, "
                                    f"code has {current[kind]}")
        assert not problems, "\n".join(problems)

    def test_label_is_the_nearest_version(self, tmp_path):
        doc = tmp_path / "doc.md"
        doc.write_text("Since v2.6.0 the date has moved; it is now `date(2026,1,1)` in v3.7.0.\n\n"
                       "In v3.7.0, `SCRIPT_VERSION = \"3.7.0\"`.\n\n"
                       "No label: `date(2027, 5, 1)`.\n\n"
                       "```\nEXPIRATION_DATE = date(2020, 1, 1)\n```\n", encoding="utf-8")
        assert stated_values(doc) == [
            (1, "EXPIRATION_DATE", "2026-01-01", "3.7.0"),
            (3, "SCRIPT_VERSION", "3.7.0", "3.7.0"),
            (5, "EXPIRATION_DATE", "2027-05-01", None),
        ]
