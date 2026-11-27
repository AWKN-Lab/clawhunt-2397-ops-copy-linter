"""AC2：小红书标题 21 字时返回 error 且 path 指向标题字段（单元测试）。"""

from ops_copy_linter import OpsCopyLinter

LINTER = OpsCopyLinter()


def test_xhs_title_21_chars_error_path_title():
    issues = LINTER.check("xiaohongshu", {"title": "测" * 21, "body": "正文", "tags": []})
    length = [i for i in issues if i.code == "LENGTH_EXCEEDED"]
    assert len(length) == 1
    assert length[0].severity == "error"
    assert length[0].path == "title"
    assert "21" in length[0].message and "20" in length[0].message


def test_xhs_title_20_chars_ok():
    issues = LINTER.check("xiaohongshu", {"title": "测" * 20, "body": "正文", "tags": []})
    assert [i for i in issues if i.code == "LENGTH_EXCEEDED"] == []


def test_xhs_title_21_chars_only_that_issue():
    # 21 字标题除字数外不应触发其它规则。
    issues = LINTER.check("xiaohongshu", {"title": "测" * 21, "body": "正文", "tags": []})
    assert len(issues) == 1


def test_xhs_title_22_chars_error():
    issues = LINTER.check("xiaohongshu", {"title": "测" * 22, "body": "正文", "tags": []})
    length = [i for i in issues if i.code == "LENGTH_EXCEEDED"]
    assert len(length) == 1 and length[0].path == "title"
