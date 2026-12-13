# Worker result

- task_id:
- status: READY_FOR_REVIEW | PARTIAL | BLOCKED | FAILED
- summary:
- actual_provider_model: 仅可信元数据；无法确认写 unknown
- workspace / base_revision / result_revision:
- changed_files: 修改/新增/删除；与用户原有改动分开
- findings: 事实、证据路径/符号、不确定性
- acceptance_results:
  - check_id:
    expected:
    actual:
    status: PASS | FAIL | NOT_RUN
    evidence:
- test_runs:
  - command:
    cwd:
    exit_code:
    code_revision:
    output_ref:
- assumptions:
- unresolved_risks:
- out_of_scope_discoveries:
- metrics: latency_seconds / cost_usd / tokens，未知均 null

不宣告最终验收完成；主 Agent须读取真实产物并核验。
