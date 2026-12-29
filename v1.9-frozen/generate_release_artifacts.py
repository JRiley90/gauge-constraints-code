import json,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--manifest',default=str(ROOT/'CLAIM_MANIFEST.json'));ap.add_argument('--table-json',default=str(ROOT/'data/table1.json'));ap.add_argument('--table-tex',default=str(ROOT/'manuscript/generated/table1.tex'));a=ap.parse_args()
 m=json.loads(Path(a.manifest).read_text()); by={c['claim_id']:c for c in m['claims']}; rows=[]
 for cid in ['CLM-007','CLM-008','CLM-009','CLM-012','CLM-013']:
  c=by[cid];g=c['g'];tau=c['computed_value']
  row={'claim_id':cid,'g':g,'tau_c':tau,'canonical':c['canonical_for_manuscript']}
  if c['canonical_for_manuscript']:
   row.update({'historical_tau_c':c['reference_value'],'absolute_difference':c['absolute_difference']})
  else:
   row.update({'reference_value':c['reference_value'],'reference_status':c['reference_status'],'status':c['status']})
  # slopes use analytic tau and a1 values from manifest
  row['normalized_slope']=c['normalized_slope'];row['window_estimate']=c['window_estimate']
  rows.append(row)
 data={'table_id':'Table 1','title':'Finite-g level-crossing ladder and difference quotients','rows':rows}
 for path,obj in [(Path(a.table_json),data)]: path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(obj,indent=2,sort_keys=True)+'\n')
 lines=[r'% Auto-generated from CLAIM_MANIFEST.json. DO NOT EDIT.',r'\begin{table}[h]',r'\centering',r'\small',r'\begin{tabular}{rccccc}',r'\toprule',r'$g$ & Canonical $\tau_c(g)$ & Historical/Reference & $|\Delta|$ & $s(g)$ & $\widehat{a}_{2,\mathrm{window}}$ \\',r'\midrule']
 for r in rows:
  g=f"{r['g']:.4f}"+('\\textsuperscript{*}' if not r['canonical'] else '')
  hist=f"{r['historical_tau_c']:.16f}" if r['canonical'] else 'Diagnostic'
  delta=f"{r['absolute_difference']:.4e}" if r['canonical'] else '---'
  lines.append(f"{g} & {r['tau_c']:.16f} & {hist} & {delta} & {r['normalized_slope']:.4f} & {r['window_estimate']:.2f} \\\\")
 lines += [r'\bottomrule',r'\end{tabular}',r'\caption{'+data['title']+r'}',r'\label{tab:finiteg}',r'\end{table}']
 p=Path(a.table_tex);p.parent.mkdir(parents=True,exist_ok=True);p.write_text('\n'.join(lines)+'\n')
 print('[SUCCESS] Generated table artifacts.')
if __name__=='__main__': main()
