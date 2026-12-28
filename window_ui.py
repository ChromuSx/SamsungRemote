"""Native Windows caption and collapsible remote layout."""
import ctypes
from ctypes import wintypes
import json
from pathlib import Path
import sys
import tkinter as tk
from PIL import Image, ImageDraw, ImageTk
from face import W, H

TITLE = 'Samsung Remote'


def dark_caption(root):
    if sys.platform != 'win32':
        return
    # Tk exposes a child HWND. DWM paints the caption on its outer frame.
    hwnd = ctypes.c_void_p(int(root.frame(), 0))
    set_attribute = ctypes.windll.dwmapi.DwmSetWindowAttribute
    # Windows COLORREF uses BGR. Older versions ignore unsupported colors.
    for attr, value in ((20, 1), (34, 0x343233), (35, 0x191410), (36, 0xFAFAFA)):
        data = ctypes.c_uint32(value)
        set_attribute(hwnd, attr, ctypes.byref(data), ctypes.sizeof(data))


def fit_to_monitor(root, position=None):
    """Keep the side handle accessible when expanding at the right edge."""
    if sys.platform != 'win32' or root.state() != 'normal':
        return

    class MonitorInfo(ctypes.Structure):
        _fields_ = [('size',wintypes.DWORD),('bounds',wintypes.RECT),
                    ('work',wintypes.RECT),('flags',wintypes.DWORD)]

    user = ctypes.windll.user32
    hwnd = wintypes.HWND(int(root.frame(),0))
    if position is not None:
        # Absolute desktop coordinates also work to the left of the primary screen.
        user.SetWindowPos(hwnd,None,*position,0,0,0x0015)
    rect = wintypes.RECT()
    info = MonitorInfo()
    info.size = ctypes.sizeof(info)
    monitor_for = user.MonitorFromWindow
    monitor_for.restype = wintypes.HANDLE
    monitor = wintypes.HANDLE(monitor_for(hwnd,2))
    if user.GetMonitorInfoW(monitor,ctypes.byref(info)) and user.GetWindowRect(hwnd,ctypes.byref(rect)):
        # Win32 includes invisible resize borders in GetWindowRect. Keep an
        # exact position when only those borders extend beyond the work area.
        margin = user.GetSystemMetrics(33) + user.GetSystemMetrics(92)
        if (rect.left >= info.work.left-margin and rect.top >= info.work.top
                and rect.right <= info.work.right+margin
                and rect.bottom <= info.work.bottom+margin):
            return
        width = min(rect.right-rect.left,info.work.right-info.work.left)
        height = min(rect.bottom-rect.top,info.work.bottom-info.work.top)
        x = max(info.work.left,min(rect.left,info.work.right-width))
        y = max(info.work.top,min(rect.top,info.work.bottom-height))
        if (x,y,width,height) != (rect.left,rect.top,rect.right-rect.left,rect.bottom-rect.top):
            user.SetWindowPos(hwnd,None,x,y,width,height,0x0014)


def power_icon():
    im = Image.new('RGBA', (128,128))
    draw = ImageDraw.Draw(im)
    draw.ellipse((2,2,125,125), '#e51b17')
    draw.arc((25,28,102,105), 303, 597, fill='white', width=11)
    draw.line((64,17,64,69),fill='white',width=11)
    return [ImageTk.PhotoImage(im.resize((n,n),Image.Resampling.LANCZOS))
            for n in (16,32,48,64)]


class Window:
    def __init__(self, app):
        self.app = app
        self.root = root = app.root
        self.compact = False
        self.restore_learning = False
        self.icons = power_icon()
        root.iconphoto(False,*self.icons)
        root.title(TITLE)
        root.bind('<Map>',self.on_map,add='+')
        root.bind('<Control-b>',self.toggle,add='+')
        root.bind('<Control-B>',self.toggle,add='+')
        app.pad.bind('<Button-3>',self.toggle,add='+')
        self.handle = tk.Button(root, text='‹', command=self.toggle,
            font=('Arial',-25,'bold'), fg='#e1e1e2', bg='#2d2e33',
            activebackground='#494a50', activeforeground='white',
            relief='flat',bd=0,highlightthickness=0,padx=0,pady=0,cursor='hand2')
        self.handle.place(relx=1,rely=.5,anchor='e',width=19,height=60)
        self.handle.lift()
        self.show_panel()
        root.geometry(f'620x{min(1024,root.winfo_screenheight()-90)}')

    def on_map(self,event):
        if event.widget is self.root:
            dark_caption(self.root)

    def show_panel(self):
        self.root.minsize(520,555)
        self.app.pad.pack_configure(padx=12)
        self.app.sidebar.pack(before=self.app.pad,side='right',fill='y',padx=(0,20),pady=12)

    def hide_panel(self):
        self.restore_learning = self.app.learning
        self.app.learning = False
        self.app.sidebar.pack_forget()
        self.app.pad.pack_configure(padx=(12,24))
        self.root.minsize(222,555)
        self.root.title('Samsung')
        self.handle.configure(text='›')

    def remember(self, path):
        """Install persistence only for the main application, never for previews."""
        self.path = Path(path)
        root = self.root
        self.old_width = 620
        self.was_maximized = False
        self.normal = None
        self.maximized = False
        try:
            state = json.loads(self.path.read_text(encoding='utf8'))
            x,y,w,h,expanded = (state[k] for k in ('x','y','width','height','expanded_width'))
            if not all(type(v) is int and abs(v)<=100000 for v in (x,y,w,h,expanded)):
                raise ValueError
            if not all(type(state[k]) is bool for k in ('compact','maximized','expanded_maximized')):
                raise ValueError
            if min(w,h,expanded)<1 or max(w,h,expanded)>16384:
                raise ValueError
        except (OSError,ValueError,TypeError,KeyError):
            state = None
        if state:
            self.compact = state['compact']
            if self.compact:
                self.hide_panel()
            self.old_width = max(520,expanded)
            self.was_maximized = state['expanded_maximized']
            root.geometry(f'{w}x{h}')
            self.app.refresh()
        root.update_idletasks()
        if state:
            fit_to_monitor(root,(x,y))
            root.update_idletasks()
        self.track()
        root.bind('<Configure>',self.track,add='+')
        root.protocol('WM_DELETE_WINDOW',self.close)
        if state and state['maximized']:
            root.state('zoomed')

    def track(self,event=None):
        root = self.root
        if event is not None and event.widget is not root:
            return
        mode = root.state()
        if mode=='normal' and root.winfo_width()>1:
            self.normal = dict(x=root.winfo_x(), y=root.winfo_y(),
                               width=root.winfo_width(), height=root.winfo_height())
            self.maximized = False
        elif mode=='zoomed':
            self.maximized = True

    def close(self):
        self.app.pad.cancel_press()
        self.track()
        if self.normal:
            state = dict(self.normal, compact=self.compact, maximized=self.maximized,
                         expanded_width=self.old_width if self.compact else self.normal['width'],
                         expanded_maximized=self.was_maximized if self.compact else False)
            tmp = self.path.with_suffix('.tmp')
            try:
                tmp.write_text(json.dumps(state,indent=2),encoding='utf8')
                tmp.replace(self.path)
            except OSError as exc:
                from tkinter import messagebox
                messagebox.showwarning(TITLE,f'Impossibile salvare la posizione della finestra. {exc}')
        self.root.after_cancel(self.app.poll_id)
        self.root.destroy()

    def toggle(self,event=None):
        a,root = self.app,self.root
        if a.pending or (a.busy and not a.sending):
            root.bell()
            return 'break'
        if not self.compact:
            self.was_maximized = root.state()=='zoomed'
            if self.was_maximized:
                root.state('normal')
                root.update_idletasks()
            self.old_width = root.winfo_width()
            self.hide_panel()
            # Measure the restored layout even before the next canvas resize.
            available = self.old_width - a.sidebar.winfo_reqwidth() - 20 - 24
            rendered = min(available, (root.winfo_height()-24)*W/H)
            width = max(222, round(rendered)+36)
            root.geometry(f'{width}x{root.winfo_height()}')
        else:
            self.show_panel()
            if root.state()!='zoomed':
                root.geometry(f'{self.old_width}x{root.winfo_height()}')
                if self.was_maximized:
                    root.state('zoomed')
            a.learning = self.restore_learning
            root.title(TITLE)
            root.after_idle(lambda:fit_to_monitor(root))
            self.handle.configure(text='‹')
        self.compact = not self.compact
        a.refresh()
        return 'break'
