# 公开发布与隐私检查

公开的对象是通用 skill 和合成测试。业务知识库、本机导航、服务器连接、账号身份、原始资料、会话记录和真实审查报告都不属于本仓库的公开内容。项目知识即使可版本管理，也不表示获准公开。

## 检查确定的提交

完成代码与人工 diff 审查后提交，再执行：

```powershell
python -B -X utf8 tools/prepare_public_release.py --ref HEAD --history
```

工具检查所选提交、所有本地可达分支/标签的历史文件与提交元数据。输出只包含类别、相对位置、行号和对象 ID，不输出命中原文；路径本身敏感时也会隐藏。发现风险返回非零，不允许导出。工作区和暂存区尚未提交的修改不会被扫描或打包，因此必须核对输出的提交 ID。公开整个 GitHub 仓库前，另行确认远端分支、标签、PR、附件、Actions 日志和发布附件；本地检查不覆盖那些未拉取或不在 Git 中的内容，也不改变仓库可见性。

可使用仓库外的 UTF-8 文件补充真实客户名称、私有域名或其他内部标识，每行一个，用 `--deny-file <local-file>` 加入检查。该文件和真实审查报告不得提交。工具检测常见凭据、部分本机路径、私网 IPv4、需要复核的邮箱及私密文件。以 `SYNTHETIC_` 开头且只含大写字母/数字/下划线的测试赋值可用于公开回归；项目记忆写入没有这个豁免。二进制、符号链接和子模块会要求人工处理，不会被悄悄放行。工具不识别全部个人信息、客户业务信息或自定义密钥，不能作为完全脱敏证明。

检查前复核 Git 提交姓名/邮箱；本仓库维护者可使用自己的 GitHub noreply 身份。不要为通过检查而把敏感值改写到提交消息、文件名、测试期望、截图或哈希旁的备注中。已有真实秘密时先处理凭据失效，再按授权处理历史和其他副本，不能只从 HEAD 删除。

## 导出安装包

从同一个审阅提交导出到仓库外的新目录：

```powershell
python -B -X utf8 tools/prepare_public_release.py --ref HEAD --history --output-dir <new-directory-outside-repository>
```

只从 Git blob 读取 `.codex-plugin/plugin.json`、`skills/` 下受支持的文本资源及许可证，另写 `PUBLIC-RELEASE.json` 保存来源提交、版本和文件 SHA-256。目录必须不存在，不覆盖、不删除原目录，也不复制 `.git`、IDE 状态、字节码、测试运行产物或未跟踪文件。若将来新增二进制资源，应先设计其单独的人工审阅与清单，不能直接放宽整个目录的准入。

安装方式见 [CODEX_PLUGIN_INSTALL.md](CODEX_PLUGIN_INSTALL.md)。发布附件如需 ZIP，只压缩这个干净目录，压缩后核对完整清单；不得压缩开发目录或已使用的 Codex 缓存。安装后还应核对整个缓存与导出包的路径集合和哈希，而不只比较 `SKILL.md`。

## 数据流限制

内置记忆脚本没有网络上传或遥测客户端，读取本地文件并执行本地 Git 查询；显式来源绑定允许读取知识目录外的资料。模型会话、Obsidian 插件/Sync、备份工具和后续 RAG 服务可能有各自的数据流，`.gitignore` 对这些渠道无效。见 [privacy-boundaries.md](skills/init-repository-memory/references/privacy-boundaries.md)。
