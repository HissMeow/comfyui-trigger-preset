# ComfyUI TriggerPreset（中文说明）

一个很小的 ComfyUI 自定义节点：读取当前工作流里已启用的 LoRA，自动输出它们的触发词，并在节点内实时显示当前/建议强度。

本仓库只包含插件代码和通用模板；本地映射和工作流保留在本地。

开发日志：[DEVLOG.md](DEVLOG.md)

## 快速开始（5 步）

1. **放插件**：把 `custom_nodes/trigger_preset` 复制到 `ComfyUI/custom_nodes/`。
2. **重启**：重启 ComfyUI，浏览器按 `Ctrl + F5`。
3. **建本地映射**：在插件目录里复制 `trigger_presets.local.example.json` → `trigger_presets.local.json`。
4. **改映射**：把示例换成你的 LoRA 关键字、触发词、建议强度：

   ```json
   {
     "manual": { "无": "" },
     "loras": {
       "你的LoRA文件名关键字": {
         "triggers": ["触发词 A", "触发词 B"],
         "selected": [0],
         "strength": "0.4–0.6"
       }
     }
   }
   ```

   `selected` 是本次使用的下标：`[0]` 只用第一条，`[0, 2]` 同时用第一和第三条。

5. **接工作流**：添加节点 `触发词（自动跟 LoRA）`，把 `trigger` 接到 prompt 拼接节点；打开 LoRA，节点里的 `说明` 会实时显示触发词和强度。

> `trigger_presets.json` 只是模板；`trigger_presets.local.json` 才是你的真实映射，Git 不会上传。

## 可视化编辑

重启 ComfyUI 后：

- 在 `TriggerAuto` 节点底部点 **「编辑触发词映射」**；
- 或直接打开 `http://127.0.0.1:8188/trigger_preset/editor`。

页面会列出当前映射和本地 LoRA 文件：

1. 选一个 LoRA，点「添加 LoRA」；
2. 点「+ 添加触发词」可以加多条变体；
3. 勾选本次要用的触发词（可多选）；
4. 填建议强度，点「保存」。

保存后刷新 ComfyUI 页面（`Ctrl + F5`）即可生效。编辑器只写 `trigger_presets.local.json`，不会上传。

## 目录

```
custom_nodes/trigger_preset/
  ├─ __init__.py              # TriggerAuto / TriggerPreset
  ├─ trigger_presets.json     # 通用模板（可提交）
  ├─ README.md                # 英文开发说明
  └─ web/trigger_auto.js      # 前端实时「说明」框
```

## 安装

1. 把 `custom_nodes/trigger_preset` 复制到 ComfyUI：
   ```
   ComfyUI/custom_nodes/trigger_preset/
   ```
2. 重启 ComfyUI；
3. 浏览器按 `Ctrl + F5` 强制刷新。

## 功能

### TriggerAuto（自动跟 LoRA）

- 扫描当前 prompt 里所有已启用的 LoRA：
  - rgthree `Power Lora Loader (rgthree)` 的槽对象；
  - 核心 `LoraLoader` / `LoraLoaderModelOnly` 的 `lora_name` + `strength_model`；
  - 其它暴露相同字段的节点。
- 按 LoRA 文件名去 `trigger_presets.json` 或本地覆盖文件里匹配触发词；
- 多个 LoRA 会输出多个触发词，用逗号连接；
- 节点里的 `说明` 框会实时显示：
  - LoRA 文件名；
  - 当前强度；
  - 建议强度；
  - 触发词。

### TriggerPreset（手动下拉）

- 从 `manual` 里手动选择触发词；
- 作为自动模式失败时的备用方案。

## 本地数据（不提交到 Git）

在插件目录下创建：

```
custom_nodes/trigger_preset/trigger_presets.local.json
```

它会被 Git 忽略，并优先于通用模板。格式：

```json
{
  "manual": {
    "none": "",
    "example": "example trigger"
  },
  "loras": {
    "example_lora_key": {
      "triggers": ["example trigger A", "example trigger B"],
      "selected": [0],
      "strength": "0.4-0.6"
    }
  }
}
```

- `manual`：手动下拉选项；
- `loras`：按 LoRA 文件名子串匹配，最长 key 优先；
- `triggers`：这个 LoRA 的所有触发词变体；
- `selected`：本次使用的下标，`[0]` 一条，`[0, 2]` 多条；
- `strength`：建议强度说明，只显示，不参与计算；
- 旧格式 `trigger` 仍然兼容，会自动当成只有一条变体。

`web/trigger_presets.json` 会在启动时从当前生效的文件自动复制，供前端读取；它同样被 Git 忽略。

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

## 前端实时说明

`web/trigger_auto.js`：

- 每 500 ms 扫描一次画布；
- 优先读 `node.widgets[].value`（rgthree 的实时槽状态）；
- 同时读 `node.widgets_values` 作为兜底；
- 更新 `TriggerAuto` 节点的 `说明` widget；
- 不需要点 Queue。

## 常见问题

| 现象 | 原因 | 处理 |
|---|---|---|
| `LoRA 节点 0 个` | 节点结构未识别 | 加适配器 |
| 列出 LoRA 但触发词为空 | 映射没匹配到 | 在本地 JSON 加 key |
| 改了 JSON 不生效 | 浏览器缓存 | `Ctrl + F5` |
| 节点红色/找不到 | 插件没加载或 JSON 语法错 | 重启 + 看控制台 |
| `说明` 不更新 | JS 没加载 | `Ctrl + F5` |

## 隐私

- 本仓库只放插件代码和通用模板；
- 不提交 `trigger_presets.local.json`、`web/trigger_presets.json`、工作流、模型索引、参考图/音频；
- 本地映射和工作流不会提交到仓库；请继续保持不提交。

English: [README.md](README.md)
