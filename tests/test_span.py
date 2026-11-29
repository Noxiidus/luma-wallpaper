from dataclasses import dataclass

import pytest
from PySide6.QtCore import QRect

from wallpaper_maker.app import display_bounds
from wallpaper_maker.models import Settings, SPAN_MONITOR
from wallpaper_maker.store import Store


@dataclass
class Screen:
    rect: QRect
    def geometry(self):return self.rect


def test_offset_and_negative_display_bounds():
    assert display_bounds([Screen(QRect(0,0,2560,1440)),Screen(QRect(2560,360,2560,1080))])==QRect(0,0,5120,1440)
    assert display_bounds([Screen(QRect(-1920,-200,1920,1080)),Screen(QRect(0,0,2560,1440))])==QRect(-1920,-200,4480,1640)
    assert display_bounds([Screen(QRect(0,0,2560,1440))])==QRect(0,0,2560,1440)
    assert display_bounds([]).isEmpty()


def test_span_is_exclusive_and_switching_is_atomic(tmp_path):
    s=Store(tmp_path)
    s.assign('solstice',['DP-4','DP-2'])
    assert s.assign('northern-lights',[SPAN_MONITOR]).assignments=={SPAN_MONITOR:'northern-lights'}
    assert s.assign('violet-hour',['DP-2']).assignments=={'DP-2':'violet-hour'}
    s.assign('northern-lights',[SPAN_MONITOR])
    with pytest.raises(ValueError):s.update_settings({'assignments':{SPAN_MONITOR:'solstice','DP-4':'solstice'}})
    with pytest.raises(ValueError):s.assign('solstice',[SPAN_MONITOR,'DP-4'])
    assert s.settings().assignments=={SPAN_MONITOR:'northern-lights'}
    s.delete('northern-lights')
    assert not s.settings().assignments


def test_parallax_setting_persists_without_losing_span(tmp_path):
    s=Store(tmp_path);s.assign('solstice',[SPAN_MONITOR])
    s.update_settings({'mouse_parallax':False})
    assert Store(tmp_path).settings().mouse_parallax is False
    assert Store(tmp_path).settings().assignments=={SPAN_MONITOR:'solstice'}
    assert Settings.model_validate({'assignments':{'DP-4':'solstice'}}).mouse_parallax is True
