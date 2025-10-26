import sys
from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                           QTabWidget, QCheckBox, QPushButton, QComboBox,
                           QSlider, QLabel, QLineEdit, QSpacerItem, QSizePolicy,
                           QApplication)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QPalette, QColor
from threading import Thread
import callbacks

class ConnectedWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Discord")
        self.setFixedSize(350, 500)
        
        # Disable controls until injection is successful
        self.controls_enabled = False
        
        # Create main widget and layout
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QVBoxLayout(main_widget)
        main_layout.setContentsMargins(8, 8, 8, 8)
        
        # Create tab widget
        self.tabs = QTabWidget()
        
        # Combat Tab
        combat_tab = QWidget()
        combat_layout = QVBoxLayout(combat_tab)
        
        # Aimbot Section
        self.aimbot_check = QCheckBox("Aimbot")
        combat_layout.addWidget(self.aimbot_check)
        
        # Aimbot Settings
        self.aimbot_settings = QWidget()
        aimbot_settings_layout = QVBoxLayout(self.aimbot_settings)
        aimbot_settings_layout.setContentsMargins(20, 0, 0, 0)
        
        self.keybind_btn = QPushButton("Keybind: Left Mouse")
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["Hold", "Toggle"])
        
        self.aim_speed_slider = QSlider(Qt.Horizontal)
        aim_speed_label = QLabel("Aim Speed")
        self.fov_slider = QSlider(Qt.Horizontal)
        fov_label = QLabel("FOV")
        self.accuracy_slider = QSlider(Qt.Horizontal)
        accuracy_label = QLabel("Accuracy")
        
        self.smooth_check = QCheckBox("Smooth Aim")
        self.prediction_check = QCheckBox("Prediction")
        self.ignore_team_check = QCheckBox("Ignore Team")
        self.ignore_dead_check = QCheckBox("Ignore Dead")
        
        aimbot_settings_layout.addWidget(self.keybind_btn)
        aimbot_settings_layout.addWidget(self.mode_combo)
        aimbot_settings_layout.addWidget(aim_speed_label)
        aimbot_settings_layout.addWidget(self.aim_speed_slider)
        aimbot_settings_layout.addWidget(fov_label)
        aimbot_settings_layout.addWidget(self.fov_slider)
        aimbot_settings_layout.addWidget(accuracy_label)
        aimbot_settings_layout.addWidget(self.accuracy_slider)
        aimbot_settings_layout.addWidget(self.smooth_check)
        aimbot_settings_layout.addWidget(self.prediction_check)
        aimbot_settings_layout.addWidget(self.ignore_team_check)
        aimbot_settings_layout.addWidget(self.ignore_dead_check)
        
        combat_layout.addWidget(self.aimbot_settings)
        self.aimbot_settings.hide()
        
        # Triggerbot Section
        combat_layout.addSpacing(5)
        self.trigger_check = QCheckBox("Triggerbot")
        combat_layout.addWidget(self.trigger_check)
        
        # Triggerbot Settings
        self.trigger_settings = QWidget()
        trigger_settings_layout = QVBoxLayout(self.trigger_settings)
        trigger_settings_layout.setContentsMargins(20, 0, 0, 0)
        
        self.trigger_delay_slider = QSlider(Qt.Horizontal)
        trigger_delay_label = QLabel("Trigger Delay (s)")
        self.trigger_fov_check = QCheckBox("Draw FOV Circle")
        self.trigger_fov_radius = QSlider(Qt.Horizontal)
        trigger_fov_radius_label = QLabel("FOV Radius (px)")
        
        trigger_settings_layout.addWidget(trigger_delay_label)
        trigger_settings_layout.addWidget(self.trigger_delay_slider)
        trigger_settings_layout.addWidget(self.trigger_fov_check)
        trigger_settings_layout.addWidget(trigger_fov_radius_label)
        trigger_settings_layout.addWidget(self.trigger_fov_radius)
        
        combat_layout.addWidget(self.trigger_settings)
        self.trigger_settings.hide()
        
        # Add spacer at bottom of combat tab
        combat_layout.addStretch()
        
        # Visuals Tab
        visuals_tab = QWidget()
        visuals_layout = QVBoxLayout(visuals_tab)
        
        # ESP Section
        self.esp_check = QCheckBox("ESP")
        visuals_layout.addWidget(self.esp_check)
        
        # ESP Settings
        self.esp_settings = QWidget()
        esp_settings_layout = QVBoxLayout(self.esp_settings)
        esp_settings_layout.setContentsMargins(20, 0, 0, 0)
        
        self.boxes_check = QCheckBox("Show Boxes")
        self.box_size_slider = QSlider(Qt.Horizontal)
        box_size_label = QLabel("Box Size")
        self.esp_ignore_team = QCheckBox("Ignore Team")
        self.esp_ignore_dead = QCheckBox("Ignore Dead")
        self.npc_check = QCheckBox("NPC CHECK")
        
        esp_settings_layout.addWidget(self.boxes_check)
        esp_settings_layout.addWidget(box_size_label)
        esp_settings_layout.addWidget(self.box_size_slider)
        esp_settings_layout.addWidget(self.esp_ignore_team)
        esp_settings_layout.addWidget(self.esp_ignore_dead)
        esp_settings_layout.addWidget(self.npc_check)
        
        visuals_layout.addWidget(self.esp_settings)
        self.esp_settings.hide()
        
        # Add spacer at bottom of visuals tab
        visuals_layout.addStretch()
        
        # Settings Tab (Empty)
        settings_tab = QWidget()
        
        # Config Tab
        config_tab = QWidget()
        config_layout = QVBoxLayout(config_tab)
        
        self.config_name = QLineEdit()
        self.config_name.setPlaceholderText("diddy")
        config_layout.addWidget(QLabel("Config Name"))
        config_layout.addWidget(self.config_name)
        
        config_layout.addSpacing(5)
        
        self.save_config_btn = QPushButton("Save Config")
        self.load_config_btn = QPushButton("Load Selected")
        config_layout.addWidget(self.save_config_btn)
        config_layout.addWidget(self.load_config_btn)
        
        # Add spacer at bottom of config tab
        config_layout.addStretch()
        
        # Add all tabs
        self.tabs.addTab(combat_tab, "Combat")
        self.tabs.addTab(visuals_tab, "Visuals")
        self.tabs.addTab(settings_tab, "Settings")
        self.tabs.addTab(config_tab, "Config")
        self.tabs.hide()
        
        # Add tabs to main layout
        main_layout.addWidget(self.tabs)
        
        # Injector Section
        self.inject_label = QLabel("Injector")
        palette = self.inject_label.palette()
        palette.setColor(QPalette.WindowText, QColor(28, 130, 207))
        self.inject_label.setPalette(palette)
        
        self.inject_btn = QPushButton("Inject")
        
        main_layout.addWidget(self.inject_label)
        main_layout.addWidget(self.inject_btn)

        # Set dark theme colors
        self.set_dark_theme()
        
        # Connect signals and set up timers
        self.connect_signals()
        self.setup_timers()

    def set_dark_theme(self):
        # Dark theme colors
        bg_color = QColor(26, 26, 36)
        text_color = QColor(200, 200, 200)
        accent_color = QColor(40, 40, 80)
        accent_hover = QColor(45, 45, 90)
        accent_active = QColor(50, 50, 100)
        frame_bg = QColor(35, 35, 65)
        
        # Create and set stylesheet
        self.setStyleSheet(f"""
            QMainWindow, QWidget {{
                background-color: {bg_color.name()};
                color: {text_color.name()};
            }}
            
            QTabWidget::pane {{
                border: none;
                background: {bg_color.name()};
            }}
            
            QTabBar::tab {{
                background: {accent_color.name()};
                color: {text_color.name()};
                padding: 8px 12px;
                border: none;
                margin-right: 2px;
            }}
            
            QTabBar::tab:hover {{
                background: {accent_hover.name()};
            }}
            
            QTabBar::tab:selected {{
                background: {accent_active.name()};
            }}
            
            QPushButton {{
                background-color: {accent_color.name()};
                color: {text_color.name()};
                border: none;
                padding: 5px 10px;
                border-radius: 3px;
            }}
            
            QPushButton:hover {{
                background-color: {accent_hover.name()};
            }}
            
            QPushButton:pressed {{
                background-color: {accent_active.name()};
            }}
            
            QCheckBox {{
                color: {text_color.name()};
            }}
            
            QCheckBox::indicator {{
                width: 15px;
                height: 15px;
                background: {frame_bg.name()};
                border-radius: 3px;
            }}
            
            QCheckBox::indicator:checked {{
                background: {accent_active.name()};
                image: url(checkmark.png);
            }}
            
            QComboBox {{
                background: {frame_bg.name()};
                color: {text_color.name()};
                border: none;
                border-radius: 3px;
                padding: 5px;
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
            
            QSlider::groove:horizontal {{
                border: none;
                height: 6px;
                background: {frame_bg.name()};
                border-radius: 3px;
            }}
            
            QSlider::handle:horizontal {{
                background: {accent_active.name()};
                width: 16px;
                margin: -5px 0;
                border-radius: 8px;
            }}
            
            QSlider::handle:horizontal:hover {{
                background: {accent_hover.name()};
            }}
            
            QLineEdit {{
                background: {frame_bg.name()};
                color: {text_color.name()};
                border: none;
                border-radius: 3px;
                padding: 5px;
            }}
        """)

    def connect_signals(self):
        # Combat Tab - Aimbot
        self.aimbot_check.stateChanged.connect(lambda v: callbacks.aimbot_callback(self, v == Qt.Checked))
        self.keybind_btn.clicked.connect(lambda: self.keybind_btn.setText(callbacks.keybind_callback()))
        self.mode_combo.currentTextChanged.connect(lambda v: callbacks.aimbot_mode_callback(self, v))
        self.aim_speed_slider.valueChanged.connect(
            lambda v: callbacks.aimbot_speed_callback(self, v/100.0))
        self.fov_slider.valueChanged.connect(
            lambda v: callbacks.aimbot_fov_callback(self, v))
        self.accuracy_slider.valueChanged.connect(
            lambda v: callbacks.aimbot_accuracy_callback(self, v/100.0))
        self.smooth_check.stateChanged.connect(
            lambda v: callbacks.smooth_callback(self, v == Qt.Checked))
        self.prediction_check.stateChanged.connect(
            lambda v: callbacks.prediction_callback(self, v == Qt.Checked))
        self.ignore_team_check.stateChanged.connect(
            lambda v: callbacks.aimbot_ignoreteam_callback(self, v == Qt.Checked))
        self.ignore_dead_check.stateChanged.connect(
            lambda v: callbacks.aimbot_ignoredead_callback(self, v == Qt.Checked))

        # Combat Tab - Triggerbot
        self.trigger_check.stateChanged.connect(lambda v: callbacks.triggerbot_callback(self, v == Qt.Checked))
        self.trigger_delay_slider.valueChanged.connect(
            lambda v: callbacks.triggerbot_delay_callback(self, v/1000.0))
        self.trigger_fov_check.stateChanged.connect(
            lambda v: callbacks.fov_circle_callback(self, v == Qt.Checked))
        self.trigger_fov_radius.valueChanged.connect(
            lambda v: callbacks.fov_radius_callback(self, v))

        # Visuals Tab - ESP
        self.esp_check.stateChanged.connect(lambda v: callbacks.esp_callback(self, v == Qt.Checked))
        self.boxes_check.stateChanged.connect(
            lambda v: callbacks.esp_boxes_callback(self, v == Qt.Checked))
        self.box_size_slider.valueChanged.connect(
            lambda v: callbacks.esp_box_size_callback(self, v))
        self.esp_ignore_team.stateChanged.connect(
            lambda v: callbacks.esp_ignoreteam_callback(self, v == Qt.Checked))
        self.esp_ignore_dead.stateChanged.connect(
            lambda v: callbacks.esp_ignoredead_callback(self, v == Qt.Checked))
        self.npc_check.stateChanged.connect(
            lambda v: callbacks.npc_check_callback(self, v == Qt.Checked))

        # Injector
        self.inject_btn.clicked.connect(callbacks.inject_callback)

        # Set initial slider ranges
        self.aim_speed_slider.setRange(50, 100)
        self.fov_slider.setRange(60, 180)
        self.accuracy_slider.setRange(80, 100)
        self.trigger_delay_slider.setRange(10, 500)  # 0.01s to 0.5s
        self.trigger_fov_radius.setRange(50, 1000)
        self.box_size_slider.setRange(10, 50)

    def setup_timers(self):
        # Title changer timer
        self.title_timer = QTimer()
        self.title_timer.timeout.connect(self.update_title)
        self.title_timer.start(100)  # Update every 100ms

    def update_title(self):
        self.setWindowTitle(callbacks.generate_random_title())

    def showMainFeatures(self):
        """Show the main UI features after successful injection"""
        self.tabs.show()  # Show main tabs
        self.inject_label.hide()  # Hide injector text
        self.inject_btn.hide()  # Hide inject button

        # Show settings in default state
        self.aimbot_settings.hide()
        self.trigger_settings.hide()
        self.esp_settings.hide()

        # Reset checkboxes to default state
        self.aimbot_check.setChecked(False)
        self.trigger_check.setChecked(False)
        self.esp_check.setChecked(False)
        
        # Set default slider values
        self.aim_speed_slider.setValue(75)  # 75% default speed
        self.fov_slider.setValue(120)  # 120 default FOV
        self.accuracy_slider.setValue(90)  # 90% default accuracy
        self.box_size_slider.setValue(20)  # Default box size

    def on_inject(self):
        """Handle injection button click"""
        print("Inject button clicked")
        if callbacks.inject_callback():
            print("Injection successful - showing main UI")
            self.showMainFeatures()
            # Initialize default settings
            self.aimbot_settings.hide()
            self.trigger_settings.hide()
            self.esp_settings.hide()
            # Enable controls after successful injection
            self.setup_post_injection()
        else:
            print("Injection failed")
            
    def setup_post_injection(self):
        """Enable and initialize controls after successful injection"""
        # Enable all controls
        self.aimbot_check.setEnabled(True)
        self.trigger_check.setEnabled(True)
        self.esp_check.setEnabled(True)
        self.npc_check.setEnabled(True)
        
        # Set default slider values
        self.aim_speed_slider.setValue(75)  # 75% default speed
        self.fov_slider.setValue(120)  # 120 default FOV
        self.accuracy_slider.setValue(90)  # 90% default accuracy
        self.box_size_slider.setValue(20)  # Default box size
        
        # Initialize NPC check state
        self.npc_check.setChecked(False)
        
    def toggle_settings_visibility(self, widget, visible):
        if hasattr(self, widget):
            getattr(self, widget).setVisible(visible)

def run(esp_process, init_func, main_module=None):
    # Set global callbacks first
    callbacks.set_callbacks(esp_process, init_func, main_module)
    
    # Initialize UI
    app = QApplication(sys.argv)
    window = ConnectedWindow()
    window.show()
    
    # Set up ESP message handler
    def handle_esp_messages():
        while True:
            try:
                if esp_process and hasattr(esp_process, 'stdout'):
                    line = esp_process.stdout.readline().strip()
                    if line == 'injection_success':
                        window.showMainFeatures()
            except Exception:
                pass
    
    # Start ESP message handler thread
    Thread(target=handle_esp_messages, daemon=True).start()
    
    # Run the event loop
    return app.exec_()