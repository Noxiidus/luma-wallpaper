"""Native X11 click-through regression, with a negative control and real XTest events.

Only clicks on a temporary test receiver covered by a temporary wallpaper.
Does not click desktop icons or modify the real scene library.
"""
import ctypes as C
from pathlib import Path
import tempfile

from PySide6.QtCore import Qt
from PySide6.QtGui import QCursor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QWidget

from wallpaper_maker.app import Wallpaper
from wallpaper_maker.desktop import make_input_transparent
from wallpaper_maker.store import Store

for library in (Path(__file__).resolve().parents[1]/'.runtime/usr/lib').glob('*/libxcb-cursor.so.0'):
    C.CDLL(str(library),mode=C.RTLD_GLOBAL)
x11=C.CDLL('libX11.so.6');shape=C.CDLL('libXext.so.6');xtest=C.CDLL('libXtst.so.6')
x11.XOpenDisplay.argtypes=[C.c_char_p];x11.XOpenDisplay.restype=C.c_void_p
x11.XCloseDisplay.argtypes=[C.c_void_p];x11.XSync.argtypes=[C.c_void_p,C.c_int]
x11.XRaiseWindow.argtypes=[C.c_void_p,C.c_ulong]
x11.XDefaultRootWindow.argtypes=[C.c_void_p];x11.XDefaultRootWindow.restype=C.c_ulong
x11.XQueryPointer.argtypes=[C.c_void_p,C.c_ulong,*([C.POINTER(C.c_ulong)]*2),*([C.POINTER(C.c_int)]*4),C.POINTER(C.c_uint)]
x11.XFree.argtypes=[C.c_void_p]
shape.XShapeGetRectangles.argtypes=[C.c_void_p,C.c_ulong,C.c_int,C.POINTER(C.c_int),C.POINTER(C.c_int)];shape.XShapeGetRectangles.restype=C.c_void_p
xtest.XTestFakeMotionEvent.argtypes=[C.c_void_p,C.c_int,C.c_int,C.c_int,C.c_ulong]
xtest.XTestFakeButtonEvent.argtypes=[C.c_void_p,C.c_uint,C.c_int,C.c_ulong]
display=x11.XOpenDisplay(None);assert display


def input_rectangles(window):
    count,order=C.c_int(),C.c_int()
    pointer=shape.XShapeGetRectangles(display,int(window.winId()),2,C.byref(count),C.byref(order))
    if pointer:x11.XFree(pointer)
    return count.value


def target_window():
    root,child=C.c_ulong(),C.c_ulong();rx,ry,wx,wy=(C.c_int()for _ in range(4));mask=C.c_uint()
    x11.XQueryPointer(display,x11.XDefaultRootWindow(display),C.byref(root),C.byref(child),C.byref(rx),C.byref(ry),C.byref(wx),C.byref(wy),C.byref(mask))
    return child.value


def button(number,pressed):
    xtest.XTestFakeButtonEvent(display,number,pressed,0);x11.XSync(display,False);QTest.qWait(60)


class Receiver(QWidget):
    def __init__(self):
        super().__init__();self.buttons=[];self.drags=0;self.scrolls=0;self.menus=0
        self.setWindowFlags(Qt.WindowType.Window|Qt.WindowType.FramelessWindowHint|Qt.WindowType.X11BypassWindowManagerHint|Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setStyleSheet('background:#244833')
    def mousePressEvent(self,event):self.buttons.append(event.button());event.accept()
    def mouseMoveEvent(self,event):
        if event.buttons()&Qt.MouseButton.LeftButton:self.drags+=1
        event.accept()
    def wheelEvent(self,event):self.scrolls+=1;event.accept()
    def contextMenuEvent(self,event):self.menus+=1;event.accept()


app=QApplication([]);app.setQuitOnLastWindowClosed(False)
original=QCursor.pos();wallpaper=None;receiver=None
try:
    with tempfile.TemporaryDirectory(prefix='luma-input-test-')as directory:
        store=Store(directory)
        receiver=Receiver();receiver.setGeometry(100,150,360,240);receiver.show()
        wallpaper=Wallpaper(store,app.primaryScreen(),store.get('northern-lights'),15,False)
        assert wallpaper.windowFlags()&Qt.WindowType.WindowTransparentForInput
        # Ignore WM stacking policy so this test necessarily puts the wallpaper
        # above our receiver. Keep the production input-transparency flag intact.
        flags=wallpaper.windowFlags()&~Qt.WindowType.WindowStaysOnBottomHint
        wallpaper.setWindowFlags(flags|Qt.WindowType.X11BypassWindowManagerHint)
        wallpaper.setGeometry(receiver.geometry());wallpaper.show()
        QTest.qWait(1000)
        x11.XRaiseWindow(display,int(receiver.winId()))
        x11.XRaiseWindow(display,int(wallpaper.winId()))
        xtest.XTestFakeMotionEvent(display,-1,260,260,0);x11.XSync(display,False);QTest.qWait(100)
        assert input_rectangles(wallpaper)==0,'Wallpaper must have an empty native input region'
        assert target_window()==int(receiver.winId()),f'Input should hit {hex(int(receiver.winId()))}, got {hex(target_window())}'
        button(3,True);button(3,False)
        assert receiver.buttons==[Qt.MouseButton.RightButton]
        assert receiver.menus==1,'Native context-menu event must reach the underlying window'
        # Reproduce the old constructor: it did not set the native Qt flag.
        wallpaper.setWindowFlag(Qt.WindowType.WindowTransparentForInput,False)
        wallpaper.show();QTest.qWait(100)
        x11.XRaiseWindow(display,int(receiver.winId()))
        x11.XRaiseWindow(display,int(wallpaper.winId()))
        xtest.XTestFakeMotionEvent(display,-1,260,260,0)
        x11.XSync(display,False);QTest.qWait(100)
        assert input_rectangles(wallpaper)>0
        assert target_window()==int(wallpaper.winId()),'Negative control must intercept the pointer'
        button(3,True);button(3,False)
        assert len(receiver.buttons)==1,'Negative control should swallow the right click'
        # The exact same repair used on the user's running wallpapers.
        make_input_transparent(int(wallpaper.winId()))
        assert input_rectangles(wallpaper)==0
        button(3,True);button(3,False)
        button(1,True)
        xtest.XTestFakeMotionEvent(display,-1,280,280,0);x11.XSync(display,False);QTest.qWait(100)
        button(1,False);button(4,True);button(4,False)
        assert receiver.buttons==[Qt.MouseButton.RightButton,Qt.MouseButton.RightButton,Qt.MouseButton.LeftButton]
        assert receiver.menus==2 and receiver.drags>0 and receiver.scrolls>0
        wallpaper.resize(380,260);QTest.qWait(200)
        assert input_rectangles(wallpaper)==0,'Resize must not restore mouse interception'
        assert wallpaper.ready and wallpaper.isVisible()
        # Editor/fullscreen previews must remain interactive.
        preview=Wallpaper(store,app.primaryScreen(),store.get('northern-lights'),15,True,preview=True)
        QTest.qWait(100)
        assert not preview.windowFlags()&Qt.WindowType.WindowTransparentForInput
        assert input_rectangles(preview)>0
        preview.close();preview.deleteLater();QTest.qWait(100)
        print('PASS: real right-click/context-menu, left-click, drag and scroll pass through; negative control reproduces the bug; live repair works; resize preserves fix; preview remains interactive.')
finally:
    if wallpaper:wallpaper.close();wallpaper.deleteLater()
    if receiver:receiver.close();receiver.deleteLater()
    QCursor.setPos(original);QTest.qWait(100);x11.XCloseDisplay(display)
