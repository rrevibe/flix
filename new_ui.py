from PyQt5.QtWidgets import (
    QApplication, QWidget, QTabWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QCheckBox, QSlider, QComboBox, QFrame, QSpacerItem, QSizePolicy, QPushButton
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
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Draw the track
        track_rect = self.rect()
        track_rect.setHeight(4)
        track_rect.moveCenter(self.rect().center())
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(60, 60, 60))
        painter.drawRoundedRect(track_rect, 2, 2)
        
        # Draw the handle
        handle_pos = self.style().sliderPositionFromValue(self.minimum(), self.maximum(),
                                                         self.value(), self.width())
        handle_rect = track_rect.adjusted(0, -8, 0, 8)
        handle_rect.setWidth(16)
        handle_rect.moveLeft(handle_pos - 8)
        painter.setBrush(QColor(255, 105, 180))
        painter.drawRoundedRect(handle_rect, 8, 8)
        painter.end()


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
                width: 18px;
                height: 18px;
            }
        """)

    def paintEvent(self, event):
        from PyQt5.QtWidgets import QStyleOptionButton
        painter = QPainter(self)
        opt = QStyleOptionButton()
        opt.initFrom(self)
        indicator_rect = self.style().subElementRect(self.style().SE_CheckBoxIndicator, opt, self)
        x, y, w, h = indicator_rect.x(), indicator_rect.y(), indicator_rect.width(), indicator_rect.height()
        
        # Draw custom indicator
        if self.isChecked():
            painter.setRenderHint(QPainter.Antialiasing)
            painter.setPen(QColor(255, 105, 180))
            painter.setBrush(QColor(255, 105, 180))
            painter.drawRoundedRect(x, y, w, h, 3, 3)
            # Draw white checkmark
            painter.setPen(QColor(255, 255, 255))
            painter.setBrush(Qt.NoBrush)
            check_x1 = x + w * 0.25
            check_y1 = y + h * 0.55
            check_x2 = x + w * 0.48
            check_y2 = y + h * 0.78
            check_x3 = x + w * 0.78
            check_y3 = y + h * 0.28
            painter.drawLine(check_x1, check_y1, check_x2, check_y2)
            painter.drawLine(check_x2, check_y2, check_x3, check_y3)
        else:
            painter.setRenderHint(QPainter.Antialiasing)
            painter.setPen(QColor(255, 105, 180))
            painter.setBrush(QColor(0, 0, 0))
            painter.drawRoundedRect(x, y, w, h, 3, 3)
        
        # Draw text
        text_rect = self.style().subElementRect(self.style().SE_CheckBoxContents, opt, self)
        painter.setPen(QColor(255, 255, 255))
        painter.drawText(text_rect, Qt.AlignLeft | Qt.AlignVCenter, self.text())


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

        # Aimbot group
        aimbot_box = GlowGroup("Aimbot")
        aimbot_layout = QVBoxLayout()
        aimbot_layout.setContentsMargins(10, 20, 10, 10)
        aimbot_layout.setSpacing(6)

        # Aimbot checkbox and keybind button
        aimbot_chk = CustomCheckbox("Aimbot")
        self.aimbot_checkbox = aimbot_chk
        aimbot_layout.addWidget(aimbot_chk)

        # Keybind section with horizontal layout
        keybind_layout = QHBoxLayout()
        keybind_layout.setSpacing(10)

        # Keybind button to request keybinding from main app
        keybind_btn = QPushButton("[ Left Mouse Button ]")
        keybind_btn.setStyleSheet("""
            QPushButton {
                background-color: rgb(25,25,25);
                color: rgb(255, 105, 180);
                border: 1px solid rgb(60,60,60);
                padding: 5px 15px;
                font: 9pt 'Consolas';
                margin-top: 2px;
                margin-bottom: 5px;
            }
            QPushButton:hover {
                border: 1px solid rgb(255,105,180);
            }
        """)
        self.aimbot_keybind_btn = keybind_btn
        keybind_layout.addWidget(keybind_btn)

        # Add toggle/hold combo box
        self.aimbot_mode_combo = QComboBox()
        self.aimbot_mode_combo.addItems(["Toggle", "Hold"])
        self.aimbot_mode_combo.setStyleSheet("""
            QComboBox {
                background-color: rgb(25,25,25);
                color: white;
                border: 1px solid rgb(60,60,60);
                padding: 2px 5px;
                font: 9pt 'Consolas';
                min-width: 70px;
            }
            QComboBox:hover {
                border: 1px solid rgb(255,105,180);
            }
            QComboBox::drop-down {
                border: none;
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 3px solid rgb(255,105,180);
                border-bottom: 3px solid rgb(255,105,180);
                margin-right: 6px;
                transform: rotate(-45deg);
                width: 5px;
                height: 5px;
            }
        """)
        keybind_layout.addWidget(self.aimbot_mode_combo)

        aimbot_layout.addLayout(keybind_layout)

        # Add hitpart selector combo box
        self.hitpart_combo = QComboBox()
        self.hitpart_combo.addItems(["Head", "HumanoidRootPart", "Torso", "UpperTorso", "LowerTorso"])
        self.hitpart_combo.setStyleSheet("""
            QComboBox {
                background-color: rgb(25,25,25);
                color: white;
                border: 1px solid rgb(60,60,60);
                padding: 2px 5px;
                font: 9pt 'Consolas';
                min-width: 120px;
            }
            QComboBox:hover {
                border: 1px solid rgb(255,105,180);
            }
            QComboBox::drop-down {
                border: none;
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 3px solid rgb(255,105,180);
                border-bottom: 3px solid rgb(255,105,180);
                margin-right: 6px;
                transform: rotate(-45deg);
                width: 5px;
                height: 5px;
            }
        """)
        aimbot_layout.addWidget(self.hitpart_combo)

        # Target selection mode combo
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

        # Smoothing group
        smoothing_box = GlowGroup("Smoothing")
        smoothing_layout = QVBoxLayout()
        smoothing_layout.setContentsMargins(10, 20, 10, 10)
        smoothing_layout.setSpacing(6)
        smoothing_chk = CustomCheckbox("Smoothing")
        self.smoothing_checkbox = smoothing_chk
        smoothing_layout.addWidget(smoothing_chk)
        # single slider to control smoothing amount
        smoothing_slider = PinkSlider()
        self.smoothing_slider = smoothing_slider
        smoothing_layout.addWidget(smoothing_slider)
        smoothing_box.setLayout(smoothing_layout)

        # Predictions group
        predictions_box = GlowGroup("Predictions")
        predictions_layout = QVBoxLayout()
        predictions_layout.setContentsMargins(10, 20, 10, 10)
        predictions_layout.setSpacing(6)
        prediction_chk = CustomCheckbox("Prediction")
        self.prediction_checkbox = prediction_chk
        predictions_layout.addWidget(prediction_chk)
        prediction_slider = PinkSlider()
        self.prediction_slider = prediction_slider
        predictions_layout.addWidget(prediction_slider)
        predictions_box.setLayout(predictions_layout)

        left.addWidget(aimbot_box)
        left.addWidget(smoothing_box)
        left.addWidget(predictions_box)

        # RIGHT SIDE
        fov_box = GlowGroup("Aimbot FOV")
        fov_layout = QVBoxLayout()
        fov_layout.setContentsMargins(10, 20, 10, 10)
        fov_layout.setSpacing(6)
        self.fov_show_checkbox = CustomCheckbox("Show FOV")
        fov_layout.addWidget(self.fov_show_checkbox)
        fov_layout.addWidget(QLabel("FOV Radius"))
        self.fov_radius_slider = PinkSlider()
        fov_layout.addWidget(self.fov_radius_slider)
        # optional visual glow toggle
        self.fov_glow_checkbox = CustomCheckbox("FOV Glow")
        fov_layout.addWidget(self.fov_glow_checkbox)
        fov_box.setLayout(fov_layout)

        right_layout = QVBoxLayout()
        right_layout.addWidget(fov_box)
        right_layout.addSpacerItem(QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding))

        content_layout.addLayout(left)
        content_layout.addLayout(right_layout)
        base_layout.addLayout(content_layout)

        self.setLayout(base_layout)


class VisualsTab(QWidget):
    def __init__(self):
        super().__init__()
        base_layout = QVBoxLayout()
        base_layout.setSpacing(10)

        content_layout = QHBoxLayout()
        content_layout.setSpacing(10)

        # ESP Box
        esp_box = GlowGroup("ESP")
        esp_layout = QVBoxLayout()
        esp_layout.setContentsMargins(10, 20, 10, 10)
        esp_layout.setSpacing(6)

        # Main ESP toggle
        self.esp_checkbox = CustomCheckbox("Enable ESP")
        esp_layout.addWidget(self.esp_checkbox)

        # Box ESP with color options
        self.boxesp_checkbox = CustomCheckbox("Show Boxes")
        esp_layout.addWidget(self.boxesp_checkbox)
        
        # Health ESP options
        self.healthesp_checkbox = CustomCheckbox("Show Health")
        esp_layout.addWidget(self.healthesp_checkbox)
        
        # Health bar style options
        health_style = QComboBox()
        health_style.addItems(["Bar", "Text", "Both"])
        health_style.setStyleSheet("""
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
        self.health_style_combo = health_style
        esp_layout.addWidget(health_style)

        # Name ESP with options
        self.nameesp_checkbox = CustomCheckbox("Show Names")
        esp_layout.addWidget(self.nameesp_checkbox)
        
        # NPC ESP integration
        self.npc_esp_checkbox = CustomCheckbox("Show NPCs (Bots)")
        esp_layout.addWidget(self.npc_esp_checkbox)

        esp_box.setLayout(esp_layout)
        content_layout.addWidget(esp_box)

        # Skeletons Box (formerly Chams)
        chams_box = GlowGroup("Skeletons")
        chams_layout = QVBoxLayout()
        chams_layout.setContentsMargins(10, 20, 10, 10)
        chams_layout.setSpacing(6)

        self.chams_player_checkbox = CustomCheckbox("Player Skeleton")
        chams_layout.addWidget(self.chams_player_checkbox)

        self.chams_weapon_checkbox = CustomCheckbox("NPC Skeleton")
        chams_layout.addWidget(self.chams_weapon_checkbox)

        self.chams_hand_checkbox = CustomCheckbox("All Skeleton")
        chams_layout.addWidget(self.chams_hand_checkbox)

        # Skeleton color options
        skeleton_color = QComboBox()
        skeleton_color.addItems(["White", "Pink", "Rainbow"])
        skeleton_color.setStyleSheet("""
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
        self.skeleton_color_combo = skeleton_color
        chams_layout.addWidget(skeleton_color)

        chams_box.setLayout(chams_layout)
        content_layout.addWidget(chams_box)

        base_layout.addLayout(content_layout)
        self.setLayout(base_layout)


class TriggerbotTab(QWidget):
    def __init__(self):
        super().__init__()
        base_layout = QVBoxLayout()
        base_layout.setSpacing(10)

        content_layout = QHBoxLayout()
        content_layout.setSpacing(10)

        # Triggerbox
        trigger_box = GlowGroup("Triggerbot")
        trigger_layout = QVBoxLayout()
        trigger_layout.setContentsMargins(10, 20, 10, 10)
        trigger_layout.setSpacing(6)

        self.trigger_checkbox = CustomCheckbox("Triggerbot")
        trigger_layout.addWidget(self.trigger_checkbox)

        # Keybind section with horizontal layout
        keybind_layout = QHBoxLayout()
        keybind_layout.setSpacing(10)

        # Keybind button for trigger
        self.trigger_keybind_btn = QPushButton("[ Right Mouse Button ]")
        self.trigger_keybind_btn.setStyleSheet("""
            QPushButton {
                background-color: rgb(25,25,25);
                color: rgb(255, 105, 180);
                border: 1px solid rgb(60,60,60);
                padding: 5px 15px;
                font: 9pt 'Consolas';
                margin-top: 2px;
                margin-bottom: 5px;
            }
            QPushButton:hover {
                border: 1px solid rgb(255,105,180);
            }
        """)
        keybind_layout.addWidget(self.trigger_keybind_btn)

        # Add toggle/hold combo box
        self.trigger_mode_combo = QComboBox()
        self.trigger_mode_combo.addItems(["Toggle", "Hold"])
        self.trigger_mode_combo.setStyleSheet("""
            QComboBox {
                background-color: rgb(25,25,25);
                color: white;
                border: 1px solid rgb(60,60,60);
                padding: 2px 5px;
                font: 9pt 'Consolas';
                min-width: 70px;
            }
            QComboBox:hover {
                border: 1px solid rgb(255,105,180);
            }
            QComboBox::drop-down {
                border: none;
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 3px solid rgb(255,105,180);
                border-bottom: 3px solid rgb(255,105,180);
                margin-right: 6px;
                transform: rotate(-45deg);
                width: 5px;
                height: 5px;
            }
        """)
        keybind_layout.addWidget(self.trigger_mode_combo)

        trigger_layout.addLayout(keybind_layout)

        # Add hitpart selector combo box
        self.trigger_hitpart_combo = QComboBox()
        self.trigger_hitpart_combo.addItems(["Head", "HumanoidRootPart", "Torso", "UpperTorso", "LowerTorso"])
        self.trigger_hitpart_combo.setStyleSheet("""
            QComboBox {
                background-color: rgb(25,25,25);
                color: white;
                border: 1px solid rgb(60,60,60);
                padding: 2px 5px;
                font: 9pt 'Consolas';
                min-width: 120px;
            }
            QComboBox:hover {
                border: 1px solid rgb(255,105,180);
            }
            QComboBox::drop-down {
                border: none;
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 3px solid rgb(255,105,180);
                border-bottom: 3px solid rgb(255,105,180);
                margin-right: 6px;
                transform: rotate(-45deg);
                width: 5px;
                height: 5px;
            }
        """)
        trigger_layout.addWidget(self.trigger_hitpart_combo)

        # Delay slider (0 - 100 -> 0.00 - 1.00s)
        trigger_layout.addWidget(QLabel("Trigger Delay (s)"))
        self.trigger_delay_slider = PinkSlider()
        trigger_layout.addWidget(self.trigger_delay_slider)

        trigger_box.setLayout(trigger_layout)

        content_layout.addWidget(trigger_box)

        base_layout.addLayout(content_layout)
        self.setLayout(base_layout)





class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint)
        self.setStyleSheet("background-color: rgb(10,10,10);")
        self.resize(770, 480)
        self.waiting_for_key = None  # To track which button is waiting for input

        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0, 0, 0, 0)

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

        # instantiate tabs and keep references so main.py can wire them
        self.combat_tab = CombatTab()
        self.visuals_tab = VisualsTab()
        self.trigger_tab = TriggerbotTab()

        # Settings tab with NPC Check
        self.settings_tab = QWidget()
        settings_layout = QVBoxLayout()
        settings_layout.setContentsMargins(20, 20, 20, 20)
        settings_layout.setSpacing(10)
        self.npc_checkbox = CustomCheckbox("NPC Check (scan Workspace.Bots)")
        settings_layout.addWidget(self.npc_checkbox)
        settings_layout.addStretch(1)
        self.settings_tab.setLayout(settings_layout)

        tabs.addTab(self.combat_tab, "Combat")
        tabs.addTab(self.visuals_tab, "Visuals")
        tabs.addTab(self.trigger_tab, "Triggerbot")
        tabs.addTab(self.settings_tab, "Settings")

        main_layout.addWidget(tabs)

        # Add injector section at the bottom
        injector_frame = QFrame()
        injector_frame.setStyleSheet("""
            QFrame {
                background-color: rgb(15, 15, 15);
                border-top: 1px solid rgb(60, 60, 60);
            }
            QPushButton {
                background-color: rgb(25,25,25);
                color: white;
                border: 1px solid rgb(60,60,60);
                padding: 5px 15px;
                font: 9pt 'Consolas';
            }
            QPushButton:hover {
                border: 1px solid rgb(255,105,180);
            }
        """)

        injector_layout = QHBoxLayout(injector_frame)
        injector_layout.setContentsMargins(10, 10, 10, 10)

        inject_button = QPushButton("Inject")
        # expose the button so external code (main.py) can connect signals
        self.inject_button = inject_button
        injector_layout.addWidget(inject_button)

        main_layout.addWidget(injector_frame)

        # --- Visual feedback for checkboxes ---
        self._checkbox_highlight_color = "background-color: rgba(255,105,180,0.15);"
        self._checkbox_normal_color = "background-color: transparent;"

        def highlight_checkbox(cb, checked):
            if checked:
                cb.setStyleSheet(cb.styleSheet() + self._checkbox_highlight_color)
            else:
                cb.setStyleSheet(cb.styleSheet().replace(self._checkbox_highlight_color, self._checkbox_normal_color))

        # Attach to all checkboxes in all tabs
        all_checkboxes = []
        for tab in [self.combat_tab, self.visuals_tab, self.trigger_tab, self.settings_tab]:
            for attr in dir(tab):
                widget = getattr(tab, attr)
                if isinstance(widget, CustomCheckbox):
                    all_checkboxes.append(widget)
        for cb in all_checkboxes:
            cb.stateChanged.connect(lambda state, cb=cb: highlight_checkbox(cb, state == Qt.Checked))

        # Connect keybind buttons
        self.combat_tab.aimbot_keybind_btn.clicked.connect(lambda: self.start_key_capture("aimbot"))
        self.trigger_tab.trigger_keybind_btn.clicked.connect(lambda: self.start_key_capture("trigger"))
        
        # Enable key press events for the window
        self.setFocusPolicy(Qt.StrongFocus)

    def start_key_capture(self, button_type):
        """Start capturing key input for the specified button."""
        self.waiting_for_key = button_type
        if button_type == "aimbot":
            self.combat_tab.aimbot_keybind_btn.setText("[ Press Any Key ]")
        elif button_type == "trigger":
            self.trigger_tab.trigger_keybind_btn.setText("[ Press Any Key ]")

    def keyPressEvent(self, event):
        """Handle key press events for keybinding."""
        if self.waiting_for_key:
            key_text = event.text().upper()
            if event.key() == Qt.Key_Escape:
                # Cancel key capture
                if self.waiting_for_key == "aimbot":
                    self.combat_tab.aimbot_keybind_btn.setText("[ Left Mouse Button ]")
                elif self.waiting_for_key == "trigger":
                    self.trigger_tab.trigger_keybind_btn.setText("[ Right Mouse Button ]")
            elif key_text:  # Only process if it's a printable key
                if self.waiting_for_key == "aimbot":
                    self.combat_tab.aimbot_keybind_btn.setText(f"[ {key_text} ]")
                elif self.waiting_for_key == "trigger":
                    self.trigger_tab.trigger_keybind_btn.setText(f"[ {key_text} ]")
            
            self.waiting_for_key = None
            event.accept()
        else:
            event.ignore()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())