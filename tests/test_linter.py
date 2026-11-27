"""检查器通用行为：渠道、纯函数性、边界与确定性。"""

import pytest

from ops_copy_linter import LintIssue, OpsCopyLinter, check

LINTER = OpsCopyLinter()


def test_known_channels():
    assert LINTER.channels == ("wechat_mp", "xiaohongshu", "community", "subscription")


def test_unknown_channel_value_error():
    with pytest.raises(ValueError):
        LINTER.check("weibo", {"title": "标题"})


def test_non_dict_content_type_error():
    with pytest.raises(TypeError):
        LINTER.check("xiaohongshu", ["标题"])


def test_check_does_not_modify_input():
    content = {"title": "标题", "body": "欢迎参加 {{event_title}}", "tags": ["分享", "会员"]}
    snapshot = {"title": "标题", "body": "欢迎参加 {{event_title}}",
                "tags": ["分享", "会员"]}
    LINTER.check("xiaohongshu", content)
    assert content == snapshot


def test_issue_shape():
    issues = LINTER.check("xiaohongshu", {"title": "测" * 21, "body": "正文", "tags": []})
    assert len(issues) == 1
    issue = issues[0]
    assert isinstance(issue, LintIssue)
    assert issue.code == "LENGTH_EXCEEDED"
    assert issue.severity in ("error", "warn")
    assert issue.path == "title"
    assert isinstance(issue.message, str) and issue.message


def test_deterministic_order():
    content = {"title": "最优惠的价格" + "测" * 15,
               "body": "报名见 https://example.com，联系 [[PHONE_1]]",
               "tags": ["a"] * 11}
    first = LINTER.check("xiaohongshu", content)
    second = LINTER.check("xiaohongshu", content)
    assert first == second
    assert [i.code for i in first] == [
        "FORBIDDEN_WORD", "LENGTH_EXCEEDED",
        "PLACEHOLDER", "URL_FOUND", "TAG_COUNT_EXCEEDED",
    ]


def test_community_text_boundary():
    ok = LINTER.check("community", {"text": "文" * 300})
    assert [i for i in ok if i.code == "LENGTH_EXCEEDED"] == []
    over = LINTER.check("community", {"text": "文" * 301})
    hit = [i for i in over if i.code == "LENGTH_EXCEEDED"]
    assert len(hit) == 1 and hit[0].path == "text"


def test_wechat_summary_boundary():
    ok = LINTER.check("wechat_mp", {"title": "标题", "summary": "摘" * 120})
    assert [i for i in ok if i.code == "LENGTH_EXCEEDED"] == []
    over = LINTER.check("wechat_mp", {"title": "标题", "summary": "摘" * 121})
    hit = [i for i in over if i.code == "LENGTH_EXCEEDED"]
    assert len(hit) == 1 and hit[0].path == "summary"


def test_subscription_each_field_max_20():
    content = {"field_a": "字" * 20, "field_b": "字" * 21}
    issues = LINTER.check("subscription", content)
    hit = [i for i in issues if i.code == "LENGTH_EXCEEDED"]
    assert len(hit) == 1 and hit[0].path == "field_b"


def test_tags_list_count_boundary():
    ok = LINTER.check("xiaohongshu", {"title": "标题", "body": "正文",
                                       "tags": ["标签%d" % n for n in range(10)]})
    assert [i for i in ok if i.code == "TAG_COUNT_EXCEEDED"] == []
    over = LINTER.check("xiaohongshu", {"title": "标题", "body": "正文",
                                        "tags": ["标签%d" % n for n in range(11)]})
    hit = [i for i in over if i.code == "TAG_COUNT_EXCEEDED"]
    assert len(hit) == 1 and hit[0].path == "tags"


def test_tags_string_split_count():
    content = {"title": "标题", "body": "正文",
               "tags": "分享，会员，活动，报名，现场，干货，交流，资源，合作，入会，福利"}
    hit = [i for i in LINTER.check("xiaohongshu", content)
           if i.code == "TAG_COUNT_EXCEEDED"]
    assert len(hit) == 1


def test_convenience_check_function():
    issues = check("xiaohongshu", {"title": "标题", "body": "报名请点 {{signup_link}}", "tags": []})
    assert issues == []


def test_numbers_inside_url_not_double_counted():
    # URL 本身已报 error；其中的数字不另外报 warn。
    issues = LINTER.check("xiaohongshu", {
        "title": "标题",
        "body": "报名见 https://example.com/2026/signup",
        "tags": [],
        "source": "活动在 2025 年举办",
    })
    assert [i for i in issues if i.code == "UNVERIFIED_NUMBER"] == []
    assert len([i for i in issues if i.code == "URL_FOUND"]) == 1
