"""从源码检出运行本机 Codex 盲测。需要 Python 3.11+ 和已配置的 skill-up、Codex。"""

import argparse
import json
import os
import shutil
import subprocess
import tempfile
import tomllib
from pathlib import Path

from skill_up_memory import SUITE, prepare


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "skills/init-repository-memory/evals/eval.yaml"


def toml_value(value):
    if isinstance(value, dict):
        pairs = (f"{json.dumps(key)} = {toml_value(item)}" for key, item in value.items())
        return "{ " + ", ".join(pairs) + " }"
    if isinstance(value, list):
        return "[" + ", ".join(map(toml_value, value)) + "]"
    return json.dumps(value, ensure_ascii=False, allow_nan=False)


def evaluator_env(profile, source, settings, model):
    codex = profile / ".codex"
    codex.mkdir()
    private = {key: settings[key] for key in (
        "model_provider", "model_reasoning_effort", "cli_auth_credentials_store", "windows"
    ) if key in settings}
    provider = private.get("model_provider", "openai")
    providers = settings.get("model_providers", {})
    if provider in providers:
        private["model_providers"] = {provider: providers[provider]}
    private.update(
        model=model,
        features=dict(multi_agent=False, multi_agent_v2=False, plugins=False, memories=False,
                      apps=False, skill_search=False, skip_host_skill_discovery=True),
        skills={"include_instructions": False, "bundled": {"enabled": False}},
    )
    (codex / "config.toml").write_text(
        "".join(f"{key} = {toml_value(value)}\n" for key, value in private.items()), encoding="utf-8"
    )
    if (source / "auth.json").is_file():
        shutil.copyfile(source / "auth.json", codex / "auth.json")

    # 桌面聊天的 Core 注册和会话管道不适用于独立 CLI。保留 PATH、Git Bash 和提供方认证。
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith("CODEX_")}
    provider_key = providers.get(provider, {}).get("env_key")
    if provider_key and provider_key in os.environ:
        env[provider_key] = os.environ[provider_key]
    env.update(CODEX_HOME=str(codex), USERPROFILE=str(profile), HOME=str(profile),
               PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    if "GIT_CONFIG_GLOBAL" not in env and (Path.home() / ".gitconfig").is_file():
        env["GIT_CONFIG_GLOBAL"] = str(Path.home() / ".gitconfig")
    return env


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True, help="本轮报告使用的新目录")
    parser.add_argument("--model", help="固定模型，默认取本机 Codex 配置")
    args = parser.parse_args()
    source = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    settings = {}
    if (source / "config.toml").is_file():
        with (source / "config.toml").open("rb") as stream:
            settings = tomllib.load(stream)
    model = args.model or settings.get("model")
    if not model:
        parser.error("请用 --model 固定此次评测的模型")
    if not SUITE.exists():
        prepare(SUITE)
    subprocess.run(["skill-up", "validate", str(CONFIG)], cwd=ROOT, check=True)
    output = args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=False)
    # Windows CLI 的命令助手要求其私有配置位于系统 Temp 目录之外。
    with tempfile.TemporaryDirectory(prefix="memory-eval-", dir=os.environ.get("LOCALAPPDATA", Path.home())) as tmp:
        profile = Path(tmp)
        env = evaluator_env(profile, source, settings, model)
        try:
            command = ["skill-up", "run", str(CONFIG), "--engine", "codex", "--model", "openai/" + model,
                       "--parallelism", "1", "--no-delete", "--output-dir", str(output)]
            return subprocess.run(command, cwd=ROOT, env=env).returncode
        finally:
            (profile / ".codex/auth.json").unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())
