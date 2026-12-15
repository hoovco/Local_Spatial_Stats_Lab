"""Interactive local spatial autocorrelation teaching tool"""
import tkinter as tk
from tkinter import ttk
import math
import random

#defining calculation variables and values for geary and moran#
def calculate(x, mode='Rook', standard='Binary'):
    if len(x) != 9 or not all(math.isfinite(v) for v in x):
        raise ValueError('Float/whole integer values only')
    mean = sum(x)/9
    d = [v-mean for v in x]
    m2 = sum(v*v for v in d)/9
    w = [[float(i != j and (abs(i//3-j//3)+abs(i%3-j%3)==1 if mode=='Rook' else max(abs(i//3-j//3),abs(i%3-j%3))==1)) for j in range(9)] for i in range(9)]
    if standard == 'Row-standardized':
        w = [[v/sum(row) for v in row] for row in w]
    lag = [sum(a*b for a,b in zip(row,d)) for row in w]
    if not math.isfinite(m2) or not all(map(math.isfinite,lag)):
        raise ValueError('Values too large')
    moran = [a*b/m2 for a,b in zip(d,lag)] if m2 else [None]*9
    geary = [sum(w[i][j]*(x[i]-x[j])**2 for j in range(9) if w[i][j])/m2 for i in range(9)] if m2 else [None]*9
    types = [('HH' if b>0 else 'HL') if a>0 else ('LH' if b>0 else 'LL') if a<0 else 'Neutral' for a,b in zip(d,lag)]
    types = [t if a and b else 'Neutral' for t,a,b in zip(types,d,lag)]
    return mean,d,m2,w,lag,moran,geary,types

#defining Getis apart from Geary's and Moran's#
def getis_local(x, w, star=False, standard='Binary'):
    results=[]
    for i in range(9):
        # Rebuild binary neighborhood before adding self and standardizing.
        weights=[float(a>0 or (star and j==i)) for j,a in enumerate(w[i])]
        if standard=='Row-standardized':
            weights=[a/sum(weights) for a in weights]
        sample=[v for j,v in enumerate(x) if star or j!=i]
        n=len(sample); total=sum(sample); mean=total/n
        variance=sum((v-mean)**2 for v in sample)/n
        sd=math.sqrt(variance); sw=sum(weights); sw2=sum(a*a for a in weights)
        wx=sum(a*v for a,v in zip(weights,x)); num=wx-mean*sw
        # Full neighborhood or constant sample has zero randomization variance.
        factor=max(0,(n*sw2-sw*sw)/(n-1))
        den=sd*math.sqrt(factor) if sum(a>0 for a in weights)<n else 0.0
        valid=min(x)>=0 and total>0
        results.append(dict(weights=weights,n=n,total=total,mean=mean,sd=sd,variance=variance,sw=sw,sw2=sw2,wx=wx,num=num,den=den,factor=factor,raw=wx/total if valid else None,expected=sw/n,z=num/den if valid and den else None))
    return results


def main():
    root=tk.Tk(); root.title('Local Spatial Stats Lab'); root.geometry('1200x780'); root.minsize(900,600)
    root.columnconfigure(1,weight=1); root.rowconfigure(0,weight=1)
    left=ttk.Frame(root,padding=12); left.grid(row=0,column=0,sticky='ns')
    right=ttk.Frame(root,padding=12); right.grid(row=0,column=1,sticky='nsew')
    ttk.Label(left,text='Editable 3 × 3 grid',font=('TkDefaultFont',14,'bold')).pack()
    values=[tk.StringVar(value=str(v)) for v in [9,9,1,9,1,1,1,1,1]]
    grid=ttk.Frame(left); grid.pack(pady=5)
    entries=[]
    for i,v in enumerate(values):
        f=ttk.Frame(grid); f.grid(row=i//3,column=i%3,padx=2,pady=2)
        ttk.Label(f,text=f'Cell {i+1}').pack()
        e=tk.Entry(f,textvariable=v,width=8,justify='center',font=('TkDefaultFont',14)); e.pack(ipady=6); entries.append(e)
    mode=tk.StringVar(value='Rook'); standard=tk.StringVar(value='Binary'); stat=tk.StringVar(value='Moran'); selected=tk.IntVar(value=4)
    for label,var,options in [('Contiguity',mode,['Rook','Queen']),('Weights',standard,['Binary','Row-standardized']),('Result map',stat,['Moran','Geary','Gi','Gi*'])]:
        ttk.Label(left,text=label).pack(pady=(6,0)); ttk.Combobox(left,textvariable=var,values=options,state='readonly').pack(fill='x')
    ttk.Label(left,text='Select a result cell to inspect').pack(pady=(10,2))
    resultgrid=ttk.Frame(left); resultgrid.pack(); buttons=[]
    for i in range(9):
        b=tk.Button(resultgrid,width=11,height=2,command=lambda i=i:selected.set(i)); b.grid(row=i//3,column=i%3,padx=1,pady=1); buttons.append(b)
    legend=tk.StringVar(); ttk.Label(left,textvariable=legend,wraplength=300,justify='left').pack(pady=4)
    def preset(xs):
        for v,x in zip(values,xs): v.set(str(x))
    presets=ttk.Frame(left); presets.pack(fill='x')
    for k,(name,fn) in enumerate([('Checkerboard',lambda:[1,9,1,9,1,9,1,9,1]),('Cluster',lambda:[9,9,1,9,1,1,1,1,1]),('Outlier',lambda:[1,1,1,1,9,1,1,1,1]),('Gradient',lambda:list(range(1,10))),('Random',lambda:[random.randint(1,9) for _ in range(9)]),('Reset',lambda:[0]*9)]):
        ttk.Button(presets,text=name,command=lambda f=fn:preset(f())).grid(row=k//2,column=k%2,sticky='ew')
    tabs=ttk.Notebook(right); tabs.pack(fill='both',expand=True); views={}
    for name in ['Shared variables','Local Moran','Local Geary','Getis Gi','Getis Gi*','All cells','Weights matrix','Theory']:
        f=ttk.Frame(tabs); tabs.add(f,text=name); f.rowconfigure(0,weight=1); f.columnconfigure(0,weight=1)
        t=tk.Text(f,wrap='none',font=('Courier New',11),padx=12,pady=12); t.grid(row=0,column=0,sticky='nsew')
        sy=ttk.Scrollbar(f,command=t.yview); sy.grid(row=0,column=1,sticky='ns'); sx=ttk.Scrollbar(f,orient='horizontal',command=t.xview); sx.grid(row=1,column=0,sticky='ew'); t.configure(yscrollcommand=sy.set,xscrollcommand=sx.set,state='disabled'); views[name]=t
    def show(name,content):
        t=views[name]; t.configure(state='normal'); t.delete('1.0','end'); t.insert('1.0',content); t.configure(state='disabled')
    def update(*_):
        try:
            x=[float(v.get()) for v in values]; mean,d,m2,w,lag,I,C,types=calculate(x,mode.get(),standard.get())
        except (ValueError,OverflowError):
            for name in views: show(name,'Enter nine finite numeric values of reasonable magnitude.')
            for b in buttons: b.configure(text='—',bg='#dddddd',fg='black')
            legend.set('Invalid input'); return
        i=selected.get(); f=lambda v:f'{v:.6f}' if v is not None else 'Undefined'
        for e,v in zip(entries,x):
            a=(v-min(x))/(max(x)-min(x)) if max(x)!=min(x) else 0
            e.configure(bg='#%02x%02x%02x'%(int(235-110*a),int(245-70*a),int(255-20*a)))
        gi=getis_local(x,w,False,standard.get()); gs=getis_local(x,w,True,standard.get())
        colors={'HH':'#a51d35','LL':'#2459a6','HL':'#f0a3ab','LH':'#a8c8ee','Neutral':'#dddddd'}
        for k,b in enumerate(buttons):
            if stat.get() in ('Gi','Gi*'):
                score=(gi if stat.get()=='Gi' else gs)[k]['z']
                a=min(1,abs(score)/3) if score is not None else 0
                color=('#%02x%02x%02x'%(int(240-45*a),int(240-185*a),int(240-180*a)) if score is not None and score>0 else '#%02x%02x%02x'%(int(240-190*a),int(240-125*a),int(240-35*a)))
                label=f'{score:.3f}' if score is not None else 'Undefined'
            elif not m2: color='#dddddd'; label='Undefined'
            elif stat.get()=='Moran': color=colors[types[k]]; label=f'{I[k]:.3f} {types[k]}'
            else:
                a=C[k]/max(C) if max(C) else 0; color='#%02x%02x%02x'%(int(245-100*a),int(235-140*a),int(255-65*a)); label=f'{C[k]:.3f}'
            b.configure(text=f'Cell {k+1}\n{label}',bg=color,fg='white' if m2 and ((stat.get()=='Moran' and types[k] in ('HH','LL')) or (stat.get()=='Geary' and max(C)>0 and C[k]/max(C)>.65)) else 'black',relief='sunken' if k==i else 'raised')
        legend.set('HH high-high; LL low-low; HL high-low; LH low-high. Descriptive only.' if stat.get()=='Moran' else 'Darker purple = greater local dissimilarity. No universal local cutoff.')
        if stat.get() in ('Gi','Gi*'):
            legend.set('Red = positive z; blue = negative z. Descriptive only. Nonnegative inputs required.')
        for name,rr in [('Getis Gi',gi),('Getis Gi*',gs)]:
            r=rr[i]; weights=r['weights']
            out=f'{name}: selected cell {i+1}\n'+('Includes focal cell; self-weight added before standardization.\n' if name.endswith('*') else 'Excludes focal cell from weights and reference sample.\n')
            out+='Raw G = sum(wij xj) / sum(reference xj)\nE[G] = sum(wij) / N\nZ = (sum(wij xj) - mean × sum(wij)) / [SD × sqrt((N × sum(wij²) - sum(wij)²)/(N-1))]\n\n'
            sample=[v for j,v in enumerate(x) if name.endswith('*') or j!=i]
            out+=f'N = {r["n"]}\nSum x = '+ ' + '.join(f(v) for v in sample)+f' = {f(r["total"])}\nMean = {f(r["total"])} / {r["n"]} = {f(r["mean"])}\n'
            out+='Variance = sum((xj - mean)²) / N\n  = ('+' + '.join(f((v-r['mean'])**2) for v in sample)+f') / {r["n"]} = {f(r["variance"])}\nSD = sqrt({f(r["variance"])}) = {f(r["sd"])}\n\n'
            for j,a in enumerate(weights):
                out+=f'Cell {j+1}: w = {f(a)}; w² = {f(a*a)}; w × x = {f(a)} × {f(x[j])} = {f(a*x[j])}\n'
            out+=f'\nSum w = {f(r["sw"])}\nSum w² = {f(r["sw2"])}\nWeighted sum = {f(r["wx"])}\nRaw G = {f(r["wx"])} / {f(r["total"])} = {f(r["raw"])}\nExpected raw G = {f(r["sw"])} / {r["n"]} = {f(r["expected"])}\n'
            out+=f'Numerator = {f(r["wx"])} - {f(r["mean"])} × {f(r["sw"])} = {f(r["num"])}\n'
            out+=f'Weight factor = ({r["n"]} × {f(r["sw2"])} - {f(r["sw"])}²) / ({r["n"]}-1) = {f(r["factor"])}\nDenominator = {f(r["sd"])} × sqrt({f(r["factor"])}) = {f(r["den"])}\nZ = {f(r["num"])} / {f(r["den"])} = {f(r["z"])}\n'
            out+='\nUndefined z when variance is zero, all reference cells are neighbors, or inputs are invalid.\nNonnegative inputs required. No significance testing.\n\nEffective weights matrix:\n'+ '\n'.join(' '.join(f'{a:8.4f}' for a in q['weights']) for q in rr)
            show(name,out)
        shared='n = 9\nSum x = '+' + '.join(map(str,x))+f' = {f(sum(x))}\nMean = sum x / 9 = {f(mean)}\nD = sum (xi - mean)^2 = {f(m2*9)}\nm2 = D / 9 = {f(m2)}\nS0 = sum of all weights = {f(sum(map(sum,w)))}\n\n'
        shared+='Cell       xi       deviation      deviation²     standardized z\n'
        for k in range(9): shared+=f'{k+1:4} {f(x[k]):>12} {f(d[k]):>14} {f(d[k]**2):>14} {f(d[k]/math.sqrt(m2) if m2 else None):>14}\n'
        show('Shared variables',shared)
        for name,is_m in [('Local Moran',True),('Local Geary',False)]:
            out=f'Selected cell: {i+1}\n\n'+('Ii = (di / m2) × sum_j(wij × dj)\n' if is_m else 'ci = sum_j(wij × (zi - zj)^2)\n   = sum_j(wij × (xi - xj)^2) / m2\n')
            out+=f'\nxi = {f(x[i])}\nMean = {f(mean)}\ndi = xi - mean = {f(x[i])} - {f(mean)} = {f(d[i])}\nm2 = sum deviations² / 9 = {f(m2)}\n'
            out+=f'Neighbor count = {sum(a>0 for a in w[i])}\nRow weight sum = {f(sum(w[i]))}\n\nNeighbor contributions:\n'
            terms=[]
            for j,a in enumerate(w[i]):
                if not a: continue
                term=a*d[j] if is_m else a*(x[i]-x[j])**2; terms.append(term)
                expr=f'({f(x[j])} - {f(mean)})' if is_m else f'({f(x[i])} - {f(x[j])})²'
                out+=f'Cell {j+1}: {f(a)} × {expr} = {f(term)}\n'
            total=sum(terms); out+=f'\nSum = '+ ' + '.join(f(t) for t in terms)+f' = {f(total)}\n'
            if m2:
                out+=(f'I{i+1} = ({f(d[i])} / {f(m2)}) × {f(total)} = {f(I[i])}\nQuadrant: {types[i]}' if is_m else f'c{i+1} = {f(total)} / {f(m2)} = {f(C[i])}')
            else: out+='Undefined: zero variance.'
            show(name,out+'\n\nDisplayed values rounded; no significance testing.')
        show('All cells','Cell      Moran I       Geary c       Quadrant\n'+'\n'.join(f'{k+1:4} {f(I[k]):>14} {f(C[k]):>14} {types[k] if m2 else "Undefined":>12}' for k in range(9)))
        show('Weights matrix','Rows = focal cells; columns = neighbors.\n\n    '+''.join(f'{j+1:9}' for j in range(9))+'\n'+'\n'.join(f'{k+1:3} '+''.join(f'{a:9.4f}' for a in row) for k,row in enumerate(w))+f'\n\nS0 = {f(sum(map(sum,w)))}')
        views['All cells'].configure(state='normal'); views['All cells'].insert('end','\n\nCell       Gi raw       Gi z       Gi* raw       Gi* z\n'+'\n'.join(f'{k+1:4} {f(gi[k]["raw"]):>12} {f(gi[k]["z"]):>12} {f(gs[k]["raw"]):>12} {f(gs[k]["z"]):>12}' for k in range(9))); views['All cells'].configure(state='disabled')
        s=sum(map(sum,w)); show('Theory','Population variance normalization: m2 = D/n.\nLocal Moran: Ii = di × spatial lag(di) / m2.\nLocal Geary: ci = sum wij(zi-zj)^2, z = di/sqrt(m2).\n\nGlobal I = sum Ii / S0.\nGlobal C = (n-1) × sum ci / (2 × n × S0).\n'+(f'Global I reconstructed = {f(sum(I)/s)}\nGlobal C reconstructed = {f(8*sum(C)/(18*s))}\n' if m2 else 'Undefined for constant data.\n')+'\nQuadrants are descriptive, not significant clusters.\nLocal Geary has no universal threshold of 1.\nNo permutation tests are implemented.\n\nAnselin (1995), Local Indicators of Spatial Association—LISA.\nAnselin (2019), A Local Indicator of Multivariate Spatial Association.')
    for v in values+[mode,standard,stat,selected]: v.trace_add('write',update)
    update(); root.mainloop()

if __name__=='__main__': main()
