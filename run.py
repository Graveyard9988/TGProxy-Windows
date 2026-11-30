"""Source and frozen entry point. --worker uses files, not console handles."""
from pathlib import Path
import sys

if not getattr(sys, 'frozen', False):
    sys.path.insert(0, str(Path(__file__).resolve().parent / 'src'))

if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[1] == '--worker':
        from proxyfinder.engine import worker_main
        worker_main(sys.argv[2], sys.argv[3])
    elif '--self-test' in sys.argv:
        import json
        from proxyfinder.network import parse_links
        from proxyfinder.probes import measure
        from PySide6.QtWidgets import QApplication
        from proxyfinder.app import Window
        app = QApplication([])
        window = Window()
        window.show()
        app.processEvents()
        app.processEvents()
        assert window.test_kind.currentIndex() == 2
        assert window.sort.currentIndex() == 0
        assert sum(window.table.columnWidth(i) for i in range(7)) == window.table.viewport().width()
        window.close()
        app.shutdown()
        output = Path(sys.argv[sys.argv.index('--self-test') + 1])
        output.write_text(json.dumps({'ok': True, 'version': '3.2.1', 'frozen': getattr(sys, 'frozen', False)}))
    else:
        from proxyfinder.app import main
        main()
