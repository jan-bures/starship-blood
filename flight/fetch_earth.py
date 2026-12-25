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
V='VIIRS_NOAA20_CorrectedReflectance_TrueColor'
J={'near':lambda:naip('near',3.072,4096,'naip'),'mid':lambda:naip('mid',16.384,4096,'naip'),'far':lambda:naip('far',131.072,4096,'topo'),
 'gulf':lambda:gibs('gulf',V,'2025-12-21',14,34,-103,-73,8192,5461),'pacific':lambda:gibs('pacific',V,'2025-11-14',14,34,-170,-140,8192,5461),'baja':lambda:gibs('baja',V,'2025-11-14',18,34,-122,-96,8192,5041),
 'deploy':lambda:gibs('deploy',V,'2025-12-21',-36,-12,110,146,8192,5461),'night':lambda:gibs('night','VIIRS_Black_Marble','2016-01-01',-36,-12,10,46,8192,5461),
 'globe':lambda:gibs('globe','BlueMarble_NextGeneration','2004-12-01',-90,90,-180,180,8192,4096)}
if __name__=="__main__":
  for k in (sys.argv[1:] or J): J[k]()
