"""OpsCopyLinter：运营文案后置检查器（ClawHunt #2397，S5-OPS-006）。

纯函数检查器：check(channel, content_json) -> list[LintIssue]。
只检查、不修改内容、不发送任何内容；检查结果随草稿进入复核队列展示。

规则全部配置化（config/ops/lint_rules.yaml 与 forbidden_words.txt）：
  1. 极限词命中为 error；
  2. 分渠道字数超限为 error；
  3. 残留占位符为 error（{{signup_link}} 除外）；
  4. 输入中没有的数字或百分比为 warn；
  5. emoji 超过 8 个为 warn；
  6. 出现任何 URL 为 error（报名入口只能用 {{signup_link}}）。

content_json 形状（dict，字段名按渠道）：
  wechat_mp（公众号）：{"title": 标题, "summary": 摘要}
  xiaohongshu（小红书）：{"title": 标题, "body": 正文, "tags": [话题标签, ...]}
  community（社群）：{"text": 短文案}
  subscription（订阅消息）：{任意字段名: 单字段文本, ...}，每字段不超过 20 字
  另可带 "source"（或 "input_text"）：文案所依据的输入原文，用于规则 4
  的数字比对；不带 source 时规则 4 跳过，不误报。

字数按字符数计（含标点与空格）。tags 给 list 时按条数计，给字符串时
按中文逗号、英文逗号、顿号或空白切分后计条数。
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .config import load_rules

__all__ = ["LintIssue", "OpsCopyLinter", "check"]

# 不参与正文检查的元字段（只作规则 4 的比对底本，不被当作文案字段）。
_META_FIELDS = ("source", "input_text")

# 脱敏占位符，如 [[PHONE_1]]、[[NAME_2]]。
_MASKED_PLACEHOLDER_RE = re.compile(r"\[\[[A-Z0-9_]+\]\]")
# 未渲染变量，如 {{event_title}}；{{signup_link}} 是例外，见规则 3。
_VARIABLE_RE = re.compile(r"\{\{([A-Za-z0-9_]+)\}\}")
_URL_RE = re.compile(r"https?://\S+|www\.\S+")
_NUMBER_RE = re.compile(r"\d+(?:\.\d+)?\s*%?")
_TAG_SPLIT_RE = re.compile(r"[,，、\s]+")

# emoji 粗略范围：常见表情、符号与旗帜区。计数只用“超过 8 个”这一阈值，
# 边界用单元测试锁定，不追求逐个码点精确分类。
_EMOJI_RE = re.compile(
    "["
    "\U0001F000-\U0001FAFF"
    "\U00002600-\U000027BF"
    "\U00002B00-\U00002BFF"
    "\U0000FE00-\U0000FE0F"
    "\U0000200D"
    "]"
)


# “最”作极限词时不含的常见非极限用法：最后、最终、最近、最晚、最先、最初。


@dataclass(frozen=True)
class LintIssue:
    """一条检查结果。severity 为 error 或 warn。"""

    code: str
    severity: str
    path: str
    message: str


class OpsCopyLinter:
    """运营文案后置检查器；规则全部来自配置文件。"""

    def __init__(self, config_dir=None):
        rules = load_rules(config_dir)
        self._channels = rules["channels"]
        self._emoji_max = rules["limits"]["emoji_max"]
        self._allowed_placeholders = set(rules["exceptions"]["allowed_placeholders"])
        self._forbidden_words = rules["forbidden_words"]

    @property
    def channels(self) -> tuple:
        """已配置的渠道名（按配置文件顺序）。"""
        return tuple(self._channels)

    def check(self, channel, content_json) -> list:
        """检查文案，返回 LintIssue 列表（字段顺序与规则顺序均确定）。"""
        if not isinstance(content_json, dict):
            raise TypeError("content_json must be a dict")
        if channel not in self._channels:
            raise ValueError(
                "unknown channel %r (known: %s)" % (channel, ", ".join(self._channels))
            )
        spec = self._channels[channel]
        source_text = content_json.get("source") or content_json.get("input_text") or ""
        issues = []
        fields = self._text_fields(channel, spec, content_json)
        for path, text in fields:
            issues.extend(self._check_forbidden(path, text))
            issues.extend(self._check_placeholders(path, text))
            issues.extend(self._check_urls(path, text))
            issues.extend(self._check_length(channel, spec, path, text, content_json))
            issues.extend(self._check_numbers(path, text, source_text))
            issues.extend(self._check_emoji(path, text))
        return issues

    def _text_fields(self, channel, spec, content_json):
        """按渠道取待查文本字段：(path, text) 列表。"""
        fields = []
        if "per_field_max" in spec:
            for key in sorted(content_json):
                if key in _META_FIELDS:
                    continue
                value = content_json[key]
                if isinstance(value, str):
                    fields.append((key, value))
                elif isinstance(value, list):
                    fields.append((key, " ".join(str(v) for v in value)))
            return fields
        for name in spec:
            if name not in content_json:
                continue
            value = content_json[name]
            if isinstance(value, list):
                fields.append((name, " ".join(str(v) for v in value)))
            elif isinstance(value, str):
                fields.append((name, value))
        return fields

    def _check_forbidden(self, path, text):
        issues = []
        for word in self._forbidden_words:
            if word == "最":
                if re.search(r"最(?![后终近晚先初])", text):
                    issues.append(LintIssue(
                        "FORBIDDEN_WORD", "error", path,
                        "命中极限词「最」",
                    ))
            elif word in text:
                issues.append(LintIssue(
                    "FORBIDDEN_WORD", "error", path,
                    "命中极限词「%s」" % word,
                ))
        return issues

    def _check_placeholders(self, path, text):
        issues = []
        for match in _MASKED_PLACEHOLDER_RE.finditer(text):
            issues.append(LintIssue(
                "PLACEHOLDER", "error", path,
                "残留脱敏占位符 %s" % match.group(0),
            ))
        for match in _VARIABLE_RE.finditer(text):
            var = match.group(1)
            if var in self._allowed_placeholders:
                continue
            issues.append(LintIssue(
                "PLACEHOLDER", "error", path,
                "未渲染变量 {{%s}}" % var,
            ))
        return issues

    def _check_urls(self, path, text):
        issues = []
        for match in _URL_RE.finditer(text):
            issues.append(LintIssue(
                "URL_FOUND", "error", path,
                "出现 URL %s，报名入口只能用 {{signup_link}}" % match.group(0),
            ))
        return issues

    def _over_limit(self, text, limit) -> bool:
        return len(text) > limit

    def _check_length(self, channel, spec, path, text, content_json):
        issues = []
        if "per_field_max" in spec:
            limit = spec["per_field_max"]
            if self._over_limit(text, limit):
                issues.append(LintIssue(
                    "LENGTH_EXCEEDED", "error", path,
                    "%s 字段 %d 字，超过上限 %d 字" % (path, len(text), limit),
                ))
            return issues
        if path not in spec:
            return issues
        limit = spec[path]
        if path == "tags":
            raw = content_json.get("tags")
            if isinstance(raw, list):
                count = len(raw)
            else:
                count = len([t for t in _TAG_SPLIT_RE.split(text) if t])
            if count > limit:
                issues.append(LintIssue(
                    "TAG_COUNT_EXCEEDED", "error", path,
                    "话题标签 %d 个，超过上限 %d 个" % (count, limit),
                ))
            return issues
        if self._over_limit(text, limit):
            issues.append(LintIssue(
                "LENGTH_EXCEEDED", "error", path,
                "%s 字段 %d 字，超过上限 %d 字" % (path, len(text), limit),
            ))
        return issues

    def _check_numbers(self, path, text, source_text):
        if not source_text:
            return []
        clean = _URL_RE.sub("", text)
        source_numbers = {
            (float(m.group(0).replace("%", "").strip()), "%" in m.group(0))
            for m in _NUMBER_RE.finditer(source_text)
        }
        issues = []
        seen = set()
        for match in _NUMBER_RE.finditer(clean):
            token = match.group(0)
            key = (float(token.replace("%", "").strip()), "%" in token)
            if key in source_numbers or key in seen:
                continue
            seen.add(key)
            issues.append(LintIssue(
                "UNVERIFIED_NUMBER", "warn", path,
                "数字或百分比 %s 未在输入中出现" % token.strip(),
            ))
        return issues

    def _check_emoji(self, path, text):
        count = len(_EMOJI_RE.findall(text))
        if count > self._emoji_max:
            return [LintIssue(
                "EMOJI_OVERUSE", "warn", path,
                "emoji %d 个，超过上限 %d 个" % (count, self._emoji_max),
            )]
        return []


def check(channel, content_json, config_dir=None) -> list:
    """便捷入口：每次调用都按当前配置文件新建检查器。"""
    return OpsCopyLinter(config_dir=config_dir).check(channel, content_json)
