"""Janela do editor. Tk e a bandeja só são carregados no modo gráfico."""
from contextlib import ExitStack
from types import MappingProxyType
import re
import sys
import webbrowser

from .settings import Settings

TITLE = "Football Manager - Real Time Editor"
LINKS = MappingProxyType({
    "tipHomePage": "http://fm.bracasoft.com",
    "tipHelp": "http://www.bracasoft.com/index.php?option=com_content&view=category&id=35&Itemid=66",
    "tipBugReport": "http://www.bracasoft.com/index.php?option=com_flyspray&Itemid=67&do=newtask&project=2",
})


class Desktop:
    def __init__(self, root, options, session=None):
        self.root = root
        self.options = session if session is not None else options
        self.session = session
        self.tray = None
        self.closed = False
        self.previous = None
        self.block = False

    def drag(self, x, y, left):
        if self.closed:
            return
        if not left:
            self.previous = None
            return
        previous, self.previous = self.previous, (x, y)
        if previous is None:
            return
        if not self.block:
            dx, dy = x - previous[0], y - previous[1]
            # Tk interpreta "-N" a partir da borda oposta. "+-N" é absoluto.
            position = self.root.geometry()
            coords = re.search(r"([+-]\d+)([+-]\d+)$", position)
            if coords:
                self.root.geometry(f"+{int(coords[1])+dx}+{int(coords[2])+dy}")
        self.block = not self.block

    def minimize(self):
        if not self.closed:
            self.previous = None
            self.root.iconify()

    def restore(self):
        if not self.closed:
            if self.root.state() == "iconic":
                self.root.deiconify()
            self.root.lift()
            self.root.focus_force()

    def close(self):
        if self.closed:
            return
        self.closed = True
        with ExitStack() as cleanup:
            cleanup.callback(self.root.destroy)
            if self.session is not None:
                cleanup.callback(self.session.close)
            if self.tray is not None:
                cleanup.callback(self.tray.close)

    def navigate(self, key, confirm, launch=webbrowser.open):
        url = LINKS[key]
        if self.closed:
            return "cancelled"
        if not confirm(url) or self.closed:
            return "cancelled"
        try:
            return "opened" if launch(url) else "failed"
        except (OSError, webbrowser.Error):
            return "failed"

    def text(self, pt, en):
        prefs = self.session.preferences if self.session is not None else self.options.current
        return pt if prefs.language.lower() == "portugues.xml" else en

    def build(self):
        from tkinter import ttk, messagebox

        root = self.root
        root.title(TITLE)
        root.protocol("WM_DELETE_WINDOW", self.close)
        header = ttk.Label(root, text=TITLE, padding=14, cursor="fleur")
        header.pack(fill="x")
        bar = ttk.Frame(root, padding=14)

        def motion(event):
            if event.widget in (root, header, bar):
                # A barra nativa não faz parte das coordenadas da geometria Tk.
                self.drag(event.x, event.y, event.state & 0x100)

        root.bind("<Motion>", motion)
        root.bind("<ButtonRelease-1>", lambda e: self.drag(0, 0, False))

        def visit(key):
            def confirm(url):
                prompt = self.text("Abrir endereço HTTP legado?", "Open legacy HTTP address?")
                return messagebox.askokcancel(self.options.label(key), prompt + "\n\n" + url,
                                              parent=root, default="cancel")
            if self.navigate(key, confirm) == "failed":
                messagebox.showerror(TITLE, self.text("Não foi possível abrir o navegador.",
                                                      "Could not open the browser."), parent=root)

        for key in LINKS:
            ttk.Button(root, text=self.options.label(key, key),
                       command=lambda k=key: visit(k)).pack(fill="x", padx=14, pady=3)
        bar.pack(fill="x")
        ttk.Button(bar, text=self.text("Minimizar", "Minimize"),
                   command=self.minimize).pack(side="left")
        ttk.Button(bar, text=self.text("Fechar", "Close"),
                   command=self.close).pack(side="right")
        if sys.platform == "win32":
            try:
                self.tray = WindowsTray(self.restore)
            except (ImportError, OSError, RuntimeError) as exc:
                ttk.Label(root, text=self.text("Bandeja indisponível", "Tray unavailable")
                          + f" ({exc})", wraplength=320).pack()


class WindowsTray:
    """Janela de mensagens na mesma thread do loop nativo do Tk."""
    def __init__(self, restore):
        import win32gui as gui
        import win32con as wc
        import pywintypes

        self.closed = False
        self.gui = gui
        self.hwnd = self.data = None
        self.error = pywintypes.error
        callback = wc.WM_APP + 1
        restart = gui.RegisterWindowMessage("TaskbarCreated")
        klass = gui.WNDCLASS()
        klass.lpszClassName = f"FM2008Tray{id(self)}"
        klass.hInstance = gui.GetModuleHandle(None)
        self.klass = klass

        def dispatch(hwnd, msg, wparam, lparam):
            if msg == callback:
                if (not self.closed and wparam == 1 and
                        lparam in (wc.WM_LBUTTONDBLCLK, wc.WM_RBUTTONDBLCLK, wc.WM_MBUTTONDBLCLK)):
                    restore()
                return 0
            if msg == restart and self.data and not self.closed:
                try:
                    self.show()
                except self.error:
                    return 0  # A barra de tarefas continua disponível.
                return 0
            return gui.DefWindowProc(hwnd, msg, wparam, lparam)

        klass.lpfnWndProc = dispatch
        try:
            self.icon = gui.LoadIcon(0, wc.IDI_APPLICATION)
            gui.RegisterClass(klass)
            try:
                self.hwnd = gui.CreateWindow(klass.lpszClassName, TITLE, 0, 0, 0, 0, 0,
                                             0, 0, klass.hInstance, None)
                self.data = (self.hwnd, 1, gui.NIF_ICON | gui.NIF_MESSAGE | gui.NIF_TIP,
                             callback, self.icon, TITLE)
                self.show()
            except Exception:
                self.close()
                raise
        except self.error as exc:
            raise RuntimeError(str(exc)) from exc

    def show(self):
        self.gui.Shell_NotifyIcon(self.gui.NIM_ADD, self.data)

    def close(self):
        if self.closed:
            return
        self.closed = True
        gui = self.gui
        try:
            if self.hwnd:
                try:
                    if self.data:
                        gui.Shell_NotifyIcon(gui.NIM_DELETE, self.data)
                except self.error:
                    pass  # Explorer pode ter encerrado.
                gui.DestroyWindow(self.hwnd)
                self.hwnd = None
        finally:
            gui.UnregisterClass(self.klass.lpszClassName, self.klass.hInstance)


def run_window(options, session=None):
    try:
        import tkinter as tk
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            raise OSError(str(exc)) from exc
    except Exception:
        if session is not None:
            session.close()
        raise
    window = Desktop(root, options, session)
    try:
        window.build()
        window.root.mainloop()
    finally:
        window.close()


def window_cli(argv):
    from argparse import ArgumentParser
    from .session import EditorSession
    from .windows import game
    from .loader import load, LoadError
    from .entities import build_index

    parser = ArgumentParser(description=TITLE)
    parser.add_argument("--config-dir", default=".")
    parser.add_argument("--jogo", action="store_true", help="Abrir sessão de leitura do FM 2008")
    args = parser.parse_args(argv)
    try:
        if not args.jogo:
            return run_window(Settings(args.config_dir))
        with game() as (mem, version, private):
            index = build_index(mem, load(mem, version, private, include_nations=True))
            session = EditorSession(mem, index, version, private, config_dir=args.config_dir)
            return run_window(session, session)
    except (ImportError, LoadError, ValueError, OSError) as exc:
        parser.error(str(exc))
