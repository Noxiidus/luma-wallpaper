"""Real Qt/Cocoa integration checks on macOS; uses a disposable scene library.

Applies a wallpaper to every display for a few seconds, verifies the native
window placement (desktop level, all Spaces, mouse pass-through) and that the
scene renders, then stops playback. Optionally saves a full-screen capture:

    .venv/bin/python scripts/check_macos.py [capture.png]
"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

import AppKit
import Quartz

from wallpaper_maker import desktop
from wallpaper_maker.app import Controller
from wallpaper_maker.store import Store

assert desktop.IS_MAC, "This check only runs on macOS"
app = QApplication([])
app.setQuitOnLastWindowClosed(False)
temporary = tempfile.TemporaryDirectory(prefix="luma-macos-check-")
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


def wait_for(predicate, timeout=10):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return
        QTest.qWait(100)
    raise AssertionError("Timed out")


def run():
    try:
        wait_for(lambda: js("Boolean(window.luma && document.querySelectorAll('.card').length === 6)"))
        label = js("document.querySelector('#system-label').textContent")
        assert label.startswith("macOS") and label.endswith("/ MACOS"), label
        bridge = controller.editor.bridge
        # A 3D scene exercises WebGL2 inside the desktop-level window.
        response = json.loads(bridge.request("apply", json.dumps({"scene_id": "orbital-garden-3d", "monitor": "all"})))
        assert response["ok"], response
        wait_for(lambda: controller.wallpapers and all(w.ready for w in controller.wallpapers.values()))
        QTest.qWait(3000)
        for name, wallpaper in controller.wallpapers.items():
            image = wallpaper.web.grab().toImage()
            colors = {image.pixelColor(x * image.width() // 8, y * image.height() // 8).rgb() for x in range(1, 8) for y in range(1, 8)}
            assert len(colors) > 4, f"3D scene on {name} looks blank"
            print(f"ok  3D scene renders on {name} ({len(colors)} sampled colors)")
        scene_id = store.list()[0]["id"]
        response = json.loads(bridge.request("apply", json.dumps({"scene_id": scene_id, "monitor": "all"})))
        assert response["ok"], response
        assert len(controller.wallpapers) == len(app.screens()), controller.wallpapers
        wait_for(lambda: all(w.ready for w in controller.wallpapers.values()))
        QTest.qWait(2500)
        desktop_level = Quartz.CGWindowLevelForKey(Quartz.kCGDesktopWindowLevelKey)
        icon_level = Quartz.CGWindowLevelForKey(Quartz.kCGDesktopIconWindowLevelKey)
        for name, wallpaper in controller.wallpapers.items():
            window = desktop._ns_window(int(wallpaper.winId()))
            assert window.level() == desktop_level < icon_level, (name, window.level())
            assert window.ignoresMouseEvents(), name
            assert window.collectionBehavior() & AppKit.NSWindowCollectionBehaviorCanJoinAllSpaces, name
            assert window.isVisible(), name
            assert wallpaper.geometry() == wallpaper.monitor.geometry(), (name, wallpaper.geometry())
            image = wallpaper.web.grab().toImage()
            colors = {image.pixelColor(x * image.width() // 8, y * image.height() // 8).rgb() for x in range(1, 8) for y in range(1, 8)}
            assert len(colors) > 4, f"{name} looks blank"
            print(f"ok  {name}: level {window.level()} (icons at {icon_level}), {image.width()}x{image.height()}, {len(colors)} sampled colors")
        status = json.loads((store.root / "runtime.json").read_text())
        assert status["session"] == "macos" and status["active_windows"], status
        print(f"ok  pause probes: fullscreen={desktop.fullscreen_active()} battery={desktop.on_battery()} locked={desktop.screen_locked()}")
        if len(sys.argv) > 1:
            controller.editor.showMinimized()
            QTest.qWait(1200)
            subprocess.run(["screencapture", "-x", sys.argv[1]], check=False)
            print(f"ok  capture saved to {sys.argv[1]}")
        # Span mode: one window over the union of all displays.
        response = json.loads(bridge.request("apply", json.dumps({"scene_id": scene_id, "monitor": "span"})))
        assert response["ok"] and len(controller.wallpapers) == 1, response
        print("ok  span layout")
        controller.stop()
        assert not controller.wallpapers
        print("ok  stopped")
    except Exception as exc:
        errors.append(repr(exc))
    finally:
        controller.quit()


QTimer.singleShot(500, run)
app.exec()
temporary.cleanup()
if errors:
    raise SystemExit("\n".join(errors))
print("macOS integration check passed")
