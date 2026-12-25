"""fit_catch.py - turns the positions and tilts measured in footage of a real booster catch and a real ship catch into smooth paths.
python fit_catch.py bs                 prints both paths, the forces they need and what is left over
python fit_catch.py - src/catch.js     writes the tables for the film
Heights and distances: metres from the final position. Tilt: degrees from the vertical. The horizontal acceleration is tied to the tilt, because the thrust acts along the hull."""
import numpy as np, sys, json
from scipy.sparse import diags, csr_matrix, vstack
from scipy.sparse.linalg import spsolve
DT=.05
def tab(s): a=np.array([list(map(float,q.split(':'))) for q in s.split()]); return a[:,0],a[:,1]
def cur(s):
    from scipy.interpolate import PchipInterpolator as P
    a,b=tab(s); p=P(a,b,extrapolate=False); return lambda x: np.where(x<=a[0],b[0],np.where(x>=a[-1],b[-1],np.nan_to_num(p(np.clip(x,a[0],a[-1])))))
def fit(X, pos=(), vel=(), end=None, lam=.02, order=4, acc=()):
    """least squares on a grid: pos/vel = (times, values, weights); end = time of rest"""
    n=len(X); rows=[];rhs=[]
    def add(M,b,w): W=diags(w); rows.append(W@M); rhs.append(np.asarray(w)*b)
    def interp(t): i=np.clip(((t-X[0])/DT).astype(int),0,n-2); f=(t-X[i])/DT; k=np.arange(len(t)); return csr_matrix((np.r_[1-f,f],(np.r_[k,k],np.r_[i,i+1])),shape=(len(t),n))
    if len(pos): add(interp(pos[0]),pos[1],pos[2])
    if len(vel): add(interp(vel[0]+DT/2)-interp(vel[0]-DT/2),vel[1]*DT,vel[2]/DT)
    if len(acc): add(interp(acc[0]+DT)-2*interp(acc[0])+interp(acc[0]-DT),acc[1]*DT*DT,acc[2]/DT/DT)
    if end is not None: m=X>=end-1e-9; k=np.where(m)[0]; add(csr_matrix((np.ones(len(k)),(np.arange(len(k)),k)),shape=(len(k),n)),np.zeros(len(k)),np.full(len(k),300.))
    D=diags([1.],[0],shape=(n,n)).tocsr()
    for _ in range(order): m=D.shape[0]; D=diags([-1.,1.],[0,1],shape=(m-1,m)).tocsr()@D
    add(D,np.zeros(D.shape[0]),np.full(D.shape[0],lam/DT**(order-.5)))
    A=vstack(rows).tocsr(); b=np.concatenate(rhs); return spsolve((A.T@A).tocsc(),A.T@b)
g=lambda f: np.gradient(f,DT)
R=np.pi/180; LB=.12; LS=.06
# ---------------- booster, x = seconds after ignition, rest at 22.9
BE=22.9; X=np.arange(-24,26+1e-9,DT)
vb=cur('-24:1080 -21:1000 -15.3:880 -10.3:700 -5.3:500 0:325 2:300 4:252 5.5:210 7:150 9:105 11:75 13:58 15:42 17:30 19:18.5 21:8 22.3:2.6 22.9:0')
zt,zv=tab('8.9:412 9.9:349 10.9:289 11.9:235 13.4:159 13.9:135 14.4:117 14.9:101 15.4:85 15.9:72 16.4:59 16.9:50 17.4:39 17.9:31 18.4:25 18.9:19 19.4:14 19.9:10.7 20.4:8.4 20.9:6.2 21.9:2.0 22.4:.55 22.9:0')
xt,xv=tab('8.9:312 9.9:285 10.9:248 11.9:206 13.4:146 13.9:127 14.4:110 14.9:93.5 15.4:77 15.9:63 16.4:50 16.9:38.5 17.4:28.7 17.9:20 18.4:13.8 18.9:9 19.4:5.2 19.9:2.7 20.4:1.2 20.9:.4 21.9:0')
gam=cur('-24:12 -15:17 -8:23 0:29 4:28 7:24.5 9:21')
w=lambda t,v: 1/(.7+.05*np.abs(v))
vt=np.arange(-23.9,8.4,.1); vw=np.full(len(vt),.12)
bz=fit(X,(zt,zv,w(zt,zv)*3),(vt,-vb(vt)*np.cos(gam(vt)*R),vw),BE,LB)
at=np.arange(13,21.9,.1); az_=lambda X,z,t: np.interp(t,X,g(g(z)))
BT=cur('13:-3 13.4:-1.5 13.9:2 14.4:5 14.9:9 15.4:13 15.9:17 16.4:20 16.9:21.8 17.4:22.6 17.9:22.2 18.4:21 18.9:19.6 19.4:17.4 19.9:14.6 20.4:11.6 20.9:8.6 21.4:5.6 21.9:3')
bx=fit(X,(xt,xv,w(xt,xv)*3),(vt,-vb(vt)*np.sin(gam(vt)*R)/1.077,vw),BE,LB,acc=(at,np.tan(BT(at)*R)/1.077*(9.8+az_(X,bz,at)),np.full(len(at),.10)))
by=-.4*bx*bx/(np.abs(bx)+14)*np.sign(bx) # the sideways offset is gone before the arms close
bt=cur('-24:12 -15:17 -8:22 0:28.5 3:29 5.5:29.5 6.9:27 7.9:20 8.9:6 9.9:-4 11.9:-5.5 12.9:-3.5 13.4:-1.5 13.9:2 14.4:5 14.9:9 15.4:13 15.9:17 16.4:20 16.9:21.8 17.4:22.6 17.9:22.2 18.4:21 18.9:19.6 19.4:17.4 19.9:14.6 20.4:11.6 20.9:8.6 21.4:5.6 21.9:3 22.4:1.1 22.9:.2 23.4:0')
from scipy.ndimage import gaussian_filter1d as G
bth=G(bt(X),.32/DT); 
def rep(name,X,ts,x,z,th,tt,tv,zt_,zv_,sp):
    vx,vz=g(x),g(z); ax,az=g(vx),g(vz); al=g(g(th))
    print(name,'   x    X      Z    vx    vz   |v|  tele   ax    az  tilt need  alpha')
    for t in ts:
        i=int(round((t-X[0])/DT)); print('%8.1f %7.1f %7.1f %6.1f %6.1f %6.1f %5.0f %6.1f %5.1f %6.1f %5.1f %6.1f'%(t,x[i],z[i],vx[i],vz[i],np.hypot(vx[i],vz[i]),sp(np.array([t]))[0],ax[i],az[i],th[i],np.arctan2(ax[i],9.8+az[i])/R,al[i]))
    f=lambda a,b: (np.interp(a,X,x)-b); print('pos residual along',np.round(f(tt,tv),1)); print('height residual',np.round(np.interp(zt_,X,z)-zv_,1))
if 'b' in sys.argv[1]: rep('booster',X,[-20,-10,-5,0,2,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,18.5,19,19.5,20,20.5,21,21.5,22,22.5,22.9,23.2],bx,bz,bth,xt,xv,zt,zv,vb)
# ---------------- ship, rest at 17.8; heading 12 degrees off the arms
SE=17.8; Y=np.arange(-64,21+1e-9,DT)
sv=cur('-64:137 -40:125 -20:112 0:105 1.4:103')
off=31.6
dt_,dv=tab('33:-361 33.5:-331 34:-296 34.5:-260 35:-225 35.5:-188 36:-152 36.5:-121 37:-91 37.5:-67 38:-47 38.5:-28 40.5:17.8 41:20.0 41.5:21.4 42:22.0 42.5:22.3 43:22.4 43.5:22.4 44:22.4 45:22.4 46:22.4 47:22.4 48:22.4'); dt_-=off; dv-=22.4
ht,hv=tab('33:563 33.5:521 34:480 34.5:440 35:406 35.5:375 36:345 36.5:317 37:290 37.5:264 38:239 38.5:215 40.5:131 41:115 41.5:100 42:87 42.5:76 43:66 43.5:55 44:46 44.5:40 45:33 45.5:26 46:20 46.5:15 47:10.7 47.5:6.8 48:3.8 48.5:1.7 49:.4 49.4:0'); ht-=off
vt=np.arange(-63.9,1.3,.1); vw=np.full(len(vt),.12); hh=cur('-64:62 -20:58 0:58 1.4:60')(vt)
st_,stv=tab('-33:76 32:76 32.75:76 33:73.5 33.25:71 33.5:67 33.75:62 34:56 34.25:49 34.5:42 35:26 35.5:8 36:-9 36.25:-16 36.5:-23 37:-34 37.5:-38.5 38:-39 38.5:-38.7 39:-36.5 39.5:-33 40:-28.5 40.5:-23.8 41:-18.8 41.5:-14.3 42:-10.7 42.5:-7.2 43:-3.6 43.5:-1.2 44:.6 45:.5 46:0 49.4:0 52:0'); st=cur(' '.join('%g:%g'%(a-off,b) for a,b in zip(st_,stv))); sth=G(st(Y),.22/DT)
sz=fit(Y,(ht,hv,w(ht,hv)*3),(vt,-np.sqrt(sv(vt)**2-hh**2),vw),SE,LS)
at=np.arange(4.4,12,.1); sd=fit(Y,(dt_,dv,w(dt_,dv)*3),(vt,hh,vw),SE,LS,acc=(at,np.tan(st(at)*R)*(9.8+az_(Y,sz,at)),np.full(len(at),.16)))
if 's' in sys.argv[1]: rep('ship',Y,[-60,-40,-20,-5,0,1,1.5,2,2.5,3,3.5,4,4.5,5,5.5,6,6.5,7,7.5,8,8.5,9,9.5,10,10.5,11,11.5,12,13,14,15,16,16.5,17,17.4,17.8,18.2],sd,sz,sth,dt_,dv,ht,hv,sv)
if len(sys.argv)>2:
    def out(n,X,a,b,step=2): i=np.where((X>=a-1e-6)&(X<=b+1e-6))[0][::step]; return i
    i=out('b',X,-23,24.0); j=out('s',Y,-62,19.0); f=lambda a,k: '['+','.join(('%.*f'%(k,v)).rstrip('0').rstrip('.') if '.' in '%.*f'%(k,v) else '%.*f'%(k,v) for v in a)+']'; f2=lambda a,k: f(np.where(np.abs(a)<.5*10**-k,0,a),k)
    open(sys.argv[2],'w').write('// catch.js - paths of the two landings, one value every 0.1 s. Measured from telephoto footage of a real booster catch and a real ship catch, smoothed so that speed and turning rate never jump\n// b: booster from 23 s before its landing burn: distance from the catch point along the arms (m), height above it (m), lean away from the tower (degrees)\n// s: ship from 62 s before its landing burn: distance along its heading, height, tilt of the nose from the vertical towards the front\n'
     'export const B = { t0: -23, dt: .1, x: %s, z: %s, a: %s };\nexport const S = { t0: -62, dt: .1, x: %s, z: %s, a: %s };\n'%(f2(bx[i],3),f2(bz[i],3),f2(bth[i],3),f2(sd[j],3),f2(sz[j],3),f2(sth[j],3))); print('wrote',len(i),len(j))
