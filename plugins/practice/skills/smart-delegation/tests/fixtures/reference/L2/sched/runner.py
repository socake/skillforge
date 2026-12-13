from .graph import CycleError, topo_sort

__all__ = ["Scheduler", "CycleError"]


class Scheduler:
    """见 README。"""

    def __init__(self):
        self._order = []      # 注册顺序
        self._fns = {}        # name -> callable
        self._deps = {}       # name -> [dep, ...]
        self.results = {}     # name -> fn 返回值
        self.errors = {}      # name -> 任务抛出的异常
        self.status = {}      # name -> 'ok'|'failed'|'skipped'

    def add(self, name, fn, deps=None):
        if name in self._fns:
            raise ValueError("duplicate task: %r" % (name,))
        self._order.append(name)
        self._fns[name] = fn
        self._deps[name] = list(deps) if deps else []
        return self

    def run(self):
        # 每次 run 从干净状态开始，不受上一次运行污染
        self.results = {}
        self.errors = {}
        self.status = {}

        # 依赖不存在 -> KeyError；有环（含自环）-> CycleError
        order = topo_sort(self._order, self._deps)

        status = {}
        for name in order:
            # 拓扑序保证依赖已定状态，因此直接上游即可传播到所有间接下游
            blocked = any(
                status.get(dep) in ("failed", "skipped") for dep in self._deps[name]
            )
            if blocked:
                status[name] = "skipped"
                continue
            try:
                value = self._fns[name]()
            except Exception as exc:  # 任务异常需记录而非中断整个调度
                status[name] = "failed"
                self.errors[name] = exc
            else:
                status[name] = "ok"
                self.results[name] = value

        self.status = status
        return status
