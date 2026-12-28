import unittest
from unittest.mock import Mock, patch
from tempfile import TemporaryDirectory
import remote as r

DATA = b'&\x00\x08\x00abcdefgh'
VALUE = r.base64.b64encode(DATA).decode()

class Tests(unittest.TestCase):
    def close_window(self,root):
        for callback in root.tk.splitlist(root.tk.call("after","info")):
            root.after_cancel(callback)
        root.destroy()

    def test_save(self):
        with TemporaryDirectory() as folder:
            path = r.Path(folder)/'db.json'
            codes = {}
            r.save(codes,'1',VALUE,path)
            with self.assertRaises(ValueError):
                r.save(codes,'1','AAAA',path)
            self.assertEqual(r.json.loads(path.read_text()),{'1':VALUE})

    def test_learning(self):
        d = Mock()
        d.check_data.side_effect = [r.ReadError(-10), r.StorageError(), DATA]
        self.assertEqual(r.capture(d,r.threading.Event(),r.queue.Queue()),VALUE)
        d.enter_learning.assert_called_once()
        d.send_data.assert_not_called()

    @patch('remote.connect')
    def test_ui(self,connect):
        root = r.tk.Tk()
        self.addCleanup(self.close_window,root)
        root.withdraw()
        with patch.object(r,'DB',r.ROOT/'nonexistent.test'):
            app = r.Remote(root)
        self.assertEqual(len(app.buttons),44)
        connect.return_value.check_data.return_value = DATA
        app.start()
        def wait():
            end = r.time.monotonic()+3
            while app.busy and r.time.monotonic()<end:
                root.update()
                r.time.sleep(.02)
            self.assertFalse(app.busy)
        wait()
        self.assertEqual(app.pending,VALUE)
        with patch('remote.save',side_effect=lambda m,k,v:m.update({k:v})):
            app.start()
        self.assertEqual(app.key,'SOURCE')
        app.toggle()
        app.press('POWER')
        wait()
        connect.return_value.send_data.assert_called_once_with(DATA)



    def test_cancel(self):
        d = Mock()
        cancel = r.threading.Event()
        cancel.set()
        self.assertIsNone(r.capture(d,cancel,r.queue.Queue()))
        d.enter_learning.assert_not_called()

    def test_timeout(self):
        with patch('remote.time.monotonic',side_effect=[0,26]):
            with self.assertRaises(TimeoutError):
                r.capture(Mock(), r.threading.Event(), r.queue.Queue())

    def test_face(self):
        import face
        self.assertEqual(len(face.POSITIONS),44)
        root = r.tk.Tk()
        self.addCleanup(self.close_window,root)
        calls = []
        pad = face.Handset(root,calls.append,r.BG)
        pad.pack(fill='both',expand=True)
        for size in ('186x531','280x780','215x555','320x1000'):
            root.geometry(size)
            root.update()
            calls.clear()
            for k,(x,y,_,_) in face.POSITIONS.items():
                pt = dict(x=round(pad.left+x*pad.ratio),y=round(pad.top+y*pad.ratio))
                pad.event_generate('<Motion>',**pt)
                self.assertEqual(pad.itemcget(pad.effect,'state'),'normal')
                hover=pad.itemcget(pad.effect,'image')
                pad.event_generate('<ButtonPress-1>',**pt)
                self.assertNotEqual(pad.itemcget(pad.effect,'image'),hover)
                pad.event_generate('<ButtonRelease-1>',**pt)
                self.assertEqual(pad.itemcget(pad.effect,'image'),hover)
                pad.event_generate('<Leave>')
                self.assertEqual(pad.itemcget(pad.effect,'state'),'hidden')
            pad.event_generate('<ButtonPress-1>',**pt)
            pad.event_generate('<Motion>',x=0,y=0)
            self.assertEqual(pad.itemcget(pad.effect,'state'),'hidden')
            pad.event_generate('<ButtonRelease-1>',x=0,y=0)
            self.assertEqual(calls,list(face.POSITIONS))

    def test_sidebar(self):
        root = r.tk.Tk()
        self.addCleanup(self.close_window,root)
        with patch.object(r,'DB',r.ROOT/'nonexistent.test'):
            app = r.Remote(root)
        side = app.sidebar
        root.geometry('520x555')
        root.update()
        self.assertEqual(side.winfo_width(),290)
        self.assertGreaterEqual(side.tabs[1].winfo_width(),120)
        self.assertGreaterEqual(side.primary.winfo_width(),250)
        self.assertLess(side.status.winfo_y()+side.status.winfo_height()+7,side.primary.winfo_y())
        side.tabs[0].invoke()
        root.update()
        self.assertFalse(app.learning)
        self.assertFalse(side.recent.winfo_ismapped())
        app.press('1')
        self.assertEqual(side.status['fg'],'#ffd083')
        app.refresh('Test','error')
        self.assertEqual(side.status['fg'],'#ff8583')
        if side.has_off:
            self.assertEqual(side.power.winfo_height(),106)
        for k in ('1','2','3','4'):
            side.sent(k)
        root.geometry('620x900')
        root.update()
        self.assertEqual([row[0]['text'] for row in side.rows],['4','3','2'])
        side.tabs[1].invoke()
        root.update()
        self.assertTrue(app.learning)
        app.pending = VALUE
        app.refresh()
        self.assertEqual(side.tabs[0]['state'],'disabled')
        self.assertEqual(side.primary['text'],'Salva e continua')



    def test_compact(self):
        root = r.tk.Tk()
        self.addCleanup(self.close_window,root)
        with patch.object(r,'DB',r.ROOT/'nonexistent.test'):
            app=r.Remote(root)
        root.update()
        width=root.winfo_width()
        size=app.pad.photo.width()
        app.window.handle.invoke()
        root.update()
        self.assertFalse(app.sidebar.winfo_ismapped())
        self.assertTrue(app.window.handle.winfo_ismapped())
        self.assertFalse(app.learning)
        self.assertAlmostEqual(size,app.pad.photo.width(),delta=1)
        self.assertLess(root.winfo_width(),width)
        app.pad.event_generate('<Button-3>')
        root.update()
        self.assertTrue(app.sidebar.winfo_ismapped())
        self.assertEqual(root.winfo_width(),width)
        self.assertTrue(app.learning)
        app.pending=VALUE
        app.window.handle.invoke()
        self.assertFalse(app.window.compact)

    def test_window_restart(self):
        with TemporaryDirectory() as folder:
            path = r.Path(folder)/'window.json'
            path.write_text('{broken')
            def launch():
                root=r.tk.Tk()
                app=r.Remote(root)
                app.window.remember(path)
                root.update()
                return root,app.window
            root,win=launch()
            self.assertFalse(win.compact)
            root.geometry('665x740+112+80')
            root.update()
            win.close()
            root,win=launch()
            self.assertEqual(root.geometry(),'665x740+112+80')
            win.toggle()
            root.geometry('280x700+245+110')
            root.update()
            win.close()
            root,win=launch()
            self.assertTrue(win.compact)
            self.assertFalse(win.app.sidebar.winfo_ismapped())
            self.assertEqual(root.geometry(),'280x700+245+110')
            win.toggle()
            root.update()
            self.assertEqual(root.winfo_width(),665)
            root.state('zoomed')
            root.update()
            win.close()
            root,win=launch()
            self.assertEqual(root.state(),'zoomed')
            root.state('normal')
            root.update()
            self.assertEqual(root.geometry(),'665x700+245+110')
            win.close()
            data=r.json.loads(path.read_text())
            data.update(compact=True,maximized=True,width=280,expanded_width=665)
            path.write_text(r.json.dumps(data))
            root,win=launch()
            self.assertTrue(win.compact)
            win.toggle()
            root.update()
            win.close()
            root,win=launch()
            self.assertEqual(root.state(),'zoomed')
            self.assertFalse(win.compact)
            win.close()
            data.update(x=80000,y=80000,maximized=False)
            path.write_text(r.json.dumps(data))
            root,win=launch()
            self.assertLess(root.winfo_x(),80000)
            self.assertLess(root.winfo_y(),80000)
            win.close()

    @patch('remote.connect')
    def test_press_and_hold(self,connect):
        root=r.tk.Tk()
        self.addCleanup(self.close_window,root)
        with patch.object(r,'DB',r.ROOT/'nonexistent.test'):
            app=r.Remote(root)
        app.codes=dict.fromkeys(r.KEYS,VALUE)
        app.learning=False
        pad=app.pad
        root.update()
        send=connect.return_value.send_data

        def mouse(event,key):
            x,y,*_=r.POSITIONS[key]
            pad.event_generate(event,x=round(pad.left+x*pad.ratio),y=round(pad.top+y*pad.ratio))

        def wait_until(condition,timeout=3):
            end=r.time.monotonic()+timeout
            while not condition() and r.time.monotonic()<end:
                root.update()
                r.time.sleep(.01)
            self.assertTrue(condition())

        def pause(seconds):
            finish=r.time.monotonic()+seconds
            wait_until(lambda:r.time.monotonic()>=finish)

        for key in ('VOL +','VOL −','CH +','CH −'):
            connect.reset_mock()
            mouse('<ButtonPress-1>',key)
            wait_until(lambda:send.call_count>=2)
            mouse('<ButtonRelease-1>',key)
            count=send.call_count
            wait_until(lambda:not app.busy)
            self.assertEqual(send.call_count,count)
            connect.assert_called_once()
            self.assertTrue(all(call.args==(DATA,) for call in send.call_args_list))

        send.reset_mock()
        mouse('<ButtonPress-1>','VOL +')
        mouse('<ButtonRelease-1>','VOL +')
        wait_until(lambda:not app.busy)
        send.assert_called_once_with(DATA)
        send.reset_mock()
        mouse('<ButtonPress-1>','POWER')
        pause(.4)
        send.assert_not_called()
        mouse('<ButtonRelease-1>','POWER')
        wait_until(lambda:not app.busy)
        send.assert_called_once_with(DATA)

        for event in ('<Leave>','<FocusOut>','<Motion>'):
            send.reset_mock()
            mouse('<ButtonPress-1>','VOL +')
            wait_until(lambda:send.called)
            if event=='<FocusOut>':
                root.event_generate(event)
            else:
                mouse(event,'CH +')
            count=send.call_count
            mouse('<ButtonRelease-1>','VOL +')
            wait_until(lambda:not app.busy)
            self.assertEqual(send.call_count,count)
        # A previous tap is still authenticating when the hold threshold passes.
        gate=r.threading.Event()
        device=connect.return_value
        def delayed():
            gate.wait(2)
            return device
        connect.side_effect=delayed
        send.reset_mock()
        mouse('<ButtonPress-1>','VOL +')
        mouse('<ButtonRelease-1>','VOL +')
        mouse('<ButtonPress-1>','CH +')
        pause(.4)
        self.assertFalse(send.called)
        gate.set()
        wait_until(lambda:send.call_count>=3)
        app.window.handle.event_generate('<FocusOut>')
        count=send.call_count
        wait_until(lambda:not app.busy)
        self.assertEqual(send.call_count,count)
        self.assertIsNone(pad.down)
        app.learning=True
        send.reset_mock()
        mouse('<ButtonPress-1>','CH −')
        pause(.4)
        mouse('<ButtonRelease-1>','CH −')
        self.assertEqual(app.key,'CH −')
        send.assert_not_called()

    def test_hold_while_connecting(self):
        for release in (True,False):
            repeat=r.Repeat(.32)
            repeat.stop(release)
            device=Mock()
            self.assertEqual(repeat.send(device,DATA),release)
            self.assertEqual(device.send_data.call_count,int(release))

    def test_repeat_stops_if_ui_stalls(self):
        repeat=r.Repeat(.06)
        device=Mock()
        self.assertTrue(repeat.send(device,DATA))
        device.send_data.assert_called_once_with(DATA)

    def test_portable_data(self):
        with TemporaryDirectory() as folder:
            exe=r.Path(folder)/'SamsungRemote.exe'
            with patch.object(r.sys,'frozen',True,create=True), patch.object(r.sys,'executable',str(exe)):
                self.assertEqual(r.data_directory(),exe.parent.resolve())
            path=exe.parent/'host.txt'
            with patch.object(r.simpledialog,'askstring',side_effect=[None,'invalid','127.0.0.1']) as ask, patch.object(r.messagebox,'showwarning') as warn:
                self.assertFalse(r.setup_host(None,path))
                self.assertFalse(path.exists())
                self.assertTrue(r.setup_host(None,path))
                warn.assert_called_once()
                self.assertEqual(path.read_text(),'127.0.0.1')
                self.assertTrue(r.setup_host(None,path))
                self.assertEqual(ask.call_count,3)
