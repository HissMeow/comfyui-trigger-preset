# -*- coding: utf-8 -*-
"""Tiny ComfyUI custom node: trigger phrases for MiniMax-H3 LoRAs.

- TriggerPreset: manual dropdown (kept for fallback/manual use).
- TriggerAuto: reads enabled LoRAs from every "Power Lora Loader (rgthree)" in the
  running prompt, outputs their trigger phrases, and reports current/recommended strengths.

This repository root *is* the node folder: drop the folder into ComfyUI/custom_nodes/,
or install it through ComfyUI Manager. It does not modify ComfyUI core or other plugins.
"""
import json
import os
import shutil

__version__ = "0.9.1"

_BASE = os.path.dirname(os.path.abspath(__file__))
_PRESETS_FILE = os.path.join(_BASE, "trigger_presets.json")
_LOCAL_PRESETS = os.path.join(_BASE, "trigger_presets.local.json")
_WEB_DIR = os.path.join(_BASE, "web")
_WEB_JSON = os.path.join(_WEB_DIR, "trigger_presets.json")
WEB_DIRECTORY = "./web"


def _active_presets():
    """Prefer the gitignored local override; fall back to the generic template."""
    return _LOCAL_PRESETS if os.path.exists(_LOCAL_PRESETS) else _PRESETS_FILE


# The frontend reads a copy served from /extensions/trigger_preset/.
try:
    os.makedirs(_WEB_DIR, exist_ok=True)
    if os.path.exists(_active_presets()):
        shutil.copyfile(_active_presets(), _WEB_JSON)
except Exception:
    pass

_DEFAULT_MANUAL = {
    "无": "",
    "示例 - 触发词": "example trigger",
}


def _normalize_entry(value):
    if isinstance(value, dict):
        legacy = str(value.get("trigger", "")).strip()
        global_strength = str(value.get("strength", "")).strip()
        raw_triggers = value.get("triggers")
        raw_strengths = value.get("strengths")
        strengths_by_position = raw_strengths if isinstance(raw_strengths, list) else []
        if isinstance(raw_triggers, list):
            # Blank variants are dropped, so their indexes are remapped instead of
            # being shifted: a hand-edited ["a", "", "c"] + selected [2] must still
            # mean "c", not "no trigger". Strengths are kept aligned by position.
            triggers = []
            strengths = []
            remap = {}
            for position, item in enumerate(raw_triggers):
                text = str(item).strip()
                if text:
                    remap[position] = len(triggers)
                    triggers.append(text)
                    if position < len(strengths_by_position):
                        strengths.append(str(strengths_by_position[position]).strip())
                    else:
                        strengths.append(global_strength)
        else:
            triggers = [legacy] if legacy else []
            strengths = [global_strength] if triggers else []
            remap = {0: 0} if triggers else {}
        raw_selected = value.get("selected")
        has_selected = isinstance(raw_selected, list)
        selected = []
        if has_selected:
            for item in raw_selected:
                try:
                    index = int(item)
                except Exception:
                    continue
                index = remap.get(index)
                if index is not None and index not in selected:
                    selected.append(index)
        if not has_selected and triggers:
            selected = [0]
        if selected:
            first = triggers[selected[0]]
            first_strength = strengths[selected[0]]
        elif has_selected:
            first = ""
            first_strength = ""
        else:
            first = legacy or (triggers[0] if triggers else "")
            first_strength = strengths[0] if strengths else global_strength
        return {
            "trigger": first,
            "triggers": triggers,
            "strengths": strengths,
            "selected": selected,
            "strength": first_strength,
        }
    text = str(value).strip()
    return {
        "trigger": text,
        "triggers": [text] if text else [],
        "strengths": [""] if text else [],
        "selected": [0] if text else [],
        "strength": "",
    }


def _entry_pairs(entry):
    triggers = entry.get("triggers") or []
    strengths = entry.get("strengths") or []
    selected = entry.get("selected")
    if not isinstance(selected, list):
        selected = list(range(len(triggers)))
    out = []
    for item in selected:
        try:
            index = int(item)
        except Exception:
            continue
        if 0 <= index < len(triggers):
            text = str(triggers[index]).strip()
            if not text:
                continue
            strength = strengths[index] if index < len(strengths) else entry.get("strength", "")
            pair = (text, str(strength).strip())
            if pair not in out:
                out.append(pair)
    if not out and not triggers:
        legacy = str(entry.get("trigger", "")).strip()
        if legacy:
            out = [(legacy, str(entry.get("strength", "")).strip())]
    return out


def _entry_triggers(entry):
    return [text for text, _ in _entry_pairs(entry)]


def _parse_variant_selection(text):
    if not text:
        return {}
    try:
        data = json.loads(text)
    except Exception:
        return {}
    if not isinstance(data, dict):
        return {}
    out = {}
    for key, values in data.items():
        if not isinstance(values, list):
            continue
        clean = []
        for item in values:
            try:
                index = int(item)
            except Exception:
                continue
            if index >= 0 and index not in clean:
                clean.append(index)
        out[str(key)] = clean
    return out


def _load():
    try:
        with open(_active_presets(), "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict) and ("manual" in data or "loras" in data):
            manual = {str(k): str(v) for k, v in (data.get("manual") or {}).items()}
            loras = {}
            for k, v in (data.get("loras") or {}).items():
                loras[str(k)] = _normalize_entry(v)
            return manual or dict(_DEFAULT_MANUAL), loras
        if isinstance(data, dict) and data:
            return {str(k): str(v) for k, v in data.items()}, {}
    except Exception:
        pass
    return dict(_DEFAULT_MANUAL), {}


def _match_lora_entry(name, loras):
    """Most specific substring match wins (longer key first)."""
    if not name:
        return "", {}
    low = name.lower().replace("\\", "/")
    base = low.rsplit("/", 1)[-1]
    for key in sorted(loras.keys(), key=len, reverse=True):
        k = key.lower()
        if k in low or k in base:
            return key, loras[key]
    return "", {}


def _match_lora(name, loras):
    return _match_lora_entry(name, loras)[1]


def _extract_loras(node):
    """Read enabled LoRAs from either a stack slot dict or a single lora_name input."""
    inputs = node.get("inputs") or {}
    found = []
    # rgthree Power Lora Loader and similar stack nodes
    for value in inputs.values():
        if not isinstance(value, dict) or not value.get("lora"):
            continue
        if not value.get("on"):
            continue
        try:
            strength = float(value.get("strength") or 0)
        except Exception:
            strength = 0.0
        if strength:
            found.append((str(value["lora"]), strength))
    # core LoraLoader / LoraLoaderModelOnly
    lora = inputs.get("lora_name")
    if isinstance(lora, str) and lora and lora.lower() != "none":
        raw = inputs.get("strength_model", inputs.get("strength", 1))
        try:
            strength = float(raw or 0)
        except Exception:
            strength = 0.0
        if strength:
            found.append((lora, strength))
    return found


class TriggerPreset:
    @classmethod
    def INPUT_TYPES(cls):
        manual, _ = _load()
        keys = list(manual.keys())
        return {"required": {"preset": (keys, {"default": keys[0]})}}

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("trigger",)
    FUNCTION = "get_trigger"
    CATEGORY = "utils"
    DESCRIPTION = "手动选择触发词；自动模式请用「触发词（自动跟 LoRA）」。"

    def get_trigger(self, preset):
        manual, _ = _load()
        return (manual.get(preset, ""),)


class TriggerAuto:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "extra_trigger": ("STRING", {
                    "default": "",
                    "multiline": True,
                    "tooltip": "手动补充触发词；自动匹配不到的 LoRA 可写这里，会追加到输出末尾。",
                }),
                "说明": ("STRING", {
                    "default": "选择 LoRA 后这里实时显示建议强度",
                    "multiline": True,
                    "tooltip": "前端会自动更新；不用手改。",
                }),
            },
            "optional": {
                "补充触发词": ("STRING", {
                    "default": "",
                    "multiline": True,
                    "tooltip": "手动追加的触发词；会加在自动选择的结果后面。",
                }),
                "变体选择": ("STRING", {
                    "default": "",
                    "multiline": True,
                    "tooltip": "节点内选择器自动写入；JSON: {\"LoRA key\": [0,1]}。留空则用编辑器里的勾选。",
                }),
            },
            "hidden": {"prompt": "PROMPT", "unique_id": "UNIQUE_ID"},
        }

    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("trigger", "info")
    FUNCTION = "run"
    CATEGORY = "utils"
    DESCRIPTION = (
        "自动读取已启用的 LoRA（支持 rgthree Power Lora Loader、"
        "核心 LoraLoader / LoraLoaderModelOnly），输出对应触发词；"
        "多选 LoRA 会输出多个触发词。节点内的「说明」框会实时显示当前/建议强度。"
    )

    def run(self, extra_trigger="", 说明="", 补充触发词="", 变体选择="", prompt=None, unique_id=None, **kwargs):
        _, loras = _load()
        overrides = _parse_variant_selection(变体选择)
        found = []
        seen = set()
        if isinstance(prompt, dict):
            for node in prompt.values():
                if not isinstance(node, dict):
                    continue
                for lname, strength in _extract_loras(node):
                    if not lname or lname.lower() in seen:
                        continue
                    seen.add(lname.lower())
                    key, entry = _match_lora_entry(lname, loras)
                    override = overrides.get(key)
                    if override is None and key:
                        for k, v in overrides.items():
                            if k.lower() == key.lower():
                                override = v
                                break
                    if override is not None:
                        entry = dict(entry or {})
                        entry["selected"] = override
                    found.append((lname, strength, key, entry))

        triggers = []
        for _, _, _, entry in found:
            for trig in _entry_triggers(entry or {}):
                if trig not in triggers:
                    triggers.append(trig)
        display = (extra_trigger or "").strip()
        if display:
            # 新 UI 把 extra_trigger 当作「已选提示词」只读显示；只有它不等于
            # 自动结果时，才当作旧版手动追加处理。
            if display != ", ".join(triggers) and display not in triggers:
                triggers.append(display)
        manual = (补充触发词 or "").strip()
        if manual and manual not in triggers:
            triggers.append(manual)

        if not found:
            info = (
                "未检测到启用的 LoRA。\n"
                "在「风格 LoRA（多选）」里打开开关，这里会自动显示触发词和强度。"
            )
        else:
            lines = ["已启用 LoRA（自动读取）："]
            for lname, strength, _key, entry in found:
                entry = entry or {}
                active = _entry_pairs(entry)
                lines.append(f"- {os.path.basename(lname)}")
                lines.append(f"  当前强度 {strength:g}")
                if active:
                    shown = ", ".join(f"{text}（建议 {s or '未填'}）" for text, s in active)
                else:
                    shown = "无"
                lines.append(f"  触发词: {shown}")
                variants = entry.get("triggers") or []
                if len(variants) > 1:
                    selected = entry.get("selected") or []
                    lines.append(f"  变体: {len(variants)} 个，已选 {len(selected)} 个")
            info = "\n".join(lines)

        return (", ".join(triggers), info)


NODE_CLASS_MAPPINGS = {
    "TriggerPreset": TriggerPreset,
    "TriggerAuto": TriggerAuto,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "TriggerPreset": "触发词预设（手动下拉）",
    "TriggerAuto": "触发词（自动跟 LoRA）",
}


def _list_loras():
    try:
        import folder_paths
        return list(folder_paths.get_filename_list("loras"))
    except Exception:
        return []


def _best_match_file(key, files):
    low = str(key).lower().replace("\\", "/")
    best = ""
    for name in files:
        if low in name.lower().replace("\\", "/"):
            if not best or len(name) < len(best):
                best = name
    return best


def _save_mapping(loras):
    manual, _ = _load()
    clean = {}
    for key, value in (loras or {}).items():
        k = str(key).strip()
        if not k:
            continue
        entry = _normalize_entry(value)
        clean[k] = {
            "trigger": entry["trigger"],
            "triggers": entry["triggers"],
            "strengths": entry["strengths"],
            "selected": entry["selected"],
            "strength": entry["strength"],
        }
    data = {"manual": manual, "loras": clean}
    with open(_LOCAL_PRESETS, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    shutil.copyfile(_LOCAL_PRESETS, _WEB_JSON)
    return len(clean)


def _register_routes():
    try:
        from aiohttp import web
        from server import PromptServer
        routes = PromptServer.instance.routes

        @routes.get("/trigger_preset/editor")
        async def editor_page(request):
            return web.FileResponse(os.path.join(_WEB_DIR, "editor.html"))

        @routes.get("/trigger_preset/api/data")
        async def editor_data(request):
            _, loras = _load()
            files = _list_loras()
            entries = []
            for key in sorted(loras.keys()):
                value = loras[key] or {}
                entries.append({
                    "key": key,
                    "trigger": value.get("trigger", ""),
                    "triggers": value.get("triggers", []),
                    "strengths": value.get("strengths", []),
                    "selected": value.get("selected", []),
                    "strength": value.get("strength", ""),
                    "match": _best_match_file(key, files),
                })
            return web.json_response({"entries": entries, "files": files})

        @routes.post("/trigger_preset/api/save")
        async def editor_save(request):
            try:
                payload = await request.json()
                loras = payload.get("loras") if isinstance(payload, dict) else None
                count = _save_mapping(loras)
                return web.json_response({"ok": True, "count": count})
            except Exception as e:
                return web.json_response({"ok": False, "error": str(e)}, status=400)
    except Exception as e:
        print(f"[TriggerPreset] editor routes not registered: {e}")


_register_routes()
