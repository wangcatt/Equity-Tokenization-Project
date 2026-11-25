"""Recompute Part B metrics and charts from recorded JSON. No Excel dependency.

Run from the repository root: python experiments/analyze_results.py
"""
import csv
import json
import math
import statistics
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / 'results'
FIGURES = ROOT / 'figures'
ARCHES = ['ERC20Baseline', 'ERC1400Style', 'ERC3643Style']
POLICY = {
    'B05': 'whitelist', 'B06': 'whitelist',
    'C01': 'timed_lockup', 'C02': 'timed_lockup',
    'D01': 'revocation', 'D02': 'revocation',
    'E01': 'partition', 'E02': 'partition', 'G09': 'partition',
    'G10': 'partition', 'G22': 'partition',
}


def save_csv(name, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with (RESULTS / name).open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)


def stats(values):
    return dict(n=len(values), mean=statistics.mean(values) if values else None,
                median=statistics.median(values) if values else None,
                std=statistics.stdev(values) if len(values) > 1 else 0 if values else None,
                minimum=min(values) if values else None, maximum=max(values) if values else None)


def ratio(a, b):
    return a / b if b else None


def calculate():
    raw = json.loads((RESULTS / 'raw_experiment_results.json').read_text(encoding='utf-8-sig'))
    cases = json.loads((RESULTS / 'case_results.json').read_text(encoding='utf-8-sig'))
    spec = json.loads((ROOT / 'experiment_design/test_cases.json').read_text(encoding='utf-8-sig'))
    manifest = json.loads((RESULTS / 'manifest.json').read_text(encoding='utf-8-sig'))
    ids = {s['id'] for s in spec}
    assert len(ids) == 53
    assert len(cases) == 53 * manifest['repeats']
    assert len({(c['repeat'], c['test_id']) for c in cases}) == len(cases), 'Duplicate case runs'
    assert all(c['test_id'] in ids for c in cases)
    assert len({(r['repeat'], r['test_id'], r['step']) for r in raw}) == len(raw), 'Duplicate operations'
    assert all(r['code_hash'] == manifest['code_hash'] for r in raw)
    assert all(c['code_hash'] == manifest['code_hash'] for c in cases)
    assert all(r['gas_used'] is None and r['tx_hash'] is None
               for r in raw if r['submission_status'] == 'preflight_rejected')
    assert all(int(r['gas_used']) > 0 and r['tx_hash']
               for r in raw if r['submission_status'] == 'mined')
    grouped = defaultdict(list)
    for r in raw:
        grouped[(r['repeat'], r['test_id'])].append(r)
    for c in cases:
        rows = grouped[(c['repeat'], c['test_id'])]
        assert c['operation_count'] == len(rows)
        if c['status'] == 'PASS':
            assert rows and all(r['test_passed'] for r in rows)
        if c['status'] == 'N/A':
            assert not rows

    processed = []
    for r in raw:
        # Deliberately retain test-set duplicates in diagnostic data. Policy metrics
        # use the explicit canonical POLICY set instead of every repeated scenario.
        processed.append({k: v for k, v in r.items()
                          if k not in ('before_state', 'after_state', 'error_arguments')} |
                         {'policy_scope': POLICY.get(r['test_id'], ''),
                          'is_transfer_attempt': r['role'] == 'action' and r['operation_type'] in ('transfer', 'transferFrom')})
    save_csv('processed_results.csv', processed)

    per_case = []
    for s in spec:
        rr = [c for c in cases if c['test_id'] == s['id']]
        per_case.append({'test_id': s['id'], 'scenario': s['scenario'], 'architecture': s['architecture'],
                         'name': s['name'], 'runs': len(rr), 'pass': sum(c['status'] == 'PASS' for c in rr),
                         'fail': sum(c['status'] == 'FAIL' for c in rr),
                         'blocked': sum(c['status'] == 'BLOCKED' for c in rr),
                         'not_applicable': sum(c['status'] == 'N/A' for c in rr),
                         'policy_pending': s['id'] == 'G12'})
    save_csv('case_summary.csv', per_case)

    success, gas, admin, policy = [], [], [], []
    for arch in ARCHES:
        for scenario in 'ABCDEFG':
            transfers = [r for r in raw if r['architecture'] == arch and r['scenario'] == scenario
                         and r['role'] == 'action' and r['operation_type'] in ('transfer', 'transferFrom')]
            # An infrastructure error is unresolved, not a rejected transfer.
            valid = [r for r in transfers if r['actual'] in ('success', 'revert')]
            legal = [r for r in valid if r['expected'] == 'success' and not r['policy_pending']]
            success.append({'architecture': arch, 'scenario': scenario, 'attempts': len(valid),
                            'unresolved_attempts': len(transfers) - len(valid),
                            'successes': sum(r['actual'] == 'success' for r in valid),
                            'rejections': sum(r['actual'] == 'revert' for r in valid),
                            'success_rate': ratio(sum(r['actual'] == 'success' for r in valid), len(valid)),
                            'legal_attempts': len(legal),
                            'false_rejections': sum(r['actual'] == 'revert' for r in legal),
                            'false_rejection_rate': ratio(sum(r['actual'] == 'revert' for r in legal), len(legal))})
        for s in spec:
            if s['architecture'] != arch:
                continue
            for step in sorted({r['step'] for r in raw if r['test_id'] == s['id']}):
                rr = [r for r in raw if r['test_id'] == s['id'] and r['step'] == step
                      and r['actual'] == 'success' and r['submission_status'] == 'mined' and r['gas_used'] is not None]
                if rr:
                    gas.append({'architecture': arch, 'scenario': s['scenario'], 'test_id': s['id'],
                                'step': step, 'operation_type': rr[0]['operation_type'],
                                'role': rr[0]['role'], **stats([int(r['gas_used']) for r in rr])})
        for name, caseid in [('first_authorization', 'F05'), ('revoke_investor', 'F06'), ('set_lockup', 'F07')]:
            rr = [r for r in raw if r['architecture'] == arch and r['test_id'] == caseid and r['actual'] == 'success' and r['gas_used'] is not None]
            admin.append({'architecture': arch, 'operation': name, **stats([int(r['gas_used']) for r in rr])})
        for scope in ['whitelist', 'timed_lockup', 'revocation', 'partition']:
            rr = [c for c in cases if c['architecture'] == arch and POLICY.get(c['test_id']) == scope]
            resolved = [c for c in rr if c['status'] in ('PASS', 'FAIL')]
            policy.append({'architecture': arch, 'policy': scope, 'applicable_tests': len(rr),
                           'resolved_tests': len(resolved), 'unresolved_tests': len(rr)-len(resolved),
                           'correct_tests': sum(c['status'] == 'PASS' for c in resolved),
                           'enforcement_rate': ratio(sum(c['status'] == 'PASS' for c in resolved), len(resolved))})
    for name, rows in [('transfer_metrics.csv', success), ('gas_summary.csv', gas),
                       ('administrative_cost.csv', admin), ('policy_metrics.csv', policy)]:
        save_csv(name, rows)
    summary = {'manifest': manifest, 'case_summary': per_case, 'transfer_metrics': success,
               'gas_summary': gas, 'administrative_cost': admin, 'policy_metrics': policy}
    (RESULTS / 'metrics_summary.json').write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding='utf-8')
    return summary


def charts(summary):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False})
    FIGURES.mkdir(exist_ok=True)
    labels = ['ERC-20', '1400-style', '3643-style']
    colors = ['#54728C', '#168E9C', '#DE9F49']
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    rows = [next(r for r in summary['gas_summary'] if r['architecture'] == a and r['scenario'] == 'A') for a in ARCHES]
    bars = ax.bar(labels, [r['mean'] for r in rows], color=colors)
    ax.bar_label(bars, labels=[f"{r['mean']:,.0f}" for r in rows], padding=4)
    ax.set(ylabel='Gas units', title='Normal transfer gas | Scenario A', ylim=(0, max(r['mean'] for r in rows) * 1.2))
    fig.text(.5, .015, f"New recipient balance = 0; {summary['manifest']['repeats']} controlled repeats; successful mined transfers only.", ha='center', fontsize=8)
    fig.tight_layout(rect=(0, .04, 1, 1)); fig.savefig(FIGURES / 'gas_comparison.png', dpi=180); plt.close(fig)

    fig, axes = plt.subplots(1, 3, figsize=(11, 4), sharey=True)
    for ax, arch, title, color in zip(axes, ARCHES, labels, colors):
        rr = [r for r in summary['transfer_metrics'] if r['architecture'] == arch]
        for i, r in enumerate(rr):
            if r['attempts']:
                ax.bar(i, 100*r['success_rate'], color=color)
                ax.text(i, 100*r['success_rate']+3, f"n={r['attempts']}", ha='center', fontsize=7)
            else: ax.text(i, 5, 'N/A', ha='center', fontsize=7, rotation=90)
        ax.set(xticks=range(7), xticklabels=list('ABCDEFG'), title=title, ylim=(0, 120), xlabel='Scenario')
    axes[0].set_ylabel('Transfer execution success (%)')
    fig.suptitle('Diagnostic suite results | Different case mixes; not a market liquidity ranking')
    fig.tight_layout(); fig.savefig(FIGURES / 'transfer_success_rate.png', dpi=180); plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 4.7))
    for i, (arch, label, color) in enumerate(zip(ARCHES, labels, colors)):
        rr = [r for r in summary['policy_metrics'] if r['architecture'] == arch]
        for j, r in enumerate(rr):
            x=j+(i-1)*.25
            if r['enforcement_rate'] is not None:
                ax.bar(x, r['enforcement_rate']*100, width=.23, color=color, label=label if j == (3 if arch==ARCHES[1] else 0) else None)
                ax.text(x, 103, f"n={r['applicable_tests']}", ha='center', fontsize=7)
            else: ax.text(x, 4, 'N/A', rotation=90, ha='center', fontsize=7)
    ax.set(xticks=range(4), xticklabels=['Whitelist', 'Timed lockup', 'Revocation', 'Partition'], ylabel='Correct applicable tests (%)', ylim=(0, 123), title='Policy enforcement | Explicit supported-policy test set')
    ax.legend(loc='upper right', fontsize=8)
    fig.tight_layout(); fig.savefig(FIGURES / 'policy_enforcement.png', dpi=180); plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 4.5))
    rr = [r for r in summary['administrative_cost'] if r['architecture'] == 'ERC3643Style']
    bars = ax.bar(['First authorization', 'Revoke investor', 'Set lockup'], [r['mean'] or 0 for r in rr], color=colors[2])
    ax.bar_label(bars, labels=[f"{r['mean']:,.0f}" if r['mean'] is not None else 'N/A' for r in rr], padding=4)
    ax.set(ylabel='Gas units', title='Administrative cost | ERC3643-style supported operations')
    ax.set_ylim(0,max(r['mean'] or 0 for r in rr)*1.25 or 1)
    fig.text(.5,.015,'ERC-20 and 1400-style: these administrative interfaces are not implemented (N/A).',ha='center',fontsize=8)
    fig.tight_layout(rect=(0,.04,1,1));fig.savefig(FIGURES / 'administrative_cost.png',dpi=180);plt.close(fig)


def report(s):
    counts=s['manifest']['counts']
    lines=['# Part B — Experimental Design and Results', '',
           f"Run ID: `{s['manifest']['run_id']}`", '',
           '## Scope and method', '',
           'All 53 cases in the fixed-version test plan were mapped to executable operations or explicit capability exclusions. '
           'Each independent case deploys a fresh contract. F01–F03 share state intentionally; G13 records its three operations separately. '
           'All Token quantities use 18 decimals. C02 verifies the exact block-time unlock boundary. '
           'The same deterministic suite is repeated three times by default; these are controlled repetitions, not independent market samples.', '',
           'Rejection cases use a static eth_call preflight. They verify revert data and unchanged contract state but do not submit transactions; '
           'their gasUsed and transaction hashes are missing, not zero. Successful operations are mined and measured from receipts. '
           'Each result checks exact account balances, supply, partition accounting, relevant allowances, investor state and transfer events.', '',
           '## Coverage and results', '',
           f"Case runs: {counts['case_runs']}; PASS: {counts['pass']}; FAIL: {counts['fail']}; BLOCKED: {counts['blocked']}; N/A: {counts['not_applicable']}. "
           f"Distinct cases: 53; repeats: {s['manifest']['repeats']}; recorded operations: {counts['operations']}.", '',
           'G12 matches the current implementation: removing sender approval without revocation still permits transfers. '
           'This is an observation with policy pending, not proof of regulatory compliance. It is excluded from policy-enforcement and false-rejection metrics.', '',
           '## Normal transfer gas', '', '| Architecture | Mean gas | n |', '|---|---:|---:|']
    for r in s['gas_summary']:
        if r['scenario']=='A':lines.append(f"| {r['architecture']} | {r['mean']:,.0f} | {r['n']} |")
    lines += ['', 'Scenario A controls initial sender balance, amount and zero initial recipient balance. The 3643-style case authorizes both parties. '
              'Gas differences measure the implemented checks/storage updates; they do not establish that one complete token standard is always cheaper.', '',
              '## Policy coverage and limitations', '',
              'Policy metrics use the canonical case IDs in Evaluation_Metrics.md. Unsupported policies are N/A, not zero enforcement. '
              'The reported success rates describe deliberately selected test workloads, whose case composition differs by architecture. '
              'Do not treat their aggregate as comparable real-world liquidity. For a common workload comparison, use only the explicitly matched cases A01/A02/A03, '
              'B01/B03/B05, B02/B04/B06, C03/C04/C01 (not identical lock mechanisms), and D03/D04/D01 with their stated policy differences. '
              'Only Scenario A is used for the headline like-for-like gas chart.', '',
              'No automatic authorization expiry, general partition transfer API or partition rule update is implemented. '
              'No real KYC/AML, legal risk estimate, price/slippage model or Monte Carlo market simulation is claimed.', '',
              '## Reproducibility', '',
              'Source/configuration hashes, dependency lockfile hash, test specification hash and runtime versions are stored in manifest.json. '
              'Raw operation data contains before/after state and logs identifiers; processed_results.csv is derived from it. '
              'The manifest has a run-specific timestamp; gas and controlled behavior should be reproducible under the same environment. '
              'The Python script recomputes all metrics and figures without Excel. Case-result workbooks supplied with this package are snapshots of this execution; '
              'after rerunning, use the newly generated CSV/JSON as authoritative results.', '']
    (ROOT/'docs/Experimental_Design_and_Analysis.md').write_text('\n'.join(lines),encoding='utf-8')


if __name__ == '__main__':
    summary = calculate()
    report(summary)
    charts(summary)
    print('Data validated; metrics, report and four figures regenerated.')
