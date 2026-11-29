"""Seal-defect grid for analysis_v5.layer_v5 + layer_counts_v5 (80 single-instance cases and one group of 7).

  python3 -B -m pytest tests/test_seal_defect_grid_v5.py
  python3 -B tests/test_seal_defect_grid_v5.py [--verbose]

No code is changed. It builds rows as the earlier layers leave them, with the explicit seal.regeneration_state, runs
the two layers, and checks every case against the rule:
- identical: the seal's v5 status holds, agreements included (ineligible -> not_eligible_v5; out of range ->
  premise_violated; eligible and in range -> the refutation stays with seal_defect, the agreement stays not_sealed);
- different or failed: v5 status "not established", nothing reclassified, an observed refutation stays counted, the
  instance enters the noise report and the measures as a failure;
- every defect has a line at the top; the row, counts, groups and verdict_v5 agree;
- every instance verdict_v5 excludes carries the cause of its counts row (not_eligible_v5 -> not_eligible,
  premise_violated -> premise_violated, not_completed or no_prediction -> N0_not_finished), and every row neither
  counted nor not_sealed is excluded.
Exit 1 if any case departs from the rule or the analysis refuses."""
import sys, json, tempfile, itertools, io, contextlib
from pathlib import Path
LN = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(LN)); sys.path.insert(0, str(LN / 'tests'))
VERBOSE = '--verbose' in sys.argv
import analysis_v5 as V
from test_analysis_v5 import FakeRoot, inst

def category(k0):
    k0 = k0 or {}
    if k0.get('counted') and k0.get('refuted') and k0.get('stopped_by_own_check'): return 'refuted_stopped_by_own_check'
    if k0.get('counted') and k0.get('refuted'): return 'refuted'
    if k0.get('counted'): return 'held'
    for k in ('premise_violated', 'not_eligible_v5', 'premise_flagged_D4', 'not_sealed'):
        if k0.get(k): return k
    return 'not_counted'

def names(lst): return sorted(x['instance'] if isinstance(x, dict) else x for x in lst)

def make_row(t, c):
    inst(t, c['name'], c['sealed_eligible'], c['outside'])
    c0 = (dict(verdict=c['c0']) if c['c0'] in ('agrees', 'refuted') else
          dict(stopped_by_own_check=True, why='failed: own check') if c['c0'] == 'stopped' else dict(verdict='run failed'))
    completed = c['c0'] in ('agrees', 'refuted', 'stopped')
    k0 = (dict(counted=True, refuted=c['c0'] in ('refuted', 'stopped'), **({'stopped_by_own_check': True} if c['c0'] == 'stopped' else {}))
          if completed else dict(counted=False))
    seal = dict(regenerated_identical=True)
    if c['defect'] != 'none':
        if k0.get('counted') and k0.get('refuted'): k0 = dict(k0, seal_defect=True)
        elif k0.get('counted'): k0 = dict(counted=False, not_sealed=True)
    if c['defect'] == 'journal':
        seal = dict(regenerated_identical=True, regeneration_state='identical', log_ok=False, log=dict(why='test: no push time'))
    elif c['defect'] == 'regen_failed':
        seal = dict(regenerated_identical=False, regeneration_state='failed', regeneration_why='test: regeneration failed')
    elif c['defect'] == 'regen_differs':
        seal = dict(regenerated_identical=False, regeneration_state='different', regeneration_why='test: regenerates differently')
        regen = json.loads((Path(t) / c['name'] / 'seal' / (c['name'] + '.json')).read_text())
        regen['v5']['eligibility'] = dict(eligible=c['regen_eligible'], why=[] if c['regen_eligible'] else ['regenerated: not eligible'])
        regen['v5']['designated_noisy'] = c['regen_eligible']
        if c['regen_eligible'] and not regen['v5'].get('announced'): regen['v5']['announced'] = {'c1_0': {'1/0/0': 'sF'}}
        V._REGEN_V5[(str(Path(t)), c['name'])] = regen
    return dict(machine='K01', instance=c['name'], group='XOR3', seed=int(c['name'].split('_')[1]), K0=k0,
                K3=dict(counted=False), comparisons=dict(C0=c0), seal=seal)

def expected(c):
    base = {'agrees': 'held', 'refuted': 'refuted', 'stopped': 'refuted_stopped_by_own_check', 'failed': 'not_counted'}[c['c0']]
    sealed = 'ineligible' if not c['sealed_eligible'] else 'premise_violated' if c['outside'] else 'eligible'
    if c['defect'] in ('regen_failed', 'regen_differs'):
        return 'not established', ('not_sealed' if c['c0'] == 'agrees' else base)
    if sealed == 'ineligible': return sealed, 'not_eligible_v5'
    if sealed == 'premise_violated': return sealed, 'premise_violated'
    if c['defect'] == 'journal' and c['c0'] == 'agrees': return sealed, 'not_sealed'
    return sealed, base

def run(cases):
    with tempfile.TemporaryDirectory() as t:
        V._REGEN_V5.clear()
        rows = [make_row(t, c) for c in cases]
        failed = [dict(machine='K01', instance=c['name'], level='K0', first_failing=dict(step='N0', status='failed')) for c in cases if c['c0'] == 'failed']
        res = dict(instances=rows, groups={'XOR3': {'K0': {}, 'K3': {}}}, run_failed=failed,
                   thresholds=dict(K3=dict(NOT1=5, ANDOR3=5, XOR3=5)))
        buf = io.StringIO()
        try:
            with contextlib.redirect_stderr(buf), contextlib.redirect_stdout(buf):
                res = V.layer_v5(res, {'K01': dict(R=FakeRoot(t))})
                top = list(res.get('machines_attention') or [])
                res = V.layer_counts_v5(res, None)
        except SystemExit as e:
            return None, [], 'REFUSED: ' + (str(e) or buf.getvalue())[:400]
        finally:
            V._REGEN_V5.clear()
        return res, top, None

def check(cases, res, top, refusal, label):
    out, lines = [], []
    if refusal:
        return [(label, refusal)], [label + ' -> ' + refusal]
    cnt, grp = res['counts']['XOR3']['K0'], res['groups']['XOR3']['K0']
    excl = {x['id']: x['cause'] for x in res['verdict_v5']['excluded']}
    for r, c in zip(res['instances'], cases):
        n, v5, cat = r['instance'], r.get('v5') or {}, category(r['K0'])
        est, ecat = expected(c)
        filed = [k for k in V.ROWS_V5 if n in names(cnt[k]['list'])]
        mine = [m for m in top if n in m]
        lines.append(f"{label} {n}: v5.status={v5.get('status')!r} eligible={v5.get('eligible')} in_range={v5.get('N0_arrivals_in_range')} "
                     f"designated={v5.get('designated_noisy')} | K0={r['K0']} | counts row={filed} | group refuted={n in grp['refuted_instances']} "
                     f"not_sealed={n in grp['not_sealed']} | verdict_v5 excluded={excl.get(n)} | top lines={len(mine)}"
                     + (f" [{mine[0][:90]}]" if mine else ''))
        if v5.get('status') != est: out.append((label, n, f"v5 status {v5.get('status')!r}, the rule gives {est!r}"))
        if cat != ecat: out.append((label, n, f"K0 {r['K0']} is {cat}, the rule gives {ecat}"))
        want_row = {'not_counted': ['not_completed']}.get(cat, [cat])
        if filed != want_row and not (cat == 'not_counted' and filed in (['not_completed'], ['no_prediction'])):
            out.append((label, n, f"K0 is {cat} but counts files it under {filed}"))
        if (cat in ('refuted', 'refuted_stopped_by_own_check')) != (n in grp['refuted_instances']): out.append((label, n, 'group refuted list differs from K0'))
        if (cat == 'not_sealed') != (n in grp['not_sealed']): out.append((label, n, 'group not_sealed list differs from K0'))
        if c['defect'] != 'none' and not mine: out.append((label, n, 'a seal defect with NO line at the top'))
        if c['defect'] == 'none' and any('SEAL' in m for m in mine): out.append((label, n, 'a seal-defect line at the top without a defect'))
        if est == 'not established' and (v5.get('eligible') is not None or v5.get('designated_noisy') is not None):
            out.append((label, n, 'not established, yet an eligibility or a designation is published as used'))
    want_cause = {'not_eligible_v5': 'not_eligible', 'premise_violated': 'premise_violated',
                  'not_completed': 'N0_not_finished', 'no_prediction': 'N0_not_finished'}
    for r in res['instances']:
        n, k0 = r['instance'], r['K0'] or {}
        if k0.get('counted') or k0.get('not_sealed'):
            if n in excl: out.append((label, n, f"counted or not_sealed, yet verdict_v5 excludes it ({excl[n]})"))
            continue
        filed = [k for k in V.ROWS_V5 if n in names(cnt[k]['list'])]
        want = sorted({want_cause.get(k, k) for k in filed})
        if [excl.get(n)] != want:
            out.append((label, n, f"verdict_v5 excludes it as {excl.get(n)!r}, its counts row {filed} gives {want}"))
    counted = [r for r in res['instances'] if (r['K0'] or {}).get('counted')]
    if grp['counted'] != len(counted) or cnt['counted'] != len(counted): out.append((label, 'group', f"counted: groups {grp['counted']}, counts {cnt['counted']}, rows {len(counted)}"))
    vt = res['verdict_v5']['per_tag'].get('XOR3') or dict(counted=0, refuted=0)
    if vt.get('counted', 0) != len(counted) or bool(vt.get('refuted')) != bool(grp['refuted_instances']):
        out.append((label, 'group', f"verdict_v5 {vt} against groups counted {grp['counted']} refuted {grp['refuted_instances']}"))
    if bool(grp['refuted_instances']) != ('refuted' in grp['verdict']): out.append((label, 'group', f"verdict {grp['verdict']!r} against refuted list {grp['refuted_instances']}"))
    if len(cases) == 1:
        c = cases[0]; est, ecat = expected(c)
        des = res['noise_v5']['N1']['designated']
        cov = res['measures_v5']['headline']['coverage']
        want_des = 0 if est in ('not established', 'ineligible') else 1
        lines[-1] += f" | noise N1 designated={des} | measures coverage {cov['num']}/{cov['den']}"
        if des != want_des: out.append((label, c['name'], f"noise: designated {des}, the rule gives {want_des} (v5 status {est})"))
        if est in ('not established', 'ineligible') and cov['num'] != 0: out.append((label, c['name'], f"measures: {cov['num']} predictions counted for a status {est}"))
        if est in ('eligible', 'premise_violated') and cov['num'] == 0: out.append((label, c['name'], f"measures: no prediction counted for a status {est}"))
    return out, lines

def main():
    findings, alll, n = [], [], 0
    for se, outside, c0, defect in itertools.product((True, False), (False, True), ('agrees', 'refuted', 'stopped', 'failed'),
                                                     ('none', 'journal', 'regen_failed', 'regen_differs')):
        for reg in ((True, False) if defect == 'regen_differs' else (None,)):
            n += 1
            c = dict(name='XOR3_1', sealed_eligible=se, outside=outside, c0=c0, defect=defect, regen_eligible=reg)
            label = f"[{n:02d}] sealed_eligible={se} outside={outside} c0={c0} defect={defect}" + (f" regen_eligible={reg}" if reg is not None else '')
            res, top, refusal = run([c]); o, l = check([c], res, top, refusal, label)
            findings += o; alll += l
    multi = [dict(name='XOR3_1', sealed_eligible=True, outside=False, c0='agrees', defect='none', regen_eligible=None),
             dict(name='XOR3_2', sealed_eligible=False, outside=False, c0='refuted', defect='journal', regen_eligible=None),
             dict(name='XOR3_3', sealed_eligible=True, outside=True, c0='refuted', defect='journal', regen_eligible=None),
             dict(name='XOR3_4', sealed_eligible=False, outside=False, c0='agrees', defect='journal', regen_eligible=None),
             dict(name='XOR3_5', sealed_eligible=True, outside=False, c0='refuted', defect='regen_differs', regen_eligible=False),
             dict(name='XOR3_6', sealed_eligible=True, outside=False, c0='stopped', defect='regen_failed', regen_eligible=None),
             dict(name='XOR3_7', sealed_eligible=True, outside=False, c0='failed', defect='journal', regen_eligible=None)]
    res, top, refusal = run(multi); o, l = check(multi, res, top, refusal, '[group of 7]')
    findings += o; alll += l
    if VERBOSE:
        for x in alll: print(x)
        for m in top: print('   top:', m[:200])
    print(f"{n} single-instance cases and one group of 7 run; departures from the rule: {len(findings)}")
    for f in findings: print('  ', ' | '.join(str(x) for x in f)[:400])
    return 1 if findings else 0

def test_seal_defect_grid():
    assert main() == 0


if __name__ == '__main__':
    sys.exit(main())
