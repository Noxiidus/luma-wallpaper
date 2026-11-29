"""Install a user-local application launcher. No root permissions required."""
import os
from pathlib import Path
import shutil
import subprocess

from wallpaper_maker.desktop import desktop_quote

root = Path(__file__).resolve().parents[1]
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
