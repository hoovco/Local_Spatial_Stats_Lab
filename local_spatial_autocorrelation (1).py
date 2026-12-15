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
    root=tk.Tk(); root.title('Local Spatial Stats Lab v2.3, C.Hoover'); root.geometry(f'{min(1600, root.winfo_screenwidth()-60)}x{min(780, root.winfo_screenheight()-100)}'); root.minsize(900,600)
    # Consistent tab styling across platforms; retain native window decorations.
    root.configure(background='#777777')
    style = ttk.Style(root)
    style.theme_use('clam')
    style.configure('TFrame', background='#ededed')
    style.configure('TLabel', background='#ededed')
    style.configure('TNotebook', background='#ededed', borderwidth=2,
                    bordercolor='#929292', relief='solid', tabmargins=(2, 2, 2, 0))
    style.configure('TNotebook.Tab', background='#bcbcbc', foreground='#222222',
                    padding=(7, 6), borderwidth=1, bordercolor='#929292')
    style.map('TNotebook.Tab',
              background=[('selected', '#f5f5f5'), ('active', '#d2d2d2')],
              foreground=[('selected', '#111111'), ('active', '#222222')],
              font=[('selected', ('TkDefaultFont', 9, 'bold'))])
    root.columnconfigure(1,weight=1); root.rowconfigure(0,weight=1)
    left=ttk.Frame(root,padding=12); left.grid(row=0,column=0,sticky='nsew',padx=(2,0),pady=2)
    right=ttk.Frame(root,padding=12); right.grid(row=0,column=1,sticky='nsew',padx=(0,2),pady=2)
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
    for name in ['Instructions & Formula Guide','Shared variables','Local Moran','Local Geary','Getis Gi','Getis Gi*','All cells','Weights matrix','Local–Global Relationship','Citations & References']:
        f=ttk.Frame(tabs); tabs.add(f,text=name); f.rowconfigure(0,weight=1); f.columnconfigure(0,weight=1)
        t=tk.Text(f,wrap='word' if name in ('Instructions & Formula Guide','Citations & References') else 'none',font=('Courier New',11),padx=12,pady=12); t.grid(row=0,column=0,sticky='nsew')
        sy=ttk.Scrollbar(f,command=t.yview); sy.grid(row=0,column=1,sticky='ns'); sx=ttk.Scrollbar(f,orient='horizontal',command=t.xview); sx.grid(row=1,column=0,sticky='ew'); t.configure(yscrollcommand=sy.set,xscrollcommand=sx.set,state='disabled'); views[name]=t
    def show(name,content):
        t=views[name]; t.configure(state='normal'); t.delete('1.0','end'); t.insert('1.0',content); t.configure(state='disabled')
    show('Instructions & Formula Guide', "INSTRUCTIONS & FORMULA GUIDE\n============================\n\n1. HOW TO USE THE LAB\n\n1) Enter nine numbers in the editable grid, or choose a preset.\n2) Choose Rook or Queen contiguity to define neighbors.\n3) Choose Binary or Row-standardized weights.\n4) Select Moran, Geary, Gi or Gi* in the Result map menu.\n5) Click a cell in the result grid to inspect its calculations.\n6) Open the corresponding statistic tab to see every calculation step.\n7) Use Shared variables, All cells and Weights matrix to compare results.\n8) Open Local–Global Relationship to see how local results relate to global statistics.\n\nResults update automatically. Cells are numbered 1–9, left to right, top to bottom. Use nonnegative values for Getis-Ord. Constant grids have zero variance, so standardized statistics are undefined.\n\n2. WHAT IS SPATIAL AUTOCORRELATION?\n\nSpatial autocorrelation describes whether nearby observations tend to have similar or different values. Positive association means similar neighbors; negative association means contrasting neighbors. Local statistics describe individual locations, while global statistics summarize the whole grid.\n\n3. NEIGHBORS AND WEIGHTS\n\nRook: cells sharing an edge are neighbors.\nQueen: cells sharing an edge or corner are neighbors.\n\n        Queen       Rook\n        N N N       . N .\n        N X N       N X N\n        N N N       . N .\n\nX is the focal cell; N is a neighbor. At grid edges there are fewer neighbors.\nBinary weights: each neighbor gets weight 1; other cells get 0.\nRow-standardized weights: divide each weight by the row sum. Four neighbors each receive 0.25, so their weights sum to 1.\nThe focal cell normally has weight zero; Gi* is the exception.\n\n4. COMMON VARIABLES AND SYMBOLS\n\nn = number of observations (9 in this grid).\ni = focal cell; j = another cell being compared with i.\nxi, xj = original values at cells i and j.\nΣ = add all indicated terms; Σj means sum over cells j.\nMean = Σxi / n: add the values and divide by their count.\ndi = xi - mean: distance above or below the mean.\nD = Σdi²: total squared deviations from the mean.\nm2 = D / n: population variance, a measure of spread.\nSD = sqrt(m2): population standard deviation.\nzi = di / SD: deviation expressed in standard deviations.\nwij = spatial weight connecting focal cell i to cell j.\nS0 = Σi Σj wij: sum of every weight in the matrix.\nSpatial lag = Σj(wij × dj): weighted sum of neighboring deviations. With row-standardized weights this is a weighted average.\nA square (²) means multiply a number by itself. sqrt means square root.\n\n5. LOCAL MORAN'S I\n\nIi = (di / m2) × Σj(wij × dj)\n\nStep 1: Subtract the grid mean from the focal value and each neighbor value.\nStep 2: Multiply each neighbor deviation by its spatial weight and add them.\nStep 3: Multiply that spatial lag by the focal deviation and divide by m2.\n\nExample: if di = 2, m2 = 4 and the spatial lag is 3, then Ii = (2/4) × 3 = 1.5.\nThese are illustrative intermediate values, not a specific grid preset.\n\nPositive Ii indicates similar deviations; negative Ii indicates contrasting deviations. The quadrant uses the signs of the focal deviation and spatial lag:\nHH: high surrounded by high (red).\nLL: low surrounded by low (dark blue).\nHL: high surrounded by low (light red).\nLH: low surrounded by high (light blue).\nNeutral: either deviation or lag is zero.\nHigh and low mean above and below the grid mean, not absolute magnitudes. These labels do not establish statistical significance.\n\n6. LOCAL GEARY'S c\n\nci = Σj[wij × (xi - xj)²] / m2\n   = Σj[wij × (zi - zj)²]\n\nStep 1: Subtract each neighbor's value from the focal value.\nStep 2: Square each difference so negative and positive differences do not cancel.\nStep 3: Multiply each squared difference by its weight and add them.\nStep 4: Divide by the grid population variance.\n\nExample: focal value 5, two neighbors 3 and 7, binary weights 1, and m2 = 4:\nci = [1 × (5-3)² + 1 × (5-7)²] / 4 = 2.\nThis illustrates the arithmetic only.\n\nSmall ci means greater local similarity; large ci means greater dissimilarity. Zero means all positively weighted neighbors match the focal value. Darker purple indicates larger ci relative to the current grid. Unlike Global Geary's C, local ci has no universal cutoff of 1.\n\n7. GETIS-ORD Gi AND Gi*\n\nGi excludes the focal cell from both the neighborhood and reference sample. Gi* includes it. They measure concentrations of high or low values, rather than similarity between the focal cell and its neighbors.\n\nN = reference sample size (8 for Gi, 9 for Gi*).\nT = sum of reference values.\nMean = T / N; SD = population standard deviation of reference values.\nW = Σj wij (sum of weights for this focal cell).\nQ = Σj wij² (sum of squared weights).\nA = Σj(wij × xj) (weighted sum of original values).\n\nRaw G = A / T\nExpected raw G = W / N\nZ = (A - Mean × W) / [SD × sqrt((N × Q - W²)/(N-1))]\n\nStep 1: Choose the reference sample and weights (including self for Gi*).\nStep 2: Calculate the weighted sum A and reference total T.\nStep 3: Divide A by T to obtain raw G.\nStep 4: Calculate the expected weighted sum, Mean × W.\nStep 5: Subtract the expected sum from A and divide by the denominator in the Z formula. This denominator measures the spread expected under randomization.\n\nExample: N = 8, Mean = 4, SD = 2, two binary neighbors with values 6 and 8. Then W = 2, Q = 2, A = 14, T = 32.\nRaw G = 14/32 = 0.4375; expected raw G = 2/8 = 0.25.\nZ = (14-8) / [2 × sqrt((8×2-2²)/7)] ≈ 2.2913.\nThese are illustrative intermediate values.\n\nPositive Z (red) means a higher-than-expected weighted sum; negative Z (blue) means a lower-than-expected sum. These are descriptive hot/cold tendencies, not confirmed significant hot/cold spots. Z is undefined if the reference variance is zero or every reference cell is a neighbor. Raw G also requires a positive reference total. This lab requires nonnegative inputs for Getis-Ord.\n\n8. PRACTICE EXERCISES\n\nCheckerboard: compare Rook and Queen. Why do diagonal neighbors change the results?\nCluster: compare cells inside and outside the high-value group.\nOutlier: inspect the center cell with Moran and Geary. What makes it different?\nGradient: compare opposite corners and the center using Gi*.\nRandom: generate several grids and compare their local patterns.\nReset: observe why constant values produce undefined standardized statistics.\nRepeat with row-standardized weights and inspect the Weights matrix.\n\n9. LIMITATIONS\n\nThis is a descriptive teaching tool, not a significance-testing package. No permutation tests, p-values or multiple-testing corrections are implemented. Nine cells are too few for robust general inference. Weight choices affect results. Displayed numbers are rounded, but calculations use unrounded values. See Local–Global Relationship for global formulas and references.\n")
    show('Citations & References', "CITATIONS & REFERENCES\n======================\n\n1. HOW TO CITE THIS SOFTWARE\n\nAuthor: Corey Hoover\nSoftware title: Local Spatial Statistics Lab\nDevelopment year: 2026\nVersion: 2.1\nZenodo DOI: pending publication.\n\nAPA 7 (provisional citation):\nHoover, C. (2026). Local spatial statistics lab (Version 2.1) [Computer software].\n\nIn-text citation: (Hoover, 2026)\nNarrative citation: Hoover (2026)\n\nBibTeX:\n@misc{hoover2026local,\n  author = {Hoover, Corey},\n  title = {Local Spatial Statistics Lab},\n  year = {2026},\n  version = {2.1},\n  howpublished = {Computer software}\n}\n\nAfter archiving version 2.1 on Zenodo, append the version-specific DOI URL to the APA reference and add the DOI field to the BibTeX record. Use the actual publication year and cite the version actually used. The Zenodo concept DOI identifies the software across releases; the version-specific DOI identifies the exact archived release.\n\n2. FOUNDATIONAL LITERATURE\n\nMoran, P. A. P. (1950). Notes on continuous stochastic phenomena. Biometrika, 37(1/2), 17–23. https://doi.org/10.1093/biomet/37.1-2.17\nRelevance: foundational global Moran statistic.\n\nGeary, R. C. (1954). The contiguity ratio and statistical mapping. The Incorporated Statistician, 5(3), 115–145. https://doi.org/10.2307/2986645\nRelevance: foundational global Geary statistic and squared neighbor differences.\n\nAnselin, L. (1995). Local indicators of spatial association—LISA. Geographical Analysis, 27(2), 93–115. https://doi.org/10.1111/j.1538-4632.1995.tb00338.x\nRelevance: Local Moran's I and decomposition of global spatial association into local contributions.\n\nAnselin, L. (2019). A local indicator of multivariate spatial association: Extending Geary's c. Geographical Analysis, 51(2), 133–150. https://doi.org/10.1111/gean.12164\nRelevance: local Geary framework; this lab implements the univariate form only.\n\nGetis, A., & Ord, J. K. (1992). The analysis of spatial association by use of distance statistics. Geographical Analysis, 24(3), 189–206. https://doi.org/10.1111/j.1538-4632.1992.tb00261.x\nRelevance: Getis-Ord measures of spatial concentration.\n\nOrd, J. K., & Getis, A. (1995). Local spatial autocorrelation statistics: Distributional issues and an application. Geographical Analysis, 27(4), 286–306. https://doi.org/10.1111/j.1538-4632.1995.tb00912.x\nRelevance: local G statistics and their distributional properties.\n\n3. REPORTING YOUR METHODS\n\nCite both this software and the original statistical literature when reporting calculations. Record the nine input values, contiguity rule, weight standardization, statistic, focal cell and software version. For Gi and Gi*, report whether the focal cell is included.\n\nThis tool is intended for teaching. It does not implement significance tests, p-values or multiple-testing corrections. Its descriptive classifications should not be reported as statistically significant clusters.\n")
    def update(*_):
        try:
            x=[float(v.get()) for v in values]; mean,d,m2,w,lag,I,C,types=calculate(x,mode.get(),standard.get())
        except (ValueError,OverflowError):
            for name in views:
                if name not in ('Instructions & Formula Guide','Citations & References'): show(name,'Enter nine finite numeric values of reasonable magnitude.')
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
        n = len(x)
        s = sum(map(sum,w))
        out = f"""LOCAL–GLOBAL RELATIONSHIP
=========================

1. LOCAL VS. GLOBAL SPATIAL AUTOCORRELATION

Global statistics summarize spatial association across the entire grid.
Local statistics describe the association around each focal cell.
A global average can conceal clusters and spatial outliers.
The global values below are reconstructed from the local results;
they do not enter the calculation of the local statistics.

2. SHARED VARIABLES

n = number of cells = {n}
Mean = {f(mean)}
D = sum of squared deviations = {f(n*m2)}
m2 = D / n = {f(m2)}
S0 = sum of all spatial weights = {f(s)}
Contiguity = {mode.get()}
Weight standardization = {standard.get()}

With row-standardized weights, each row sums to 1 and S0 = n.
With binary weights, S0 counts directed neighbor connections.

3. GLOBAL MORAN'S I

Local Ii = (di / m2) × sum_j(wij × dj)
Global I = sum_i(Ii) / S0

"""
        if m2:
            si = sum(I)
            sc = sum(C)
            global_i = si/s
            global_c = (n-1)*sc/(2*n*s)
            out += 'Local contributions:\n'
            out += '\n'.join(f'Cell {k+1}: Ii = {f(v)}' for k,v in enumerate(I))
            out += f"""\n
Sum Ii = {' + '.join(f(v) for v in I)}
       = {f(si)}
Global I = {f(si)} / {f(s)}
         = {f(global_i)}
Mean local Ii = {f(si/n)}

"""
        else:
            out += 'Undefined: all cells have the same value (zero variance).\n\n'
        out += f"""Expected Global I under randomization = -1/(n-1) = {f(-1/(n-1))}
Values above this expectation suggest positive spatial association;
values below it suggest negative spatial association.
This comparison alone does not establish statistical significance.
When S0 = n, Global I equals the mean of the local Ii values.

4. GLOBAL GEARY'S C

Local ci = sum_j(wij × (zi - zj)^2)
where zi = (xi - mean) / sqrt(m2).
Global C = (n-1) × sum_i(ci) / (2 × n × S0)

"""
        if m2:
            out += 'Local contributions:\n'
            out += '\n'.join(f'Cell {k+1}: ci = {f(v)}' for k,v in enumerate(C))
            out += f"""\n
Sum ci = {' + '.join(f(v) for v in C)}
       = {f(sc)}
Global C = ({n-1} × {f(sc)}) / (2 × {n} × {f(s)})
         = {f(global_c)}

"""
        else:
            out += 'Undefined: zero variance.\n\n'
        out += """Expected Global C under randomization = 1.
C below 1 suggests positive spatial association (similar neighbors).
C above 1 suggests negative spatial association (dissimilar neighbors).
Local ci measures local dissimilarity; it has no universal cutoff of 1.
Moran emphasizes cross-products; Geary emphasizes squared differences.

5. GETIS-ORD Gi AND Gi*

Gi excludes the focal cell; Gi* includes it.
Both measure local concentrations of high or low values.
Positive z-scores indicate higher-than-expected local weighted sums;
negative z-scores indicate lower-than-expected local weighted sums.
Their reference samples and weight normalizations can differ by cell.
Summing their local z-scores does not reconstruct the global Getis-Ord
General G, which uses weighted pairwise products of observations.
General G is not calculated in this lab.

6. INTERPRETATION AND LIMITATIONS

HH and LL: similar high or low values relative to the grid mean.
HL and LH: potential spatial outliers relative to the grid mean.
These quadrants are descriptive, not statistically significant clusters.
No permutation tests, p-values or multiple-testing corrections are used.
A 3 × 3 grid is intended for demonstration, not robust inference.
Displayed values are rounded; calculations use unrounded values.

References:
Anselin (1995), Local Indicators of Spatial Association—LISA.
Anselin (2019), A Local Indicator of Multivariate Spatial Association.
"""
        show('Local–Global Relationship',out)
    for v in values+[mode,standard,stat,selected]: v.trace_add('write',update)
    update(); root.mainloop()

if __name__=='__main__': main()
