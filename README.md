# clawhunt-2397-ops-copy-linter

ClawHunt #2397（S5-OPS-006）样品仓库：会员空间平台 · 运营文案后置检查器——
极限词、字数、话题标签与残留占位符。

## 一句话方案

实现纯函数 `OpsCopyLinter.check(channel, content_json) -> list[LintIssue(code, severity, path, message)]`，
规则全部配置化（`config/ops/lint_rules.yaml` 与 `forbidden_words.txt`）。
只检查、不修改内容、不发送任何内容；检查结果随草稿进入复核队列展示。

## 六类规则

| # | 规则 | 严重度 |
|---|---|---|
| 1 | 广告法极限词命中（词表见 `config/ops/forbidden_words.txt`：最、第一、顶级、国家级、唯一、最佳、首家、独家） | error |
| 2 | 分渠道字数超限：公众号标题 64 字、摘要 120 字；小红书标题 20 字、正文 1000 字、话题标签 10 个；社群短文案 300 字；订阅消息单字段 20 字 | error |
| 3 | 残留占位符：`[[PHONE_1]]` 一类脱敏占位符、未渲染的 `{{变量}}`；`{{signup_link}}` 除外 | error |
| 4 | 出现输入中没有的数字或百分比 | warn |
| 5 | emoji 超过 8 个 | warn |
| 6 | 出现任何 URL（报名入口只能用 `{{signup_link}}`） | error |

## 用法

```python
from ops_copy_linter import OpsCopyLinter

linter = OpsCopyLinter()
issues = linter.check("xiaohongshu", {
    "title": "会员空间春季分享会",
    "body": "报名请点 {{signup_link}}",
    "tags": ["分享", "会员"],
})
for issue in issues:
    print(issue.code, issue.severity, issue.path, issue.message)
```

`content_json` 形状（dict，字段名按渠道）：

- `wechat_mp`（公众号）：`{"title": 标题, "summary": 摘要}`
- `xiaohongshu`（小红书）：`{"title": 标题, "body": 正文, "tags": [话题标签, ...]}`
- `community`（社群）：`{"text": 短文案}`
- `subscription`（订阅消息）：`{任意字段名: 单字段文本, ...}`，每字段不超过 20 字
- 另可带 `"source"`（或 `"input_text"`）：文案所依据的输入原文，用于规则 4
  的数字比对；不带 `source` 时规则 4 跳过，不误报。

字数按字符数计（含标点与空格）。`tags` 给 list 时按条数计，给字符串时
按中文逗号、英文逗号、顿号或空白切分后计条数。

## 配置化

- 字数上限、emoji 上限、允许的占位符例外都在 `config/ops/lint_rules.yaml`；
  极限词在 `config/ops/forbidden_words.txt`（每行一个，按子串匹配）。
- 改配置文件无需改代码：AC4 测试把配置拷到临时目录、只改数字与词表，
  新建检查器即生效，代码一行不改。
- “最”的匹配排除常见非极限用法（最后、最终、最近、最晚、最先、最初），
  其余词按子串匹配；YAML 解析器只支持本样品用到的子集（嵌套 mapping、
  标量列表、整数与字符串标量），不在子集内的写法直接报 ValueError，不静默猜。
- 规则 4 只比对数字与百分比（数值 + 是否带百分号），不识别中文数字；
  数字出现在 URL 里时不另外报 warn（URL 本身已报 error）。

## 运行与测试

一键复跑（pytest + 变异自证 + MANIFEST 校验）：

```bash
bash setup.sh
```

实测（Python 3.12.3，pytest 9.2.0，纯标准库，无真实接口、无真实数据库）：

- pytest：48 passed in 0.07s（AC1 六规则 24 项、AC2 4 项、AC3 4 项、AC4 3 项、通用行为 13 项）
- 变异自证：MUTATION CHECK: PASS（A 相 48 passed；B 相 M1 字数检查恒不过后 AC2 测试 3 failed，M2 占位符例外放行全部变量后 AC3 测试 1 failed；C 相原文件 SHA256 未变，48 passed）
- MANIFEST：见 `MANIFEST.sha256`（`sha256sum -c` 全 OK；`MANIFEST.sha256` 自身与自测输出日志 `evidence/selftest-setup-sh-20261127.log` 不进清单——后者是自测的输出文件，写入即改变自身哈希，无法列入清单自证）

证据日志在 `evidence/`：`pytest-20261127.log`、`mutation-20261127.log`、
`selftest-setup-sh-20261127.log`。

全新克隆验证：HEAD 35803a43 上全新克隆、bash setup.sh 实测 SELFTEST: PASS（48 passed、MUTATION CHECK: PASS、MANIFEST 全 OK）。

## 对接点（生产集成时）

- 检查器不依赖其它工单接口；检查结果随草稿进入复核队列展示，复核队列
  本身是其它工单的范围，本样品只输出 `LintIssue` 列表。
- 只用虚构测试数据，不出现客户名称与任何真实个人信息。

## 范围限制

样品只覆盖本单范围（检查器代码、规则配置文件、极限词表、单元测试、
README），不含复核队列展示、不含真实业务数据接入、不含平台集成；
emoji 计数用常见表情区间的粗略范围，不追求逐个码点精确分类。
