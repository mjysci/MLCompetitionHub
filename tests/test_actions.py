import copy
import json
import xml.etree.ElementTree as ET
from datetime import datetime

from actions import json_main, json_new, markdown_main, markdown_new, rss, zlink


def test_json_main_formats_times_and_does_not_mutate_input(workspace, sample_datas):
    original = copy.deepcopy(sample_datas)

    json_main.generate(sample_datas)

    assert sample_datas == original
    output = json.loads((workspace / "docs" / "all.json").read_text(encoding="utf-8"))
    alpha = output[0]["competitions"][0]
    beta = output[0]["competitions"][1]
    gamma = output[2]["competitions"][0]

    assert alpha["start_time"] == sample_datas[0]["competitions"][0][
        "start_time"
    ].strftime("%Y-%m-%dT%H:%M:%S+08:00")
    assert alpha["deadline"] == datetime(2030, 1,2, 3, 4, 5).strftime(
        "%Y-%m-%dT%H:%M:%S+08:00"
    )
    assert beta["deadline"] == "未给出具体时间"
    assert gamma["start_time"] == "未给出具体时间"
    assert output[0]["name"] == "Test Platform"


def test_json_new_only_emits_urls_not_already_seen(workspace, sample_datas):
    (workspace / "urls.txt").write_text(
        "https://example.com/beta\n", encoding="utf-8"
    )

    json_new.generate(sample_datas)

    output = json.loads((workspace / "docs" / "new.json").read_text(encoding="utf-8"))
    assert [c["url"] for c in output] == [
        "https://example.com/alpha",
        "https://example.com/gamma",
    ]
    assert output[0]["start_time"].endswith("+08:00")
    assert output[1]["start_time"] == "未给出具体时间"


def test_json_new_handles_missing_urls_file(workspace, sample_datas):
    (workspace / "urls.txt").unlink()

    json_new.generate(sample_datas)

    output = json.loads((workspace / "docs" / "new.json").read_text(encoding="utf-8"))
    assert len(output) == 3


def test_markdown_main_generates_platform_files_and_new_flags(workspace, sample_datas):
    markdown_main.generate(sample_datas)

    alpha_content = (workspace / "docs" / "competition" / "Test_Platform.md").read_text(
        encoding="utf-8"
    )
    assert '## Comp Alpha <sup style="color:red">[new]<sup>' in alpha_content
    assert "## Comp Beta\n" in alpha_content
    assert "Deadline: 未给出具体时间" in alpha_content
    assert "Link: https://example.com/alpha" in alpha_content

    empty_content = (
        workspace / "docs" / "competition" / "Empty_Platform.md"
    ).read_text(encoding="utf-8")
    assert "> 该平台暂无进行中的比赛！" in empty_content

    no_times_content = (
        workspace / "docs" / "competition" / "No_Times_Platform.md"
    ).read_text(encoding="utf-8")
    assert "## Comp Gamma\n" in no_times_content
    assert "Start" not in no_times_content
    assert "Deadline: 未给出具体时间" in no_times_content


def test_markdown_new_lists_only_new_competitions(workspace, sample_datas):
    (workspace / "urls.txt").write_text(
        "https://example.com/beta\n", encoding="utf-8"
    )

    markdown_new.generate(sample_datas)

    content = (workspace / "docs" / "new_competition.md").read_text(encoding="utf-8")
    assert "## Comp Alpha" in content
    assert "## Comp Gamma" in content
    assert "Comp Beta" not in content
    assert "Link: https://example.com/alpha" in content


def test_markdown_new_renders_placeholder_when_nothing_is_new(workspace, sample_datas):
    (workspace / "urls.txt").write_text(
        "https://example.com/alpha\n"
        "https://example.com/beta\n"
        "https://example.com/gamma\n",
        encoding="utf-8",
    )

    markdown_new.generate(sample_datas)

    content = (workspace / "docs" / "new_competition.md").read_text(encoding="utf-8")
    assert "> 暂无新上线比赛！" in content


def test_rss_generates_valid_feed_with_escaped_content(workspace, sample_datas):
    rss.generate(sample_datas)

    tree = ET.parse(workspace / "docs" / "rss.xml")
    root = tree.getroot()
    namespace = {"atom": "http://www.w3.org/2005/Atom"}
    entries = {
        entry.find("atom:id", namespace).text: entry
        for entry in root.findall("atom:entry", namespace)
    }

    assert len(entries) == 3
    alpha = entries["https://example.com/alpha"]
    gamma = entries["https://example.com/gamma"]
    assert alpha.find("atom:summary", namespace).text == 'Alpha <desc> & "more"'
    assert alpha.find("atom:updated", namespace).text == sample_datas[0][
        "competitions"
    ][0]["start_time"].strftime("%Y-%m-%dT%H:%M:%S+08:00")
    assert gamma.find("atom:updated", namespace).text == root.find(
        "atom:updated", namespace
    ).text
    content = gamma.find("atom:content", namespace).text
    assert "Deadline: 未给出具体时间" in content
    assert "Reward: 无" in content


def test_zlink_appends_new_urls_once(workspace, sample_datas):
    (workspace / "urls.txt").write_text(
        "https://example.com/beta\n", encoding="utf-8"
    )

    zlink.generate(sample_datas)
    first = (workspace / "urls.txt").read_text(encoding="utf-8")
    zlink.generate(sample_datas)
    second = (workspace / "urls.txt").read_text(encoding="utf-8")

    assert first == (
        "https://example.com/beta\n"
        "https://example.com/alpha\n"
        "https://example.com/gamma\n"
    )
    assert second == first
