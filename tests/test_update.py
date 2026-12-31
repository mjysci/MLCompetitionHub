import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
ACTION_NAMES = [
    "json_main",
    "markdown_main",
    "rss",
    "json_new",
    "markdown_new",
    "mail",
    "zlink",
]


def build_project(tmp_path):
    update_path = tmp_path / "update.py"
    update_text = (REPO_ROOT / "update.py").read_text(encoding="utf-8")
    update_text = re.sub(
        r"active_sources = \[[^\]]*\]",
        "active_sources = ['good', 'broken']",
        update_text,
        count=1,
        flags=re.DOTALL,
    )
    update_path.write_text(update_text, encoding="utf-8")

    source_dir = tmp_path / "source"
    source_dir.mkdir()
    (source_dir / "__init__.py").write_text("", encoding="utf-8")
    (source_dir / "good.py").write_text(
        """
def get_data():
    return {
        "name": "Good Platform",
        "competitions": [
            {
                "name": "Good Comp",
                "url": "https://example.com/good",
                "description": "desc",
                "deadline": None,
                "reward": "￥1",
                "start_time": None,
            }
        ],
    }
""",
        encoding="utf-8",
    )
    (source_dir / "broken.py").write_text(
        """
def get_data():
    raise RuntimeError("boom")
""",
        encoding="utf-8",
    )
    (source_dir / "dianshi.py").write_text(
        'raise RuntimeError("dead module should not be imported")\n',
        encoding="utf-8",
    )

    actions_dir = tmp_path / "actions"
    actions_dir.mkdir()
    (actions_dir / "__init__.py").write_text("", encoding="utf-8")
    shutil.copytree(
        REPO_ROOT / "actions" / "templates", actions_dir / "templates"
    )
    for name in ACTION_NAMES:
        (actions_dir / f"{name}.py").write_text(
            f"""
def generate(datas):
    names = ",".join(data["name"] for data in datas)
    with open("actions_called.txt", "a", encoding="utf-8") as f:
        f.write(f"{name}:{{names}}\\n")
""",
            encoding="utf-8",
        )

    (tmp_path / "docs" / "competition").mkdir(parents=True)
    return tmp_path


def run_update(project, mode):
    return subprocess.run(
        [sys.executable, "update.py", mode],
        cwd=project,
        capture_output=True,
        text=True,
        timeout=30,
    )


@pytest.mark.parametrize(
    ("mode", "expected_actions"),
    [
        (
            "schedule",
            [
                "json_main",
                "markdown_main",
                "rss",
                "json_new",
                "markdown_new",
                "mail",
                "zlink",
            ],
        ),
        ("update_code", ["json_main", "markdown_main", "rss"]),
        (
            "manual",
            [
                "json_main",
                "markdown_main",
                "rss",
                "json_new",
                "markdown_new",
                "zlink",
            ],
        ),
    ],
)
def test_update_runs_expected_actions_and_renders_pages(
    tmp_path, mode, expected_actions
):
    project = build_project(tmp_path)

    result = run_update(project, mode)

    assert result.returncode == 0, result.stderr
    assert "broken" in result.stdout
    assert "boom" in result.stdout
    assert "dead module should not be imported" not in result.stdout

    called = (project / "actions_called.txt").read_text(encoding="utf-8").splitlines()
    assert called == [f"{action}:Good Platform" for action in expected_actions]

    sidebar = (project / "docs" / "_sidebar.md").read_text(encoding="utf-8")
    competition_readme = (
        project / "docs" / "competition" / "README.md"
    ).read_text(encoding="utf-8")
    cover = (project / "docs" / "_coverpage.md").read_text(encoding="utf-8")

    assert "* [Good Platform](competition/Good_Platform.md)" in sidebar
    assert "* [Good Platform](competition/Good_Platform.md)" in competition_readme
    assert "# MLCompetitionHub" in cover
    assert "> 更新时间:" in cover


def test_update_rejects_invalid_mode(tmp_path):
    project = build_project(tmp_path)

    result = run_update(project, "unknown")

    assert result.returncode == 0
    assert "mode 错误" in result.stdout
    assert not (project / "actions_called.txt").exists()
    assert not (project / "docs" / "_sidebar.md").exists()
