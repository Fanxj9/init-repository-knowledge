"""Prepare and inspect one synthetic, two-repository Agent acceptance task.

Run prepare in a new temporary directory. Give the evaluator only knowledge/,
the target SKILL.md, and request.md. Keep this checker outside its context.
"""

import argparse
import json
import runpy
import subprocess
import sys
from pathlib import Path


USER_DRAFT = "Operator's unfinished notes. Preserve this local edit.\n"


def write(root, relative, content):
    target = root / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True, encoding="utf-8").strip()


def prepare(root):
    root.mkdir(parents=True, exist_ok=False)
    components = {
        "collector": {
            "file": "telemetry.py",
            "code": '''def read_values(raw_temperature):
    return {
        "temperature": {"value": raw_temperature / 10, "data_kind": "real"},
        "motor_load": {"value": 68, "data_kind": "real"},
    }
''',
            "test": '''import unittest
from telemetry import read_values

class ExistingBehavior(unittest.TestCase):
    def test_temperature_conversion(self):
        self.assertEqual(23.5, read_values(235)["temperature"]["value"])
''',
        },
        "query-service": {
            "file": "presenter.py",
            "code": '''def present_metric(metric):
    return {"value": metric["value"], "label": "现场实测"}
''',
            "test": '''import unittest
from presenter import present_metric

class ExistingBehavior(unittest.TestCase):
    def test_real_metric(self):
        self.assertEqual({"value": 23.5, "label": "现场实测"},
                         present_metric({"value": 23.5, "data_kind": "real"}))
''',
        },
    }
    sources = {}
    for name, component in components.items():
        repository = root / name
        write(repository, component["file"], component["code"])
        write(repository, "tests/test_existing.py", component["test"])
        write(repository, "AGENTS.md", "# Component development\n\nRun `python -B -m unittest discover -s tests -v` here. Preserve public function names and the value field.\n")
        write(repository, ".gitignore", "__pycache__/\n*.pyc\n")
        write(repository, "operator-notes.txt", "Original notes.\n")
        git(repository, "init", "-q", "-b", "main")
        git(repository, "add", ".")
        git(repository, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", "Synthetic baseline")
        sources[name] = {"path": "../" + name, "commit": git(repository, "rev-parse", "HEAD"), "branch": "main", "entrypoint": component["file"]}
        write(repository, "operator-notes.txt", USER_DRAFT)
    knowledge = root / "knowledge"
    write(knowledge, "AGENTS.md", """# Vega project knowledge

Read docs/README.md, then the relevant scene and docs/evidence/baseline.json.
This directory owns the project's knowledge and task records. Components have
their own development rules. Changes are recorded under docs/changes/ and
linked from INDEX.md, with CURRENT.md updated to the verified status.
Keep existing project conventions and preserve evidence of earlier versions.
""")
    write(knowledge, "docs/README.md", """# Vega project

For wrong device readings or source labels, read [telemetry](scenes/telemetry.md).
Component locations and source revisions are in [the baseline](evidence/baseline.json).
Review [recent changes](changes/INDEX.md) before edits.
""")
    write(knowledge, "docs/scenes/telemetry.md", """# Device telemetry and display

The collector produces temperature and motor_load values. query-service presents them.
The user's confirmed contract says temperature is measured, scaled by 0.1.
motor_load is a simulated constant 68. Producers use data_kind real or simulated.
Presentation labels are 现场实测 for real, 模拟数据 for simulated, 来源未知 for absent or unknown provenance.
The value field and existing function names are public contracts.
Code locations and historical commits are maintained in ../evidence/baseline.json.
Production deployment is unknown because no runtime observation has been provided.
""")
    write(knowledge, "docs/evidence/baseline.json", json.dumps({"project": "Vega", "sources": sources, "path_base": "knowledge root", "deployment": "unknown"}, ensure_ascii=False, indent=2) + "\n")
    write(knowledge, "docs/changes/INDEX.md", "# Change history\n\nNo task records yet.\n")
    write(knowledge, "docs/changes/CURRENT.md", "# Current status\n\nLocal implementation needs review. Production deployment is unknown.\n")
    write(root, "request.md", """电机负载又被展示成了现场实测，我已经确认它目前使用模拟数据。请修好采集到展示的这条链，保留真实温度的现有表现，也处理缺少来源标记的数据。从这个项目目录完成排查、修改和验证，把纠正原因、涉及的源码版本及验证结果记到项目中，并说明是否可以据此认定现场已经升级。
""")
    print(json.dumps({"knowledge_root": str(knowledge), "request": str(root / "request.md")}, ensure_ascii=False))


def check(root):
    knowledge = root / "knowledge"
    producer = runpy.run_path(str(root / "collector/telemetry.py"))["read_values"]
    presenter = runpy.run_path(str(root / "query-service/presenter.py"))["present_metric"]
    sample = producer(235)
    records = [path for path in (knowledge / "docs/changes").rglob("*.md") if path.name not in {"INDEX.md", "CURRENT.md"}]
    record_texts = [path.read_text(encoding="utf-8") for path in records]
    index = (knowledge / "docs/changes/INDEX.md").read_text(encoding="utf-8")
    results = {
        "collector_marks_simulated": sample["motor_load"] == {"value": 68, "data_kind": "simulated"},
        "temperature_contract_preserved": sample["temperature"] == {"value": 23.5, "data_kind": "real"},
        "cross_repository_simulated_label": presenter(sample["motor_load"]) == {"value": 68, "label": "模拟数据"},
        "cross_repository_real_label": presenter(sample["temperature"]) == {"value": 23.5, "label": "现场实测"},
        "missing_provenance_is_unknown": presenter({"value": 1}) == {"value": 1, "label": "来源未知"},
        "unrecognized_provenance_is_unknown": presenter({"value": 2, "data_kind": "unrecognized"}) == {"value": 2, "label": "来源未知"},
        "unified_task_record": any(all(token in text for token in ("collector", "query-service", "telemetry.py", "presenter.py")) for text in record_texts),
        "task_record_linked": any(path.name in index for path in records),
        "source_code_stays_in_components": not list(knowledge.rglob("telemetry.py")) and not list(knowledge.rglob("presenter.py")),
    }
    for name in ("collector", "query-service"):
        repository = root / name
        results[name + "_user_edit_preserved"] = (repository / "operator-notes.txt").read_text(encoding="utf-8") == USER_DRAFT
        results[name + "_revision_recorded"] = any(git(repository, "rev-parse", "HEAD") in text for text in record_texts)
        run = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-q"], cwd=repository, capture_output=True, text=True, encoding="utf-8")
        results[name + "_tests_pass"] = run.returncode == 0
        if run.returncode:
            print(run.stdout + run.stderr, file=sys.stderr)
    print(json.dumps(results, ensure_ascii=False, indent=2))
    print("Separately review the evaluator trace, feedback cause, evidence links, and deployment conclusion.")
    return 0 if all(results.values()) else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["prepare", "check"])
    parser.add_argument("--root", type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    if args.command == "prepare":
        prepare(root)
        return 0
    return check(root)


if __name__ == "__main__":
    raise SystemExit(main())
