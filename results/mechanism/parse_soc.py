"""ORCA 6.0 multireference SOC output parser; preserves printed precision and missingness."""
import re,json,math,hashlib
from pathlib import Path
NUM=r'[-+]?\d+(?:\.\d*)?(?:[Ee][-+]?\d+)?'
LABELS={
 'QDPT WITH CASSCF DIAGONAL ENERGIES':'CASSCF_reference_SOC',
 'QDPT WITH NEVPT2 DIAGONAL ENERGIES':'CASSCF_reference_SOC_with_SC_diagonal_energies',
 'QDPT WITH QD-NEVPT2 ENERGIES AND CI-VECTORS':'QD_corrected_reference_SOC'}
def parse(text):
    sections=[];current=None;reading=False;matrix=None;part=None;cols=None
    for i,line in enumerate(text.splitlines(),1):
        if line.strip() in LABELS:
            current={'label':LABELS[line.strip()],'header_line':i,'components':[],'full_matrix_cells':[],
                'operator_density_source':'requires identification from property-density sequence; not inferred from label',
                'SOC_approximation':'reference-space matrix element; not full first-order correlated wavefunction'}
            sections.append(current);reading=False;matrix=False;part=None
        if current is None:continue
        if line.strip()=='NONZERO SOC MATRIX ELEMENTS (cm**-1)':reading=True;continue
        if reading and 'SOC MATRIX (A.U.)' in line:reading=False;matrix=True;continue
        if reading:
            tokens=line.split()
            if len(tokens)==10 and all(re.fullmatch(NUM,t) for t in tokens):
                b,r,s,ms,b2,r2,s2,ms2,real,imag=map(float,tokens)
                current['components'].append(dict(bra_block=int(b),bra_root=int(r),bra_S=s,bra_Ms=ms,
                    ket_block=int(b2),ket_root=int(r2),ket_S=s2,ket_Ms=ms2,real=real,imag=imag,
                    unit='cm^-1',line=i,real_half_unit=0.5*10**(-len(tokens[-2].split('.')[-1])),
                    imag_half_unit=0.5*10**(-len(tokens[-1].split('.')[-1]))))
        if matrix:
            if line.strip()=='Real part:':part='real';continue
            if line.strip() in ['Image part:','Imaginary part:']:part='imag';continue
            if 'Lowest eigenvalue' in line:matrix=False;continue
            ts=line.split()
            if ts and all(re.fullmatch(r'\d+',x) for x in ts):cols=list(map(int,ts));continue
            m=re.match(r'^\s*(\d+)\s+(.*)',line)
            if m and part and cols:
                # Fixed-width output can join a positive entry and a negative diagonal.
                values=re.findall(r'[-+]?\d+\.\d+(?:[Ee][-+]?\d+)?',m[2])
                if len(values)!=len(cols):raise ValueError('Matrix width mismatch at line '+str(i))
                for c,v in zip(cols,values):
                    current['full_matrix_cells'].append(dict(row=int(m[1]),column=c,part=part,value_Eh=float(v),line=i,
                        rounding_half_unit_Eh=0.5*10**(-len(v.split('.')[-1]))))
    for s in sections:
        groups={}
        for e in s['components']:
            if e['bra_S']==0 and e['ket_S']==1:
                groups.setdefault((e['bra_root'],e['ket_root']),[]).append(e)
        s['singlet_triplet_norms']=[]
        for (sr,tr),es in sorted(groups.items()):
            complete=sorted(e['ket_Ms'] for e in es)==[-1,0,1]
            value=math.sqrt(sum(e['real']**2+e['imag']**2 for e in es)) if complete else None
            lower=math.sqrt(sum(max(0,abs(e[f])-e[f+'_half_unit'])**2 for e in es for f in ['real','imag'])) if complete else None
            upper=math.sqrt(sum((abs(e[f])+e[f+'_half_unit'])**2 for e in es for f in ['real','imag'])) if complete else None
            s['singlet_triplet_norms'].append(dict(singlet_raw_root=sr,triplet_raw_root=tr,
                all_three_spin_projections_printed=complete,norm_cm_1=value,rounding_lower_cm_1=lower,rounding_upper_cm_1=upper,
                norm_definition='sqrt(sum_Ms |<S,0|HSOC|T,Ms>|^2); no sqrt(3) rescaling',
                cross_geometry_phase='unassigned',not_a_cartesian_component_table=True))
        # Inspect actual complete printed matrices, never infer missing cells as zero.
        cells={(c['row'],c['column'],c['part']):c['value_Eh'] for c in s['full_matrix_cells']}
        n=1+max((c['row'] for c in s['full_matrix_cells']),default=-1)
        complete=len(cells)==2*n*n and n>0
        err=None
        if complete:
            err=max(abs(complex(cells[(i,j,'real')],cells[(i,j,'imag')])-complex(cells[(j,i,'real')],-cells[(j,i,'imag')])) for i in range(n) for j in range(n))
        s['matrix_validation']={'dimension':n,'complete_printed_matrix':complete,'printed_Hermiticity_max_error_Eh':err,
            'precision_warning':'Full HBO+SOC matrix has only six decimal places in Eh; use cm^-1 component table where available. Missing nonzero-table entries are not assumed exact zero.',
            'rigid_rotation_invariance':'requires paired computation; not yet established'}
    return sections
if __name__=='__main__':
    L=Path(__file__).parent
    p=L/'sources/hnu/NPh2_benchmark/04_sa_casscf_12_12_soc_qdnevpt2.out'
    result=parse(p.read_text())
    assert len(result)==3
    assert all(s['matrix_validation']['complete_printed_matrix'] for s in result)
    assert all(s['matrix_validation']['dimension']==12 for s in result)
    (L/'NPh2_benchmark_soc_parsed.json').write_text(json.dumps({'source':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'sections':result},indent=2))
    for s in result:
        st=next(e for e in s['singlet_triplet_norms'] if e['singlet_raw_root']==1 and e['triplet_raw_root']==0)
        print(s['label'],s['matrix_validation'],st)
