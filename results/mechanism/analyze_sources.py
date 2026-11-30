"""Local re-extraction of immutable source snapshots, with source line evidence."""
import csv,json,re,hashlib,math
from pathlib import Path
from collections import defaultdict
import numpy as np
L=Path(__file__).parent
EV=27.211386245988 # CODATA 2018; matches existing dataset convention.
NUM=r'([-+]?\d+(?:\.\d*)?(?:[Ee][-+]?\d+)?)'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def csvout(name,rows):
    if not rows:return
    fields=list(dict.fromkeys(k for r in rows for k in r))
    with (L/name).open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fields);w.writeheader();w.writerows(rows)
def xyz(p):
    lines=p.read_text().splitlines();n=int(lines[0]);a=[s.split() for s in lines[2:2+n]]
    assert len(a)==n
    return [v[0] for v in a],np.array([[float(x) for x in v[1:4]] for v in a])
def parse_energy(text):
    section=None;mult=root=None;vals={};table={};grad=[]
    for n,line in enumerate(text.splitlines(),1):
        m=re.search(r'^\s*\d+\s+'+NUM+r'\s+'+NUM+r'.*\((?:TRAH|NR)\s+MAcro\)',line)
        if m:grad.append(dict(line=n,SA_energy_Eh=float(m[1]),gradient_norm=float(m[2])))
        if line.strip()=='NEVPT2 Results':section='sc';mult=root=None;continue
        if line.strip()=='QD-NEVPT2 Results':section='qd';mult=root=None;continue
        if line.strip()=='QD-NEVPT2 TOTAL ENERGIES':section='table';continue
        if line.strip()=='QD-NEVPT2 TRANSITION ENERGIES':section=None
        if section=='sc':
            m=re.fullmatch(r'\s*MULT\s+(\d+),\s*ROOT\s*(\d+)\s*',line)
            if m:mult,root=map(int,m.groups())
            for method,pattern in [('CASSCF',r'Reference\s+Energy\s*:\s*E0\s*=\s*'+NUM),('SC_NEVPT2',r'Total\s+Energy\s*\(E0\+dE\)\s*:\s*E\s*=\s*'+NUM)]:
                m=re.search(pattern,line)
                if m and mult is not None:
                    k=(method,mult,root)
                    if k in vals:raise ValueError('Duplicate energy block '+str(k))
                    vals[k]=(float(m[1]),n,line.strip())
        elif section=='qd':
            m=re.fullmatch(r'\s*MULT\s+(\d+)\s*',line)
            if m:mult=int(m[1]);root=None
            m=re.search(r'ROOT\s*=\s*(\d+)',line)
            if m:root=int(m[1])
            m=re.search(r'Total\s+Energy\s*\(E0\+dE\)\s*:\s*E\s*=\s*'+NUM,line)
            if m and root is not None:
                k=('QD_NEVPT2',mult,root)
                if k in vals:raise ValueError('Duplicate QD root')
                vals[k]=(float(m[1]),n,line.strip())
        elif section=='table':
            m=re.match(r'^\s*\d+:\s+(\d+)\s+(\d+)\s+'+NUM+r'\s+EDIAG',line)
            if m:table[(int(m[2]),int(m[1]))]=float(m[3])
    return vals,table,grad
def main():
    inv=json.loads((L/'login01_source_inventory.json').read_text())
    index={e['relative']:e for e in inv}
    states=[];gaps=[];validation=[];geoms={};protocols={}
    for out in sorted((L/'sources/login01/scan').glob('*/*/*.out')):
        point=out.parent.parent.name;space=out.parent.name;text=out.read_text(errors='replace')
        relative=out.relative_to(L/'sources/login01').as_posix();source=index[relative]
        assert sha(out)==source['sha256']
        geom=out.parent/'geometry.xyz';symbols,coords=xyz(geom);geomhash=sha(geom)
        coordhash=hashlib.sha256(json.dumps([symbols,coords.tolist()],separators=(',',':')).encode()).hexdigest()
        inp=out.with_suffix('.inp');it=inp.read_text();protocolid=hashlib.sha256(it.encode()).hexdigest()
        protocols[protocolid]={'input_text':it,'input_source':index[relative[:-4]+'.inp']['source'],
            'program_version':re.search(r'Program Version\s+(\S+)',text)[1],
            'raw_protocol_definition':'Exact archived input; implicit settings quoted from output in validation records',
            'spin_block_weights':{'singlet':0.5,'triplet':0.5},'root_weights':{'singlet':'1/14','triplet':'1/12'},
            'QD_canonicalization':'canonical for each state' if 'canonical for each state' in text else 'unresolved'}
        geoms.setdefault(geomhash,dict(geometry_id='xyz_'+geomhash[:16],point=point,n_atoms=len(symbols),
            elements_in_order=' '.join(symbols),charge=0,coordinate_unit='Angstrom',xyz_sha256=geomhash,
            coordinate_hash=coordhash,source=index[relative.rsplit('/',1)[0]+'/geometry.xyz']['source'],
            local_xyz=str(geom),geometry_method='Pending source mapping; no assumption from filename'))
        vals,table,grad=parse_energy(text)
        common=dict(point=point,space=space,geometry_id=geoms[geomhash]['geometry_id'],protocol_id=protocolid,
            calc_id='archived_'+point+'_'+space,source_out=source['source'],output_sha256=source['sha256'])
        root_counts={}
        for method in ['CASSCF','SC_NEVPT2','QD_NEVPT2']:
            sectors={m:sorted([(v,k) for k,v in vals.items() if k[0]==method and k[1]==m]) for m in [1,3]}
            root_counts[method]={m:len(v) for m,v in sectors.items()}
            for m,items in sectors.items():
                for rank,(v,k) in enumerate(items):
                    states.append(dict(**common,method=method,multiplicity=m,raw_root=k[2],energy_rank_zero_based=rank,
                        branch_id=None,branch_status='cross_geometry_MR_tracking_not_established',energy_Eh=v[0],source_line=v[1],raw_line=v[2]))
            if len(sectors[1])>=2 and sectors[3]:
                s,sk=sectors[1][1];t,tk=sectors[3][0]
                gaps.append(dict(**common,method=method,gap_eV=(s[0]-t[0])*EV,singlet_root=sk[2],triplet_root=tk[2],
                    singlet_energy_Eh=s[0],triplet_energy_Eh=t[0],singlet_line=s[1],triplet_line=t[1],
                    assignment='local second-lowest singlet minus lowest triplet; no cross-geometry identity claim'))
        complete=all(v=={1:7,3:6} for v in root_counts.values())
        rounding=max((abs(v[0]-table[(k[1],k[2])]) for k,v in vals.items() if k[0]=='QD_NEVPT2' and (k[1],k[2]) in table),default=None)
        validation.append(dict(**common,normal_termination='ORCA TERMINATED NORMALLY' in text,
            casscf_converged='CASSCF CONVERGED' in text,expected_spin_roots={'1':7,'3':6},extracted_root_counts=root_counts,
            energy_blocks_complete=complete,last_macro=grad[-1] if grad else None,
            canonical_each_state='canonical for each state' in text,qd_table_max_rounding_Eh=rounding,
            MR_SOC_complete=False,MR_state_continuity_verified=False,
            final_per_root_CI_residuals='not separately extracted; final CASSCF convergence is not relabelled as per-root evidence'))
    csvout('geometry_registry.csv',list(geoms.values()));csvout('states.csv',states);csvout('gaps.csv',gaps)
    (L/'protocol_registry.json').write_text(json.dumps(protocols,indent=2))
    (L/'validation.jsonl').write_text(''.join(json.dumps(v)+'\n' for v in validation))
    # Verify parser rejects a truncated real output as incomplete.
    tests=[]
    for p in [L/'sources/login01/scan/NH23_eq/CAS12/cas12.out',L/'sources/login01/scan/NPh2_theta000/CAS12/cas12.out']:
        txt=p.read_text();v,_,_=parse_energy(txt);assert len(v)==39
        trunc=txt[:txt.index('NEVPT2 Results')];v0,_,_=parse_energy(trunc);assert not v0
        tests.append(dict(source=str(p),full_energy_count=len(v),truncated_energy_count=len(v0)))
    (L/'parser_checks.json').write_text(json.dumps(tests,indent=2))
    # Recover mode coordinates from original full-precision JSON and Hessian frame.
    H=L/'sources/hnu';freq=H/'jobs/Hz_NH23__S1freq/calc.hess';hl=freq.read_text().splitlines()
    start=hl.index('$atoms')+1;n=int(hl[start]);atoms=[x.split() for x in hl[start+1:start+1+n]]
    masses=np.array([float(a[1]) for a in atoms]);s0,r0=xyz(H/'modes/Hessian_frame_Q0.xyz')
    hxyz=np.array([[float(x) for x in a[2:5]] for a in atoms])*0.529177210903
    mode_rows=[]
    for meta in sorted((H/'modes').glob('*.json')):
        d=json.loads(meta.read_text());assert sha(freq)==d['hessian_sha256']
        s,r=xyz(meta.with_suffix('.xyz'));assert s==s0
        cart=np.array(d['Cartesian_displacement_per_Q']);vec=np.array(d['mass_weighted_eigenvector'])
        q=d['Q_sqrt_amu_A'];prediction=r0+q*cart
        origin=np.average(r0,axis=0,weights=masses);angular=np.sum(np.cross(r0-origin,cart)*masses[:,None],axis=0)
        row=dict(label=meta.stem,mode_index_zero_based=d['independent_projected_mode_index'],
            Q_sqrt_amu_A=q,frequency_cm_1=d['frequency_cm_1'],max_atom_displacement_A=d['max_atom_displacement_A'],
            eigenvector_norm_squared=float(vec@vec),mass_normalization=float(np.sum(masses[:,None]*cart**2)),
            max_reconstruction_error_A=float(np.max(abs(prediction-r))),
            translation_massweighted_norm=float(np.linalg.norm(np.sum(masses[:,None]*cart,axis=0))),
            rotation_massweighted_norm=float(np.linalg.norm(angular)),
            hessian_frame_error_A=float(np.max(abs(hxyz-r0))),hessian_sha256=sha(freq),
            reference='PBE0-D3BJ/def2-SVP TDA S1 NumFreq, 5 singlet roots; not an MR Hessian',
            baseline_C3_RMSD_A=d['baseline_C3_RMSD_A'],exact_point_group='not established')
        assert row['max_reconstruction_error_A']<2e-9
        assert abs(row['mass_normalization']-1)<1e-10
        mode_rows.append(row)
    csvout('mode_coordinate_reconstruction.csv',mode_rows)
    nh=[r for r in gaps if r['point'].startswith('NH23')]
    spans={}
    for space in ['CAS10','CAS12']:
        for method in ['CASSCF','SC_NEVPT2','QD_NEVPT2']:
            v=[r['gap_eV'] for r in nh if r['space']==space and r['method']==method]
            spans[space+'_'+method]={'n':len(v),'min_eV':min(v),'max_eV':max(v),'span_meV':1000*(max(v)-min(v))}
    summary={'archived_calculations':len(validation),'unique_XYZ_files':len(geoms),'spin_free_energy_rows':len(states),
        'all_energy_blocks_complete':all(x['energy_blocks_complete'] for x in validation),
        'all_normal_termination':all(x['normal_termination'] for x in validation),
        'all_casscf_converged':all(x['casscf_converged'] for x in validation),
        'mode_reconstruction_max_error_A':max(x['max_reconstruction_error_A'] for x in mode_rows),
        'NH23_energy_rank_gap_spans':spans,'MR_SOC_and_continuity':'not yet validated'}
    (L/'source_summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
