"""Run one isolated compiler. Keep cached, uncached and browser work separate."""

import copy
import hashlib
import json
import re
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def inputs():
    return json.loads((ROOT / "fixtures/examples.json").read_text())


def sample(fn, n):
    times = []
    for _ in range(n):
        start = time.perf_counter_ns()
        fn()
        times.append((time.perf_counter_ns() - start) / 1e6)
    return times


def run(skill, dest, mode):
    sys.path.insert(0, str(Path(skill).resolve() / "scripts"))
    import atlas
    import engine
    import svg
    import test_svg as tests
    from build_atlas import build_atlas

    ds = inputs()
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    if mode == "cold":
        engine.render(ds[3])
        return
    if mode == "time":
        with tempfile.TemporaryDirectory() as tmp:
            cache = Path(tmp)

            def batch(c):
                return [atlas.compile_one(d, "classic", c) for d in ds]

            batch(cache)

            def inc():
                d = copy.deepcopy(ds[0])
                d["title"] += str(time.perf_counter_ns())
                if atlas.compile_one(d, "classic", cache)[1]:
                    raise RuntimeError("stale hit")
                if not all(atlas.compile_one(d, "classic", cache)[1] for d in ds[1:]):
                    raise RuntimeError("miss")

            results = {
                "full": sample(lambda: batch(None), 5),
                "warm": sample(lambda: batch(cache), 30),
                "edit": sample(inc, 10),
            }
            print(json.dumps(results))
            return

    def save(k, s):
        (dest / (k + ".svg")).write_text(s)

    for theme in ("classic", "compact", "refined"):
        chapters = []
        figures = [atlas.scope(engine.render(d, theme), i) for i, d in enumerate(ds)]
        for i, s in enumerate(figures):
            save(f"{theme}-{i:02d}", s)
            title = re.search("<title[^>]*>(.*?)</title>", s)[1]
            chapters.append(
                dict(
                    id=f"d{i}",
                    title=title,
                    blocks=[dict(kind="figure", svg=s, caption=f"{i:02d} · {title}")],
                )
            )
        build_atlas(
            dict(title="Visual Atlas · 布局回归", chapters=chapters),
            dest / f"{theme}.html",
        )
    data = {
        "sequence": dict(
            actors=tests.SequenceTest.ACTORS, steps=tests.SequenceTest.STEPS
        ),
        "er": dict(entities=tests.ErTest.ENTITIES, relations=tests.ErTest.RELATIONS),
        "state": dict(
            states=tests.StateMachineTest.STATES,
            transitions=tests.StateMachineTest.TRANSITIONS,
        ),
        "swimlane": dict(
            lanes=tests.SwimlaneTest.LANES, steps=tests.SwimlaneTest.STEPS
        ),
    }
    for kind in ("timeline", "waterfall"):
        data[kind] = dict(
            spans=[
                dict(start=0, end=3, label="入队"),
                dict(start=2, end=8, label="处理"),
            ]
        )
    for kind, fields in data.items():
        save(
            kind,
            engine.render(
                dict(title="验收", subtitle="秒", mode="template", type=kind, **fields)
            ),
        )
    save("layers", svg.layers("分层", tests.LayersTest.NODES, tests.LayersTest.EDGES))
    save(
        "canvas",
        svg.canvas(
            "手排",
            "示例",
            1180,
            320,
            [dict(id="s", label="入口", x=90, y=110, w=160, h=66)],
            [],
        ),
    )
    d = dict(
        title="四节点",
        nodes=[dict(id=k, label=k) for k in "abcd"],
        edges=[{"from": i, "to": j} for i, j in zip("abc", "bcd")],
    )
    save("auto", engine.render(dict(d, mode="auto")))
    for i, n in enumerate(d["nodes"]):
        n.update(x=50 + i * 270, y=120, w=185)
    save("manual", engine.render(dict(d, mode="manual")))
    hashes = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(dest.iterdir())
        if p.suffix in (".html", ".svg", ".errors")
    }
    (dest / "hashes.json").write_text(json.dumps(hashes, indent=2))


if __name__ == "__main__":
    run(*sys.argv[1:])
