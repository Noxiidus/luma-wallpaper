"""Verify real spanning geometry, one animation canvas, and disabled mouse motion."""
import ctypes,json,tempfile,time
from pathlib import Path
from PySide6.QtCore import QEventLoop,QTimer,Qt
from PySide6.QtGui import QCursor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from wallpaper_maker.app import Controller,display_bounds
from wallpaper_maker.models import SPAN_MONITOR
from wallpaper_maker.store import Store
root=Path(__file__).resolve().parents[1]
for library in (root/'.runtime/usr/lib').glob('*/libxcb-cursor.so.0'):ctypes.CDLL(str(library),mode=ctypes.RTLD_GLOBAL)
app=QApplication([]);app.setQuitOnLastWindowClosed(False)
temporary=tempfile.TemporaryDirectory(prefix='luma-span-check-');store=Store(temporary.name)
controller=Controller(app,store);controller.show_editor();original=QCursor.pos();errors=[]
def js(expression,page=None):
    result=[];loop=QEventLoop();(page or controller.editor.web.page()).runJavaScript(expression,lambda value:(result.append(value),loop.quit()));QTimer.singleShot(10000,loop.quit);loop.exec();assert result;return result[0]
def wait(expression,page=None):
    until=time.monotonic()+15
    while time.monotonic()<until:
        if js(expression,page):return
        QTest.qWait(100)
    raise AssertionError(expression)
def run():
    try:
        wait('Boolean(window.luma&&document.querySelector("#monitor option[value=span]"))')
        js("document.querySelector('#monitor').value='span';document.querySelector('#apply').click()")
        QTest.qWait(2200)
        assert set(controller.wallpapers)=={SPAN_MONITOR}
        window=controller.wallpapers[SPAN_MONITOR];page=window.web.page();bounds=display_bounds(app.screens())
        wait('Boolean(window.player?.scene)',page)
        assert window.geometry()==bounds,(window.geometry(),bounds)
        assert window.windowFlags()&Qt.WindowType.WindowTransparentForInput
        assert js('player.scene.width',page)==bounds.width()
        assert js('player.scene.height',page)==bounds.height()
        assert js('player.canvas.width/player.canvas.height',page)==bounds.width()/bounds.height()
        # Positive control: mouse parallax responds when enabled.
        QCursor.setPos(bounds.x()+100,bounds.y()+100);controller.pointer();QTest.qWait(100)
        assert abs(js('player.pointer.x',page))>.1
        # Use the actual Preferences control, then prove pointer changes stop.
        js("document.querySelector('#nav-settings').click();document.querySelector('#settings-parallax').checked=false;document.querySelector('#settings-save').click()")
        QTest.qWait(2000)
        assert not store.settings().mouse_parallax
        assert not controller.mouse_parallax
        assert js('player.pointer.x===0&&player.pointer.y===0',page)
        js('player.setPlaying(false);player.seek(5);window.staticFrame=player.canvas.toDataURL()',page)
        QCursor.setPos(bounds.right()-100,bounds.bottom()-100);controller.pointer();QTest.qWait(200)
        assert js('player.pointer.x===0&&player.pointer.y===0',page)
        assert js('window.staticFrame===player.canvas.toDataURL()',page)
        # The editor respects the same global setting.
        js("document.querySelector('#preview').dispatchEvent(new PointerEvent('pointermove',{clientX:700,clientY:500}))")
        assert js('luma.renderer.pointer.x===0&&luma.renderer.pointer.y===0')
        # 3D uses the same one-canvas projection across displays.
        store.assign('orbital-garden-3d',[SPAN_MONITOR]);controller.sync();QTest.qWait(1000)
        wait('Boolean(player.world3d?.items.size===7)',page)
        assert abs(js('player.world3d.camera.aspect',page)-bounds.width()/bounds.height())<.002
        # Return to per-monitor mode and ensure the spanning window is removed.
        names=[screen.name() for screen in app.screens()]
        store.assign('solstice',names);controller.sync();QTest.qWait(1500)
        assert set(controller.wallpapers)==set(names)
        assert all(w.geometry()==w.monitor.geometry() for w in controller.wallpapers.values())
        print(f'PASS: one {bounds.width()}×{bounds.height()} spanning window, native input pass-through flag, 2D/3D projection, parallax disabled in desktop/editor, unchanged pixels after pointer motion, and per-monitor fallback.',flush=True)
    except Exception as error:
        import traceback;traceback.print_exc();errors.append(str(error))
    finally:QCursor.setPos(original);controller.stop();controller.quit()
QTimer.singleShot(700,run);app.exec();temporary.cleanup();raise SystemExit(bool(errors))
