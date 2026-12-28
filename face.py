"""Scale-independent Windows remote face and matching button coordinates."""
from functools import lru_cache
from pathlib import Path
import math
import os
import random
from PIL import Image, ImageDraw, ImageFont, ImageTk, ImageColor
import tkinter as tk

W, H, S = 274, 1000, 3
INK = '#fafafa'
ROCKERS = frozenset(('VOL +','VOL −','CH +','CH −'))
HOLD_MS = 300
POSITIONS = {'POWER':(51,42,52,52), 'SOURCE':(221,42,62,43)}
for i,k in enumerate([*'123456789','TTX/MIX','0','PRE-CH']):
    POSITIONS[k]=(53+84*(i%3),94+49*(i//3),62,41)
for i,k in enumerate(['VOL +','MUTE','CH +','VOL −','CH LIST','CH −']):
    POSITIONS[k]=(53+84*(i%3),302+71*(i//3),62,64 if i%3!=1 else 52)
for i,k in enumerate(['SETTINGS','HOME','GUIDE','E-MANUAL','▲','INFO','◀','OK','▶','RETURN','▼','EXIT']):
    POSITIONS[k]=(53+84*(i%3),450+64*(i//3),65,47)
for i,k in enumerate(['A','B','C','D','P.SIZE','PICTURE','AD/SUBT','STOP','REW','PLAY','PAUSE','FF']):
    POSITIONS[k]=(41+64*(i%4),705+51*(i//4),50,36)

def scale(coords):
    return tuple(round(v*S) for v in coords)

def bounds(x,y,w,h):
    return (x-w/2,y-h/2,x+w/2,y+h/2)

def hit(x,y):
    for k,(cx,cy,w,h) in POSITIONS.items():
        if abs(cx-x)<=w/2+2 and abs(cy-y)<=h/2+2:
            return k

@lru_cache(None)
def font(size,bold):
    return ImageFont.truetype(str(Path(os.environ['WINDIR'])/'Fonts'/('arialbd.ttf' if bold else 'arial.ttf')),round(size*S))

def render(rise=51, depth=0):
    face=Image.new('RGBA',(W*S,H*S))
    d=ImageDraw.Draw(face)
    def rect(box,r,color,outline=None,width=1):
        d.rounded_rectangle(scale(box),round(r*S),color,outline,round(width*S))
    def line(points,width=2,color=INK):
        d.line(scale(points),fill=color,width=round(width*S),joint='curve')
    def poly(points,color=INK):
        d.polygon(scale(points),fill=color)
    def text(x,y,t,size,maxw,bold=True):
        f=font(size,bold)
        a,b,c,e=f.getbbox(t)
        layer=Image.new('RGBA',(c-a+4,e-b+4))
        ImageDraw.Draw(layer).text((2-a,2-b),t,font=f,fill=INK)
        if layer.width>maxw*S:
            layer=layer.resize((int(maxw*S),layer.height),Image.Resampling.LANCZOS)
        face.alpha_composite(layer,(round(x*S-layer.width/2),round(y*S-layer.height/2)))
    def panel(x,y,w,h,r,base,rise):
        mask=Image.new('L',(w*S,h*S))
        ImageDraw.Draw(mask).rounded_rectangle((0,0,w*S-1,h*S-1),r*S,255)
        rgb=ImageColor.getrgb(base)
        tile=Image.new('RGB',mask.size)
        brush=ImageDraw.Draw(tile)
        rng=random.Random(22)
        for j in range(w*S):
            u=j/(w*S)
            light=rise*(.42+.45*math.sin(math.pi*u)-u*.42)+rng.uniform(-3,3)
            brush.line((j,0,j,h*S),tuple(min(255,max(0,int(ch+light))) for ch in rgb))
        face.paste(tile,scale((x-w/2,y-h/2)),mask)

    rect((0,0,274,1000),39,'#07080b')
    rect((3,2,271,995),37,'#45464a')
    rect((5,4,270,995),36,'#111215')
    panel(137,497,258,984,32,'#111215',35)
    rect((9,6,265,989),32,None,'#37383b')
    colors={'POWER':'#cb0806','A':'#c6281e','B':'#009675','C':'#eeab00','D':'#174bb4'}

    def key(k,x,y,w,h):
        r=26 if k=='POWER' else 6
        rect(bounds(x,y+1,w+5,h+6),r+3,'#0a0a0d','#515157')
        rect(bounds(x,y+1,w,h+1),r,'#131318')
        y+=depth
        panel(x,y-1,w,h-2,r,colors.get(k,'#26262c'),rise)
        rect(bounds(x,y-1,w,h-2),r,None,'#19191c')
        if k!='POWER':
            line((x-w/2+6,y-h/2+1,x+w/2-6,y-h/2+1),.8,'#929297')
        if k in ('▲','▼','▶','◀'):
            sign=1 if k in ('▲','◀') else -1
            if k in ('▲','▼'):
                for side in (-1,1):
                    a=x+side*w/2
                    poly((a,y-22*sign,a-side*7,y-22*sign,a,y+21*sign),'#101013')
            else:
                for side in (-1,1):
                    a=y+side*h/2
                    poly((x-32*sign,a,x-32*sign,a-side*7,x+32*sign,a),'#101013')
    for k,(x,y,w,h) in POSITIONS.items():
        if not k.startswith(('VOL ','CH +','CH −')):
            key(k,x,y,w,h)
    for x,t in [(53,'VOL'),(221,'CH')]:
        key(t,x,338,62,134)
        text(x,337,t,27,51,False)
        for side in (-1,1):
            for j in (-1,0,1):
                rect(bounds(x+side*37,337+9*j,4,4),2,'#090a0d','#535357',.6)
    # Draw the printed legends on a separate layer only when they move.
    if depth:
        shell=face
        face=Image.new('RGBA',shell.size)
        d=ImageDraw.Draw(face)
    line((37,296,69,296),4)
    line((53,280,53,312),4)
    line((37,379,69,379),4)
    for y,sg in [(296,1),(379,-1)]:
        line((201,y+8*sg,221,y-10*sg,241,y+8*sg),4)
        rect(bounds(221,y+22*sg,19,11),1,None,INK,1.3)
        text(221,y+22*sg,'P',9,9)
    d.arc(scale(bounds(51,43,29,29)),303,597,fill=INK,width=4*S)
    line((51,23,51,42),4)

    def page(x,y):
        rect(bounds(x,y,19,13),2,None,INK,1.4)
        for dy in [-3,0,3]:
            line((x-6,y+dy,x+6,y+dy),1)
    for k,(x,y,w,h) in POSITIONS.items():
        if k.isdigit():
            text(x,y,k,32,28)
        elif k in ('A','B','C','D'):
            text(x,y,k,21,24)
        elif k in ('SOURCE','TTX/MIX','PRE-CH','SETTINGS','E-MANUAL','INFO','RETURN','EXIT'):
            text(x,y+9,k,14,55)
            if k=='RETURN':
                d.arc(scale(bounds(x-11,y-10,15,14)),120,420,fill=INK,width=5)
                poly((x-21,y-10,x-14,y-11,x-16,y-5))
                page(x+11,y-10)
            elif k in ('SOURCE','TTX/MIX','EXIT'):
                page(x+13,y-10)
                rect(bounds(x-12,y-10,19,13),1,None,INK,1.3)
                line((x-24,y-10,x-8,y-10,x-12,y-14),1.6)
            elif k=='INFO':
                text(x-14,y-10,'i',16,6)
                page(x+5,y-10)
            else:
                page(x,y-10)
        elif k=='MUTE':
            text(x,y-13,k,15,47)
            line((x-10,y+5,x-6,y+5,x+1,y,x+1,y+18,x-6,y+13,x-10,y+13,x-10,y+5),1.7)
            line((x-12,y-1,x+11,y+19),2)
        elif k=='CH LIST':
            page(x,y-16)
            text(x,y-1,'CH',15,30)
            text(x,y+14,'LIST',15,44)
        elif k=='GUIDE':
            text(x,y,k,16,51)
        elif k=='HOME':
            line((120,451,137,436,154,451,151,451,151,463,140,463,140,451,134,451,134,463,123,463,123,451,120,451),2.6)
        elif k=='OK':
            rect(bounds(x,y,28,21),1,None,INK,2)
            line((x+15,y-12,x+1,y+2,x+1,y-5),2)
            line((x+1,y+2,x+8,y+2),2)
        elif k in ('▲','▼'):
            s=1 if k=='▲' else -1
            poly((x,y-12*s,x-14,y+8*s,x+14,y+8*s))
        elif k in ('▶','◀','PLAY','REW','FF'):
            s=1 if k in ('▶','PLAY','FF') else -1
            for dx in ([-6,6] if k in ('FF','REW') else [0]):
                a=6 if dx else 10
                poly((x+dx-a*s,y-10,x+dx-a*s,y+10,x+dx+a*s,y))
        elif k in ('P.SIZE','PICTURE','AD/SUBT'):
            text(x,y,k,14,42)
        elif k=='STOP':
            rect(bounds(x,y,15,15),0,INK)
        elif k=='PAUSE':
            for dx in (-5,5):
                rect(bounds(x+dx,y,6,16),0,INK)
    if depth:
        shell.alpha_composite(face,(0,depth*S))
        face=shell
    text(79,849,'BN59-01303A',14,102)
    text(137,907,'SAMSUNG',34,177)
    return face


@lru_cache(maxsize=3)
def surface(state):
    # Same brightness and travel as the Control and Record buttons.
    rise,depth={'idle':(51,0),'hover':(76,0),'pressed':(27,2)}[state]
    return render(rise,depth)


def key_patch(key,state,size):
    """Sample just the active key on the same pixel grid as the handset."""
    x,y,w,h=POSITIONS[key]
    sx,sy=size[0]/W,size[1]/H
    left,top,right,bottom=bounds(x,y,w+4,h+4)
    a,b,c,d=round(left*sx),round(top*sy),round(right*sx),round(bottom*sy)
    box=(a*S/sx,b*S/sy,c*S/sx,d*S/sy)
    def sample(mode):
        return surface(mode).resize((c-a,d-b),Image.Resampling.LANCZOS,box=box)
    patch=sample(state)
    if key in ROCKERS:
        # Let the light fall off towards the fixed centre of the rocker.
        mask=Image.new('L',(1,d-b))
        direction=1 if key.endswith('+') else -1
        mask.putdata([round(255*min(1,max(0,direction*(337-(b+i)/sy)/24)))
                      for i in range(d-b)])
        patch=Image.composite(patch,sample('idle'),mask.resize(patch.size))
    return a,b,patch


class Handset(tk.Canvas):
    def __init__(self,parent,command,bg,hold=None):
        super().__init__(parent,bg=bg,highlightthickness=0,width=280,height=540)
        self.command=command
        self.hold=hold
        self.hold_timer=None
        self.stop_hold=None
        self.original=surface('idle')
        # Build the shared textures before the first pointer event.
        surface('hover')
        surface('pressed')
        self.patches={}
        self.bind('<Enter>',self.motion)
        self.selected=self.hover=self.down=None
        self.ratio=0
        self.bind('<Configure>',self.resize)
        self.bind('<Motion>',self.motion)
        self.bind('<Leave>',self.leave)
        self.bind('<ButtonPress-1>',self.press)
        self.bind('<ButtonRelease-1>',self.release)
        self.bind('<Unmap>',self.cancel_press)
        self.bind('<Destroy>',self.cancel_press)
        self.winfo_toplevel().bind('<FocusOut>',self.lost_focus,add='+')

    def lost_focus(self,event):
        if event.widget.winfo_toplevel() is self.winfo_toplevel():
            self.cancel_press()

    def cancel_press(self,event=None):
        self.end_hold(False)
        self.down=None
        if self.winfo_exists():
            self.paint()

    def begin_hold(self):
        self.hold_timer=None
        if self.down and self.down==self.hover:
            # False means the previous transmission is still finishing.
            # None leaves the ordinary click path active (e.g. learning).
            self.stop_hold=self.hold(self.down)
            if self.stop_hold is False:
                self.hold_timer=self.after(60,self.begin_hold)

    def end_hold(self,released):
        if self.hold_timer is not None:
            self.after_cancel(self.hold_timer)
            self.hold_timer=None
        stop,self.stop_hold=self.stop_hold,None
        if stop:
            stop(released)

    def resize(self,event):
        if self.down:
            self.cancel_press()
        self.ratio=min(event.width/W,event.height/H)
        self.left=(event.width-W*self.ratio)/2
        self.top=(event.height-H*self.ratio)/2
        size=tuple(max(1,round(n*self.ratio)) for n in (W,H))
        self.patches.clear()
        self.size=size
        self.photo=ImageTk.PhotoImage(self.original.resize(size,Image.Resampling.LANCZOS))
        self.delete('all')
        self.base=self.create_image(self.left,self.top,image=self.photo,anchor='nw')
        self.effect=self.create_image(0,0,anchor='nw',state='hidden')
        self.paint()
        self.highlight(self.selected)

    def locate(self,e):
        if self.ratio:
            return hit((e.x-self.left)/self.ratio,(e.y-self.top)/self.ratio)

    def paint(self):
        if not self.ratio:
            return
        key=self.hover
        if key is None or (self.down and key!=self.down):
            self.itemconfigure(self.effect,state='hidden')
            return
        mode='pressed' if self.down else 'hover'
        if (key,mode) not in self.patches:
            a,b,patch=key_patch(key,mode,self.size)
            self.patches[key,mode]=(a,b,ImageTk.PhotoImage(patch))
        a,b,image=self.patches[key,mode]
        left,top,_,_=self.bbox(self.base)
        self.coords(self.effect,left+a,top+b)
        self.itemconfigure(self.effect,image=image,state='normal')

    def motion(self,e):
        k=self.locate(e)
        if k!=self.hover:
            self.hover=k
            if self.down in ROCKERS and self.down!=k:
                self.cancel_press()
            self.config(cursor='hand2' if k else '')
            self.paint()

    def leave(self,e):
        self.hover=None
        if self.down in ROCKERS:
            self.cancel_press()
        self.config(cursor='')
        self.paint()

    def press(self,e):
        self.end_hold(False)
        self.hover=self.down=self.locate(e)
        if self.hold and self.down in ROCKERS:
            self.hold_timer=self.after(HOLD_MS,self.begin_hold)
        self.paint()

    def release(self,e):
        k=self.down
        self.down=None
        self.hover=self.locate(e)
        self.paint()
        held=self.stop_hold is not None
        self.end_hold(k==self.hover)
        if k and k==self.hover and not held:
            self.command(k)

    def highlight(self,selected):
        self.selected=selected
        self.delete('ring')
        if not self.ratio:
            return
        if selected:
            k,color=selected,'#63e6bf'
            x,y,w,h=POSITIONS[k]
            a,b,c,d=bounds(x,y,w+3,h+3)
            if k=='POWER':
                self.create_oval(self.left+a*self.ratio,self.top+b*self.ratio,
                                 self.left+c*self.ratio,self.top+d*self.ratio,
                                 outline=color,width=1.5,tags='ring')
                return
            r=7
            pts=[a+r,b,c-r,b,c,b,c,b+r,c,d-r,c,d,c-r,d,a+r,d,a,d,a,d-r,a,b+r,a,b,a+r,b]
            self.create_polygon(*[v*self.ratio+(self.left if i%2==0 else self.top)
                                  for i,v in enumerate(pts)],smooth=True,fill='',
                                outline=color,width=1.5,tags='ring')
