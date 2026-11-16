# Part B data schema

All CSV files are UTF-8 with BOM for Excel. JSON is the lossless source; bigint values are decimal strings. Human amount is in 18-decimal Token units; state balances and allowance use integer base units. Gas is integer gas units, not ETH.

| Field | Type | Meaning |
|---|---|---|
| run_id, code_hash | string | Timestamp/hash identity of this full run |
| repeat | integer | 1..EXPERIMENT_REPEATS |
| test_id, scenario, architecture | string | Test plan IDs and contract |
| step | string | main/outbound/approval/return/update |
| role | enum | action/setup_update/setup_approval |
| operation_type | enum | transfer/transferFrom/admin/mint/approve |
| method, actor | string | Function and signer role |
| sender, receiver | address | Holder/caller and target; for admin operations receiver means affected address |
| amount | decimal string/null | Token amount; blank for status updates |
| expected | enum | success/revert |
| actual | enum | success/revert/error |
| success | boolean | Transaction/call outcome is success |
| test_passed | boolean | All outcome/error/state/event assertions satisfied |
| submission_status | enum | mined/preflight_rejected/environment_error |
| gas_used | decimal string/null | Only actual receipt gasUsed |
| tx_hash | string/null | Only submitted transaction hash |
| failure_reason | string | Decoded Error(string), custom error name, or environment detail |
| error_arguments | JSON array | Decoded custom error arguments |
| assertion_error | string | Empty when assertions pass |
| before_state, after_state | JSON | Account states, partitions, allowance, supply; unchanged on rejection |
| contract_address | address | Fresh deployment used by this case |
| policy_pending | boolean | G12 observation awaiting policy confirmation |

Operation key: (run_id, repeat, test_id, step). Case-run key: (run_id, repeat, test_id).

case_results.csv/JSON adds status=PASS/FAIL/BLOCKED/N/A, operation_count and a case-level reason. Missing feature rows exist only at case level; no fake transaction rows are generated.

processed_results.csv excludes large state blobs and adds policy_scope and is_transfer_attempt. Metrics are in transfer_metrics.csv, policy_metrics.csv, gas_summary.csv, administrative_cost.csv and case_summary.csv. Definitions and denominators are in experiment_design/Evaluation_Metrics.md.

Each run is archived under results/runs/<run_id>/. Files directly under results/ are the latest run and are overwritten on rerun. The manifest stores versions and hashes; case ID mappings are checked against 53 unique IDs.
