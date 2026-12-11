# Agent Rules

本文件适用于所有在本仓库工作的人和 AI 会话。

## 隐私检查（强制）

在 **commit / push / 发布 Release** 之前，必须：

1. 查看 `git status` 和 `git diff --cached`，确认只改了插件代码、测试和公开文档；
2. 运行：
   ```bash
   python scripts/privacy_check.py
   ```
3. 人工检查 diff 中是否出现：
   - 本地映射 `trigger_presets.local.json`；
   - 生成文件 `web/trigger_presets.json`；
   - 本地 LoRA 名、模型名、工作流名；
   - 参考图/音频/视频、模型索引；
   - 绝对路径或盘符路径；
   - 任何真实人物/角色/项目名。
4. 发布 Release 前，再检查一次 Release notes。

详细清单见 [PRIVACY_CHECK.md](PRIVACY_CHECK.md)。

## 不要提交

- `trigger_presets.local.json`
- `web/trigger_presets.json`
- 工作流 `.json`
- 模型 `.safetensors` / `.ckpt` / `.gguf`
- 参考图、音频、视频
- 模型/LoRA 索引

## 原则

仓库只放**通用插件代码、模板、测试和公开说明**。  
真实映射、模型清单、工作流和媒体只留在本地。
