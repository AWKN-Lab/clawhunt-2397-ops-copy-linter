"""AC3：{{signup_link}} 不报错、{{event_title}} 未渲染时报 error（单元测试）。"""

from ops_copy_linter import OpsCopyLinter

LINTER = OpsCopyLinter()


def _placeholders(body):
    issues = LINTER.check("xiaohongshu", {"title": "标题", "body": body, "tags": []})
    return [i for i in issues if i.code == "PLACEHOLDER"]


def test_signup_link_no_error():
    assert _placeholders("报名请点 {{signup_link}}") == []


def test_signup_link_among_other_text_no_error():
    assert _placeholders("名额有限，报名请点 {{signup_link}}，期待相见") == []


def test_event_title_unrendered_error():
    hit = _placeholders("欢迎参加 {{event_title}}")
    assert len(hit) == 1
    assert hit[0].severity == "error"
    assert hit[0].path == "body"
    assert "event_title" in hit[0].message


def test_masked_placeholder_error():
    hit = _placeholders("请联系 [[PHONE_1]] 报名")
    assert len(hit) == 1 and hit[0].severity == "error"
