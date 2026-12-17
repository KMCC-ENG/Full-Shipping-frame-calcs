"""Deterministic independent statics check. Run python verification/check_spans.py."""
from pathlib import Path
from random import Random
from math import fsum
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from frame_engine import solve_frame
from frame_models import base_model, component, new_beam, new_pin


def reference(loads, factor, length):
    # Uniform intervals represented by their total positive downward forces.
    loads = [(a,b,w*factor) for a,b,w in loads]
    right = fsum(w*(a+b)/2 for a,b,w in loads)/length
    left = fsum(w for a,b,w in loads)-right
    # All applied forces point down so the bending moment is concave.
    # Bisect on the shear. This includes jumps and avoids FE samples.
    low,high = 0.,length
    for _ in range(70):
        x = (low+high)/2
        shear = left-fsum(w if x>=b else w*(x-a)/(b-a)
                          for a,b,w in loads if x>a)
        if shear>0:
            low = x
        else:
            high = x
    moment = left*x
    for a,b,w in loads:
        if x>=b:
            moment -= w*(x-(a+b)/2)
        elif x>a:
            moment -= w*(x-a)**2/(2*(b-a))
    return left,right,moment


def main():
    random = Random(20261217)
    largest = dict(reaction_lbf=0.,moment_lbf_in=0.,stress_psi=0.)
    for i in range(64):
        m=base_model()
        m['beams']=[dict(new_beam(),section_type='Custom draw',components=[
            component('Custom draw',drawing=[dict(type='rectangle',x=0.,y=0.,w=1.,h=3.)])])]
        m['pins']=[dict(new_pin(1),x=0.),dict(new_pin(2),x=48.)]
        m['analysis'].update(timoshenko=bool(i%2),coupled_bending=bool(i%4>=2))
        m['loading']['factor']=factor=random.choice([.7,1.,1.5])
        data=[]
        for j in range(5):
            a=round(random.uniform(.01,44.),6)
            b=a if j<2 else round(a+(random.uniform(.002,.1) if j==2 else random.uniform(.1,48-a)),6)
            w=random.uniform(10,650)
            data.append((a,b,w))
            m['loads'].append(dict(id=f'F{j}',name=f'Load {j}',kind='Point' if a==b else 'Uniform',
                                   x=a,end=b,beam='B1',value=-w))
        left,right,moment=reference(data,factor,48.)
        s=solve_frame(m,random.choice([8,16,24,32,48,72]))
        r=s.beam_results['B1']
        errors=dict(reaction_lbf=max(abs(q['force']-p) for q,p in zip(s.reactions,(left,right))),
                    moment_lbf_in=abs(r['peak_moment']['M']-moment),
                    stress_psi=abs(r['peak_stress']['stress']-moment/1.5))
        for key,error in errors.items():
            if not error<1.e-6:
                raise AssertionError((i,key,error))
            largest[key]=max(largest[key],error)
    print('64 spans passed, 320 applied forces. Maximum absolute errors')
    for key, value in largest.items():
        print(f'{key} = {value:.6g}')


if __name__=='__main__':
    main()
