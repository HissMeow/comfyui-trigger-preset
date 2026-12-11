# 隐私检查清单

任何会话在 **commit / push / 发布 Release** 前，按顺序执行。

## 1. 看变更

```bash
git status --short
git diff --cached --stat
git diff --cached
```

确认只改了：

- 插件代码；
- 测试；
- README / DEVLOG / AGENTS 等公开文档。

## 2. 自动检查

```bash
python scripts/privacy_check.py
```

检查内容：

- 是否跟踪了本地映射或 web 生成文件；
- 是否跟踪了模型/工作流/图片/音频/视频；
- 文本里是否有盘符绝对路径；
- `.gitignore` 是否还包含本地文件规则。

有输出 `FAIL` 就不要 commit。

## 3. 人工看 diff

重点找：

- 真实 LoRA 名 / 模型名 / 工作流名；
- 参考图、音频、视频文件名；
- 本地路径、盘符、用户名；
- 真实人物、角色、项目名；
- `trigger_presets.local.json`、`web/trigger_presets.json`。

自动脚本查不到“真实名称”，这一项必须人看。

## 4. Release 前再查

- Release notes 是否包含本地信息；
- 附件/截图是否干净；
- tag 指向的 commit 是否通过上面的检查。

## 5. 发现问题

- 不要 push；
- 从暂存区移除；
- 必要时 amend 或新 commit；
- 已经 push 的，先评估是否需要重写历史，不要直接 force push。

## 原则

> 仓库只放通用插件、模板、测试和公开说明。  
> 本地映射、模型、工作流、媒体、真实名称只留本地。
