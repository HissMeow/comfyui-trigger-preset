# -*- coding: utf-8 -*-
"""Standalone tests for the TriggerPreset node package.

No ComfyUI install and no third-party packages needed:

    python tests/test_trigger_preset.py

The test copies __init__.py into a temp folder and stubs the three ComfyUI
modules it touches (`folder_paths`, `server`, `aiohttp`), so nothing outside
the temp folder is read or written.
"""
import importlib.util
import json
import os
import shutil
import sys
import types
import unittest
import uuid

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# NOTE: dirs are created with mode 0o777 on purpose. `tempfile.mkdtemp()` (mode 0o700)
# produces a DACL that some confined/sandboxed Windows shells cannot write into, which
# makes the test fail with WinError 5 for reasons unrelated to the node itself.
_TMP_BASE = os.environ.get("TP_TEST_TMP") or os.path.join(REPO_ROOT, ".test-tmp")


# --------------------------------------------------------------------------- #
# ComfyUI stubs
# --------------------------------------------------------------------------- #
class _Routes:
    def __init__(self):
        self.registered = {}

    def get(self, path):
        def decorator(fn):
            self.registered[("GET", path)] = fn
            return fn
        return decorator

    def post(self, path):
        def decorator(fn):
            self.registered[("POST", path)] = fn
            return fn
        return decorator


def _install_stubs(loras=None):
    loras = loras if loras is not None else ["Dir/my_lora_v2.safetensors"]

    folder_paths = types.ModuleType("folder_paths")
    folder_paths.get_filename_list = lambda kind: list(loras) if kind == "loras" else []
    sys.modules["folder_paths"] = folder_paths

    server = types.ModuleType("server")
    prompt_server = type("PromptServer", (), {})()
    prompt_server.routes = _Routes()
    server.PromptServer = type("PromptServerCls", (), {"instance": prompt_server})
    sys.modules["server"] = server

    aiohttp = types.ModuleType("aiohttp")
    web = types.ModuleType("aiohttp.web")
    web.json_response = lambda data, status=200: {"data": data, "status": status}
    web.FileResponse = lambda path: {"file": path}
    aiohttp.web = web
    sys.modules["aiohttp"] = aiohttp
    sys.modules["aiohttp.web"] = web

    return prompt_server


class PluginCase(unittest.TestCase):
    def setUp(self):
        os.makedirs(_TMP_BASE, mode=0o777, exist_ok=True)
        self.tmp = os.path.join(_TMP_BASE, "run-" + uuid.uuid4().hex[:10])
        self.node_dir = os.path.join(self.tmp, "trigger_preset")
        os.makedirs(os.path.join(self.node_dir, "web"), mode=0o777)
        shutil.copy(os.path.join(REPO_ROOT, "__init__.py"), self.node_dir)
        shutil.copy(
            os.path.join(REPO_ROOT, "trigger_presets.json"),
            os.path.join(self.node_dir, "trigger_presets.json"),
        )
        self.server = _install_stubs()
        self.mod = self._load()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)
        for name in ("folder_paths", "server", "aiohttp", "aiohttp.web", "tp_under_test"):
            sys.modules.pop(name, None)

    def _load(self):
        spec = importlib.util.spec_from_file_location(
            "tp_under_test", os.path.join(self.node_dir, "__init__.py")
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules["tp_under_test"] = module
        spec.loader.exec_module(module)
        return module

    def write_local(self, payload):
        path = os.path.join(self.node_dir, "trigger_presets.local.json")
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False)
        return path


class TestMappingData(PluginCase):
    def test_normalize_legacy_trigger(self):
        entry = self.mod._normalize_entry({"trigger": "old style", "strength": "0.5"})
        self.assertEqual(entry["triggers"], ["old style"])
        self.assertEqual(entry["selected"], [0])
        self.assertEqual(entry["strength"], "0.5")

    def test_normalize_multi_trigger_selection(self):
        entry = self.mod._normalize_entry(
            {"triggers": ["a", "b", "c"], "selected": [0, 2], "strength": "0.2-0.3"}
        )
        self.assertEqual(entry["triggers"], ["a", "b", "c"])
        self.assertEqual(entry["selected"], [0, 2])
        self.assertEqual(entry["trigger"], "a")

    def test_normalize_drops_out_of_range_index(self):
        entry = self.mod._normalize_entry({"triggers": ["a"], "selected": [0, 5, -1]})
        self.assertEqual(entry["selected"], [0])

    def test_blank_variant_does_not_shift_selection(self):
        # A hand-edited blank variant must not silently swallow the selection.
        entry = self.mod._normalize_entry({"triggers": ["a", "", "c"], "selected": [2]})
        self.assertEqual(entry["triggers"], ["a", "c"])
        self.assertEqual(entry["selected"], [1])
        self.assertEqual(entry["trigger"], "c")

    def test_per_variant_strengths_stay_aligned(self):
        entry = self.mod._normalize_entry(
            {
                "triggers": ["a", "", "c"],
                "strengths": ["0.7", "", "0.9"],
                "selected": [2],
            }
        )
        self.assertEqual(entry["triggers"], ["a", "c"])
        self.assertEqual(entry["strengths"], ["0.7", "0.9"])
        self.assertEqual(entry["selected"], [1])
        self.assertEqual(entry["trigger"], "c")
        self.assertEqual(entry["strength"], "0.9")

    def test_normalize_empty_selection_keeps_no_trigger(self):
        entry = self.mod._normalize_entry({"triggers": ["a", "b"], "selected": []})
        self.assertEqual(entry["selected"], [])
        self.assertEqual(entry["trigger"], "")

    def test_entry_triggers_uses_selected_only(self):
        entry = {"triggers": ["a", "b", "c"], "selected": [1]}
        self.assertEqual(self.mod._entry_triggers(entry), ["b"])

    def test_entry_pairs_respects_empty_selection(self):
        entry = {"triggers": ["a", "b"], "selected": []}
        self.assertEqual(self.mod._entry_pairs(entry), [])

    def test_parse_variant_selection(self):
        parsed = self.mod._parse_variant_selection('{"lora": [0, 2], "empty": []}')
        self.assertEqual(parsed, {"lora": [0, 2], "empty": []})

    def test_entry_triggers_multi(self):
        entry = {"triggers": ["a", "b", "c"], "selected": [0, 2]}
        self.assertEqual(self.mod._entry_triggers(entry), ["a", "c"])

    def test_match_lora_longest_key_wins(self):
        loras = {"style": {"trigger": "short"}, "style_anime": {"trigger": "long"}}
        matched = self.mod._match_lora("Dir/style_anime_v2.safetensors", loras)
        self.assertEqual(matched["trigger"], "long")

    def test_match_lora_is_case_insensitive(self):
        loras = {"MYLORA": {"trigger": "hit"}}
        self.assertEqual(self.mod._match_lora("dir/mylora.safetensors", loras)["trigger"], "hit")

    def test_local_file_overrides_template(self):
        self.write_local({"manual": {"无": ""}, "loras": {"mylora": {"triggers": ["local"]}}})
        self.mod = self._load()
        manual, loras = self.mod._load()
        self.assertEqual(list(loras), ["mylora"])
        self.assertEqual(manual, {"无": ""})

    def test_save_mapping_round_trip(self):
        self.mod._save_mapping(
            {
                "my_lora": {
                    "triggers": ["keep", "  ", "second"],
                    "selected": [0, 2],
                    "strength": "0.3",
                },
                "  ": {"triggers": ["dropped"]},
            }
        )
        local_path = os.path.join(self.node_dir, "trigger_presets.local.json")
        web_path = os.path.join(self.node_dir, "web", "trigger_presets.json")
        with open(local_path, encoding="utf-8") as handle:
            saved = json.load(handle)
        with open(web_path, encoding="utf-8") as handle:
            served = json.load(handle)
        self.assertEqual(list(saved["loras"]), ["my_lora"])
        self.assertEqual(saved["loras"]["my_lora"]["triggers"], ["keep", "second"])
        self.assertEqual(saved["loras"]["my_lora"]["selected"], [0, 1])
        self.assertEqual(saved["loras"]["my_lora"]["strength"], "0.3")
        self.assertEqual(served, saved)


class TestNodeClasses(PluginCase):
    def test_mappings(self):
        self.assertEqual(set(self.mod.NODE_CLASS_MAPPINGS), {"TriggerPreset", "TriggerAuto"})
        self.assertEqual(set(self.mod.NODE_DISPLAY_NAME_MAPPINGS), {"TriggerPreset", "TriggerAuto"})

    def test_web_directory(self):
        self.assertEqual(self.mod.WEB_DIRECTORY, "./web")

    def test_trigger_preset_reads_manual(self):
        self.write_local({"manual": {"无": "", "风格": "style trigger"}, "loras": {}})
        self.mod = self._load()
        node = self.mod.TriggerPreset()
        self.assertEqual(node.get_trigger("风格"), ("style trigger",))
        self.assertEqual(node.get_trigger("无"), ("",))
        self.assertIn("风格", self.mod.TriggerPreset.INPUT_TYPES()["required"]["preset"][0])

    def test_trigger_auto_rgthree_and_core(self):
        self.write_local(
            {
                "manual": {"无": ""},
                "loras": {
                    "anime": {"triggers": ["anime style"], "selected": [0]},
                    "realistic": {"triggers": ["photo", "raw photo"], "selected": [1]},
                },
            }
        )
        self.mod = self._load()
        prompt = {
            "1": {
                "class_type": "Power Lora Loader (rgthree)",
                "inputs": {
                    "lora_1": {"on": True, "lora": "anime_v2.safetensors", "strength": 0.7},
                    "lora_2": {"on": False, "lora": "off.safetensors", "strength": 0.7},
                    "lora_3": {"on": True, "lora": "zero.safetensors", "strength": 0.0},
                },
            },
            "2": {
                "class_type": "LoraLoader",
                "inputs": {"lora_name": "realistic_xl.safetensors", "strength_model": 0.8},
            },
        }
        trigger, info = self.mod.TriggerAuto().run(prompt=prompt)
        self.assertEqual(trigger, "anime style, raw photo")
        self.assertIn("当前强度 0.7", info)
        self.assertIn("已选 1 个", info)

    def test_trigger_auto_appends_extra(self):
        self.write_local({"manual": {"无": ""}, "loras": {}})
        self.mod = self._load()
        prompt = {"1": {"inputs": {"lora_name": "unknown.safetensors", "strength_model": 1.0}}}
        trigger, info = self.mod.TriggerAuto().run(extra_trigger="extra phrase", prompt=prompt)
        self.assertEqual(trigger, "extra phrase")
        self.assertIn("触发词: 无", info)

    def test_trigger_auto_without_loras(self):
        self.mod = self._load()
        trigger, info = self.mod.TriggerAuto().run(prompt={})
        self.assertEqual(trigger, "")
        self.assertIn("未检测到启用的 LoRA", info)

    def test_extract_loras_ignores_none(self):
        node = {"inputs": {"lora_name": "None", "strength_model": 1.0}}
        self.assertEqual(self.mod._extract_loras(node), [])


class TestRoutes(PluginCase):
    def test_routes_registered(self):
        paths = {(method, path) for method, path in self.server.routes.registered}
        self.assertEqual(
            paths,
            {
                ("GET", "/trigger_preset/editor"),
                ("GET", "/trigger_preset/api/data"),
                ("POST", "/trigger_preset/api/save"),
            },
        )

    def test_editor_file_exists(self):
        self.assertTrue(os.path.exists(os.path.join(REPO_ROOT, "web", "editor.html")))
        self.assertTrue(os.path.exists(os.path.join(REPO_ROOT, "web", "trigger_auto.js")))

    def test_package_root_layout(self):
        for name in ("__init__.py", "pyproject.toml", "trigger_presets.json"):
            self.assertTrue(os.path.exists(os.path.join(REPO_ROOT, name)), name)

    def test_pyproject_metadata(self):
        path = os.path.join(REPO_ROOT, "pyproject.toml")
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn("[project]", text)
        self.assertIn("[tool.comfy]", text)
        self.assertIn("PublisherId", text)
        self.assertIn("Repository", text)
        # The registry only accepts a lowercase, hyphen-friendly package name.
        for line in text.splitlines():
            if line.strip().startswith("name ="):
                value = line.split("=", 1)[1].strip().strip('"')
                self.assertRegex(value, r"^[a-z0-9][a-z0-9-]*$")
                break
        else:
            self.fail("no name field in pyproject.toml")


if __name__ == "__main__":
    unittest.main(verbosity=2)
