# 方案依据与取舍

核查日期：2026-12-01。以下是直接阅读官方资料与 GitHub 项目说明得到的能力对比，不是市场份额排名或独立性能测评。公众号提供一个业务场景实践，不能作为所有设计决策的唯一依据。

## 主流路线如何组合

| 路线与一手资料 | 解决什么问题 | 本技能的采用方式与边界 |
| --- | --- | --- |
| [OpenAI 定制层次](https://learn.chatgpt.com/docs/customization/overview)、[Codex memories](https://learn.chatgpt.com/docs/customization/memories)、[AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md) | 持久规则、跨会话回忆、可复用技能和外部工具各有职责 | 项目内入口承接持久事实，全局仅存可选导航与通用规则；不修改原生记忆生成文件，不宣称原生记忆能证明部署事实 |
| [Claude Code memory](https://code.claude.com/docs/en/memory)、[Anthropic context engineering](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) | 项目指令与自动笔记；索引加载，详细主题按需读取；即时检索和结构化笔记 | 入口保持短，相关知识按需读取；维护稳定事实和用户纠正，不把所有历史聊天灌入上下文 |
| [Aider repo map](https://aider.chat/docs/repomap.html)、[Aider](https://github.com/Aider-AI/aider) | 关键符号、文件依赖和相关性排序，在上下文预算内提供代码地图 | 保留确定性路径索引；按任务选择入口和符号。现有扫描器是线索扫描，不伪称 AST/LSP 级调用图 |
| [Serena](https://github.com/oraios/serena) | MCP 提供符号/引用导航与编辑能力、项目记忆 | 项目已有 Serena/LSP 时优先使用真实符号和反向引用；本轮不重复实现语言服务器，不自动安装新的服务 |
| [GitHub Copilot repository indexing](https://docs.github.com/en/copilot/concepts/context/repository-indexing) | 用语义代码索引弥合自然语言与代码名称的差异，并更新索引 | 把语义检索作为候选定位手段；精确标识、版本、证据定位仍需验证。没有实际建索引时不宣称已有向量 RAG |
| [Basic Memory](https://github.com/basicmachines-co/basic-memory) | 本地 Markdown、观察和链接组成知识网络，经 MCP 被多种客户端消费，Obsidian 可直接读写 | 保持 Markdown 可审阅、结构化元数据可检查；已有系统可做适配，不新增一套内容真相源 |
| [Graphiti](https://github.com/getzep/graphiti) | 时态事实、来源、增量图构建与混合检索；自托管需要图数据库、模型等组件 | 采用事实状态、核验时间、历史快照和替代关系；需要复杂实体/时间查询时再评估图后端，不仅为画图而引入运行依赖 |
| [Mem0](https://github.com/mem0ai/mem0) | 用户/会话/Agent 记忆、实体关联及多信号召回 | 区分用户偏好、会话经验与工程事实；自动记忆不替代代码版本和生产证据。仓库自己的效果数字不作为本技能的测评结果 |
| [DeepWiki-Open](https://github.com/AsyncFuncAI/deepwiki-open) | 从代码库生成 Wiki、关系说明和代码导览 | 接受编纂式文档思路；生成内容仍须验证来源、权限和生命周期，不把生成即发布当事实认证 |
| [LLM Wiki 原始提案](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f)、[LiveX Wiki 实践](https://mp.weixin.qq.com/s/4uC38wILZ18yNNHW0YwoDA) | 原始来源、编纂知识、约束和维护；业务域—场景—共享知识，正反向回源 | 以业务场景聚合跨仓链路；使用稳定身份和验证约束。本技能没有宣称实现 [OKF](https://github.com/GoogleCloudPlatform/knowledge-catalog/blob/main/okf/SPEC.md) 的全部规范 |

Claude 文档在核查时说明自动记忆的 MEMORY.md 启动加载有大小限制，详细主题按需读；具体上限可能变化，因此不把数字写成跨产品的强制常量。OpenAI 官方同样说明技能按需加载，原生 memories 可能延后生成，不能作为必须执行规则的唯一载体。

2026-12-02 针对项目作用域补查 [Codex 指导发现规则](https://learn.chatgpt.com/docs/agent-configuration/agents-md#how-codex-discovers-guidance)及 [Codex 实现](https://github.com/openai/codex/blob/main/codex-rs/core/src/agents_md.rs)：全局指导与项目路径上的指导分层加载，更靠近当前目录的规则更具体；未找到项目根时只检查当前目录。这支持把项目知识入口放在用户开会话的项目根目录。`repository-memory/projects.json` 是本技能的可选导航约定，不属于该原生加载机制；多个项目共享代码也不代表共享业务证据、服务环境或测试身份。

此次也核查了 [Continue](https://github.com/continuedev/continue) 的 README；其在核查时声明仓库只读且不再积极维护，因此没有把旧教程中的安装建议直接用于本次实现。第三方维护状态、权限和模型成本都要在真正引入时重新检查。

## 推荐构成

1. **持久上下文与加载入口**：用户说过的项目位置、约束、账号用途保存在正确作用域；启动规则确保后续会话先读取。
2. **代码事实层**：多仓固定提交、dirty 状态、接口/事件/符号和双向依赖调查。工具能确定的由工具提供，业务判断由 Agent 回源完成。
3. **核心领域本体与业务 Wiki**：明确来源、服务、环境、部署、场景、结论的身份和关系；连接到变更/验证记录。具体业务实体随已证实的需求扩展。
4. **分层检索**：先定位项目/域/场景，再精确查标识和符号，必要时补语义召回。检索未命中不等于不存在影响。
5. **更新与验证**：源码/配置变化触发受影响知识复核，保留历史与冲突；完整审查补查未建模入口。提供回归样本和明确失败结果。
6. **访问与发布边界**：可共享描述、本机绑定、凭据保管分开；读到资料不等于获得执行授权；Git 推送检查实际变更和历史。

## 本体的投入顺序

本体有益的部分是“对象是什么、关系意味着什么、什么证据支持它、何时失效”。因此第一版完整覆盖核心追溯关系，并验证它们；不先穷举所有工业设备、工艺或企业术语。对真实任务反复遇到的跨系统 ID、单位冲突、关系基数或历史窗口，再加入扩展模型、迁移与测试。仅写概念说明不算完成本体落地；本技能的 catalog 校验器和查询/记录命令承担可执行部分。

当前实现采用标准库文件方案，提供代码导航线索和可验证的知识网络；未引入向量索引、图数据库、AST 全语言解析或自动生产巡检。这些可与当前结构结合，但须以明确的任务收益、来源权限和维护成本证明必要性。

## 验证结果如何解读

结构、哈希与路由测试用于证明工具约束；独立任务用于发现加载和判断错误。二者都不能直接推出模型效果提升百分比。评测固定任务、运行时、模型和来源版本，保留正例、歧义、未知、版本漂移与敏感信息边界；区分没有知识覆盖、错误路由、证据过期和 Agent 未遵循知识。已观察到的失败才进入下一轮修改，避免不断追加无证据的通用规则。

2026-12-02 阅读[《AI知识库自进化实践：从对话轨迹到领域资产》](https://mp.weixin.qq.com/s/KEw1vO0rMMMxd9HxIhG7XA)正文及关键图表。文章按完整对话轮分析纠正、补充信息和推进，经过归因、知识提炼与独立审查改进资产。本技能采用与任务关联的反馈记录、已有知识去重、明确根因和实际行为验收，具体流程见 [project-workflow.md](project-workflow.md)。项目专有路径、版本、环境与账号用途按项目价值保留，推广为通用规则时再评估复用性。文章报告的摩擦下降属于其团队观察，本技能的效果使用自身任务验证。
