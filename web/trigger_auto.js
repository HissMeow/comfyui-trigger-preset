import { app } from "../../scripts/app.js";

const LORA_TYPE = "Power Lora Loader (rgthree)";
const INFO_WIDGET = "说明";

let presets = null;
let loading = false;

async function getPresets() {
  if (presets) return presets;
  if (loading) return null;
  loading = true;
  try {
    const url = new URL("./trigger_presets.json", import.meta.url);
    const response = await fetch(url);
    presets = await response.json();
  } catch (error) {
    console.warn("[TriggerAuto] 读取 trigger_presets.json 失败", error);
    presets = { loras: {} };
  } finally {
    loading = false;
  }
  return presets;
}

function baseName(path) {
  return String(path || "").split(/[\\/]/).pop();
}

function matchLora(name, loras) {
  if (!name || !loras) return null;
  const low = String(name).toLowerCase().replace(/\\/g, "/");
  const base = low.split("/").pop();
  const keys = Object.keys(loras).sort((a, b) => b.length - a.length);
  for (const key of keys) {
    const needle = key.toLowerCase();
    if (low.includes(needle) || base.includes(needle)) return loras[key];
  }
  return null;
}

function entryPairs(entry) {
  if (!entry) return [];
  const triggers = Array.isArray(entry.triggers) ? entry.triggers : [];
  const strengths = Array.isArray(entry.strengths) ? entry.strengths : [];
  const selected = Array.isArray(entry.selected) ? entry.selected : (triggers.length ? [0] : []);
  const out = [];
  for (const index of selected) {
    const text = triggers[index];
    if (typeof text !== "string" || !text.trim()) continue;
    const rawStrength = index < strengths.length ? strengths[index] : entry.strength;
    const pair = [text.trim(), String(rawStrength ?? "").trim()];
    if (!out.some(([t, s]) => t === pair[0] && s === pair[1])) out.push(pair);
  }
  if (!out.length && typeof entry.trigger === "string" && entry.trigger.trim()) {
    out.push([entry.trigger.trim(), String(entry.strength ?? "").trim()]);
  }
  return out;
}

function entryTriggers(entry) {
  return entryPairs(entry).map(([text]) => text);
}

function isLoraNode(node) {
  return (node.widgets || []).some((widget) => {
    if (widget?.name === "lora_name" || widget?.name === "lora") return true;
    const value = widget?.value;
    return !!(value && typeof value === "object" && typeof value.lora === "string");
  });
}

function collectEnabled() {
  const found = [];
  const seen = new Set();

  const add = (value) => {
    if (!value || typeof value !== "object" || typeof value.lora !== "string") return;
    if (!value.on) return;
    const strength = Number(value.strength ?? 0);
    if (!strength) return;
    const name = String(value.lora || "");
    if (!name || name.toLowerCase() === "none" || seen.has(name.toLowerCase())) return;
    seen.add(name.toLowerCase());
    found.push({ name, strength });
  };

  for (const node of app.graph?.nodes || []) {
    // rgthree keeps the live slot state in custom widgets (widget.value),
    // while widgets_values may be stale until the workflow is serialized.
    for (const widget of node.widgets || []) add(widget?.value);
    for (const value of node.widgets_values || []) add(value);

    // core LoraLoader / LoraLoaderModelOnly expose a single lora_name + strength_model.
    const widgets = node.widgets || [];
    const loraWidget = widgets.find((w) => w.name === "lora_name") || widgets.find((w) => w.name === "lora");
    if (loraWidget && typeof loraWidget.value === "string") {
      const name = loraWidget.value;
      if (name && name.toLowerCase() !== "none") {
        const strengthWidget =
          widgets.find((w) => w.name === "strength_model") || widgets.find((w) => w.name === "strength");
        add({ on: true, lora: name, strength: strengthWidget ? strengthWidget.value : 1 });
      }
    }
  }
  return found;
}

function buildInfo() {
  const enabled = collectEnabled();
  if (!enabled.length) {
    const loaderCount = (app.graph?.nodes || []).filter(isLoraNode).length;
    return `未检测到启用的 LoRA（LoRA 节点 ${loaderCount} 个）。\n在「风格 LoRA（多选）」里打开开关，这里会实时显示建议强度。`;
  }
  const lines = ["已启用 LoRA（实时）："];
  for (const item of enabled) {
    const entry = matchLora(item.name, presets?.loras) || {};
    const pairs = entryPairs(entry);
    const shown = pairs.map(([text, strength]) => `${text}（建议 ${strength || "未填"}）`).join(", ") || "无";
    lines.push(`- ${baseName(item.name)}`);
    lines.push(`  当前强度 ${item.strength}`);
    lines.push(`  触发词: ${shown}`);
    if (Array.isArray(entry.triggers) && entry.triggers.length > 1) {
      const selected = Array.isArray(entry.selected) ? entry.selected.length : 0;
      lines.push(`  变体: ${entry.triggers.length} 个，已选 ${selected} 个`);
    }
  }
  return lines.join("\n");
}

function updateNode(node) {
  if (!node?.widgets) return;
  const widget = node.widgets.find((item) => item.name === INFO_WIDGET);
  if (!widget) return;
  const text = buildInfo();
  if (widget.value !== text) {
    widget.value = text;
    node.setDirtyCanvas?.(true, true);
    app.graph?.setDirtyCanvas?.(true, true);
  }
}

async function updateAll() {
  await getPresets();
  for (const node of app.graph?.nodes || []) {
    if (node.type === "TriggerAuto") updateNode(node);
  }
}

app.registerExtension({
  name: "TriggerPreset.AutoInfo",
  async beforeRegisterNodeDef(nodeType, nodeData) {
    if (nodeData.name !== "TriggerAuto") return;
    const onNodeCreated = nodeType.prototype.onNodeCreated;
    nodeType.prototype.onNodeCreated = function () {
      const result = onNodeCreated?.apply(this, arguments);
      const extraWidget = this.widgets?.find((widget) => widget.name === "extra_trigger");
      if (extraWidget) {
        const extraText = "补充触发词（可选）";
        extraWidget.label = "补充触发词";
        extraWidget.options = {
          ...(extraWidget.options || {}),
          placeholder: extraText,
          tooltip: "可选：追加到输出末尾的补充触发词",
        };
        for (const key of ["inputEl", "element", "textarea"]) {
          if (extraWidget[key]) extraWidget[key].placeholder = extraText;
        }
      }
      if (!this.widgets?.some((widget) => widget.name === "编辑触发词映射")) {
        this.addWidget("button", "编辑触发词映射", null, () => {
          window.open("/trigger_preset/editor", "_blank");
        });
        this.size[1] = Math.max(this.size[1], this.computeSize()[1]);
        this.setDirtyCanvas(true, true);
      }
      updateAll();
      return result;
    };
  },
  async setup() {
    await getPresets();
    updateAll();
    if (window.__triggerAutoTimer) clearInterval(window.__triggerAutoTimer);
    window.__triggerAutoTimer = setInterval(updateAll, 500);
  },
});
