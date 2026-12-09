import numpy as np
raw="""base r1 15338 0.162 65.751 67.727 32.270 40.58 1.00 470.474 11.732 3.739
base r3 33366 0.352 68.885 71.236 36.160 43.18 1.09 506.000 12.967 3.739
base r5 100828 1.065 70.773 74.574 40.764 49.11 1.09 564.879 12.744 3.739
depth2 r1 15329 0.162 65.740 67.663 32.228 26.45 1.01 317.621 11.953 3.499
depth2 r3 33335 0.352 68.852 71.135 35.985 28.02 1.10 331.906 13.250 3.499
depth2 r5 99999 1.056 70.721 74.482 40.475 30.98 1.09 369.814 12.801 3.499
rdoq_off r1 16389 0.173 65.728 67.807 32.472 37.05 0.99 436.807 11.645 3.508
rdoq_off r3 35995 0.380 68.819 71.362 36.393 38.80 1.07 459.548 12.702 3.508
rdoq_off r5 106076 1.120 70.787 74.664 40.787 43.25 1.10 507.667 12.908 3.508
seg256 r1 16808 0.177 65.646 67.799 32.381 39.68 1.01 467.421 11.794 3.547
seg256 r3 35762 0.378 68.903 71.270 36.322 42.41 1.12 498.684 13.081 3.547
seg256 r5 105281 1.112 70.965 74.606 40.975 48.69 1.13 566.721 13.260 3.547
ts_off r1 15324 0.162 65.818 67.731 32.225 38.23 1.02 453.345 11.988 3.511
ts_off r3 33380 0.352 68.888 71.205 36.132 40.47 1.10 477.018 12.954 3.511
ts_off r5 99662 1.052 70.805 74.545 40.695 45.75 1.10 536.379 12.954 3.511"""
D={}
for l in raw.splitlines():
    v,r,by,bpp,d1,d2,y,t,td,e,ed,idle=l.split(); by,bpp,d1,d2,y,t,td,e,ed,idle=map(float,(by,bpp,d1,d2,y,t,td,e,ed,idle))
    D.setdefault(v,[]).append(dict(bpp=bpp,D1=d1,D2=d2,Y=y,t=t,E=e+(idle-3.57)*t,Ed=ed))
for v in D:
    print(v,[round(p["E"],1) for p in D[v]])
def f(v,q,k):
    x=np.array([p[q] for p in D[v]]);o=np.argsort(x)
    yy=np.log([p[k] for p in D[v]])
    return lambda a: float(np.exp(np.interp(a,x[o],yy[o])))
def rat(a,b,q):
    lo=max(min(p[q] for p in D[a]),min(p[q] for p in D[b])); hi=min(max(p[q] for p in D[a]),max(p[q] for p in D[b]))
    print(a,"/",b,q,"plage",round(lo,2),round(hi,2))
    for fr in (.15,.5,.85):
        L=lo+fr*(hi-lo); print("  ",round(L,2),[round(f(a,q,k)(L)/f(b,q,k)(L),3) for k in ("bpp","E","t")])
for a in ("depth2","rdoq_off","ts_off","seg256"):
    rat(a,"base","D1"); rat(a,"base","Y")
