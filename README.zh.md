<div align="center">

# Init Repository Knowledge

**Codex 插件 · 当前版本 [0.5.5](.codex-plugin/plugin.json)**

[English](README.md) · [安装说明](CODEX_PLUGIN_INSTALL.md) · [更新与卸载](CODEX_PLUGIN_UPDATE_UNINSTALL.md) · [验证记录](tests/VALIDATION.md)

</div>

`init-repository-memory` 技能让 Codex 在新会话中接着上次的工作继续。它通过项目的 `AGENTS.md` 串联需求、源码版本、验证依据和变更记录。一个项目可以关联多个 Git 仓库。

## 快速开始

克隆源码仓库后，按[安装说明](CODEX_PLUGIN_INSTALL.md)从已审查的提交导出并安装 **Init Repository Knowledge** 插件。插件市场中的标识为 `init-repository-knowledge`。

```bash
git clone https://github.com/Fanxj9/init-repository-knowledge.git
cd init-repository-knowledge
```

在**需要建立记忆的项目目录**中打开新的 Codex 会话，按技能名调用。

```text
$init-repository-memory 为当前项目初始化记忆，保留已有文档，记录如何运行测试。
```

完成后先查看 `AGENTS.md` 和生成的 `docs/README.md`。如果项目已经有自己的 `docs/`，记忆入口默认在 `docs/repository-memory/README.md`。

## 0.5.5 的部署证据校验

`manage_knowledge.py check` 和 `query_repository_memory.py` 都会核对部署记录的依据。只有本地提交、模拟测试或其他环境的运行记录时，目标环境的部署状态应为 `unknown`。

| 状态 | 所需依据 |
| --- | --- |
| `observed` | 目标环境的运行证据、已部署的制品及观测时间 |
| `not-deployed` | 能确认目标环境中未部署该服务的运行证据 |
| `unknown` | 现有证据不足以确认上述任一结论时使用 |

遇到依据不足的 `not-deployed` 记录，两个命令均以退出码 `1` 报错，保留原始文件。获得维护授权后，先在变更记录中保留原结论，再把登记修正为 `unknown`。[证据模型](skills/init-repository-memory/references/evidence-model.md)

<details>
<summary>插件历史版本</summary>

- **0.5.4** — `recall_account.py` 成功时向标准输出写入一个 JSON 对象，身份提示写入标准错误，PowerShell 和 Python 均可直接解析标准输出。[账号召回](skills/init-repository-memory/references/persistent-context.md)
- **0.5.3** — 命令索引只保留脚本名称，凭据检查覆盖请求、生成文档、变更记录和知识目录。从已审查的提交导出安装包，避免把 Git 配置、IDE 文件和忽略缓存复制进插件缓存。[公开发布检查](PUBLIC_RELEASE.md) · [隐私边界](skills/init-repository-memory/references/privacy-boundaries.md)

</details>

## 从一个项目入口完成跨仓工作

项目位置、服务入口、账号用途和历史约束可以在首次确认后持久保存，后续会话先读取已有记录。可选的核心领域本体把资料、Git 快照、服务/环境/部署、业务场景和单条结论连接到原有变更账本。来源漂移会阻止复用旧结论；未知、冲突、历史和模拟状态不会自动升级成已验证事实。

在项目目录开会话，直接从该项目的 `AGENTS.md` 和知识入口读取。代码位置、服务/账号范围与历史保存在本项目，沿用既有证据登记。全局 `projects.json` 仅在尚未确定项目时提供可选导航，缺失也不影响项目内启动。提到其他项目或打开共用源码不切换上下文；用户明确要求另一个目标时可用 `recall --project <id>`。

一个业务任务涉及多个代码仓时，Agent 根据知识定位各组件，在同一会话按各仓约定修改和验证，并将结果统一回写项目账本。用户纠正关联到实际根因、修复位置和行为验收，已记录的项目事实可在后续任务复用。

- [跨仓执行、反馈改进与行为验收](skills/init-repository-memory/references/project-workflow.md)
- [跨会话记忆与本地账号](skills/init-repository-memory/references/persistent-context.md)
- [本体、证据模型和命令](skills/init-repository-memory/references/evidence-model.md)
- [OpenAI、Anthropic 与代码知识库方案调研](skills/init-repository-memory/references/solution-research.md)
- [覆盖完整项目要求的调查清单](skills/init-repository-memory/references/project-evidence-checklist.md)

核心功能使用 Python 标准库、Markdown 和 JSON。优先沿用项目已有的证据登记和人工编辑。需要新建登记时，用 `manage_knowledge.py --root <project-root> init` 在记忆目录下创建可选的 `knowledge/catalog.json`。私有连接信息和凭据引用保存在本地 `.repository-memory-local/bindings.json`。

新增校验覆盖来源漂移、运行证据与源码分离、局部真实/模拟数据、账号环境/用途与失效、重复写入、路径逃逸、忽略文件和新进程复用。脚本不解析凭据引用、不登录服务器或自动部署；读取的原始资料仍可能含敏感内容，需按任务最小化加载。公开插件仅包含通用机制与合成测试材料。

## 为什么值得放进仓库

| 没有仓库记忆时 | 使用本插件后 |
| --- | --- |
| 每次新会话都要重新找入口、命令和高风险模块 | 仓库记忆先把 agent 引到正确位置 |
| 历史文档存在，但和当前代码难以关联 | 生成地图把代码结构、文档、测试、配置和修改历史连起来 |
| 后续很难回看关键改动发生过什么 | `<memory-docs-dir>/changes/` 记录改动时间、区域和上下文 |
| `AGENTS.md` 容易越写越长、越写越杂 | `AGENTS.md` 保持精简，深入信息交给结构化文档承载 |

## 适合哪些项目

- 会被 Codex 反复修改的仓库
- 既有行为必须保留的老系统或高风险系统
- 已有历史文档，希望继续被 agent 发现和利用的项目
- 希望 agent 基于项目事实工作，而不是每次重新猜测的团队

## 初始化后会得到什么

标准模式会在选定的记忆目录下创建以下主要入口。

```text
AGENTS.md
<memory-docs-dir>/
  README.md
  ARCHITECTURE.md
  MAINTENANCE.md
  generated/
    repository-map.md
    repository-understanding.md
    understanding-tasks.md
    understanding-tasks.json
    code-understanding.md
    memory-index.json
  changes/
    INDEX.md
    CURRENT.md
    by-area/
      README.md
    by-branch/
      README.md
  branches/
    INDEX.md
    <branch>.md
  product-specs/
    PRD.md
    initial-request.md
```

重点产物：

- `MAINTENANCE.md` 说明如何核验来源并维护项目知识。
- `repository-map.md`：把记忆文档、历史 docs 和项目线索串起来。
- `repository-understanding.md`：把原始扫描信号整理成项目目标、证据、边界、命令和风险摘要，供后续 agent 审阅。
- `understanding-tasks.md` 和 `understanding-tasks.json`：列出 agent 在替换生成猜测前必须阅读的证据文件。
- `code-understanding.md`：整理入口、API、测试、持久化、配置和代码风格等改动前必须知道的信息。
- `memory-index.json`：把代码路径、区域和应阅读的记忆文档关联起来，并记录 `schema_version`、优先级、置信度和原因。
- `product-specs/PRD.md`：保存用户项目描述形成的 PRD 草稿，供后续模型分析补全。
- `branches/`：保存分支级记忆；查询与记录脚本会读取当前 Git 分支，没有 Git 时使用 `unversioned`。
- `changes/`：让仓库自己保存改动账本，而不是依赖单次会话记忆。
- `AGENTS.md`：承载后续会话规则，包括改代码前读取索引记忆、行为变化时更新对应记忆文档、改完后记录代码变更。

## 初始化流程

1. 确认项目根目录。
2. 记录用户的记忆目标、业务说明和风险区域。
3. 按既有 docs 策略决定写入位置。
4. 生成记忆结构和仓库地图。
5. 根据项目证据生成 `repository-understanding.md`。
6. 生成语义理解阶段必须阅读的证据队列。
7. 生成路径到记忆文档的结构化索引。
8. 根据用户初始化描述生成 PRD 草稿和分支记忆档案。
9. 读取需求、依赖清单、入口、边界和核心模块，补全代码理解信息。
10. 将仓库记忆工作流规则写入 `AGENTS.md`。

Python 3.9+ 是主要运行时。PowerShell 入口只是参数转发包装器，会调用同目录的 Python 初始化器；如果没有 Python，则按 `skills/init-repository-memory/references/no-runtime-init.md` 通过直接编辑文件生成同一套结构。

## 已有 docs 处理策略

初始化器会把已有的非生成 `docs/` 目录视为历史文档。

| 情况 | 默认行为 | 明确替换 |
| --- | --- | --- |
| 不存在 `docs/` | 在 `docs/` 下创建记忆文档 | 不需要 |
| 已有历史 `docs/` | 在 `docs/repository-memory/` 下创建记忆文档 | 使用 `--docs-mode overwrite` 或 `-DocsMode overwrite` |
| 已有生成的记忆文件 | 保留用户手工改过的生成文档 | 只有明确要替换时才使用 `--force` 或 `-Force` |

选择覆盖时，旧 `docs/` 会先复制到 `.init-repository-knowledge-backups/`，再写入新的生成文档。

## 行为特点

- 扫描项目树时会跳过 `.git`、`node_modules`、`dist`、`build`、`.venv`、`target` 等常见生成目录。
- 检测项目名、依赖清单、常用命令、入口文件、源码边界、路由与 API、测试、持久化、配置和代码风格线索。
- 生成证据阅读队列，让后续 agent 在信任语义结论前先读关键文件。
- 将记忆工作流规则写入 `AGENTS.md`，后续会话可校验记忆质量、在改代码前查询相关知识、改完后记录变更，不再生成工具脚本。
- 支持 `--profile minimal|standard|full`；`minimal` 只生成核心记忆文件，`standard` 与 `full` 保留完整生成参考集。
- 将初始化描述保存在 `<memory-docs-dir>/product-specs/initial-request.md`，后续刷新时默认保留。
- 将初始化描述整理到 `<memory-docs-dir>/product-specs/PRD.md`，作为后续模型分析与 PRD 补全目标。
- 自然语言理解保留在 skill / agent 层：脚本只保存原始描述并生成确定性占位，agent 再根据用户语言补全 PRD、架构和分支记忆。
- 生成 `<memory-docs-dir>/branches/` 和 `<memory-docs-dir>/changes/by-branch/`，让分支相关工作能按当前 Git 分支查询和记录。
- 仅当现有 `AGENTS.md` 未覆盖同类项目规则时，才把内置代码改动约束写入 `AGENTS.md`。
- 提供 `references/agents-refactor-pass.md`，当用户明确要求优化 `AGENTS.md` 时，由 skill 使用模型判断进行精简整理。
- 不会自动导入 `andrej-karpathy-skills.md`；只有显式传参时才允许删除。

## 命令参考

<details>
<summary>直接使用 Python 或 PowerShell</summary>

从插件源码仓库运行以下命令，将 `../my-project` 换成目标项目路径。初始化脚本生成文件和阅读清单，随后由 Codex 阅读证据，补全项目相关内容。

Python：

```bash
python -B -X utf8 skills/init-repository-memory/scripts/init_memory_repository.py --root ../my-project
```

PowerShell：

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File skills/init-repository-memory/scripts/init_memory_repository.ps1 -Root ../my-project
```

只预览不写文件：

```bash
python -B -X utf8 skills/init-repository-memory/scripts/init_memory_repository.py --root ../my-project --dry-run
```

公共参数：

插件调用会把用户描述交给 skill。skill 会把这段文本作为 `--user-request` 传给脚本；直接运行脚本时需要显式传入。

| 行为 | Python | PowerShell |
| --- | --- | --- |
| 入口 | `--root <project-root>` | `-Root <project-root>` |
| 预览 | `--dry-run` | `-DryRun` |
| 用户描述 | `--user-request "<guidance>"` | `-UserRequest "<guidance>"` |
| 用户描述文件 | `--user-request-file memory-goal.md` | `-UserRequestFile memory-goal.md` |
| 已有 docs 处理 | `--docs-mode auto\|alias\|overwrite` | `-DocsMode auto\|alias\|overwrite` |
| 记忆文档别名目录 | `--memory-docs-dir docs/repository-memory` | `-MemoryDocsDir docs/repository-memory` |
| 布局 profile | `--profile minimal\|standard\|full` | `-Profile minimal\|standard\|full` |
| 替换生成文件 | `--force` | `-Force` |
| 删除但不导入 `andrej-karpathy-skills.md` | `--delete-andrej-file` | `-DeleteAndrejFile` |
| 兼容旧参数：保留 `andrej-karpathy-skills.md` | `--keep-andrej-file` | `-KeepAndrejFile` |

常用示例：

```bash
python -B -X utf8 skills/init-repository-memory/scripts/init_memory_repository.py --root ../my-project --user-request "保留发票行为，记录支付流程。"
```

```bash
python -B -X utf8 skills/init-repository-memory/scripts/init_memory_repository.py --root ../my-project --user-request-file memory-goal.md
```

```bash
python -B -X utf8 skills/init-repository-memory/scripts/init_memory_repository.py --root ../my-project --profile minimal --dry-run
```

后续修改代码时遵循生成的 `AGENTS.md`。改前先读 `generated/memory-index.json` 和近期变更记录，改后更新所选记忆目录下的 `changes/` 和对应文档。

</details>

## 安装与生命周期

- 需要安装本插件时，让 Codex 读取 [CODEX_PLUGIN_INSTALL.md](CODEX_PLUGIN_INSTALL.md)。
- 需要更新或卸载本插件时，让 Codex 读取 [CODEX_PLUGIN_UPDATE_UNINSTALL.md](CODEX_PLUGIN_UPDATE_UNINSTALL.md)。
- 生成的 `AGENTS.md` 规则块是后续会话入口；它会指向必须阅读的记忆文档和变更记录文件。

## 开发验证

**0.5.5** 通过了 94 项单元测试、3 个 Codex 行为用例和 7 组部署检查。三个用例在合成项目中分别验证双仓改动时保留人工编辑并记录两个源码版本、提到其他项目时仍选用当前项目账号，以及缺少部署证据时在交接记录中标明状态未知。[验证记录](tests/VALIDATION.md)

可选的模型评测需要 Python 3.11+、Git、已配置认证的 Codex CLI 和 `skill-up`，Windows 上使用 Git Bash。[复测说明](skills/init-repository-memory/evals/README.md)

<details>
<summary>运行仓库测试</summary>

Windows 包装脚本：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tests\run_unittest_clean.ps1
```

直接运行 unittest：

```bash
python -B -X utf8 -m unittest discover -s tests
```

</details>

## 依据

- OpenAI Harness Engineering: https://openai.com/index/harness-engineering
- Codex 插件构建文档: https://developers.openai.com/codex/plugins/build
