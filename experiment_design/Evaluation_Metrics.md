# Evaluation metrics / 指标口径

## Data levels

- Case: one row of the 53-case plan. 48 executable; 5 capability exclusions.
- Case-run: one case in one repetition. Default 3 repetitions =159 rows; 144 executable, 15 N/A.
- Operation: a measured action. G13 has two transfers and one approval; F02/F03 each include a separate administrative update. Default 156 operations.
- Initialization deployment, mint, approval and identity setup are outside measurement unless explicitly listed as a measured action or setup_update/setup_approval.

## Gas consumption

Use receipt.gasUsed only when an operation is mined. Group by architecture, scenario, test_id and step; report n, mean, median, sample standard deviation, min and max. Do not pool unrelated operations.

Scenario A is the main common-workload comparison: Alice starts with 100 Token, Bob with zero; Alice transfers 10; all required conditions are met. Initialization/admin costs are excluded from this transfer Gas and reported separately where measured.

Rejected operations are explicitly eth_call preflights; no transaction is submitted. Gas is null, never zero. This implementation does not measure the cost of mined reverts. Three identical deterministic repeats are reproducibility checks, not a statistical model of market Gas variability.

## Transfer execution success rate

Numerator: actual=success transfer/transferFrom action operations. Denominator: resolved transfer/transferFrom action operations (success or revert). Exclude approve/admin/mint/capability and setup roles. Unresolved environment failures are reported separately, never silently treated as rejection.

Report by architecture and scenario with attempt counts. G13 contributes two transfer attempts per repeat. The architectures have different test mixes; all-suite aggregate rates must not be used as a liquidity ranking. The rates include deliberate invalid attempts.

## Policy enforcement rate

Numerator: PASS canonical case-runs. Denominator: resolved canonical case-runs in the same policy scope. Report applicable/resolved/unresolved counts. A PASS requires outcome, reason, state and relevant event checks, not only a reverted call.

Canonical sets (other overlapping G checks are diagnostic only):

| Architecture | Policy | Case IDs |
|---|---|---|
| ERC3643Style | whitelist | B05, B06 |
| ERC3643Style | timed_lockup | C01, C02 |
| ERC3643Style | revocation | D01, D02 |
| ERC1400Style | partition | E01, E02, G09, G10, G22 |

Unsupported architecture/policy pairs have zero applicable tests and rate=null (Excel display: N/A). A 100% rate describes only the implemented policies and selected tests; capability coverage is separate. ERC1400 LOCKED is a fixed partition restriction, not a timed lockup.

G12 is an implementation observation with policy pending; it is excluded from policy enforcement.

## False rejection rate

Numerator: expected=success but actual=revert resolved transfer actions. Denominator: expected=success resolved transfer actions. Exclude G12 while its policy is pending. This is legality under the implemented test specification, not a legal opinion. Zero denominator => null, not 0%.

## Administrative update cost

First authorization=F05, revocation=F06, setting a future lock=F07. Only successful mined receipts; n/mean/median/std/min/max. ERC20 and ERC1400 have no matching functions => N/A. F02/F03 updates are preserved separately because storage transition costs differ (clear vs set).

## Missing data and failures

- N/A capability: no operation; no Gas; not a failure.
- Preflight rejection: actual=revert; no Gas/hash.
- FAIL: resolved behavior or state violates specification.
- BLOCKED: setup/network/runner error; no policy conclusion.
- expected and actual always separate; transaction success differs from test_passed.
- Repetition is controlled replication; duplicated scenario coverage is not independent evidence.
