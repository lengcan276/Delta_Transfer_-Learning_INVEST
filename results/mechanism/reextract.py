"""Re-extract retained ORCA text only; no electronic-structure calculations."""
from pathlib import Path
import sys,re,json,csv,hashlib
import numpy as np
O=Path(__file__).resolve().parent/'reproduced'
O.mkdir(exist_ok=True)
R=Path(__file__).resolve().parent
S=R
import zipfile
with zipfile.ZipFile(R/'raw_text_inputs.zip') as z: z.extractall(R/'raw')
sys.path.insert(0,str(S))
from analyze_sources import parse_energy,EV
from parse_soc import parse as parse_soc

def dump(name,obj): (O/name).write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding='utf-8')
def table(name,rows):
 if not rows:return
 fields=list(dict.fromkeys(k for r in rows for k in r))
 with (O/name).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()

energies=[];configs=[];occupations=[];classes=[];mixing=[];matrices=[];soc_contrib=[];sources=[];selected=[]
specs=[]
for point in ['NH23_eq','NH23_m06_m025','NH23_m06_m050','NH23_m06_p025','NH23_m06_p050','NH23_m07_m025','NH23_m07_m050','NH23_m07_p025','NH23_m07_p050']:
 specs.append((point,'CAS12_SOC_7S6T',S/'raw/nh23_soc'/(point+'.out')))
for point in ['NH2_theta060_diagnostic','NH2_theta090_diagnostic']:
 for space in ['CAS10','CAS12']:specs.append((point,space+'_7S6T',S/'raw/scan'/point/space/(space.lower()+'.out')))
specs += [('NPh2_TDA_S1','CAS12_3S3T',S/'raw/benchmarks/NPh2_TDA_S1.out'),('NPh2_Gaussian_S1','CAS12_3S3T',S/'raw/benchmarks/NPh2_Gaussian_S1.out')]

def configs_and_occ(lines,point,protocol):
 method=mult=root=None;orb=False;orbseen=False
 for n,line in enumerate(lines,1):
  m=re.search(r'CAS-SCF STATES FOR BLOCK\s+\d+\s+MULT=\s*(\d+)',line)
  if m:method='CASSCF';mult=int(m[1]);root=None
  if line.strip()=='NEVPT2 Results':method='SC_NEVPT2';mult=root=None
  if line.strip()=='QD-NEVPT2 Results':method='QD_NEVPT2';mult=root=None
  m=re.fullmatch(r'\s*MULT\s+(\d+)(?:,\s*ROOT\s*(\d+))?\s*',line)
  if m:mult=int(m[1]);root=int(m[2]) if m[2] else None
  if method=='CASSCF':m=re.match(r'\s*ROOT\s+(\d+):\s+E=\s+([-\d.]+)',line)
  elif method=='QD_NEVPT2':m=re.search(r'ROOT\s*=\s*(\d+)',line)
  else:m=None
  if m:root=int(m[1])
  m=re.match(r'\s*([\d.]+)\s+\[\s*(\d+)\]:\s+([012]+)\s*$',line)
  if m and mult is not None and root is not None:
   configs.append(dict(point=point,protocol=protocol,method=method,multiplicity=mult,root=root,printed_configuration_weight=float(m[1]),configuration_id=int(m[2]),active_orbital_occupation_string=m[3],line=n))
  m=re.search(r'Class\s+(\S+)\s*:\s*dE\s*=\s*([-\d.]+)',line)
  if m and method=='SC_NEVPT2' and root is not None:
   classes.append(dict(point=point,protocol=protocol,multiplicity=mult,root=root,excitation_class=m[1],energy_correction_Eh=float(m[2]),line=n))
  if line.strip()=='CASSCF RESULTS':orb=True
  if orb and not orbseen:
   m=re.match(r'\s*(\d+)\s+([\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*$',line)
   if m:
    if 0.00001<float(m[2])<1.99999:occupations.append(dict(point=point,protocol=protocol,orbital_index_zero_based=int(m[1]),state_averaged_occupation=float(m[2]),orbital_energy_Eh=float(m[3]),line=n,scope='Final state-averaged CASSCF orbital occupations; not state-specific natural occupations'))
   elif 'CAS-SCF STATES FOR BLOCK' in line:orbseen=True;orb=False

def read_H(lines):
 active=False;mult=None;reading=False;cols=[];H={};loc={}
 for n,line in enumerate(lines,1):
  if line.strip()=='QD-NEVPT2 Results':active=True
  if line.strip()=='QD-NEVPT2 TOTAL ENERGIES':break
  if not active:continue
  m=re.fullmatch(r'\s*MULT\s+(\d+)\s*',line)
  if m:mult=int(m[1]);reading=False
  if 'Total Hamiltonian to be processed' in line:
   H[mult]={};loc[mult]=n;reading=True;continue
  if not reading:continue
  if 'ROOT =' in line:reading=False;continue
  tok=line.split()
  if tok and all(re.fullmatch(r'\d+',t) for t in tok):cols=list(map(int,tok));continue
  m=re.match(r'^\s*(\d+)\s+(.*)',line)
  if m and cols:
   vals=re.findall(r'[-+]?\d+\.\d+',m[2])
   if len(vals)==len(cols):
    for c,v in zip(cols,vals):H[mult][int(m[1]),c]=(float(v),n)
 ans={}
 for mult,d in H.items():
  size=max(max(x) for x in d)+1;M=np.full((size,size),np.nan)
  for (i,j),(v,n) in d.items():M[i,j]=v
  assert np.isfinite(M).all()
  ans[mult]=(M,loc[mult],d)
 return ans

for point,protocol,path in specs:
 path=Path(path)
 assert path.exists(),str(path)
 text=path.read_text(errors='replace');lines=text.splitlines();h=digest(path)
 assert 'ORCA TERMINATED NORMALLY' in text
 vals,_,_=parse_energy(text)
 sources.append(dict(point=point,protocol=protocol,path=str(path),sha256=h,normal_termination=True))
 # Reference block E0 is full-precision and is used consistently for energy differences.
 for method in ['CASSCF','SC_NEVPT2','QD_NEVPT2']:
  sectors={m:sorted((v[0],k[2],v[1]) for k,v in vals.items() if k[:2]==(method,m)) for m in [1,3]}
  s0=sectors[1][0][0]
  for mult,rows in sectors.items():
   for rank,(e,root,n) in enumerate(rows):energies.append(dict(point=point,protocol=protocol,method=method,multiplicity=mult,raw_root_zero_based=root,energy_rank_within_spin=rank,energy_Eh=e,energy_relative_to_same_method_S0_eV=(e-s0)*EV,line=n,source_sha256=h))
  singlet=sectors[1][1];triplet=sectors[3][0]
  selected.append(dict(point=point,protocol=protocol,method=method,S1_raw_root=singlet[1],T1_raw_root=triplet[1],S1_Eh=singlet[0],T1_Eh=triplet[0],gap_eV=(singlet[0]-triplet[0])*EV,S1_line=singlet[2],T1_line=triplet[2]))
 configs_and_occ(lines,point,protocol)
 us={};errors={}
 for mult,(H,start,d) in read_H(lines).items():
  He=(H+H.T)/2;e,u=np.linalg.eigh(He);us[mult]=u
  native=sorted(v[0] for k,v in vals.items() if k[:2]==('QD_NEVPT2',mult))
  err=float(max(abs(e-np.array(native)))*EV*1000);errors[mult]=err
  for (i,j),(value,line) in d.items():matrices.append(dict(point=point,protocol=protocol,multiplicity=mult,row=i,column=j,printed_H_Eh=value,symmetrized_H_Eh=float(He[i,j]),line=line))
  for qr in range(len(e)):
   for rr in range(len(e)):mixing.append(dict(point=point,protocol=protocol,multiplicity=mult,QD_energy_rank=qr,reference_raw_root=rr,reconstructed_coefficient=float(u[rr,qr]),reconstructed_weight=float(u[rr,qr]**2),native_QD_energy_Eh=native[qr],matrix_source_start_line=start,max_native_energy_error_meV=err,scope='Eigenvectors reconstructed from 6-decimal printed H after Van Vleck symmetrization; not exact native coefficients'))
 if 1 in us and 3 in us:
  sections=parse_soc(text)
  if sections:
   ref=next(s for s in sections if s['label']=='CASSCF_reference_SOC')
   components={(row['bra_root'],row['ket_root'],row['ket_Ms']):complex(row['real'],row['imag']) for row in ref['components'] if row['bra_S']==0 and row['ket_S']==1}
   for sr in range(us[1].shape[0]):
    for tr in range(us[3].shape[0]):
     for ms in [-1.,0.,1.]:
      if (sr,tr,ms) not in components:continue
      z=us[1][sr,1]*us[3][tr,0]*components[sr,tr,ms]
      soc_contrib.append(dict(point=point,protocol=protocol,target_QD_S_rank=1,target_QD_T_rank=0,reference_S_root=sr,reference_T_root=tr,triplet_Ms=ms,reconstructed_contribution_real_cm_1=z.real,reconstructed_contribution_imag_cm_1=z.imag,absolute_complex_contribution_cm_1=abs(z),scope='Coherent spin-projection amplitude contribution, phase convention from diagonalization; magnitudes do not add as percentages'))

table('raw_root_energies.csv',energies);table('selected_gap_energies.csv',selected)
table('printed_configuration_weights.csv',configs);table('state_averaged_orbital_occupations.csv',occupations);table('sc_excitation_class_corrections.csv',classes)
table('qd_printed_hamiltonians.csv',matrices);table('qd_reconstructed_mixing_weights.csv',mixing);table('qd_reference_SOC_amplitude_contributions.csv',soc_contrib);dump('source_manifest.json',sources)

# Audited nine-point new SOC extraction: retain exact scale and denominator definitions.
nh=list(csv.DictReader((R/'extracted/nh23.csv').open(encoding='utf-8-sig')))
g=np.array([float(x['QD_gap_eV']) for x in nh]);v=np.array([float(x['QD_corrected_reference_SOC_cm_1']) for x in nh]);eq=next(x for x in nh if x['point']=='NH23_eq')
summary={'NH23_CAS12':{'n':len(nh),'gap_span_meV':float(np.ptp(g)*1000),'SOC_range_cm_1':[float(min(v)),float(max(v))],'gap0_eV':float(eq['QD_gap_eV']),'SOC0_cm_1':float(eq['QD_corrected_reference_SOC_cm_1']),'R_gap_pct':float(np.ptp(g)/abs(float(eq['QD_gap_eV']))*100),'R_SOC_pct':float(np.ptp(v)/float(eq['QD_corrected_reference_SOC_cm_1'])*100),'normalized_range_ratio':float(np.ptp(v)/float(eq['QD_corrected_reference_SOC_cm_1'])/(np.ptp(g)/abs(float(eq['QD_gap_eV']))))},'NH2_endpoints':{},'NH23_original_active_space_comparison':{}}
old=list(csv.DictReader((R/'extracted/correlated_gaps.csv').open(encoding='utf-8-sig')))
for space in ['CAS10','CAS12']:
 a=next(x for x in selected if x['point']=='NH2_theta060_diagnostic' and x['protocol']==space+'_7S6T' and x['method']=='CASSCF')
 b=next(x for x in selected if x['point']=='NH2_theta090_diagnostic' and x['protocol']==space+'_7S6T' and x['method']=='CASSCF')
 c=next(x for x in selected if x['point']=='NH2_theta060_diagnostic' and x['protocol']==space+'_7S6T' and x['method']=='SC_NEVPT2')
 d=next(x for x in selected if x['point']=='NH2_theta090_diagnostic' and x['protocol']==space+'_7S6T' and x['method']=='SC_NEVPT2')
 ref=b['gap_eV']-a['gap_eV'];total=d['gap_eV']-c['gap_eV'];corr=total-ref
 summary['NH2_endpoints'][space]={'CASSCF_change_meV':ref*1000,'SC_gap_change_meV':total*1000,'differential_SC_change_meV':corr*1000,'differential_SC_fraction':corr/total,'SC_S1_correction_60_Eh':c['S1_Eh']-a['S1_Eh'],'SC_T1_correction_60_Eh':c['T1_Eh']-a['T1_Eh'],'SC_S1_correction_90_Eh':d['S1_Eh']-b['S1_Eh'],'SC_T1_correction_90_Eh':d['T1_Eh']-b['T1_Eh'],'gap60_SC_eV':c['gap_eV'],'gap90_SC_eV':d['gap_eV']}
 rows=[x for x in old if x['point'].startswith('NH23') and x['space']==space]
 summary['NH23_original_active_space_comparison'][space]={method:{'span_meV':float(np.ptp([float(x[field]) for x in rows])*1000),'min_eV':min(float(x[field]) for x in rows),'max_eV':max(float(x[field]) for x in rows)} for method,field in [('SC_NEVPT2','sc_nevpt2_gap_eV'),('QD_NEVPT2','qd_nevpt2_gap_eV')]}
summary['mixing_precision']={point:max(x['max_native_energy_error_meV'] for x in mixing if x['point']==point) for point,_,_ in specs}
dump('mechanism_summary.json',summary)
print(json.dumps(summary,indent=2))
