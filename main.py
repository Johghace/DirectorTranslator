import random
import sys
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import (
    QApplication, QComboBox, QGroupBox, QHBoxLayout, QHeaderView,
    QLabel, QMainWindow, QMessageBox, QPushButton, QSplitter,
    QTableWidget, QTableWidgetItem, QTabWidget, QTextEdit,
    QVBoxLayout, QWidget, QListWidget, QListWidgetItem
)
from config import EXAMPLES, PLATFORMS
from translator import translate


class TranslateWorker(QThread):
    ok = pyqtSignal(dict)
    fail = pyqtSignal(str)

    def __init__(self, text, platform, style):
        super().__init__()
        self.text = text
        self.platform = platform
        self.style = style

    def run(self):
        try:
            self.ok.emit(translate(self.text, self.platform, self.style))
        except Exception as e:
            self.fail.emit(str(e))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.history = []
        self.worker = None
        self._build_ui()

    def _build_ui(self):
        self.setWindowTitle("多镜头分镜智能转译工具 V2.0")
        self.resize(1200, 750)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(self._left_panel())
        splitter.addWidget(self._right_panel())
        splitter.setSizes([400, 800])
        self.setCentralWidget(splitter)
        self.statusBar().showMessage("就绪：请输入故事或画面描述，点击转译生成分镜。")

    def _left_panel(self):
        box = QGroupBox("输入剧情 / 描述")
        lay = QVBoxLayout(box)
        self.input_edit = QTextEdit()
        self.input_edit.setPlaceholderText("例如：男主在街头奔跑。突然他停下来，看着前方。特写他震惊的眼睛。")
        self.input_edit.setMinimumHeight(200)
        lay.addWidget(self.input_edit)

        lay.addWidget(QLabel("目标平台："))
        self.platform_combo = QComboBox()
        self.platform_combo.addItems(list(PLATFORMS.keys()))
        lay.addWidget(self.platform_combo)

        row = QHBoxLayout()
        self.btn_example = QPushButton("填入示例")
        self.btn_clear = QPushButton("清空")
        row.addWidget(self.btn_example)
        row.addWidget(self.btn_clear)
        lay.addLayout(row)

        self.btn_translate = QPushButton("▶ 生成分镜")
        self.btn_translate.setMinimumHeight(45)
        self.btn_translate.setStyleSheet("background:#2563eb;color:white;font-size:16px;font-weight:bold;")
        lay.addWidget(self.btn_translate)

        self.lbl_source = QLabel("转译来源：—")
        self.lbl_source.setStyleSheet("color:gray;")
        lay.addWidget(self.lbl_source)

        self.btn_example.clicked.connect(self._fill_example)
        self.btn_clear.clicked.connect(self._clear)
        self.btn_translate.clicked.connect(self._on_translate)
        return box

    def _right_panel(self):
        self.tabs = QTabWidget()

        # Tab1: 分镜表格
        t1 = QWidget()
        l1 = QVBoxLayout(t1)
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["镜头", "画面内容", "景别", "运镜", "光影", "平台提示词"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        l1.addWidget(self.table)

        self.btn_copy_row = QPushButton("复制选中行的提示词")
        self.btn_copy_row.clicked.connect(self._copy_row)
        l1.addWidget(self.btn_copy_row)
        self.tabs.addTab(t1, "分镜表格")

        # Tab2: 完整提示词
        t2 = QWidget()
        l2 = QVBoxLayout(t2)
        self.prompt_edit = QTextEdit()
        self.prompt_edit.setReadOnly(True)
        l2.addWidget(self.prompt_edit)
        self.tabs.addTab(t2, "全部提示词")

        return self.tabs

    def _fill_example(self):
        self.input_edit.setPlainText(random.choice(EXAMPLES))

    def _clear(self):
        self.input_edit.clear()
        self.table.setRowCount(0)
        self.prompt_edit.clear()
        self.lbl_source.setText("转译来源：—")

    def _on_translate(self):
        text = self.input_edit.toPlainText().strip()
        if not text:
            QMessageBox.warning(self, "提示", "请输入内容")
            return
        self.btn_translate.setEnabled(False)
        self.btn_translate.setText("拆解分镜中...")
        self.table.setRowCount(0)
        self.prompt_edit.clear()

        self.worker = TranslateWorker(text, PLATFORMS[self.platform_combo.currentText()], "")
        self.worker.ok.connect(self._on_ok)
        self.worker.fail.connect(lambda msg: QMessageBox.critical(self, "错误", msg))
        self.worker.finished.connect(self._on_finished)
        self.worker.start()

    def _on_ok(self, data: dict):
        shots = data.get("分镜列表", [])
        self.lbl_source.setText(f"转译来源：{data.get('_source', '未知')}")
        self.table.setRowCount(len(shots))

        all_prompts = []
        for row, shot in enumerate(shots):
            self.table.setItem(row, 0, QTableWidgetItem(shot.get("镜头序号", "")))
            self.table.setItem(row, 1, QTableWidgetItem(shot.get("画面内容", "")))
            self.table.setItem(row, 2, QTableWidgetItem(shot.get("景别", "")))
            self.table.setItem(row, 3, QTableWidgetItem(shot.get("运镜", "")))
            self.table.setItem(row, 4, QTableWidgetItem(shot.get("光影色彩", "")))
            self.table.setItem(row, 5, QTableWidgetItem(shot.get("平台提示词", "")))

            all_prompts.append(f"{shot.get('镜头序号')}：{shot.get('平台提示词')}")

        self.prompt_edit.setPlainText("\n\n".join(all_prompts))
        self.statusBar().showMessage(f"成功生成 {len(shots)} 个镜头")

    def _on_finished(self):
        self.btn_translate.setEnabled(True)
        self.btn_translate.setText("▶ 生成分镜")
        self.worker = None

    def _copy_row(self):
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.information(self, "提示", "请先点击选中表格里的某一行")
            return
        prompt = self.table.item(row, 5).text()
        QApplication.clipboard().setText(prompt)
        self.statusBar().showMessage(f"已复制第 {row + 1} 行的提示词")


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    w = MainWindow()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()