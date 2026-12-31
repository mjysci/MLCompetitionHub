import copy
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


class FakeResponse:
    def __init__(self, json_data=None, text=""):
        self._json_data = json_data
        self._text = text

    def json(self):
        if self._json_data is None:
            raise ValueError("response has no JSON payload")
        return copy.deepcopy(self._json_data)

    @property
    def text(self):
        return self._text


@pytest.fixture
def sample_datas():
    now_cst = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(hours=8)
    recent_start = (now_cst - timedelta(days=1)).replace(microsecond=0)
    old_start = (now_cst - timedelta(days=10)).replace(microsecond=0)

    return [
        {
            "name": "Test Platform",
            "competitions": [
                {
                    "name": "Comp Alpha",
                    "url": "https://example.com/alpha",
                    "description": 'Alpha <desc> & "more"',
                    "deadline": datetime(2030, 1, 2, 3, 4, 5),
                    "reward": "￥100",
                    "start_time": recent_start,
                },
                {
                    "name": "Comp Beta",
                    "url": "https://example.com/beta",
                    "description": "Beta description",
                    "deadline": None,
                    "reward": "未知",
                    "start_time": old_start,
                },
            ],
        },
        {
            "name": "Empty Platform",
            "competitions": [],
        },
        {
            "name": "No Times Platform",
            "competitions": [
                {
                    "name": "Comp Gamma",
                    "url": "https://example.com/gamma",
                    "description": "Gamma description",
                    "deadline": None,
                    "reward": "无",
                    "start_time": None,
                }
            ],
        },
    ]


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    results = getattr(config, "_live_source_results", None)
    if not results:
        return
    terminalreporter.write_line("")
    terminalreporter.write_line("| Source | Result |")
    terminalreporter.write_line("|---|---|")
    for module_name, result in results.items():
        terminalreporter.write_line(f"| `{module_name}` | {result} |")


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    (tmp_path / "docs" / "competition").mkdir(parents=True)
    (tmp_path / "urls.txt").write_text("", encoding="utf-8")
    (tmp_path / "mails.txt").write_text("", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    return tmp_path
