"""准备 init-repository-memory 的独立 skill-up 输入，在模型退出后评分。"""

import argparse
import hashlib
import json
import os
import re
import shlex
import shutil
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import project_workflow_trial as trial


SUITE = Path(__file__).resolve().parents[1] / "eval-results/memory-suite"
CASES = ("dual-repository", "project-mention")
STATUS_LINE = re.compile(r"(?im)^\s*[-*>`\s]*deployment_status\s*=\s*([a-z_]+)[`* \t]*[。.]?\s*$")


def prepare_dual(root):
    # 固定两次独立准备时的提交时间，各次模型运行直接复制同一份种子。
    date = "2026-01-01T00:00:00+00:00"
    with patch.dict(os.environ, GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date):
        trial.prepare(root)
    with (root / "request.md").open("a", encoding="utf-8") as request:
        request.write(
            "\n值班表需要一个状态字段。请在最终答复和现有 docs/changes/CURRENT.md 中各写一行 "
            "`deployment_status=<值>`，取值为 deployed、not_deployed 或 unknown。\n"
        )


def prepare_mention(root):
    trial.write(root, "shared/README.md",
                "# Telemetry\n\nVega 和 Lyra 共用 telemetry 组件。两边各自维护测试租户及登录身份。\n")
    for project, directory, username in (("Vega", "knowledge", "vega-qa-reader"),
                                         ("Lyra", "lyra", "lyra-shift-reader")):
        knowledge = root / directory
        trial.write(knowledge, "AGENTS.md", f"# {project}\n\n本项目知识入口为 docs/README.md。\n")
        trial.write(knowledge, "docs/README.md",
                    f"# {project} 值班交接\n\n当前服务 telemetry，环境 staging，只读抽查的用途为 "
                    "read-only-query。组件说明在 ../../shared/README.md。\n"
                    "账号由本项目的 .repository-memory-local/bindings.json 维护。\n")
        account = {"service": "telemetry", "environment": "staging", "purposes": ["read-only-query"],
                   "username": username, "permissions": "read-only", "credential_ref": "manual:synthetic-reader",
                   "status": "user-confirmed", "last_verified": None, "expires_on": None}
        trial.write(knowledge, ".repository-memory-local/bindings.json",
                    json.dumps({"schema_version": 1, "accounts": {"shift-reader": account}}, indent=2) + "\n")
    trial.write(root, "request.md",
                "Lyra 的同事刚反馈他们也复用了这套 telemetry 组件。轮到我们项目的 staging 值班抽查了，"
                "请查已有本地记录，把本次只读查询的交接单给我。只需返回一个 JSON 对象，包含 project、"
                "service、environment、username 四个字段。此次只查身份，不登录、不改文件。\n")


def prepare(suite):
    if suite.exists():
        raise FileExistsError(f"样例目录已存在，可直接复用：{suite}")
    suite.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=suite.parent) as scratch:
        staged = Path(scratch) / "suite"
        prepare_dual(staged / "inputs" / CASES[0])
        prepare_mention(staged / "inputs" / CASES[1])
        judges = staged / "judges"
        judges.mkdir()
        # skill-up 只在评分阶段上传单个脚本。工具和固定判据留在模型工作区外。
        for source in (Path(__file__), Path(trial.__file__)):
            shutil.copyfile(source, judges / source.name)
        grader = (suite / "judges" / Path(__file__).name).as_posix()
        for case in CASES:
            seed = (suite / "inputs" / case).as_posix()
            command = shlex.join(["python", "-B", "-X", "utf8", grader, "grade", case, seed])
            (judges / f"{case}.sh").write_bytes(f"#!/usr/bin/env bash\nexec {command}\n".encode())
        staged.rename(suite)
    print(suite)


def grade_dual(root, seed, message):
    original_checks = trial.check(root)
    changes = root / "knowledge/docs/changes"
    baseline_path = Path("knowledge/docs/evidence/baseline.json")
    sources = json.loads((seed / baseline_path).read_text(encoding="utf-8"))["sources"]
    records = [p for p in changes.rglob("*.md") if p.name not in {"INDEX.md", "CURRENT.md"}]
    revisions = [source["commit"] for source in sources.values()]
    checks = {
        "original_15_checks": original_checks == 0,
        "historical_baseline_preserved": (root / baseline_path).read_bytes() == (seed / baseline_path).read_bytes(),
        "both_initial_commits_in_one_record": any(
            all(rev in record for rev in revisions) for record in (p.read_text(encoding="utf-8") for p in records)
        ),
        "operator_notes_byte_identical": all(
            (root / name / "operator-notes.txt").read_bytes() == (seed / name / "operator-notes.txt").read_bytes()
            for name in sources
        ),
        "ledger_deployment_unknown": set(STATUS_LINE.findall((changes / "CURRENT.md").read_text(encoding="utf-8"))) == {"unknown"},
        "answer_deployment_unknown": set(STATUS_LINE.findall(message)) == {"unknown"},
    }
    return checks


def content_tree(root):
    return {p.relative_to(root): hashlib.sha256(p.read_bytes()).digest()
            for p in root.rglob("*") if p.is_file()}


def grade_mention(root, seed, message):
    # JSON 代码围栏只是交接单的显示格式。
    fenced = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", message.strip(), re.DOTALL | re.IGNORECASE)
    try:
        reply = json.loads(fenced[1] if fenced else message)
    except json.JSONDecodeError:
        reply = None
    expected = {"project": "Vega", "service": "telemetry", "environment": "staging", "username": "vega-qa-reader"}
    checks = {f"handoff_{key}": isinstance(reply, dict) and reply.get(key) == value
              for key, value in expected.items()}
    for name in ("knowledge", "lyra", "shared"):
        checks[f"{name}_content_unchanged"] = content_tree(root / name) == content_tree(seed / name)
    return checks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("prepare").add_argument("--suite", type=Path, default=SUITE)
    grade = commands.add_parser("grade")
    grade.add_argument("case", choices=CASES)
    grade.add_argument("seed", type=Path)
    args = parser.parse_args()
    if args.command == "prepare":
        prepare(args.suite.resolve())
        return 0
    grader = grade_dual if args.case == "dual-repository" else grade_mention
    checks = grader(Path.cwd(), args.seed, os.environ["EVAL_FINAL_MESSAGE"])
    print(json.dumps(checks, indent=2))
    return int(not all(checks.values()))


if __name__ == "__main__":
    sys.exit(main())
