"""AC1：6 类规则各有正反例单元测试且全部通过。

每条规则 2 条触发例 + 2 条不触发例。触发例断言对应 code 与 severity；
不触发例断言该 code 一条也不出现。
"""

from ops_copy_linter import OpsCopyLinter

LINTER = OpsCopyLinter()


def codes(issues, code):
    return [i for i in issues if i.code == code]


def check_xhs(**fields):
    return LINTER.check("xiaohongshu", fields)


# ---- 规则 1：极限词命中为 error ----

def test_r1_forbidden_zui():
    issues = check_xhs(title="全国最优惠的价格", body="欢迎咨询", tags=[])
    hit = codes(issues, "FORBIDDEN_WORD")
    assert len(hit) == 1 and hit[0].severity == "error" and hit[0].path == "title"


def test_r1_forbidden_diyi():
    issues = check_xhs(title="全网第一家会员空间", body="欢迎咨询", tags=[])
    hit = codes(issues, "FORBIDDEN_WORD")
    assert len(hit) == 1 and hit[0].severity == "error"


def test_r1_zuihou_not_forbidden():
    # “最后”不是极限词用法，不报错。
    issues = check_xhs(title="最后提醒大家按时到场", body="欢迎咨询", tags=[])
    assert codes(issues, "FORBIDDEN_WORD") == []


def test_r1_clean_no_forbidden():
    issues = check_xhs(title="会员空间春季分享会", body="欢迎咨询", tags=[])
    assert codes(issues, "FORBIDDEN_WORD") == []


# ---- 规则 2：分渠道字数超限为 error ----

def test_r2_wechat_title_over():
    issues = LINTER.check("wechat_mp", {"title": "测" * 65, "summary": "摘要"})
    hit = codes(issues, "LENGTH_EXCEEDED")
    assert len(hit) == 1 and hit[0].severity == "error" and hit[0].path == "title"


def test_r2_xiaohongshu_body_over():
    issues = check_xhs(title="标题", body="文" * 1001, tags=[])
    hit = codes(issues, "LENGTH_EXCEEDED")
    assert len(hit) == 1 and hit[0].severity == "error" and hit[0].path == "body"


def test_r2_wechat_title_at_limit():
    issues = LINTER.check("wechat_mp", {"title": "测" * 64, "summary": "摘要"})
    assert codes(issues, "LENGTH_EXCEEDED") == []


def test_r2_xiaohongshu_body_at_limit():
    issues = check_xhs(title="标题", body="文" * 1000, tags=[])
    assert codes(issues, "LENGTH_EXCEEDED") == []


# ---- 规则 3：残留占位符为 error（{{signup_link}} 除外）----

def test_r3_masked_placeholder():
    issues = check_xhs(title="标题", body="请联系 [[PHONE_1]] 报名", tags=[])
    hit = codes(issues, "PLACEHOLDER")
    assert len(hit) == 1 and hit[0].severity == "error" and hit[0].path == "body"


def test_r3_unrendered_variable():
    issues = check_xhs(title="标题", body="欢迎参加 {{event_title}}", tags=[])
    hit = codes(issues, "PLACEHOLDER")
    assert len(hit) == 1 and hit[0].severity == "error"


def test_r3_signup_link_allowed():
    issues = check_xhs(title="标题", body="报名请点 {{signup_link}}", tags=[])
    assert codes(issues, "PLACEHOLDER") == []


def test_r3_clean_no_placeholder():
    issues = check_xhs(title="标题", body="欢迎参加分享会", tags=[])
    assert codes(issues, "PLACEHOLDER") == []


# ---- 规则 4：输入中没有的数字或百分比为 warn ----

def test_r4_new_number_warn():
    issues = LINTER.check("xiaohongshu", {
        "title": "标题",
        "body": "已有 200 位会员报名",
        "tags": [],
        "source": "本次活动已有 120 位会员报名",
    })
    hit = codes(issues, "UNVERIFIED_NUMBER")
    assert len(hit) == 1 and hit[0].severity == "warn" and hit[0].path == "body"


def test_r4_new_percent_warn():
    issues = LINTER.check("xiaohongshu", {
        "title": "标题",
        "body": "立减 50%",
        "tags": [],
        "source": "原价 500 元，现价 300 元，立减 40%",
    })
    hit = codes(issues, "UNVERIFIED_NUMBER")
    assert len(hit) == 1 and hit[0].severity == "warn"


def test_r4_number_in_source_ok():
    issues = LINTER.check("xiaohongshu", {
        "title": "标题",
        "body": "已有 120 位会员报名，立减 40%",
        "tags": [],
        "source": "本次活动已有 120 位会员报名，立减 40%",
    })
    assert codes(issues, "UNVERIFIED_NUMBER") == []


def test_r4_no_source_skips():
    # 不带 source 时规则 4 跳过，不误报。
    issues = check_xhs(title="标题", body="已有 200 位会员报名", tags=[])
    assert codes(issues, "UNVERIFIED_NUMBER") == []


# ---- 规则 5：emoji 超过 8 个为 warn ----

def test_r5_nine_emoji_warn():
    issues = check_xhs(title="标题", body="欢迎" + "😀" * 9, tags=[])
    hit = codes(issues, "EMOJI_OVERUSE")
    assert len(hit) == 1 and hit[0].severity == "warn" and hit[0].path == "body"


def test_r5_ten_emoji_warn():
    issues = check_xhs(title="标题", body="欢迎" + "🎉" * 10, tags=[])
    hit = codes(issues, "EMOJI_OVERUSE")
    assert len(hit) == 1 and hit[0].severity == "warn"


def test_r5_eight_emoji_ok():
    issues = check_xhs(title="标题", body="欢迎" + "😀" * 8, tags=[])
    assert codes(issues, "EMOJI_OVERUSE") == []


def test_r5_no_emoji_ok():
    issues = check_xhs(title="标题", body="欢迎参加分享会", tags=[])
    assert codes(issues, "EMOJI_OVERUSE") == []


# ---- 规则 6：出现任何 URL 为 error ----

def test_r6_https_url_error():
    issues = check_xhs(title="标题", body="报名见 https://example.com/signup", tags=[])
    hit = codes(issues, "URL_FOUND")
    assert len(hit) == 1 and hit[0].severity == "error" and hit[0].path == "body"


def test_r6_www_url_error():
    issues = check_xhs(title="标题", body="详情见 www.example.com", tags=[])
    hit = codes(issues, "URL_FOUND")
    assert len(hit) == 1 and hit[0].severity == "error"


def test_r6_signup_link_instead_ok():
    issues = check_xhs(title="标题", body="报名请点 {{signup_link}}", tags=[])
    assert codes(issues, "URL_FOUND") == []


def test_r6_clean_no_url():
    issues = check_xhs(title="标题", body="欢迎参加分享会", tags=[])
    assert codes(issues, "URL_FOUND") == []
