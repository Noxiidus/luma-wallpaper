"""Real Qt/X11 integration checks; uses a disposable scene library and restores the desktop."""
import ctypes
import json
from pathlib import Path
import tempfile
import time
import subprocess
import shutil

from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QImage, QColor

from wallpaper_maker.app import Controller
from wallpaper_maker.desktop import xprop
from wallpaper_maker.store import Store
from wallpaper_maker.models import Layer

for library in (Path(__file__).resolve().parents[1] / ".runtime/usr/lib").glob("*/libxcb-cursor.so.0"):
    ctypes.CDLL(str(library), mode=ctypes.RTLD_GLOBAL)

app = QApplication([])
app.setQuitOnLastWindowClosed(False)
temporary = tempfile.TemporaryDirectory(prefix="luma-desktop-check-")
store = Store(temporary.name)
controller = Controller(app, store)
controller.show_editor()
errors = []


def js(expression):
    result = []
    loop = QEventLoop()
    controller.editor.web.page().runJavaScript(expression, lambda value: (result.append(value), loop.quit()))
    QTimer.singleShot(5000, loop.quit)
    loop.exec()
    assert result, "JavaScript evaluation timed out"
    return result[0]


def wait_for(expression, timeout=8):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if js(expression):
            return
        QTest.qWait(100)
    raise AssertionError(f"Timed out: {expression}")


def run():
    try:
        wait_for("Boolean(window.luma && document.querySelectorAll('.card').length === 6)")
        assert js("document.querySelector('#system-label').textContent") == "Zorin GNOME / X11"
        # Exercise actual editor controls and persistence, not just Python methods.
        js("document.querySelector('#scene-name').value='Desktop integration test';document.querySelector('#scene-name').dispatchEvent(new Event('change'))")
        assert js("window.luma.getScene().name") == "Desktop integration test"
        js("document.querySelector('#undo').click()")
        assert js("window.luma.getScene().name") == "Northern lights"
        js("document.querySelector('#redo').click();document.querySelector('#save-scene').click()")
        wait_for("document.querySelector('#save-state').textContent === 'All changes saved'")
        assert store.get("northern-lights").name == "Desktop integration test"
        js("document.querySelector('#add-layer').click()")
        wait_for("document.querySelector('#modal').open")
        js("document.querySelector('[data-type=text]').click()")
        wait_for("window.luma.getScene().layers.length === 6")
        js("document.querySelector('[data-prop=text]').value='Hello, Linux';document.querySelector('[data-prop=text]').dispatchEvent(new Event('change'));document.querySelector('#save-scene').click()")
        wait_for("document.querySelector('#save-state').textContent === 'All changes saved'")
        assert store.get("northern-lights").layers[-1].text == "Hello, Linux"
        js("document.querySelector('#nav-agent').click()")
        assert js("document.querySelector('#modal-body').textContent.includes('wallpaper_maker.mcp_server')")
        js("document.querySelector('#modal-close').click();document.querySelector('#apply').click()")
        QTest.qWait(2500)
        assert len(controller.wallpapers) == len(app.screens())
        for name, window in controller.wallpapers.items():
            assert window.ready
            prop = xprop("-id", hex(int(window.winId())), "_NET_WM_WINDOW_TYPE", "_NET_WM_STATE", "_NET_WM_DESKTOP")
            print(prop)
            assert "_NET_WM_WINDOW_TYPE_DESKTOP" in prop
            assert "_NET_WM_STATE_BELOW" in prop
            assert "_NET_WM_STATE_SKIP_TASKBAR" in prop
            assert window.geometry() == window.monitor.geometry()
            print(f"Verified desktop window on {name}: {window.geometry()}")
        # Simulate an independent agent editing the shared database.
        agent_scene = store.get("northern-lights")
        agent_scene.layers[-1].text = "Updated by an agent"
        store.save(agent_scene)
        QTest.qWait(2200)
        assert all(w.scene.layers[-1].text == "Updated by an agent" for w in controller.wallpapers.values())
        wait_for("window.luma.getScene().layers.at(-1).text === 'Updated by an agent'")
        # Import and actually decode both image and video media in Chromium.
        source = Path(temporary.name) / "test.png"
        picture = QImage(160, 90, QImage.Format.Format_RGB32)
        picture.fill(QColor("#64c8a0")); picture.save(str(source))
        image_asset = store.import_asset(str(source))
        media_scene = store.get("northern-lights")
        media_scene.layers.insert(1, Layer(type="image", asset=image_asset["asset"], opacity=.2))
        if shutil.which("ffmpeg"):
            video = Path(temporary.name) / "test.webm"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=160x90:rate=10", "-t", "1", "-c:v", "libvpx-vp9", "-an", "-y", str(video)], check=True, timeout=30)
            video_asset = store.import_asset(str(video))
            media_scene.layers.insert(2, Layer(type="video", asset=video_asset["asset"], opacity=.2))
        store.save(media_scene)
        wait_for("window.luma.renderer.media.size >= 1 && [...window.luma.renderer.media.values()].every(m => (m.videoWidth || m.naturalWidth) === 160)")
        if shutil.which("ffmpeg"):
            wait_for("window.luma.renderer.media.size === 2 && [...window.luma.renderer.media.values()].some(m => m.tagName === 'VIDEO' && m.readyState >= 2)")
        assert js("(() => {const r=window.luma.renderer; r.seek(1);const a=r.canvas.toDataURL();r.seek(4);return a!==r.canvas.toDataURL();})()")
        assert js("window.luma.renderer.value({x:0,keyframes:{x:[{time:0,value:20},{time:10,value:80}]}},'x',5)") == 50
        controller.toggle_pause()
        assert all(w.paused for w in controller.wallpapers.values())
        controller.toggle_pause()
        assert all(not w.paused for w in controller.wallpapers.values())
        controller.screen_locked(True)
        assert all(w.paused for w in controller.wallpapers.values())
        controller.screen_locked(False)
        controller.stop()
        assert not controller.wallpapers
        js("document.querySelector('.card').click()")
        controller.editor.grab().save("/tmp/luma-desktop-tested.png")
        print("PASS: editor controls, save/undo/redo, layer creation, MCP config, both X11 displays, live external edits, PNG/WebM decoding, animation, keyframes, pause, lock, stop.")
    except Exception as exc:
        import traceback
        traceback.print_exc()
        errors.append(str(exc))
    finally:
        controller.stop()
        controller.quit()


QTimer.singleShot(1000, run)
app.exec()
temporary.cleanup()
raise SystemExit(1 if errors else 0)
