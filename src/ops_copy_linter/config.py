"""配置加载：读 config/ops/lint_rules.yaml 与 forbidden_words.txt。

只用标准库。YAML 解析器只支持本样品用到的子集：
  - 2 空格缩进的嵌套 mapping；
  - "- 标量" 形式的列表；
  - 标量为整数或不带引号的字符串。
不在子集内的写法直接报 ValueError，不静默猜。
修改配置文件中的字数上限后无需改代码即可生效（AC4 靠的就是这一层）。
"""

from __future__ import annotations

from pathlib import Path

__all__ = ["default_config_dir", "load_rules"]


def default_config_dir() -> Path:
    """默认配置目录：包根目录下的 config/ops。"""
    return Path(__file__).resolve().parents[2] / "config" / "ops"


def _parse_scalar(token: str):
    token = token.strip()
    if token == "":
        return ""
    try:
        return int(token)
    except ValueError:
        pass
    if len(token) >= 2 and token[0] == token[-1] and token[0] in ("'", '"'):
        return token[1:-1]
    return token


def _parse_yaml_lines(text: str):
    """行式解析：按缩进建树；空值 key 后跟 "- " 项时建成 list。"""
    lines = []
    for raw in text.splitlines():
        if not raw.strip() or raw.strip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        lines.append((indent, raw.strip()))
    pos = 0

    def parse_block(start_indent):
        nonlocal pos
        node = {}
        while pos < len(lines):
            indent, line = lines[pos]
            if indent < start_indent:
                break
            if indent > start_indent:
                raise ValueError("unexpected indent: %r" % line)
            if line.startswith("- "):
                raise ValueError("list item without a key: %r" % line)
            if ":" not in line:
                raise ValueError("unsupported line: %r" % line)
            key, _, rest = line.partition(":")
            key = key.strip()
            rest = rest.strip()
            pos += 1
            if rest != "":
                node[key] = _parse_scalar(rest)
                continue
            if pos < len(lines) and lines[pos][0] > indent:
                if lines[pos][1].startswith("- "):
                    items = []
                    while pos < len(lines) and lines[pos][0] > indent \
                            and lines[pos][1].startswith("- "):
                        items.append(_parse_scalar(lines[pos][1][2:]))
                        pos += 1
                    node[key] = items
                else:
                    node[key] = parse_block(lines[pos][0])
            else:
                node[key] = {}
        return node

    if not lines:
        return {}
    return parse_block(lines[0][0])


def load_rules(config_dir=None) -> dict:
    """加载规则配置，返回 {"channels", "limits", "exceptions", "forbidden_words"}。"""
    config_dir = Path(config_dir) if config_dir is not None else default_config_dir()
    yaml_path = config_dir / "lint_rules.yaml"
    words_path = config_dir / "forbidden_words.txt"
    if not yaml_path.is_file():
        raise FileNotFoundError("missing %s" % yaml_path)
    if not words_path.is_file():
        raise FileNotFoundError("missing %s" % words_path)
    data = _parse_yaml_lines(yaml_path.read_text(encoding="utf-8"))
    channels = data.get("channels")
    limits = data.get("limits") or {}
    exceptions = data.get("exceptions") or {}
    if not isinstance(channels, dict) or not channels:
        raise ValueError("lint_rules.yaml: channels must be a non-empty mapping")
    if "emoji_max" not in limits:
        raise ValueError("lint_rules.yaml: limits.emoji_max is required")
    allowed = exceptions.get("allowed_placeholders") or []
    if isinstance(allowed, str):
        allowed = [allowed]
    words = [w.strip() for w in words_path.read_text(encoding="utf-8").splitlines()]
    words = [w for w in words if w and not w.startswith("#")]
    if not words:
        raise ValueError("forbidden_words.txt: empty")
    return {
        "channels": channels,
        "limits": limits,
        "exceptions": {"allowed_placeholders": allowed},
        "forbidden_words": words,
    }
