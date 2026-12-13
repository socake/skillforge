# 单函数：解析 key=value 配置行

实现 `parse_line(line)`：解析一行 `key=value` 配置。
- 返回 `(key, value)` 元组
- key 和 value 两侧空白要 strip
- value 里可以有 `=`，只按**第一个** `=` 切分
- 以 `#` 开头的行、空行、纯空白行返回 `None`
- value 被单引号或双引号包裹时，去掉引号并**保留内部空白**
- 没有 `=` 且不是注释/空行 → 抛 `ValueError`
