"""Install a user-local application launcher. No root permissions required."""
import os
from pathlib import Path
import plistlib
import shlex
import shutil
import subprocess
import sys
import tempfile

from wallpaper_maker.desktop import desktop_quote

root = Path(__file__).resolve().parents[1]


def install_linux():
    data = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share"))
    applications = data / "applications"
    icons = data / "icons/hicolor/scalable/apps"
    applications.mkdir(parents=True, exist_ok=True)
    icons.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(root / "wallpaper_maker/web/icon.svg", icons / "luma-wallpaper.svg")
    launcher = applications / "luma-wallpaper.desktop"
    launcher.write_text(f"[Desktop Entry]\nType=Application\nName=Luma Wallpaper Studio\nComment=Animated Linux wallpapers, a scene builder, and an AI agent connection\nExec={desktop_quote(str(root / 'run.sh'))}\nIcon=luma-wallpaper\nTerminal=false\nCategories=Graphics;\nStartupNotify=true\nStartupWMClass=Luma Wallpaper Studio\n")
    launcher.chmod(0o755)
    if shutil.which("update-desktop-database"):
        subprocess.run(["update-desktop-database", str(applications)], check=False)
    print(f"Installed {launcher}")


def render_icns(target: Path):
    """Render the SVG app icon into an .icns file with Qt and iconutil."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QGuiApplication, QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer
    app = QGuiApplication.instance() or QGuiApplication(["install"])
    renderer = QSvgRenderer(str(root / "wallpaper_maker/web/icon.svg"))
    with tempfile.TemporaryDirectory() as temporary:
        iconset = Path(temporary) / "luma.iconset"
        iconset.mkdir()
        for size in (16, 32, 128, 256, 512):
            for scale in (1, 2):
                image = QImage(size * scale, size * scale, QImage.Format.Format_ARGB32)
                image.fill(Qt.GlobalColor.transparent)
                painter = QPainter(image); renderer.render(painter); painter.end()
                image.save(str(iconset / f"icon_{size}x{size}{'@2x' if scale == 2 else ''}.png"))
        subprocess.run(["iconutil", "-c", "icns", str(iconset), "-o", str(target)], check=True)
    del app


def install_macos():
    bundle = Path.home() / "Applications/Luma Wallpaper Studio.app"
    contents = bundle / "Contents"
    (contents / "MacOS").mkdir(parents=True, exist_ok=True)
    (contents / "Resources").mkdir(parents=True, exist_ok=True)
    executable = contents / "MacOS/luma-wallpaper"
    executable.write_text(f"#!/bin/bash\nexec {shlex.quote(str(root / 'run.sh'))} \"$@\"\n")
    executable.chmod(0o755)
    info = {
        "CFBundleName": "Luma Wallpaper Studio",
        "CFBundleDisplayName": "Luma Wallpaper Studio",
        "CFBundleIdentifier": "io.github.gazsopatrik.luma-wallpaper.launcher",
        "CFBundleExecutable": executable.name,
        "CFBundlePackageType": "APPL",
        "CFBundleShortVersionString": "0.2.0",
        "LSMinimumSystemVersion": "12.0",
        "NSHighResolutionCapable": True,
    }
    try:
        render_icns(contents / "Resources/luma.icns")
        info["CFBundleIconFile"] = "luma.icns"
    except Exception as exc:  # The launcher still works without an icon.
        print(f"Skipping app icon: {exc}", file=sys.stderr)
    (contents / "Info.plist").write_bytes(plistlib.dumps(info))
    print(f"Installed {bundle}")


if sys.platform == "darwin":
    install_macos()
else:
    install_linux()
