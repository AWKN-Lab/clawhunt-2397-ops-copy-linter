"""AC4：修改配置文件中的字数上限后无需改代码即可生效（单元测试）。

做法：把 config/ops 整目录拷到临时目录，只改 YAML 里的数字（与词表），
用新目录新建检查器；代码一行不改。
"""

import shutil
from pathlib import Path

from ops_copy_linter import OpsCopyLinter
from ops_copy_linter.config import default_config_dir

BODY = {"title": "测" * 15, "body": "正文", "tags": []}


def _copy_config(tmp_path):
    target = tmp_path / "ops"
    shutil.copytree(default_config_dir(), target)
    return target


def test_changed_title_limit_takes_effect(tmp_path):
    config_dir = _copy_config(tmp_path)
    yaml_path = config_dir / "lint_rules.yaml"
    text = yaml_path.read_text(encoding="utf-8")
    assert "title: 20" in text
    yaml_path.write_text(text.replace("title: 20", "title: 10", 1), encoding="utf-8")
    linter = OpsCopyLinter(config_dir=config_dir)
    hit = [i for i in linter.check("xiaohongshu", BODY) if i.code == "LENGTH_EXCEEDED"]
    assert len(hit) == 1 and hit[0].severity == "error" and hit[0].path == "title"


def test_original_limit_still_passes_same_text():
    # 同一段 15 字标题，在默认配置（上限 20 字）下不超限。
    linter = OpsCopyLinter()
    assert [i for i in linter.check("xiaohongshu", BODY)
            if i.code == "LENGTH_EXCEEDED"] == []


def test_added_forbidden_word_takes_effect(tmp_path):
    config_dir = _copy_config(tmp_path)
    words_path = config_dir / "forbidden_words.txt"
    words_path.write_text(
        words_path.read_text(encoding="utf-8") + "绝无仅有\n", encoding="utf-8")
    linter = OpsCopyLinter(config_dir=config_dir)
    issues = linter.check("xiaohongshu", {"title": "绝无仅有的机会", "body": "正文", "tags": []})
    hit = [i for i in issues if i.code == "FORBIDDEN_WORD"]
    assert len(hit) == 1 and hit[0].severity == "error"
