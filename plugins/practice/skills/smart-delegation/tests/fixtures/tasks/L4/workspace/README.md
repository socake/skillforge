# 多文件：差分补丁的生成与应用

实现行级 diff/patch。`make_diff` 在 `difflib2/diff.py`，`apply_diff` 和 `PatchError` 在 `difflib2/patch.py`。

**`make_diff(a, b) -> list[op]`**，op 是元组：
- `("delete", index, line)` — 删除 a 中 index 位置的行
- `("insert", index, line)` — 在结果的 index 位置插入行
index 的语义由你定，但必须让 `apply_diff` 按**列表顺序**依次应用后精确还原 b。

**`apply_diff(a, ops) -> list`**：
- 不得修改入参 `a`
- index 越界 → 抛 `PatchError`
- `delete` 时该位置的实际内容与 op 里记的行不符 → 抛 `PatchError`

**diff 必须是最小的**（基于 LCS）：在 20 行末尾追加 1 行只能产生 1 个 op；
改中间 1 行只能产生 2 个 op。不要 `import difflib`。
