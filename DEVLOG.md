# TriggerPreset 开发日志

版本：0.9.1  
日期：2026-12-11  
仓库：`HissMeow/comfyui-trigger-preset`（Public）  
节点包：仓库**根目录**即节点包（`__init__.py` + `web/`），可直接被 ComfyUI 与 Manager 识别。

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
- 变体勾选：可单选，也可多选；
- **UI 中文化**：`extra_trigger` 显示为 **补充触发词**（API 键名不变，兼容旧工作流）；
- **编辑器 i18n**：中英文切换，支持 `?lang=en`，会记住浏览器选择；
- **一键扫描补充**：编辑器扫描本地 LoRA，自动补建条目，只差填触发词；
- **每变体建议强度**：每条触发词可单独设建议强度；
- **节点内选择提示词**：弹窗按 LoRA 勾选变体，写入节点覆盖；
- **节点 UI 跟随 ComfyUI 语言**：标题、控件、按钮、说明支持中文 / English；
- **0.9.1 修复**：子图扫描、多工作流隔离、bypass/mute 不计、子图重复计数、`widgets_values` 对象遍历；
- **仓库结构已改成 Manager/Registry 可装**：根目录即节点包，新增 `pyproject.toml`；
- **单元测试**：`tests/test_trigger_preset.py`，22 条，无需 ComfyUI 环境；
- **README 双语重写**：安装三种方式、中文↔英文 UI 标签对照表。

仓库只包含通用插件、模板、测试和说明；不包含本地工作流、模型索引、参考图/音频名、绝对路径或真实映射。

---

## 2. 版本记录

| 版本 | 内容 |
|---|---|
| 0.1 | 手动下拉 `TriggerPreset` |
| 0.2 | `TriggerAuto` 自动读 rgthree、多 LoRA |
| 0.3 | 节点内实时 `说明`；支持核心 `LoraLoader`；最终 prompt 预览 |
| 0.4 | 本地映射管理器（扫描 LoRA、填触发词/强度、保存 local JSON） |
| 0.5 | 一个 LoRA 多条触发词；`triggers` + `selected`；单选/多选 |
| 0.6 | 仓库根目录即节点包；`pyproject.toml`（Registry 元数据）；README 双语 + UI 对照表；单元测试；空变体下标重映射修复 |
| 0.6.1 | `extra_trigger` 在节点 UI 中显示为 **补充触发词**；文档同步更新 |
| 0.7.0 | 编辑器 i18n：中文 / English 切换，`?lang=en`，记住语言选择 |
| 0.7.1 | 补充触发词输入框 placeholder 中文化：`extra_trigger` → `补充触发词（可选）` |
| 0.8.0 | 编辑器新增「扫描并补充」：按本地 LoRA 自动生成条目骨架 |
| 0.9.0 | 节点内「选择提示词」+ 新布局；节点 UI 跟随 ComfyUI 语言；每条触发词独立建议强度 |
| 0.9.1 | 修复子图扫描、多工作流串台、bypass 误判、重复计数、对象遍历报错 |

---

## 3. 仓库结构

```
comfyui-trigger-preset/            # ← 这个目录直接丢进 ComfyUI/custom_nodes/
├─ __init__.py                     # TriggerAuto / TriggerPreset + 编辑器路由
├─ pyproject.toml                  # ComfyUI Registry 元数据（[project] / [tool.comfy]）
├─ trigger_presets.json            # 通用模板（可提交）
├─ trigger_presets.local.example.json
├─ web/
│  ├─ trigger_auto.js              # 实时「说明」框 + 编辑按钮
│  └─ editor.html                  # 映射编辑器
├─ tests/
│  └─ test_trigger_preset.py       # 22 条单元测试（stub 掉 ComfyUI 模块）
├─ README.md / README.zh-CN.md
└─ DEVLOG.md
```

本地生成、不提交：`trigger_presets.local.json`、`web/trigger_presets.json`。  
`docs/images/` 下的截图允许提交（`.gitignore` 里对图片做了白名单）。

> 历史原因：0.5 及以前的仓库是 `custom_nodes/trigger_preset/...` 的套娃结构，Manager 装完会变成
> `custom_nodes/comfyui-trigger-preset/custom_nodes/trigger_preset/`，ComfyUI 找不到 `__init__.py`。
> 0.6 把节点内容提到仓库根目录，旧结构彻底移除。

---

## 4. 已知问题

### 4.1 说明 / 文档的英文适配（部分已解决）

已解决：

- 英文 README 增加了完整 UI 标签对照表（中文 ↔ English）；
- 快速开始改成可视化编辑器流程，不再要求手写 JSON；
- 中英文 README 结构对齐（同章节顺序），减少漂移。

仍未解决：

- 没有截图/GIF，英文用户还是看不到界面长什么样；
- 术语尚未收敛成一份 glossary（`说明`/Info、`触发词`/trigger phrase、`变体`/variant 在文档里混用）；
- 中英文是两份文件，仍可能不同步。

### 4.2 管理器 / 编辑器的英文适配

> 已部分解决（0.7.0）：编辑器支持中文 / English 切换；节点显示名和后端 `info` 仍为中文。

- `web/editor.html` 目前全部是中文：
  - 标题、表头、按钮、占位符、状态提示；
  - `添加 LoRA`、`添加触发词`、`保存`、`删除条目`、`勾选本次使用` 等。
- 没有语言切换，也没有 i18n 字典。
- 后端状态文本也是中文：
  - `未检测到启用的 LoRA。`
  - `变体: N 个，已选 M 个`
  - `已启用 LoRA（自动读取）`
- 节点显示名由 `NODE_DISPLAY_NAME_MAPPINGS` 固定为中文，没有英文/双语选项。
- 保存后需要手动 `Ctrl + F5` 刷新 ComfyUI 页面，前端没有自动重载。

### 4.3 其他已知问题

- 编辑器没有登录/鉴权，只适合本机使用；如果 ComfyUI 暴露到局域网/公网，别人也能打开并修改映射。
- 编辑器列出全部 LoRA，没有搜索/筛选；LoRA 很多时不好找。
- 不做 Civitai 自动查询，触发词和强度靠人工维护（这是有意设计，避免 hash/NSFW/网络问题）。
- `TriggerAuto` 只识别两种结构：
  - `{ on, lora, strength }` 槽对象；
  - `lora_name` + `strength_model`。
  特殊自定义 stack 需要适配器。
- 前端每 500 ms 轮询一次，不是事件驱动。
- Git 推送偶尔遇到 GitHub 443 连接重置；重试即可，不是仓库问题。
- 沙箱/受限 shell 里 `tempfile.mkdtemp()`（mode 0o700）建出来的目录写不进去，测试因此改用显式 `0o777`（见 `tests/` 注释）。

### 4.4 元数据实测（2026-12-11）

只读检查 25 个 sidecar（19 个 `*.metadata.json` + 6 个 `*.rgthree-info.json`）和 19 个 `.safetensors` 文件头：

- `trainedWords` 非空：**0 个**；
- `ss_tag_frequency`：**0 个**；
- `strengthMax`：**5 / 25**；
- `rgthree-info.json` 的 `path` 可能是旧盘符，读取必须按 **basename** 匹配，不能信 `path`。

结论：

- 「自动读 trainedWords」在这批 LoRA 上是**空收益**，先不做；
- 优先「**一键扫描生成模板**」；
- Civitai 按 sha256 手动查询可以做，但暂缓。

---

## 5. 计划

> 下一步的原则：**不是加功能，是减步骤。**

### 5.1 面向小白的减步骤路线

- [x] 仓库结构 + `pyproject.toml` 就绪（Manager/Registry 可装）；
- [ ] 真正上架，做到「Manager 里搜名字 → 一键装」；
- [ ] 自动读 `.rgthree-info.json` / Civitai 的 `trainedWords`；
- [ ] 给一个通用示例工作流；
- [x] 编辑器 i18n；
- [x] 一键扫描并生成模板。

目标：**装完 → 扫描 → 选 LoRA → 跑**，不用手写 JSON。

### 5.2 上架步骤（需要人工决策/账号的部分）

1. **仓库转公开**。上架前先确认历史干净：
   ```bash
   git log --all --name-only --pretty=format: | sort -u
   ```
   确认没有本地映射、工作流、模型路径残留。
2. 在 <https://registry.comfy.org/> 注册 publisher，拿到 publisher id，
   把 `pyproject.toml` 里的 `PublisherId` 改成真实值（当前占位 `hissmeow`）。
3. 发布：
   ```bash
   pip install comfy-cli
   comfy node publish
   ```
   （需要 registry API key；也可以在 GitHub Actions 里配 `REGISTRY_ACCESS_TOKEN` 自动发布）
4. 或者走老路径：向 `Comfy-Org/ComfyUI-Manager` 的 `custom-node-list.json` 提 PR，
   条目 `reference` / `files` 都指向本仓库，`install_type` 为 `git-clone`。
5. 发布后 Manager 里搜 `Trigger Preset` 即可一键装。

未上架期间用户可以走 Manager 的 **Install via Git URL**，粘仓库地址即可，根目录结构已经支持。

### 5.3 编辑器 i18n（已完成，0.7.0）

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

### 5.4 节点显示名

- 方案 A：`NODE_DISPLAY_NAME_MAPPINGS` 改成双语：
  ```
  触发词（自动跟 LoRA） / TriggerAuto
  ```
- 方案 B：保留中文默认，README 里放对照表（**已做**）。
- 方案 C：加设置项切换语言（成本较高）。

### 5.5 文档

- 加编辑器截图/GIF（放 `docs/images/`，已放行提交）；
- 把“快速开始”和“数据格式”分成 User guide / Developer guide；
- 统一术语表，减少中英文漂移。

### 5.6 其他

- 编辑器加搜索/筛选；
- 保存后提示刷新，或尝试自动刷新前端缓存；
- 可选：给编辑器加本地 token（如果暴露到局域网）。

---

## 6. 测试记录

已验证（2026-12-11，嵌入 Python 3.13.11）：

```
python tests/test_trigger_preset.py
Ran 22 tests ... OK
```

覆盖：

- `_normalize_entry`：legacy `trigger`、`triggers` + `selected`、越界下标、空变体重映射；
- `_entry_triggers`：单选 / 多选 / 无选中；
- `_match_lora`：最长 key 优先、大小写不敏感；
- 本地文件覆盖模板；
- `_save_mapping`：清空条目、空触发词、写回 local + web 副本；
- `TriggerAuto`：rgthree 槽 + 核心 `LoraLoader` 混合、`extra_trigger` 追加、无 LoRA 分支；
- `TriggerPreset`：`manual` 读取与下拉选项；
- 三个路由注册路径、`WEB_DIRECTORY`；
- 包根目录布局与 `pyproject.toml` 必填字段。

仍未验证：

- ComfyUI Manager 的真实安装流程（需要仓库公开 + 上架）；
- 重启 ComfyUI 后编辑器在真实浏览器里的完整点击流程；
- 英文环境下的布局/换行；
- 大量 LoRA 时下拉的性能。

---

## 7. 版本策略与待办（2026-12-11）

### 7.1 版本节奏

- **0.9.0 为当前版本**；下一步先做 README 截图、录屏和发布，不再频繁改 UI；
- 不再每改一个小 UI 就发版，**攒一批改动再发**；
- 下一版候选：编辑器语言跟随 ComfyUI + 节点内变体选择器 + README 截图，凑齐后发 **0.9.0**；
- 小修补走 PATCH，新功能走 MINOR。

### 7.2 待办

- [ ] 编辑器语言跟随 ComfyUI 设置（当前独立：`?lang` / `localStorage` / `navigator.language`）；
- [x] 节点显示名与 `说明` 文案双语（跟随 ComfyUI `Comfy.Locale`）；
- [x] `TriggerAuto` 节点内变体选择器（弹窗勾选，覆盖编辑器的 `selected`）；
- [ ] README 截图 5 张 + 录屏 3 段（见 `README_Demo_Manifest.md`）；
- [ ] 面向普通用户的中文 README（少术语、按“装→用→出错”顺序）；
- [ ] 英文精简版 README；
- [ ] 把现有 JSON/API/适配器说明移到 `docs/developer-guide.md`；
- [ ] v0.8.0 GitHub Release（API POST 当前网络不稳定，可网页手动发）。

---

## 8. 注意事项

- 本地映射 `trigger_presets.local.json` 永远不要提交；
- `web/trigger_presets.json` 是生成文件，也不要提交；
- 工作流、模型索引、参考图/音频名只留本地；
- 编辑器默认只给本机用，不要直接暴露到公网；
- 上架前务必确认仓库转公开不会带出本地数据（见 5.2 第 1 步）。
