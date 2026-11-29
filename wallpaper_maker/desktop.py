"""X11 integration for GNOME/Zorin. Never changes GNOME wallpaper settings."""
import os
from pathlib import Path
import subprocess


def session_type() -> str:
    if os.environ.get("XDG_SESSION_TYPE") == "wayland" or os.environ.get("WAYLAND_DISPLAY"):
        return "wayland"
    return "x11" if os.environ.get("DISPLAY") else "headless"


def desktop_name() -> str:
    name = os.environ.get("XDG_CURRENT_DESKTOP", "Linux")
    return "Zorin GNOME" if "zorin" in name.lower() else name.replace(":", " / ")


def xprop(*args: str) -> str:
    return subprocess.run(["xprop", *args], capture_output=True, text=True, timeout=2, check=True).stdout


def set_desktop_window(window_id: int):
    wid = hex(window_id)
    xprop("-id", wid, "-f", "_NET_WM_WINDOW_TYPE", "32a", "-set", "_NET_WM_WINDOW_TYPE", "_NET_WM_WINDOW_TYPE_DESKTOP")
    xprop("-id", wid, "-f", "_NET_WM_STATE", "32a", "-set", "_NET_WM_STATE", "_NET_WM_STATE_BELOW, _NET_WM_STATE_SKIP_TASKBAR, _NET_WM_STATE_SKIP_PAGER, _NET_WM_STATE_STICKY")
    xprop("-id", wid, "-f", "_NET_WM_DESKTOP", "32c", "-set", "_NET_WM_DESKTOP", "4294967295")


def request_desktop_state(window_id: int):
    """Ask the WM to change mapped-window state using EWMH client messages.

    Writing _NET_WM_STATE directly is only reliable before mapping: Mutter can
    overwrite that property while managing a newly shown window.
    """
    import ctypes as C
    class Data(C.Union):
        _fields_ = [("b", C.c_char * 20), ("s", C.c_short * 10), ("l", C.c_long * 5)]
    class ClientMessage(C.Structure):
        _fields_ = [("type", C.c_int), ("serial", C.c_ulong), ("send_event", C.c_int), ("display", C.c_void_p), ("window", C.c_ulong), ("message_type", C.c_ulong), ("format", C.c_int), ("data", Data)]
    class Event(C.Union):
        _fields_ = [("xclient", ClientMessage), ("pad", C.c_long * 24)]
    x11 = C.CDLL("libX11.so.6")
    x11.XOpenDisplay.argtypes = [C.c_char_p]; x11.XOpenDisplay.restype = C.c_void_p
    x11.XDefaultRootWindow.argtypes = [C.c_void_p]; x11.XDefaultRootWindow.restype = C.c_ulong
    x11.XInternAtom.argtypes = [C.c_void_p, C.c_char_p, C.c_int]; x11.XInternAtom.restype = C.c_ulong
    x11.XSendEvent.argtypes = [C.c_void_p, C.c_ulong, C.c_int, C.c_long, C.POINTER(Event)]
    x11.XFlush.argtypes = [C.c_void_p]; x11.XCloseDisplay.argtypes = [C.c_void_p]
    display = x11.XOpenDisplay(None)
    if not display:
        raise RuntimeError("Cannot connect to X11")
    try:
        root = x11.XDefaultRootWindow(display)
        atom = lambda name: x11.XInternAtom(display, name.encode(), False)
        def send(message, values):
            event = Event(); event.xclient.type = 33; event.xclient.send_event = True
            event.xclient.display = display; event.xclient.window = window_id
            event.xclient.message_type = atom(message); event.xclient.format = 32
            for index, value in enumerate(values):
                event.xclient.data.l[index] = value
            x11.XSendEvent(display, root, False, (1 << 20) | (1 << 19), C.byref(event))
        send("_NET_WM_STATE", [1, atom("_NET_WM_STATE_BELOW"), atom("_NET_WM_STATE_SKIP_TASKBAR"), 1])
        send("_NET_WM_STATE", [1, atom("_NET_WM_STATE_STICKY"), atom("_NET_WM_STATE_SKIP_PAGER"), 1])
        send("_NET_WM_STATE", [0, atom("_NET_WM_STATE_DEMANDS_ATTENTION"), 0, 1])
        send("_NET_WM_DESKTOP", [0xFFFFFFFF, 1])
        x11.XFlush(display)
    finally:
        x11.XCloseDisplay(display)


def make_input_transparent(window_id: int):
    """Repair an already-running wallpaper without closing its editor.

    New wallpaper windows use Qt.WindowTransparentForInput. Older processes can
    receive the equivalent empty X11 input shape live; the bounding/visible
    shape remains intact, and the shell underneath receives mouse input.
    """
    import ctypes as C
    x11 = C.CDLL("libX11.so.6")
    shape = C.CDLL("libXext.so.6")
    x11.XOpenDisplay.argtypes = [C.c_char_p]; x11.XOpenDisplay.restype = C.c_void_p
    x11.XSync.argtypes = [C.c_void_p, C.c_int]
    x11.XCloseDisplay.argtypes = [C.c_void_p]
    shape.XShapeQueryVersion.argtypes = [C.c_void_p, C.POINTER(C.c_int), C.POINTER(C.c_int)]
    shape.XShapeQueryVersion.restype = C.c_int
    shape.XShapeCombineRectangles.argtypes = [C.c_void_p, C.c_ulong, C.c_int, C.c_int, C.c_int, C.c_void_p, C.c_int, C.c_int, C.c_int]
    shape.XShapeCombineRectangles.restype = None
    display = x11.XOpenDisplay(None)
    if not display:
        raise RuntimeError("Cannot connect to X11")
    try:
        major, minor = C.c_int(), C.c_int()
        if not shape.XShapeQueryVersion(display, C.byref(major), C.byref(minor)) or (major.value, minor.value) < (1, 1):
            raise RuntimeError("X11 SHAPE 1.1 is required for input transparency")
        # ShapeInput=2, ShapeSet=0; zero rectangles means no input anywhere.
        shape.XShapeCombineRectangles(display, window_id, 2, 0, 0, None, 0, 0, 0)
        x11.XSync(display, False)
    finally:
        x11.XCloseDisplay(display)


def fullscreen_active() -> bool:
    try:
        active = xprop("-root", "_NET_ACTIVE_WINDOW").split()[-1]
        if active == "0x0":
            return False
        return "_NET_WM_STATE_FULLSCREEN" in xprop("-id", active, "_NET_WM_STATE")
    except (OSError, subprocess.SubprocessError, IndexError):
        return False


def on_battery(root: Path = Path("/sys/class/power_supply")) -> bool:
    """True when a system battery is discharging.

    Wireless mice, keyboards, and game pads also appear here as batteries;
    the kernel marks them scope=Device, and they must not pause a desktop PC.
    """
    for supply in root.glob("*"):
        try:
            if (supply / "type").read_text().strip() != "Battery":
                continue
            scope = supply / "scope"
            if scope.exists() and scope.read_text().strip() == "Device":
                continue
            if (supply / "status").read_text().strip() == "Discharging":
                return True
        except OSError:
            pass
    return False


def autostart_path() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "autostart/luma-wallpaper.desktop"


def desktop_quote(value: str) -> str:
    # Desktop Entry Exec quoting, not shell quoting; % is a field-code escape.
    value = value.replace("%", "%%")
    for char in ("\\", '"', "`", "$"):
        value = value.replace(char, "\\" + char)
    return '"' + value + '"'


def set_autostart(enabled: bool, executable: str, data_dir: str):
    path = autostart_path()
    if not enabled:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"[Desktop Entry]\nType=Application\nName=Luma Wallpaper Studio\nExec={desktop_quote(executable)} -m wallpaper_maker.app --tray --data-dir {desktop_quote(data_dir)}\nTerminal=false\nX-GNOME-Autostart-enabled=true\n")
