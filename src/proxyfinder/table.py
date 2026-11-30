"""User-resizable columns that always fill the viewport, including RTL layouts."""
from PySide6.QtCore import QEvent, QTimer, Qt, QItemSelectionModel
from PySide6.QtWidgets import QTableWidget, QHeaderView, QStyledItemDelegate, QStyle

class RowDelegate(QStyledItemDelegate):
    def paint(self, painter, option, index):
        option.state &= ~QStyle.StateFlag.State_HasFocus
        super().paint(painter, option, index)

class ProxyTable(QTableWidget):
    MINIMUMS = [100, 135, 58, 118, 123, 140, 95]
    DEFAULTS = [125, 210, 70, 135, 145, 285, 125]

    def __init__(self, ratios=None):
        super().__init__(0, 7)
        self.setItemDelegate(RowDelegate(self))
        self._fitting = False
        self._pending = False
        self._resize_timer = QTimer(self)
        self._resize_timer.setSingleShot(True)
        self._resize_timer.timeout.connect(self.fit_columns)
        self._ratios = list(self.DEFAULTS)
        if isinstance(ratios, list) and len(ratios) == 7:
            if all(isinstance(x,(int,float)) and 0 < x < 10000 for x in ratios):
                self._ratios = ratios
        header = self.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setMinimumSectionSize(58)
        header.setStretchLastSection(False)
        header.sectionResized.connect(self._user_resize)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.viewport().installEventFilter(self)

    @staticmethod
    def allocate(total, weights, minimums):
        extra = max(0, total - sum(minimums))
        scale = sum(weights)
        sizes = [m + int(extra*w/scale) for w,m in zip(weights,minimums)]
        for i in range(max(0,total-sum(sizes))):
            sizes[i % len(sizes)] += 1
        return sizes

    def fit_columns(self):
        self._pending = False
        width = self.viewport().width()
        if width < sum(self.MINIMUMS):
            return
        sizes = self.allocate(width,self._ratios,self.MINIMUMS)
        self._set_sizes(sizes)

    def _set_sizes(self,sizes):
        self._fitting = True
        try:
            for i,size in enumerate(sizes):
                self.setColumnWidth(i,size)
            self.horizontalScrollBar().setValue(0)
        finally:
            self._fitting = False

    def _user_resize(self,index,old,new):
        if self._fitting:
            return
        width = self.viewport().width()
        if width < sum(self.MINIMUMS):
            return
        others = [i for i in range(7) if i != index]
        fixed = max(self.MINIMUMS[index],min(new,width-sum(self.MINIMUMS[i] for i in others)))
        remaining = self.allocate(width-fixed,[self._ratios[i] for i in others],[self.MINIMUMS[i] for i in others])
        sizes = [fixed]*7
        for i,size in zip(others,remaining): sizes[i]=size
        self._set_sizes(sizes)
        self._ratios = [max(0.001,s-m) for s,m in zip(sizes,self.MINIMUMS)]

    def column_ratios(self):
        return list(self._ratios)

    def selectionCommand(self,index,event=None):
        flags = super().selectionCommand(index,event)
        if index.isValid():
            flags |= QItemSelectionModel.SelectionFlag.Rows
        return flags

    def eventFilter(self,obj,event):
        if obj is self.viewport() and event.type() == QEvent.Type.Resize and not self._pending:
            self._pending = True
            self._resize_timer.start(0)
        return super().eventFilter(obj,event)
