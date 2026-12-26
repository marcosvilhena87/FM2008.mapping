import os
from unittest import TestCase, skipUnless
from unittest.mock import Mock, patch
from src.fm2008.desktop import Desktop, LINKS, WindowsTray
import test_session


class DesktopTests(TestCase):
    def test_window(self):
        for session in test_session.SessionTests().builds():
            root = Mock()
            root.state.return_value = "iconic"
            window = Desktop(root, session, session)
            session.search("João", "jogador")
            session.add(0)
            session.open_item(0)
            active = session.active
            window.minimize()
            root.iconify.assert_called_once()
            window.restore()
            root.deiconify.assert_called_once()
            root.lift.assert_called_once()
            root.focus_force.assert_called_once()
            self.assertEqual(active, session.active)
            session.preview_options(language="portugues.xml")
            self.assertEqual(window.text("pt", "en"), "en")
            window.tray = Mock()
            window.close()
            window.close()
            window.restore()
            root.destroy.assert_called_once()
            root.lift.assert_called_once()
            window.tray.close.assert_called_once()
            with self.assertRaises(test_session.LoadError):
                session.search("João")

    def test_drag(self):
        root = Mock()
        root.geometry.return_value = "320x200+5+12"
        window = Desktop(root, None)
        window.drag(20, 10, True)
        root.geometry.assert_not_called()
        window.drag(10, 20, True)
        root.geometry.assert_called_with("+-5+22")
        window.drag(12, 22, True)
        window.drag(20, 28, True)
        root.geometry.assert_called_with("+13+18")
        window.drag(0, 0, False)
        window.drag(40, 50, True)
        self.assertEqual(root.geometry.call_count, 4)

    def test_links(self):
        window = Desktop(Mock(), None)
        launch = Mock(return_value=True)
        self.assertEqual(len(LINKS), 3)
        for key, url in LINKS.items():
            launch.reset_mock()
            self.assertEqual(window.navigate(key, lambda _: False, launch), "cancelled")
            launch.assert_not_called()
            self.assertEqual(window.navigate(key, lambda link: link == url, launch), "opened")
            launch.assert_called_once_with(url)
            for failure in (Mock(return_value=False), Mock(side_effect=OSError)):
                self.assertEqual(window.navigate(key, lambda _: True, failure), "failed")
        with self.assertRaises(KeyError):
            window.navigate("http://example.org", Mock(), launch)
        window.close()
        self.assertEqual(window.navigate(key, Mock(), launch), "cancelled")

    @skipUnless(os.getenv("FMRTE_EXE"), "Defina FMRTE_EXE")
    def test_original(self):
        from tools.cil import CILReader
        reader = CILReader.from_file(os.environ["FMRTE_EXE"])
        for rid, key in enumerate(("tipHomePage", "tipHelp", "tipBugReport"), 172):
            body = reader.method(rid)
            self.assertIn(repr(LINKS[key]), str(body.instructions[0]))
            self.assertIn("Process::Start", str(body.instructions[1]))

    def test_tray(self):
        gui, wc, restore = Mock(), Mock(WM_APP=32768, WM_LBUTTONDBLCLK=515), Mock()
        gui.NIF_ICON, gui.NIF_MESSAGE, gui.NIF_TIP = 2, 1, 4
        gui.RegisterWindowMessage.return_value = 49152
        with patch.dict("sys.modules", win32gui=gui, win32con=wc, pywintypes=Mock(error=OSError)):
            tray = WindowsTray(restore)
            dispatch = tray.klass.lpfnWndProc
            dispatch(1, 32769, 1, 513)
            restore.assert_not_called()
            dispatch(1, 32769, 1, 515)
            restore.assert_called_once()
            dispatch(1, 49152, 0, 0)
            self.assertEqual(gui.Shell_NotifyIcon.call_count, 2)
            tray.close()
            tray.close()
            dispatch(1, 32769, 1, 515)
            restore.assert_called_once()
            gui.Shell_NotifyIcon.assert_called_with(gui.NIM_DELETE, tray.data)
            gui.DestroyWindow.assert_called_once()
            gui.UnregisterClass.assert_called_once()

    def test_language(self):
        from tempfile import TemporaryDirectory
        from src.fm2008.settings import Settings
        with TemporaryDirectory() as folder:
            settings = Settings(folder)
            window = Desktop(Mock(), settings)
            settings.preview(language="portugues.xml")
            settings.confirm()
            self.assertEqual(window.text("pt", "en"), "pt")
            self.assertEqual([window.options.label(key) for key in LINKS],
                             ["Website do Editor", "Ajuda Online", "Reportar Bug"])

    @skipUnless(os.name == "nt", "Interface nativa do Windows")
    def test_native_window(self):
        import tkinter as tk
        from importlib.util import find_spec
        from src.fm2008.settings import Settings
        window = Desktop(tk.Tk(), Settings())
        self.addCleanup(window.close)
        window.build()
        window.root.update()
        if find_spec("win32gui"):
            self.assertIsNotNone(window.tray)
        window.minimize()
        window.root.update()
        if window.tray:
            import win32gui
            import win32con
            hwnd = window.tray.hwnd
            win32gui.SendMessage(hwnd, window.tray.data[3], 1, win32con.WM_LBUTTONDBLCLK)
        else:
            window.restore()
        window.root.update()
        self.assertEqual(window.root.state(), "normal")

        window.close()
        if window.tray:
            self.assertFalse(win32gui.IsWindow(hwnd))

    def test_cleanup_after_error(self):
        session = Mock()
        window = Desktop(Mock(), session, session)
        window.tray = Mock()
        window.tray.close.side_effect = OSError
        with self.assertRaises(OSError):
            window.close()
        session.close.assert_called_once()
        window.root.destroy.assert_called_once()

    def test_close_during_confirmation(self):
        window = Desktop(Mock(), None)
        launch = Mock()
        result = window.navigate("tipHelp", lambda url: window.close() or True, launch)
        self.assertEqual(result, "cancelled")
        launch.assert_not_called()
