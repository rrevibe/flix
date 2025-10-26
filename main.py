from lib import *
from numpy import array, float32, linalg, cross, dot, reshape
from math import sqrt, pi
from ctypes import windll, byref, Structure, wintypes
from time import time, sleep
from threading import Thread
from requests import get
from subprocess import Popen, PIPE
import sys

# Default runtime flags / keybinds / UI state (ensure globals exist before threads start)
waiting_for_keybind = False
aimbot_keybind = 0
triggerbot_keybind = 0
current_keybind_target = None
last_bound_key_name = ''

# Feature toggles and modes
aimbot_enabled = False
aimbot_toggled = False
aimbot_mode = 'Hold'  # or 'Toggle'
triggerbot_enabled = False

# Offsets - try to fetch remote offsets if possible, otherwise fall back to safe defaults
try:
    # attempt to load offsets from a remote JSON (if internet available)
    offsets = {}
    try:
        resp = get('https://offsets.ntgetwritewatch.workers.dev/offsets.json', timeout=3)
        if resp.status_code == 200:
            offsets = resp.json()
    except Exception:
        offsets = {}

    # Ensure required keys exist with safe hex '0' defaults so int(...,16) works
    for k in [
        'FakeDataModelPointer','FakeDataModelToDataModel','Workspace','Camera','CameraRotation',
        'CameraPos','VisualEnginePointer','viewmatrix','LocalPlayer','ModelInstance','Primitive',
        'Position','Team','TeamColor','Health','Name','Children'
    ]:
        offsets.setdefault(k, '0')
except Exception:
    offsets = {k: '0' for k in [
        'FakeDataModelPointer','FakeDataModelToDataModel','Workspace','Camera','CameraRotation',
        'CameraPos','VisualEnginePointer','viewmatrix','LocalPlayer','ModelInstance','Primitive',
        'Position','Team','TeamColor','Health','Name','Children'
    ]}

# ProcessError: prefer pymem's specific exception if available
try:
    from pymem.exception import ProcessError
except Exception:
    # fallback to a generic Exception alias so except ProcessError works
    ProcessError = Exception


class RECT(Structure):
    _fields_ = [('left', wintypes.LONG), ('top', wintypes.LONG), ('right', wintypes.LONG), ('bottom', wintypes.LONG)]

class POINT(Structure):
    _fields_ = [('x', wintypes.LONG), ('y', wintypes.LONG)]
def find_window_by_title(title):
    return windll.user32.FindWindowW(None, title)

def get_client_rect_on_screen(hwnd):
    rect = RECT()
    if windll.user32.GetClientRect(hwnd, byref(rect)) == 0:
        return 0, 0, 0, 0
    top_left = POINT(rect.left, rect.top)
    bottom_right = POINT(rect.right, rect.bottom)
    windll.user32.ClientToScreen(hwnd, byref(top_left))
    windll.user32.ClientToScreen(hwnd, byref(bottom_right))
    return top_left.x, top_left.y, bottom_right.x, bottom_right.y

def world_to_screen_with_matrix(world_pos, matrix, screen_width, screen_height):
    # Optimized world to screen projection
    # Inline the dot product for better performance
    w = (matrix[3][0] * world_pos[0] + matrix[3][1] * world_pos[1] + 
         matrix[3][2] * world_pos[2] + matrix[3][3])
    if w == 0: return None
    
    # Calculate clip space coordinates
    x = matrix[0][0] * world_pos[0] + matrix[0][1] * world_pos[1] + matrix[0][2] * world_pos[2] + matrix[0][3]
    y = matrix[1][0] * world_pos[0] + matrix[1][1] * world_pos[1] + matrix[1][2] * world_pos[2] + matrix[1][3]
    z = matrix[2][0] * world_pos[0] + matrix[2][1] * world_pos[1] + matrix[2][2] * world_pos[2] + matrix[2][3]
    
    # Early exit if behind camera
    if z < 0: return None
    
    # Perspective divide and viewport transform
    inv_w = 1.0 / w
    screen_x = int((x * inv_w + 1.0) * 0.5 * screen_width)
    screen_y = int((1.0 - y * inv_w) * 0.5 * screen_height)
    
    return screen_x, screen_y

baseAddr = 0
camAddr = 0
dataModel = 0
wsAddr = 0
camCFrameRotAddr = 0
plrsAddr = 0
lpAddr = 0
matrixAddr = 0
camPosAddr = 0
esp = None
target = 0

def background_process_monitor():
    global baseAddr
    while True:
        if is_process_dead():
            while not yield_for_program("RobloxPlayerBeta.exe"):
                sleep(0.5)
            baseAddr = get_base_addr()
        sleep(0.1)

Thread(target=background_process_monitor, daemon=True).start()

def show_main_features():
    """Show main features after injection delay and hide injector - PyQt5 version"""
    # This function is no longer needed with PyQt5 since window.py handles the UI
    pass

def init():
    global dataModel, wsAddr, camAddr, camCFrameRotAddr, plrsAddr, lpAddr, matrixAddr, camPosAddr, injected, pm, baseAddr

    print("Starting injection process...")

    try:
        print("Attempting to connect to Roblox...")
        # Ensure Roblox process is present before trying to attach
        if get_roblox_process() is None:
            print('Roblox process not found. Aborting injection.')
            return False
        # Initialize Pymem and connect to Roblox
        pm = Pymem("RobloxPlayerBeta.exe")
        if not pm:
            print('Error: Could not create Pymem instance')
            return False

        # Wait a bit for baseAddr to be set by background monitor
        sleep(0.5)
        if not baseAddr:
            print('Error: Could not find Roblox base address')
            return False

        print('Connected to Roblox process...')
        # Start ESP/tracer lazily now that Roblox is present
        try:
            ensure_esp_started()
        except Exception:
            pass
        
        try:
            # Read memory addresses with per-read error reporting to help debugging
            try:
                fakeDatamodel = pm.read_longlong(baseAddr + int(offsets['FakeDataModelPointer'], 16))
                print(f'Fake datamodel: {fakeDatamodel:x}')
            except Exception as e:
                addr = baseAddr + int(offsets.get('FakeDataModelPointer', '0'), 16)
                print(f'Failed reading FakeDataModelPointer at {addr:x}: {e}')
                traceback.print_exc()
                return False

            try:
                dataModel = pm.read_longlong(fakeDatamodel + int(offsets['FakeDataModelToDataModel'], 16))
                print(f'Real datamodel: {dataModel:x}')
            except Exception as e:
                addr = fakeDatamodel + int(offsets.get('FakeDataModelToDataModel', '0'), 16)
                print(f'Failed reading FakeDataModelToDataModel at {addr:x}: {e}')
                traceback.print_exc()
                return False

            try:
                wsAddr = pm.read_longlong(dataModel + int(offsets['Workspace'], 16))
                print(f'Workspace: {wsAddr:x}')
            except Exception as e:
                addr = dataModel + int(offsets.get('Workspace', '0'), 16)
                print(f'Failed reading Workspace at {addr:x}: {e}')
                traceback.print_exc()
                return False

            try:
                camAddr = pm.read_longlong(wsAddr + int(offsets['Camera'], 16))
                camCFrameRotAddr = camAddr + int(offsets['CameraRotation'], 16)
                camPosAddr = camAddr + int(offsets['CameraPos'], 16)
            except Exception as e:
                addr = wsAddr + int(offsets.get('Camera', '0'), 16)
                print(f'Failed reading Camera at {addr:x}: {e}')
                traceback.print_exc()
                return False

            try:
                visualEngine = pm.read_longlong(baseAddr + int(offsets['VisualEnginePointer'], 16))
                matrixAddr = visualEngine + int(offsets['viewmatrix'], 16)
                print(f'Matrix: {matrixAddr:x}')
            except Exception as e:
                addr = baseAddr + int(offsets.get('VisualEnginePointer', '0'), 16)
                print(f'Failed reading VisualEnginePointer at {addr:x}: {e}')
                traceback.print_exc()
                return False

            try:
                plrsAddr = FindFirstChildOfClass(dataModel, 'Players')
                print(f'Players: {plrsAddr:x}')
            except Exception as e:
                print(f'Failed finding Players under datamodel {dataModel:x}: {e}')
                traceback.print_exc()
                return False

            try:
                lpAddr = pm.read_longlong(plrsAddr + int(offsets['LocalPlayer'], 16))
                print(f'Local player: {lpAddr:x}')
            except Exception as e:
                addr = plrsAddr + int(offsets.get('LocalPlayer', '0'), 16)
                print(f'Failed reading LocalPlayer at {addr:x}: {e}')
                traceback.print_exc()
                return False

            # Send workspace address to tracers process so it can optionally include workspace NPCs
            try:
                print(f"Sending addresses to ESP process: LP={lpAddr:x}, Matrix={matrixAddr:x}, Players={plrsAddr:x}, Workspace={wsAddr:x}")
                ok = safe_esp_write(f'addrs{lpAddr},{matrixAddr},{plrsAddr},{wsAddr}\n', attempt_start=False)
                if not ok:
                    print('safe_esp_write reported failure sending addresses to ESP process')
            except Exception as e:
                print(f'Failed to send addresses to ESP process: {e}')
                traceback.print_exc()
                # continue even if ESP communication fails

            print('Injected successfully\n-------------------------------')
            injected = True

            # Signal successful injection
            try:
                safe_esp_write('injection_success\n', attempt_start=False)
            except Exception:
                pass  # Continue even if signaling fails

            return True

        except ProcessError as e:
            print(f'Error accessing Roblox memory: {e}')
            return False
        except Exception as e:
            print(f'Error reading memory addresses: {e}')
            return False

    except ProcessError as e:
        print(f'Error connecting to Roblox process: {e}')
        return False
    except Exception as e:
        print(f'Error during initialization: {e}')
        return False

    try:
        # Send workspace address to tracers process so it can optionally include workspace NPCs
        esp.stdin.write(f'addrs{lpAddr},{matrixAddr},{plrsAddr},{wsAddr}\n')
        esp.stdin.flush()

        print('Injected successfully\n-------------------------------')
        
        injected = True
        def delayed_show():
            sleep(1)
            show_main_features()

        Thread(target=delayed_show, daemon=True).start()
        return True
    except Exception as e:
        print(f'Error setting up ESP: {e}')
        return False

def toogleEsp():
    safe_esp_write('toogle1\n')

def toogleIgnoreTeamEsp():
    safe_esp_write('toogle2\n')

def toogleIgnoreDeadEsp():
    safe_esp_write('toogle3\n')

def fov_circle_callback(sender, app_data):
    global fov_circle_enabled
    # Update local state regardless of injection
    fov_circle_enabled = bool(app_data)
    # If injected, notify esp process
    try:
        if injected:
            safe_esp_write(f'fov_settings,{int(bool(fov_circle_enabled))},{fov_circle_radius}\n')
    except Exception:
        pass

def fov_radius_callback(sender, app_data):
    global fov_circle_radius
    # accept numeric input and update local radius
    try:
        fov_circle_radius = int(app_data)
    except Exception:
        try:
            fov_circle_radius = int(float(app_data))
        except Exception:
            pass
    try:
        if injected:
            safe_esp_write(f'fov_settings,{int(bool(fov_circle_enabled))},{fov_circle_radius}\n')
    except Exception:
        pass

def smooth_callback(sender, app_data):
    global smooth_enabled
    smooth_enabled = bool(app_data)

def prediction_callback(sender, app_data):
    global prediction_enabled
    prediction_enabled = bool(app_data)

def prediction_speed_callback(sender, app_data):
    global prediction_projectile_speed
    try:
        prediction_projectile_speed = float(app_data)
    except Exception:
        pass

def triggerbot_callback(sender, app_data):
    global triggerbot_enabled
    triggerbot_enabled = bool(app_data)

def triggerbot_delay_callback(sender, app_data):
    global triggerbot_delay
    try:
        triggerbot_delay = float(app_data)
    except Exception:
        pass

def send_esp_cmd(feature, value):
    """Send a generic visuals command to the esp subprocess if available."""
    safe_esp_write(f'visual,{feature},{int(bool(value))}\n')


def safe_esp_write(msg: str, attempt_start: bool = False):
    """Safely write to the esp subprocess stdin with diagnostics.

    If attempt_start is True, will attempt to start the esp process if it
    isn't already running. Otherwise simply logs and returns when unavailable.
    """
    global esp
    try:
        if esp is None and attempt_start:
            try:
                ensure_esp_started()
            except Exception:
                pass

        if esp is None:
            print(f"ESP not running; cannot send: {msg.strip()}")
            return False

        # If process has exited, report and don't attempt write
        ret = esp.poll()
        if ret is not None:
            print(f"ESP process has exited with code {ret}; cannot send: {msg.strip()}")
            return False

        if not hasattr(esp, 'stdin') or esp.stdin is None:
            print(f"ESP process has no stdin; cannot send: {msg.strip()}")
            return False

        try:
            esp.stdin.write(msg)
            esp.stdin.flush()
            return True
        except OSError as e:
            print(f"OSError when writing to ESP stdin: {e} (errno={getattr(e, 'errno', None)})")
            try:
                print(f"esp.poll()={esp.poll()}, esp.stdin={repr(esp.stdin)}")
            except Exception:
                pass
            traceback.print_exc()
            return False
    except Exception as e:
        print(f"Unexpected error in safe_esp_write: {e}")
        traceback.print_exc()
        return False

# Start ESP lazily only when we are targeting Roblox. Prevents starting the tracer
# when the app is used without Roblox present.
esp = None

def ensure_esp_started():
    global esp
    if esp is not None:
        return
    try:
        if hasattr(sys, '_MEIPASS'):
            esp = Popen([
                path.abspath(path.join(sys._MEIPASS, '..', 'esp.exe')),
                str(int(offsets['ModelInstance'], 16)),
                str(int(offsets['Primitive'], 16)),
                str(int(offsets['Position'], 16)),
                str(int(offsets['Team'], 16)),
                str(int(offsets['TeamColor'], 16)),
                str(int(offsets['Health'], 16)),
                str(int(offsets['Name'], 16)),
                str(int(offsets['Children'], 16))
            ], stdin=PIPE, stdout=PIPE, stderr=PIPE, text=True, bufsize=1)
        else:
            # When running from source, tracers.py lives in the same directory as main.py
            tracers_path = path.abspath(path.join(path.dirname(__file__), 'tracers.py'))
            esp = Popen([
                sys.executable or 'python', tracers_path,
                str(int(offsets['ModelInstance'], 16)),
                str(int(offsets['Primitive'], 16)),
                str(int(offsets['Position'], 16)),
                str(int(offsets['Team'], 16)),
                str(int(offsets['TeamColor'], 16)),
                str(int(offsets['Health'], 16)),
                str(int(offsets['Name'], 16)),
                str(int(offsets['Children'], 16))
            ], stdin=PIPE, stdout=PIPE, stderr=PIPE, text=True, bufsize=1)

        # Start background readers to surface esp stdout/stderr to our console for diagnostics
        def _read_stream(stream, prefix):
            try:
                for line in iter(stream.readline, ''):
                    if not line:
                        break
                    print(f"[ESP {prefix}] {line.rstrip()}")
            except Exception:
                pass

        try:
            if esp.stdout:
                Thread(target=_read_stream, args=(esp.stdout, 'OUT'), daemon=True).start()
            if esp.stderr:
                Thread(target=_read_stream, args=(esp.stderr, 'ERR'), daemon=True).start()
        except Exception:
            pass
    except Exception as e:
        print(f'Failed to start ESP/tracer process: {e}')
        esp = None

def get_roblox_process():
    """Return a psutil.Process for RobloxPlayerBeta.exe or None if not running."""
    for proc in psutil.process_iter(['name']):
        try:
            name = (proc.info.get('name') or '').lower()
            if name == 'robloxplayerbeta.exe':
                return proc
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return None

def keybind_listener():
    global waiting_for_keybind, aimbot_keybind, triggerbot_keybind, current_keybind_target, last_bound_key_name
    while True:
        if waiting_for_keybind:
            sleep(0.3)

            # Clear any pending key states
            for vk_code in range(1, 256):
                windll.user32.GetAsyncKeyState(vk_code)

            key_found = False
            while waiting_for_keybind and not key_found:
                for vk_code in range(1, 256):
                    if windll.user32.GetAsyncKeyState(vk_code) & 0x8000:
                        if vk_code == 27:  # ESC key
                            waiting_for_keybind = False
                            current_keybind_target = None
                            break

                        # assign to the requested target
                        if current_keybind_target == 'trigger':
                            triggerbot_keybind = vk_code
                            last_bound_key_name = get_key_name(vk_code)
                        else:
                            aimbot_keybind = vk_code
                            last_bound_key_name = get_key_name(vk_code)

                        waiting_for_keybind = False
                        current_keybind_target = None
                        key_found = True
                        break
                sleep(0.01)
        else:
            sleep(0.1)

Thread(target=keybind_listener, daemon=True).start()

def aimbotLoop():
    global target, aimbot_toggled
    key_pressed_last_frame = False
    key_released = True  # Track if key has been released since last toggle
    _GetAsyncKeyState = windll.user32.GetAsyncKeyState  # Local reference for speed

    while True:
        # Always poll the key so toggle can be activated even if the UI checkbox isn't currently checked
        key_pressed_this_frame = _GetAsyncKeyState(aimbot_keybind) & 0x8000 != 0

        # Handle toggle mode: flip aimbot_toggled on key press (requires release between presses)
        if aimbot_mode == "Toggle":
            if key_pressed_this_frame and not key_pressed_last_frame and key_released:
                aimbot_toggled = not aimbot_toggled
                key_released = False
            elif not key_pressed_this_frame:
                key_released = True

        # update last frame key state
        key_pressed_last_frame = key_pressed_this_frame

        # Determine whether we should aim this frame:
        # - If in Toggle mode: aim when either UI enabled or toggled on via key
        # - If in Hold mode: aim only while key is held and UI checkbox is enabled
        if aimbot_mode == "Toggle":
            should_aim = bool(aimbot_enabled) or bool(aimbot_toggled)
        else:
            should_aim = bool(aimbot_enabled) and key_pressed_this_frame

        if should_aim:
            if target > 0 and matrixAddr > 0:
                # Fast batch read of positions
                from_pos = array([pm.read_float(camPosAddr + i*4) for i in range(3)], dtype=float32)
                to_pos = array([pm.read_float(target + i*4) for i in range(3)], dtype=float32)

                # Ultra-fast target direction calculation
                look_vector = to_pos - from_pos
                look_vector /= linalg.norm(look_vector)  # Normalize in-place

                # Fast cross products for orientation
                up_vector = array([0, 1, 0], dtype=float32)
                if abs(look_vector[1]) > 0.999:
                    up_vector = array([0, 0, -1], dtype=float32)

                right_vector = cross(up_vector, look_vector)
                right_vector /= linalg.norm(right_vector)  # Normalize in-place
                recalculated_up = cross(look_vector, right_vector)

                # ULTRA SPEED DIRECT AIMING - write values with explicit Python floats
                pm.write_float(camCFrameRotAddr, float(-right_vector[0]))
                pm.write_float(camCFrameRotAddr+4, float(recalculated_up[0]))
                pm.write_float(camCFrameRotAddr+8, float(-look_vector[0]))
                pm.write_float(camCFrameRotAddr+12, float(-right_vector[1]))
                pm.write_float(camCFrameRotAddr+16, float(recalculated_up[1]))
                pm.write_float(camCFrameRotAddr+20, float(-look_vector[1]))
                pm.write_float(camCFrameRotAddr+24, float(-right_vector[2]))
                pm.write_float(camCFrameRotAddr+28, float(recalculated_up[2]))
                pm.write_float(camCFrameRotAddr+32, float(-look_vector[2]))
            else:
                # No active primitive target; search for one on screen
                target = 0
                hwnd_roblox = find_window_by_title("Roblox")
                if hwnd_roblox and matrixAddr > 0:
                    left, top, right, bottom = get_client_rect_on_screen(hwnd_roblox)
                    matrix_flat = [pm.read_float(matrixAddr + i * 4) for i in range(16)]
                    view_proj_matrix = reshape(array(matrix_flat, dtype=float32), (4, 4))
                    lpTeam = pm.read_longlong(lpAddr + int(offsets['Team'], 16))
                    width = right - left
                    height = bottom - top
                    widthCenter = width/2
                    heightCenter = height/2
                    minDistance = float('inf')
                    for v in GetChildren(plrsAddr):
                        if v == lpAddr:
                            continue
                        try:
                            if not aimbot_ignoreteam or pm.read_longlong(v + int(offsets['Team'], 16)) != lpTeam:
                                char = pm.read_longlong(v + int(offsets['ModelInstance'], 16))
                                if not char:
                                    continue

                                # Use selected hitpart from UI
                                selected_part = getattr(ui.combat_tab.hitpart_combo, 'currentText', lambda: 'Head')()
                                head = FindFirstChild(char, selected_part)
                                # Fallback to other parts if selected isn't found
                                if not head:
                                    for part_name in ['Head', 'HumanoidRootPart', 'Torso', 'UpperTorso']:
                                        if part_name != selected_part:
                                            part = FindFirstChild(char, part_name)
                                            if part:
                                                head = part
                                                break

                                hum = FindFirstChildOfClass(char, 'Humanoid')
                                if head and hum:
                                    health = pm.read_float(hum + int(offsets['Health'], 16))
                                    if aimbot_ignoredead and health <= 0:
                                        continue
                                    primitive = pm.read_longlong(head + int(offsets['Primitive'], 16))
                                    targetPos = primitive + int(offsets['Position'], 16)
                                    obj_pos = array([
                                        pm.read_float(targetPos),
                                        pm.read_float(targetPos + 4),
                                        pm.read_float(targetPos + 8)
                                    ], dtype=float32)
                                    screen_coords = world_to_screen_with_matrix(obj_pos, view_proj_matrix, width, height)
                                    if screen_coords is not None:
                                        dx = abs(widthCenter - screen_coords[0])
                                        dy = abs(heightCenter - screen_coords[1])
                                        screen_distance = dx + dy
                                        if screen_distance < minDistance:
                                            minDistance = screen_distance
                                            target = targetPos
                        except:
                            pass

                    # Additionally scan Workspace.Bots if NPC CHECK is enabled
                    if npc_check_enabled:
                        for head in scan_for_bots(wsAddr):
                            try:
                                primitive = pm.read_longlong(head + int(offsets['Primitive'], 16))
                                targetPos = primitive + int(offsets['Position'], 16)
                                obj_pos = array([
                                    pm.read_float(targetPos),
                                    pm.read_float(targetPos + 4),
                                    pm.read_float(targetPos + 8)
                                ], dtype=float32)
                                screen_coords = world_to_screen_with_matrix(obj_pos, view_proj_matrix, width, height)
                                if screen_coords is None:
                                    continue
                                screen_distance = sqrt((widthCenter - screen_coords[0])**2 + (heightCenter - screen_coords[1])**2)
                                if fov_circle_enabled:
                                    if screen_distance > fov_circle_radius:
                                        continue
                                    accuracy_distance = screen_distance
                                else:
                                    accuracy_distance = screen_distance * (aimbot_fov / 120.0)
                                    if accuracy_distance > fov_circle_radius and aimbot_fov < 360:
                                        continue
                                accuracy_distance *= (2.0 - aimbot_accuracy)
                                if accuracy_distance < minDistance:
                                    minDistance = accuracy_distance
                                    target = targetPos
                            except Exception as e:
                                print(f"[DEBUG] Error processing bot for aimbot: {e}")
                                continue
        else:
            aimbot_toggled = False  
            sleep(0.001)  # Minimal delay for maximum speed

def aimbot_callback(sender, app_data):
    global aimbot_enabled, aimbot_toggled
    # Always update local state so UI toggles work before injection
    aimbot_enabled = bool(app_data)
    aimbot_toggled = False if not aimbot_enabled else aimbot_toggled
    # If injected we could perform instant actions here; left as state update only


import threading
def esp_callback(sender, app_data):
    global esp_enabled
    esp_enabled = bool(app_data)
    def do_toggle():
        try:
            if injected and esp and hasattr(esp, 'stdin'):
                toogleEsp()
        except Exception:
            pass
    threading.Thread(target=do_toggle, daemon=True).start()

def esp_ignoreteam_callback(sender, app_data):
    global esp_ignoreteam
    esp_ignoreteam = app_data
    toogleIgnoreTeamEsp()

def esp_ignoredead_callback(sender, app_data):
    global esp_ignoredead
    esp_ignoredead = app_data
    toogleIgnoreDeadEsp()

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
    safe_esp_write(f'box_settings,{int(bool(esp_boxes_enabled))},{esp_box_size}\n')

def esp_box_size_callback(sender, app_data):
    global esp_box_size
    esp_box_size = app_data
    safe_esp_write(f'box_settings,{int(bool(esp_boxes_enabled))},{esp_box_size}\n')

def keybind_callback():
    global waiting_for_keybind
    if not waiting_for_keybind:
        waiting_for_keybind = True
        return "... (ESC to cancel)"

def request_keybind(target, button=None):
    """Called from UI: start listening for a key. Provide optional button to update its text."""
    global waiting_for_keybind, current_keybind_target, keybind_buttons
    waiting_for_keybind = True
    current_keybind_target = target
    if button is not None:
        try:
            button.setText("Press a key... (ESC to cancel)")
            keybind_buttons[target] = button
        except Exception:
            pass
    return "listening"

def inject_callback():
    global injected
    # Verify Roblox still running at time of injection
    if get_roblox_process() is None:
        try:
            QMessageBox.warning(None, 'Roblox not running', 'Roblox process not found. Start Roblox and try again.')
        except Exception:
            print('Roblox not running. Start Roblox and try again.')
        return

    if init():
        # Successfully injected
        pass
    else:
        # Failed to inject
        injected = False

Thread(target=aimbotLoop, daemon=True).start()

def simulate_shot():
    # simple left mouse click
    try:
        windll.user32.mouse_event(0x0002, 0, 0, 0, 0)  # left down
        sleep(0.01)
        windll.user32.mouse_event(0x0004, 0, 0, 0, 0)  # left up
    except Exception:
        pass

def triggerbotLoop():
    while True:
        if not triggerbot_enabled or not injected:
            sleep(0.05)
            continue

        try:
            if lpAddr == 0 or plrsAddr == 0 or matrixAddr == 0:
                sleep(triggerbot_delay)
                continue

            hwnd_roblox = find_window_by_title("Roblox")
            if not hwnd_roblox:
                sleep(triggerbot_delay)
                continue

            left, top, right, bottom = get_client_rect_on_screen(hwnd_roblox)
            width = right - left
            height = bottom - top
            widthCenter = width/2
            heightCenter = height/2

            matrix_flat = [pm.read_float(matrixAddr + i * 4) for i in range(16)]
            view_proj_matrix = reshape(array(matrix_flat, dtype=float32), (4, 4))

            # check players
            found = False
            for v in GetChildren(plrsAddr):
                if v == lpAddr:
                    continue
                try:
                    if aimbot_ignoreteam and pm.read_longlong(v + int(offsets['Team'], 16)) == pm.read_longlong(lpAddr + int(offsets['Team'], 16)):
                        continue
                    char = pm.read_longlong(v + int(offsets['ModelInstance'], 16))
                    if not char:
                        continue

                    # Use selected hitpart from UI
                    selected_part = getattr(ui.trigger_tab.trigger_hitpart_combo, 'currentText', lambda: 'Head')()
                    head = FindFirstChild(char, selected_part)
                    # Fallback to other parts if selected isn't found
                    if not head:
                        fallback_parts = ['Head', 'HumanoidRootPart', 'Torso', 'UpperTorso']
                        for part_name in fallback_parts:
                            if part_name != selected_part:
                                part = FindFirstChild(char, part_name)
                                if part:
                                    head = part
                                    break

                    hum = FindFirstChildOfClass(char, 'Humanoid')
                    if not head or not hum:
                        continue
                    if aimbot_ignoredead and pm.read_float(hum + int(offsets['Health'], 16)) <= 0:
                        continue
                    primitive = pm.read_longlong(head + int(offsets['Primitive'], 16))
                    targetPos = primitive + int(offsets['Position'], 16)
                    obj_pos = [pm.read_float(targetPos), pm.read_float(targetPos + 4), pm.read_float(targetPos + 8)]
                    screen_coords = world_to_screen_with_matrix(obj_pos, view_proj_matrix, width, height)
                    if screen_coords is None:
                        continue
                    screen_distance = sqrt((widthCenter - screen_coords[0])**2 + (heightCenter - screen_coords[1])**2)
                    # Build a tightened allowed pixel threshold using aimbot_accuracy
                    if fov_circle_enabled:
                        allowed_pixels = fov_circle_radius * aimbot_accuracy
                        if screen_distance > allowed_pixels:
                            continue
                    else:
                        # Map aimbot_fov to pixels relative to configured fov radius, then tighten by accuracy
                        allowed_pixels = fov_circle_radius * (aimbot_fov / 120.0) * aimbot_accuracy
                        if screen_distance > allowed_pixels and aimbot_fov < 360:
                            continue
                    # passed checks -> shoot
                    simulate_shot()
                    found = True
                    break
                except:
                    pass

            # additionally check bots if NPC CHECK enabled
            if not found and npc_check_enabled:
                print("[DEBUG] Triggerbot: NPC check enabled, scanning for bots...")
                for head in scan_for_bots(wsAddr):
                    try:
                        print(f"[DEBUG] Triggerbot checking bot head at {head:x}")
                        primitive = pm.read_longlong(head + int(offsets['Primitive'], 16))
                        if primitive == 0:
                            print(f"[DEBUG] Bot head at {head:x} has null primitive")
                            continue
                        print(f"[DEBUG] Found primitive at {primitive:x}")
                        targetPos = primitive + int(offsets['Position'], 16)
                        print(f"[DEBUG] Reading position from {targetPos:x}")
                        obj_pos = [pm.read_float(targetPos), pm.read_float(targetPos + 4), pm.read_float(targetPos + 8)]
                        print(f"[DEBUG] Bot position: {obj_pos}")
                        screen_coords = world_to_screen_with_matrix(obj_pos, view_proj_matrix, width, height)
                        if screen_coords is None:
                            print("[DEBUG] Bot not on screen")
                            continue
                        screen_distance = sqrt((widthCenter - screen_coords[0])**2 + (heightCenter - screen_coords[1])**2)
                        # Tighten bot trigger threshold similar to players (use accuracy scaling)
                        if fov_circle_enabled:
                            allowed_pixels = fov_circle_radius * aimbot_accuracy
                            if screen_distance > allowed_pixels:
                                continue
                        else:
                            allowed_pixels = fov_circle_radius * (aimbot_fov / 120.0) * aimbot_accuracy
                            if screen_distance > allowed_pixels and aimbot_fov < 360:
                                continue
                        simulate_shot()
                        found = True
                        break
                    except Exception as e:
                        print(f"[DEBUG] Error processing bot for triggerbot: {e}")
                        continue

            if found:
                sleep(max(0.01, triggerbot_delay))
            else:
                sleep(triggerbot_delay)

        except Exception:
            sleep(triggerbot_delay)

Thread(target=triggerbotLoop, daemon=True).start()

# Run the PyQt5 window using the new UI but don't show immediately
from PyQt5.QtWidgets import QApplication, QMessageBox
from PyQt5.QtCore import QTimer
import new_ui
import psutil

print("Waiting for Roblox...")

def wait_for_roblox():
    while not get_roblox_process():
        sleep(1)
        print(".", end="", flush=True)
    print("\nRoblox found! Injecting...")

# Initialize app but don't show window yet
from PyQt5.QtCore import QObject, pyqtSignal

class SignalHandler(QObject):
    show_ui_signal = pyqtSignal()

signal_handler = SignalHandler()
app = QApplication(sys.argv)
ui = new_ui.MainWindow()

# Connect the signal to show UI in the main thread
signal_handler.show_ui_signal.connect(ui.show)

def auto_inject_loop():
    global injected
    while True:
        if get_roblox_process():
            print("\nRoblox detected! Attempting injection...")
            if init():
                print("Injection successful! Showing UI...")
                # Emit signal to show UI in main thread
                signal_handler.show_ui_signal.emit()
                break
            else:
                print("Injection failed, retrying in 2 seconds...")
                sleep(2)
        else:
            print(".", end="", flush=True)
            sleep(1)

# Start auto-injection in background thread
inject_thread = Thread(target=auto_inject_loop, daemon=True)
inject_thread.start()

# Connect the Inject button for manual re-injection
try:
    ui.inject_button.clicked.connect(inject_callback)
except Exception as e:
    print(f"Warning: could not connect inject button: {e}")

# Update inject button state based on Roblox presence
def _update_inject_button_state():
    try:
        running = get_roblox_process() is not None
        ui.inject_button.setEnabled(running)
        if not running:
            ui.inject_button.setToolTip('Roblox not found. Launch Roblox to enable injection.')
        else:
            ui.inject_button.setToolTip('Click to re-inject')
    except Exception:
        pass

_update_inject_button_state()
_presence_timer = QTimer()
_presence_timer.timeout.connect(_update_inject_button_state)
_presence_timer.start(1000)


# --- Wire UI controls to main callbacks ---
try:
    # Combat tab
    ct = ui.combat_tab
    ct.aimbot_checkbox.toggled.connect(lambda s: (print(f"[DEBUG] aimbot_checkbox toggled: {s}"), aimbot_callback(None, bool(s))))
    ct.aimbot_checkbox.stateChanged.connect(lambda s: (print(f"[DEBUG] aimbot_checkbox stateChanged: {s}"), aimbot_callback(None, bool(s))))
    ct.aimbot_keybind_btn.clicked.connect(lambda: request_keybind('aimbot', ct.aimbot_keybind_btn))
    
    # Initialize smoothing checkbox to unchecked
    ct.smoothing_checkbox.setChecked(False)
    ct.smoothing_slider.setEnabled(False)  # Disable slider until smoothing is enabled
    ct.smoothing_checkbox.toggled.connect(lambda s: (
        print(f"[DEBUG] smoothing_checkbox toggled: {s}"),
        smooth_callback(None, bool(s)),
        ct.smoothing_slider.setEnabled(bool(s))  # Enable/disable slider based on checkbox
    ))
    ct.smoothing_slider.valueChanged.connect(lambda v: aimbot_speed_callback(None, float(v)/100.0))
    
    # Initialize prediction checkbox to unchecked
    ct.prediction_checkbox.setChecked(False)
    ct.prediction_slider.setEnabled(False)  # Disable slider until prediction is enabled
    ct.prediction_checkbox.toggled.connect(lambda s: (
        print(f"[DEBUG] prediction_checkbox toggled: {s}"),
        prediction_callback(None, bool(s)),
        ct.prediction_slider.setEnabled(bool(s))  # Enable/disable slider based on checkbox
    ))
    # map prediction slider 0-100 -> 50-500
    ct.prediction_slider.valueChanged.connect(lambda v: prediction_speed_callback(None, 50.0 + float(v)*4.5))
    
    ct.fov_show_checkbox.toggled.connect(lambda s: (print(f"[DEBUG] fov_show_checkbox toggled: {s}"), fov_circle_callback(None, bool(s))))
    # map fov radius slider 0-100 -> 50-600
    ct.fov_radius_slider.valueChanged.connect(lambda v: fov_radius_callback(None, int(50 + v*5.5)))

    # Visuals tab
    vt = ui.visuals_tab
    vt.esp_checkbox.toggled.connect(lambda s: (print(f"[DEBUG] esp_checkbox toggled: {s}"), esp_callback(None, bool(s))))
    vt.esp_checkbox.stateChanged.connect(lambda s: (print(f"[DEBUG] esp_checkbox stateChanged: {s}"), esp_callback(None, bool(s))))
    vt.boxesp_checkbox.toggled.connect(lambda s: (print(f"[DEBUG] boxesp_checkbox toggled: {s}"), esp_boxes_callback(None, bool(s))))
    vt.boxesp_checkbox.stateChanged.connect(lambda s: (print(f"[DEBUG] boxesp_checkbox stateChanged: {s}"), esp_boxes_callback(None, bool(s))))
    vt.healthesp_checkbox.toggled.connect(lambda s: (print(f"[DEBUG] healthesp_checkbox toggled: {s}"), send_esp_cmd('show_health', s)))
    vt.healthesp_checkbox.stateChanged.connect(lambda s: (print(f"[DEBUG] healthesp_checkbox stateChanged: {s}"), send_esp_cmd('show_health', bool(s))))
    vt.nameesp_checkbox.toggled.connect(lambda s: (print(f"[DEBUG] nameesp_checkbox toggled: {s}"), send_esp_cmd('show_names', s)))
    vt.nameesp_checkbox.stateChanged.connect(lambda s: (print(f"[DEBUG] nameesp_checkbox stateChanged: {s}"), send_esp_cmd('show_names', bool(s))))
    vt.chams_player_checkbox.toggled.connect(lambda s: (print(f"[DEBUG] chams_player_checkbox toggled: {s}"), send_esp_cmd('chams_player', s)))
    vt.chams_player_checkbox.stateChanged.connect(lambda s: (print(f"[DEBUG] chams_player_checkbox stateChanged: {s}"), send_esp_cmd('chams_player', bool(s))))
    vt.chams_weapon_checkbox.toggled.connect(lambda s: (print(f"[DEBUG] chams_weapon_checkbox toggled: {s}"), send_esp_cmd('chams_weapon', s)))
    vt.chams_weapon_checkbox.stateChanged.connect(lambda s: (print(f"[DEBUG] chams_weapon_checkbox stateChanged: {s}"), send_esp_cmd('chams_weapon', bool(s))))
    vt.chams_hand_checkbox.toggled.connect(lambda s: (print(f"[DEBUG] chams_hand_checkbox toggled: {s}"), send_esp_cmd('chams_hand', s)))
    vt.chams_hand_checkbox.stateChanged.connect(lambda s: (print(f"[DEBUG] chams_hand_checkbox stateChanged: {s}"), send_esp_cmd('chams_hand', bool(s))))

    # Triggerbot tab
    tt = ui.trigger_tab
    tt.trigger_checkbox.toggled.connect(lambda s: (print(f"[DEBUG] trigger_checkbox toggled: {s}"), triggerbot_callback(None, bool(s))))
    tt.trigger_checkbox.stateChanged.connect(lambda s: (print(f"[DEBUG] trigger_checkbox stateChanged: {s}"), triggerbot_callback(None, bool(s))))
    tt.trigger_keybind_btn.clicked.connect(lambda: request_keybind('trigger', tt.trigger_keybind_btn))
    # map trigger delay slider 0-100 -> 0.00 - 1.00 seconds
    tt.trigger_delay_slider.valueChanged.connect(lambda v: triggerbot_delay_callback(None, float(v)/100.0))

    # Settings tab: NPC Check
    st = ui.settings_tab
    npc_cb = ui.npc_checkbox
    def npc_check_callback(state):
        global npc_check_enabled
        npc_check_enabled = bool(state)
        print(f"[DEBUG] npc_check_enabled set to {npc_check_enabled}")
        # Send to ESP/tracer
        send_esp_cmd('npc_check', npc_check_enabled)
    npc_cb.toggled.connect(npc_check_callback)
    npc_cb.stateChanged.connect(npc_check_callback)

    # set initial keybind labels
    try:
        ct.aimbot_keybind_btn.setText(f"Keybind: {get_key_name(aimbot_keybind)}")
    except Exception:
        pass
    try:
        tt.trigger_keybind_btn.setText(f"Keybind: {get_key_name(triggerbot_keybind)}")
    except Exception:
        pass
except Exception as e:
    print(f"Warning wiring UI controls: {e}")

# Poll for keybind updates from the background listener and update button labels
def _poll_keybinds():
    global last_bound_key_name
    if last_bound_key_name:
        # update any button that requested binding
        for target, btn in list(keybind_buttons.items()):
            try:
                btn.setText(f"Keybind: {last_bound_key_name}")
            except Exception:
                pass
        last_bound_key_name = None

timer = QTimer()
timer.timeout.connect(_poll_keybinds)
timer.start(150)

# Start event loop without showing window (auto_inject_loop will show it when ready)
app.exec_()

# Clean up the ESP subprocess on exit
try:
    esp.terminate()
except Exception:
    pass