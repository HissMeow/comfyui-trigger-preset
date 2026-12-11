# ComfyUI TriggerPreset

[中文说明](README.zh-CN.md) · [Development log](DEVLOG.md)

A tiny ComfyUI custom node that reads the LoRAs enabled in your workflow and outputs their trigger words, with a **live strength hint inside the node** and a **local mapping editor**.

Current version: **0.9.0**

The repository ships plugin code and a generic template only. Your real mappings, workflows and model list stay local.

## Features

- **`TriggerAuto`** — scans the running prompt for enabled LoRAs (rgthree `Power Lora Loader`, core `LoraLoader` / `LoraLoaderModelOnly`, and any node exposing the same fields), then outputs the matching trigger words. Multiple LoRAs are joined with commas.
- **Live info widget** — the `说明` (Info) widget shows each LoRA, its current strength, each active variant's suggested strength and trigger words, updated every 500 ms without queueing.
- **`TriggerPreset`** — manual dropdown fallback driven by `manual` in the JSON.
- **Node UI i18n** — node title, widget labels, buttons and live info follow ComfyUI's locale (中文 / English).
- **Mapping editor** — a local web page to pick a LoRA, add several trigger-word variants, tick the ones to use this run, and save. **Scan & add missing** creates an entry for every local LoRA so you only need to fill in the words. No hand-edited JSON required.

## Install

Pick one of the three options.

**A. ComfyUI Manager (one click, once published)**

1. Open **Manager → Install Custom Nodes**.
2. Search for `Trigger Preset` and click **Install**.
3. Restart ComfyUI and hard-refresh the browser (`Ctrl + F5`).

> The registry listing is being prepared; until it is live, use option B or C.

**B. ComfyUI Manager → Install via Git URL**

1. **Manager → Install Custom Nodes → Install via Git URL**.
2. Paste `https://github.com/HissMeow/comfyui-trigger-preset`.
3. Restart ComfyUI and hard-refresh (`Ctrl + F5`).

**C. Manual**

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/HissMeow/comfyui-trigger-preset
```

The repository root **is** the node package (`__init__.py`, `web/`), so the folder name is free — `comfyui-trigger-preset`, `trigger_preset`, anything. Restart ComfyUI afterwards.

## Quick start

1. Install as above.
2. Open the editor (see below) and add at least one LoRA with a trigger phrase.
3. Add the `触发词（自动跟 LoRA）` node (Trigger words, auto-follow LoRA) to your graph.
4. Connect its `trigger` output to a prompt-concatenation node (e.g. `StringConcatenate.string_a`) and feed the positive prompt from there.
5. Enable a LoRA and watch the `说明` (Info) widget update instantly.

No local file is required to start: the editor creates `trigger_presets.local.json` on first save.

## Nodes

### TriggerAuto

| Direction | Name | Notes |
|---|---|---|
| widget | `补充触发词` (`extra_trigger`) | Optional extra phrase appended to the output. |
| widget | `说明` | Display-only; the frontend overwrites it. |
| hidden | `prompt`, `unique_id` | Provided by ComfyUI. |
| output | `trigger` | Comma-separated trigger words of all enabled LoRAs. |
| output | `info` | Multi-line detail, useful with `PreviewAny`. |

### TriggerPreset

A manual dropdown over the `manual` section of the active JSON.

## Visual editor

- Click **编辑触发词映射** at the bottom of the `TriggerAuto` node, or
- open `http://127.0.0.1:8188/trigger_preset/editor` (append `?lang=en` for English).

The node UI follows ComfyUI's language setting (`Comfy.Locale`). The editor has its own **中文 / English** switch and remembers the choice; append `?lang=en` to force English.

Then: pick a LoRA → **添加 LoRA** → **+ 添加触发词** for extra variants → tick the variant(s) to use → **保存**. Refresh ComfyUI (`Ctrl + F5`) to pick up the change.

The editor only writes `trigger_presets.local.json`; nothing is uploaded. It has no authentication, so keep it on localhost (do not expose your ComfyUI instance to the internet).

### UI label reference (中文 ↔ English)

When ComfyUI is set to English, the node labels switch automatically. This table maps the Chinese labels:

| 中文 UI | English meaning |
|---|---|
| 触发词（自动跟 LoRA） | TriggerAuto node — trigger words, auto-follow LoRA |
| 触发词预设（手动下拉） | TriggerPreset node — manual dropdown |
| 说明 | Info widget (live strength / trigger hint) |
| 触发词 | trigger word / trigger phrase |
| 变体 | variant (one LoRA can have several trigger phrases) |
| 编辑触发词映射 | Edit trigger mapping (opens the editor) |
| 添加 LoRA | Add LoRA |
| + 添加触发词 | + Add trigger variant |
| 建议强度 | Suggested strength (display only) |
| 勾选本次使用 | Tick the variants to use this run |
| 保存 | Save |
| 删除条目 | Delete entry |
| 已启用 LoRA（自动读取） | Enabled LoRAs (read automatically) |
| 当前强度 | Current strength |
| 未收录 | Not in the mapping yet |
| LoRA 节点 N 个 | N LoRA nodes found on the canvas |

## Data format

`trigger_presets.local.json` (git-ignored, takes priority over the bundled `trigger_presets.json` template):

```json
{
  "manual": { "none": "" },
  "loras": {
    "your_lora_filename_key": {
      "triggers": ["trigger A", "trigger B"],
      "strengths": ["0.75", "0.6"],
      "selected": [0, 1],
      "strength": "0.75"
    }
  }
}
```

- `loras` keys are case-insensitive substrings of the LoRA filename; the **longest** matching key wins.
- `triggers` — every variant for that LoRA.
- `strengths` — per-variant suggested strengths, aligned with `triggers` by index.
- `selected` — variant indexes used for this run: `[0]` = first only, `[0, 2]` = first and third.
- `strength` — legacy/global fallback; set to the first selected variant's strength for compatibility.
- Legacy single `trigger` field is still accepted and treated as one variant.

At startup the active file is copied to `web/trigger_presets.json` so the frontend can fetch it. That copy is generated and also git-ignored.

## Compatibility

| Node | Support |
|---|---|
| `Power Lora Loader (rgthree)` | ✅ multi-slot, multi-select |
| Core `LoraLoader` | ✅ |
| Core `LoraLoaderModelOnly` | ✅ |
| Other nodes exposing `lora_name` + `strength_model` | ✅ likely |
| Other nodes using `{on, lora, strength}` slots | ✅ likely |
| Custom stack nodes with a different state shape | ⚠️ needs an adapter |

An adapter means a small change in both `_extract_loras()` (backend) and `collectEnabled()` (frontend).

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `LoRA 节点 0 个` | Node shape not recognised | Add an adapter |
| LoRA listed but no trigger word | No matching key in the mapping | Add a key in the editor |
| Mapping changes not applied | Browser cache | `Ctrl + F5` |
| Node missing / red | Plugin not loaded, or JSON syntax error | Restart, check the console |
| `说明` never updates | Frontend JS not loaded | `Ctrl + F5` |

## Repository layout

```
comfyui-trigger-preset/
├─ __init__.py                       # TriggerAuto / TriggerPreset + editor routes
├─ pyproject.toml                    # ComfyUI Registry metadata
├─ trigger_presets.json              # generic template (committed)
├─ trigger_presets.local.example.json
├─ web/
│  ├─ trigger_auto.js                # live 说明 widget + editor button
│  └─ editor.html                    # mapping editor
├─ README.md / README.zh-CN.md
└─ DEVLOG.md
```

Generated or local-only (never committed): `trigger_presets.local.json`, `web/trigger_presets.json`, `docs/images/` screenshots are allowed.

## Privacy

- Only plugin code and the generic template live here.
- `trigger_presets.local.json`, `web/trigger_presets.json`, workflows, model indexes and reference media are never committed.
- The editor is local-only by design: no auth, no telemetry, no outbound requests.
