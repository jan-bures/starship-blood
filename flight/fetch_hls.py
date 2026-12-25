# fetch_hls.py - 30 m Harmonized Landsat/Sentinel imagery (NASA GIBS, public domain) around the pad, for the ground NAIP does not cover
import sys, math, urllib.parse, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from fetch_earth import get, LAT0, LON0, OUT
from PIL import Image
R=6378137.0; x0=R*math.radians(LON0); y0=R*math.log(math.tan(math.pi/4+math.radians(LAT0)/2)); k=1/math.cos(math.radians(LAT0))
def tile(layer,date,b,px): return get('https://gibs.earthdata.nasa.gov/wms/epsg3857/best/wms.cgi?'+urllib.parse.urlencode(dict(SERVICE='WMS',REQUEST='GetMap',VERSION='1.3.0',LAYERS=layer,STYLES='',FORMAT='image/png',TRANSPARENT='false',CRS='EPSG:3857',BBOX=','.join('%.1f'%v for v in b),WIDTH=px,HEIGHT=px,TIME=date)),3)
if __name__=='__main__':
    if sys.argv[1]=='scan':
        h=65536*k; ims=[]
        for d in sys.argv[2:]:
            for l in ('HLS_S30_Nadir_BRDF_Adjusted_Reflectance','HLS_L30_Nadir_BRDF_Adjusted_Reflectance'):
                try: im=tile(l,d,(x0-h,y0-h,x0+h,y0+h),300); n=sum(im.convert('L').histogram()[8:])/9e4; ims.append((d,l[4:7],n,im)); print(d,l[4:7],round(n,2),flush=True)
                except Exception as e: print(d,l,e,flush=True)
        ims=[i for i in ims if i[2]>.25]; W=6; s=Image.new('RGB',(300*W,300*((len(ims)+W-1)//W)))
        from PIL import ImageDraw
        for i,(d,l,n,im) in enumerate(ims): ImageDraw.Draw(im).text((5,5),d+' '+l,fill=(255,255,0)); s.paste(im,(300*(i%W),300*(i//W)))
        s.save(sys.argv[0]+'.scan.jpg')
    if sys.argv[1] in('build','mid'):
        import numpy as np
        if sys.argv[1]=='mid': a=np.asarray(Image.open(OUT+'/far.jpg')).astype(np.float32)
        else:
            d='2025-12-31'; l='HLS_S30_Nadir_BRDF_Adjusted_Reflectance'; H=65536*k; n=4; s=2*H/n; T=1024; im=Image.new('RGB',(T*n,T*n))
            for j in range(n):
                for i in range(n): im.paste(tile(l,d,(x0-H+i*s,y0+H-(j+1)*s,x0-H+(i+1)*s,y0+H-j*s),T),(i*T,j*T))
                print('hls',j,flush=True)
            a=np.asarray(im).astype(np.float32); hole=a.sum(2)<6
            # open sea to the east of the swath: carry the edge colour outwards into deep blue
            deep=np.array([14.,44.,74.],np.float32)
            for y in range(a.shape[0]):
                v=np.nonzero(~hole[y])[0]
                if len(v)==0: a[y]=deep; continue
                e=v[-1]-6; c=np.median(a[max(0,y-20):y+20,max(0,e-60):e],axis=(0,1)); x=np.arange(e,a.shape[1]); t=np.clip((x-e)/500.,0,1)[:,None]; t=t*t*(3-2*t); a[y,e:]=c*(1-t)+deep*t
            rng=np.random.default_rng(1); e=3000; a[:,2600:]+=rng.normal(0,.7,a[:,2600:].shape)
            Image.fromarray(np.clip(a,0,255).astype(np.uint8)).save(OUT+'/far.jpg',quality=94)
        # the 4 m mosaic ends a few km offshore and at the border: fill from the 30 m image after matching colours over water
        m=np.asarray(Image.open(OUT+'/mid.jpg')).astype(np.float32); q=4096/8; c=Image.fromarray(np.clip(a,0,255).astype(np.uint8)).crop((2048-256,2048-256,2048+256,2048+256)).resize((4096,4096),Image.BICUBIC); c=np.asarray(c).astype(np.float32)
        from PIL import ImageFilter
        hole=Image.fromarray(((m.sum(2)<8)*255).astype(np.uint8)).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(25)); w=np.asarray(hole.filter(ImageFilter.GaussianBlur(40))).astype(np.float32)/255; w=np.clip(np.maximum(w*2-0,np.asarray(hole)/255.),0,1)[...,None]
        sea=(np.asarray(Image.fromarray(((c[...,2]>c[...,0]+18)*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(12))).astype(np.float32)/255)[...,None]; near=np.median(m[1500:2600,2700:2900],axis=(0,1)); far=np.clip((np.arange(4096)[None,:,None]-2300)/1500.,0,1); land=c*np.array([1.12,1.12,1.10],np.float32)+8; c=land*(1-sea)+(c*(.35+.65*far)+near*.65*(1-far))*sea; out=m*(1-w)+c*w; print('near sea',near)
        # the aerial photograph shows glare and seams on the sea: keep its waves, take the water colour from the satellite, blend over the first 700 m offshore
        def blur(x,r): return np.asarray(Image.fromarray(np.clip(x,0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32)
        S=sea[...,0].copy(); S[:,:2150]=0; land_=blur((1-np.repeat((S>.5)[...,None],3,2).astype(np.float32))*255,90)[...,:1]/255; off=np.clip(1-land_*2.2,0,1); off=off*off*(3-2*off); water=blur(c*0+(land*(1-sea)+np.asarray(Image.fromarray(np.clip(a,0,255).astype(np.uint8)).crop((1792,1792,2304,2304)).resize((4096,4096),Image.BICUBIC)).astype(np.float32)*sea),6)
        wav=(m-blur(m,8))*(1-w)*.8; out=out*(1-off)+(water+wav)*off
        Image.fromarray(np.clip(out,0,255).astype(np.uint8)).save(OUT+'/mid2.jpg',quality=93)
        q=3072/16384*4096; b0=2048-q/2; cr=Image.fromarray(np.clip(out-wav*off,0,255).astype(np.uint8)).crop((int(b0),int(b0),int(b0+q),int(b0+q))).resize((4096,4096),Image.BICUBIC); of=Image.fromarray((off[...,0]*255).astype(np.uint8)).crop((int(b0),int(b0),int(b0+q),int(b0+q))).resize((4096,4096),Image.BICUBIC); of=np.asarray(of).astype(np.float32)[...,None]/255; n=np.asarray(Image.open(OUT+'/near.jpg')).astype(np.float32); o2=n*(1-of)+(np.asarray(cr).astype(np.float32)+(n-blur(n,24))*.8)*of; Image.fromarray(np.clip(o2,0,255).astype(np.uint8)).save(OUT+'/near2.jpg',quality=93)
