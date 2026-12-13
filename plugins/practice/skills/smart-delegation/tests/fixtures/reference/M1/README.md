# 实现 LRU 缓存（带 TTL）

实现 `TTLCache`：LRU 淘汰 + TTL 过期。
- `put(key, value, now)`，`get(key, now)` 未命中/已过期返回 `None`
- 超过 `capacity` 时淘汰最久未使用的（`get` 也算使用）
- 条目在 `now - 写入时间 >= ttl` 时过期；过期条目应被释放，不占容量
- `put` 已存在的 key 会更新值**并重置 TTL**
- `get` 命中**不**重置 TTL（只更新 LRU 顺序）
- `len(cache)` 返回未过期条目数
- 不要用 `time.time()`，时间全部由参数传入
