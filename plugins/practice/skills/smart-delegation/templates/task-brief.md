# Task brief

- task_id:
- task_type: exploration | logs | implementation | refactor | tests | frontend | debugging | architecture | production
- mode:
- objective:
- non_goals:
- known_facts:
- unknowns / hypotheses:
- workspace:
- base_revision:
- baseline_changes: 用户既有修改及未跟踪文件；无则写 none
- read_scope:
- write_scope: Scout 必须 none
- dependencies: 未就绪依赖不允许自行假设
- constraints: 接口、设计规范、权限、外发、禁止操作
- acceptance_checks: 编号，每条可观察
- evidence_required: 路径/符号、实际 diff、测试命令与退出码、revision
- stop_conditions: 越界、改架构/接口、权限不足、超时/截断、无法验收
- budget: 并发≤2，任务级主 Agent返修≤1；真实硬限额与软约束分开
- output: templates/worker-result.md 格式；摘要优先，不返回原始长日志

Worker 不更新 Skill、项目规则或反馈，不再分包。不通过删测试/跳断言来制造成功。
