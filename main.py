#!/usr/bin/env python3
"""Brewed to Perfection: A Sleepy Owl Barista's First Latte Art.
Stdlib-only rasterizer: supersampled scanline shapes -> 1024x1024 PNG.
"""
import math, os, struct, zlib

SS = 2
W = H = 1024
SW, SH = W * SS, H * SS
buf = bytearray(SW * SH * 3)

def C(hexs):
    h = hexs.lstrip('#')
    return (int(h[0:2],16), int(h[2:4],16), int(h[4:6],16))

def blend_px(x, y, col, a):
    if 0 <= x < SW and 0 <= y < SH:
        i = (y*SW+x)*3
        if a >= 255:
            buf[i], buf[i+1], buf[i+2] = col
        else:
            ia = 255-a
            buf[i]   = (col[0]*a + buf[i]*ia)//255
            buf[i+1] = (col[1]*a + buf[i+1]*ia)//255
            buf[i+2] = (col[2]*a + buf[i+2]*ia)//255

def span(y, x0, x1, col, a=255):
    if y < 0 or y >= SH: return
    x0 = max(0, int(x0)); x1 = min(SW-1, int(x1))
    if x1 < x0: return
    i = (y*SW+x0)*3; n = x1-x0+1
    if a >= 255:
        buf[i:i+n*3] = bytes(col)*n
    else:
        ia = 255-a
        for k in range(i, i+n*3, 3):
            buf[k]   = (col[0]*a + buf[k]*ia)//255
            buf[k+1] = (col[1]*a + buf[k+1]*ia)//255
            buf[k+2] = (col[2]*a + buf[k+2]*ia)//255

def s(v): return v*SS

def rect(x,y,w,h,col,a=255):
    for yy in range(int(s(y)), int(s(y+h))):
        span(yy, s(x), s(x+w)-1, col, a)

def vgrad(x,y,w,h,top,bottom):
    y0,y1=int(s(y)),int(s(y+h))
    for yy in range(y0,y1):
        t=(yy-y0)/max(1,y1-y0-1)
        col=tuple(int(top[i]+(bottom[i]-top[i])*t) for i in range(3))
        span(yy, s(x), s(x+w)-1, col)

def ellipse(cx,cy,rx,ry,col,a=255):
    cx,cy,rx,ry=s(cx),s(cy),s(rx),s(ry)
    for yy in range(int(cy-ry), int(cy+ry)+1):
        dy=(yy-cy)/ry
        if abs(dy)>1: continue
        dx=rx*math.sqrt(1-dy*dy)
        span(yy, cx-dx, cx+dx, col, a)

def circle(cx,cy,r,col,a=255): ellipse(cx,cy,r,r,col,a)

def poly(pts,col,a=255):
    P=[(s(x),s(y)) for x,y in pts]
    ys=[p[1] for p in P]
    for yy in range(int(min(ys)), int(max(ys))+1):
        xs=[]
        n=len(P)
        for i in range(n):
            x1,y1=P[i]; x2,y2=P[(i+1)%n]
            if (y1<=yy<y2) or (y2<=yy<y1):
                xs.append(x1+(yy-y1)*(x2-x1)/(y2-y1))
        xs.sort()
        for i in range(0,len(xs)-1,2):
            span(yy, xs[i], xs[i+1], col, a)

def rrect(x,y,w,h,r,col,a=255):
    rect(x+r,y,w-2*r,h,col,a); rect(x,y+r,w,h-2*r,col,a)
    for cx,cy in [(x+r,y+r),(x+w-r,y+r),(x+r,y+h-r),(x+w-r,y+h-r)]:
        circle(cx,cy,r,col,a)

def thick_line(p1,p2,width,col,a=255):
    x1,y1=p1; x2,y2=p2
    dist=math.hypot(x2-x1,y2-y1); steps=max(2,int(dist*SS/2))
    for i in range(steps+1):
        t=i/steps
        circle(x1+(x2-x1)*t, y1+(y2-y1)*t, width/2, col, a)

def polyline(pts,width,col,a=255):
    for i in range(len(pts)-1):
        thick_line(pts[i],pts[i+1],width,col,a)

def bezier(p0,p1,p2,p3,width,col,a=255, taper=False):
    prev=None
    for i in range(81):
        t=i/80; u=1-t
        x=u**3*p0[0]+3*u*u*t*p1[0]+3*u*t*t*p2[0]+t**3*p3[0]
        y=u**3*p0[1]+3*u*u*t*p1[1]+3*u*t*t*p2[1]+t**3*p3[1]
        w=width*(1-0.45*t) if taper else width
        circle(x,y,w/2,col,a)
        prev=(x,y)

def rot_ellipse_pts(cx,cy,rx,ry,deg,n=48):
    th=math.radians(deg); pts=[]
    for i in range(n):
        t=2*math.pi*i/n; x=rx*math.cos(t); y=ry*math.sin(t)
        pts.append((cx+x*math.cos(th)-y*math.sin(th), cy+x*math.sin(th)+y*math.cos(th)))
    return pts

def heart_pts(cx,cy,scale,deg=0,squash=1.0):
    # Classic parametric heart, deliberately lopsided:
    # left lobe stretched huge, right lobe squashed tiny.
    pts=[]; th=math.radians(deg)
    for i in range(90):
        t=2*math.pi*i/90
        x=16*math.sin(t)**3
        y=13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t)
        # asymmetry
        if x<0: x*=1.28
        else:   x*=0.62
        x*=scale; y*=-scale*squash
        pts.append((cx+x*math.cos(th)-y*math.sin(th), cy+x*math.sin(th)+y*math.cos(th)))
    return pts

def draw_z(cx,cy,size,col,width=7):
    polyline([(cx-size,cy-size),(cx+size,cy-size),(cx-size,cy+size),(cx+size,cy+size)],width,col)

# ---------------- scene ----------------
# warm cafe backdrop
vgrad(0,0,1024,1024,C('#ffe9c4'),C('#f2b98a'))
# soft window light: big arch left-back
ellipse(360,430,330,360,C('#fff3d0'))
ellipse(360,430,300,330,C('#ffedb8'))
# window panes
rect(352,110,16,620,C('#e8b07d'))
rect(80,420,560,14,C('#e8b07d'))
ellipse(360,430,330,360,C('#ffffff'),0)  # noop keep

# hanging lamps top right
for lx,ly in [(760,0),(920,0)]:
    thick_line((lx,0),(lx,ly+110),5,C('#7a4a2b'))
    poly([(lx-58,ly+165),(lx+58,ly+165),(lx+28,ly+105),(lx-28,ly+105)],C('#2f7d6b'))
    ellipse(lx,ly+168,58,12,C('#ffd98a'))
    circle(lx,ly+178,16,C('#fff2b0'))
    ellipse(lx,ly+205,70,26,C('#ffe9a8'),70)

# little shelf + jars right (minimal)
rect(800,330,200,14,C('#9a6238'))
for jx,jc in [(835,'#e8836b'),(890,'#5aa08c'),(945,'#e9b44c')]:
    rrect(jx-24,272,48,60,10,C(jc))
    rect(jx-24,272,48,12,C('#7a4a2b'))

# ---- owl (center-left) ----
# ear tufts: left upright, right flopped over
poly([(255,330),(218,198),(345,262)],C('#8a5a33'))
poly([(262,318),(240,228),(328,268)],C('#a9713f'))
# flopped tuft, drooping over the head
poly(rot_ellipse_pts(508,268,88,32,36),C('#8a5a33'))
poly(rot_ellipse_pts(512,262,70,22,36),C('#a9713f'))
circle(572,300,24,C('#8a5a33'))

# body: chubby round
ellipse(380,540,225,255,C('#8a5a33'))
ellipse(380,525,215,245,C('#9c683c'))
# ruffled feather bumps on sides
for bx,by,br in [(168,470,34),(160,545,38),(178,620,34),(592,470,34),(600,545,36)]:
    circle(bx,by,br,C('#9c683c'))
# face disc (cream, heart-ish via two circles + ellipse)
ellipse(380,420,168,150,C('#f7e3bc'))
circle(305,385,88,C('#f7e3bc'))
circle(455,385,88,C('#f7e3bc'))
ellipse(380,470,120,95,C('#f7e3bc'))
# belly
ellipse(380,660,150,150,C('#f3dcb2'))

# feather speckles on forehead / cheeks edge
for sx,sy in [(300,300),(355,282),(415,288),(465,310),(262,345)]:
    ellipse(sx,sy,13,7,C('#c99a5e'))

# eyes: left half-shut (droopy lid), right focused down-right
# right eye (viewer right) - wide, looking at mug
circle(462,405,52,C('#ffffff'))
circle(478,422,27,C('#2b1c12'))
circle(488,410,9,C('#ffffff'))
circle(468,434,4,C('#ffffff'))
# right brow raised in concentration
bezier((415,345),(450,325),(495,325),(512,348),9,C('#6e4423'))
# left eye - half shut
circle(298,405,52,C('#ffffff'))
circle(312,424,24,C('#2b1c12'))
circle(320,414,7,C('#ffffff'))
# droopy eyelid covering top 60%
ellipse(298,378,56,42,C('#c98f52'))
rect(240,378,116,26,C('#c98f52'))
# lid edge line (sleepy curve) + lashes
bezier((244,402),(275,422),(325,422),(354,400),8,C('#6e4423'))
for lx in [262,298,334]:
    thick_line((lx,414),(lx-4,430),6,C('#6e4423'))
# left brow drooping
bezier((250,338),(285,352),(325,352),(350,340),9,C('#6e4423'))

# beak: tiny, slightly open with effort
poly([(380,448),(352,468),(380,492),(408,468)],C('#f59b23'))
poly([(380,472),(362,482),(380,498),(398,482)],C('#e07f14'))

# rosy cheeks
ellipse(252,478,34,20,C('#f2a18e'),170)
ellipse(512,478,34,20,C('#f2a18e'),170)

# ---- apron (green) over belly ----
# straps
thick_line((300,545),(262,640),20,C('#2f7d6b'))
thick_line((460,545),(498,640),20,C('#2f7d6b'))
# apron body trapezoid with rounded bottom
poly([(268,625),(492,625),(522,830),(238,830)],C('#35917c'))
ellipse(380,828,142,34,C('#35917c'))
poly([(268,625),(492,625),(500,700),(260,700)],C('#3ea18a'))
# pocket
rrect(325,672,110,72,14,C('#2a6e5e'))
rrect(325,672,110,22,10,C('#35917c'))
# little heart stitch on pocket (tiny, neat - contrast gag later)
poly(heart_pts(380,712,1.15,0,1.0),C('#ffd98a'))
# neck bow
circle(380,548,14,C('#e8836b'))
poly([(380,548),(338,528),(342,570)],C('#e8836b'))
poly([(380,548),(422,528),(418,570)],C('#e8836b'))

# left wing resting on counter side (draw before counter)
poly(rot_ellipse_pts(195,650,52,115,18),C('#7c4f2a'))
poly(rot_ellipse_pts(200,645,38,95,18),C('#8a5a33'))
for i in range(3):
    bezier((172+i*24,665),(178+i*24,705),(188+i*24,730),(198+i*24,742),6,C('#6e4423'))

# ---- counter (owl behind it) ----
# counter top surface
poly([(0,770),(1024,770),(1024,815),(0,815)],C('#b57a45'))
rect(0,770,1024,10,C('#c98d55'))
# front
vgrad(0,815,1024,209,C('#9a6238'),C('#7c4a26'))
for px in range(0,1024,128):
    rect(px,815,5,209,C('#6e3f1f'))
rect(0,815,1024,8,C('#5f3719'))
# wood grain hints on top
for gx,gy,gw in [(60,792,180),(300,800,150),(880,792,110)]:
    thick_line((gx,gy),(gx+gw,gy),4,C('#9a6238'),140)

# shadow under mug
ellipse(735,985,215,30,C('#4a2c14'),110)

# ---- right wing reaching to pitcher (over counter) ----
poly(rot_ellipse_pts(575,600,115,48,-32),C('#7c4f2a'))
poly(rot_ellipse_pts(580,595,100,38,-32),C('#8a5a33'))
# wing tip feathers gripping
for i in range(3):
    circle(655+i*16,545+i*10,20,C('#8a5a33'))

# ---- steel milk pitcher, tilted, pouring ----
# handle (behind body)
bezier((745,480),(812,470),(822,555),(762,580),16,C('#8d99a6'))
bezier((745,480),(812,470),(822,555),(762,580),8,C('#c3ccd4'))
# body: strongly tilted trapezoid
poly([(632,472),(738,424),(772,574),(658,616)],C('#aeb9c4'))
poly([(632,472),(696,444),(716,598),(658,616)],C('#c9d3dc'))
poly([(716,434),(738,424),(772,574),(742,584)],C('#8d99a6'))
# rim / opening ellipse (tilted)
poly(rot_ellipse_pts(685,448,60,19,-24),C('#e8eef3'))
poly(rot_ellipse_pts(685,448,47,12,-24),C('#ffffff'))
# spout: clear pointed lip aimed down at the mug
poly([(726,428),(806,472),(742,500)],C('#c9d3dc'))
poly([(748,456),(806,472),(756,486)],C('#e3eaf0'))
# highlight stripe
thick_line((664,486),(684,596),12,C('#eef3f7'),200)

# ---- milk stream arcing into mug ----
bezier((800,474),(812,565),(765,655),(745,735),15,C('#ffffff'))
bezier((800,474),(812,565),(765,655),(745,735),6,C('#fff6e0'))
# splash droplets
for dx,dy,dr in [(712,722,7),(772,716,6),(742,700,5)]:
    circle(dx,dy,dr,C('#ffffff'))

# ---- big ceramic mug foreground ----
# handle right
bezier((905,800),(985,795),(990,905),(900,918),34,C('#c94f42'))
bezier((905,800),(985,795),(990,905),(900,918),16,C('#e06555'))
# body
poly([(548,742),(918,742),(892,972),(574,972)],C('#d95d4e'))
ellipse(733,970,160,26,C('#d95d4e'))
poly([(548,742),(640,742),(628,972),(574,972)],C('#e8786a'))
poly([(840,742),(918,742),(892,972),(828,972)],C('#c04a3e'))
# saucer hint
ellipse(733,988,198,20,C('#f3e2c8'))
ellipse(733,983,198,16,C('#fff3dc'))
# mug rim + coffee surface
ellipse(733,742,188,70,C('#f7ead2'))
ellipse(733,742,174,60,C('#6b3a1e'))
ellipse(733,740,162,54,C('#7d4726'))
# crema swirl ring
ellipse(733,742,152,48,C('#9a6238'),90)
ellipse(733,742,140,42,C('#7d4726'))

# THE CROOKED HEART: huge left lobe, tiny right lobe, tilted
# soft shadow offset first
poly(heart_pts(738,754,5.9,-13,0.56),C('#5a2f16'),120)
poly(heart_pts(733,746,5.9,-13,0.56),C('#ffffff'))
# inner cream shading on big lobe
# coffee notch so the two unequal lobes read clearly
poly(rot_ellipse_pts(712,706,20,11,-13),C('#7d4726'))
# a stray milk blob trailing off the tiny lobe (gag detail)
circle(808,714,9,C('#ffffff'))
circle(828,706,6,C('#ffffff'))
thick_line((794,718),(822,708),7,C('#ffffff'))

# steam curls (above mug, left side so stream stays clear)
bezier((862,668),(838,628),(880,602),(856,556),8,C('#ffffff'),130)

# sleepy Zzz drifting from head
draw_z(598,308,16,C('#7a6aa8'),8)
draw_z(648,248,23,C('#7a6aa8'),10)
draw_z(688,182,28,C('#8a7ab8'),11)
# tiny sparkles
for sx,sy in [(150,180),(880,250),(120,640)]:
    polyline([(sx-14,sy),(sx+14,sy)],5,C('#fff3c8'))
    polyline([(sx,sy-14),(sx,sy+14)],5,C('#fff3c8'))


# ---------------- downsample + PNG ----------------
out = bytearray(W*H*3)
for y in range(H):
    r0=(2*y)*SW*3; r1=(2*y+1)*SW*3; o=y*W*3
    for x in range(W):
        i0=r0+x*6; i1=r1+x*6; j=o+x*3
        out[j]  =(buf[i0]+buf[i0+3]+buf[i1]+buf[i1+3])//4
        out[j+1]=(buf[i0+1]+buf[i0+4]+buf[i1+1]+buf[i1+4])//4
        out[j+2]=(buf[i0+2]+buf[i0+5]+buf[i1+2]+buf[i1+5])//4

def chunk(tag,data):
    c=struct.pack('>I',len(data))+tag+data
    return c+struct.pack('>I',zlib.crc32(tag+data)&0xffffffff)

raw=b''.join(b'\x00'+bytes(out[y*W*3:(y+1)*W*3]) for y in range(H))
png=(b'\x89PNG\r\n\x1a\n'
     +chunk(b'IHDR',struct.pack('>IIBBBBB',W,H,8,2,0,0,0))
     +chunk(b'IDAT',zlib.compress(raw,9))
     +chunk(b'IEND',b''))
os.makedirs('/output',exist_ok=True)
with open('/output/entry.png','wb') as f: f.write(png)
os.chmod('/output/entry.png',0o644)
print(f'wrote /output/entry.png {W}x{H} {len(png)} bytes')
