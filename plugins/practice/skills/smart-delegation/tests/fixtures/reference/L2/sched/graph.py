# 依赖图：拓扑排序、环检测


class CycleError(Exception):
    """依赖图中存在环（自环也算）。"""

    def __init__(self, message="dependency cycle detected", nodes=None):
        super().__init__(message)
        self.nodes = list(nodes) if nodes else []


def check_missing(order, deps):
    """依赖指向未注册的任务时抛 KeyError。"""
    known = set(order)
    for name in order:
        for dep in deps.get(name, ()) or ():
            if dep not in known:
                raise KeyError(dep)


def topo_sort(order, deps):
    """确定性拓扑排序。

    order: 按注册顺序排列的任务名列表（决定同层任务的先后）
    deps:  {name: [dep, ...]}

    依赖缺失抛 KeyError，有环抛 CycleError。
    """
    check_missing(order, deps)

    rank = {name: i for i, name in enumerate(order)}
    dep_sets = {
        name: list(dict.fromkeys(deps.get(name, ()) or ())) for name in order
    }

    indegree = {name: len(dep_sets[name]) for name in order}
    dependents = {name: [] for name in order}
    for name in order:
        for dep in dep_sets[name]:
            dependents[dep].append(name)

    ready = sorted((n for n in order if indegree[n] == 0), key=lambda n: rank[n])
    result = []
    while ready:
        # 每步取「依赖已满足」的任务中注册顺序最靠前的那个 -> 确定性可复现。
        # 由此当注册顺序本身是合法拓扑序时，执行顺序恰好等于注册顺序。
        name = ready.pop(0)
        result.append(name)
        newly = False
        for child in dependents[name]:
            indegree[child] -= 1
            if indegree[child] == 0:
                ready.append(child)
                newly = True
        if newly:
            ready.sort(key=lambda n: rank[n])

    if len(result) != len(order):
        done = set(result)
        stuck = [n for n in order if n not in done]
        raise CycleError(
            "dependency cycle detected: " + ", ".join(map(str, stuck)), nodes=stuck
        )
    return result
