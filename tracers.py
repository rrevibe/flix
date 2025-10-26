from PyQt5.QtWidgets import QApplication, QOpenGLWidget
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QColor
from OpenGL.GL import (
    glClearColor, glEnable, GL_BLEND, glBlendFunc, GL_SRC_ALPHA,
    GL_ONE_MINUS_SRC_ALPHA, glLineWidth, GL_LINE_SMOOTH, glHint,
    GL_LINE_SMOOTH_HINT, GL_NICEST, glViewport, glMatrixMode,
    GL_PROJECTION, glLoadIdentity, glOrtho, GL_MODELVIEW,
    glClear, GL_COLOR_BUFFER_BIT, glColor3f, glBegin, GL_LINE_LOOP,
    glVertex2f, glEnd, GL_LINES
)
from numpy import array, float32, empty, einsum, cos, sin, pi
from ctypes import windll, byref, Structure, wintypes
from lib import (DRP, FindFirstChild, FindFirstChildOfClass, GetChildren, GetName, GetClassName,
            setOffsets, is_process_dead, yield_for_program, get_base_addr)
import sys
from sys import argv, stdin
from threading import Thread
from time import time, sleep
from struct import unpack_from
import ctypes
from pymem import Pymem

# Initialize pymem lazily (attach when Roblox is available)
pm = None

GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x80000
WS_EX_TRANSPARENT = 0x20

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

class ESPOverlay(QOpenGLWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_NoSystemBackground)
        self.resize(1920, 1080)
        self.humOffsetCached = 0
        self.headOffsetCached = 0
        self.time = 0

        self.plr_data = []
        self.last_matrix = None
        self.prev_geometry = (0, 0, 0, 0)

        self.startLineX = 0
        self.startLineY = 0

        self.color = 'white'
        self.boxes_enabled = True
        self.box_size = 20

        hwnd = self.winId().__int__()
        ex_style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        ex_style |= WS_EX_LAYERED | WS_EX_TRANSPARENT
        ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, ex_style)

    def initializeGL(self):
        glClearColor(0.0, 0.0, 0.0, 0.0)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glLineWidth(3.0)
        glEnable(GL_LINE_SMOOTH)
        glHint(GL_LINE_SMOOTH_HINT, GL_NICEST)
        
        # Initialize FOV circle variables
        self.draw_fov_circle = False
        self.draw_fov_radius = 200

    def resizeGL(self, w, h):
        glViewport(0, 0, w, h)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        glOrtho(0, w, h, 0, -1, 1)
        glMatrixMode(GL_MODELVIEW)

    def paintGL(self):
        glClear(GL_COLOR_BUFFER_BIT)
        glLoadIdentity()
        
        # Draw FOV circle if enabled
        if self.draw_fov_circle:
            glColor3f(1.0, 1.0, 1.0)  # White color
            glBegin(GL_LINE_LOOP)
            for i in range(100):  # Draw 100 line segments for circle
                theta = 2.0 * 3.1415926 * i / 100
                x = self.startLineX + self.draw_fov_radius * cos(theta)
                y = self.startLineY - self.draw_fov_radius * sin(theta)
                glVertex2f(x, y)
            glEnd()

        for entry in self.plr_data:
            # entry can be old format (x,y,color) or new (x_center, y_top, y_bot, color)
            if len(entry) == 3:
                x, y, color = entry
                y_top = y
                y_bot = y
            else:
                x, y_top, y_bot, color = entry

            r, g, b = QColor(color).redF(), QColor(color).greenF(), QColor(color).blueF()

            glColor3f(r, g, b)
            
            # Draw tracer line to center of box
            y_mid = int((y_top + y_bot) / 2)
            glBegin(GL_LINES)
            glVertex2f(self.startLineX, self.startLineY)
            glVertex2f(x, y_mid)
            glEnd()
            
            # Draw box around player if enabled
            if self.boxes_enabled:
                half_w = max(8, int((y_bot - y_top) / 3))
                glBegin(GL_LINE_LOOP)
                glVertex2f(x - half_w, y_top)
                glVertex2f(x + half_w, y_top)
                glVertex2f(x + half_w, y_bot)
                glVertex2f(x - half_w, y_bot)
                glEnd()

    def update_players(self):
        if g.lpAddr == 0 or g.plrsAddr == 0 or g.matrixAddr == 0:
            sleep(1)
            return

        if g.hidden:
            sleep(1)
            return

        if self.signalsBlocked():
            sleep(0.1)
            return

        vecs_np = empty((100, 4), dtype=float32)
        count = 0

        self.plr_data.clear()
        if time() - self.time > 1:
            hwnd_roblox = find_window_by_title("Roblox")
            if hwnd_roblox:
                x, y, r, b = get_client_rect_on_screen(hwnd_roblox)
                new_geom = (x, y, r - x, b - y)
                if new_geom != self.prev_geometry:
                    self.setGeometry(*new_geom)
                    self.prev_geometry = new_geom
            # Always center FOV circle in overlay
            self.startLineX = self.width() / 2
            self.startLineY = self.height() / 2
            self.time = time()

        matrixRaw = pm.read_bytes(g.matrixAddr, 64)
        
        view_proj_matrix = array(unpack_from("<16f", matrixRaw, 0), dtype=float32).reshape(4, 4)

        # g.heads now contains tuples (head_pos_ptr, root_pos_ptr)
        for info in g.heads:
            try:
                head_ptr, root_ptr = info
                # head position
                if head_ptr:
                    vecs_np[count, :3] = unpack_from("<fff", pm.read_bytes(int(head_ptr), 12), 0)
                else:
                    vecs_np[count, :3] = 0, 0, 0
                vecs_np[count, 3] = 1.0
                count += 1

                # root/torso position
                if root_ptr:
                    vecs_np[count, :3] = unpack_from("<fff", pm.read_bytes(int(root_ptr), 12), 0)
                else:
                    vecs_np[count, :3] = 0, 0, 0
                vecs_np[count, 3] = 1.0
                count += 1
            except:
                vecs_np[count, :3] = 0, 0, 0
                vecs_np[count, 3] = 1.0
                count += 1


        if count == 0:
            return

        clip_coords = einsum('ij,nj->ni', view_proj_matrix, vecs_np[:count])

        # clip_coords contains alternating top/bottom entries per player
        for idx in range(0, count, 2):
            try:
                clip_top = clip_coords[idx]
                clip_bot = clip_coords[idx+1]
            except IndexError:
                break
            if clip_top[3] == 0 or clip_bot[3] == 0:
                continue
                
            # Ignore targets outside FOV if enabled
            if self.draw_fov_circle:
                ndc_mid = clip_top[:3] / clip_top[3]
                x_mid = int((ndc_mid[0] + 1) * 0.5 * self.width())
                y_mid = int((1 - ndc_mid[1]) * 0.5 * self.height())
                
                # Calculate distance from FOV circle center
                dx = x_mid - self.startLineX
                dy = y_mid - self.startLineY
                dist = (dx * dx + dy * dy) ** 0.5
                
                # Skip if outside FOV radius
                if dist > self.draw_fov_radius:
                    continue
            ndc_top = clip_top[:3] / clip_top[3]
            ndc_bot = clip_bot[:3] / clip_bot[3]
            if not (0 <= ndc_top[2] <= 1 and 0 <= ndc_bot[2] <= 1):
                continue
            x_top = int((ndc_top[0] + 1) * 0.5 * self.width())
            y_top = int((1 - ndc_top[1]) * 0.5 * self.height())

            x_bot = int((ndc_bot[0] + 1) * 0.5 * self.width())
            y_bot = int((1 - ndc_bot[1]) * 0.5 * self.height())

            # center x as average
            x_center = int((x_top + x_bot) / 2)

            try:
                color = g.colors[idx//2]
            except IndexError:
                color = 'white'

            # store tuple (center_x, y_top, y_bot, color)
            self.plr_data.append((x_center, y_top, y_bot, color))

        self.update()
    
    def update_box_settings(self, boxes_enabled, box_size):
        self.boxes_enabled = boxes_enabled
        self.box_size = box_size
        
    def update_fov_settings(self, enabled, radius):
        self.draw_fov_circle = enabled
        self.draw_fov_radius = radius

# Global state container
class GlobalState:
    lpAddr = 0
    matrixAddr = 0
    plrsAddr = 0
    wsAddr = 0
    ignoreTeam = False
    ignoreDead = False
    hidden = True
    include_bots = False
    draw_fov_circle = False
    draw_fov_radius = 200
    esp = None
    heads = []
    colors = []

# Create global instance
g = GlobalState()

def signalHandler():
    global g
    while True:
        for line in stdin:
            line = line.strip()
            print(f"ESP received command: {line}")  # Debug print
            if line == 'injection_success':
                print('injection_success')  # Forward to window.py
                sys.stdout.flush()
            elif line.startswith('npc_check,'):
                try:
                    _, enabled = line.split(',')
                    g.include_bots = enabled.lower() == 'true'
                    print(f"NPC check set to: {g.include_bots}")
                except Exception as e:
                    print(f"Error parsing NPC check command: {e}")
            elif line.startswith('addrs'):
                addrs = line[5:].split(',')
                try:
                    g.lpAddr = int(addrs[0])
                    g.matrixAddr = int(addrs[1])
                    g.plrsAddr = int(addrs[2])
                except Exception:
                    continue
                # optional workspace address for NPC scanning
                if len(addrs) >= 4:
                    try:
                        g.wsAddr = int(addrs[3])
                    except Exception:
                        g.wsAddr = 0
            elif line == 'toogle1':
                g.hidden = not g.hidden
                if g.hidden and g.esp:
                    g.esp.plr_data.clear()
                    g.esp.update()
                    sleep(0.1)
                    g.esp.plr_data.clear()
                    g.esp.update()
            elif line == 'toogle2':
                g.ignoreTeam = not g.ignoreTeam
            elif line == 'toogle3':
                g.ignoreDead = not g.ignoreDead
            elif line.startswith('npc_check'):
                parts = line.split(',')
                try:
                    g.include_bots = parts[1] == 'True'
                except Exception:
                    g.include_bots = False
            elif line.startswith('box_settings'):
                parts = line.split(',')
                try:
                    boxes_enabled = parts[1] == 'True'
                    box_size = int(parts[2])
                    if g.esp:
                        g.esp.update_box_settings(boxes_enabled, box_size)
                except Exception:
                    pass
            elif line.startswith('fov_settings'):
                parts = line.split(',')
                try:
                    enabled = parts[1] == 'True'
                    radius = int(parts[2])
                    if g.esp:
                        g.esp.update_fov_settings(enabled, radius)
                except Exception:
                    pass

heads = []  # each entry: (head_pos_ptr, root_pos_ptr, color)
colors = []
wsAddr = 0
include_bots = False

draw_fov_circle = False
draw_fov_radius = 200

def headAndHumFinder():
    global g, pm
    while True:
        if g.lpAddr == 0 or g.plrsAddr == 0 or g.matrixAddr == 0:
            sleep(1)
            continue

        if g.hidden:
            sleep(1)
            continue

        tempColors = []
        tempHeads = []

        # Read local player team safely
        try:
            lpTeam = pm.read_longlong(g.lpAddr + teamOffset)
        except Exception:
            sleep(0.1)
            continue

        for v in GetChildren(g.plrsAddr):
            try:
                if v == g.lpAddr:
                    continue

                team = pm.read_longlong(v + teamOffset)
                if not g.ignoreTeam or (team != lpTeam and team > 0):
                    char = pm.read_longlong(v + modelInstanceOffset)
                    if not char:
                        continue

                    ChildrenStart = DRP(char + childrenOffset)
                    if ChildrenStart == 0:
                        continue

                    head = 0
                    hum = 0
                    ChildrenEnd = DRP(ChildrenStart + 8)
                    OffsetAddressPerChild = 0x10
                    CurrentChildAddress = DRP(ChildrenStart)

                    for _ in range(256):
                        try:
                            if CurrentChildAddress == ChildrenEnd:
                                break
                            child = pm.read_longlong(CurrentChildAddress)
                            if not (head > 0) and GetName(child) == 'Head':
                                head = child
                            elif not (hum > 0) and GetClassName(child) == 'Humanoid':
                                hum = child
                            elif head > 0 and hum > 0:
                                break
                            CurrentChildAddress += OffsetAddressPerChild
                        except Exception:
                            pass

                    if head and hum:
                        try:
                            if g.ignoreDead and pm.read_float(hum + healthOffset) <= 0:
                                continue

                            team = pm.read_longlong(v + teamOffset)
                            color = 'white'
                            if team > 0:
                                color = rbxColors.get(pm.read_int(team + teamColorOffset), 'white')

                            # compute head position pointer and root/torso position pointer
                            try:
                                head_primitive = pm.read_longlong(head + primitiveOffset)
                                head_pos_ptr = head_primitive + positionOffset
                            except Exception:
                                head_pos_ptr = 0

                            # try various root/torso names for bottom of box
                            root = (FindFirstChild(char, 'HumanoidRootPart') or
                                    FindFirstChild(char, 'LowerTorso') or
                                    FindFirstChild(char, 'UpperTorso') or
                                    FindFirstChild(char, 'Torso'))
                            if root:
                                try:
                                    root_primitive = pm.read_longlong(root + primitiveOffset)
                                    root_pos_ptr = root_primitive + positionOffset
                                except Exception:
                                    root_pos_ptr = head_pos_ptr
                            else:
                                root_pos_ptr = head_pos_ptr

                            tempColors.append(color)
                            tempHeads.append((head_pos_ptr, root_pos_ptr))
                        except Exception:
                            pass
            except Exception:
                pass

        # If requested, include Workspace.Bots (run once per cycle, not inside player loop)
        if g.include_bots and g.wsAddr != 0:
            try:
                bots_folder = FindFirstChild(g.wsAddr, 'Bots')
                if bots_folder:
                    for bot in GetChildren(bots_folder):
                        try:
                            head = FindFirstChild(bot, 'Head')
                            hum = FindFirstChildOfClass(bot, 'Humanoid')
                            if head:
                                if g.ignoreDead and hum:
                                    try:
                                        if pm.read_float(hum + healthOffset) <= 0:
                                            continue
                                    except Exception:
                                        pass

                                try:
                                    head_primitive = pm.read_longlong(head + primitiveOffset)
                                    head_pos_ptr = head_primitive + positionOffset
                                except Exception:
                                    head_pos_ptr = 0

                                # bots might not have humanoidrootpart; use head as fallback
                                root = (FindFirstChild(bot, 'HumanoidRootPart') or
                                        FindFirstChild(bot, 'LowerTorso') or
                                        FindFirstChild(bot, 'UpperTorso') or
                                        FindFirstChild(bot, 'Torso'))
                                if root:
                                    try:
                                        root_primitive = pm.read_longlong(root + primitiveOffset)
                                        root_pos_ptr = root_primitive + positionOffset
                                    except Exception:
                                        root_pos_ptr = head_pos_ptr
                                else:
                                    root_pos_ptr = head_pos_ptr

                                tempColors.append('white')
                                tempHeads.append((head_pos_ptr, root_pos_ptr))
                        except Exception:
                            pass
            except Exception:
                pass

        g.heads = tempHeads
        g.colors = tempColors

        # Debug: report number of found heads and whether bots are included
        try:
            print(f"tracers: found {len(tempHeads)} head entries, include_bots={g.include_bots}, wsAddr={g.wsAddr}")
        except Exception:
            pass

        sleep(0.1)

if __name__ == "__main__":
    rbxColors = {
        1: "#F2F3F3",
        2: "#A1A5A2",
        3: "#F9E999",
        5: "#D7C59A",
        6: "#C2DAB8",
        9: "#E8BAC8",
        11: "#80BBDB",
        12: "#CB8442",
        18: "#CC8E69",
        21: "#C4281C",
        22: "#C470A0",
        23: "#0D69AC",
        24: "#F5CD30",
        25: "#624732",
        26: "#1B2A35",
        27: "#6D6E6C",
        28: "#287F47",
        29: "#A1C48C",
        36: "#F3CF9B",
        37: "#4B974B",
        38: "#A05F35",
        39: "#C1CADE",
        40: "#ECECEC",
        41: "#CD544B",
        42: "#C1DFF0",
        43: "#7BB6E8",
        44: "#F7F18D",
        45: "#B4D2E4",
        47: "#D9856C",
        48: "#84B68D",
        49: "#F8F184",
        50: "#ECE8DE",
        100: "#EEC4B6",
        101: "#DA867A",
        102: "#6E99CA",
        103: "#C7C1B7",
        104: "#6B327C",
        105: "#E29B40",
        106: "#DA8541",
        107: "#008F9C",
        108: "#685C43",
        110: "#435493",
        111: "#BFB7B1",
        112: "#6874AC",
        113: "#E5ADC8",
        115: "#C7D23C",
        116: "#55A5AF",
        118: "#B7D7D5",
        119: "#A4BD47",
        120: "#D9E4A7",
        121: "#E7AC58",
        123: "#D36F4C",
        124: "#923978",
        125: "#EAB892",
        126: "#A5A5CB",
        127: "#DCBC81",
        128: "#AE7A59",
        131: "#9CA3A8",
        133: "#D5733D",
        134: "#D8DD56",
        135: "#74869D",
        136: "#877C90",
        137: "#E09864",
        138: "#958A73",
        140: "#203A56",
        141: "#27462D",
        143: "#CFE2F7",
        145: "#7988A1",
        146: "#958EA3",
        147: "#938767",
        148: "#575857",
        149: "#161D32",
        150: "#ABADAC",
        151: "#789082",
        153: "#957979",
        154: "#7B2E2F",
        157: "#FFF67B",
        158: "#E1A4C2",
        168: "#756C62",
        176: "#97695B",
        178: "#B48455",
        179: "#898787",
        180: "#D7A94B",
        190: "#F9D62E",
        191: "#E8AB2D",
        192: "#694028",
        193: "#CF6024",
        194: "#A3A2A5",
        195: "#4667A4",
        196: "#23478B",
        198: "#8E4285",
        199: "#635F62",
        200: "#828A5D",
        208: "#E5E4DF",
        209: "#B08E44",
        210: "#709578",
        211: "#79B5B5",
        212: "#9FC3E9",
        213: "#6C81B7",
        216: "#904C2A",
        217: "#7C5C46",
        218: "#96709F",
        219: "#6B629B",
        220: "#A7A9CE",
        221: "#CD6298",
        222: "#E4ADC8",
        223: "#DC9095",
        224: "#F0D5A0",
        225: "#EBB87F",
        226: "#FDEA8D",
        232: "#7DBBDD",
        268: "#342B75",
        301: "#506D54",
        302: "#5B5D69",
        303: "#0010B0",
        304: "#2C651D",
        305: "#527CAE",
        306: "#335882",
        307: "#102ADC",
        308: "#3D1585",
        309: "#348E40",
        310: "#5B9A4C",
        311: "#9FA1AC",
        312: "#592259",
        313: "#1F801D",
        314: "#9FADC0",
        315: "#0989CF",
        316: "#7B007B",
        317: "#7C9C6B",
        318: "#8AAB85",
        319: "#B9C4B1",
        320: "#CACBD1",
        321: "#A75E9B",
        322: "#7B2F7B",
        323: "#94BE81",
        324: "#A8BD99",
        325: "#DFDFDE",
        327: "#970000",
        328: "#B1E5A6",
        329: "#98C2DB",
        330: "#FF98DC",
        331: "#FF5959",
        332: "#750000",
        333: "#EFB838",
        334: "#F8D96D",
        335: "#E7E7EC",
        336: "#C7D4E4",
        337: "#FF9494",
        338: "#BE6862",
        339: "#562424",
        340: "#F1E7C7",
        341: "#FEF3BB",
        342: "#E0B2D0",
        343: "#D490BD",
        344: "#965555",
        345: "#8F4C2A",
        346: "#D3BE96",
        347: "#E2DCBC",
        348: "#EDEAEA",
        349: "#E9DADA",
        350: "#883E3E",
        351: "#BC9B5D",
        352: "#C7AC78",
        353: "#CABFA3",
        354: "#BBB3B2",
        355: "#6C584B",
        356: "#A0844F",
        357: "#958988",
        358: "#ABA89E",
        359: "#AF9483",
        360: "#966766",
        361: "#564236",
        362: "#7E683F",
        363: "#69665C",
        364: "#5A4C42",
        365: "#6A3909",
        1001: "#F8F8F8",
        1002: "#CDCDCD",
        1003: "#111111",
        1004: "#FF0000",
        1005: "#FFB000",
        1006: "#B080FF",
        1007: "#A34B4B",
        1008: "#C1BE42",
        1009: "#FFFF00",
        1010: "#0000FF",
        1011: "#002060",
        1012: "#2154B9",
        1013: "#04AFEC",
        1014: "#AA5500",
        1015: "#AA00AA",
        1016: "#FF66CC",
        1017: "#FFAF00",
        1018: "#12EED4",
        1019: "#00FFFF",
        1020: "#00FF00",
        1021: "#3A7D15",
        1022: "#7F8E64",
        1023: "#8C5B9F",
        1024: "#AFDDFF",
        1025: "#FFC9C9",
        1026: "#B1A7FF",
        1027: "#9FF3E9",
        1028: "#CCFFCC",
        1029: "#FFFFCC",
        1030: "#FFCC99",
        1031: "#6225D1",
        1032: "#FF00BF"
    }

    lpAddr = 0
    matrixAddr = 0
    plrsAddr = 0
    ignoreTeam = False
    ignoreDead = False
    
    args = argv[1:]
    modelInstanceOffset = int(args[0])
    primitiveOffset = int(args[1])
    positionOffset = int(args[2])
    teamOffset = int(args[3])
    teamColorOffset = int(args[4])
    healthOffset = int(args[5])
    setOffsets(int(args[6]), int(args[7]))
    childrenOffset = int(args[7])

    Thread(target=signalHandler, daemon=True).start()

    def background_process_monitor():
        global baseAddr
        while True:
            if is_process_dead():
                while not yield_for_program("RobloxPlayerBeta.exe", False):
                    sleep(0.5)
                baseAddr = get_base_addr()
            sleep(0.1)

    Thread(target=background_process_monitor, daemon=True).start()
    Thread(target=headAndHumFinder, daemon=True).start()

    # Ensure we have a Pymem instance attached to the Roblox process
    def attach_pymem_loop():
        global pm
        while True:
            try:
                if pm is None:
                    try:
                        pm = Pymem("RobloxPlayerBeta.exe")
                        print("tracers: attached Pymem to Roblox process")
                    except Exception:
                        pm = None
                # If pm exists but process closed, reset
                if pm is not None:
                    try:
                        # simple sanity read of base address to ensure alive
                        _ = pm.process_handle
                    except Exception:
                        print("tracers: pymem lost connection, resetting")
                        pm = None
            except Exception:
                pm = None
            sleep(1)

    Thread(target=attach_pymem_loop, daemon=True).start()

    app = QApplication([])
    g.esp = ESPOverlay()
    g.esp.show()

    timer = QTimer()
    timer.timeout.connect(g.esp.update_players)
    timer.start(8)
    app.exec_()