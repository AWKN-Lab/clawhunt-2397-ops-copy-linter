"""OpsCopyLinter：运营文案后置检查器（ClawHunt #2397，S5-OPS-006）。

用法：
    from ops_copy_linter import OpsCopyLinter
    linter = OpsCopyLinter()
    issues = linter.check("xiaohongshu", {"title": "...", "body": "...", "tags": [...]})
"""

from .linter import LintIssue, OpsCopyLinter, check

__all__ = ["LintIssue", "OpsCopyLinter", "check"]
