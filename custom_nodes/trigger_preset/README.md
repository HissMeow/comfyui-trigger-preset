# TriggerPreset / TriggerAuto

ComfyUI custom node for LoRA trigger phrases and live strength hints.

## Files

```
__init__.py              # TriggerAuto / TriggerPreset
trigger_presets.json     # generic template
trigger_presets.local.json (optional, gitignored)  # real local mapping
web/trigger_auto.js      # frontend live "说明" widget
web/trigger_presets.json # generated at startup, gitignored
```

## Nodes

### TriggerAuto

Inputs (widgets):

- `extra_trigger`: optional extra trigger phrase.
- `说明`: display-only; the frontend updates it with current LoRA/strength.

Hidden inputs:

- `prompt`: ComfyUI API prompt.
- `unique_id`: node id.

Outputs:

- `trigger`: comma-separated trigger phrases for enabled LoRAs.
- `info`: multi-line detail for debugging or PreviewAny.

### TriggerPreset

A manual dropdown over `manual` in the active JSON.

## Data format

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

- `triggers`: all variants for the LoRA.
- `selected`: indexes used for this run; `[0]` = first only, `[0, 2]` = first and third.
- `strength`: display-only suggestion.
- Legacy `trigger` is still accepted and treated as one variant.

`loras` keys are case-insensitive substrings of the LoRA filename. The longest matching key wins.

## Local override

`trigger_presets.local.json` is optional and takes priority over `trigger_presets.json`.
It is ignored by Git, so real filenames and notes never need to be committed.

At startup the active file is copied to `web/trigger_presets.json` for the frontend fetch.

## Compatibility

- `Power Lora Loader (rgthree)` slot objects: `{ on, lora, strength }`
- Core `LoraLoader` / `LoraLoaderModelOnly`: `lora_name` + `strength_model`
- Other nodes exposing the same fields

Custom stack nodes with a different state shape need an adapter in both:

- backend `_extract_loras()`
- frontend `collectEnabled()`

## Frontend

`web/trigger_auto.js`:

- reads `node.widgets[].value` (live custom widget state);
- falls back to `node.widgets_values`;
- updates the `说明` widget every 500 ms;
- does not require queueing.

## Troubleshooting

- `LoRA 节点 0 个`: the node shape was not recognized; add an adapter.
- LoRA listed but no trigger: add a matching key in the local JSON.
- JSON changes not visible: `Ctrl + F5`.
- Node red/missing: check folder layout and restart ComfyUI.
