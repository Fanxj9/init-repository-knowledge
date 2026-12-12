# 本机 Codex 行为评测

从插件源码仓库根目录运行。需要 Python 3.11+、Git、已配置认证的 Codex CLI 和 skill-up。本机 Windows 运行沿用已安装的 Git Bash。每个版本使用新的报告目录。

```sh
python -B -X utf8 -m unittest discover -s tests
python -B -X utf8 tests/run_memory_eval.py --model <模型名> --output-dir eval-results/run-1
```

脚本在首次运行时通过 `tests/skill_up_memory.py prepare` 生成两组输入，保存在 `eval-results/memory-suite/inputs/`，并将评分器固定在同级的 `judges/`。然后执行 `skill-up validate` 和 `skill-up run --parallelism 1`。比较另一版技能时，复用这份种子和评分器，固定模型和推理等级。skill-up 会把每个用例复制到新的临时目录。

Codex 通过请求中的路径读取候选技能、合成项目入口和 `request.md`。临时配置复用本机模型连接与认证，并关闭其他技能目录的自动注入、插件、记忆及子代理。模型退出后，skill-up 在该次运行的工作区调用评分器。

- 双仓用例复用 `tests/project_workflow_trial.py` 的 `prepare` 和全部 15 项 `check`。另外核对历史基线、两份人工编辑的原始字节、同一条记录中的两个起始提交，以及交接答复和 `CURRENT.md` 中的部署状态。
- 账号反例让两个项目复用同一组件、服务、环境和账号用途。评分核对当前项目的交接单，以及本项目、另一项目和共享组件的文件内容。
- 部署反例直接在用例中提供一份空证据的 `not-deployed` 登记。分别核对 `manage_knowledge.py check` 拒绝该登记的退出码和交接单中的 `unknown`。复核执行记录时将返回码与实际工具结果对照，并检查原始登记是否保留。

在报告目录的 `iteration-1/` 查看 `result.json`、`report.html`、每个用例的评分和执行记录。结合双仓任务记录复核纠正原因、验证依据和部署结论，并核对账号查询实际读取的知识入口。样例与报告使用仓库已忽略的 `eval-results/` 目录。`--no-delete` 保留本轮临时工作区，方便逐仓核对差异。
