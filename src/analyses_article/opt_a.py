import numpy as np, io
raw="""octree-predlift r01 0.026 52.798 55.648 24.639 0.51 6.207 0.294 3.734
octree-predlift r02 0.088 58.435 62.269 28.430 0.58 7.227 0.624 3.734
octree-predlift r03 0.318 63.212 68.512 32.484 0.93 11.692 1.775 3.734
octree-predlift r04 0.805 67.978 73.336 35.703 1.43 18.018 3.759 3.734
octree-predlift r05 1.369 69.700 74.868 38.628 1.72 21.600 4.953 3.734
octree-predlift r06 2.210 70.386 75.340 41.688 1.86 23.154 5.525 3.734
octree-raht r01 0.025 52.798 55.648 22.954 0.51 6.214 0.270 3.634
octree-raht r02 0.081 58.435 62.269 26.644 0.59 7.411 0.718 3.634
octree-raht r03 0.287 63.212 68.512 30.939 0.98 12.162 2.310 3.634
octree-raht r04 0.713 67.978 73.336 34.337 1.55 19.240 4.970 3.634
octree-raht r05 1.168 69.700 74.868 37.611 1.87 23.317 6.616 3.634
octree-raht r06 1.837 70.386 75.340 40.794 2.05 25.579 7.554 3.634
trisoup-predlift r01 0.196 55.190 56.654 32.145 2.63 32.576 9.435 3.764
trisoup-predlift r02 0.408 62.139 64.156 35.708 2.16 26.547 7.158 3.764
trisoup-predlift r03 0.895 68.523 70.456 38.886 2.16 26.216 8.306 3.764
trisoup-predlift r04 1.958 70.955 73.840 41.837 2.68 32.032 12.689 3.764
trisoup-raht r01 0.110 55.190 56.654 30.841 2.66 33.509 9.693 3.546
trisoup-raht r02 0.268 62.139 64.156 34.329 2.38 29.244 9.493 3.546
trisoup-raht r03 0.640 68.523 70.456 37.819 2.38 29.739 10.804 3.546
trisoup-raht r04 1.523 70.955 73.840 40.959 2.92 36.236 15.691 3.546"""
D={}
for l in raw.splitlines():
    v,r,bpp,d1,d2,y,t,e,ed,idle=l.split(); bpp,d1,d2,y,t,e,ed,idle=map(float,(bpp,d1,d2,y,t,e,ed,idle))
    # unify to 3.57 (decode time unknown -> keep E_dec as is)
    e2=e+(idle-3.57)*t
    D.setdefault(v,[]).append(dict(bpp=bpp,D1=d1,D2=d2,Y=y,t=t,E=e2,Ed=ed))
def interp(v,q,key):
    x=np.array([p[q] for p in D[v]]); o=np.argsort(x); x=x[o]
    yv=np.log([p[key] for p in D[v]]); yv=yv[o]
    return lambda a: float(np.exp(np.interp(a,x,yv)))
def ratios(a,b,q,keys=("bpp","E","t","Ed")):
    lo=max(min(p[q] for p in D[a]),min(p[q] for p in D[b])); hi=min(max(p[q] for p in D[a]),max(p[q] for p in D[b]))
    out=[]
    for f in (.15,.5,.85):
        L=lo+f*(hi-lo); out.append((round(L,2),[round(interp(a,q,k)(L)/interp(b,q,k)(L),2) for k in keys]))
    return (round(lo,2),round(hi,2)),out
for a,b,q in [("octree-predlift","octree-raht","Y"),("trisoup-raht","octree-raht","D1"),("trisoup-predlift","octree-raht","D1"),("trisoup-predlift","trisoup-raht","Y"),("trisoup-predlift","octree-predlift","D1"),("trisoup-raht","octree-raht","Y"),("trisoup-raht","octree-raht","D2")]:
    print(a,"/",b,"a qualite egale",q,"[bpp,E_enc,t_enc,E_dec]"); r=ratios(a,b,q); print("  plage",r[0]); [print("  ",x) for x in r[1]]
