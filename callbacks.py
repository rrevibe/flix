from threading import Thread
import string
import random

# Callback state variables
aimbot_enabled = False
esp_enabled = False
esp_ignoreteam = False
esp_ignoredead = False
esp_boxes_enabled = True
esp_box_size = 20
npc_check_enabled = False
aimbot_ignoreteam = False
aimbot_ignoredead = False
aimbot_keybind = 2  
aimbot_mode = "Hold"  
aimbot_toggled = False  
waiting_for_keybind = False
injected = False
aimbot_fov = 120.0  
aimbot_speed = 1.0  
aimbot_accuracy = 0.95  
fov_circle_enabled = False
fov_circle_radius = 200  
smooth_enabled = False
prediction_enabled = False
prediction_projectile_speed = 200.0
triggerbot_enabled = False
triggerbot_delay = 0.02

VK_CODES = {
    'Left Mouse': 1,
    'Right Mouse': 2,
    'Middle Mouse': 4,
    'X1 Mouse': 5,
    'X2 Mouse': 6,
    'F1': 112, 'F2': 113, 'F3': 114, 'F4': 115, 'F5': 116, 'F6': 117,
    'F7': 118, 'F8': 119, 'F9': 120, 'F10': 121, 'F11': 122, 'F12': 123,
    'A': 65, 'B': 66, 'C': 67, 'D': 68, 'E': 69, 'F': 70, 'G': 71,
    'H': 72, 'I': 73, 'J': 74, 'K': 75, 'L': 76, 'M': 77, 'N': 78,
    'O': 79, 'P': 80, 'Q': 81, 'R': 82, 'S': 83, 'T': 84, 'U': 85,
    'V': 86, 'W': 87, 'X': 88, 'Y': 89, 'Z': 90,
    'Shift': 16, 'Ctrl': 17, 'Alt': 18, 'Space': 32,
    'Enter': 13, 'Tab': 9, 'Caps Lock': 20
}

def get_key_name(vk_code):
    for name, code in VK_CODES.items():
        if code == vk_code:
            return name
    return f"Key {vk_code}"

def generate_random_title():
    """Generate a random title with 24 characters (letters and numbers, mixed case)"""
    characters = string.ascii_letters + string.digits  
    return ''.join(random.choice(characters) for _ in range(24))

# These will be set by main.py
_toogleEsp = None
_init = None
_main = None  # Reference to main module globals

def set_callbacks(esp_proc, init_func, main_module=None):
    global _toogleEsp, _init, _main
    # Store the ESP process directly
    _toogleEsp = esp_proc
    _init = init_func
    _main = main_module  # Store reference to main module

def npc_check_callback(sender, app_data):
    """Toggle NPC check scanning for workspace bots and inform ESP process."""
    print(f"NPC check callback: {app_data}")
    if not _main or not _main.injected:
        print("Not injected, ignoring NPC check toggle")
        return
    
    # Update main state
    _main.npc_check_enabled = app_data
    print(f"NPC check enabled: {_main.npc_check_enabled}")
    
    # Send to ESP process
    if _toogleEsp and not _toogleEsp.poll():
        try:
            print("Sending NPC check command to ESP")
            _toogleEsp.stdin.write(f'npc_check,{app_data}\n')
            _toogleEsp.stdin.flush()
        except Exception as e:
            print(f"Error sending NPC check toggle: {e}")
    
    # Update window state if needed
    if hasattr(sender, 'npc_check'):
        sender.npc_check.setChecked(app_data)

def fov_circle_callback(sender, app_data):
    global fov_circle_enabled
    if not injected:
        return
    fov_circle_enabled = app_data
    if _toogleEsp and not _toogleEsp.poll():
        try:
            _toogleEsp.stdin.write(f'fov_settings,{fov_circle_enabled},{fov_circle_radius}\n')
            _toogleEsp.stdin.flush()
        except (OSError, IOError):
            pass

def fov_radius_callback(sender, app_data):
    global fov_circle_radius
    fov_circle_radius = app_data
    if _toogleEsp and not _toogleEsp.poll():
        try:
            _toogleEsp.stdin.write(f'fov_settings,{fov_circle_enabled},{fov_circle_radius}\n')
            _toogleEsp.stdin.flush()
        except (OSError, IOError):
            pass

def smooth_callback(sender, app_data):
    global smooth_enabled
    smooth_enabled = app_data

def prediction_callback(sender, app_data):
    global prediction_enabled
    prediction_enabled = app_data

def prediction_speed_callback(sender, app_data):
    global prediction_projectile_speed
    prediction_projectile_speed = app_data

def triggerbot_callback(sender, app_data):
    print(f"Triggerbot callback: {app_data}")
    if not _main or not _main.injected:
        print("Not injected, ignoring triggerbot toggle")
        return
    _main.triggerbot_enabled = app_data
    print(f"Triggerbot enabled: {_main.triggerbot_enabled}")
    if hasattr(sender, 'trigger_settings'):
        sender.trigger_settings.setVisible(app_data)
    if hasattr(sender, 'trigger_settings'):
        sender.trigger_settings.setVisible(app_data)

def triggerbot_delay_callback(sender, app_data):
    global triggerbot_delay
    triggerbot_delay = app_data

def keybind_callback():
    global waiting_for_keybind
    if not waiting_for_keybind:
        waiting_for_keybind = True
        return "... (ESC to cancel)"

def inject_callback():
    """Handle injection and show main UI"""
    print("Injection callback called")
    if _init:
        result = _init()  # Run init directly to check result
        print(f"Injection result: {result}")
        if result:
            print("Injection successful")
            if _main:
                _main.injected = True
            # Send initial state to ESP process
            try:
                if _toogleEsp and not _toogleEsp.poll():
                    _toogleEsp.stdin.write('init\n')
                    _toogleEsp.stdin.flush()
            except Exception as e:
                print(f"Error sending init to ESP: {e}")
            return True
    print("Injection failed")
    return False

def aimbot_callback(sender, app_data):
    print(f"Aimbot callback: {app_data}")
    if not _main or not _main.injected:
        print("Not injected, ignoring aimbot toggle")
        return
    _main.aimbot_enabled = app_data
    print(f"Aimbot enabled: {_main.aimbot_enabled}")
    if hasattr(sender, 'aimbot_settings'):
        sender.aimbot_settings.setVisible(app_data)
    if not app_data:
        _main.aimbot_toggled = False
    if hasattr(sender, 'aimbot_settings'):
        sender.aimbot_settings.setVisible(app_data)

def esp_callback(sender, app_data):
    print(f"ESP callback: {app_data}")
    if not _main or not _main.injected:
        print("Not injected, ignoring ESP toggle")
        return
    _main.esp_enabled = app_data
    print(f"ESP enabled: {_main.esp_enabled}")
    if _toogleEsp and not _toogleEsp.poll():
        try:
            print("Sending ESP toggle command to process")
            _toogleEsp.stdin.write('toogle1\n')
            _toogleEsp.stdin.flush()
        except (OSError, IOError) as e:
            print(f"Error sending ESP toggle: {e}")
    if hasattr(sender, 'esp_settings'):
        sender.esp_settings.setVisible(app_data)
    if hasattr(sender, 'esp_settings'):
        sender.esp_settings.setVisible(app_data)

def esp_ignoreteam_callback(sender, app_data):
    global esp_ignoreteam
    esp_ignoreteam = app_data
    if _toogleEsp and not _toogleEsp.poll():
        try:
            _toogleEsp.stdin.write('toogle2\n')
            _toogleEsp.stdin.flush()
        except (OSError, IOError):
            pass

def esp_ignoredead_callback(sender, app_data):
    global esp_ignoredead
    esp_ignoredead = app_data
    if _toogleEsp and not _toogleEsp.poll():
        try:
            _toogleEsp.stdin.write('toogle3\n')
            _toogleEsp.stdin.flush()
        except (OSError, IOError):
            pass

def aimbot_ignoreteam_callback(sender, app_data):
    global aimbot_ignoreteam
    aimbot_ignoreteam = app_data

def aimbot_ignoredead_callback(sender, app_data):
    global aimbot_ignoredead
    aimbot_ignoredead = app_data

def aimbot_mode_callback(sender, app_data):
    global aimbot_mode, aimbot_toggled
    aimbot_mode = app_data
    if aimbot_mode == "Hold":
        aimbot_toggled = False

def aimbot_speed_callback(sender, app_data):
    global aimbot_speed
    aimbot_speed = app_data

def aimbot_fov_callback(sender, app_data):
    global aimbot_fov
    aimbot_fov = app_data

def aimbot_accuracy_callback(sender, app_data):
    global aimbot_accuracy
    aimbot_accuracy = app_data

def esp_boxes_callback(sender, app_data):
    global esp_boxes_enabled
    esp_boxes_enabled = app_data
    if _toogleEsp and not _toogleEsp.poll():
        try:
            _toogleEsp.stdin.write(f'box_settings,{esp_boxes_enabled},{esp_box_size}\n')
            _toogleEsp.stdin.flush()
        except (OSError, IOError):
            pass  # Ignore pipe errors

def esp_box_size_callback(sender, app_data):
    global esp_box_size
    esp_box_size = app_data
    if _toogleEsp and not _toogleEsp.poll():
        try:
            _toogleEsp.stdin.write(f'box_settings,{esp_boxes_enabled},{esp_box_size}\n')
            _toogleEsp.stdin.flush()
        except (OSError, IOError):
            pass  # Ignore pipe errors