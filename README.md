# ComfyUI TriggerPreset

中文说明：[README.zh-CN.md](README.zh-CN.md)

Development log: [DEVLOG.md](DEVLOG.md)

A small ComfyUI custom node that reads enabled LoRAs and outputs their trigger words, with a live strength hint inside the node.

This repository contains the plugin code and a generic template only. Local mappings and workflows stay local.

## Quick start (5 steps)

1. **Copy the plugin** into `ComfyUI/custom_nodes/trigger_preset/`.
2. **Restart ComfyUI** and hard-refresh the browser (`Ctrl + F5`).
3. **Create the local mapping**: copy `trigger_presets.local.example.json` to `trigger_presets.local.json`.
4. **Edit the mapping** with your LoRA keyword, trigger phrase, and suggested strength:

   ```json
   {
     "manual": { "none": "" },
     "loras": {
       "your_lora_filename_key": {
         "triggers": ["trigger A", "trigger B"],
         "selected": [0],
         "strength": "0.4-0.6"
       }
     }
   }
   ```

   `selected` contains the variant indexes used for this run: `[0]` uses the first only, `[0, 2]` uses the first and third.

5. **Wire it up**: add the `触发词（自动跟 LoRA）` node (Trigger words, auto-follow LoRA), connect its `trigger` output to a prompt-concatenation node (for example `StringConcatenate`), enable a LoRA, and check the `说明` (Info) widget.

> `trigger_presets.json` is only a template; `trigger_presets.local.json` is your real mapping and is never committed.

## Visual editor

After restarting ComfyUI:

- Click **编辑触发词映射** at the bottom of the `TriggerAuto` node;
- or open `http://127.0.0.1:8188/trigger_preset/editor`.

The page lists current mappings and local LoRA files:

1. Pick a LoRA and click **添加 LoRA**;
2. Click **+ 添加触发词** to add multiple variants;
3. Check the variant(s) to use for this run (multi-select allowed);
4. Fill the suggested strength and click **保存**.

Refresh the ComfyUI page (`Ctrl + F5`) after saving. The editor only writes `trigger_presets.local.json`.

## Contents

```
custom_nodes/trigger_preset/
  ├─ __init__.py              # TriggerAuto / TriggerPreset
  ├─ trigger_presets.json     # generic template (safe to commit)
  ├─ README.md                # development notes
  └─ web/trigger_auto.js      # live "说明" widget
```

## Install

1. Copy `custom_nodes/trigger_preset` into `ComfyUI/custom_nodes/`.
2. Restart ComfyUI.
3. Hard-refresh the browser (`Ctrl + F5`).

## How it works

- `TriggerAuto` scans the running prompt for enabled LoRAs:
  - rgthree `Power Lora Loader (rgthree)` slot objects;
  - core `LoraLoader` / `LoraLoaderModelOnly` (`lora_name` + `strength_model`);
  - other nodes exposing the same fields.
- It looks up each LoRA filename in `trigger_presets.json` (or the local override) and outputs matching trigger words.
- The frontend updates the node's `说明` widget every 500 ms, before queueing.

## Local data (not committed)

Create this file next to the plugin if you want real mappings:

```
custom_nodes/trigger_preset/trigger_presets.local.json
```

It is ignored by Git and takes priority over the generic `trigger_presets.json`. Shape:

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

- `triggers`: all variants for this LoRA.
- `selected`: variant indexes used for this run (`[0]` = first only, `[0, 2]` = first and third).
- `strength`: display-only suggested strength.
- The older single `trigger` field is still supported and treated as one variant.

`web/trigger_presets.json` is generated automatically from the active file at startup; it is also ignored.

## Notes

- No model weights, no `models/`, no `_archive/`, no `_trash/`, no generated videos.
- Local overrides and workflows are not committed; keep them out of the repository.
