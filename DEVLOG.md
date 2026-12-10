# TriggerPreset 开发日志

版本：0.5.0  
日期：2026-12-11  
插件：`custom_nodes/trigger_preset/`  
仓库：`HissMeow/comfyui-trigger-preset`（Private）

---

## 1. 当前状态

已完成：

- `TriggerAuto`：自动读取已启用 LoRA，输出触发词；
- `TriggerPreset`：手动下拉兜底；
- 实时 `说明` 框：不排队也能看到当前/建议强度；
- 兼容 rgthree `Power Lora Loader`、核心 `LoraLoader` / `LoraLoaderModelOnly`；
- 本地映射覆盖：`trigger_presets.local.json`，Git 忽略；
- 可视化映射管理器：`/trigger_preset/editor`；
- 一个 LoRA 多条触发词变体；
- 变体勾选：可单选，也可多选。

仓库只包含通用插件、模板和说明；不包含本地工作流、模型索引、参考图/音频名、绝对路径或真实映射。

---

## 2. 版本记录

| 版本 | 内容 |
|---|---|
| 0.1 | 手动下拉 `TriggerPreset` |
| 0.2 | `TriggerAuto` 自动读 rgthree、多 LoRA |
| 0.3 | 节点内实时 `说明`；支持核心 `LoraLoader`；最终 prompt 预览 |
| 0.4 | 本地映射管理器（扫描 LoRA、填触发词/强度、保存 local JSON） |
| 0.5 | 一个 LoRA 多条触发词；`triggers` + `selected`；单选/多选 |

---

## 3. 已知问题

### 3.1 说明 / 文档的英文适配

- `README.md` 是英文，但节点显示名仍是中文：
  - `触发词（自动跟 LoRA）`
  - `说明`
  - `编辑触发词映射`
- 目前只在英文括号里解释，例如 `(Trigger words, auto-follow LoRA)`，英文用户仍需要对照 UI。
- 中英文 README 是两份独立文件，后续修改容易不同步。
- 没有截图/GIF，英文用户不容易把文档里的中文按钮名对应到界面。
- 术语不统一：
  - `说明` / Info
  - `触发词` / trigger phrase
  - `变体` / variant
- `docs/` 目录被 `.gitignore` 排除，开发文档只保留在本地，仓库里只有 README。
- 英文 README 的快速开始仍混有中文按钮名，属于“可读但不够本地化”。

### 3.2 管理器 / 编辑器的英文适配

- `web/editor.html` 目前全部是中文：
  - 标题、表头、按钮、占位符、状态提示；
  - `添加 LoRA`、`添加触发词`、`保存`、`删除条目`、`勾选本次使用` 等。
- 没有语言切换，也没有 i18n 字典。
- 后端状态文本也是中文：
  - `未检测到启用的 LoRA。`
  - `变体: N 个，已选 M 个`
  - `已启用 LoRA（自动读取）`
- 节点显示名由 `NODE_DISPLAY_NAME_MAPPINGS` 固定为中文，没有英文/双语选项。
- 编辑器的 URL、README 链接和错误提示默认面向中文用户。
- 保存后需要手动 `Ctrl + F5` 刷新 ComfyUI 页面，前端没有自动重载。

### 3.3 其他已知问题

- 编辑器没有登录/鉴权，只适合本机使用；如果 ComfyUI 暴露到局域网/公网，别人也能打开并修改映射。
- 编辑器列出全部 LoRA，没有搜索/筛选；LoRA 很多时不好找。
- 不做 Civitai 自动查询，触发词和强度靠人工维护（这是有意设计，避免 hash/NSFW/网络问题）。
- `TriggerAuto` 只识别两种结构：
  - `{ on, lora, strength }` 槽对象；
  - `lora_name` + `strength_model`。
  特殊自定义 stack 需要适配器。
- 前端每 500 ms 轮询一次，不是事件驱动。
- Git 推送偶尔遇到 GitHub 443 连接重置；重试即可，不是仓库问题。

---

## 4. 计划

> 下一步的原则：**不是加功能，是减步骤。**

### 4.1 面向小白的减步骤路线

- [ ] 上 ComfyUI Manager，一键装；
- [ ] 自动读 `.rgthree-info.json` / Civitai 的 `trainedWords`；
- [ ] 给一个通用示例工作流；
- [ ] 编辑器 i18n；
- [ ] 一键扫描并生成模板。

目标：**装完 → 扫描 → 选 LoRA → 跑**，不用手写 JSON。

### 4.2 编辑器 i18n

- 给 `editor.html` 加一个字典：
  ```js
  const I18N = {
    zh: { ... },
    en: { ... }
  };
  ```
- 根据 `navigator.language` 或 `?lang=en` 选择语言；
- 所有按钮、表头、状态、占位符走字典；
- 后端状态改为返回结构化 code，由前端本地化；
- 保留中文为默认，英文作为可选。

### 4.3 节点显示名

- 方案 A：`NODE_DISPLAY_NAME_MAPPINGS` 改成双语：
  ```
  触发词（自动跟 LoRA） / TriggerAuto
  ```
- 方案 B：保留中文默认，在 README 加“UI 标签对照表”。
- 方案 C：加设置项切换语言（成本较高）。

### 4.4 文档

- 英文 README 增加 UI 标签对照表：
  | 中文 | English |
  |---|---|
  | 触发词（自动跟 LoRA） | Trigger words (auto-follow LoRA) |
  | 说明 | Info |
  | 编辑触发词映射 | Edit trigger mapping |
- 加编辑器截图/GIF；
- 把“快速开始”和“数据格式”分成 User guide / Developer guide；
- 中英文共用一份术语表，减少漂移。

### 4.5 其他

- 编辑器加搜索/筛选；
- 保存后提示刷新，或尝试自动刷新前端缓存；
- 可选：给编辑器加本地 token（如果暴露到局域网）。

---

## 5. 测试记录

已验证：

- Python 导入；
- `_normalize_entry`：legacy `trigger`、`triggers` + `selected`；
- `_save_mapping`：写入 `triggers` / `selected` / `strength`；
- `TriggerAuto`：假 prompt 下正确输出选中的变体；
- `trigger_auto.js` 语法检查通过；
- `editor.html` 内嵌 JS 语法检查通过；
- Git 历史本地关键字检查：0 命中。

未验证：

- 重启 ComfyUI 后编辑器在真实浏览器里的完整点击流程；
- 英文环境下的布局/换行；
- 大量 LoRA 时下拉的性能。

---

## 6. 注意事项

- 本地映射 `trigger_presets.local.json` 永远不要提交；
- `web/trigger_presets.json` 是生成文件，也不要提交；
- 工作流、模型索引、参考图/音频名只留本地；
- 编辑器默认只给本机用，不要直接暴露到公网；
- 如果给英文用户使用，优先做 **编辑器 i18n**，其次是 README 的 UI 标签对照表。
