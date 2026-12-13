# 多文件：事件总线 + 中间件 + 重放

在 `bus/core.py` 实现 `EventBus`，中间件相关代码放 `bus/middleware.py` 并在 core 里引用。

- `subscribe(topic, handler)` 返回一个订阅句柄；`unsubscribe(handle)` 取消
- handler 的调用签名是 `handler(payload)` —— **只传 payload，不传 topic**
- `publish(topic, payload)` 按订阅顺序同步调用所有匹配 handler
- topic 支持通配：`user.*` 匹配 `user.created`，不匹配 `order.created`
- **单个 handler 抛异常不能影响其它 handler**，也不能让 publish 抛出；
  异常记进 `bus.errors`，元素形如 `(handler, exception)`
- `use(fn)` 注册中间件。`fn(topic, payload)` 返回新的 `(topic, payload)`，
  返回 `None` 表示丢弃该事件。多个中间件**按注册顺序**链式执行
- `publish` 会记录历史。`replay(topic)` 把匹配的历史事件重新投给当前订阅者，
  用的是**中间件处理后**的 payload，重放时不再跑一遍中间件
