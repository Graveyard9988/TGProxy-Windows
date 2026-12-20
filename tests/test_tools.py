import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from PySide6.QtWidgets import QApplication, QTabWidget, QPushButton, QComboBox
from PySide6.QtCore import QTimer
from proxyfinder import app, network, extras, engine

LINK = 'https://t.me/proxy?server=8.8.8.8&port=443&secret=' + 'ab' * 16


class Features(unittest.TestCase):
    def test_qr(self):
        for link in (LINK, LINK.replace('8.8.8.8', 'proxy.example.org')):
            self.assertEqual(extras.decode(extras.encode(link))[0]['link'], link)
        self.assertFalse(extras.decode(extras.encode('https://example.org/')))

    def test_private_source(self):
        for address in ['http://example.org', 'https://u:p@example.org', 'https://example.org:8080']:
            with self.assertRaises(ValueError):
                network.source_host(address)
        with patch('socket.socket') as sock, self.assertRaises(ValueError):
            network.public_list('https://127.0.0.1/a')
        sock.assert_not_called()

    def test_sources(self):
        runner = engine.Engine(dict(limit=15000), lambda event: None)
        with patch.object(engine, 'public_list', return_value=LINK):
            for url in extras.SEEDS:
                runner.extra_source(url)
        self.assertEqual(len(runner.items), 1)
        self.assertEqual(runner.limit, 15000)

    def test_dialog_and_persistence(self):
        qt = QApplication.instance() or QApplication([])
        with TemporaryDirectory() as tmp, patch.object(app, 'ROOT', Path(tmp)):
            w = app.Window()
            item = network.parse_links(LINK, 'example')[0]
            w.items[LINK] = dict(item, state='verified', real_ms=50)
            w.render_table()
            w.table.selectRow(0)
            def apply():
                dialog = qt.activeModalWidget()
                tabs = dialog.findChild(QTabWidget)
                def click(text):
                    next(b for b in dialog.findChildren(QPushButton) if b.text() == text).click()
                click('★ Add selection')
                tabs.widget(2).findChildren(QComboBox)[1].setCurrentIndex(3)
                click('Save settings')
            QTimer.singleShot(0, apply)
            QTimer.singleShot(2000, lambda: qt.activeModalWidget() and qt.activeModalWidget().reject())
            w.tools.open()
            self.assertIn(LINK, w.tools.favorites)
            w.tools.configure(dict(limit=300))
            w.tools.record(w.items[LINK])
            w.got_done, w.stopped, w.timed_out = True, False, False
            w.tools.finish()
            w.close()
            other = app.Window()
            self.assertEqual(other.limit.currentText(), '15000')
            self.assertEqual(other.mode.currentIndex(), 2)
            self.assertEqual(other.tools.history[0][2], {'example': [1, 1]})
            self.assertIn(LINK, other.tools.favorites)
            other.toggle_language()
            self.assertIn('ابزار', other.tools.button.text())
            with patch.object(other, 'begin') as begin:
                other.tools.monitor()
                self.assertTrue(begin.call_args.args[0]['monitor'])
                other.busy = True
                other.tools.monitor()
                begin.assert_called_once()
                other.busy = False
            other.close()
