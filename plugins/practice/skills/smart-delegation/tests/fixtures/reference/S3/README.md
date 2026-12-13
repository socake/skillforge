# 修 bug：滑动窗口限流器边界错误

`RateLimiter` 有 bug：超过限额时没有正确拦截。修好它。
语义：每 `window_sec` 秒窗口内最多 `max_calls` 次；被拒绝的调用**不占用**配额。
窗口边界取闭区间：一次记在 `t` 的调用，只有当 `now - t > window_sec` 时才离开窗口
（即 `t=0`、`window_sec=10` 时，`now=10` 仍占配额，`now=11` 才释放）。
不要改类名或方法签名。
