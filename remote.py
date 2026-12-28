import base64
import json
import sys
from ipaddress import IPv4Address
import queue
import threading
import time
import tkinter as tk
from tkinter import messagebox, simpledialog
from pathlib import Path
import broadlink
from sidebar import Sidebar
from window_ui import Window, identify_app
from face import Handset, POSITIONS, ROCKERS
from broadlink.exceptions import StorageError, ReadError

def data_directory():
    # The temporary PyInstaller extraction directory only contains resources.
    return Path(sys.executable if getattr(sys,'frozen',False) else __file__).resolve().parent


ROOT = data_directory()
DB = ROOT / 'signals.json'
KEYS = list(POSITIONS)
BG = '#101419'


def decode(value):
    data = base64.b64decode(value, validate=True)
    if data[:1] != b'&' or not 8 <= int.from_bytes(data[2:4], 'little') <= len(data)-4:
        raise ValueError('Segnale IR incompleto. Riprova.')
    return data


def save(mapping, key, value, path=DB):
    decode(value)
    updated = {**mapping, key:value}
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(updated, indent=2, ensure_ascii=False), encoding='utf8')
    tmp.replace(path)
    mapping.update(updated)


def connect():
    device = broadlink.hello((ROOT/'host.txt').read_text().strip(), timeout=4)
    if not device.auth():
        raise RuntimeError('Autenticazione BroadLink fallita.')
    return device


def capture(device, cancel, events):
    if cancel.is_set():
        return
    device.enter_learning()
    if cancel.is_set():
        return
    events.put(('ready', None))
    deadline = time.monotonic() + 25
    while time.monotonic() < deadline and not cancel.wait(.45):
        try:
            packet = device.check_data()
        except (StorageError, ReadError):
            continue
        if packet:
            value = base64.b64encode(packet).decode()
            decode(value)
            return value
    if not cancel.is_set():
        raise TimeoutError('Tempo scaduto. Avvicina il telecomando e riprova.')


class Repeat:
    """One physical hold. Never enqueue IR commands ahead of the pointer."""
    def __init__(self,interval):
        self.interval=interval
        self.ui_alive=threading.Event()
        self.stopped=threading.Event()
        self.aborted=threading.Event()

    def stop(self,released):
        if not released:
            self.aborted.set()
        self.stopped.set()

    def send(self,device,packet):
        # A release during authentication still counts as a single click.
        if self.aborted.is_set():
            return False
        # The BroadLink library retries after 1 s. Avoid replaying an
        # unacknowledged volume command once the button has been released.
        device.timeout=.9
        while True:
            self.ui_alive.clear()
            started=time.monotonic()
            device.send_data(packet)
            delay=max(.05,self.interval-(time.monotonic()-started))
            if self.stopped.wait(delay) or not self.ui_alive.is_set():
                return True


class Remote:
    def __init__(self, root):
        self.root = root
        root.configure(bg=BG)
        self.codes = json.loads(DB.read_text('utf8')) if DB.exists() else {}
        for key,value in self.codes.items():
            if key not in KEYS:
                raise ValueError('Tasto sconosciuto nel file dei segnali.')
            decode(value)
        self.busy = False
        self.repeat = None
        self.cancel = threading.Event()
        self.events = queue.Queue()
        self.learning = len(self.codes) < len(KEYS)
        self.key = self.next_key()
        self.pending = None
        self.buttons = POSITIONS
        self.pad = Handset(root,self.press,BG,self.hold)
        self.pad.pack(side='left',fill='both',expand=True,padx=12,pady=12)
        self.sidebar = Sidebar(root,self,KEYS,(ROOT/'off.b64').exists())
        self.window = Window(self)
        self.refresh()
        self.poll_id = root.after(100,self.poll)

    def next_key(self):
        return next((k for k in KEYS if k not in self.codes),KEYS[0])

    def refresh(self,message='',level='normal'):
        if self.window.compact and level in ('error','warning'):
            self.window.toggle()
        self.pad.highlight(self.key if self.learning else None)
        self.sidebar.update_view(message,level)

    def toggle(self):
        if not self.busy and not self.pending:
            self.learning = not self.learning
            self.refresh()

    def press(self,k):
        if self.busy or self.pending:
            return
        self.key = k
        if self.learning:
            self.refresh()
        elif k in self.codes:
            self.run(self.codes[k],k)
        else:
            self.refresh(f'{k} non ancora registrato.', 'warning')

    def hold(self,k):
        if k not in ROCKERS or self.learning or self.pending or k not in self.codes:
            return None
        if self.busy:
            return False
        self.key=k
        repeat=Repeat(.32 if k.startswith('VOL') else .48)
        self.run(self.codes[k],k,repeat)
        return repeat.stop

    def send_off(self):
        if not self.busy and not self.pending:
            self.run((ROOT/'off.b64').read_text().strip(),'OFF')

    def secondary(self):
        if self.busy:
            return
        if self.pending:
            self.pending = None
            self.start()
        else:
            idx = KEYS.index(self.key)+1
            self.key = next((k for k in KEYS[idx:]+KEYS[:idx] if k not in self.codes),KEYS[idx%len(KEYS)])
            self.refresh()

    def start(self):
        if self.busy:
            self.cancel.set()
            return
        if not self.pending:
            self.run()
            return
        if self.key in self.codes and not messagebox.askyesno('Sostituzione',f'Sostituire {self.key}?'):
            return
        try:
            save(self.codes,self.key,self.pending)
        except OSError as e:
            self.refresh(f'Errore di salvataggio. {e}', 'error')
            return
        self.pending = None
        self.key = self.next_key()
        self.learning = len(self.codes)<len(KEYS)
        self.refresh('Salvato. Avvia il prossimo tasto.' if self.learning else 'Tutti i tasti salvati.')

    def run(self,value=None,name='',repeat=None):
        self.busy = True
        self.sending = value is not None
        self.repeat = repeat
        self.cancel.clear()
        self.refresh(f'{name} · Tieni premuto per ripetere' if repeat else 'Connessione al BroadLink…')
        def worker():
            try:
                device = connect()
                if value is not None:
                    packet=decode(value)
                    if repeat is None:
                        device.send_data(packet)
                    elif not repeat.send(device,packet):
                        self.events.put(('aborted',None))
                        return
                    self.events.put(('sent',name))
                else:
                    self.events.put(('packet',capture(device,self.cancel,self.events)))
            except Exception as e:
                self.events.put(('done',f'Errore BroadLink: {e}'))
        threading.Thread(target=worker,daemon=True).start()

    def poll(self):
        # If Tk stops processing pointer events, stop after the current packet.
        if self.repeat and self.pad.stop_hold:
            self.repeat.ui_alive.set()
        try:
            event,value = self.events.get_nowait()
        except queue.Empty:
            pass
        else:
            if event=='ready' and self.cancel.is_set():
                pass
            elif event=='ready':
                self.refresh(f'ORA premi brevemente {self.key} puntando verso il BroadLink, entro 25 secondi.')
            else:
                self.busy = False
                self.repeat = None
                if event=='aborted':
                    self.refresh()
                elif event=='sent':
                    self.sidebar.sent(value)
                    self.refresh(f'{value} inviato.')
                elif self.cancel.is_set() and event=='packet':
                    self.refresh('Annullato.')
                elif event=='packet':
                    self.pending = value
                    duplicate = next((k for k,v in self.codes.items() if v==value and k!=self.key),None)
                    self.refresh(f'Segnale identico a {duplicate}. Controlla prima di salvare.' if duplicate
                                 else 'Segnale ricevuto. Conferma il tasto o riprova.',
                                 'warning' if duplicate else 'normal')
                else:
                    self.refresh(value, 'error')
        self.poll_id = self.root.after(100,self.poll)


def setup_host(root,path):
    if path.exists() and path.read_text().strip():
        return True
    while True:
        host=simpledialog.askstring('Samsung Remote',
            'Inserisci l’indirizzo IPv4 del BroadLink sulla rete locale.',parent=root)
        if host is None:
            return False
        try:
            address=IPv4Address(host.strip())
        except ValueError:
            messagebox.showwarning('Samsung Remote','Indirizzo IPv4 non valido.',parent=root)
            continue
        path.write_text(str(address),encoding='ascii')
        return True


if __name__ == '__main__':
    identify_app()
    root = tk.Tk()
    try:
        app = Remote(root)
        app.window.remember(ROOT / "window.json")
        if not setup_host(root,ROOT/'host.txt'):
            root.destroy()
            sys.exit(0)
    except Exception as error:
        messagebox.showerror('Samsung Remote',str(error))
        root.destroy()
    else:
        root.mainloop()
