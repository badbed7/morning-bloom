"""The resizable large view, its shared menu and the switch to the compact desktop pot."""
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PySide6.QtCore import QRect, QSize
from PySide6.QtWidgets import QApplication

from morning_bloom.app import CATALOG_PAGE, GARDEN_PAGE, POT_PAGE, SETTINGS_PAGE, SHOP_PAGE, Window
from morning_bloom.model import Garden
from morning_bloom.storage import Store
from morning_bloom.workbench import LARGE_MINIMUM, PAPER_TEXTURE, with_particle


class LargeView(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / 'garden.json'
        self.now = time.time()
        self.garden = Garden(self.now, tutorial_used=True, tutorial_reward_claimed=True, seeds={'daisy': 2}, coins=40)
        self.window = self.open(self.garden)

    def tearDown(self):
        self.close(self.window)
        self.temp.cleanup()

    def open(self, garden):
        window = Window(Store(self.path), garden)
        window.clock.stop()
        window.autosave.stop()
        window.show()
        self.app.processEvents()
        return window

    def close(self, window):
        window.close()
        window.deleteLater()
        self.app.processEvents()

    def assert_inside(self, widget):
        area = QRect(widget.mapTo(self.window, widget.rect().topLeft()), widget.size())
        self.assertTrue(self.window.rect().contains(area), (widget, area, self.window.size()))

    def test_opens_large_and_menu_reaches_every_page(self):
        self.assertTrue(self.window.menu.isVisible())
        self.assertFalse(self.window.next_page.isVisible())
        for page in (GARDEN_PAGE, SHOP_PAGE, CATALOG_PAGE, POT_PAGE):
            self.window.menu.buttons[page].click()
            self.window.pages.finish_transition()
            self.assertEqual(self.window.pages.currentIndex(), page)
            self.assertEqual([key for key, button in self.window.menu.buttons.items() if button.isChecked()], [page])
        self.window.open_page(CATALOG_PAGE)
        self.window.settings_button.click()
        self.assertEqual(self.window.pages.currentIndex(), SETTINGS_PAGE)
        self.assertFalse(any(button.isChecked() for button in self.window.menu.buttons.values()))
        self.window.settings_button.click()
        self.assertEqual(self.window.pages.currentIndex(), CATALOG_PAGE)

    def test_controls_fit_from_minimum_to_large_sizes(self):
        self.garden.plant(self.now, 'daisy')
        self.garden.care('water', self.now)
        self.window.refresh()
        for size in (LARGE_MINIMUM, QSize(520, 650), QSize(640, 768), QSize(1000, 900)):
            self.window.resize(size)
            self.app.processEvents()
            self.assertEqual(self.window.size(), size)
            for widget in (self.window.flower, self.window.menu, self.window.settings_button, self.window.wind_button,
                           self.window.view_button, self.window.water_button, self.window.mist_button,
                           self.window.fertilizer_button):
                self.assertTrue(widget.isVisible())
                self.assert_inside(widget)
            for button in self.window.menu.buttons.values():
                self.assertGreaterEqual(button.height(), 40)

    def test_compact_round_trip_keeps_garden_page_and_large_size(self):
        self.window.resize(560, 700)
        self.window.open_page(CATALOG_PAGE)
        before = self.garden.to_dict()
        self.window.view_button.click()
        self.app.processEvents()
        self.assertEqual(self.window.width(), self.window.height())
        self.assertLessEqual(self.window.width(), 520)
        self.assertEqual(self.window.pages.currentIndex(), SHOP_PAGE)
        self.assertTrue(self.window.pages.widget(SHOP_PAGE).isAncestorOf(self.window.locked_catalog))
        self.assertFalse(self.window.menu.isVisible())
        self.assertTrue(self.window.next_page.isVisible())
        self.assertEqual(self.window.view_button.accessibleName(), '크게 보기')
        self.window.view_button.click()
        self.app.processEvents()
        self.assertEqual(self.window.size(), QSize(560, 700))
        self.assertTrue(self.window.pages.widget(CATALOG_PAGE).isAncestorOf(self.window.locked_catalog))
        self.assertEqual(self.garden.to_dict(), before)

    def test_view_is_remembered_outside_the_garden_save(self):
        self.window.resize(600, 720)
        self.window.set_compact(True)
        self.close(self.window)
        state_path = self.path.with_name('window-view.json')
        self.assertEqual(json.loads(state_path.read_text(encoding='utf-8')), dict(compact=True, width=600, height=720))
        self.assertEqual(set(json.loads(self.path.read_text(encoding='utf-8'))['settings']), {'opacity', 'topmost', 'x', 'y'})
        self.window = self.open(Store(self.path).load(time.time()))
        self.assertTrue(self.window._compact)
        self.window.set_compact(False)
        self.assertEqual(self.window.size(), QSize(600, 720))

    def test_damaged_view_state_falls_back_to_large(self):
        state_path = self.path.with_name('window-view.json')
        for content in ('{', '[]', '{"compact": 1, "width": 640, "height": 800}', '{"compact": false}'):
            state_path.write_text(content, encoding='utf-8')
            self.assertEqual(self.window._load_view_state()[0], False, content)
        state_path.write_text('{"compact": false, "width": 1, "height": 1}', encoding='utf-8')
        self.assertEqual(self.window._load_view_state(), (False, LARGE_MINIMUM))

    def test_small_screen_stays_compact(self):
        with patch.object(self.window, '_saved_screen_area', return_value=QRect(0, 0, 1024, 560)):
            self.window._apply_window_size()
        self.app.processEvents()
        self.assertEqual(self.window.size(), QSize(320, 320))
        self.assertFalse(self.window.menu.isVisible())

    def test_heading_particles_and_packaged_texture(self):
        self.assertEqual([with_particle(name, '을', '를') for name in ('데이지', '튤립', '')], ['데이지를', '튤립을', '를'])
        self.assertTrue(PAPER_TEXTURE.is_file())
        self.garden.plant(self.now, 'daisy')
        self.window.refresh()
        self.assertEqual(self.window.page_heading.text(), '데이지를 돌봐요')


if __name__ == '__main__':
    unittest.main()
