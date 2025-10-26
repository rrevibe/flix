from PyQt5.QtWidgets import (
    QApplication, QWidget, QTabWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QCheckBox, QSlider, QComboBox, QFrame, QSpacerItem, QSizePolicy, QPushButton
)
from PyQt5.QtCore import Qt, QPoint
from PyQt5.QtGui import QColor, QFont, QPainter
import sys

class CustomTabWidget(QTabWidget):
    def __init__(self):
        super().__init__()
        self.setStyleSheet(f"""
            QTabWidget::pane {{
                border: none;
                background: {DARK_BLUE};
            }}
            QTabBar {{
                background: {DARK_BLUE};
            }}
            QTabBar::tab {{
                background: {LIGHT_BLUE};
                color: {TEXT_COLOR};
                padding: 6px 20px;
                border: none;
                min-width: 80px;
                font-family: 'Segoe UI';
                font-size: 13px;
                margin-right: 2px;
                margin-bottom: 2px;
            }}
            QTabBar::tab:hover {{
                background: {HIGHLIGHT_BLUE};
            }}
            QTabBar::tab:selected {{
                background: {ACCENT_COLOR};
                color: white;
                font-weight: bold;
            }}
        """)

class FeatureGroup(QGroupBox):
    def __init__(self, title=""):
        super().__init__()
        self.setStyleSheet(f"""
            QGroupBox {{
                border: none;
                margin-top: 4px;
                padding-top: 4px;
            }}
            QCheckBox {{
                color: {TEXT_COLOR};
                font-family: 'Segoe UI';
                font-size: 13px;
                spacing: 6px;
                padding: 2px;
            }}
            QCheckBox::indicator {{
                width: 14px;
                height: 14px;
                background: {LIGHT_BLUE};
                border: none;
                border-radius: 2px;
            }}
            QCheckBox::indicator:checked {{
                background: {ACCENT_COLOR};
                image: url(checkmark.png);
            }}
            QCheckBox::indicator:hover {{
                background: {HIGHLIGHT_BLUE};
            }}
            QLabel {{
                color: {TEXT_COLOR};
                font-family: 'Segoe UI';
                font-size: 13px;
            }}
        """)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Discord")
        self.setFixedSize(350, 450)  # Exact size from reference
        
        # Set window style
        self.setStyleSheet(f"""
            QMainWindow {{
                background: {DARK_BLUE};
            }}
            QWidget {{
                background: {DARK_BLUE};
            }}
            QSlider::groove:horizontal {{
                border: none;
                height: 4px;
                background: {LIGHT_BLUE};
                margin: 0;
                border-radius: 2px;
            }}
            QSlider::handle:horizontal {{
                background: {ACCENT_COLOR};
                border: none;
                width: 12px;
                height: 12px;
                margin: -4px 0;
                border-radius: 6px;
            }}
            QSlider::handle:horizontal:hover {{
                background: white;
            }}
            QPushButton {{
                background: {LIGHT_BLUE};
                color: {TEXT_COLOR};
                border: none;
                padding: 6px 12px;
                font-family: 'Segoe UI';
                font-size: 13px;
                border-radius: 2px;
                text-align: left;
            }}
            QPushButton:hover {{
                background: {HIGHLIGHT_BLUE};
            }}
            QLineEdit {{
                background: {LIGHT_BLUE};
                color: {TEXT_COLOR};
                border: none;
                padding: 6px 8px;
                font-family: 'Segoe UI';
                font-size: 13px;
                border-radius: 2px;
            }}
            QComboBox {{
                background: {LIGHT_BLUE};
                color: {TEXT_COLOR};
                border: none;
                padding: 6px 8px;
                font-family: 'Segoe UI';
                font-size: 13px;
                border-radius: 2px;
            }}
            QComboBox::drop-down {{
                border: none;
                width: 20px;
            }}
            QComboBox::down-arrow {{
                image: url(dropdown.png);
                width: 12px;
                height: 12px;
            }}
            QComboBox QAbstractItemView {{
                background: {LIGHT_BLUE};
                color: {TEXT_COLOR};
                selection-background-color: {HIGHLIGHT_BLUE};
                border: none;
            }}
        """)

        # Create main widget and layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Create tab widget
        tabs = CustomTabWidget()
        layout.addWidget(tabs)

        # Combat Tab
        combat_tab = QWidget()
        combat_layout = QVBoxLayout(combat_tab)
        combat_layout.setContentsMargins(16, 16, 16, 16)
        combat_layout.setSpacing(8)

        # Aimbot
        aimbot_group = FeatureGroup()
        aimbot_layout = QVBoxLayout(aimbot_group)
        aimbot_check = QCheckBox("Aimbot")
        aimbot_layout.addWidget(aimbot_check)
        combat_layout.addWidget(aimbot_group)

        # Aimbot Settings Group (initially hidden)
        self.aimbot_settings = QWidget()
        aimbot_settings_layout = QVBoxLayout(self.aimbot_settings)
        aimbot_settings_layout.setContentsMargins(24, 0, 16, 16)

        # Add Aimbot Settings
        keybind_btn = QPushButton("Keybind: Left Mouse")
        aimbot_settings_layout.addWidget(keybind_btn)

        mode_combo = QComboBox()
        mode_combo.addItems(["Hold", "Toggle"])
        aimbot_settings_layout.addWidget(mode_combo)

        # Add sliders
        for name in ["Aim Speed", "FOV", "Accuracy"]:
            slider_layout = QHBoxLayout()
            label = QLabel(name)
            label.setStyleSheet(f"color: {TEXT_COLOR}; font-family: Segoe UI; font-size: 12px;")
            slider = QSlider(Qt.Horizontal)
            slider_layout.addWidget(label)
            slider_layout.addWidget(slider)
            aimbot_settings_layout.addLayout(slider_layout)

        # Add checkboxes
        for name in ["Smooth Aim", "Prediction", "Ignore Team", "Ignore Dead"]:
            check = QCheckBox(name)
            aimbot_settings_layout.addWidget(check)

        combat_layout.addWidget(self.aimbot_settings)
        self.aimbot_settings.hide()

        # Triggerbot
        trigger_group = FeatureGroup()
        trigger_layout = QVBoxLayout(trigger_group)
        trigger_check = QCheckBox("Triggerbot")
        trigger_layout.addWidget(trigger_check)
        combat_layout.addWidget(trigger_group)

        # Triggerbot Settings (initially hidden)
        self.trigger_settings = QWidget()
        trigger_settings_layout = QVBoxLayout(self.trigger_settings)
        trigger_settings_layout.setContentsMargins(24, 0, 16, 16)

        # Add Triggerbot settings
        delay_layout = QHBoxLayout()
        delay_label = QLabel("Trigger Delay")
        delay_label.setStyleSheet(f"color: {TEXT_COLOR}; font-family: Segoe UI; font-size: 12px;")
        delay_slider = QSlider(Qt.Horizontal)
        delay_layout.addWidget(delay_label)
        delay_layout.addWidget(delay_slider)
        trigger_settings_layout.addLayout(delay_layout)

        trigger_fov = QCheckBox("Draw FOV Circle")
        trigger_settings_layout.addWidget(trigger_fov)

        fov_layout = QHBoxLayout()
        fov_label = QLabel("FOV Radius")
        fov_label.setStyleSheet(f"color: {TEXT_COLOR}; font-family: Segoe UI; font-size: 12px;")
        fov_slider = QSlider(Qt.Horizontal)
        fov_layout.addWidget(fov_label)
        fov_layout.addWidget(fov_slider)
        trigger_settings_layout.addLayout(fov_layout)

        combat_layout.addWidget(self.trigger_settings)
        self.trigger_settings.hide()

        tabs.addTab(combat_tab, "Combat")

        # Visuals Tab
        visuals_tab = QWidget()
        visuals_layout = QVBoxLayout(visuals_tab)
        visuals_layout.setContentsMargins(16, 16, 16, 16)
        visuals_layout.setSpacing(8)

        # ESP
        esp_group = FeatureGroup()
        esp_layout = QVBoxLayout(esp_group)
        esp_check = QCheckBox("ESP")
        esp_layout.addWidget(esp_check)
        visuals_layout.addWidget(esp_group)

        # ESP Settings (initially hidden)
        self.esp_settings = QWidget()
        esp_settings_layout = QVBoxLayout(self.esp_settings)
        esp_settings_layout.setContentsMargins(24, 0, 16, 16)

        # Add ESP settings
        boxes_check = QCheckBox("Show Boxes")
        esp_settings_layout.addWidget(boxes_check)

        box_size_layout = QHBoxLayout()
        box_size_label = QLabel("Box Size")
        box_size_label.setStyleSheet(f"color: {TEXT_COLOR}; font-family: Segoe UI; font-size: 12px;")
        box_size_slider = QSlider(Qt.Horizontal)
        box_size_layout.addWidget(box_size_label)
        box_size_layout.addWidget(box_size_slider)
        esp_settings_layout.addLayout(box_size_layout)

        for name in ["Ignore Team", "Ignore Dead", "NPC CHECK"]:
            check = QCheckBox(name)
            esp_settings_layout.addWidget(check)

        visuals_layout.addWidget(self.esp_settings)
        self.esp_settings.hide()

        tabs.addTab(visuals_tab, "Visuals")

        # Settings Tab (Empty)
        settings_tab = QWidget()
        tabs.addTab(settings_tab, "Settings")

        # Config Tab
        config_tab = QWidget()
        config_layout = QVBoxLayout(config_tab)
        config_layout.setContentsMargins(16, 16, 16, 16)
        config_layout.setSpacing(8)

        config_name = QLineEdit()
        config_name.setPlaceholderText("Config Name")
        config_name.setText("diddy")
        config_layout.addWidget(config_name)

        save_btn = QPushButton("Save Config")
        config_layout.addWidget(save_btn)

        load_btn = QPushButton("Load Selected")
        config_layout.addWidget(load_btn)

        config_layout.addStretch()
        tabs.addTab(config_tab, "Config")

        # Connect signals
        aimbot_check.stateChanged.connect(lambda state: self.aimbot_settings.setVisible(state == Qt.Checked))
        trigger_check.stateChanged.connect(lambda state: self.trigger_settings.setVisible(state == Qt.Checked))
        esp_check.stateChanged.connect(lambda state: self.esp_settings.setVisible(state == Qt.Checked))

        # Add an injector section at the bottom
        injector_widget = QWidget()
        injector_layout = QVBoxLayout(injector_widget)
        injector_layout.setContentsMargins(16, 0, 16, 16)
        
        injector_label = QLabel("Injector")
        injector_label.setStyleSheet(f"color: #1C82E7; font-family: Segoe UI; font-size: 12px; font-weight: bold;")
        injector_layout.addWidget(injector_label)
        
        inject_btn = QPushButton("Inject")
        injector_layout.addWidget(inject_btn)
        
        layout.addWidget(injector_widget)

if __name__ == "__main__":
    import sys
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())