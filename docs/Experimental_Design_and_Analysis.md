# Part B — Experimental Design and Results

Run ID: `2026-11-14T15-49-03.830Z-118e2e53`

## Scope and method

All 53 cases in the fixed-version test plan were mapped to executable operations or explicit capability exclusions. Each independent case deploys a fresh contract. F01–F03 share state intentionally; G13 records its three operations separately. All Token quantities use 18 decimals. C02 verifies the exact block-time unlock boundary. The same deterministic suite is repeated three times by default; these are controlled repetitions, not independent market samples.

Rejection cases use a static eth_call preflight. They verify revert data and unchanged contract state but do not submit transactions; their gasUsed and transaction hashes are missing, not zero. Successful operations are mined and measured from receipts. Each result checks exact account balances, supply, partition accounting, relevant allowances, investor state and transfer events.

## Coverage and results

Case runs: 159; PASS: 144; FAIL: 0; BLOCKED: 0; N/A: 15. Distinct cases: 53; repeats: 3; recorded operations: 156.

G12 matches the current implementation: removing sender approval without revocation still permits transfers. This is an observation with policy pending, not proof of regulatory compliance. It is excluded from policy-enforcement and false-rejection metrics.

## Normal transfer gas

| Architecture | Mean gas | n |
|---|---:|---:|
| ERC20Baseline | 52,143 | 3 |
| ERC1400Style | 80,368 | 3 |
| ERC3643Style | 61,192 | 3 |

Scenario A controls initial sender balance, amount and zero initial recipient balance. The 3643-style case authorizes both parties. Gas differences measure the implemented checks/storage updates; they do not establish that one complete token standard is always cheaper.

## Policy coverage and limitations

Policy metrics use the canonical case IDs in Evaluation_Metrics.md. Unsupported policies are N/A, not zero enforcement. The reported success rates describe deliberately selected test workloads, whose case composition differs by architecture. Do not treat their aggregate as comparable real-world liquidity. For a common workload comparison, use only the explicitly matched cases A01/A02/A03, B01/B03/B05, B02/B04/B06, C03/C04/C01 (not identical lock mechanisms), and D03/D04/D01 with their stated policy differences. Only Scenario A is used for the headline like-for-like gas chart.

No automatic authorization expiry, general partition transfer API or partition rule update is implemented. No real KYC/AML, legal risk estimate, price/slippage model or Monte Carlo market simulation is claimed.

## Reproducibility

Source/configuration hashes, dependency lockfile hash, test specification hash and runtime versions are stored in manifest.json. Raw operation data contains before/after state and logs identifiers; processed_results.csv is derived from it. The manifest has a run-specific timestamp; gas and controlled behavior should be reproducible under the same environment. The Python script recomputes all metrics and figures without Excel. Case-result workbooks supplied with this package are snapshots of this execution; after rerunning, use the newly generated CSV/JSON as authoritative results.
