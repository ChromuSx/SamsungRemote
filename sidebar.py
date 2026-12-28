"""Companion panel with the same brushed ABS and keys as the handset."""
from collections import deque
from functools import lru_cache
import math
import random
from time import strftime
import tkinter as tk
from PIL import Image, ImageColor, ImageDraw, ImageTk

W = 290
INK = '#fafafa'
DIM = '#c1c2c6'
SCREEN = '#101113'
S = 3


def px(*values):
    return tuple(round(x*S) for x in values)


@lru_cache(maxsize=24)
def finish(width, base, rise):
    rng = random.Random(22)
    rgb = ImageColor.getrgb(base)
    strip = Image.new('RGB',(width*S,1))
    for j in range(strip.width):
        u = j/strip.width
        light = rise*(.42+.45*math.sin(math.pi*u)-u*.42)+rng.uniform(-3,3)
        strip.putpixel((j,0),tuple(min(255,max(0,int(ch+light))) for ch in rgb))
    return strip


def plastic(im,x,y,w,h,r,base,rise):
    mask = Image.new('L',px(w,h))
    ImageDraw.Draw(mask).rounded_rectangle((0,0,w*S-1,h*S-1),r*S,255)
    im.paste(finish(w,base,rise).resize(mask.size,Image.Resampling.NEAREST),px(x,y),mask)


def shell(height,background):
    im = Image.new('RGB',px(W,height),background)
    d = ImageDraw.Draw(im)
    for x,y,b,r,color in [(0,0,0,39,'#07080b'),(3,2,5,37,'#45464a'),(5,4,5,36,'#111215')]:
        d.rounded_rectangle(px(x,y,W-x,height-b),r*S,color)
    plastic(im,8,5,W-16,height-16,32,'#111215',35)
    d.rounded_rectangle(px(9,6,W-9,height-11),32*S,outline='#37383b',width=S)
    return im.resize((W,height),Image.Resampling.LANCZOS)


def key_image(back,kind,lit,hover,down):
    w,h = back.size
    im = back.resize(px(w,h))
    d = ImageDraw.Draw(im)
    red = kind=='power'
    size = 94 if red else w-8
    height = size if red else h-9
    x,y = (w-size)//2,(h-height)//2
    r = size//2 if red else 6
    d.rounded_rectangle(px(x-3,y-2,x+size+3,y+height+4),(r+3)*S,
                        '#0a0a0d','#515157',S)
    d.rounded_rectangle(px(x,y,x+size,y+height+2),r*S,'#131318')
    y += 1 if down else -1
    base = '#cb0806' if red else '#26262c'
    plastic(im,x,y,size,height,r,base,27 if down else 76 if hover else 51)
    d.rounded_rectangle(px(x,y,x+size,y+height),r*S,outline='#19191c',width=S)
    if red:
        cx,cy = w/2,y+height/2
        d.arc(px(cx-24,cy-22,cx+24,cy+26),303,597,fill=INK,width=6*S)
        d.line(px(cx,cy-29,cx,cy+2),INK,6*S)
    else:
        d.line(px(x+6,y+1,x+size-6,y+1),'#929297',2)
        if lit:
            d.rounded_rectangle(px(w/2-12,y+5,w/2+12,y+8),S,'#ff453b')
    return im.resize((w,h),Image.Resampling.LANCZOS)


class Button(tk.Button):
    def __init__(self,parent,text,command,width,height,kind='button'):
        super().__init__(parent,text=text,command=command,font=('Arial',-13,'bold'),
                         bd=0,highlightthickness=0,relief='flat',overrelief='flat',
                         bg=SCREEN,activebackground=SCREEN,compound='center',
                         fg=INK,activeforeground=INK,disabledforeground='#b3b3b8',
                         padx=0,pady=0)
        self.kind=kind
        self.w,self.h=width,height
        self.hover=False
        self.images={}
        self.bind('<Enter>',lambda e:self.paint(True))
        self.bind('<Leave>',lambda e:self.paint(False,False))
        self.bind('<FocusIn>',lambda e:self.paint(True))
        self.bind('<FocusOut>',lambda e:self.paint(False,False))
        self.bind('<ButtonPress-1>',lambda e:self.paint(True,True))
        self.bind('<ButtonRelease-1>',lambda e:self.paint(True,False))

    def show(self,x,y,enabled=True,lit=False):
        self.place(x=x,y=y,width=self.w,height=self.h)
        self.config(state='normal' if enabled else 'disabled',cursor='hand2' if enabled else '')
        self.back=self.master.surface.crop((x,y,x+self.w,y+self.h))
        self.lit=lit
        self.images.clear()
        self.paint(self.hover,False)

    def paint(self,hover,down=False):
        self.hover=hover
        state=(hover and self['state']!='disabled',down and self['state']!='disabled')
        if state not in self.images:
            self.images[state]=ImageTk.PhotoImage(key_image(self.back,self.kind,self.lit,*state))
        self.config(image=self.images[state])


class Sidebar(tk.Canvas):
    def __init__(self,parent,app,keys,has_off):
        super().__init__(parent,bg=parent['bg'],width=W,highlightthickness=0,bd=0)
        self.app=app
        self.keys=keys
        self.has_off=has_off
        self.history=deque(maxlen=3)
        self.message=''
        self.level='normal'
        self.height=0
        self.tabs=[Button(self,name,lambda mode=bool(i):self.switch(mode),122,51)
                   for i,name in enumerate(('CONTROLLO','REGISTRA'))]
        if has_off:
            self.power=Button(self,'',app.send_off,106,106,'power')
        self.primary=Button(self,'',app.start,250,49)
        self.secondary=Button(self,'',app.secondary,250,49)
        self.status=tk.Label(self,bg=SCREEN,justify='center',wraplength=218,
                             font=('Arial',-14),bd=0,padx=0,pady=0)
        self.recent=tk.Frame(self,bg=SCREEN)
        self.rows=[]
        for i in range(3):
            row=[]
            for side in ('w','e'):
                item=tk.Label(self.recent,bg=SCREEN,fg=INK if side=='w' else DIM,
                              font=('Consolas',-14),anchor=side,bd=0,padx=0,pady=0)
                item.place(x=0 if side=='w' else 150,y=i*25,width=150 if side=='w' else 68,height=23)
                row.append(item)
            self.rows.append(row)
        self.bind('<Configure>',self.resize)

    def switch(self,learning):
        if self.app.learning!=learning:
            self.app.toggle()

    def sent(self,name):
        self.history.appendleft((name,strftime('%H:%M:%S')))

    def resize(self,event):
        if event.height!=self.height and event.height>100:
            self.height=event.height
            self.surface=shell(self.height,self['bg'])
            self.skin=ImageTk.PhotoImage(self.surface)
            self.delete('shell')
            self.create_image(0,0,image=self.skin,anchor='nw',tags='shell')
            self.update_view(self.message,self.level)

    def print_at(self,x,y,text,size=14,color=INK,anchor='center',bold=True):
        self.create_text(x,y,text=text,font=('Arial',-size,'bold' if bold else 'normal'),
                         fill=color,anchor=anchor,tags='ink')

    def display(self,top,bottom):
        for inset,tone in [(0,'#55565a'),(1,'#08080a'),(4,'#292a2d'),(5,SCREEN)]:
            x,y=21+inset,top+inset
            right,base=W-x,bottom-inset
            self.create_polygon(x+7,y,right-7,y,right,y,right,y+7,right,base-7,
                                right,base,right-7,base,x+7,base,x,base,x,base-7,
                                x,y+7,x,y,smooth=True,fill=tone,tags='ink')

    def update_view(self,message,level):
        self.level,self.message=level,message
        h=self.height
        if not h:
            return
        self.delete('ink')
        a=self.app
        compact=h<720
        locked=a.busy or bool(a.pending)
        head=46 if compact else 64
        self.print_at(145,head,'SAMSUNG',27)
        self.print_at(145,head+24,'BN59-01303A',13,DIM)
        for i,t in enumerate(self.tabs):
            t.show(21+126*i,head+48,not locked,i==a.learning)
        start=head+106
        bottom=h-106
        if not compact:
            self.display(bottom-130,bottom)
            self.print_at(36,bottom-108,'ULTIMI INVII',12,DIM,'w')
            self.create_line(36,bottom-94,254,bottom-94,fill='#39393e',tags='ink')
            self.recent.place(x=36,y=bottom-87,width=218,height=75)
            for i,(key,stamp) in enumerate(self.rows):
                name,when=self.history[i] if i<len(self.history) else ('','')
                key.config(text=name or ('Nessun invio' if i==0 else ''),fg=INK if name else DIM)
                stamp.config(text=when)
            bottom-=148
        else:
            self.recent.place_forget()
        for tab in (self.primary,self.secondary):
            tab.place_forget()
        if self.has_off:
            self.power.place_forget()
        mid=(start+bottom)//2
        if a.learning:
            self.print_at(145,start+20,'TASTO SELEZIONATO',12,DIM)
            self.print_at(145,start+50,a.key,25)
            self.print_at(145,start+73,'Già registrato' if a.key in a.codes else 'Da registrare',14,DIM,bold=False)
            sending=a.busy and a.sending
            self.primary.config(text='Salva e continua' if a.pending else 'Invio…' if sending
                                else 'Annulla' if a.busy else 'Avvia registrazione')
            self.primary.show(20,bottom-102,not sending,True)
            self.secondary.config(text='Scarta e riprova' if a.pending else 'Salta tasto')
            self.secondary.show(20,bottom-49,not a.busy)
            line=mid-8
            hint='Scegli un tasto e avvia la registrazione. Attendi il via prima di premere il tasto fisico.'
        elif self.has_off:
            cy=start+(bottom-start-100)//2-10
            self.power.show(92,cy-53,not locked)
            for x in (67,223):
                for y in (cy-10,cy,cy+10):
                    self.create_oval(x-2,y-2,x+2,y+2,fill='#070708',outline='#56565a',tags='ink')
            self.print_at(145,cy+74,'SPEGNI TV',17)
            line=bottom-48
            hint='Premi un tasto sul telecomando per inviare il segnale.'
        else:
            line=mid
            hint='Premi un tasto sul telecomando per inviare il segnale.'
        radius=35 if a.learning and bottom-start<300 else 43
        self.display(line-radius,line+radius)
        self.status.config(text=message or hint,fg={'error':'#ff8583','warning':'#ffd083'}.get(level,INK))
        self.status.place(x=36,y=line-radius+7,width=218,height=2*radius-14)
        self.print_at(28,h-68,'TASTI REGISTRATI',13,DIM,'w')
        self.print_at(262,h-68,f'{len(a.codes)} / {len(self.keys)}',15,INK,'e')
        self.create_rectangle(26,h-51,264,h-37,fill='#0a0a0b',outline='#4a4b4c',tags='ink')
        step=232/len(self.keys)
        for i,k in enumerate(self.keys):
            self.create_rectangle(29+round(i*step),h-48,28+round((i+1)*step),h-40,
                                  width=0,fill='#e3e3e5' if k in a.codes else '#37373b',tags='ink')
