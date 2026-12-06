"""CV-01: the calendar version (scripts/calver.sh) and where the app shows it."""
import importlib
import os
import shutil
import subprocess
from pathlib import Path

import pytest
from jinja2 import Environment, FileSystemLoader

# v2/ is found from this file, not from the repo root: v2/tools/test312.sh copies v2/ to /app
# and puts scripts/ and docs/work-orders/ beside it (as it does for legacy/backend).
V2 = Path(__file__).resolve().parents[1]
REPO = V2.parent
CALVER = REPO / "scripts" / "calver.sh"

needs_git = pytest.mark.skipif(shutil.which("git") is None, reason="git not installed")


def _git(repo, *args, date=None):
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid", "TZ": "UTC"}
    if date:
        env["GIT_COMMITTER_DATE"] = env["GIT_AUTHOR_DATE"] = date
    return subprocess.run(["git", "-C", str(repo), *args], env=env, check=True,
                          capture_output=True, text=True).stdout.strip()


def _commit(repo, date, msg=None):
    _git(repo, "commit", "-q", "--allow-empty", "-m", msg or date, date=date)
    return _git(repo, "rev-parse", "HEAD")


def _calver(repo, *args, tz="UTC"):
    # the caller's TZ must not matter: the script always uses America/Denver
    return subprocess.run(["sh", str(CALVER), *args], cwd=repo, env={**os.environ, "TZ": tz},
                          check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def repo(tmp_path):
    _git(tmp_path, "init", "-q", "-b", "main")
    return tmp_path


def test_reference_script_matches_work_order():
    order = (REPO / "docs" / "work-orders" / "CV-01.md").read_text()
    block = order.split("```sh\n", 1)[1].split("```", 1)[0]
    assert CALVER.read_text() == block


@needs_git
def test_two_dates(repo):
    d1a = _commit(repo, "2026-12-04T10:00:00-07:00")
    d1b = _commit(repo, "2026-12-04T15:00:00-07:00")
    d2 = [_commit(repo, f"2026-12-05T0{h}:00:00-07:00") for h in (8, 9, 9)]
    assert _calver(repo, d1a) == "2026.12.04.1"
    assert _calver(repo, d1b) == "2026.12.04.2"
    assert [_calver(repo, c) for c in d2] == ["2026.12.05.1", "2026.12.05.2", "2026.12.05.3"]
    assert _calver(repo) == "2026.12.05.3"          # default: HEAD


@needs_git
def test_branch_suffix(repo):
    c = _commit(repo, "2026-12-05T09:00:00-07:00")
    assert _calver(repo, "HEAD", "--branch") == f"2026.12.05.1+{c[:7]}"
    assert _calver(repo, c, "--branch") == f"2026.12.05.1+{c[:7]}"


@needs_git
@pytest.mark.parametrize("caller_tz", ["UTC", "Asia/Tokyo", "America/Denver"])
def test_late_evening_mountain_keeps_mountain_date(repo, caller_tz):
    _commit(repo, "2026-12-05T09:00:00-07:00")
    _commit(repo, "2026-12-06T06:30:00+00:00")       # 23:30 MST on 12-05, already 12-06 in UTC
    assert _calver(repo, tz=caller_tz) == "2026.12.05.2"
    _commit(repo, "2026-07-02T05:30:00+00:00")       # 23:30 MDT (summer time) on 07-01
    assert _calver(repo, tz=caller_tz) == "2026.07.01.1"


@needs_git
def test_counts_first_parent_only(repo):
    _commit(repo, "2026-12-05T08:00:00-07:00")
    _git(repo, "checkout", "-q", "-b", "side")
    _commit(repo, "2026-12-05T09:00:00-07:00")
    _commit(repo, "2026-12-05T10:00:00-07:00")
    _git(repo, "checkout", "-q", "main")
    _git(repo, "merge", "-q", "--no-ff", "-m", "merge side", "side", date="2026-12-05T11:00:00-07:00")
    assert _calver(repo) == "2026.12.05.2"           # the merge and the first commit; side commits do not count


# --- the app side: app/version.py is the single source, fed by APP_VERSION / APP_REF ---

def _version(monkeypatch, **env):
    for k in ("APP_VERSION", "APP_REF"):
        monkeypatch.delenv(k, raising=False)
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    from app import version
    return importlib.reload(version)


def test_version_from_env(monkeypatch):
    v = _version(monkeypatch, APP_VERSION="2026.12.05.2", APP_REF="a010356" + "0" * 33)
    assert v.VERSION == "2026.12.05.2" and v.REF.startswith("a010356") and v.short_ref() == "a010356"


@pytest.mark.parametrize("val", [None, "", "  "])
def test_version_without_git_is_dev(monkeypatch, val):
    v = _version(monkeypatch, **({} if val is None else {"APP_VERSION": val}))
    assert v.VERSION == "dev" and v.REF == ""


def _footer(monkeypatch, **env):
    _version(monkeypatch, **env)
    from app import fmt

    class T:
        env = Environment(loader=FileSystemLoader(str(V2 / "templates")), autoescape=True)
    fmt.install(T)
    return T.env.get_template("base.html").render(nav="world")


def test_footer_shows_calver_and_commit_on_hover(monkeypatch):
    ref = "a010356" + "1" * 33
    html = _footer(monkeypatch, APP_VERSION="2026.12.05.3+a010356", APP_REF=ref)
    assert f'<div class="build" title="commit {ref}">Build 2026.12.05.3+a010356</div>' in html


def test_footer_dev_build(monkeypatch):
    html = _footer(monkeypatch)
    assert 'title="commit unknown (no git information at build time)">Build dev</div>' in html


def test_health_reports_version_and_ref(monkeypatch, tmp_path):
    ref = "b" * 40
    _version(monkeypatch, APP_VERSION="2026.12.05.1", APP_REF=ref)
    monkeypatch.setattr("app.db.DB_PATH", tmp_path / "planner2.db")
    from app import main
    h = main.health()
    assert h["status"] == "ok" and h["version"] == "2026.12.05.1" and h["ref"] == ref


def test_dockerfile_and_compose_pass_the_version():
    df = (V2 / "Dockerfile").read_text()
    for s in ("ARG APP_VERSION=dev", "ARG APP_REF=", "org.opencontainers.image.version=$APP_VERSION",
              "org.opencontainers.image.revision=$APP_REF", "APP_VERSION=$APP_VERSION"):
        assert s in df
    dc = (V2 / "docker-compose.yml").read_text()
    assert dc.count("APP_VERSION: ${APP_VERSION:-dev}") == 1 and dc.count("- APP_VERSION=${APP_VERSION:-dev}") == 1
    assert dc.count("APP_REF: ${APP_REF:-}") == 1 and dc.count("- APP_REF=${APP_REF:-}") == 1
