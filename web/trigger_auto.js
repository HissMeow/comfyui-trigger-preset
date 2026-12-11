import { app } from "../../scripts/app.js";

const LORA_TYPE = "Power Lora Loader (rgthree)";
const INFO_WIDGET = "说明";

let presets = null;
let loading = false;
let nodeLang = null;

const NODE_TEXT = {
  zh: {
    title: "触发词（自动跟 LoRA）",
    selected: "已选提示词",
    selectedPlaceholder: "自动显示节点当前选中的触发词",
    info: "说明",
    selectedTooltip: "只读：由「选择提示词」和 LoRA 开关决定。",
    manualTooltip: "可选：追加到输出末尾的补充触发词。",
    selectionTooltip: "由「选择提示词」写入；留空则用编辑器里的勾选。",
    extra: "补充触发词（可选）",
    extraPlaceholder: "手动追加触发词；会接在已选提示词后面",
    select: "选择提示词",
    edit: "编辑触发词映射",
    noLora: (n) => `未检测到启用的 LoRA（LoRA 节点 ${n} 个）。\n在「风格 LoRA（多选）」里打开开关，这里会实时显示建议强度。`,
    enabled: "已启用 LoRA（实时）：",
    current: "当前强度",
    triggers: "触发词",
    suggested: "建议",
    notSet: "未填",
    none: "无",
    variants: (n, m) => `变体: ${n} 个，已选 ${m} 个`,
    modalTitle: "选择提示词",
    modalSub: "勾选这次要用的触发词；不勾任何一条表示这个 LoRA 不输出触发词。",
    notMapped: "未收录；先在编辑器里「扫描并补充」，填好触发词再回来。",
    noVariants: "这个 LoRA 还没有触发词变体。",
    cancel: "取消",
    ok: "确定",
    noEnabled: "没有启用的 LoRA。先在「示例 LoRA」里打开开关。",
  },
  en: {
    title: "Trigger Words (auto-follow LoRA)",
    selected: "Selected triggers",
    selectedPlaceholder: "Shows the triggers selected on this node",
    info: "Info",
    selectedTooltip: "Read-only: set by Select triggers and LoRA switches.",
    manualTooltip: "Optional: appended to the output.",
    selectionTooltip: "Written by Select triggers; empty uses the editor selection.",
    extra: "Extra trigger words (optional)",
    extraPlaceholder: "Manual extra triggers; appended after the selected ones",
    select: "Select triggers",
    edit: "Edit trigger mapping",
    noLora: (n) => `No enabled LoRA found (${n} LoRA node(s) on canvas).\nTurn on a LoRA; this panel updates live.`,
    enabled: "Enabled LoRAs (live):",
    current: "Current strength",
    triggers: "Triggers",
    suggested: "suggested",
    notSet: "not set",
    none: "none",
    variants: (n, m) => `Variants: ${n}, selected: ${m}`,
    modalTitle: "Select triggers",
    modalSub: "Tick the triggers to use for this run. Tick none to output no trigger for that LoRA.",
    notMapped: "Not mapped yet. Use Scan & add missing in the editor first.",
    noVariants: "This LoRA has no trigger variants yet.",
    cancel: "Cancel",
    ok: "OK",
    noEnabled: "No enabled LoRA. Turn one on first.",
  },
};

function detectNodeLang() {
  if (nodeLang) return nodeLang;
  let setting = "";
  try {
    setting = app.ui?.settings?.getSettingValue?.("Comfy.Locale") || "";
  } catch (error) {
    setting = "";
  }
  const low = String(setting).toLowerCase();
  if (low && low !== "auto") {
    nodeLang = low.startsWith("zh") ? "zh" : "en";
    return nodeLang;
  }
  const saved = localStorage.getItem("trigger_preset_lang");
  if (saved === "zh" || saved === "en") {
    nodeLang = saved;
    return nodeLang;
  }
  nodeLang = (navigator.language || "zh").toLowerCase().startsWith("zh") ? "zh" : "en";
  return nodeLang;
}

function nodeText() {
  return NODE_TEXT[detectNodeLang()] || NODE_TEXT.zh;
}

function suggestionText(text, strength) {
  const t = nodeText();
  return detectNodeLang() === "en"
    ? `${text} (${t.suggested} ${strength || t.notSet})`
    : `${text}（${t.suggested} ${strength || t.notSet}）`;
}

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

function matchLoraKey(name, loras) {
  if (!name || !loras) return "";
  const low = String(name).toLowerCase().replace(/\\/g, "/");
  const base = low.split("/").pop();
  const keys = Object.keys(loras).sort((a, b) => b.length - a.length);
  for (const key of keys) {
    const needle = key.toLowerCase();
    if (low.includes(needle) || base.includes(needle)) return key;
  }
  return "";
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
  if (!out.length && !triggers.length && typeof entry.trigger === "string" && entry.trigger.trim()) {
    out.push([entry.trigger.trim(), String(entry.strength ?? "").trim()]);
  }
  return out;
}

function entryTriggers(entry) {
  return entryPairs(entry).map(([text]) => text);
}

function isLoraNode(node) {
  // 子图实例会把内部 lora_name 提升成外层控件，不能重复计数。
  if (!node || node.subgraph || /^[0-9a-f]{8}-[0-9a-f-]{27}$/i.test(node.type || "")) return false;
  return (node.widgets || []).some((widget) => {
    if (widget?.name === "lora_name" || widget?.name === "lora") return true;
    const value = widget?.value;
    return !!(value && typeof value === "object" && typeof value.lora === "string");
  });
}

function collectAllNodes() {
  const out = [];
  const seen = new Set();
  const walk = (graph) => {
    if (!graph || seen.has(graph)) return;
    seen.add(graph);
    for (const node of graph.nodes || []) {
      out.push(node);
      if (node.subgraph) walk(node.subgraph);
      if (node.graph && node.graph !== graph) walk(node.graph);
    }
  };
  walk(app.graph);
  const subs = app.graph?.subgraphs;
  if (subs) {
    const values = typeof subs.values === "function" ? subs.values() : Object.values(subs);
    for (const graph of values) walk(graph);
  }
  return out;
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

  for (const node of collectAllNodes()) {
    // 0=always, 2=mute/never, 4=bypass; muted/bypassed nodes must not
    // contribute their LoRA slots.
    if (node.mode === 2 || node.mode === 4) continue;
    // rgthree keeps the live slot state in custom widgets (widget.value),
    // while widgets_values may be stale until the workflow is serialized.
    const widgets = Array.isArray(node.widgets) ? node.widgets : [];
    for (const widget of widgets) add(widget?.value);
    const rawValues = node.widgets_values;
    if (Array.isArray(rawValues)) {
      for (const value of rawValues) add(value);
    } else if (rawValues && typeof rawValues === "object") {
      for (const value of Object.values(rawValues)) add(value);
    }

    // core LoraLoader / LoraLoaderModelOnly expose a single lora_name + strength_model.
    // 子图实例也会把内部 lora_name 提升成外层控件，不能把它误当成核心 LoRA 节点。
    if (!/lora.?loader/i.test(node.type || "")) continue;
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

function buildInfo(node) {
  const t = nodeText();
  const enabled = collectEnabled();
  if (!enabled.length) {
    const loaderCount = collectAllNodes().filter(isLoraNode).length;
    return t.noLora(loaderCount);
  }
  const lines = [t.enabled];
  for (const item of enabled) {
    const entry = entryForNode(node, item);
    const pairs = entryPairs(entry);
    const shown = pairs.map(([text, strength]) => suggestionText(text, strength)).join(", ") || t.none;
    lines.push(`- ${baseName(item.name)}`);
    lines.push(`  ${t.current} ${item.strength}`);
    lines.push(`  ${t.triggers}: ${shown}`);
    if (Array.isArray(entry.triggers) && entry.triggers.length > 1) {
      const selected = Array.isArray(entry.selected) ? entry.selected.length : 0;
      lines.push(`  ${t.variants(entry.triggers.length, selected)}`);
    }
  }
  return lines.join("\n");
}

function readVariantSelection(node) {
  const widget = node?.widgets?.find((item) => item.name === "变体选择");
  if (!widget?.value) return {};
  try {
    const data = JSON.parse(widget.value);
    return data && typeof data === "object" && !Array.isArray(data) ? data : {};
  } catch (error) {
    return {};
  }
}

function ensurePickerStyle() {
  if (document.getElementById("tp-picker-style")) return;
  const style = document.createElement("style");
  style.id = "tp-picker-style";
  style.textContent = `
    .tp-picker-overlay { position: fixed; inset: 0; z-index: 100000; background: rgba(0,0,0,.65); display: flex; align-items: center; justify-content: center; }
    .tp-picker-panel { width: min(620px, 92vw); max-height: 82vh; overflow: auto; background: #24272c; color: #e8eaed; border: 1px solid #4a4f57; border-radius: 10px; padding: 18px; font: 14px/1.5 "Microsoft YaHei", sans-serif; box-shadow: 0 16px 50px rgba(0,0,0,.5); }
    .tp-picker-title { font-size: 17px; font-weight: 700; margin-bottom: 4px; }
    .tp-picker-sub { color: #9aa0a6; font-size: 12px; margin-bottom: 14px; }
    .tp-picker-group { border-top: 1px solid #3a3f46; padding: 12px 0; }
    .tp-picker-group:first-of-type { border-top: none; }
    .tp-picker-name { font-weight: 600; margin-bottom: 8px; word-break: break-all; }
    .tp-picker-row { display: flex; align-items: center; gap: 8px; padding: 4px 0; cursor: pointer; }
    .tp-picker-row input { width: 16px; height: 16px; }
    .tp-picker-row span.text { flex: 1 1 auto; }
    .tp-picker-row span.strength { color: #9aa0a6; font-size: 12px; min-width: 64px; text-align: right; }
    .tp-picker-empty { color: #9aa0a6; font-size: 13px; }
    .tp-picker-actions { display: flex; justify-content: flex-end; gap: 8px; margin-top: 16px; }
    .tp-picker-actions button { background: #2f3339; color: #e8eaed; border: 1px solid #3a3f46; border-radius: 6px; padding: 7px 16px; cursor: pointer; }
    .tp-picker-actions button.primary { background: #4f9cf9; border-color: #4f9cf9; color: #08111f; font-weight: 700; }
  `;
  document.head.appendChild(style);
}

async function openVariantPicker(node) {
  const t = nodeText();
  const enabled = collectEnabled();
  if (!enabled.length) {
    alert(t.noEnabled);
    return;
  }
  presets = null;
  const data = await getPresets();
  if (!data) return;
  const current = readVariantSelection(node);
  const groups = enabled.map((item) => {
    const key = matchLoraKey(item.name, data.loras);
    const entry = key ? data.loras[key] : null;
    const triggers = Array.isArray(entry?.triggers) ? entry.triggers : [];
    const strengths = Array.isArray(entry?.strengths) ? entry.strengths : [];
    let selected = Array.isArray(current[key])
      ? current[key]
      : (Array.isArray(entry?.selected) ? entry.selected : []);
    selected = selected.filter((index) => Number.isInteger(index) && index >= 0 && index < triggers.length);
    return { item, key, entry, triggers, strengths, selected };
  });

  ensurePickerStyle();
  const overlay = document.createElement("div");
  overlay.className = "tp-picker-overlay";
  const panel = document.createElement("div");
  panel.className = "tp-picker-panel";

  const title = document.createElement("div");
  title.className = "tp-picker-title";
  title.textContent = t.modalTitle;
  const sub = document.createElement("div");
  sub.className = "tp-picker-sub";
  sub.textContent = t.modalSub;
  panel.append(title, sub);

  for (const group of groups) {
    const section = document.createElement("div");
    section.className = "tp-picker-group";
    const name = document.createElement("div");
    name.className = "tp-picker-name";
    name.textContent = baseName(group.item.name);
    section.appendChild(name);

    if (!group.key) {
      const empty = document.createElement("div");
      empty.className = "tp-picker-empty";
      empty.textContent = t.notMapped;
      section.appendChild(empty);
      panel.appendChild(section);
      continue;
    }
    if (!group.triggers.length) {
      const empty = document.createElement("div");
      empty.className = "tp-picker-empty";
      empty.textContent = t.noVariants;
      section.appendChild(empty);
      panel.appendChild(section);
      continue;
    }

    group.triggers.forEach((text, index) => {
      const row = document.createElement("label");
      row.className = "tp-picker-row";
      const checkbox = document.createElement("input");
      checkbox.type = "checkbox";
      checkbox.checked = group.selected.includes(index);
      checkbox.addEventListener("change", () => {
        if (checkbox.checked) {
          if (!group.selected.includes(index)) group.selected.push(index);
        } else {
          group.selected = group.selected.filter((item) => item !== index);
        }
      });
      const label = document.createElement("span");
      label.className = "text";
      label.textContent = text;
      const strength = document.createElement("span");
      strength.className = "strength";
      strength.textContent = group.strengths[index]
        ? `${t.suggested} ${group.strengths[index]}`
        : `${t.suggested} —`;
      row.append(checkbox, label, strength);
      section.appendChild(row);
    });
    panel.appendChild(section);
  }

  const actions = document.createElement("div");
  actions.className = "tp-picker-actions";
  const cancel = document.createElement("button");
  cancel.textContent = t.cancel;
  const ok = document.createElement("button");
  ok.className = "primary";
  ok.textContent = t.ok;
  cancel.addEventListener("click", () => overlay.remove());
  ok.addEventListener("click", () => {
    const selection = {};
    for (const group of groups) {
      if (!group.key) continue;
      selection[group.key] = group.selected
        .filter((index) => Number.isInteger(index) && index >= 0 && index < group.triggers.length)
        .sort((a, b) => a - b);
    }
    const widget = node.widgets?.find((item) => item.name === "变体选择");
    if (widget) widget.value = JSON.stringify(selection);
    updateNode(node);
    node.setDirtyCanvas?.(true, true);
    app.graph?.setDirtyCanvas?.(true, true);
    overlay.remove();
  });
  actions.append(cancel, ok);
  panel.appendChild(actions);

  overlay.addEventListener("click", (event) => {
    if (event.target === overlay) overlay.remove();
  });
  overlay.appendChild(panel);
  document.body.appendChild(overlay);
}

function entryForNode(node, item) {
  const entry = matchLora(item.name, presets?.loras) || {};
  const key = matchLoraKey(item.name, presets?.loras);
  const selection = readVariantSelection(node);
  if (key && Array.isArray(selection[key])) {
    return { ...entry, selected: selection[key] };
  }
  return entry;
}

function selectedTriggerText(node) {
  const enabled = collectEnabled();
  const out = [];
  for (const item of enabled) {
    const entry = entryForNode(node, item);
    for (const [text] of entryPairs(entry)) {
      if (text && !out.includes(text)) out.push(text);
    }
  }
  return out.join(", ");
}

function updateNode(node) {
  if (!node?.widgets) return;
  const widget = node.widgets.find((item) => item.name === INFO_WIDGET);
  if (!widget) return;
  let text = "";
  try {
    text = buildInfo(node);
  } catch (error) {
    console.warn("[TriggerAuto] buildInfo failed", error);
    text = `[TriggerAuto] 说明生成失败: ${error?.message || error}`;
  }
  if (widget.value !== text) {
    widget.value = text;
    node.setDirtyCanvas?.(true, true);
    app.graph?.setDirtyCanvas?.(true, true);
  }
  const extraWidget = node.widgets.find((item) => item.name === "extra_trigger");
  if (extraWidget) {
    try {
      const selected = selectedTriggerText(node);
      const manualWidget = node.widgets.find((item) => item.name === "补充触发词");
      if (!node.__tpMigrated) {
        const old = String(extraWidget.value || "").trim();
        if (old && old !== selected && manualWidget && !String(manualWidget.value || "").trim()) {
          manualWidget.value = old;
        }
        node.__tpMigrated = true;
      }
      if (extraWidget.value !== selected) {
        extraWidget.value = selected;
        node.setDirtyCanvas?.(true, true);
        app.graph?.setDirtyCanvas?.(true, true);
      }
    } catch (error) {
      console.warn("[TriggerAuto] selected text failed", error);
    }
  }
}

async function updateAll() {
  await getPresets();
  let activeNodes = [];
  let collected = false;
  try {
    activeNodes = collectAllNodes();
    collected = true;
  } catch (error) {
    console.warn("[TriggerAuto] collectAllNodes failed", error);
  }

  const activeSet = new Set(activeNodes);
  const nodes = new Set();
  for (const node of activeNodes) {
    if (node.type === "TriggerAuto") nodes.add(node);
  }

  if (collected) {
    // 多标签页时只更新当前激活工作流，清理其它标签页的旧节点。
    for (const node of [...(window.__triggerAutoNodes || [])]) {
      if (!activeSet.has(node)) {
        window.__triggerAutoNodes.delete(node);
        continue;
      }
      nodes.add(node);
    }
  } else {
    for (const node of window.__triggerAutoNodes || []) nodes.add(node);
  }

  for (const node of nodes) {
    try {
      updateNode(node);
    } catch (error) {
      console.warn("[TriggerAuto] updateNode failed", error);
    }
  }
}

app.registerExtension({
  name: "TriggerPreset.AutoInfo",
  async beforeRegisterNodeDef(nodeType, nodeData) {
    if (nodeData.name !== "TriggerAuto") return;
    const onNodeCreated = nodeType.prototype.onNodeCreated;
    nodeType.prototype.onNodeCreated = function () {
      const result = onNodeCreated?.apply(this, arguments);
      const t = nodeText();
      this.title = t.title;
      const infoWidget = this.widgets?.find((widget) => widget.name === INFO_WIDGET);
      if (infoWidget) infoWidget.label = t.info;
      const extraWidget = this.widgets?.find((widget) => widget.name === "extra_trigger");
      if (extraWidget) {
        extraWidget.label = t.selected;
        extraWidget.options = {
          ...(extraWidget.options || {}),
          placeholder: t.selectedPlaceholder,
          tooltip: t.selectedTooltip,
        };
        for (const key of ["inputEl", "element", "textarea"]) {
          if (extraWidget[key]) {
            extraWidget[key].readOnly = true;
            extraWidget[key].placeholder = t.selectedPlaceholder;
          }
        }
      }
      const manualWidget = this.widgets?.find((widget) => widget.name === "补充触发词");
      if (manualWidget) {
        manualWidget.label = t.extra;
        manualWidget.options = {
          ...(manualWidget.options || {}),
          placeholder: t.extraPlaceholder,
          tooltip: t.manualTooltip,
        };
        for (const key of ["inputEl", "element", "textarea"]) {
          if (manualWidget[key]) manualWidget[key].placeholder = t.extraPlaceholder;
        }
      }
      const selectionWidget = this.widgets?.find((widget) => widget.name === "变体选择");
      if (selectionWidget) {
        selectionWidget.label = "";
        selectionWidget.options = {
          ...(selectionWidget.options || {}),
          tooltip: t.selectionTooltip,
        };
        selectionWidget.computeSize = () => [0, -4];
        for (const key of ["inputEl", "element", "textarea"]) {
          if (selectionWidget[key]) {
            selectionWidget[key].readOnly = true;
            selectionWidget[key].style.display = "none";
          }
        }
      }
      if (!this.widgets?.some((widget) => widget.name === "选择提示词")) {
        const button = this.addWidget("button", "选择提示词", null, () => openVariantPicker(this));
        if (button) button.label = t.select;
        const added = button || this.widgets?.find((widget) => widget.name === "选择提示词");
        const extraIndex = this.widgets?.findIndex((widget) => widget.name === "extra_trigger") ?? -1;
        const currentIndex = added ? this.widgets.indexOf(added) : -1;
        if (added && extraIndex >= 0 && currentIndex > extraIndex + 1) {
          this.widgets.splice(currentIndex, 1);
          this.widgets.splice(extraIndex + 1, 0, added);
        }
      }
      if (!this.widgets?.some((widget) => widget.name === "编辑触发词映射")) {
        const editButton = this.addWidget("button", "编辑触发词映射", null, () => {
          window.open("/trigger_preset/editor", "_blank");
        });
        if (editButton) editButton.label = t.edit;
        this.size[1] = Math.max(this.size[1], this.computeSize()[1]);
        this.setDirtyCanvas(true, true);
      }
      window.__triggerAutoNodes = window.__triggerAutoNodes || new Set();
      window.__triggerAutoNodes.add(this);
      try {
        updateNode(this);
      } catch (error) {
        console.warn("[TriggerAuto] initial update failed", error);
      }
      updateAll();
      return result;
    };
  },
  async setup() {
    await getPresets();
    try {
      await updateAll();
    } catch (error) {
      console.warn("[TriggerAuto] initial updateAll failed", error);
    }
    if (window.__triggerAutoTimer) clearInterval(window.__triggerAutoTimer);
    window.__triggerAutoTimer = setInterval(updateAll, 500);
  },
});
