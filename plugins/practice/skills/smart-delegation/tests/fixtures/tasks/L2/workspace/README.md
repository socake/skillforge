# 多文件：带依赖解析的任务调度器

实现 `Scheduler`：依赖图在 `sched/graph.py`，执行逻辑在 `sched/runner.py`。
`CycleError` 从 `sched.runner` 可导入。

- `add(name, fn, deps=None)` 注册任务；重复 name 抛 `ValueError`
- `run()` 按拓扑序**串行**执行，返回 `{name: 'ok'|'failed'|'skipped'}`
- 同一层（依赖已满足）的任务按 `add` 的注册顺序执行 —— 结果必须确定性可复现
- 有环 → 抛 `CycleError`（自环也算）；依赖不存在 → 抛 `KeyError`。两者都在 `run()` 时抛
- 某任务抛异常 → 标 `failed`，其**所有直接与间接下游**标 `skipped` 且不执行；
  不相关的任务照常跑
- 返回值存 `s.results[name]`，异常存 `s.errors[name]`
- 重复调用 `run()` 要能干净重跑，不受上次状态污染
