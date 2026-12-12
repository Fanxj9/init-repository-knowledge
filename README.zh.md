<div align="center">

# Init Repository Knowledge

**把仓库变成 Codex 可先读取的事实记忆。**

[English](README.md) · [安装说明](CODEX_PLUGIN_INSTALL.md) · [更新与卸载](CODEX_PLUGIN_UPDATE_UNINSTALL.md)

</div>

`init-repository-knowledge` 是一个面向重复使用场景的 Codex 插件。它会在下一次 agent 改代码前，先为仓库建立一套可长期维护的项目记忆，让后续修改基于项目事实，而不是偏离需求或生成幻觉假设：带记忆工作流规则的精简 `AGENTS.md`、结构化知识文档、自动生成的仓库地图和修改记录。

结果很直接：后续会话不再反复猜入口、命令和风险区，而是先基于仓库事实开始工作。

## 0.5.5 部署状态的证据校验

目录检查和记忆查询现在要求 `not-deployed` 引用目标环境的运行证据。旧交接记录缺少依据时，部署状态按 `unknown` 报告。获得维护授权后，先在变更记录中保留原结论，再修正登记。[证据模型](skills/init-repository-memory/references/evidence-model.md)

## 0.5.4 账号召回的 JSON 输出

`recall_account.py` 成功时向标准输出写入一个账号对象，身份提示写入标准错误。PowerShell 和 Python 均可直接解析完整输出。本机 Codex 评测覆盖双仓证据维护，以及提到其他项目时的测试账号选择。[评测说明](skills/init-repository-memory/evals/README.md)

## 0.5.3：隐私边界与干净发布包

命令索引只保留脚本名称，不再复制命令正文；凭据检查覆盖请求、生成文档、变更记录和 catalog，本地绑定与历史备份在写入前受忽略规则保护。安装改为从已审阅提交导出的干净包，避免把 Git 配置、IDE 文件和忽略缓存复制进插件缓存。见[公开发布检查](PUBLIC_RELEASE.md)和[运行时隐私边界](skills/init-repository-memory/references/privacy-boundaries.md)。这些检查不能替代业务保密审查或宿主的数据控制。

## 从一个项目入口完成跨仓工作

项目位置、服务入口、账号用途和历史约束可以在首次确认后持久保存，后续会话先读取已有记录。可选的核心领域本体把资料、Git 快照、服务/环境/部署、业务场景和单条结论连接到原有变更账本。来源漂移会阻止复用旧结论；未知、冲突、历史和模拟状态不会自动升级成已验证事实。

在项目目录开会话，直接从该项目的 `AGENTS.md` 和知识入口读取。代码位置、服务/账号范围与历史保存在本项目，沿用既有证据登记。全局 `projects.json` 仅在尚未确定项目时提供可选导航，缺失也不影响项目内启动。提到其他项目或打开共用源码不切换上下文；用户明确要求另一个目标时可用 `recall --project <id>`。

一个业务任务涉及多个代码仓时，Agent 根据知识定位各组件，在同一会话按各仓约定修改和验证，并将结果统一回写项目账本。用户纠正关联到实际根因、修复位置和行为验收，已记录的项目事实可在后续任务复用。

- [跨仓执行、反馈改进与行为验收](skills/init-repository-memory/references/project-workflow.md)
- [跨会话记忆与本地账号](skills/init-repository-memory/references/persistent-context.md)
- [本体、证据模型和命令](skills/init-repository-memory/references/evidence-model.md)
- [OpenAI、Anthropic 与代码知识库方案调研](skills/init-repository-memory/references/solution-research.md)
- [覆盖完整项目要求的调查清单](skills/init-repository-memory/references/project-evidence-checklist.md)

使用标准库 Python 和 Markdown/JSON，不强制引入图数据库或向量库。Codex 原生 memories 保持独立。需要新建证据结构时用 `manage_knowledge.py --root <project-root> init`，已有登记和人工内容优先复用。项目内跨会话复用依靠自身入口，不要求全局登记；只有跨项目定位需要时才配置可选导航。安装插件不等于全部项目和账号都已录入。

新增校验覆盖来源漂移、运行证据与源码分离、局部真实/模拟数据、账号环境/用途与失效、重复写入、路径逃逸、忽略文件和新进程复用。脚本不解析凭据引用、不登录服务器或自动部署；读取的原始资料仍可能含敏感内容，需按任务最小化加载。公开插件仅包含通用机制与合成测试材料。

## 为什么值得放进仓库

| 没有仓库记忆时 | 使用本插件后 |
| --- | --- |
| 每次新会话都要重新找入口、命令和高风险模块 | 仓库记忆先把 agent 引到正确位置 |
| 历史文档存在，但和当前代码难以关联 | 生成地图把代码结构、文档、测试、配置和修改历史连起来 |
| 后续很难回看关键改动发生过什么 | `docs/changes/` 记录改动时间、区域和上下文 |
| `AGENTS.md` 容易越写越长、越写越杂 | `AGENTS.md` 保持精简，深入信息交给结构化文档承载 |

## 适合哪些项目

- 会被 Codex 反复修改的仓库
- 既有行为必须保留的老系统或高风险系统
- 已有历史文档，希望继续被 agent 发现和利用的项目
- 希望 agent 基于项目事实工作，而不是每次重新猜测的团队

## 初始化后会得到什么

默认情况下，记忆文档写入 `docs/`。如果目标项目已经存在非本插件生成的 `docs/` 目录，则默认改写入 `docs/repository-memory/`，只有明确要求覆盖时才会替换 `docs/`。

```text
AGENTS.md
<memory-docs-dir>/
  README.md
  ARCHITECTURE.md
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

- `AGENTS.md`：保持精简，把后续 agent 引到正确的工作上下文。
- `repository-map.md`：把记忆文档、历史 docs 和项目线索串起来。
- `repository-understanding.md`：把原始扫描信号整理成项目目标、证据、边界、命令和风险摘要，供后续 agent 审阅。
- `understanding-tasks.md` 和 `understanding-tasks.json`：列出 agent 在替换生成猜测前必须阅读的证据文件。
- `code-understanding.md`：整理入口、API、测试、持久化、配置和代码风格等改动前必须知道的信息。
- `memory-index.json`：把代码路径、区域和应阅读的记忆文档关联起来，并记录 `schema_version`、优先级、置信度和原因。
- `product-specs/PRD.md`：保存用户项目描述形成的 PRD 草稿，供后续模型分析补全。
- `branches/`：保存分支级记忆；查询与记录脚本会读取当前 Git 分支，没有 Git 时使用 `unversioned`。
- `changes/`：让仓库自己保存改动账本，而不是依赖单次会话记忆。
- `AGENTS.md`：承载后续会话规则，包括改代码前读取索引记忆、行为变化时更新对应记忆文档、改完后记录代码变更。

## 一步开始

在 Codex 中安装插件后运行：

```text
$init-repository-memory 为当前项目初始化记忆仓库。
```

运行完成后，按任务读取这些入口：

- `AGENTS.md`
- `<memory-docs-dir>/generated/repository-understanding.md`
- `<memory-docs-dir>/generated/understanding-tasks.md`
- `<memory-docs-dir>/generated/code-understanding.md`
- `<memory-docs-dir>/generated/memory-index.json`
- `<memory-docs-dir>/product-specs/PRD.md`
- `<memory-docs-dir>/branches/INDEX.md`

已有记录和仓库证据能够回答的问题直接调查；只有会改变任务范围或带来真实风险的缺口才补问。历史 `docs/` 默认保留并使用别名目录。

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

Python：

```bash
python skills/init-repository-memory/scripts/init_memory_repository.py --root .
```

PowerShell：

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File skills/init-repository-memory/scripts/init_memory_repository.ps1 -Root .
```

只预览不写文件：

```bash
python skills/init-repository-memory/scripts/init_memory_repository.py --root . --dry-run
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
python skills/init-repository-memory/scripts/init_memory_repository.py --root . --user-request "老计费系统；保留发票行为，并记录高风险支付流程。"
```

```bash
python skills/init-repository-memory/scripts/init_memory_repository.py --root . --user-request-file memory-goal.md
```

```bash
python skills/init-repository-memory/scripts/init_memory_repository.py --root . --docs-mode overwrite
```

初始化后，后续修改代码时按生成的 `AGENTS.md` 规则执行：改前读取 `memory-index.json` 和近期变更记录，改后更新 `docs/changes/` 和对应记忆文档。

</details>

## 安装与生命周期

- 需要安装本插件时，让 Codex 读取 [CODEX_PLUGIN_INSTALL.md](CODEX_PLUGIN_INSTALL.md)。
- 需要更新或卸载本插件时，让 Codex 读取 [CODEX_PLUGIN_UPDATE_UNINSTALL.md](CODEX_PLUGIN_UPDATE_UNINSTALL.md)。
- 生成的 `AGENTS.md` 规则块是后续会话入口；它会指向必须阅读的记忆文档和变更记录文件。

## 开发验证

<details>
<summary>运行仓库测试</summary>

Windows 包装脚本：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tests\run_unittest_clean.ps1
```

直接运行 unittest：

```bash
python -B -m unittest discover -s tests
```

</details>

## 依据

- OpenAI Harness Engineering: https://openai.com/index/harness-engineering
- Codex 插件构建文档: https://developers.openai.com/codex/plugins/build
