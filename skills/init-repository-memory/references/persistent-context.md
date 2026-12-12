# 一次告知，跨会话复用

目标是让用户不必反复说明项目位置、服务入口、测试身份和历史约束。持久文件、加载入口、更新规则和验收必须同时具备。只安装一个 skill 或生成文档，并不保证每次会话都会自动读取全部知识。

## 项目内优先

默认把当前知识项目作为任务范围：`AGENTS.md` → 本项目知识入口 → 命中场景 → 相关来源和本地绑定。用户明确指定了另一个目标路径或要求切换项目时，按其明确意图选择；仅提到另一个项目不构成切换。进入外部源码目录读代码或执行命令后，仍保持原业务项目的知识、环境与账号范围。

在项目目录开新会话不依赖全局登记。源码位置、Git/部署版本、服务连接、账号用途、功能依据和变更记录都由项目自身维护。已有基线登记、场景和维护工具时直接复用，不为适配本技能再建一套 catalog。

项目目录也是跨仓任务的统一工作入口。同一会话可根据已有登记访问和修改多个组件，命令分别使用对应代码目录，任务记录回写本项目。按 [项目工作流](project-workflow.md) 完成组件规则读取、跨仓验证和纠正回归。

## 存储职责

| 层 | 内容 | 加载方式 |
| --- | --- | --- |
| 项目知识 | 场景、服务、来源版本、已核验结论、决策与变更 | 项目入口 → 场景 → 相关证据；版本化的可共享内容 |
| 本地运行上下文 | 内网入口、访问方式、账号用途/权限、凭据位置 | `.repository-memory-local/bindings.json`；只加载任务相关条目 |
| 可选全局导航 | 已知项目的名称/别名、知识根目录与入口 | `$CODEX_HOME/repository-memory/projects.json`，默认 `~/.codex`；仅在无项目上下文或用户明确要求切换时查询 |
| 可选全局规则 | 项目内优先、避免重复询问和保持范围的简短规则 | Codex home 的 `AGENTS.md`；需用户授权后添加，保留原规则；不保存各项目业务事实 |

`projects.json` 是本技能约定的本机导航文件，不是 Codex 必需文件，也不是项目知识库或自动注入上下文。项目迁移或分享以自身知识文件为准，全局导航可按需重建。私密绑定和全局导航不进入公共 Git；受控凭据仅记录引用，不把密码留在知识正文中。

Codex 原生 memories 可辅助回忆偏好和过去任务；不要手工重写其生成的 `memories/` 或 `memories_v2/` 文件，也不要把启用原生记忆当作本技能正常运行的条件。原生记忆与这里的可审阅项目知识互补。它不保证即时更新、覆盖全部会话或证明当前生产状态。

## 写入与纠正

在用户已授权的知识维护/项目任务中，遇到首次提供且后续会复用的信息，同一任务内写入合适位置，并简短告知维护了哪些条目。不要为了日常回忆而再询问一次已确认的位置。只保存与项目有关的稳定事实、任务约束和决策，不归档整个会话。

1. 先读取现有记录，避免同义名重复建项。
2. 分清用户明确告知、代码观察、运行验证和推断。保存来源说明与日期；明确告知账号不等于已经登录成功。
3. 新信息矛盾时保留旧依据并记录纠正；不要把最近一句未经核实的转述自动升级为当前事实。
4. 路径移动、分支切换、账号停用、凭据轮换、环境升级时复核相关条目；更新其适用范围。无关信息不用全量重查。
5. 普通只读问答不会偷偷改写共享事实。已授权项目维护中的确定性修正无需再询问；涉及无法从证据判断的业务取舍才澄清。

需要从无项目上下文定位已知项目时，才添加可选导航；固定在项目目录工作的用户不需要登记。使用安装后的脚本路径：

```bash
python <skill-dir>/scripts/project_registry.py register --id example --name "Example project" --root <knowledge-root> --entrypoint README.md --alias "示例项目"
python <skill-dir>/scripts/project_registry.py recall --task "检查示例项目的接口" --cwd <cwd>
# 仅当用户明确选定该项目或要求切换时使用，不把文本中提到的名字当作授权切换。
python <skill-dir>/scripts/project_registry.py recall --project example --cwd <cwd>
```

`recall` 默认先识别当前目录及 Git 边界内的本地指导，命中后直接返回，不读取全局登记。否则，当前目录落在登记的知识根内时，以最深的知识根为准；仅在没有本地项目上下文时才按任务中的名称/别名导航。`--project` 按精确 ID 选择用户明确指定的目标；不存在时失败，不回退到另一个项目。这个脚本只辅助定位，不替代 Codex 原生指令发现与指令优先级。

重复登记相同信息不会改文件。确认的纠正使用 `--replace`。旧 `code_roots` 字段和参数仅保留格式兼容，不作为项目归属或代码位置的权威，不在召回输出中使用；新登记默认留空。迁移旧项时先核对项目内已有路径，再仅清理该项的副本，保留其他项目。共有源码目录无法确定当前业务项目，服务、环境和账号不得跨项目借用。名称或同一根目录对应多个项目时不选第一个。入口失效时报告已记住的位置不可达，不在别处重新创建一个“同名项目”。

## 本地连接与账号

已有受控本地绑定时沿用其结构与读取方法。新建本技能的绑定时，先运行 `manage_knowledge.py init`，确认 `.repository-memory-local/` 被忽略且未跟踪，再通过文件编辑维护 `bindings.json`。脚本会拒绝已被 Git 跟踪的本地目录；它不会自动清理 Git 历史。下面均为合成示例，真实值只写在用户的本地文件。

```json
{
  "schema_version": 1,
  "paths": {
    "backend-code": "/absolute/local/backend"
  },
  "connections": {
    "api-staging": {
      "service": "api",
      "environment": "staging",
      "endpoint": "https://example.invalid",
      "access_method": "browser through approved gateway",
      "config_ref": "config:application-staging",
      "source": "user-confirmed; record actual confirmation date"
    }
  },
  "accounts": {
    "qa-reader": {
      "service": "api",
      "environment": "staging",
      "purposes": ["smoke-test", "read-only-query"],
      "username": "example-reader",
      "permissions": "read-only",
      "credential_ref": "password-manager:example-test-account",
      "status": "user-confirmed",
      "last_verified": null,
      "expires_on": null
    }
  }
}
```

`paths` 的值是绝对路径；运行机器不同可以更换绑定，来源身份保持不变。连接记录还应说明上传/升级渠道、租户、角色和配置位置，只记录已知字段。不要把带密码的 URL、Cookie、临时登录码或令牌写入 endpoint。

账号以 `service + environment + purpose` 选择。`credential_ref` 只允许引用前缀 `env:`、`keychain:`、`vault:`、`password-manager:`、`config:`、`manual:`，引用不能包含密钥值。`status` 为 `unknown/user-confirmed/verified/disabled/expired`；只有实际验证过才能标 `verified` 并填写 `last_verified`。账号字段恰好遵循示例；其他补充依据放本地连接说明或变更记录。账号过期/禁用或多个可用账号匹配时，脚本拒绝自动选择。

```bash
python <skill-dir>/scripts/recall_account.py --root <knowledge-root> --service api --environment staging --purpose smoke-test
```

命令成功时，标准输出是一个 JSON 对象，包含用户名、权限、验证状态和凭据引用，可直接交给 `ConvertFrom-Json` 或 `json.loads`。标准错误保留身份召回提示。命令不读取密码，不登录。真正测试时使用任务已授权的账号和原有凭据渠道，不默认选择生产管理员。用户尚未提供身份时留空并说明缺口，不编造“默认测试账号”。知识库记住授权背景，但不是永久访问授权；新操作仍以当前任务权限为准。

## 最小启动规则

项目内 `AGENTS.md` 和知识入口是常规启动方式；只安装技能不会自动读完知识。仅在用户要求跨目录复用并授权安装配置时，把类似下面的短块追加到 Codex home 的 `AGENTS.md`。标记便于幂等更新；不要覆盖已有规则，不要把整个知识库塞进去。实际路径和隐私信息仅保存在本机。

```markdown
<!-- repository-memory-bootstrap:start -->
处理已有项目任务前，使用 init-repository-memory 技能，优先读取用户明确指定项目或当前项目的 AGENTS.md 和知识入口。项目内会话不依赖全局登记；仅在没有项目上下文或用户明确要求切换时，按需使用 repository-memory/projects.json 导航。提到其他项目或进入共用源码目录不自动切换业务范围、环境或账号。先查本项目记录，不重复询问已知位置、服务入口和测试账号；仅加载相关场景与本地绑定，按需复核可变事实。已授权维护中的持久信息和纠正写回本项目，沿用已有权威登记，不复制到全局索引。密码和令牌只保存受控凭据引用；记忆不授予额外访问权限。
<!-- repository-memory-bootstrap:end -->
```

也可在用户已经维护的入口中放等价规则，避免第二套启动配置。Codex 自动发现以当前工作目录/项目主目录为入口；没有 Git 等项目根标记时官方机制只检查当前目录，因此无 Git 的知识库应从其根目录启动会话。其他源码目录的开发规则需要显式读取，但不改变知识所属项目。安装后使用新会话验证，不声称当前已加载的旧技能上下文自动切换到新版。

## 新会话验收

优先验证在项目根目录开新会话，只给任务，不重复给源码/服务位置；即使全局索引不存在或损坏，也能从本项目入口找到证据。在任务中提到另一个项目、打开共有源码时不能悄然改变知识、环境和账号。另测显式选定目标和从无项目上下文按名称导航。区分脚本进程测试与实际新会话验证，不把前者称为模型效果验收。

再检查相同服务在 staging/production 的账号不会串用；已禁用/过期账号被拒绝；源码漂移阻止把旧结论当当前事实；重复写入相同信息不产生无意义改动。不要把含真实凭据的材料用于公开评测。

只有规则而没有项目内容时，应报告“入口已配置，项目事实待补充”。已有项目知识但未登记全局导航，不是缺失项目记忆。账号或运行证据未提供时，不声称“大脑已知道一切”。
