import plistlib

from wallpaper_maker import desktop


def test_macos_autostart_writes_launch_agent(tmp_path, monkeypatch):
    monkeypatch.setattr(desktop, "IS_MAC", True)
    monkeypatch.setenv("HOME", str(tmp_path))
    data_dir = str(tmp_path / "library with spaces")
    desktop.set_autostart(True, "/opt/luma/.venv/bin/python", data_dir)
    path = desktop.autostart_path()
    assert path == tmp_path / "Library/LaunchAgents" / f"{desktop.MAC_AGENT_LABEL}.plist"
    agent = plistlib.loads(path.read_bytes())
    assert agent["RunAtLoad"] is True
    assert agent["ProgramArguments"] == ["/opt/luma/.venv/bin/python", "-m", "wallpaper_maker.app", "--tray", "--data-dir", data_dir]
    desktop.set_autostart(False, "", "")
    assert not path.exists()


def test_live_sessions(monkeypatch):
    monkeypatch.setattr(desktop, "IS_MAC", True)
    assert desktop.session_type() == "macos" and desktop.live_supported()
    monkeypatch.setattr(desktop, "IS_MAC", False)
    monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-0")
    assert desktop.session_type() == "wayland" and not desktop.live_supported()
