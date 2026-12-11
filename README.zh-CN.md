# ComfyUI TriggerPreset（中文说明）

[English](README.md) · [开发日志](DEVLOG.md)

一个很小的 ComfyUI 自定义节点：读取当前工作流里已启用的 LoRA，自动输出它们的触发词，并在节点内**实时显示当前/建议强度**；另带一个**本地映射编辑器**。

仓库只放插件代码和通用模板；真实映射、工作流、模型清单都留在本地。

当前版本：**0.9.1**

## 功能

- **`TriggerAuto`**：扫描当前要执行的 prompt 里所有已启用的 LoRA（rgthree `Power Lora Loader`、核心 `LoraLoader` / `LoraLoaderModelOnly`，以及暴露相同字段的节点），输出匹配到的触发词；多个 LoRA 用逗号连接。
- **实时 `说明` 框**：列出每个 LoRA、当前强度、每条选中变体的建议强度和触发词，每 500 ms 刷新一次，不用点 Queue。
- **`TriggerPreset`**：手动下拉兜底，读 JSON 里的 `manual`。
- **节点 UI 跟随语言**：节点标题、控件、按钮和实时信息跟随 ComfyUI 的 `Comfy.Locale`（中文 / English）。
- **映射编辑器**：本地网页，选 LoRA → 加多条触发词变体 → 勾选本次要用的 → 保存，不用手写 JSON；新增 **「扫描并补充」**，一键给所有本地 LoRA 建条目，只差填触发词。

## 安装

三种方式任选一种。

**A. ComfyUI Manager（一键装，等上架后）**

1. 打开 **Manager → 安装自定义节点（Install Custom Nodes）**；
2. 搜索 `Trigger Preset`，点安装；
3. 重启 ComfyUI，浏览器按 `Ctrl + F5`。

> 注册表上架在准备中；在那之前请用方式 B 或 C。

**B. ComfyUI Manager → Install via Git URL**

1. **Manager → Install Custom Nodes → Install via Git URL**；
2. 粘贴 `https://github.com/HissMeow/comfyui-trigger-preset`；
3. 重启 ComfyUI，`Ctrl + F5`。

**C. 手动**

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/HissMeow/comfyui-trigger-preset
```

仓库根目录**就是**节点包本体（`__init__.py`、`web/`），所以文件夹叫什么都行（`comfyui-trigger-preset`、`trigger_preset` 都可以）。装完重启 ComfyUI。

## 快速开始

1. 按上面任一方式装好；
2. 打开编辑器，至少添加一个 LoRA 和它的触发词；
3. 在工作流里加节点 `触发词（自动跟 LoRA）`；
4. 把 `trigger` 输出接到 prompt 拼接节点（例如 `StringConcatenate.string_a`），再送去正向提示词；
5. 打开 LoRA，节点里的 `说明` 会立刻更新。

不建本地文件也能跑：第一次在编辑器里保存时会自动生成 `trigger_presets.local.json`。

## 节点

### TriggerAuto

| 方向 | 名称 | 说明 |
|---|---|---|
| 控件 | `补充触发词`（`extra_trigger`） | 可选，追加到输出末尾的补充触发词。 |
| 控件 | `说明` | 只显示，前端会覆盖，不用手改。 |
| 隐藏 | `prompt`、`unique_id` | ComfyUI 自动注入。 |
| 输出 | `trigger` | 所有启用 LoRA 的触发词，逗号分隔。 |
| 输出 | `info` | 多行明细，调试或接 `PreviewAny`。 |

### TriggerPreset

读当前 JSON 的 `manual`，手动选一条触发词。

## 可视化编辑

- 节点底部点 **「编辑触发词映射」**；或
- 直接打开 `http://127.0.0.1:8188/trigger_preset/editor`（加 `?lang=en` 可强制英文）。

节点跟随 ComfyUI 的语言设置（`Comfy.Locale`）；编辑器有独立的 **中文 / English** 切换，并会记住选择，也可以用 `?lang=en` 强制英文。

流程：选 LoRA → **添加 LoRA** → **+ 添加触发词** 加变体 → 勾选本次要用的 → **保存** → 刷新 ComfyUI（`Ctrl + F5`）。

编辑器只写 `trigger_presets.local.json`，不上传任何东西。它没有登录鉴权，只给本机用，不要把 ComfyUI 直接暴露到公网。

## 数据格式

`trigger_presets.local.json`（Git 忽略，优先于仓库里的 `trigger_presets.json` 模板）：

```json
{
  "manual": { "无": "" },
  "loras": {
    "你的LoRA文件名关键字": {
      "triggers": ["触发词 A", "触发词 B"],
      "strengths": ["0.75", "0.6"],
      "selected": [0, 1],
      "strength": "0.75"
    }
  }
}
```

- `loras` 的 key 是 LoRA 文件名的子串，大小写不敏感，**最长 key 优先**；
- `triggers`：这个 LoRA 的所有触发词变体；
- `strengths`：每条变体各自的建议强度，和 `triggers` 按下标对齐；
- `selected`：本次使用的下标，`[0]` 一条，`[0, 2]` 两条；
- `strength`：兼容用的全局/首选值，保存时取第一个选中变体的强度；
- 旧格式 `trigger` 仍兼容，会当成只有一条变体。

启动时会把当前生效的文件复制到 `web/trigger_presets.json` 供前端读取；该副本是生成文件，同样 Git 忽略。

## 工作流接线

```
触发词（自动跟 LoRA） ─┐
                        ├─ StringConcatenate ─→ H3 prompt
LLM 六段式输出 ─────────┘
```

- `TriggerAuto.trigger` → `StringConcatenate.string_a`
- LLM 输出 → `StringConcatenate.string_b`
- 分隔符两个换行
- 输出接 `MiniMaxH3ReferenceToVideo.prompt`

## 兼容性

| 节点 | 支持 |
|---|---|
| `Power Lora Loader (rgthree)` | ✅ 多槽、多选 |
| 核心 `LoraLoader` | ✅ |
| 核心 `LoraLoaderModelOnly` | ✅ |
| 其它暴露 `lora_name` + `strength_model` 的节点 | ✅ 大概率 |
| 其它使用 `{on, lora, strength}` 槽的节点 | ✅ 大概率 |
| 特殊自定义 stack | ⚠️ 需要适配 |

适配要同时改两处：后端 `_extract_loras()`、前端 `collectEnabled()`。

## 常见问题

| 现象 | 原因 | 处理 |
|---|---|---|
| `LoRA 节点 0 个` | 节点结构未识别 | 加适配器 |
| 列出 LoRA 但触发词为空 | 映射没匹配到 | 编辑器里加 key |
| 改了 JSON 不生效 | 浏览器缓存 | `Ctrl + F5` |
| 节点红色/找不到 | 插件没加载或 JSON 语法错 | 重启 + 看控制台 |
| `说明` 不更新 | 前端 JS 没加载 | `Ctrl + F5` |

## 仓库结构

```
comfyui-trigger-preset/
├─ __init__.py                       # TriggerAuto / TriggerPreset + 编辑器路由
├─ pyproject.toml                    # ComfyUI Registry 元数据
├─ trigger_presets.json              # 通用模板（可提交）
├─ trigger_presets.local.example.json
├─ web/
│  ├─ trigger_auto.js                # 实时「说明」框 + 编辑按钮
│  └─ editor.html                    # 映射编辑器
├─ README.md / README.zh-CN.md
└─ DEVLOG.md
```

本地生成、不提交：`trigger_presets.local.json`、`web/trigger_presets.json`；`docs/images/` 下的截图允许提交。

## 隐私

- 仓库只有插件代码和通用模板；
- 不提交 `trigger_presets.local.json`、`web/trigger_presets.json`、工作流、模型索引、参考图/音频；
- 编辑器只在本机用：无鉴权、无遥测、不外发请求。
