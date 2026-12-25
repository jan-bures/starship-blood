# fetch_earth.py - public-domain ground textures for the flight film: USGS NAIP near Starbase, NASA GIBS (VIIRS) for the view from space
import urllib.request, urllib.parse, io, os, sys, time
from PIL import Image
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'data'); LAT0,LON0=25.99664,-97.15718 # launch mount
def get(u,n=5):
    for i in range(n):
        try: return Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=150).read())).convert('RGB')
        except Exception as e: err=e; time.sleep(3+4*i)
    raise err
def naip(name,km,px,svc):
    import math
    R=6378137.0; m=lambda la,lo:(R*math.radians(lo),R*math.log(math.tan(math.pi/4+math.radians(la)/2))); x0,y0=m(LAT0,LON0); k=1/math.cos(math.radians(LAT0)); h=km*500*k; T=1024; n=px//T; im=Image.new('RGB',(px,px)); s=2*h/n
    for j in range(n):
        for i in range(n):
            b=(x0-h+i*s,y0+h-(j+1)*s,x0-h+(i+1)*s,y0+h-j*s); u=('https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPPlus/ImageServer/exportImage' if svc=='naip' else 'https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/export')+'?'+urllib.parse.urlencode(dict(bbox=','.join('%.2f'%v for v in b),bboxSR=3857,imageSR=3857,size='%d,%d'%(T,T),format='jpg' if svc=='naip' else 'png',f='image')); im.paste(get(u),(i*T,j*T))
        print(name,j,flush=True)
    im.save(f'{OUT}/{name}.jpg',quality=93)
def gibs(name,layer,date,lat0,lat1,lon0,lon1,W,H,T=2048):
    im=Image.new('RGB',(W,H))
    for y in range(0,H,T):
        for x in range(0,W,T):
            w,h=min(T,W-x),min(T,H-y); a=lat1-(y+h)/H*(lat1-lat0); b=lat1-y/H*(lat1-lat0); c=lon0+x/W*(lon1-lon0); d=lon0+(x+w)/W*(lon1-lon0)
            im.paste(get('https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?SERVICE=WMS&REQUEST=GetMap&VERSION=1.3.0&LAYERS=%s&STYLES=&FORMAT=image/jpeg&CRS=EPSG:4326&BBOX=%f,%f,%f,%f&WIDTH=%d&HEIGHT=%d%s'%(layer,a,c,b,d,w,h,'&TIME='+date if date else '')),(x,y))
    im.save(f'{OUT}/{name}.jpg',quality=92); print(name,flush=True)
def naip24(name,m,n,tiles=4,year=2024): # the newest aerial survey, from Microsoft's Planetary Computer; ground24.py makes the ground of the film from it
    import json, numpy as np
    la,lo=m/2/110800,m/2/100060; x0,y0,x1,y1=LON0-lo,LAT0-la,LON0+lo,LAT0+la; api='https://planetarycomputer.microsoft.com/api/'; im=np.zeros((n,n,3),np.uint8); t=n//tiles
    q=urllib.request.Request(api+'stac/v1/search',json.dumps({'collections':['naip'],'bbox':[x0,y0,x1,y1],'datetime':f'{year}-01-01/{year}-12-31','limit':100}).encode(),{'content-type':'application/json'}); f=json.loads(urllib.request.urlopen(q,timeout=60).read())['features']
    for j in range(tiles):
        for i in range(tiles):
            b=(x0+(x1-x0)*i/tiles,y1-(y1-y0)*(j+1)/tiles,x0+(x1-x0)*(i+1)/tiles,y1-(y1-y0)*j/tiles)
            for a in f:
                c=a['bbox']
                if c[0]>b[2] or c[2]<b[0] or c[1]>b[3] or c[3]<b[1]: continue
                p=np.asarray(get(api+'data/v1/item/bbox/%f,%f,%f,%f/%dx%d.png?collection=naip&item=%s&assets=image&asset_bidx=image%%7C1,2,3'%(*b,t,t,a['id']))); s=im[j*t:(j+1)*t,i*t:(i+1)*t]; k=(s.sum(2)==0)&(p.sum(2)>0); s[k]=p[k]
    os.makedirs(OUT+'/src24',exist_ok=True); Image.fromarray(im).save(f'{OUT}/src24/{name}.png'); print(name,flush=True)
V='VIIRS_NOAA20_CorrectedReflectance_TrueColor'
J={'near24':lambda:naip24('near24',3072,5120),'mid24':lambda:naip24('mid24',16384,4096),
 'near':lambda:naip('near',3.072,4096,'naip'),'mid':lambda:naip('mid',16.384,4096,'naip'),'far':lambda:naip('far',131.072,4096,'topo'),
 'gulf':lambda:gibs('gulf',V,'2025-12-21',14,34,-103,-73,8192,5461),'pacific':lambda:gibs('pacific',V,'2025-11-14',14,34,-170,-140,8192,5461),'baja':lambda:gibs('baja',V,'2025-11-14',18,34,-122,-96,8192,5041),
 'deploy':lambda:gibs('deploy',V,'2025-12-21',-36,-12,110,146,8192,5461),'night':lambda:gibs('night','VIIRS_Black_Marble','2016-01-01',-36,-12,10,46,8192,5461),
 'celebes':lambda:gibs('celebes',V,'2025-12-21',-14,26,106,156,8192,6554),'pacific2':lambda:gibs('pacific2',V,'2025-11-14',14,40,-152,-118,8192,6264),
 'globe':lambda:gibs('globe','BlueMarble_NextGeneration','2004-12-01',-90,90,-180,180,8192,4096)}
if __name__=="__main__":
  for k in (sys.argv[1:] or J): J[k]()
