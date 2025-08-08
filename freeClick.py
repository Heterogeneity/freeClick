import sys
import threading

import keyboard
import pyautogui
from PyQt6.QtCore import QThread, QObject, pyqtSignal, QTimer
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QTableWidget, QPushButton, QSpinBox, QDialog, QFormLayout,
    QTableWidgetItem, QMessageBox
)
from pynput import mouse


# if sys.platform == 'win32':
#     ctypes.windll.shcore.SetProcessDpiAwarenewss(2)


class AddPointDialog(QDialog):
    coordinate_captured = pyqtSignal(int, int)
    
    #     对话框
    def __init__(self):
        super().__init__()
        self.coordinate_captured.connect(self.update_coordinates)
        self.setWindowTitle("添加点")
        layout = QFormLayout(self)
        self.xInput = QSpinBox()
        self.xInput.setRange(0, 10000)
        self.yInput = QSpinBox()
        self.yInput.setRange(0, 10000)
        self.intInput = QSpinBox()
        self.intInput.setRange(0, 100000)
        layout.addRow("X坐标：", self.xInput)
        layout.addRow("Y坐标：", self.yInput)
        layout.addRow("间隔（ms）", self.intInput)
        btnBox = QWidget(self)
        hbox = QVBoxLayout(btnBox)
        okBtn = QPushButton("确定")
        addBtn = QPushButton("添加点位")
        okBtn.clicked.connect(self.accept)
        addBtn.clicked.connect(self.listen_mouse_click_once)
        hbox.addWidget(okBtn)
        hbox.addWidget(addBtn)
        layout.addRow(btnBox)

    def listen_mouse_click_once(self):
        def on_click(x, y, button, pressed):
            if pressed and button.name == 'left':
                print(f"记录坐标：{x}, {y}")
                self.coordinate_captured.emit(x, y)  # 发出信号
                return False  # 停止监听

        threading.Thread(
            target=lambda: mouse.Listener(on_click=on_click).run(),
            daemon=True
        ).start()

    def update_coordinates(self, x, y):
        self.xInput.setValue(x)
        self.yInput.setValue(y)


class Worker(QObject):
    finished = pyqtSignal()

    # 循环点击
    def __init__(self, points):
        super().__init__()
        self.points = points  # [(x,y,ms)]
        self._running = True

    def stop(self):
        self._running = False

    def run(self):
        while self._running:
            for x, y, interval in self.points:
                if keyboard.is_pressed("q"):
                    print("检测到停止")
                    self._running = False
                    break
                if not self._running:
                    break
                try:
                    print(x, y, interval, "开始点击。。。。")
                    pyautogui.click(x, y)
                    QThread.msleep(interval)
                except Exception as e:
                    print(e)
        self.finished.emit()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("连点器初版")
        central = QWidget(self)
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        self.table = QTableWidget(0, 3, self)
        self.table.setHorizontalHeaderLabels(["X", "Y", "间隔(ms)"])
        layout.addWidget(self.table)

        btnLayout = QWidget(self)
        hbox = QVBoxLayout(btnLayout)
        addBtn = QPushButton("添加点")
        delBtn = QPushButton("删除选中点")
        self.startBtn = QPushButton("开始")
        self.stopBtn = QPushButton("停止")

        addBtn.clicked.connect(self.add_point)
        delBtn.clicked.connect(self.del_point)
        self.startBtn.clicked.connect(self.start_click)
        self.stopBtn.clicked.connect(self.stop_click)

        hbox.addWidget(addBtn)
        hbox.addWidget(delBtn)
        hbox.addWidget(self.startBtn)
        hbox.addWidget(self.stopBtn)
        layout.addWidget(btnLayout)
        self.thread = None
        self.worker = None

    def add_point(self):
        dlg = AddPointDialog()
        if dlg.exec():
            x = dlg.xInput.value()
            y = dlg.yInput.value()
            interval = dlg.intInput.value()
            row = self.table.rowCount()
            self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(str(x)))
            self.table.setItem(row, 1, QTableWidgetItem(str(y)))
            self.table.setItem(row, 2, QTableWidgetItem(str(interval)))

    def start_click(self):
        points = []
        for row in range(self.table.rowCount()):
            x = int(self.table.item(row, 0).text())
            y = int(self.table.item(row, 1).text())
            interval = int(self.table.item(row, 2).text())
            print(x, y, interval)
            points.append((x, y, interval))
        if not points:
            QMessageBox.warning(self, "提示", "至少添加一个点击点")
            return

        self.worker = Worker(points)
        self.thread = QThread()
        self.worker.moveToThread(self.thread)

        self.thread.started.connect(self.worker.run)
        self.worker.finished.connect(self.thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)
        self.thread.finished.connect(self.thread.deleteLater)

        self.startBtn.setEnabled(False)
        self.worker.finished.connect(lambda: self.startBtn.setEnabled(True))

        self.thread.start()

    def del_point(self):
        selected_rows = set()
        for item in self.table.selectedItems():
            selected_rows.add(item.row())  # 正确方法是 row()

        # 为防止删除后索引错乱，从大到小删除行
        for row in sorted(selected_rows, reverse=True):
            self.table.removeRow(row)

    def stop_click(self):
        if self.worker:
            self.worker.stop()


if __name__ == "__main__":
    print("屏幕分辨率：", pyautogui.size())
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
