import json, math
from PIL import Image, ImageDraw
d=json.load(open('/workspace/personal-site-assets/psychology-iris-globe.json'))
cols={k:v['color'] for k,v in d['subfields'].items()}
def rgb(h):
    h=h.lstrip('#'); return tuple(int(h[i:i+2],16) for i in (0,2,4))
W,H=1200,600
im=Image.new('RGB',(W,H),(6,8,20)); dr=ImageDraw.Draw(im)
for lng in range(-180,181,30):
    x=(lng+180)/360*W; dr.line([(x,0),(x,H)],fill=(20,24,45))
for lat in range(-60,61,30):
    y=(90-lat)/180*H; dr.line([(0,y),(W,y)],fill=(20,24,45))
for p in d['papers']:
    x=(p['lng']+180)/360*W; y=(90-p['lat'])/180*H
    c=rgb(cols[p['s']])
    # brightness by citations
    rr=2+min(4, math.log10(max(1,p['c']))-3)
    dr.ellipse([x-rr,y-rr,x+rr,y+rr], fill=c)
for k,v in d['subfields'].items():
    x=(v['center']['lng']+180)/360*W; y=(90-v['center']['lat'])/180*H
    dr.text((x-20,y-6), k[:6], fill=(255,255,255))
    # mark oldest 5%
for s in cols:
    ps=sorted([p for p in d['papers'] if p['s']==s], key=lambda p:p['y'])[:8]
    for p in ps:
        x=(p['lng']+180)/360*W; y=(90-p['lat'])/180*H
        dr.ellipse([x-5,y-5,x+5,y+5], outline=(255,255,255))
im.save('preview_equirect.png')
# orthographic views
def ortho(lon0, lat0, name):
    S=600; im2=Image.new('RGB',(S,S),(6,8,20)); d2=ImageDraw.Draw(im2)
    d2.ellipse([20,20,S-20,S-20], fill=(10,14,34), outline=(40,60,110))
    l0,f0=math.radians(lon0),math.radians(lat0)
    R=(S-40)/2
    for p in d['papers']:
        la,lo=math.radians(p['lat']),math.radians(p['lng'])
        x=math.cos(la)*math.sin(lo-l0)
        y=math.cos(f0)*math.sin(la)-math.sin(f0)*math.cos(la)*math.cos(lo-l0)
        z=math.sin(f0)*math.sin(la)+math.cos(f0)*math.cos(la)*math.cos(lo-l0)
        if z<0: continue
        px=S/2+x*R; py=S/2-y*R
        c=rgb(cols[p['s']])
        rr=2+min(4, math.log10(max(1,p['c']))-3)
        d2.ellipse([px-rr,py-rr,px+rr,py+rr], fill=c)
    im2.save(name)
ortho(-60,20,'preview_ortho_a.png'); ortho(120,-10,'preview_ortho_b.png'); ortho(20,80,'preview_ortho_n.png'); ortho(-20,-80,'preview_ortho_s.png')
