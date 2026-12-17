"""Optional paid-quota measurement. No tools. Only supply pre-approved non-sensitive fixtures."""

import argparse
import json
import subprocess
import time
from pathlib import Path


def main():
    p = argparse.ArgumentParser()
    p.add_argument("a", type=Path)
    p.add_argument("b", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--live", action="store_true", required=True)
    a = p.parse_args()
    ds = json.loads((Path(__file__).parent / "fixtures/examples.json").read_text())
    for i, d in enumerate(ds):
        pair = [("A", a.a), ("B", a.b)]
        for version, root in pair if i % 2 == 0 else pair[::-1]:
            target = a.out / f"{i}-{version}"
            target.mkdir(parents=True, exist_ok=True)
            if (target / "usage.json").exists():
                continue
            # Remove geometry and preserve only the known facts; do not run any generated code.
            facts = {
                k: v
                for k, v in d.items()
                if k in ("title", "subtitle", "nodes", "edges", "note", "warn")
            }
            prompt = (
                "离线格式基准。禁止使用工具、读取文件或执行命令。按以下 Skill 将末尾事实整理成单图语义 JSON，保留全部节点与关系，补充 layout.rows。仅返回 JSON。\n"
                + (root / "SKILL.md").read_text()
                + "\n事实记录\n"
                + json.dumps(facts, ensure_ascii=False)
            )
            t = time.monotonic()
            result = subprocess.run(
                [
                    "codex",
                    "exec",
                    "--ephemeral",
                    "--skip-git-repo-check",
                    "--sandbox",
                    "read-only",
                    "--json",
                    "-",
                ],
                input=prompt,
                text=True,
                capture_output=True,
                timeout=150,
                cwd=target,
            )
            rows = [
                json.loads(x) for x in result.stdout.splitlines() if x.startswith("{")
            ]
            usage = [x["usage"] for x in rows if "usage" in x]
            ans = "".join(
                x["item"]["text"]
                for x in rows
                if x["type"] == "item.completed"
                and x["item"]["type"] == "agent_message"
            )
            if not ans or not usage:
                raise RuntimeError(
                    f"no response or usage: {i} {version}, status {result.returncode}"
                )
            stats = dict(usage[-1], seconds=round(time.monotonic() - t, 3))
            (target / "answer.txt").write_text(ans)
            (target / "usage.json").write_text(json.dumps(stats))
            print(target.name, stats, flush=True)


if __name__ == "__main__":
    main()
