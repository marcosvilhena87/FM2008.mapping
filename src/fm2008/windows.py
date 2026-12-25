"""Adaptador Win32 restrito ao FM 2008. Não solicita permissão de escrita."""

import ctypes as C
import os
from contextlib import contextmanager
from ctypes.wintypes import DWORD, BOOL, HANDLE, HWND, LPWSTR, LPCWSTR, LPARAM
from .loader import LoadError, identify, load

P = C.c_void_p
SIZE = C.c_size_t


class Region(C.Structure):
    _fields_ = [
        ("base", P),
        ("allocation", P),
        ("flags", DWORD),
        ("size", SIZE),
        ("state", DWORD),
        ("protect", DWORD),
        ("kind", DWORD),
    ]


def bind(dll, name, result, *args):
    func = getattr(dll, name)
    func.restype, func.argtypes = result, args
    return func


def check(result):
    if not result:
        raise C.WinError(C.get_last_error())
    return result


def select_pid(windows):
    matches = {
        pid
        for pid, title in windows
        if pid and title.startswith("Football Manager 2008")
    }
    if not matches:
        raise LoadError("Abra o Football Manager 2008 com uma partida carregada.")
    if len(matches) != 1:
        raise LoadError("Mais de uma instância do FM 2008 encontrada.")
    return matches.pop()


def find_game():
    user = C.WinDLL("user32", use_last_error=True)
    visible = bind(user, "IsWindowVisible", BOOL, HWND)
    title = bind(user, "GetWindowTextW", C.c_int, HWND, LPWSTR, C.c_int)
    get_pid = bind(user, "GetWindowThreadProcessId", DWORD, HWND, C.POINTER(DWORD))
    callback = C.WINFUNCTYPE(BOOL, HWND, LPARAM)
    windows = []

    @callback
    def visit(hwnd, unused):
        if visible(hwnd):
            text = C.create_unicode_buffer(512)
            pid = DWORD()
            if title(hwnd, text, len(text)) and get_pid(hwnd, C.byref(pid)):
                windows.append((pid.value, text.value))
        return True

    check(bind(user, "EnumWindows", BOOL, callback, LPARAM)(visit, 0))
    return select_pid(windows)


def version_info(path):
    version = C.WinDLL("version", use_last_error=True)
    size = check(
        bind(version, "GetFileVersionInfoSizeW", DWORD, LPCWSTR, P)(path, None)
    )
    data = C.create_string_buffer(size)
    check(
        bind(version, "GetFileVersionInfoW", BOOL, LPCWSTR, DWORD, DWORD, P)(
            path, 0, size, data
        )
    )
    query = bind(
        version, "VerQueryValueW", BOOL, P, LPCWSTR, C.POINTER(P), C.POINTER(DWORD)
    )

    def value(key):
        ptr, length = P(), DWORD()
        if query(data, key, C.byref(ptr), C.byref(length)):
            return ptr, length.value
        return None, 0

    root, length = value(chr(92))
    if length < 16:
        raise LoadError("Recurso de versão ausente.")
    fixed = C.cast(root, C.POINTER(DWORD))
    if fixed[0] != 0xFEEF04BD:
        raise LoadError("Recurso de versão inválido.")
    private = fixed[3] & 65535
    translations, n = value(r"\VarFileInfo\Translation")
    for i in range(0, n - 3, 4):
        lang, code = (C.c_uint16 * 2).from_address(translations.value + i)
        ptr, length = value(rf"\StringFileInfo\{lang:04x}{code:04x}\FileVersion")
        if length > 1:
            return C.wstring_at(ptr, length - 1), private
    return f"{fixed[2]>>16}.{fixed[2]&65535}.{fixed[3]>>16}", private


class GameMemory:
    def __init__(self, kernel, handle):
        self.handle = handle
        self._read = bind(
            kernel, "ReadProcessMemory", BOOL, HANDLE, P, P, SIZE, C.POINTER(SIZE)
        )
        self._query = bind(
            kernel, "VirtualQueryEx", SIZE, HANDLE, P, C.POINTER(Region), SIZE
        )

    def read(self, address, size):
        data = C.create_string_buffer(size)
        got = SIZE()
        check(self._read(self.handle, address, data, size, C.byref(got)))
        return data.raw[: got.value]

    def blocks(self):
        limit = 0x1F000000
        pos = 0
        region = Region()
        while pos < limit:
            check(self._query(self.handle, pos, C.byref(region), C.sizeof(region)))
            end = min(limit, (region.base or 0) + region.size)
            if end <= pos:
                raise LoadError("Região de memória inconsistente.")
            if (
                region.state == 0x1000
                and not region.protect & 0x100
                and region.protect & 0xFF in (2, 4, 8, 32, 64, 128)
            ):
                while pos < end:
                    size = min(end - pos, 1024 * 1024)
                    data = self.read(pos, size)
                    if len(data) != size:
                        raise LoadError("Região parcialmente lida.")
                    yield pos, data
                    pos += size
            pos = end


@contextmanager
def game():
    if os.name != "nt":
        raise LoadError("A conexão com o FM 2008 requer Windows.")
    pid = find_game()
    kernel = C.WinDLL("kernel32", use_last_error=True)
    close = bind(kernel, "CloseHandle", BOOL, HANDLE)
    handle = check(
        bind(kernel, "OpenProcess", HANDLE, DWORD, BOOL, DWORD)(
            0x0400 | 0x0010, False, pid
        )
    )
    try:
        path = C.create_unicode_buffer(32768)
        size = DWORD(len(path))
        check(
            bind(
                kernel,
                "QueryFullProcessImageNameW",
                BOOL,
                HANDLE,
                DWORD,
                LPWSTR,
                C.POINTER(DWORD),
            )(handle, 0, path, C.byref(size))
        )
        version, private = version_info(path.value)
        identify(version, private)
        yield GameMemory(kernel, handle), version, private
    finally:
        close(handle)


def load_game(progress=lambda step, name: None):
    with game() as (memory, version, private):
        return load(memory, version, private, progress)
