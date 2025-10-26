from PyQt5.QtWidgets import (
    QApplication, QWidget, QTabWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QCheckBox, QSlider, QComboBox, QFrame, QSpacerItem, QSizePolicy
)
from PyQt5.QtCore import Qt, QPoint
from PyQt5.QtGui import QColor, QFont, QPainter
import sys


class PinkSlider(QSlider):
    def __init__(self, orientation=Qt.Horizontal):
        super().__init__(orientation)
        self.setMinimum(0)
        self.setMaximum(100)
        self.setValue(50)
        self.setFixedHeight(25)
        self.setStyleSheet("background: transparent;")

    def paintEvent(self, event):
        painter = QPainter(self)
        w, h = self.width(), self.height()
        handle_x = int(self.value() / 100 * w)

        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(40, 40, 40))
        painter.drawRect(0, h // 2 - 3, w, 6)

        painter.setBrush(QColor(255, 105, 180))
        painter.drawRect(0, h // 2 - 3, handle_x, 6)

        painter.setPen(QColor(255, 255, 255))
        painter.setFont(QFont("Consolas", 8))
        painter.drawText(self.rect(), Qt.AlignCenter, f"{self.value():.1f}")


class DraggableTopBar(QFrame):
    def __init__(self, parent):
        super().__init__(parent)
        self.setFixedHeight(25)
        self.setStyleSheet("""
            background-color: rgb(20, 20, 20);
            color: white;
            font: 10pt 'Consolas';
        """)
        self.title = QLabel("echo.cc - private", self)
        self.title.move(10, 4)
        self.start = QPoint(0, 0)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.start = event.globalPos()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.LeftButton:
            self.window().move(self.window().pos() + event.globalPos() - self.start)
            self.start = event.globalPos()


class GlowGroup(QFrame):
    def __init__(self, title):
        super().__init__()
        self.title = QLabel(f"  {title}", self)
        self.title.setFont(QFont("Consolas", 9, QFont.Bold))
        self.title.setStyleSheet("color: white;")
        self.setStyleSheet("""
            QFrame {
                border: 1px solid rgb(60, 60, 60);
                background-color: rgb(15, 15, 15);
                border-radius: 4px;
            }
            QFrame:hover {
                border: 1px solid rgb(255, 105, 180);
            }
        """)

    def resizeEvent(self, event):
        self.title.move(5, 0)


class CustomCheckbox(QCheckBox):
    def __init__(self, text):
        super().__init__(text)
        self.setStyleSheet("""
            QCheckBox {
                spacing: 5px;
                color: white;
                font: 9pt 'Consolas';
            }
            QCheckBox::indicator {
                width: 12px;
                height: 12px;
                border: 1px solid rgb(255, 105, 180);
                background: black;
            }
            QCheckBox::indicator:checked {
                background-color: black;
                border: 1px solid rgb(255, 105, 180);
            }
            QCheckBox::indicator:checked::before {
                content: '';
                position: absolute;
                left: 3px;
                top: 3px;
                width: 6px;
                height: 6px;
                background-color: rgb(255, 105, 180);
            }
        """)


class CombatTab(QWidget):
    def __init__(self):
        super().__init__()
        base_layout = QVBoxLayout()
        base_layout.setSpacing(10)

        content_layout = QHBoxLayout()
        content_layout.setSpacing(10)

        # LEFT SIDE
        left = QVBoxLayout()
        left.setSpacing(10)

        aimbot_box = GlowGroup("Aimbot")
        aimbot_layout = QVBoxLayout()
        aimbot_layout.setContentsMargins(10, 20, 10, 10)
        aimbot_layout.setSpacing(6)
        aimbot_layout.addWidget(CustomCheckbox("Aimbot"))
        aimbot_layout.addWidget(CustomCheckbox("Sticky Aim"))
        combo = QComboBox()
        combo.addItems(["Camera", "Mouse"])
        combo.setStyleSheet("""
            QComboBox {
                background-color: rgb(25,25,25);
                color: white;
                border: 1px solid rgb(60,60,60);
                height: 20px;
            }
            QComboBox:hover {
                border: 1px solid rgb(255,105,180);
            }
        """)
        aimbot_layout.addWidget(combo)
        aimbot_box.setLayout(aimbot_layout)

        smoothing_box = GlowGroup("Smoothing")
        smoothing_layout = QVBoxLayout()
        smoothing_layout.setContentsMargins(10, 20, 10, 10)
        smoothing_layout.setSpacing(6)
        smoothing_layout.addWidget(CustomCheckbox("Smoothing"))
        smoothing_layout.addWidget(PinkSlider())
        smoothing_layout.addWidget(PinkSlider())
        smoothing_box.setLayout(smoothing_layout)

        predictions_box = GlowGroup("Predictions")
        predictions_layout = QVBoxLayout()
        predictions_layout.setContentsMargins(10, 20, 10, 10)
        predictions_layout.setSpacing(6)
        predictions_layout.addWidget(CustomCheckbox("Predictions"))
        predictions_layout.addWidget(PinkSlider())
        predictions_layout.addWidget(PinkSlider())
        predictions_box.setLayout(predictions_layout)

        left.addWidget(aimbot_box)
        left.addWidget(smoothing_box)
        left.addWidget(predictions_box)

        # RIGHT SIDE (FOV BOX)
        fov_box = GlowGroup("Aimbot FOV")
        fov_layout = QVBoxLayout()
        fov_layout.setContentsMargins(10, 20, 10, 10)
        fov_layout.setSpacing(6)
        fov_layout.addWidget(CustomCheckbox("Show FOV"))
        fov_layout.addWidget(CustomCheckbox("Use FOV"))
        QPainter.painter.drawText(self.rect(), Qt.AlignCenter, "Custom Painted Text")
        fov_layout.addWidget(QLabel("FOV Radius"))
        fov_layout.addWidget(PinkSlider())
        fov_layout.addWidget(CustomCheckbox("FOV Glow"))
        fov_box.setLayout(fov_layout)

        # Add spacer under to keep it pinned top-right
        right_layout = QVBoxLayout()
        right_layout.addWidget(fov_box)
        right_layout.addSpacerItem(QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding))

        content_layout.addLayout(left)
        content_layout.addLayout(right_layout)
        base_layout.addLayout(content_layout)

        self.setLayout(base_layout)


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint)
        self.setStyleSheet("background-color: rgb(10,10,10);")
        self.resize(770, 480)

        main_layout = QVBoxLayout(self)
        self.top_bar = DraggableTopBar(self)
        main_layout.addWidget(self.top_bar)

        tabs = QTabWidget()
        tabs.setTabPosition(QTabWidget.North)
        tabs.setStyleSheet("""
            QTabWidget::pane {
                border: none;
            }
            QTabBar::tab {
                background: rgb(15,15,15);
                color: white;
                min-width: 100px;
                padding: 5px;
                font: 9pt 'Consolas';
            }
            QTabBar::tab:hover {
                background: rgb(30,30,30);
                border-bottom: 2px solid rgb(255,105,180);
            }
            QTabBar::tab:selected {
                background: rgb(25,25,25);
                border-bottom: 2px solid rgb(255,105,180);
            }
        """)

        tabs.addTab(CombatTab(), "Combat")
        tabs.addTab(QWidget(), "Silent Aim")
        tabs.addTab(QWidget(), "Triggerbot")
        tabs.addTab(QWidget(), "Visuals")
        tabs.addTab(QWidget(), "Rage")
        tabs.addTab(QWidget(), "Settings")

        main_layout.addWidget(tabs)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())
