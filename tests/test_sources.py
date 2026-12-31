import os
import shutil
import subprocess
import sys
import warnings
from pathlib import Path
from update import active_sources

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]

LIVE_CHECK_SCRIPT = """
import importlib
import sys
from datetime import datetime

module_name = sys.argv[1]
data = importlib.import_module("source." + module_name).get_data()

if not isinstance(data, dict):
    raise AssertionError(f"result is {type(data).__name__}, expected dict")
if not isinstance(data.get("name"), str) or not data["name"]:
    raise AssertionError(f"invalid platform name: {data.get('name')!r}")
competitions = data.get("competitions")
if not isinstance(competitions, list):
    raise AssertionError("competitions is not a list")

required = {"name", "url", "description", "deadline", "reward", "start_time"}
for index, competition in enumerate(competitions):
    if not isinstance(competition, dict):
        raise AssertionError(f"competition #{index} is not a dict")
    missing = required - competition.keys()
    if missing:
        raise AssertionError(f"competition #{index} missing fields: {sorted(missing)}")
    if not isinstance(competition["name"], str) or not competition["name"]:
        raise AssertionError(f"competition #{index} has invalid name")
    if not isinstance(competition["url"], str) or not competition["url"].startswith(
        ("http://", "https://")
    ):
        raise AssertionError(f"competition #{index} has invalid url")
    for field in ("deadline", "start_time"):
        value = competition[field]
        if value is not None and not isinstance(value, datetime):
            raise AssertionError(
                f"competition #{index} {field} is {type(value).__name__}"
            )

print(f"{data['name']}: {len(competitions)} competitions")
"""


@pytest.fixture
def live_workspace(tmp_path, monkeypatch):
    """Run live scrapers outside the repo so docs and other files stay untouched."""
    (tmp_path / "source").mkdir()
    shutil.copy(
        REPO_ROOT / "source" / "tianchi_url_map.json",
        tmp_path / "source" / "tianchi_url_map.json",
    )
    monkeypatch.chdir(tmp_path)
    return tmp_path


def _format_error(message):
    """Shorten an exception line to ``ExceptionName: message``."""
    if ": " in message:
        exception_name, rest = message.split(": ", 1)
        exception_name = exception_name.rsplit(".", 1)[-1]
        message = f"{exception_name}: {rest}"
    return message


def _record_result(config, module_name, result):
    results = getattr(config, "_live_source_results", None)
    if results is None:
        results = {}
        config._live_source_results = results
    results[module_name] = result


@pytest.mark.parametrize("module_name", active_sources)
def test_live_source(module_name, live_workspace, request):
    env = os.environ.copy()
    pythonpath = env.get("PYTHONPATH")
    env["PYTHONPATH"] = (
        str(REPO_ROOT) if not pythonpath else f"{REPO_ROOT}{os.pathsep}{pythonpath}"
    )

    try:
        result = subprocess.run(
            [sys.executable, "-c", LIVE_CHECK_SCRIPT, module_name],
            cwd=live_workspace,
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
    except subprocess.TimeoutExpired:
        warnings.warn(
            f"[live source] {module_name} timed out after 60s",
            UserWarning,
            stacklevel=2,
        )
        _record_result(
            request.config,
            module_name,
            "Failed: `TimeoutError: timed out after 60s`",
        )
        return

    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip().splitlines()
        message = _format_error(
            detail[-1] if detail else f"exit code {result.returncode}"
        )
        warnings.warn(
            f"[live source] {module_name} failed: {message}",
            UserWarning,
            stacklevel=2,
        )
        _record_result(request.config, module_name, f"Failed: `{message}`")
        return

    output_lines = result.stdout.strip().splitlines()
    if output_lines and output_lines[-1].endswith(" competitions"):
        count = output_lines[-1].rsplit(": ", 1)[-1]
        summary = f"OK, {count}"
    else:
        summary = "OK"
    _record_result(request.config, module_name, summary)
    print(f"[live source] {module_name} ok: {result.stdout.strip()}")
