import ctypes
import json
import math
import os
import random
import threading
import time
import tkinter as tk
from ctypes import wintypes
from tkinter import ttk

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
kernel32 = ctypes.windll.kernel32
shcore = ctypes.windll.shcore

LRESULT = ctypes.c_ssize_t
WPARAM = ctypes.c_size_t
LPARAM = ctypes.c_ssize_t

user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, WPARAM, LPARAM]
user32.DefWindowProcW.restype = LRESULT
user32.CreateWindowExW.restype = wintypes.HWND
user32.DestroyWindow.argtypes = [wintypes.HWND]
user32.SetCursorPos.argtypes = [ctypes.c_int, ctypes.c_int]
user32.SetCursorPos.restype = wintypes.BOOL
user32.SetWindowPos.argtypes = [
    wintypes.HWND,
    wintypes.HWND,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_uint,
]
user32.SetWindowPos.restype = wintypes.BOOL

WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOPMOST = 0x00000008
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000
WS_POPUP = 0x80000000
WS_VISIBLE = 0x10000000

SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010

AC_SRC_OVER = 0x00
AC_SRC_ALPHA = 0x01
ULW_ALPHA = 0x00000002
BI_RGB = 0x00
DIB_RGB_COLORS = 0x00

NULL_BRUSH = 5
VK_LBUTTON = 0x01
VK_RBUTTON = 0x02

WIN_W = 220
WIN_H = 180
FAST_HIT_SPEED = 16.0
BIG_DAMAGE_THRESHOLD = 25.0
DEFAULT_MAX_HP = 100.0
TSC_AWAKEN_HP_THRESHOLD = 20.0

# Canon colors (hex codes confirmed by Alan Becker, per the AvA wiki):
# TSC #FF6600, TCO #000000, TDL #FF0000, Blue #33CCFF, Green #66CC00.
# victim/H4CK3R is "dark gray" in canon (no official hex; estimated).
VICTIM_GRAY = (96, 96, 96)
# GDI trick: pure white (0xFFFFFF) is remapped to the body color in
# finalize_alpha_buffer, so a *real* white fill must be near-white.
TRUE_WHITE = 0x00FEFEFE

ATTITUDE_MODES = ("neutral", "attractive", "defend")
ATTITUDE_LABELS = {
    "neutral": "Neutral (ignore cursor)",
    "attractive": "Attractive (fight cursor)",
    "defend": "Defend Cursor",
}

# Roster: key -> (Label, (R, G, B), hollow_head, has_special)
CHARACTER_ROSTER = {
    "orange_solid": ("Solid Orange", (255, 102, 0), False, False),
    "orange_hollow": ("Hollow Orange (TSC)", (255, 102, 0), True, True),
    "hollow_black": ("Hollow Black (TCO)", (0, 0, 0), True, True),
    "hollow_gray": ("Hollow Gray (Victim / H4CK3R)", VICTIM_GRAY, True, True),
    "hollow_red": ("Hollow Red (TDL / viraTDL)", (255, 0, 0), True, True),
    "red": ("Red", (204, 0, 0), False, True),
    "blue": ("Blue", (51, 204, 255), False, False),
    "green": ("Green", (102, 204, 0), False, False),
    "yellow": ("Yellow", (255, 204, 0), False, True),
    "purple": ("Purple", (155, 65, 235), False, True),
    "king_orange": ("King Orange", (204, 102, 0), False, True),
    "agent": ("Agent", (55, 55, 65), False, True),
    "primal": ("Primal", (125, 80, 45), False, True),
    "hazard": ("Hazard", (74, 74, 77), False, True),
    "ballista": ("Ballista", (145, 150, 165), False, True),
    "mitsi": ("Mitsi", (245, 245, 250), False, False),
}


class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class SIZE(ctypes.Structure):
    _fields_ = [("cx", ctypes.c_long), ("cy", ctypes.c_long)]


class RECT(ctypes.Structure):
    _fields_ = [
        ("left", ctypes.c_long),
        ("top", ctypes.c_long),
        ("right", ctypes.c_long),
        ("bottom", ctypes.c_long),
    ]


class BLENDFUNCTION(ctypes.Structure):
    _fields_ = [
        ("BlendOp", ctypes.c_byte),
        ("BlendFlags", ctypes.c_byte),
        ("SourceConstantAlpha", ctypes.c_byte),
        ("AlphaFormat", ctypes.c_byte),
    ]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", ctypes.c_long),
        ("biHeight", ctypes.c_long),
        ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", ctypes.c_long),
        ("biYPelsPerMeter", ctypes.c_long),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]


class MSG(ctypes.Structure):
    _fields_ = [
        ("hwnd", wintypes.HWND),
        ("message", wintypes.UINT),
        ("wParam", WPARAM),
        ("lParam", LPARAM),
        ("time", wintypes.DWORD),
        ("pt", POINT),
    ]


WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, WPARAM, LPARAM)
ENUMWINDOWSPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, LPARAM)


class WNDCLASSEX(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.UINT),
        ("style", wintypes.UINT),
        ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", wintypes.HINSTANCE),
        ("hIcon", wintypes.HICON),
        ("hCursor", wintypes.HCURSOR),
        ("hbrBackground", wintypes.HBRUSH),
        ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR),
        ("hIconSm", wintypes.HICON),
    ]


def def_wnd_proc(hwnd, msg, wparam, lparam):
    if msg == 0x0002:
        user32.PostQuitMessage(0)
        return 0
    return int(user32.DefWindowProcW(hwnd, msg, wparam, lparam))


def get_visible_windows(screen_w, screen_h, ignore_hwnds):
    wins = []

    def enum_cb(hwnd, _lparam):
        if hwnd in ignore_hwnds:
            return True
        if not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        if length == 0:
            return True
        r = RECT()
        if user32.GetWindowRect(hwnd, ctypes.byref(r)):
            w = r.right - r.left
            h = r.bottom - r.top
            if 120 <= w < screen_w - 20 and 80 <= h < screen_h - 20:
                wins.append(
                    {
                        "hwnd": int(hwnd),
                        "left": int(r.left),
                        "top": int(r.top),
                        "right": int(r.right),
                        "bottom": int(r.bottom),
                    }
                )
        return True

    cb = ENUMWINDOWSPROC(enum_cb)
    user32.EnumWindows(cb, 0)
    return wins


def make_argb_bitmap(hdc_screen, width, height):
    bmi = BITMAPINFO()
    bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bmi.bmiHeader.biWidth = width
    bmi.bmiHeader.biHeight = -height
    bmi.bmiHeader.biPlanes = 1
    bmi.bmiHeader.biBitCount = 32
    bmi.bmiHeader.biCompression = BI_RGB

    bits = ctypes.c_void_p()
    hdc_mem = gdi32.CreateCompatibleDC(hdc_screen)
    hbmp = gdi32.CreateDIBSection(
        hdc_mem, ctypes.byref(bmi), DIB_RGB_COLORS, ctypes.byref(bits), None, 0
    )
    old_bmp = gdi32.SelectObject(hdc_mem, hbmp)
    return hdc_mem, hbmp, old_bmp, bits


def finalize_alpha_buffer(bits_ptr, width, height, r, g, b):
    count = width * height
    buf = (ctypes.c_uint32 * count).from_address(bits_ptr)
    body_pixel = (0xFF << 24) | ((r & 0xFF) << 16) | ((g & 0xFF) << 8) | (b & 0xFF)
    for i in range(count):
        px = buf[i] & 0x00FFFFFF
        if px == 0:
            buf[i] = 0
        elif px == 0x00FFFFFF:
            buf[i] = body_pixel
        else:
            buf[i] = (0xFF << 24) | px


def draw_pixel_segment(hdc, x1, y1, x2, y2, step=4):
    dist = max(abs(x2 - x1), abs(y2 - y1))
    n = max(1, int(dist // step))
    px = x1
    py = y1
    for i in range(1, n + 1):
        t = i / n
        nx = int(round((x1 + (x2 - x1) * t) / step) * step)
        ny = int(round((y1 + (y2 - y1) * t) / step) * step)
        gdi32.MoveToEx(hdc, int(px), int(py), None)
        gdi32.LineTo(hdc, int(nx), int(ny))
        px, py = nx, ny


def draw_primal_rough_segment(hdc, x1, y1, x2, y2, phase=0.0):
    dx = x2 - x1
    dy = y2 - y1
    length = max(1.0, math.hypot(dx, dy))
    nx = -dy / length
    ny = dx / length
    rough_pen = gdi32.CreatePen(0, 2, 0x00FFFFFF)
    old_pen = gdi32.SelectObject(hdc, rough_pen)
    for i, offset in enumerate((-2.0, 2.0)):
        wobble = math.sin(phase * 2.3 + i * 2.1) * 1.4
        ox = nx * (offset + wobble)
        oy = ny * (offset + wobble)
        gdi32.MoveToEx(hdc, int(x1 + ox), int(y1 + oy), None)
        gdi32.LineTo(hdc, int(x2 + ox), int(y2 + oy))
    grain_pen = gdi32.CreatePen(0, 1, 0x005B3A22)
    gdi32.SelectObject(hdc, grain_pen)
    for i in range(5):
        t = (i + 1) / 6.0
        along_x = x1 + dx * t
        along_y = y1 + dy * t
        side = math.sin(phase * 1.7 + i * 2.7) * 3.0
        gdi32.MoveToEx(
            hdc, int(along_x + nx * side), int(along_y + ny * side), None
        )
        gdi32.LineTo(
            hdc,
            int(along_x + nx * (side + 2.0)),
            int(along_y + ny * (side + 2.0)),
        )
    gdi32.SelectObject(hdc, old_pen)
    gdi32.DeleteObject(rough_pen)
    gdi32.DeleteObject(grain_pen)


def _load_optional_png_rgba(path):
    if not os.path.isfile(path):
        return None
    try:
        from PIL import Image

        img = Image.open(path).convert("RGBA")
        w, h = img.size
        raw = img.tobytes()
        pixels = []
        for idx in range(0, len(raw), 4):
            r, g, b, a = raw[idx], raw[idx + 1], raw[idx + 2], raw[idx + 3]
            if a < 16:
                pixels.append(0)
            else:
                pixels.append(
                    ((a & 0xFF) << 24)
                    | ((r & 0xFF) << 16)
                    | ((g & 0xFF) << 8)
                    | (b & 0xFF)
                )
        return w, h, pixels
    except Exception:
        return None


def _load_hazard_multi_pngs():
    part_candidates = {
        "head": ("hazard_head.png", "hazard_sign.png", "hazard.png"),
        "torso": ("hazard_torso.png", "hazard_body.png"),
        "arm": ("hazard_arm.png",),
        "leg": ("hazard_leg.png",),
    }
    loaded = {}
    for part_name, names in part_candidates.items():
        for fname in names:
            data = _load_optional_png_rgba(fname)
            if data is not None:
                loaded[part_name] = data
                break
    return loaded


class NeuralCombatBrain:
    """Small persistent neural action policy; pure Python, no ML dependencies."""
    INPUTS = 20
    HIDDEN = 16

    def __init__(self, char_id, actions, seed=0):
        self.char_id = char_id
        self.actions = list(actions)
        self.outputs_count = len(self.actions)
        rng = random.Random(seed)
        self.w1 = [[rng.uniform(-0.30, 0.30) for _ in range(self.INPUTS)] for _ in range(self.HIDDEN)]
        self.b1 = [rng.uniform(-0.10, 0.10) for _ in range(self.HIDDEN)]
        self.w2 = [[rng.uniform(-0.25, 0.25) for _ in range(self.HIDDEN)] for _ in range(self.outputs_count)]
        self.b2 = [0.0] * self.outputs_count
        self.last = None
        self.learning_rate = 0.012
        self.save_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ava_brains", f"{char_id}.json")
        self.load()

    @staticmethod
    def _tanh(x):
        return math.tanh(max(-8.0, min(8.0, x)))

    def forward(self, features):
        features = list(features[:self.INPUTS])
        if len(features) < self.INPUTS:
            features.extend([0.0] * (self.INPUTS - len(features)))
        hidden = [
            self._tanh(sum(w * x for w, x in zip(row, features)) + bias)
            for row, bias in zip(self.w1, self.b1)
        ]
        outputs = [
            self._tanh(sum(w * h for w, h in zip(row, hidden)) + bias)
            for row, bias in zip(self.w2, self.b2)
        ]
        return hidden, outputs

    def decide(self, features):
        hidden, outputs = self.forward(features)
        self.last = (hidden, list(outputs))
        return outputs

    def learn(self, reward):
        if self.last is None:
            return
        hidden, outputs = self.last
        reward = max(-1.0, min(1.0, float(reward)))
        rate = self.learning_rate * reward
        for i in range(self.outputs_count):
            error = (1.0 - outputs[i] * outputs[i]) * rate
            for j in range(self.HIDDEN):
                self.w2[i][j] = max(-2.5, min(2.5, self.w2[i][j] + error * hidden[j]))
            self.b2[i] = max(-2.5, min(2.5, self.b2[i] + error))
        self.last = None

    def load(self):
        try:
            with open(self.save_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if data.get("version") != 1 or data.get("actions") != self.actions:
                return
            w1, b1, w2, b2 = data["w1"], data["b1"], data["w2"], data["b2"]
            if (len(w1) != self.HIDDEN or len(b1) != self.HIDDEN
                    or len(w2) != self.outputs_count or len(b2) != self.outputs_count
                    or any(len(row) != self.INPUTS for row in w1)
                    or any(len(row) != self.HIDDEN for row in w2)):
                return
            self.w1 = [[float(v) for v in row] for row in w1]
            self.b1 = [float(v) for v in b1]
            self.w2 = [[float(v) for v in row] for row in w2]
            self.b2 = [float(v) for v in b2]
        except (OSError, ValueError, TypeError, KeyError):
            pass

    def save(self):
        try:
            folder = os.path.dirname(self.save_path)
            os.makedirs(folder, exist_ok=True)
            data = {
                "version": 1,
                "character": self.char_id,
                "actions": self.actions,
                "inputs": self.INPUTS,
                "hidden": self.HIDDEN,
                "w1": self.w1,
                "b1": self.b1,
                "w2": self.w2,
                "b2": self.b2,
            }
            temp_path = self.save_path + ".tmp"
            with open(temp_path, "w", encoding="utf-8") as f:
                json.dump(data, f, separators=(",", ":"))
            os.replace(temp_path, self.save_path)
        except OSError:
            pass


class StickmanPet:
    _hazard_png_parts = None
    _hazard_png_loaded = False

    def __init__(
        self,
        char_id,
        hwnd,
        hdc_screen,
        x,
        floor_y,
        rgb,
        hollow_head=False,
        has_special=False,
        max_hp=DEFAULT_MAX_HP,
        custom_data=None,
    ):
        self.char_id = char_id
        self.custom_data = custom_data
        self.hwnd = hwnd
        self.hdc_screen = hdc_screen
        self.x = float(x)
        self.y = float(floor_y)
        self.ground_y = float(floor_y)
        self.support_y = float(floor_y)
        self.current_platform = None
        self.vx = 0.0
        self.vy = 0.0
        self.facing = random.choice([-1, 1])
        self.rgb = rgb
        self.hollow_head = hollow_head
        self.has_special = has_special
        self.max_hp = float(max_hp)
        self.hp = float(max_hp)
        self.custom_move_speed = float((custom_data or {}).get("move_speed", 3.0))
        self.is_tsc = char_id == "orange_hollow"
        self.is_tco = char_id == "hollow_black"
        self.is_victim_or_h4k3r = char_id == "hollow_gray"
        self.is_tdl = char_id == "hollow_red"
        self.is_king_orange = char_id == "king_orange"
        self.is_purple = char_id == "purple"
        self.is_hazard = char_id == "hazard"
        self.is_ballista = char_id == "ballista"
        brain_actions = ["left", "right", "jump", "slide"] + (["skill1"] if has_special else [])
        self.brain = NeuralCombatBrain(
            char_id,
            brain_actions,
            sum((i + 1) * ord(c) for i, c in enumerate(char_id)),
        )
        self.brain_action_values = {name: 0.0 for name in brain_actions}
        self._brain_save_timer = 0.0
        self._brain_screen_timer = 0.0
        self._brain_screen_features = [0.0] * 9
        self._brain_last_self_hp = self.hp
        self._brain_last_enemy_hp = None
        self.draw_color = 0x00FFFFFF

        self.state = "walk"
        self.state_timer = random.uniform(1.2, 3.0)
        self.phase = random.uniform(0, 6.28)
        self.lean = 0.0
        self.fall_tilt = 0.0
        self.attack_cooldown = 0.0
        self.special_cooldown = random.uniform(2.0, 4.0)
        self.punch_anim = 0.0
        self.kick_anim = 0.0
        self.slide_timer = 0.0
        self.drag_offset_x = 0.0
        self.drag_offset_y = 0.0

        self.big_hit_timer = 0.0
        self.big_hit_max_time = 0.45
        self.big_hit_power = 1.0

        self.is_awakened = False
        self.awaken_pulse_timer = 0.0
        self.pencil_active_timer = 0.0
        self.draw_anim = 0.0
        self.draw_channel_timer = 0.0
        self.pending_shape = None
        self.drawn_shape = None
        self.drawn_timer = 0.0
        self.drawn_offset_x = 0.0
        self.revive_cooldown = 1.5

        self.tco_active = False
        self.laser_active = False
        self.tsc_laser_timer = 0.0

        self.h4k3r_form = False
        self.h4k3r_control_load = 0.0
        self.sleep_timer = 0.0
        self.coffee_boost_timer = 0.0
        self.beam_timer = 0.0
        self.beam_target_rel = (0.0, 0.0)
        self.selected_box_rel = None

        self.staff_skill_timer = 0.0
        self.elytra_gliding = False

        self.hazard_burst_timer = 0.0
        self.skill_effect_timer = 0.0
        self.skill_effect_kind = ""
        self.skill_effect_phase = 0.0
        self.skill_shield_timer = 0.0

        if self.is_hazard and not StickmanPet._hazard_png_loaded:
            StickmanPet._hazard_png_loaded = True
            StickmanPet._hazard_png_parts = _load_hazard_multi_pngs()

        self.vira_form = False
        self.virabots = []
        if self.is_tdl:
            for _ in range(5):
                self.virabots.append(
                    [
                        random.uniform(-45, 45),
                        random.uniform(-35, 20),
                        random.uniform(0, 6.28),
                    ]
                )

        self.hdc_mem, self.hbmp, self.old_bmp, self.bits = make_argb_bitmap(
            hdc_screen, WIN_W, WIN_H
        )

    def can_kill_stickmen(self):
        if self.is_victim_or_h4k3r and self.h4k3r_form and self.state != "sleeping":
            return True
        if self.is_tdl:
            return True
        if self.is_tco and self.tco_active:
            return True
        if self.is_tsc and self.is_awakened:
            return True
        if self.is_king_orange and self.staff_skill_timer > 0:
            return True
        if self.is_hazard and self.hazard_burst_timer > 0:
            return True
        return False

    def trigger_awaken(self):
        if not self.is_tsc:
            return
        self.is_awakened = True
        self.awaken_pulse_timer = 1.4
        self.pencil_active_timer = 0.0
        self.draw_channel_timer = 0.0
        self.pending_shape = None

    def set_vira_form(self, enabled):
        if not self.is_tdl:
            return
        self.vira_form = bool(enabled)

    def give_coffee(self):
        if not self.is_victim_or_h4k3r:
            return
        self.h4k3r_control_load = 0.0
        self.coffee_boost_timer = 6.0
        if self.state == "sleeping":
            self.sleep_timer = 0.0
            self.fall_tilt = 0.0
            self.state = "stand_up"
            self.state_timer = 0.25

    def can_fly(self):
        if self.is_purple:
            return True
        if not self.hollow_head:
            return False
        if self.is_tsc:
            return self.is_awakened
        if self.is_victim_or_h4k3r and self.state == "sleeping":
            return False
        return True

    def set_h4k3r_form(self, enabled):
        if not self.is_victim_or_h4k3r:
            return
        self.h4k3r_form = bool(enabled)
        self.rgb = VICTIM_GRAY
        if not self.h4k3r_form:
            self.h4k3r_control_load = 0.0
            self.sleep_timer = 0.0
            self.beam_timer = 0.0
            self.selected_box_rel = None
            if self.state == "sleeping":
                self.state = "idle"

    def hit_test(self, cx, cy):
        left = self.x - 28
        right = self.x + 28
        top = self.y - 88
        bottom = self.y + 8
        return left <= cx <= right and top <= cy <= bottom

    def draw_character_skill_effects(self, foot_y):
        if self.skill_effect_timer <= 0 and self.skill_shield_timer <= 0:
            return
        cx, cy = WIN_W // 2, foot_y - 42
        if self.skill_effect_timer > 0:
            progress = 1.0 - self.skill_effect_timer / 1.05
            if self.skill_effect_kind == "blue_aid":
                color, radius, width = 0x0066CCFF, 18 + int(progress * 22), 3
            elif self.skill_effect_kind == "green_music":
                color, radius, width = 0x0000CC66, 15 + int(progress * 34), 3
            elif self.skill_effect_kind == "yellow_tech":
                color, radius, width = 0x0000CCFF, 12 + int(progress * 28), 2
            elif self.skill_effect_kind == "red_rush":
                color, radius, width = 0x000000CC, 10 + int(progress * 18), 3
            else:
                color, radius, width = 0x00FFFFFF, 12, 2
            pen = gdi32.CreatePen(0, width, color)
            null_brush = gdi32.GetStockObject(NULL_BRUSH)
            old_pen = gdi32.SelectObject(self.hdc_mem, pen)
            old_brush = gdi32.SelectObject(self.hdc_mem, null_brush)
            gdi32.Ellipse(self.hdc_mem, cx-radius, cy-radius, cx+radius, cy+radius)
            if self.skill_effect_kind == "green_music":
                for side in (-1, 1):
                    nx = cx + side * (radius + 5)
                    ny = cy - 12 + int(math.sin(self.skill_effect_phase + side) * 4)
                    gdi32.MoveToEx(self.hdc_mem, nx, ny + 8, None)
                    gdi32.LineTo(self.hdc_mem, nx, ny - 5)
                    gdi32.Ellipse(self.hdc_mem, nx - 3, ny - 7, nx + 3, ny - 1)
            elif self.skill_effect_kind == "yellow_tech":
                for side in (-1, 1):
                    x = cx + side * radius
                    gdi32.MoveToEx(self.hdc_mem, x, cy - 7, None)
                    gdi32.LineTo(self.hdc_mem, x - side * 7, cy)
                    gdi32.LineTo(self.hdc_mem, x, cy + 7)
            gdi32.SelectObject(self.hdc_mem, old_pen)
            gdi32.SelectObject(self.hdc_mem, old_brush)
            gdi32.DeleteObject(pen)
        if self.skill_shield_timer > 0:
            shield_pen = gdi32.CreatePen(0, 2, 0x0066CCFF)
            null_brush = gdi32.GetStockObject(NULL_BRUSH)
            old_pen = gdi32.SelectObject(self.hdc_mem, shield_pen)
            old_brush = gdi32.SelectObject(self.hdc_mem, null_brush)
            pulse = int(math.sin(self.phase * 2.0) * 2)
            gdi32.Ellipse(self.hdc_mem, cx - 19 - pulse, cy - 30 - pulse,
                          cx + 19 + pulse, cy + 30 + pulse)
            gdi32.SelectObject(self.hdc_mem, old_pen)
            gdi32.SelectObject(self.hdc_mem, old_brush)
            gdi32.DeleteObject(shield_pen)

    def draw_big_hit_effect(self, foot_y):
        if self.big_hit_timer <= 0:
            return
        progress = 1.0 - (self.big_hit_timer / max(0.01, self.big_hit_max_time))
        cx = WIN_W // 2
        cy = foot_y - 42
        base_r = int((22 + progress * 46) * min(1.6, self.big_hit_power))

        outer_pen = gdi32.CreatePen(0, 4, 0x002848FF)
        inner_pen = gdi32.CreatePen(0, 2, 0x0066EEFF)
        null_brush = gdi32.GetStockObject(NULL_BRUSH)
        prev_p = gdi32.SelectObject(self.hdc_mem, outer_pen)
        prev_b = gdi32.SelectObject(self.hdc_mem, null_brush)

        gdi32.Ellipse(
            self.hdc_mem,
            cx - base_r,
            cy - base_r,
            cx + base_r,
            cy + base_r,
        )

        inner_r = max(8, int(base_r * 0.65))
        gdi32.SelectObject(self.hdc_mem, inner_pen)
        gdi32.Ellipse(
            self.hdc_mem,
            cx - inner_r,
            cy - inner_r,
            cx + inner_r,
            cy + inner_r,
        )

        for idx in range(8):
            angle = idx * (math.pi / 4.0) + progress * 0.5
            r_in = int(base_r * 0.85)
            r_out = int(base_r * 1.25)
            x1 = int(cx + math.cos(angle) * r_in)
            y1 = int(cy + math.sin(angle) * r_in)
            x2 = int(cx + math.cos(angle) * r_out)
            y2 = int(cy + math.sin(angle) * r_out)
            gdi32.MoveToEx(self.hdc_mem, x1, y1, None)
            gdi32.LineTo(self.hdc_mem, x2, y2)

        gdi32.SelectObject(self.hdc_mem, prev_p)
        gdi32.SelectObject(self.hdc_mem, prev_b)
        gdi32.DeleteObject(outer_pen)
        gdi32.DeleteObject(inner_pen)

    def _blit_png_part(self, part_data, cx, cy, target_w, target_h, flip_x=False):
        if part_data is None:
            return False
        pw, ph, pixels = part_data
        if pw <= 0 or ph <= 0 or target_w <= 0 or target_h <= 0:
            return False
        left = int(cx - target_w // 2)
        top = int(cy - target_h // 2)
        buf = (ctypes.c_uint32 * (WIN_W * WIN_H)).from_address(self.bits.value)

        for dy in range(target_h):
            sy = top + dy
            if sy < 0 or sy >= WIN_H:
                continue
            src_y = min(ph - 1, int(dy * ph / target_h))
            row_off = sy * WIN_W
            src_row = src_y * pw
            for dx in range(target_w):
                sx = left + dx
                if sx < 0 or sx >= WIN_W:
                    continue
                src_dx = (target_w - 1 - dx) if flip_x else dx
                src_x = min(pw - 1, int(src_dx * pw / target_w))
                argb = pixels[src_row + src_x]
                if (argb >> 24) & 0xFF:
                    buf[row_off + sx] = argb
        return True

    def draw_hazard_multi_png_figure(self, foot_y, f):
        cx = WIN_W // 2
        flip = f < 0
        # Hazard is drawn as a native pictogram; external generic stickman PNGs
        # made the silhouette inconsistent with the sign-like character.
        parts = {}

        step_idx = int(self.phase * 1.9) % 4
        if self.state in ("walk", "walk_away", "retreat_draw"):
            stride_map = (-8, 0, 8, 0)
            bob_map = (-1, 0, -1, 0)
            stride = stride_map[step_idx]
            bob = bob_map[step_idx]
            arm_l_dx = -stride * 0.7
            arm_r_dx = stride * 0.7
            leg_l_x = cx + stride
            leg_r_x = cx - stride
            torso_x = cx
            torso_y = foot_y - 34 + bob
            head_x = cx + 2 * f
            head_y = foot_y - 62 + bob
        elif self.state == "combat_stance":
            punch = 12 if self.punch_anim > 0.15 else 4
            kick = 12 if self.kick_anim > 0.15 else 0
            torso_x = cx + 2 * f
            torso_y = foot_y - 33
            head_x = cx + 4 * f
            head_y = foot_y - 61
            arm_l_dx = -8 * f
            arm_r_dx = (10 + punch) * f
            leg_l_x = cx - 7 * f
            leg_r_x = cx + (8 + kick) * f
        elif self.state in ("jump", "dragged"):
            torso_x = cx
            torso_y = foot_y - 36
            head_x = cx + 2 * f
            head_y = foot_y - 64
            arm_l_dx = -11 * f
            arm_r_dx = 11 * f
            leg_l_x = cx - 8 * f
            leg_r_x = cx + 9 * f
        elif self.state in ("hit_fall", "fallen", "sleeping"):
            torso_x = cx - 10 * f
            torso_y = foot_y - 16
            head_x = cx - 28 * f
            head_y = foot_y - 18
            arm_l_dx = -14 * f
            arm_r_dx = 6 * f
            leg_l_x = cx + 10 * f
            leg_r_x = cx + 16 * f
        else:
            torso_x = cx
            torso_y = foot_y - 34
            head_x = cx + 2 * f
            head_y = foot_y - 62
            arm_l_dx = -9 * f
            arm_r_dx = 9 * f
            leg_l_x = cx - 6 * f
            leg_r_x = cx + 6 * f

        arm_y = torso_y - 2
        leg_y = foot_y - 11

        used_external = False
        if "leg" in parts:
            used_external |= self._blit_png_part(parts["leg"], leg_l_x, leg_y, 10, 22, flip_x=flip)
            used_external |= self._blit_png_part(parts["leg"], leg_r_x, leg_y, 10, 22, flip_x=flip)
        if "arm" in parts:
            used_external |= self._blit_png_part(
                parts["arm"], torso_x + int(arm_l_dx), arm_y, 10, 20, flip_x=flip
            )
            used_external |= self._blit_png_part(
                parts["arm"], torso_x + int(arm_r_dx), arm_y, 10, 20, flip_x=flip
            )
        if "torso" in parts:
            used_external |= self._blit_png_part(parts["torso"], torso_x, torso_y, 20, 28, flip_x=flip)
        if "head" in parts:
            used_external |= self._blit_png_part(parts["head"], head_x, head_y, 18, 18, flip_x=flip)

        if used_external:
            return

        # Draw the silhouette in the white mask color. Hazard's render path
        # recolors that mask and sets alpha before presenting the layered window.
        border_pen = gdi32.CreatePen(0, 3, 0x00D0D0D0)
        body_brush = gdi32.CreateSolidBrush(TRUE_WHITE)
        head_brush = gdi32.CreateSolidBrush(TRUE_WHITE)

        prev_p = gdi32.SelectObject(self.hdc_mem, border_pen)
        prev_b = gdi32.SelectObject(self.hdc_mem, body_brush)

        # Broad, flat-ended pictogram limbs and a distinct torso.
        al_x = torso_x + int(arm_l_dx)
        ar_x = torso_x + int(arm_r_dx)
        left_arm = (POINT * 4)(
            POINT(torso_x - 6, arm_y - 6),
            POINT(torso_x - 1, arm_y - 5),
            POINT(al_x + 3, arm_y + 10),
            POINT(al_x - 4, arm_y + 10),
        )
        right_arm = (POINT * 4)(
            POINT(torso_x + 1, arm_y - 5),
            POINT(torso_x + 6, arm_y - 6),
            POINT(ar_x + 4, arm_y + 10),
            POINT(ar_x - 3, arm_y + 10),
        )
        gdi32.Polygon(self.hdc_mem, left_arm, 4)
        gdi32.Polygon(self.hdc_mem, right_arm, 4)

        left_leg = (POINT * 4)(
            POINT(torso_x - 7, torso_y + 7),
            POINT(torso_x - 1, torso_y + 8),
            POINT(leg_l_x + 4, foot_y),
            POINT(leg_l_x - 4, foot_y),
        )
        right_leg = (POINT * 4)(
            POINT(torso_x + 1, torso_y + 8),
            POINT(torso_x + 7, torso_y + 7),
            POINT(leg_r_x + 4, foot_y),
            POINT(leg_r_x - 4, foot_y),
        )
        gdi32.Polygon(self.hdc_mem, left_leg, 4)
        gdi32.Polygon(self.hdc_mem, right_leg, 4)
        gdi32.RoundRect(
            self.hdc_mem,
            torso_x - 8,
            torso_y - 14,
            torso_x + 8,
            torso_y + 12,
            2,
            2,
        )

        # The head is visibly detached from the pictogram body.
        gdi32.SelectObject(self.hdc_mem, head_brush)
        gdi32.Ellipse(self.hdc_mem, head_x - 8, head_y - 8, head_x + 8, head_y + 8)

        if self.hazard_burst_timer > 0:
            bolt_pen = gdi32.CreatePen(0, 2, 0x0028D8FF)
            gdi32.SelectObject(self.hdc_mem, bolt_pen)
            bx = ar_x + 6 * f
            by = arm_y
            gdi32.MoveToEx(self.hdc_mem, bx, by - 6, None)
            gdi32.LineTo(self.hdc_mem, bx + 6 * f, by - 1)
            gdi32.LineTo(self.hdc_mem, bx + 2 * f, by + 1)
            gdi32.LineTo(self.hdc_mem, bx + 8 * f, by + 6)
            gdi32.DeleteObject(bolt_pen)

        gdi32.SelectObject(self.hdc_mem, prev_p)
        gdi32.SelectObject(self.hdc_mem, prev_b)
        for obj in (border_pen, body_brush, head_brush):
            gdi32.DeleteObject(obj)

    def draw_head(self, head_x, head_y, head_r):
        if self.is_ballista:
            # Build the head from chunky scanlines instead of a smooth circle.
            dark_pen = gdi32.CreatePen(0, 1, 0x00202020)
            white_brush = gdi32.CreateSolidBrush(TRUE_WHITE)
            old_p = gdi32.SelectObject(self.hdc_mem, dark_pen)
            old_b = gdi32.SelectObject(self.hdc_mem, white_brush)
            row_widths = (6, 10, 14, 16, 16, 14, 10, 6)
            for row, width in enumerate(row_widths):
                y = head_y - 8 + row * 2
                x = head_x - width // 2
                gdi32.Rectangle(self.hdc_mem, x, y, x + width, y + 2)
            mouth_pen = gdi32.CreatePen(0, 1, 0x00202020)
            mouth_brush = gdi32.CreateSolidBrush(0x00202020)
            gdi32.SelectObject(self.hdc_mem, mouth_pen)
            gdi32.SelectObject(self.hdc_mem, mouth_brush)
            tx = head_x + 2 * self.facing
            gdi32.Rectangle(self.hdc_mem, tx - 4, head_y + 1, tx + 5, head_y + 4)
            gdi32.SelectObject(self.hdc_mem, old_p)
            gdi32.SelectObject(self.hdc_mem, old_b)
            for obj in (dark_pen, white_brush, mouth_pen, mouth_brush):
                gdi32.DeleteObject(obj)
            return

        if self.char_id == "agent":
            white_pen = gdi32.CreatePen(0, 4, 0x00FFFFFF)
            white_brush = gdi32.CreateSolidBrush(TRUE_WHITE)
            prev_p = gdi32.SelectObject(self.hdc_mem, white_pen)
            prev_b = gdi32.SelectObject(self.hdc_mem, white_brush)
            gdi32.Ellipse(
                self.hdc_mem,
                head_x - head_r,
                head_y - head_r,
                head_x + head_r,
                head_y + head_r,
            )

            f = self.facing
            glass_pen = gdi32.CreatePen(0, 2, 0x00101010)
            glass_brush = gdi32.CreateSolidBrush(0x00141414)
            gdi32.SelectObject(self.hdc_mem, glass_pen)
            gdi32.SelectObject(self.hdc_mem, glass_brush)
            gx = head_x + 3 * f
            gy = head_y - 1
            gdi32.Rectangle(self.hdc_mem, gx - 8, gy - 3, gx + 8, gy + 3)

            gdi32.SelectObject(self.hdc_mem, prev_p)
            gdi32.SelectObject(self.hdc_mem, prev_b)
            gdi32.DeleteObject(white_pen)
            gdi32.DeleteObject(white_brush)
            gdi32.DeleteObject(glass_pen)
            gdi32.DeleteObject(glass_brush)
            return

        if self.hollow_head:
            null_brush = gdi32.GetStockObject(NULL_BRUSH)
            prev = gdi32.SelectObject(self.hdc_mem, null_brush)
            gdi32.Ellipse(
                self.hdc_mem,
                head_x - head_r,
                head_y - head_r,
                head_x + head_r,
                head_y + head_r,
            )
            gdi32.SelectObject(self.hdc_mem, prev)
        else:
            gdi32.Ellipse(
                self.hdc_mem,
                head_x - head_r,
                head_y - head_r,
                head_x + head_r,
                head_y + head_r,
            )

    def draw_mitsi_character(self, foot_y, f):
        # Mitsi's canonical silhouette: white stick figure, soft grey dress,
        # dark grey hair tied into a ponytail, and long tapered limbs.
        hair_pen = gdi32.CreatePen(0, 2, 0x002B2B30)
        hair_brush = gdi32.CreateSolidBrush(0x00383840)
        body_pen = gdi32.CreatePen(0, 4, TRUE_WHITE)
        body_brush = gdi32.CreateSolidBrush(TRUE_WHITE)
        dress_pen = gdi32.CreatePen(0, 2, 0x008A8A98)
        dress_brush = gdi32.CreateSolidBrush(0x00D6D6E2)

        cx = WIN_W // 2
        moving = self.state in ("walk", "walk_away", "idle")
        bob = int(math.sin(self.phase) * 2) if moving else 0
        tilt = int(self.lean * 10)
        head_x = cx + tilt + 2 * f
        head_y = foot_y - 68 + bob
        head_r = 10

        old_p = gdi32.SelectObject(self.hdc_mem, hair_pen)
        old_b = gdi32.SelectObject(self.hdc_mem, hair_brush)

        # Ponytail sits behind the head and hangs to one side.
        tail_sway = int(math.sin(self.phase * 1.15) * 3) if moving else 0
        pony = (POINT * 6)(
            POINT(head_x - 5 * f, head_y - 5),
            POINT(head_x - 14 * f, head_y - 8),
            POINT(head_x - 22 * f, head_y - 2 + tail_sway),
            POINT(head_x - 24 * f, head_y + 10 + tail_sway),
            POINT(head_x - 17 * f, head_y + 13 + tail_sway),
            POINT(head_x - 10 * f, head_y + 4),
        )
        gdi32.Polygon(self.hdc_mem, pony, 6)

        # White, simple head with a dark hair cap and swept fringe.
        gdi32.SelectObject(self.hdc_mem, body_pen)
        gdi32.SelectObject(self.hdc_mem, body_brush)
        gdi32.Ellipse(
            self.hdc_mem,
            head_x - head_r,
            head_y - head_r,
            head_x + head_r,
            head_y + head_r,
        )

        gdi32.SelectObject(self.hdc_mem, hair_pen)
        gdi32.SelectObject(self.hdc_mem, hair_brush)
        cap = (POINT * 5)(
            POINT(head_x - head_r - 1, head_y - 1),
            POINT(head_x - head_r + 1, head_y - head_r + 1),
            POINT(head_x - 3, head_y - head_r - 3),
            POINT(head_x + 7, head_y - head_r + 1),
            POINT(head_x + head_r + 1, head_y + 1),
        )
        gdi32.Polygon(self.hdc_mem, cap, 5)
        fringe = (POINT * 4)(
            POINT(head_x - 2, head_y - head_r - 1),
            POINT(head_x + 7, head_y - head_r + 1),
            POINT(head_x + 3 * f, head_y - 2),
            POINT(head_x - 2, head_y - 4),
        )
        gdi32.Polygon(self.hdc_mem, fringe, 4)

        stride = int(math.sin(self.phase) * 6) if self.state in ("walk", "walk_away") else 0
        hip_y = foot_y - 28 + bob
        top_y = foot_y - 54 + bob
        dress_top_x = cx + tilt
        dress_pts = (POINT * 4)(
            POINT(dress_top_x - 7, top_y),
            POINT(dress_top_x + 7, top_y),
            POINT(cx + 16, hip_y + 4),
            POINT(cx - 16, hip_y + 4),
        )
        gdi32.SelectObject(self.hdc_mem, dress_pen)
        gdi32.SelectObject(self.hdc_mem, dress_brush)
        gdi32.Polygon(self.hdc_mem, dress_pts, 4)

        # Slim tapered arms; both remain visible around the dress.
        arm_swing = int(math.sin(self.phase) * 5) if self.state in ("walk", "walk_away") else 0
        gdi32.SelectObject(self.hdc_mem, body_pen)
        gdi32.SelectObject(self.hdc_mem, body_brush)
        left_arm = (POINT * 4)(
            POINT(dress_top_x - 5, top_y + 5),
            POINT(dress_top_x - 1, top_y + 6),
            POINT(cx - 13 - arm_swing, top_y + 24),
            POINT(cx - 17 - arm_swing, top_y + 22),
        )
        right_arm = (POINT * 4)(
            POINT(dress_top_x + 1, top_y + 6),
            POINT(dress_top_x + 5, top_y + 5),
            POINT(cx + 13 + arm_swing, top_y + 22),
            POINT(cx + 9 + arm_swing, top_y + 24),
        )
        gdi32.Polygon(self.hdc_mem, left_arm, 4)
        gdi32.Polygon(self.hdc_mem, right_arm, 4)

        # Long, narrow legs with pointed ends, partly visible below the dress.
        left_foot_x = cx - 8 + stride
        right_foot_x = cx + 8 - stride
        left_leg = (POINT * 4)(
            POINT(cx - 7, hip_y - 1),
            POINT(cx - 2, hip_y),
            POINT(left_foot_x - 1, foot_y - 2),
            POINT(left_foot_x - 4, foot_y - 2),
        )
        right_leg = (POINT * 4)(
            POINT(cx + 2, hip_y),
            POINT(cx + 7, hip_y - 1),
            POINT(right_foot_x + 4, foot_y - 2),
            POINT(right_foot_x + 1, foot_y - 2),
        )
        gdi32.Polygon(self.hdc_mem, left_leg, 4)
        gdi32.Polygon(self.hdc_mem, right_leg, 4)

        # Tiny dark shoes finish the tapered legs without oversized feet.
        shoe_pen = gdi32.CreatePen(0, 1, 0x002B2B30)
        shoe_brush = gdi32.CreateSolidBrush(0x002B2B30)
        gdi32.SelectObject(self.hdc_mem, shoe_pen)
        gdi32.SelectObject(self.hdc_mem, shoe_brush)
        gdi32.Ellipse(self.hdc_mem, left_foot_x - 4, foot_y - 4, left_foot_x + 3, foot_y)
        gdi32.Ellipse(self.hdc_mem, right_foot_x - 3, foot_y - 4, right_foot_x + 4, foot_y)

        gdi32.SelectObject(self.hdc_mem, old_p)
        gdi32.SelectObject(self.hdc_mem, old_b)
        for obj in (
            hair_pen, hair_brush, body_pen, body_brush,
            dress_pen, dress_brush, shoe_pen, shoe_brush,
        ):
            gdi32.DeleteObject(obj)

    def draw_character_gear(self, head_x, head_y, head_r, shoulder_x, shoulder_y, hip_x, hip_y, h1x, h1y, foot_y, f):
        if self.char_id == "king_orange":
            crown_pen = gdi32.CreatePen(0, 2, 0x001888CC)
            crown_brush = gdi32.CreateSolidBrush(0x0028D8FF)
            gem_brush = gdi32.CreateSolidBrush(0x0055AAFF)
            prev_p = gdi32.SelectObject(self.hdc_mem, crown_pen)
            prev_b = gdi32.SelectObject(self.hdc_mem, crown_brush)

            top_crown_y = head_y - head_r - 9
            bot_crown_y = head_y - head_r + 1
            crown_pts = (POINT * 7)(
                POINT(head_x - 9, bot_crown_y),
                POINT(head_x - 10, top_crown_y),
                POINT(head_x - 4, bot_crown_y - 4),
                POINT(head_x, top_crown_y - 3),
                POINT(head_x + 4, bot_crown_y - 4),
                POINT(head_x + 10, top_crown_y),
                POINT(head_x + 9, bot_crown_y),
            )
            gdi32.Polygon(self.hdc_mem, crown_pts, 7)

            gdi32.SelectObject(self.hdc_mem, gem_brush)
            gdi32.Ellipse(
                self.hdc_mem,
                head_x - 2,
                bot_crown_y - 5,
                head_x + 2,
                bot_crown_y - 1,
            )

            cape_pen = gdi32.CreatePen(0, 2, 0x001E55A8)
            cape_brush = gdi32.CreateSolidBrush(0x002466C4)
            gdi32.SelectObject(self.hdc_mem, cape_pen)
            gdi32.SelectObject(self.hdc_mem, cape_brush)
            pts = (POINT * 4)(
                POINT(shoulder_x - 3 * f, shoulder_y + 2),
                POINT(shoulder_x - 16 * f, shoulder_y + 10),
                POINT(hip_x - 19 * f, hip_y + 12),
                POINT(hip_x - 4 * f, hip_y + 5),
            )
            gdi32.Polygon(self.hdc_mem, pts, 4)

            staff_color = 0x0055FFFF if self.staff_skill_timer > 0 else 0x00CC55CC
            staff_pen = gdi32.CreatePen(0, 4, staff_color)
            gdi32.SelectObject(self.hdc_mem, staff_pen)
            sx = h1x + 4 * f
            top_y = shoulder_y - 32
            bot_y = foot_y - 2
            gdi32.MoveToEx(self.hdc_mem, sx, bot_y, None)
            gdi32.LineTo(self.hdc_mem, sx, top_y)

            core_color = 0x003388FF if self.staff_skill_timer > 0 else 0x0033DDFF
            core_brush = gdi32.CreateSolidBrush(core_color)
            gdi32.SelectObject(self.hdc_mem, core_brush)
            gdi32.Rectangle(self.hdc_mem, sx - 5, top_y - 9, sx + 5, top_y + 2)

            if self.staff_skill_timer > 0:
                wave_pen = gdi32.CreatePen(0, 3, 0x0044AAFF)
                null_brush = gdi32.GetStockObject(NULL_BRUSH)
                gdi32.SelectObject(self.hdc_mem, wave_pen)
                gdi32.SelectObject(self.hdc_mem, null_brush)
                gdi32.Ellipse(
                    self.hdc_mem, sx - 15, top_y - 19, sx + 15, top_y + 11
                )
                gdi32.DeleteObject(wave_pen)

            gdi32.SelectObject(self.hdc_mem, prev_p)
            gdi32.SelectObject(self.hdc_mem, prev_b)
            gdi32.DeleteObject(crown_pen)
            gdi32.DeleteObject(crown_brush)
            gdi32.DeleteObject(gem_brush)
            gdi32.DeleteObject(cape_pen)
            gdi32.DeleteObject(cape_brush)
            gdi32.DeleteObject(staff_pen)
            gdi32.DeleteObject(core_brush)

        elif self.char_id == "agent":
            ui_pen = gdi32.CreatePen(0, 2, 0x00FFAA22)
            prev_p = gdi32.SelectObject(self.hdc_mem, ui_pen)
            gdi32.MoveToEx(self.hdc_mem, h1x, h1y - 6, None)
            gdi32.LineTo(self.hdc_mem, h1x, h1y + 6)
            gdi32.SelectObject(self.hdc_mem, prev_p)
            gdi32.DeleteObject(ui_pen)

        elif self.char_id == "primal":
            sketch_pen = gdi32.CreatePen(0, 3, 0x004B6E8C)
            prev_p = gdi32.SelectObject(self.hdc_mem, sketch_pen)
            gdi32.MoveToEx(self.hdc_mem, h1x - 4 * f, h1y + 6, None)
            gdi32.LineTo(self.hdc_mem, h1x + 18 * f, h1y - 14)
            gdi32.MoveToEx(self.hdc_mem, shoulder_x - 4 * f, shoulder_y + 6, None)
            gdi32.LineTo(self.hdc_mem, shoulder_x + 4 * f, shoulder_y + 6)
            gdi32.SelectObject(self.hdc_mem, prev_p)
            gdi32.DeleteObject(sketch_pen)

        elif self.is_ballista:
            blade_pen = gdi32.CreatePen(0, 2, 0x00E8EEFF)
            blade_brush = gdi32.CreateSolidBrush(0x00C8D8FF)
            prev_p = gdi32.SelectObject(self.hdc_mem, blade_pen)
            prev_b = gdi32.SelectObject(self.hdc_mem, blade_brush)

            bx = h1x + 3 * f
            by = h1y - 2
            pts = (POINT * 4)(
                POINT(bx, by),
                POINT(bx + 8 * f, by - 4),
                POINT(bx + 16 * f, by),
                POINT(bx + 8 * f, by + 4),
            )
            gdi32.Polygon(self.hdc_mem, pts, 4)

            if self.punch_anim > 0 or self.kick_anim > 0 or self.slide_timer > 0:
                gun_pen = gdi32.CreatePen(0, 2, 0x00555555)
                gdi32.SelectObject(self.hdc_mem, gun_pen)
                draw_pixel_segment(self.hdc_mem, head_x + 4 * f, head_y, head_x + 14 * f, head_y, step=3)
                gdi32.DeleteObject(gun_pen)

            gdi32.SelectObject(self.hdc_mem, prev_p)
            gdi32.SelectObject(self.hdc_mem, prev_b)
            gdi32.DeleteObject(blade_pen)
            gdi32.DeleteObject(blade_brush)

        elif self.char_id == "red":
            # Red's yellow headband, seen in later Animation vs. Minecraft appearances.
            hb_pen = gdi32.CreatePen(0, 3, 0x0000CCFF)
            prev_p = gdi32.SelectObject(self.hdc_mem, hb_pen)
            gdi32.MoveToEx(self.hdc_mem, head_x - 9 * f, head_y - 3, None)
            gdi32.LineTo(self.hdc_mem, head_x + 9 * f, head_y - 3)
            gdi32.SelectObject(self.hdc_mem, prev_p)
            gdi32.DeleteObject(hb_pen)

        elif self.is_purple:
            wing_pen = gdi32.CreatePen(0, 2, 0x007A22B8)
            wing_brush = gdi32.CreateSolidBrush(0x00C848F0)
            prev_p = gdi32.SelectObject(self.hdc_mem, wing_pen)
            prev_b = gdi32.SelectObject(self.hdc_mem, wing_brush)

            spread = 18 if self.elytra_gliding else 6
            flap = int(math.sin(self.phase * 2.5) * 3) if self.elytra_gliding else 0
            back_x = shoulder_x - 3 * f
            back_y = shoulder_y + 3

            wing_pts = (POINT * 4)(
                POINT(back_x, back_y),
                POINT(back_x - (10 + spread) * f, back_y - 10 - flap),
                POINT(back_x - (14 + spread) * f, back_y + 14 - flap),
                POINT(back_x - 2 * f, back_y + 14),
            )
            gdi32.Polygon(self.hdc_mem, wing_pts, 4)

            gdi32.SelectObject(self.hdc_mem, prev_p)
            gdi32.SelectObject(self.hdc_mem, prev_b)
            gdi32.DeleteObject(wing_pen)
            gdi32.DeleteObject(wing_brush)

    def draw_tsc_awakened_and_art(self, hand_x, hand_y, foot_y, f):
        if not self.is_tsc:
            return

        cx = WIN_W // 2
        cy = foot_y - 42

        if self.is_awakened:
            # The awakened form is surrounded by drifting green Life Particle
            # wisps rather than static concentric aura rings.
            outer_pen = gdi32.CreatePen(0, 1, 0x0006FA6B)
            outer_brush = gdi32.CreateSolidBrush(0x0006FA6B)
            core_pen = gdi32.CreatePen(0, 1, 0x00A8FFB8)
            core_brush = gdi32.CreateSolidBrush(0x00A8FFB8)
            prev_p = gdi32.SelectObject(self.hdc_mem, outer_pen)
            prev_b = gdi32.SelectObject(self.hdc_mem, outer_brush)

            for particle_idx in range(11):
                angle = self.phase * 1.55 + particle_idx * (math.tau / 11.0)
                drift = math.sin(self.phase * 2.2 + particle_idx * 1.7)
                rx = 34 + drift * 8
                ry = 45 + math.cos(self.phase * 1.8 + particle_idx) * 7
                px = int(cx + math.cos(angle) * rx)
                py = int(cy + math.sin(angle) * ry)
                radius = 2 + int(particle_idx % 3 == 0)
                gdi32.Ellipse(self.hdc_mem, px-radius-2, py-radius-2, px+radius+2, py+radius+2)
                gdi32.SelectObject(self.hdc_mem, core_pen)
                gdi32.SelectObject(self.hdc_mem, core_brush)
                gdi32.Ellipse(self.hdc_mem, px-radius, py-radius, px+radius, py+radius)
                gdi32.SelectObject(self.hdc_mem, outer_pen)
                gdi32.SelectObject(self.hdc_mem, outer_brush)

            # Short electrical filaments stay close to the figure.
            for arc_idx in range(4):
                angle = self.phase * 1.9 + arc_idx * (math.pi / 2.0)
                radius = 38 + int(math.sin(self.phase * 3.0 + arc_idx) * 5)
                sx = int(cx + math.cos(angle) * radius)
                sy = int(cy + math.sin(angle) * radius)
                side = -1 if arc_idx % 2 else 1
                gdi32.MoveToEx(self.hdc_mem, sx, sy, None)
                for segment in range(1, 4):
                    t = segment / 4.0
                    ex = int(sx + math.cos(angle) * (8*t) + side * math.sin(self.phase*5+segment) * 4)
                    ey = int(sy + math.sin(angle) * (8*t) + side * math.cos(self.phase*5+segment) * 4)
                    gdi32.LineTo(self.hdc_mem, ex, ey)

            if self.awaken_pulse_timer > 0:
                wave_prog = 1.0 - min(1.0, self.awaken_pulse_timer / 1.4)
                wave_r = int(14 + wave_prog * 42)
                wave_pen = gdi32.CreatePen(0, 2, 0x0060FF8C)
                null_brush = gdi32.GetStockObject(NULL_BRUSH)
                old_wave_pen = gdi32.SelectObject(self.hdc_mem, wave_pen)
                old_wave_brush = gdi32.SelectObject(self.hdc_mem, null_brush)
                gdi32.Ellipse(self.hdc_mem, cx-wave_r, cy-wave_r, cx+wave_r, cy+wave_r)
                gdi32.SelectObject(self.hdc_mem, old_wave_pen)
                gdi32.SelectObject(self.hdc_mem, old_wave_brush)
                gdi32.DeleteObject(wave_pen)

            gdi32.SelectObject(self.hdc_mem, prev_p)
            gdi32.SelectObject(self.hdc_mem, prev_b)
            for obj in (outer_pen, outer_brush, core_pen, core_brush):
                gdi32.DeleteObject(obj)
            return

        # Base (unawakened) TSC uses pencil & drawn constructs
        is_drawing = (
            self.pencil_active_timer > 0
            or self.draw_anim > 0
            or self.draw_channel_timer > 0
        )
        if is_drawing:
            pen_body = gdi32.CreatePen(0, 4, 0x0024B8FA)
            pen_tip = gdi32.CreatePen(0, 3, 0x001E1E1E)
            prev_p = gdi32.SelectObject(self.hdc_mem, pen_body)
            stroke_lift = int(
                (self.draw_anim * 10)
                + (math.sin(self.phase * 6.0) * 5 if self.draw_channel_timer > 0 else 0)
            )
            tip_x = hand_x + 20 * f
            tip_y = hand_y - 8 - stroke_lift
            gdi32.MoveToEx(self.hdc_mem, hand_x - 3 * f, hand_y + 1, None)
            gdi32.LineTo(self.hdc_mem, tip_x, tip_y)
            gdi32.SelectObject(self.hdc_mem, pen_tip)
            gdi32.MoveToEx(self.hdc_mem, tip_x, tip_y, None)
            gdi32.LineTo(self.hdc_mem, tip_x + 4 * f, tip_y - 1)
            gdi32.SelectObject(self.hdc_mem, prev_p)
            gdi32.DeleteObject(pen_body)
            gdi32.DeleteObject(pen_tip)

        if self.drawn_timer > 0 and self.drawn_shape is not None:
            art_pen = gdi32.CreatePen(0, 4, 0x0024B8FA)
            prev_p = gdi32.SelectObject(self.hdc_mem, art_pen)
            base_x = int(WIN_W // 2 + (24 + self.drawn_offset_x) * f)
            base_y = foot_y - 38
            if self.drawn_shape == "blade":
                gdi32.MoveToEx(self.hdc_mem, base_x, base_y + 14, None)
                gdi32.LineTo(self.hdc_mem, base_x + 28 * f, base_y - 24)
                gdi32.LineTo(self.hdc_mem, base_x + 12 * f, base_y - 28)
                gdi32.LineTo(self.hdc_mem, base_x, base_y + 14)
            elif self.drawn_shape == "block":
                gdi32.Rectangle(self.hdc_mem, base_x - 10, base_y - 14, base_x + 14, base_y + 10)
            gdi32.SelectObject(self.hdc_mem, prev_p)
            gdi32.DeleteObject(art_pen)

    def draw_tco_effects(self, head_x, head_y, h1x, h1y, h2x, h2y, f1x, f1y, f2x, f2y, f):
        if not self.is_tco and not (self.is_tsc and self.laser_active):
            return
        # TCO does NOT use fire when doing nothing / idle
        is_doing_nothing = (
            not self.tco_active
            and not self.laser_active
            and self.state in ("idle", "sleeping", "fallen")
            and abs(self.vx) < 0.3
            and abs(self.vy) < 0.3
        )
        if is_doing_nothing:
            return

        if self.tco_active:
            outer_pen = gdi32.CreatePen(0, 7, 0x001455FF)
            inner_pen = gdi32.CreatePen(0, 3, 0x0033E6FF)
            prev_pen = gdi32.SelectObject(self.hdc_mem, outer_pen)
            flicker = int(math.sin(self.phase * 2.5) * 4)
            for hx, hy in ((h1x, h1y), (h2x, h2y)):
                gdi32.MoveToEx(self.hdc_mem, hx, hy, None)
                gdi32.LineTo(self.hdc_mem, hx + (16 + flicker) * f, hy - 6)
                gdi32.SelectObject(self.hdc_mem, inner_pen)
                gdi32.MoveToEx(self.hdc_mem, hx, hy, None)
                gdi32.LineTo(self.hdc_mem, hx + (10 + flicker) * f, hy - 4)
                gdi32.SelectObject(self.hdc_mem, outer_pen)
            if self.y < self.support_y - 2 or self.vy < 0:
                for fx, fy in ((f1x, f1y), (f2x, f2y)):
                    gdi32.MoveToEx(self.hdc_mem, fx, fy, None)
                    gdi32.LineTo(self.hdc_mem, fx - 4 * f, fy + 14 + flicker)
            gdi32.SelectObject(self.hdc_mem, prev_pen)
            gdi32.DeleteObject(outer_pen)
            gdi32.DeleteObject(inner_pen)

        if self.laser_active:
            if self.is_tsc and self.is_awakened:
                beam_outer = gdi32.CreatePen(0, 11, 0x0000B52B)
                beam_core = gdi32.CreatePen(0, 4, 0x009CFFB5)
            else:
                beam_outer = gdi32.CreatePen(0, 5, 0x001E28FF)
                beam_core = gdi32.CreatePen(0, 2, 0x0080F0FF)
            prev_pen = gdi32.SelectObject(self.hdc_mem, beam_outer)
            eye_x = head_x + 5 * f
            eye_y = head_y - 1
            end_x = WIN_W - 2 if f == 1 else 2
            end_y = eye_y + 10
            gdi32.MoveToEx(self.hdc_mem, eye_x, eye_y, None)
            gdi32.LineTo(self.hdc_mem, end_x, end_y)
            gdi32.SelectObject(self.hdc_mem, beam_core)
            gdi32.MoveToEx(self.hdc_mem, eye_x, eye_y, None)
            gdi32.LineTo(self.hdc_mem, end_x, end_y)
            gdi32.SelectObject(self.hdc_mem, prev_pen)
            gdi32.DeleteObject(beam_outer)
            gdi32.DeleteObject(beam_core)

    def draw_h4k3r_effects(self, head_x, head_y, foot_y, f):
        if not self.is_victim_or_h4k3r:
            return
        if self.state == "sleeping":
            zzz_pen = gdi32.CreatePen(0, 3, 0x00FFAA66)
            prev_p = gdi32.SelectObject(self.hdc_mem, zzz_pen)
            zx = head_x + 12 * f
            zy = head_y - 18
            gdi32.MoveToEx(self.hdc_mem, zx, zy, None)
            gdi32.LineTo(self.hdc_mem, zx + 10, zy)
            gdi32.LineTo(self.hdc_mem, zx, zy + 10)
            gdi32.LineTo(self.hdc_mem, zx + 10, zy + 10)
            gdi32.SelectObject(self.hdc_mem, prev_p)
            gdi32.DeleteObject(zzz_pen)
            return

        if self.h4k3r_form:
            scr_pen = gdi32.CreatePen(0, 2, 0x00FFCC33)
            scr_brush = gdi32.CreateSolidBrush(0x00FF7700)
            prev_p = gdi32.SelectObject(self.hdc_mem, scr_pen)
            prev_b = gdi32.SelectObject(self.hdc_mem, scr_brush)
            sx = head_x + 2 * f
            sy = head_y - 3
            gdi32.Rectangle(self.hdc_mem, sx - 6, sy - 4, sx + 9, sy + 4)
            pupil_pen = gdi32.CreatePen(0, 2, 0x00FFFFFF)
            gdi32.SelectObject(self.hdc_mem, pupil_pen)
            gdi32.MoveToEx(self.hdc_mem, sx + 1 * f, sy, None)
            gdi32.LineTo(self.hdc_mem, sx + 3 * f, sy)
            gdi32.DeleteObject(pupil_pen)

            if self.beam_timer > 0:
                beam_pen = gdi32.CreatePen(0, 3, 0x00FF7700)
                gdi32.SelectObject(self.hdc_mem, beam_pen)
                tx = int(WIN_W // 2 + self.beam_target_rel[0])
                ty = int(foot_y - 42 + self.beam_target_rel[1])
                tx = max(4, min(WIN_W - 4, tx))
                ty = max(4, min(WIN_H - 4, ty))
                gdi32.MoveToEx(self.hdc_mem, sx + 5 * f, sy, None)
                gdi32.LineTo(self.hdc_mem, tx, ty)
                gdi32.DeleteObject(beam_pen)

            if self.selected_box_rel is not None:
                box_pen = gdi32.CreatePen(0, 2, 0x00FFAA00)
                null_brush = gdi32.GetStockObject(NULL_BRUSH)
                gdi32.SelectObject(self.hdc_mem, box_pen)
                gdi32.SelectObject(self.hdc_mem, null_brush)
                bx, by, bw, bh = self.selected_box_rel
                left = max(4, int(WIN_W // 2 + bx - bw // 2))
                top = max(4, int(foot_y - 42 + by - bh // 2))
                right = min(WIN_W - 4, left + bw)
                bottom = min(WIN_H - 4, top + bh)
                if right > left and bottom > top:
                    gdi32.Rectangle(self.hdc_mem, left, top, right, bottom)
                gdi32.DeleteObject(box_pen)

            gdi32.SelectObject(self.hdc_mem, prev_p)
            gdi32.SelectObject(self.hdc_mem, prev_b)
            gdi32.DeleteObject(scr_pen)
            gdi32.DeleteObject(scr_brush)

    def _draw_tdl_spike(self, hx, hy, f, length=18, tilt=0):
        spike_pen = gdi32.CreatePen(0, 3, 0x002626FF)
        spike_brush = gdi32.CreateSolidBrush(0x003C3CFF)
        prev_p = gdi32.SelectObject(self.hdc_mem, spike_pen)
        prev_b = gdi32.SelectObject(self.hdc_mem, spike_brush)

        tip_x = hx + length * f
        tip_y = hy - 4 + tilt
        base_top_x = hx + 3 * f
        base_top_y = hy - 4
        base_bot_x = hx + 3 * f
        base_bot_y = hy + 4

        pts = (POINT * 3)(
            POINT(base_top_x, base_top_y),
            POINT(tip_x, tip_y),
            POINT(base_bot_x, base_bot_y),
        )
        gdi32.Polygon(self.hdc_mem, pts, 3)

        gdi32.SelectObject(self.hdc_mem, prev_p)
        gdi32.SelectObject(self.hdc_mem, prev_b)
        gdi32.DeleteObject(spike_pen)
        gdi32.DeleteObject(spike_brush)

    def draw_tdl_effects(self, foot_y, h1x, h1y, h2x, h2y, f):
        if not self.is_tdl:
            return

        # Spikes on TDL (not trident prongs)
        spike_len = 22 if self.vira_form else 16
        self._draw_tdl_spike(h1x, h1y, f, length=spike_len, tilt=-2)
        self._draw_tdl_spike(h2x, h2y, f, length=max(12, spike_len - 4), tilt=2)

        # viraTDL form adds Vira-band/ViraBot surge & crimson aura
        if self.vira_form:
            aura_pen = gdi32.CreatePen(0, 4, 0x0024105A)
            null_brush = gdi32.GetStockObject(NULL_BRUSH)
            prev_p = gdi32.SelectObject(self.hdc_mem, aura_pen)
            prev_b = gdi32.SelectObject(self.hdc_mem, null_brush)
            pulse = int(math.sin(self.phase * 2.6) * 5)
            gdi32.Ellipse(
                self.hdc_mem,
                WIN_W // 2 - 40 - pulse,
                foot_y - 90 - pulse,
                WIN_W // 2 + 40 + pulse,
                foot_y + 6 + pulse,
            )
            gdi32.SelectObject(self.hdc_mem, prev_p)
            gdi32.SelectObject(self.hdc_mem, prev_b)
            gdi32.DeleteObject(aura_pen)

            if self.virabots:
                bot_pen = gdi32.CreatePen(0, 3, 0x002828FF)
                bot_brush = gdi32.CreateSolidBrush(0x001E1E90)
                prev_p = gdi32.SelectObject(self.hdc_mem, bot_pen)
                prev_b = gdi32.SelectObject(self.hdc_mem, bot_brush)
                for rx, ry, vph in self.virabots:
                    bx = int(WIN_W // 2 + rx + math.cos(vph) * 8)
                    by = int(foot_y - 45 + ry + math.sin(vph * 1.4) * 8)
                    gdi32.Ellipse(self.hdc_mem, bx - 6, by - 6, bx + 6, by + 6)
                    gdi32.MoveToEx(self.hdc_mem, bx - 9, by - 4, None)
                    gdi32.LineTo(self.hdc_mem, bx, by + 2)
                    gdi32.LineTo(self.hdc_mem, bx + 9, by - 4)
                gdi32.SelectObject(self.hdc_mem, prev_p)
                gdi32.SelectObject(self.hdc_mem, prev_b)
                gdi32.DeleteObject(bot_pen)
                gdi32.DeleteObject(bot_brush)

    def _find_landing_surface(self, next_x, prev_y, next_y, windows, extra_platforms=None):
        best_y = self.ground_y
        best_plat = None
        for w in list(windows) + list(extra_platforms or []):
            w_left, w_top, w_right = w["left"], w["top"], w["right"]
            if (w_left - 12) <= next_x <= (w_right + 12):
                if prev_y <= w_top + 10 and next_y >= w_top and w_top < best_y:
                    best_y = float(w_top)
                    best_plat = (w_left, w_top, w_right, w["bottom"])
        return best_y, best_plat

    def _hits_window_side(self, next_x, next_y, windows):
        body_top = next_y - 76
        body_bottom = next_y - 4
        for w in windows:
            w_left, w_top, w_right, w_bottom = w["left"], w["top"], w["right"], w["bottom"]
            if body_bottom > (w_top + 12) and body_top < w_bottom:
                if self.facing == 1 and self.x <= w_left + 4 and (next_x + 14) >= w_left:
                    return True
                if self.facing == -1 and self.x >= w_right - 4 and (next_x - 14) <= w_right:
                    return True
        return False

    def _at_platform_edge(self, windows):
        if self.current_platform is None:
            return False
        w_left, _w_top, w_right, _w_bottom = self.current_platform
        if self.facing == 1 and self.x >= w_right - 6:
            return True
        if self.facing == -1 and self.x <= w_left + 6:
            return True
        return False

    def _launch_flight_or_jump(self, vx_scale=1.0, vy_jump=-12.5):
        self.state = "jump"
        self.vx = self.facing * (6.2 if self.is_purple else 5.2) * vx_scale
        self.vy = -5.0 if self.is_purple else (-7.5 if self.can_fly() else vy_jump)
        self.elytra_gliding = self.is_purple
        self.current_platform = None
        self.support_y = self.ground_y

    def _deploy_tsc_drawing(
        self, target=None, cx=None, knock_cursor_cb=None, kill_target_cb=None
    ):
        shape = self.pending_shape or random.choice(["blade", "block"])
        self.pending_shape = None
        self.draw_channel_timer = 0.0
        self.pencil_active_timer = 2.0
        self.draw_anim = 1.0
        self.drawn_shape = shape
        self.drawn_timer = 1.4
        self.drawn_offset_x = 0.0
        self.special_cooldown = random.uniform(3.2, 5.2)

        if target is not None:
            self.facing = 1 if target.x >= self.x else -1
        elif cx is not None:
            self.facing = 1 if cx >= self.x else -1

        self.state = "combat_stance"
        self.attack_cooldown = 0.45
        dmg = 34.0 if (self.is_awakened or shape == "block") else 22.0
        is_big = dmg >= BIG_DAMAGE_THRESHOLD
        if target is not None and abs(target.x - self.x) < 210:
            if self.can_kill_stickmen() and kill_target_cb is not None and random.random() < 0.55:
                kill_target_cb(self.char_id, target.char_id)
            else:
                target.receive_hit(self.x, damage=dmg, heavy=is_big, kill_cb=kill_target_cb, attacker_cid=self.char_id)
        elif cx is not None and abs(cx - self.x) < 210 and knock_cursor_cb is not None:
            kb = min(90.0, 26.0 + dmg * 1.1)
            knock_cursor_cb(self.facing * kb, -14.0 - dmg * 0.25)

    def _unleash_awakened_tsc_surge(
        self, target=None, cx=None, knock_cursor_cb=None, kill_target_cb=None
    ):
        self.awaken_pulse_timer = 1.4
        self.laser_active = True
        self.tsc_laser_timer = 0.95
        self.special_cooldown = random.uniform(2.2, 3.6)
        self.state = "combat_stance"
        self.attack_cooldown = 0.35
        dmg = 38.0
        if target is not None and abs(target.x - self.x) < 230:
            if kill_target_cb is not None and random.random() < 0.55:
                kill_target_cb(self.char_id, target.char_id)
            else:
                target.receive_hit(
                    self.x,
                    damage=dmg,
                    heavy=True,
                    kill_cb=kill_target_cb,
                    attacker_cid=self.char_id,
                )
        elif cx is not None and abs(cx - self.x) < 230 and knock_cursor_cb is not None:
            knock_cursor_cb(self.facing * 68.0, -24.0)

    def _trigger_special_ability(
        self,
        target=None,
        cx=None,
        cy=None,
        windows=None,
        attacking_cursor=False,
        knock_cursor_cb=None,
        kill_target_cb=None,
    ):
        if not self.has_special:
            return
        if self.is_victim_or_h4k3r and self.state == "sleeping":
            return

        if self.is_tsc:
            if self.is_awakened:
                self._unleash_awakened_tsc_surge(
                    target=target,
                    cx=cx,
                    knock_cursor_cb=knock_cursor_cb,
                    kill_target_cb=kill_target_cb,
                )
                return

            if self.state != "retreat_draw" and self.draw_channel_timer <= 0:
                threat_x = target.x if target is not None else cx
                if threat_x is not None and abs(threat_x - self.x) < 155:
                    away = -1 if threat_x >= self.x else 1
                    self.facing = away
                    self.pending_shape = random.choice(["blade", "block"])
                    self.state = "retreat_draw"
                    self.state_timer = 0.65
                    self.pencil_active_timer = 1.5
                    return
            if self.draw_channel_timer <= 0:
                self.pending_shape = random.choice(["blade", "block"])
                self.draw_channel_timer = 0.55
                self.pencil_active_timer = 1.2
                self.draw_anim = 0.8
            return

        self.special_cooldown = random.uniform(2.5, 4.4)

        if self.char_id == "red":
            # Red: impulsive, close-range rush.
            self.skill_effect_kind = "red_rush"
            self.skill_effect_timer = 0.62
            self.state = "jump"
            self.vx = self.facing * 10.5
            self.vy = -3.8
            self.current_platform = None
            self.support_y = self.ground_y
            self.punch_anim = 1.0
            if target is not None and abs(target.x - self.x) < 175:
                target.receive_hit(self.x, damage=24.0, heavy=False, kill_cb=kill_target_cb, attacker_cid=self.char_id)
            elif cx is not None and abs(cx - self.x) < 175 and knock_cursor_cb is not None:
                knock_cursor_cb(self.facing * 42.0, -12.0)
            return

        if self.char_id == "blue":
            # Blue favours recovery and protection over aggression.
            self.skill_effect_kind = "blue_aid"
            self.skill_effect_timer = 1.05
            self.skill_shield_timer = 2.0
            self.hp = min(self.max_hp, self.hp + 22.0)
            self.state = "combat_stance"
            self.vx *= 0.35
            return

        if self.char_id == "green":
            # Green's musical talent creates a rhythmic pulse.
            self.skill_effect_kind = "green_music"
            self.skill_effect_timer = 0.9
            self.state = "combat_stance"
            self.punch_anim = 0.7
            if target is not None and abs(target.x - self.x) < 195:
                target.receive_hit(self.x, damage=18.0, heavy=False, kill_cb=kill_target_cb, attacker_cid=self.char_id)
                target.vx += (1 if target.x >= self.x else -1) * 5.5
            elif cx is not None and abs(cx - self.x) < 195 and knock_cursor_cb is not None:
                knock_cursor_cb(self.facing * 32.0, -10.0)
            return

        if self.char_id == "yellow":
            # Yellow uses a deliberate, longer-range technical pulse.
            self.skill_effect_kind = "yellow_tech"
            self.skill_effect_timer = 0.75
            self.state = "combat_stance"
            self.vx = 0.0
            if target is not None and abs(target.x - self.x) < 245:
                target.receive_hit(self.x, damage=23.0, heavy=False, kill_cb=kill_target_cb, attacker_cid=self.char_id)
            elif cx is not None and abs(cx - self.x) < 245 and knock_cursor_cb is not None:
                knock_cursor_cb(self.facing * 38.0, -9.0)
            return

        if self.is_hazard:
            self.hazard_burst_timer = 1.6
            self.state = "combat_stance"
            self.punch_anim = 1.0
            dmg = 30.0
            if target is not None and abs(target.x - self.x) < 200:
                target.receive_hit(self.x, damage=dmg, heavy=True, kill_cb=kill_target_cb, attacker_cid=self.char_id)
            elif cx is not None and abs(cx - self.x) < 200 and knock_cursor_cb is not None:
                knock_cursor_cb(self.facing * (26.0 + dmg * 1.1), -20.0)
            return

        if self.is_purple:
            self.state = "jump"
            self.elytra_gliding = True
            self.vx = self.facing * 8.5
            self.vy = -6.5
            self.current_platform = None
            self.support_y = self.ground_y
            if target is not None and abs(target.x - self.x) < 150:
                target.receive_hit(self.x, damage=22.0, heavy=False, kill_cb=kill_target_cb, attacker_cid=self.char_id)
            elif cx is not None and abs(cx - self.x) < 150 and knock_cursor_cb is not None:
                knock_cursor_cb(self.facing * 36.0, -14.0)
            return

        if self.is_king_orange:
            self.staff_skill_timer = 2.4
            self.state = "combat_stance"
            self.punch_anim = 1.0
            dmg = 32.0
            if target is not None and abs(target.x - self.x) < 180:
                if self.can_kill_stickmen() and kill_target_cb is not None and random.random() < 0.45:
                    kill_target_cb(self.char_id, target.char_id)
                else:
                    target.receive_hit(self.x, damage=dmg, heavy=True, kill_cb=kill_target_cb, attacker_cid=self.char_id)
            elif cx is not None and abs(cx - self.x) < 180 and knock_cursor_cb is not None:
                knock_cursor_cb(self.facing * (26.0 + dmg * 1.1), -20.0)
            return

        if self.is_tco:
            self.tco_active = True
            self.laser_active = (
                not self.laser_active if random.random() < 0.65 else self.laser_active
            )
            self.state = "jump"
            self.vx = self.facing * 9.5
            self.vy = -8.0
            self.current_platform = None
            self.support_y = self.ground_y
            dmg = 30.0
            if target is not None and abs(target.x - self.x) < 220:
                if self.can_kill_stickmen() and kill_target_cb is not None and random.random() < 0.45:
                    kill_target_cb(self.char_id, target.char_id)
                else:
                    target.receive_hit(self.x, damage=dmg, heavy=True, kill_cb=kill_target_cb, attacker_cid=self.char_id)
            elif cx is not None and abs(cx - self.x) < 220 and knock_cursor_cb is not None:
                knock_cursor_cb(self.facing * (26.0 + dmg * 1.1), -22.0)
            return

        if self.is_victim_or_h4k3r:
            if not self.h4k3r_form:
                self.set_h4k3r_form(True)

            load_gain = 22.0 if self.coffee_boost_timer > 0 else 34.0
            self.h4k3r_control_load = min(100.0, self.h4k3r_control_load + load_gain)
            self.beam_timer = 0.65
            dmg = 28.0

            if target is not None:
                dx = target.x - self.x
                dy = target.y - self.y
                self.beam_target_rel = (
                    max(-75.0, min(75.0, dx * 0.45)),
                    max(-55.0, min(35.0, dy * 0.45)),
                )
                self.selected_box_rel = (
                    max(-75.0, min(75.0, dx * 0.45)),
                    max(-55.0, min(35.0, dy * 0.45)),
                    44,
                    68,
                )
                if self.can_kill_stickmen() and kill_target_cb is not None and random.random() < 0.5:
                    kill_target_cb(self.char_id, target.char_id)
                else:
                    target.receive_hit(self.x, damage=dmg, heavy=True, kill_cb=kill_target_cb, attacker_cid=self.char_id)
            elif attacking_cursor and cx is not None and knock_cursor_cb is not None:
                self.beam_target_rel = (45.0 * self.facing, -12.0)
                self.selected_box_rel = (45.0 * self.facing, -12.0, 26, 26)
                knock_cursor_cb(-self.facing * (26.0 + dmg * 1.1), -24.0)

            if windows:
                w = random.choice(windows)
                w_w = w["right"] - w["left"]
                w_h = w["bottom"] - w["top"]
                smash_x = int((target.x if target is not None else (cx or self.x)) - w_w // 2)
                smash_y = int((target.y if target is not None else (cy or self.y)) - w_h // 2)
                user32.SetWindowPos(
                    w["hwnd"],
                    None,
                    smash_x,
                    smash_y,
                    w_w,
                    w_h,
                    SWP_NOZORDER | SWP_NOACTIVATE,
                )
                if self.selected_box_rel is None:
                    self.beam_target_rel = (48.0 * self.facing, -16.0)
                    self.selected_box_rel = (48.0 * self.facing, -16.0, 56, 40)
                if target is not None and abs(target.x - (smash_x + w_w // 2)) < w_w // 2 + 40:
                    target.receive_hit(smash_x + w_w // 2, damage=dmg, heavy=True, kill_cb=kill_target_cb, attacker_cid=self.char_id)

            if self.h4k3r_control_load >= 100.0:
                self.state = "sleeping"
                self.sleep_timer = 3.5
                self.beam_timer = 0.0
                self.selected_box_rel = None
                self.vx = 0.0
                self.vy = 0.0
            return

        if self.is_tdl:
            if not self.vira_form:
                self.set_vira_form(True)
            while len(self.virabots) < 5:
                self.virabots.append(
                    [
                        random.uniform(-45, 45),
                        random.uniform(-35, 20),
                        random.uniform(0, 6.28),
                    ]
                )
            dmg = 35.0 if self.vira_form else 26.0
            if target is not None and abs(target.x - self.x) < 240:
                if self.can_kill_stickmen() and kill_target_cb is not None and random.random() < 0.5:
                    kill_target_cb(self.char_id, target.char_id)
                else:
                    target.receive_hit(self.x, damage=dmg, heavy=True, kill_cb=kill_target_cb, attacker_cid=self.char_id)
            elif cx is not None and abs(cx - self.x) < 240 and knock_cursor_cb is not None:
                knock_cursor_cb(self.facing * (26.0 + dmg * 1.1), -22.0)
            return

        self.state = "slide"
        self.slide_timer = 0.35
        self.vx = self.facing * 10.5
        if target is not None and abs(target.x - self.x) < 75:
            target.receive_hit(self.x, damage=26.0, heavy=True, kill_cb=kill_target_cb, attacker_cid=self.char_id)

    def receive_hit(
        self,
        attacker_x,
        damage=10.0,
        heavy=False,
        kill_cb=None,
        attacker_cid=None,
        on_awaken_cb=None,
    ):
        if self.state == "dragged":
            return
        away_dir = 1 if self.x >= attacker_x else -1
        self.facing = away_dir
        self.slide_timer = 0.0
        self.elytra_gliding = False
        if self.is_hazard:
            self.hazard_burst_timer = 1.2

        dmg = max(1.0, float(damage))
        self.hp = max(0.0, self.hp - dmg)
        is_big_damage = heavy or dmg >= BIG_DAMAGE_THRESHOLD

        # The series does not establish a numeric HP trigger. Use a severe
        # hit while critically weakened as a gameplay approximation of TSC's
        # extreme distress before awakening.
        if (
            self.is_tsc
            and is_big_damage
            and 0.0 < self.hp <= TSC_AWAKEN_HP_THRESHOLD
            and not self.is_awakened
        ):
            self.trigger_awaken()
            if on_awaken_cb is not None:
                on_awaken_cb()

        if self.hp <= 0.0:
            if kill_cb is not None and attacker_cid and attacker_cid != self.char_id:
                kill_cb(attacker_cid, self.char_id)
            else:
                self.hp = self.max_hp

        kb_scale = min(2.4, 0.45 + dmg / 22.0)
        kb_vx = away_dir * min(22.0, 5.0 + dmg * 0.42)

        if self.is_tsc and (self.state == "retreat_draw" or self.draw_channel_timer > 0):
            self.draw_channel_timer = 0.0
            self.pending_shape = None
            self.pencil_active_timer = 0.0
            self.special_cooldown = 2.5

        if self.is_victim_or_h4k3r and not self.h4k3r_form and is_big_damage and random.random() < 0.55:
            self.set_h4k3r_form(True)

        if is_big_damage:
            self.big_hit_timer = 0.45
            self.big_hit_max_time = 0.45
            self.big_hit_power = kb_scale
            self.state = "hit_fall"
            self.vx = kb_vx
            self.vy = -min(16.0, 7.5 + dmg * 0.18)
            self.state_timer = min(1.2, 0.65 + dmg * 0.01)
        else:
            # Even light hits should interrupt the current action and produce
            # a visible flinch/fall response instead of silently nudging the stick.
            self.state = "hit_fall"
            self.vx = away_dir * min(8.0, 3.5 + dmg * 0.18)
            self.vy = -min(5.0, 2.2 + dmg * 0.08)
            self.fall_tilt = max(self.fall_tilt, 0.18)
            self.state_timer = 0.0
            self.phase += 1.0

    def update(
        self,
        dt,
        screen_w,
        windows,
        cx,
        cy,
        cvx,
        cvy,
        lmb_down,
        prev_lmb,
        rmb_down,
        prev_rmb,
        buddy_target=None,
        enemy_target=None,
        defender_target=None,
        attitude="neutral",
        knock_cursor_cb=None,
        kill_target_cb=None,
        on_tsc_awaken_cb=None,
        revivable_stickmen=None,
        revive_stickman_cb=None,
        painter_platforms=None,
    ):
        painter_platforms = painter_platforms or []
        # FSDC drawings are solid obstacles as well as landing platforms.
        collision_windows = list(windows) + list(painter_platforms)
        left_clicked = lmb_down and not prev_lmb
        right_clicked = rmb_down and not prev_rmb
        cursor_speed = math.hypot(cvx, cvy)
        dist = math.hypot(cx - self.x, cy - (self.y - 45))
        in_hitbox = self.hit_test(cx, cy)

        # Learn from the previous exchange before choosing the next tactic.
        if enemy_target is not None:
            if self._brain_last_enemy_hp is not None:
                dealt = self._brain_last_enemy_hp - enemy_target.hp
                received = self._brain_last_self_hp - self.hp
                self.brain.learn((dealt - received * 1.25) / max(1.0, self.max_hp))
            self._brain_last_enemy_hp = enemy_target.hp
        else:
            self._brain_last_enemy_hp = None
        self._brain_last_self_hp = self.hp

        # Sample a tiny 3x3 patch around the character a few times per second.
        # GetPixel reads the real desktop, so the policy can react to visible surroundings.
        self._brain_screen_timer -= dt
        if self._brain_screen_timer <= 0.0:
            samples = []
            for oy in (-68, -40, -12):
                for ox in (-22, 0, 22):
                    pixel = int(gdi32.GetPixel(self.hdc_screen, int(self.x + ox), int(self.y + oy)))
                    if pixel == -1 or pixel == 0xFFFFFFFF:
                        samples.append(0.0)
                    else:
                        red = pixel & 255
                        green = (pixel >> 8) & 255
                        blue = (pixel >> 16) & 255
                        samples.append((0.299 * red + 0.587 * green + 0.114 * blue) / 127.5 - 1.0)
            self._brain_screen_features = samples
            self._brain_screen_timer = 0.75

        enemy_dx = (enemy_target.x - self.x) if enemy_target else 0.0
        enemy_dy = (enemy_target.y - self.y) if enemy_target else 0.0
        brain_features = self._brain_screen_features + [
            max(-1.0, min(1.0, self.x / max(1.0, screen_w) * 2.0 - 1.0)),
            max(-1.0, min(1.0, self.y / 1200.0 * 2.0 - 1.0)),
            max(-1.0, min(1.0, self.vx / 12.0)),
            max(-1.0, min(1.0, self.vy / 16.0)),
            max(-1.0, min(1.0, (cx - self.x) / max(1.0, screen_w) * 2.0)),
            max(-1.0, min(1.0, (cy - self.y) / 600.0)),
            max(-1.0, min(1.0, enemy_dx / 260.0)),
            max(-1.0, min(1.0, enemy_dy / 160.0)),
            max(-1.0, min(1.0, (self.hp / max(1.0, self.max_hp)) * 2.0 - 1.0)),
            max(-1.0, min(1.0, self.attack_cooldown / 1.5)),
            max(-1.0, min(1.0, self.special_cooldown / 4.0)),
        ]
        brain_outputs = self.brain.decide(brain_features)
        self.brain_action_values = dict(zip(self.brain.actions, brain_outputs))
        brain_left = self.brain_action_values.get("left", -1.0)
        brain_right = self.brain_action_values.get("right", -1.0)
        brain_jump = self.brain_action_values.get("jump", -1.0)
        brain_slide = self.brain_action_values.get("slide", -1.0)
        brain_special = self.brain_action_values.get("skill1", -1.0)
        brain_aggression = brain_right - brain_left
        brain_mobility = max(brain_jump, brain_slide)

        # Save learned weights regularly; cleanup() also performs a final save.
        self._brain_save_timer += dt
        if self._brain_save_timer >= 10.0:
            self.brain.save()
            self._brain_save_timer = 0.0

        if self.big_hit_timer > 0:
            self.big_hit_timer = max(0.0, self.big_hit_timer - dt)
        if self.attack_cooldown > 0:
            self.attack_cooldown = max(0.0, self.attack_cooldown - dt)
        if self.special_cooldown > 0:
            self.special_cooldown = max(0.0, self.special_cooldown - dt)
        if self.staff_skill_timer > 0:
            self.staff_skill_timer = max(0.0, self.staff_skill_timer - dt)
        if self.skill_effect_timer > 0:
            self.skill_effect_timer = max(0.0, self.skill_effect_timer - dt)
            self.skill_effect_phase += dt * 14.0
        if self.skill_shield_timer > 0:
            self.skill_shield_timer = max(0.0, self.skill_shield_timer - dt)
        if self.revive_cooldown > 0:
            self.revive_cooldown = max(0.0, self.revive_cooldown - dt)
        if self.awaken_pulse_timer > 0:
            self.awaken_pulse_timer = max(0.0, self.awaken_pulse_timer - dt)
        if self.is_tsc and self.tsc_laser_timer > 0:
            self.tsc_laser_timer = max(0.0, self.tsc_laser_timer - dt)
            self.laser_active = self.tsc_laser_timer > 0
        if self.is_tsc and self.is_awakened and self.hp < self.max_hp:
            self.hp = min(self.max_hp, self.hp + 28.0 * dt)
        if self.pencil_active_timer > 0:
            self.pencil_active_timer = max(0.0, self.pencil_active_timer - dt)
        if self.draw_anim > 0:
            self.draw_anim = max(0.0, self.draw_anim - dt * 3.5)
        if self.drawn_timer > 0:
            self.drawn_timer = max(0.0, self.drawn_timer - dt)
            self.drawn_offset_x += dt * 42.0
            if self.drawn_timer <= 0:
                self.drawn_shape = None

        if self.is_hazard and self.hazard_burst_timer > 0:
            self.hazard_burst_timer = max(0.0, self.hazard_burst_timer - dt)

        if self.coffee_boost_timer > 0:
            self.coffee_boost_timer = max(0.0, self.coffee_boost_timer - dt)
        if self.beam_timer > 0:
            self.beam_timer = max(0.0, self.beam_timer - dt)
            if self.beam_timer <= 0:
                self.selected_box_rel = None

        for vb in self.virabots:
            vb[2] += dt * (11.0 if self.vira_form else 6.5)

        if self.is_victim_or_h4k3r and self.state != "sleeping":
            drain_rate = 16.0 if self.coffee_boost_timer > 0 else 7.5
            self.h4k3r_control_load = max(0.0, self.h4k3r_control_load - dt * drain_rate)

        if (
            self.is_tsc
            and self.is_awakened
            and self.revive_cooldown <= 0
            and revivable_stickmen
            and revive_stickman_cb is not None
        ):
            victim_to_revive = revivable_stickmen[0]
            self.revive_cooldown = 2.5
            if self.is_awakened:
                self.awaken_pulse_timer = 1.4
            else:
                self.pencil_active_timer = 1.6
                self.draw_anim = 1.0
                self.drawn_shape = "block"
                self.drawn_timer = 1.1
                self.drawn_offset_x = 0.0
            revive_stickman_cb(victim_to_revive)

        if self.state == "dragged" and not lmb_down:
            self.state = "jump"
            self.elytra_gliding = self.is_purple
            self.vx = max(-18.0, min(18.0, cvx * 0.65))
            self.vy = max(-20.0, min(12.0, cvy * 0.65))
            self.current_platform = None
            self.support_y = self.ground_y

        elif left_clicked and in_hitbox:
            away_dir = -1 if cx >= self.x else 1
            if cursor_speed > FAST_HIT_SPEED:
                dmg = min(45.0, cursor_speed * 1.45)
                self.receive_hit(
                    cx,
                    damage=dmg,
                    heavy=dmg >= BIG_DAMAGE_THRESHOLD,
                    on_awaken_cb=on_tsc_awaken_cb if self.is_tsc else None,
                )
                self.vx = away_dir * min(20.0, 5.0 + dmg * 0.35)
            else:
                self.state = "dragged"
                self.elytra_gliding = False
                self.fall_tilt = 0.0
                self.drag_offset_x = self.x - cx
                self.drag_offset_y = self.y - cy
                self.current_platform = None
                self.support_y = self.ground_y

        if right_clicked and in_hitbox and self.state != "dragged":
            away_dir = -1 if cx >= self.x else 1
            self.facing = away_dir
            self.state = "jump"
            self.elytra_gliding = self.is_purple
            self.vx = away_dir * (7.5 if self.is_purple else 6.0)
            self.vy = -5.5 if self.is_purple else (-8.0 if self.can_fly() else -12.5)
            self.fall_tilt = 0.0

        if self.state == "dragged":
            self.x = max(110.0, min(float(screen_w - 110), cx + self.drag_offset_x))
            self.y = max(80.0, min(self.ground_y, cy + self.drag_offset_y))
            self.vx = cvx
            self.vy = cvy
            self.lean = max(-0.6, min(0.6, -cvx * 0.03))
            self.phase += dt * 14
            return

        if self.state == "sleeping":
            self.elytra_gliding = False
            self.tco_active = False
            self.laser_active = False
            self.fall_tilt = 1.25
            self.vx = 0.0
            if self.y < self.support_y:
                self.vy += 1.0
                self.y = min(self.support_y, self.y + self.vy)
            else:
                self.vy = 0.0
            self.sleep_timer -= dt
            self.h4k3r_control_load = max(0.0, self.h4k3r_control_load - dt * 28.0)
            self.phase += dt * 2.5
            if self.sleep_timer <= 0 and self.h4k3r_control_load <= 5.0:
                self.h4k3r_control_load = 0.0
                self.fall_tilt = 0.0
                self.state = "stand_up"
                self.state_timer = 0.35
            return

        if self.punch_anim > 0:
            self.punch_anim = max(0.0, self.punch_anim - dt * 5.0)
        if self.kick_anim > 0:
            self.kick_anim = max(0.0, self.kick_anim - dt * 4.2)

        if self.current_platform is not None and self.y >= self.support_y - 1:
            still_on = any(
                abs(w["top"] - self.support_y) < 4
                and (w["left"] - 12) <= self.x <= (w["right"] + 12)
                for w in list(windows) + list(painter_platforms)
            )
            if not still_on:
                self.current_platform = None
                self.support_y = self.ground_y
                if self.is_purple:
                    self.state = "jump"
                    self.elytra_gliding = True
                    self.vy = max(-1.5, self.vy)

        airborne = (self.y < self.support_y) or (self.vy < 0)
        speed_mult = 2.0 if (self.is_tsc and self.is_awakened) else 1.0
        if self.is_tdl and self.vira_form:
            speed_mult *= 1.2
        if self.is_victim_or_h4k3r and self.coffee_boost_timer > 0:
            speed_mult *= 1.3

        if self.is_tco and not airborne and self.state == "idle":
            self.tco_active = False
            self.laser_active = False

        if (
            not self.is_awakened
            and self.draw_channel_timer > 0
            and self.state not in ("hit_fall", "fallen", "stand_up")
        ):
            self.draw_channel_timer -= dt
            self.vx = 0.0
            self.phase += dt * 10
            if self.draw_channel_timer <= 0:
                self._deploy_tsc_drawing(
                    target=enemy_target,
                    cx=cx,
                    knock_cursor_cb=knock_cursor_cb,
                    kill_target_cb=kill_target_cb,
                )
            return

        if not self.is_awakened and self.state == "retreat_draw":
            threat_x = enemy_target.x if enemy_target is not None else cx
            if threat_x is not None:
                away = -1 if threat_x >= self.x else 1
                self.facing = away
                step_vx = away * 6.0 * speed_mult
                if self.x <= 115 and away == -1:
                    self.facing = 1
                elif self.x >= screen_w - 115 and away == 1:
                    self.facing = -1
                elif not self._hits_window_side(self.x + step_vx, self.y, collision_windows):
                    self.vx = step_vx
                    self.x += self.vx
            self.state_timer -= dt
            self.phase += dt * 15
            if self.state_timer <= 0:
                self.vx = 0.0
                self.draw_channel_timer = 0.55
                self.draw_anim = 1.0
                self.state = "combat_stance"
            return

        if self.state == "hit_fall":
            self.elytra_gliding = False
            prev_y = self.y
            self.vy += 1.15
            cand_x = self.x + self.vx
            cand_y = self.y + self.vy
            if self._hits_window_side(cand_x, cand_y, collision_windows):
                self.vx = -self.vx * 0.5
                self.facing *= -1
                cand_x = self.x + self.vx
            self.x = cand_x
            self.y = cand_y
            self.fall_tilt = min(1.45, self.fall_tilt + dt * 6.5)
            self.phase += dt * 16

            if self.vy >= 0:
                land_y, land_plat = self._find_landing_surface(self.x, prev_y, self.y, collision_windows)
                if self.y >= land_y:
                    self.y = land_y
                    self.support_y = land_y
                    self.current_platform = land_plat
                    self.vy = 0.0
                    self.vx *= 0.3
                    if abs(self.vx) < 0.8:
                        self.vx = 0.0
                        self.state = "fallen"
                        self.state_timer = 0.65

        elif self.state == "fallen":
            self.elytra_gliding = False
            self.tco_active = False
            self.laser_active = False
            self.fall_tilt = 1.45
            self.vx *= 0.85
            self.x += self.vx
            self.state_timer -= dt
            if self.state_timer <= 0:
                self.state = "stand_up"
                self.state_timer = 0.35

        elif self.state == "stand_up":
            self.elytra_gliding = False
            self.fall_tilt = max(0.0, self.fall_tilt - dt * 4.5)
            self.state_timer -= dt
            if self.state_timer <= 0:
                self.fall_tilt = 0.0
                self.state = "walk_away"
                self.state_timer = 1.8

        elif airborne:
            prev_y = self.y
            if self.is_purple:
                self.elytra_gliding = True
                if abs(self.vx) < 3.5:
                    self.vx = self.facing * 5.5
                if self.vy > 0:
                    self.vy = min(1.35, self.vy * 0.88 + 0.12)
                else:
                    self.vy += 0.32
            elif self.can_fly():
                self.elytra_gliding = False
                self.vy += 0.25
                self.vy = max(-6.0, min(3.2, self.vy))
                if enemy_target is not None:
                    dy_t = (enemy_target.y - 36) - self.y
                    self.vy += max(-0.8, min(0.8, dy_t * 0.03))
            else:
                self.elytra_gliding = False
                self.vy += 1.1

            cand_x = self.x + self.vx
            cand_y = max(95.0, self.y + self.vy)

            if self._hits_window_side(cand_x, cand_y, windows):
                self.facing *= -1
                self.vx = -abs(self.vx) if self.facing == -1 else abs(self.vx)
                cand_x = self.x + self.vx

            self.x = cand_x
            self.y = cand_y
            self.phase += dt * 12

            if self.vy >= 0 and not (self.can_fly() and not self.is_purple):
                land_y, land_plat = self._find_landing_surface(self.x, prev_y, self.y, collision_windows)
                if self.y >= land_y:
                    self.y = land_y
                    self.support_y = land_y
                    self.current_platform = land_plat
                    self.vy = 0.0
                    self.vx *= 0.45
                    self.elytra_gliding = False
                    if self.is_tco and enemy_target is None and attitude != "attractive":
                        self.tco_active = False
                        self.laser_active = False
                    self.state = "idle"
                    self.state_timer = 0.25
            elif self.can_fly() and not self.is_purple and self.y >= self.ground_y:
                self.y = self.ground_y
                self.support_y = self.ground_y
                self.vy = 0.0
                if enemy_target is None and attitude != "attractive":
                    if self.is_tco:
                        self.tco_active = False
                        self.laser_active = False
                    self.state = "walk"
                    self.vx *= 0.45

        elif self.state == "slide":
            self.elytra_gliding = False
            self.slide_timer -= dt
            step_vx = self.facing * 8.8 * speed_mult
            if self._hits_window_side(self.x + step_vx, self.y, collision_windows):
                self.slide_timer = 0.0
                self.facing *= -1
            else:
                self.vx = step_vx
                self.x += self.vx

            if (
                enemy_target is not None
                and enemy_target.state
                not in ("hit_fall", "fallen", "stand_up", "dragged", "sleeping")
                and abs(enemy_target.x - self.x) < 42
                and abs(enemy_target.y - self.y) < 42
            ):
                if self.can_kill_stickmen() and kill_target_cb is not None and random.random() < 0.35:
                    kill_target_cb(self.char_id, enemy_target.char_id)
                else:
                    enemy_target.receive_hit(
                        self.x,
                        damage=28.0,
                        heavy=True,
                        kill_cb=kill_target_cb,
                        attacker_cid=self.char_id,
                        on_awaken_cb=on_tsc_awaken_cb if enemy_target.is_tsc else None,
                    )
                self.slide_timer = 0.0
            elif (
                attitude == "attractive"
                and abs(cx - self.x) < 42
                and abs(cy - (self.y - 40)) < 50
                and knock_cursor_cb is not None
            ):
                knock_cursor_cb(self.facing * 45.0, -16.0)
                self.slide_timer = 0.0

            if self.slide_timer <= 0:
                self.state = "combat_stance" if enemy_target else "walk"
                self.vx = 0.0

        else:
            self.elytra_gliding = False
            reach_bonus = 28 if (self.is_tsc and self.is_awakened) else (26 if (self.is_tsc and self.drawn_timer > 0) else 0)
            if self._at_platform_edge(windows):
                self._launch_flight_or_jump(vx_scale=0.85, vy_jump=-12.5)
            elif enemy_target is not None and enemy_target.state not in (
                "hit_fall",
                "fallen",
                "stand_up",
                "dragged",
                "sleeping",
            ):
                dx = enemy_target.x - self.x
                dy = enemy_target.y - self.y
                self.facing = 1 if dx >= 0 else -1
                if brain_right - brain_left > 0.38:
                    self.facing = 1
                elif brain_left - brain_right > 0.38:
                    self.facing = -1

                if self.has_special and self.special_cooldown <= 0 and abs(dx) < 260 and brain_special > 0.12:
                    self._trigger_special_ability(
                        target=enemy_target,
                        cx=cx,
                        cy=cy,
                        windows=windows,
                        attacking_cursor=False,
                        knock_cursor_cb=knock_cursor_cb,
                        kill_target_cb=kill_target_cb,
                    )
                elif abs(dx) > (42 + reach_bonus):
                    if self.attack_cooldown <= 0 and (
                        brain_slide > 0.42
                        or (70 < abs(dx) < 135 and random.random() < (0.025 + max(0.0, brain_mobility) * 0.10))
                    ):
                        self.state = "slide"
                        self.slide_timer = 0.34
                        self.attack_cooldown = 0.9
                    else:
                        self.state = "walk"
                        step_vx = self.facing * 5.0 * speed_mult
                        if self._hits_window_side(self.x + step_vx, self.y, collision_windows):
                            self.facing *= -1
                        else:
                            self.vx = step_vx
                            self.x += self.vx
                        if (brain_jump > 0.42 or ((dy < -45 or self.can_fly()) and abs(dx) < 160 and random.random() < (0.025 + max(0.0, brain_mobility) * 0.12))):
                            self._launch_flight_or_jump(vx_scale=1.05, vy_jump=-12.8)
                        self.phase += dt * 14
                else:
                    self.state = "combat_stance"
                    self.vx = 0.0
                    self.phase += dt * 11
                    if self.attack_cooldown <= 0 and abs(dy) < 65:
                        heavy_hit = (
                            (self.is_tsc and self.is_awakened)
                            or self.is_tdl
                            or (self.is_king_orange and self.staff_skill_timer > 0)
                        )
                        if self.can_kill_stickmen() and kill_target_cb is not None and random.random() < 0.35:
                            if random.random() < 0.5:
                                self.kick_anim = 1.0
                                self.attack_cooldown = 0.65
                            else:
                                self.punch_anim = 1.0
                                self.attack_cooldown = 0.45
                            kill_target_cb(self.char_id, enemy_target.char_id)
                        elif random.random() < max(0.18, min(0.72, 0.42 + brain_aggression * 0.20)):
                            self.kick_anim = 1.0
                            self.attack_cooldown = 0.65
                            dmg = random.uniform(28.0, 40.0) if heavy_hit else random.uniform(14.0, 28.0)
                            enemy_target.receive_hit(
                                self.x,
                                damage=dmg,
                                heavy=dmg >= BIG_DAMAGE_THRESHOLD,
                                kill_cb=kill_target_cb,
                                attacker_cid=self.char_id,
                                on_awaken_cb=on_tsc_awaken_cb if enemy_target.is_tsc else None,
                            )
                        else:
                            self.punch_anim = 1.0
                            self.attack_cooldown = 0.42
                            dmg = random.uniform(26.0, 36.0) if heavy_hit else random.uniform(8.0, 22.0)
                            enemy_target.receive_hit(
                                self.x,
                                damage=dmg,
                                heavy=dmg >= BIG_DAMAGE_THRESHOLD,
                                kill_cb=kill_target_cb,
                                attacker_cid=self.char_id,
                                on_awaken_cb=on_tsc_awaken_cb if enemy_target.is_tsc else None,
                            )
            elif attitude == "attractive" and dist < 240:
                dx = cx - self.x
                dy = cy - (self.y - 45)
                self.facing = 1 if dx >= 0 else -1
                if self.has_special and self.special_cooldown <= 0 and brain_special > 0.12:
                    self._trigger_special_ability(
                        target=None,
                        cx=cx,
                        cy=cy,
                        windows=windows,
                        attacking_cursor=True,
                        knock_cursor_cb=knock_cursor_cb,
                        kill_target_cb=kill_target_cb,
                    )
                elif abs(dx) > (44 + reach_bonus):
                    if 75 < abs(dx) < 135 and self.attack_cooldown <= 0 and random.random() < 0.04:
                        self.state = "slide"
                        self.slide_timer = 0.32
                        self.attack_cooldown = 0.85
                    else:
                        self.state = "walk"
                        step_vx = self.facing * 4.8 * speed_mult
                        if self._hits_window_side(self.x + step_vx, self.y, collision_windows):
                            self.facing *= -1
                        else:
                            self.vx = step_vx
                            self.x += self.vx
                        if (dy < -45 or self.can_fly()) and abs(dx) < 140 and random.random() < 0.05:
                            self._launch_flight_or_jump(vx_scale=1.0, vy_jump=-12.5)
                        self.phase += dt * 13
                else:
                    self.state = "combat_stance"
                    self.vx = 0.0
                    self.phase += dt * 11
                    if self.attack_cooldown <= 0:
                        dmg = random.uniform(26.0, 36.0) if (self.is_tsc and self.is_awakened) else random.uniform(10.0, 22.0)
                        kb_mag = 22.0 + dmg * 0.9
                        if random.random() < 0.45:
                            self.kick_anim = 1.0
                            self.attack_cooldown = 0.58
                            if knock_cursor_cb is not None:
                                knock_cursor_cb(self.facing * kb_mag, -14.0 - dmg * 0.25)
                        else:
                            self.punch_anim = 1.0
                            self.attack_cooldown = 0.38
                            if knock_cursor_cb is not None:
                                knock_cursor_cb(self.facing * (kb_mag * 0.75), -8.0 - dmg * 0.15)
            elif attitude == "defend":
                if defender_target is not None and defender_target.state not in (
                    "hit_fall",
                    "fallen",
                    "stand_up",
                    "dragged",
                    "sleeping",
                ):
                    dx = defender_target.x - self.x
                    dy = defender_target.y - self.y
                    self.facing = 1 if dx >= 0 else -1
                    if self.has_special and self.special_cooldown <= 0 and abs(dx) < 220 and brain_special > 0.12:
                        self._trigger_special_ability(
                            target=defender_target,
                            cx=cx,
                            cy=cy,
                            windows=windows,
                            attacking_cursor=False,
                            knock_cursor_cb=knock_cursor_cb,
                            kill_target_cb=kill_target_cb,
                        )
                    elif abs(dx) > (42 + reach_bonus):
                        self.state = "walk"
                        step_vx = self.facing * 5.2 * speed_mult
                        if self._hits_window_side(self.x + step_vx, self.y, collision_windows):
                            self.facing *= -1
                        else:
                            self.vx = step_vx
                            self.x += self.vx
                        if (dy < -45 or self.can_fly()) and abs(dx) < 150 and random.random() < 0.05:
                            self._launch_flight_or_jump(vx_scale=1.0, vy_jump=-12.8)
                        self.phase += dt * 14
                    else:
                        self.state = "combat_stance"
                        self.vx = 0.0
                        self.phase += dt * 11
                        if self.attack_cooldown <= 0 and abs(dy) < 65:
                            if self.can_kill_stickmen() and kill_target_cb is not None and random.random() < 0.35:
                                self.kick_anim = 1.0
                                self.attack_cooldown = 0.62
                                kill_target_cb(self.char_id, defender_target.char_id)
                            elif random.random() < 0.45:
                                self.kick_anim = 1.0
                                self.attack_cooldown = 0.62
                                dmg = random.uniform(25.0, 34.0)
                                defender_target.receive_hit(
                                    self.x,
                                    damage=dmg,
                                    heavy=True,
                                    kill_cb=kill_target_cb,
                                    attacker_cid=self.char_id,
                                    on_awaken_cb=on_tsc_awaken_cb if defender_target.is_tsc else None,
                                )
                            else:
                                self.punch_anim = 1.0
                                self.attack_cooldown = 0.40
                                dmg = random.uniform(24.0, 32.0) if (self.is_tsc and self.is_awakened) else random.uniform(10.0, 20.0)
                                defender_target.receive_hit(
                                    self.x,
                                    damage=dmg,
                                    heavy=dmg >= BIG_DAMAGE_THRESHOLD,
                                    kill_cb=kill_target_cb,
                                    attacker_cid=self.char_id,
                                    on_awaken_cb=on_tsc_awaken_cb if defender_target.is_tsc else None,
                                )
                else:
                    dx = cx - self.x
                    if abs(dx) > 65:
                        self.facing = 1 if dx >= 0 else -1
                        self.state = "walk"
                        step_vx = self.facing * 4.2 * speed_mult
                        if self._hits_window_side(self.x + step_vx, self.y, collision_windows):
                            self.facing *= -1
                        else:
                            self.vx = step_vx
                            self.x += self.vx
                        self.phase += dt * 12
                    else:
                        self.state = "combat_stance"
                        self.vx = 0.0
                        self.phase += dt * 7
            elif buddy_target is not None:
                dx = buddy_target.x - self.x
                if abs(dx) > 48:
                    self.facing = 1 if dx >= 0 else -1
                    self.state = "walk"
                    step_vx = self.facing * 3.8 * speed_mult
                    if self._hits_window_side(self.x + step_vx, self.y, collision_windows):
                        self.facing *= -1
                    else:
                        self.vx = step_vx
                        self.x += self.vx
                    self.phase += dt * 12
                else:
                    self.facing = 1 if dx >= 0 else -1
                    if self.is_tco:
                        self.tco_active = False
                        self.laser_active = False
                    self.state = "idle"
                    self.vx = 0.0
                    self.phase += dt * 3
            else:
                if self.state in ("combat_stance", "jump"):
                    self.state = "walk"
                self.state_timer -= dt
                if self.state_timer <= 0:
                    self.state = random.choices(["walk", "idle"], weights=[0.78, 0.22])[0]
                    self.state_timer = random.uniform(1.2, 3.5)
                    if self.state == "idle" and self.is_tco:
                        self.tco_active = False
                        self.laser_active = False
                    if self.state == "walk":
                        self.facing = random.choice([-1, 1])
                        if self.can_fly() and random.random() < (0.35 if self.is_purple else 0.25):
                            self._launch_flight_or_jump(vx_scale=1.1 if self.is_purple else 0.9, vy_jump=-11.5)

                speed = (4.3 if self.state == "walk_away" else 3.4) * speed_mult
                if self.custom_data:
                    speed *= max(0.25, min(3.0, self.custom_move_speed / 3.0))
                if self.state in ("walk", "walk_away"):
                    step_vx = self.facing * speed
                    if self._hits_window_side(self.x + step_vx, self.y, collision_windows):
                        self.facing *= -1
                        self.vx = self.facing * speed
                    else:
                        self.vx = step_vx
                        self.x += self.vx
                    self.phase += dt * (13 if self.state == "walk_away" else 11)
                    if self.state == "walk_away" and self.state_timer <= 0:
                        self.state = "walk"
                        self.state_timer = random.uniform(1.5, 3.0)
                else:
                    self.vx = 0.0
                    self.phase += dt * 3

        if self.x < 110:
            self.x = 110
            self.facing = 1
            self.vx = abs(self.vx)
        elif self.x > screen_w - 110:
            self.x = screen_w - 110
            self.facing = -1
            self.vx = -abs(self.vx)

        target_lean = (
            (self.vx * 0.06)
            if self.state in ("walk", "walk_away", "jump", "retreat_draw")
            else 0.0
        )
        self.lean += (target_lean - self.lean) * 0.25

    def render(self):
        ctypes.memset(self.bits.value, 0, WIN_W * WIN_H * 4)

        if self.custom_data:
            sprite = self.custom_data["sprite_right" if self.facing >= 0 else "sprite_left"]
            ctypes.memmove(self.bits.value, sprite, len(sprite))
            self.draw_big_hit_effect(WIN_H - 14)
            win_pos = POINT(int(self.x - WIN_W // 2), int(self.y - WIN_H + 10))
            win_size = SIZE(WIN_W, WIN_H)
            src_pos = POINT(0, 0)
            blend = BLENDFUNCTION(AC_SRC_OVER, 0, 255, AC_SRC_ALPHA)
            user32.UpdateLayeredWindow(
                self.hwnd, self.hdc_screen, ctypes.byref(win_pos),
                ctypes.byref(win_size), self.hdc_mem, ctypes.byref(src_pos),
                0, ctypes.byref(blend), ULW_ALPHA,
            )
            return

        f = self.facing
        foot_y = WIN_H - 14

        if self.is_hazard:
            self.draw_hazard_multi_png_figure(foot_y, f)
            self.draw_big_hit_effect(foot_y)
            r, g, b = self.rgb
            finalize_alpha_buffer(self.bits.value, WIN_W, WIN_H, r, g, b)
            win_pos = POINT(int(self.x - WIN_W // 2), int(self.y - WIN_H + 10))
            win_size = SIZE(WIN_W, WIN_H)
            src_pos = POINT(0, 0)
            blend = BLENDFUNCTION(AC_SRC_OVER, 0, 255, AC_SRC_ALPHA)
            user32.UpdateLayeredWindow(
                self.hwnd,
                self.hdc_screen,
                ctypes.byref(win_pos),
                ctypes.byref(win_size),
                self.hdc_mem,
                ctypes.byref(src_pos),
                0,
                ctypes.byref(blend),
                ULW_ALPHA,
            )
            return

        if self.char_id == "agent":
            pen_w = 4
        elif self.is_ballista:
            pen_w = 4
        elif self.char_id == "primal":
            pen_w = 7
        else:
            pen_w = 6

        pen = gdi32.CreatePen(0, pen_w, self.draw_color)
        brush = gdi32.CreateSolidBrush(self.draw_color)
        old_pen = gdi32.SelectObject(self.hdc_mem, pen)
        old_brush = gdi32.SelectObject(self.hdc_mem, brush)

        if self.char_id == "king_orange":
            tall_bonus = 5
        elif self.char_id in ("hollow_black", "hollow_red", "agent", "primal"):
            tall_bonus = 3
        elif self.is_ballista:
            tall_bonus = -4
        else:
            tall_bonus = 0

        if self.char_id == "mitsi":
            self.draw_mitsi_character(foot_y, f)
            self.draw_big_hit_effect(foot_y)
            gdi32.SelectObject(self.hdc_mem, old_pen)
            gdi32.SelectObject(self.hdc_mem, old_brush)
            gdi32.DeleteObject(pen)
            gdi32.DeleteObject(brush)
            r, g, b = self.rgb
            finalize_alpha_buffer(self.bits.value, WIN_W, WIN_H, r, g, b)
            win_pos = POINT(int(self.x - WIN_W // 2), int(self.y - WIN_H + 10))
            win_size = SIZE(WIN_W, WIN_H)
            src_pos = POINT(0, 0)
            blend = BLENDFUNCTION(AC_SRC_OVER, 0, 255, AC_SRC_ALPHA)
            user32.UpdateLayeredWindow(
                self.hwnd,
                self.hdc_screen,
                ctypes.byref(win_pos),
                ctypes.byref(win_size),
                self.hdc_mem,
                ctypes.byref(src_pos),
                0,
                ctypes.byref(blend),
                ULW_ALPHA,
            )
            return

        if self.state == "slide":
            hip_x = WIN_W // 2 - 3 * f
            hip_y = foot_y - 14
            shoulder_x = hip_x - (18 + tall_bonus) * f
            shoulder_y = hip_y - 15
            head_x = shoulder_x - 9 * f
            head_y = shoulder_y - 11
            head_r = 9 if self.is_ballista else 10

            self.draw_head(head_x, head_y, head_r)
            if self.is_ballista:
                draw_pixel_segment(self.hdc_mem, shoulder_x, shoulder_y, hip_x, hip_y, step=4)
            else:
                gdi32.MoveToEx(self.hdc_mem, shoulder_x, shoulder_y, None)
                gdi32.LineTo(self.hdc_mem, hip_x, hip_y)

            e1x, e1y = shoulder_x + 11 * f, shoulder_y + 7
            h1x, h1y = shoulder_x + 20 * f, shoulder_y + 5
            e2x, e2y = shoulder_x - 10 * f, shoulder_y + 4
            h2x, h2y = shoulder_x - 17 * f, shoulder_y - 2
            f1x, f1y = hip_x + 30 * f, foot_y
            f2x, f2y = hip_x + 10 * f, foot_y
            limbs = [
                (shoulder_x, shoulder_y, e1x, e1y, h1x, h1y),
                (shoulder_x, shoulder_y, e2x, e2y, h2x, h2y),
                (hip_x, hip_y, hip_x + 16 * f, foot_y - 4, f1x, f1y),
                (hip_x, hip_y, hip_x + 4 * f, foot_y - 5, f2x, f2y),
            ]
        elif self.state in ("hit_fall", "fallen", "stand_up", "sleeping"):
            t = self.fall_tilt
            hip_x = WIN_W // 2
            hip_y = foot_y - int(max(6, 35 * math.cos(t)))
            spine_len = 26 + tall_bonus
            shoulder_x = hip_x + int(math.sin(t) * spine_len * f)
            shoulder_y = hip_y - int(math.cos(t) * spine_len)
            head_x = shoulder_x + int(math.sin(t) * 14 * f)
            head_y = shoulder_y - int(max(8, math.cos(t) * 14))
            head_r = 9 if self.is_ballista else 10

            self.draw_head(head_x, head_y, head_r)
            if self.is_ballista:
                draw_pixel_segment(self.hdc_mem, shoulder_x, shoulder_y, hip_x, hip_y, step=4)
            else:
                gdi32.MoveToEx(self.hdc_mem, shoulder_x, shoulder_y, None)
                gdi32.LineTo(self.hdc_mem, hip_x, hip_y)

            flail = int(math.sin(self.phase) * 7) if self.state == "hit_fall" else 0
            e1x, e1y = shoulder_x + 11 * f, shoulder_y - 5 + flail
            h1x, h1y = shoulder_x + 18 * f, shoulder_y - 10
            e2x, e2y = shoulder_x - 9 * f, shoulder_y - 4 - flail
            h2x, h2y = shoulder_x - 16 * f, shoulder_y - 7
            f1x, f1y = hip_x + 18 * f, foot_y
            f2x, f2y = hip_x - 16 * f, foot_y
            limbs = [
                (shoulder_x, shoulder_y, e1x, e1y, h1x, h1y),
                (shoulder_x, shoulder_y, e2x, e2y, h2x, h2y),
                (hip_x, hip_y, hip_x + 10 * f, foot_y - 7, f1x, f1y),
                (hip_x, hip_y, hip_x - 9 * f, foot_y - 5, f2x, f2y),
            ]
        else:
            lean_px = int(self.lean * 24)
            hip_x = WIN_W // 2
            hip_y = foot_y - 36
            shoulder_x = hip_x + lean_px
            shoulder_y = hip_y - (26 + tall_bonus)
            head_x = shoulder_x + int(lean_px * 0.35)
            head_y = shoulder_y - 14
            head_r = 9 if self.is_ballista else 10

            self.draw_head(head_x, head_y, head_r)
            if self.is_ballista:
                draw_pixel_segment(self.hdc_mem, shoulder_x, shoulder_y, hip_x, hip_y, step=4)
            else:
                gdi32.MoveToEx(self.hdc_mem, shoulder_x, shoulder_y, None)
                gdi32.LineTo(self.hdc_mem, hip_x, hip_y)

            if self.state == "combat_stance":
                bob = int(math.sin(self.phase) * 2)
                punch_ext = int(self.punch_anim * 18)
                kick_ext = int(self.kick_anim * 22)
                e1x, e1y = shoulder_x + (10 + punch_ext // 2) * f, shoulder_y + 4 + bob
                h1x, h1y = e1x + (8 + punch_ext) * f, e1y - 6
                e2x, e2y = shoulder_x - 8 * f, shoulder_y + 4 + bob
                h2x, h2y = e2x + 5 * f, e2y - 8
                if kick_ext > 2:
                    k1x, k1y = hip_x + 12 * f, hip_y - 5
                    f1x, f1y = hip_x + (16 + kick_ext) * f, hip_y - 12
                else:
                    k1x, k1y = hip_x + 10 * f, hip_y + 17
                    f1x, f1y = hip_x + 14 * f, foot_y
                k2x, k2y = hip_x - 10 * f, hip_y + 17
                f2x, f2y = hip_x - 13 * f, foot_y
            elif self.state in ("jump", "dragged"):
                flail = int(math.sin(self.phase) * 8)
                e1x, e1y = shoulder_x + 12 * f, shoulder_y - 7 + flail
                h1x, h1y = e1x + 8 * f, e1y - 8
                e2x, e2y = shoulder_x - 12 * f, shoulder_y - 5 - flail
                h2x, h2y = e2x - 8 * f, e2y - 7
                k1x, k1y = hip_x + 12 * f, hip_y + 11
                f1x, f1y = k1x - 3 * f, k1y + 14
                k2x, k2y = hip_x - 7 * f, hip_y + 16
                f2x, f2y = k2x - 6 * f, k2y + 14
            elif self.state in ("walk", "walk_away", "retreat_draw"):
                s = math.sin(self.phase)
                c = math.cos(self.phase)
                e1x, e1y = shoulder_x + int(s * 10), shoulder_y + 12
                h1x, h1y = e1x + int((s * 8) + 4 * f), e1y + 10
                e2x, e2y = shoulder_x - int(s * 10), shoulder_y + 12
                h2x, h2y = e2x - int((s * 8) - 4 * f), e2y + 10
                k1x, k1y = hip_x + int(s * 12), hip_y + 18 - max(0, int(c * 4))
                f1x, f1y = k1x + int(s * 6), foot_y - max(0, int(c * 6))
                k2x, k2y = hip_x - int(s * 12), hip_y + 18 - max(0, int(-c * 4))
                f2x, f2y = k2x - int(s * 6), foot_y - max(0, int(-c * 6))
            else:
                b = int(math.sin(self.phase) * 2)
                e1x, e1y = shoulder_x + 6 * f, shoulder_y + 13 + b
                h1x, h1y = e1x + 2 * f, e1y + 12
                e2x, e2y = shoulder_x - 6 * f, shoulder_y + 13 + b
                h2x, h2y = e2x - 2 * f, e2y + 12
                k1x, k1y = hip_x + 5 * f, hip_y + 18
                f1x, f1y = hip_x + 6 * f, foot_y
                k2x, k2y = hip_x - 5 * f, hip_y + 18
                f2x, f2y = hip_x - 6 * f, foot_y

            limbs = [
                (shoulder_x, shoulder_y, e1x, e1y, h1x, h1y),
                (shoulder_x, shoulder_y, e2x, e2y, h2x, h2y),
                (hip_x, hip_y, k1x, k1y, f1x, f1y),
                (hip_x, hip_y, k2x, k2y, f2x, f2y),
            ]

        for sx, sy, mx, my, ex, ey in limbs:
            if self.is_ballista:
                draw_pixel_segment(self.hdc_mem, sx, sy, mx, my, step=4)
                draw_pixel_segment(self.hdc_mem, mx, my, ex, ey, step=4)
                gdi32.Rectangle(self.hdc_mem, ex - 2, ey - 2, ex + 3, ey + 3)
            elif self.char_id == "primal":
                draw_primal_rough_segment(
                    self.hdc_mem, sx, sy, mx, my, self.phase
                )
                draw_primal_rough_segment(
                    self.hdc_mem, mx, my, ex, ey, self.phase + 0.8
                )
            else:
                gdi32.MoveToEx(self.hdc_mem, sx, sy, None)
                gdi32.LineTo(self.hdc_mem, mx, my)
                gdi32.LineTo(self.hdc_mem, ex, ey)

        if self.char_id == "primal":
            draw_primal_rough_segment(
                self.hdc_mem, shoulder_x, shoulder_y, hip_x, hip_y, self.phase + 1.4
            )
            # Uneven short strokes give the head and outline a hand-painted edge.
            grain_pen = gdi32.CreatePen(0, 1, 0x005B3A22)
            old_grain = gdi32.SelectObject(self.hdc_mem, grain_pen)
            for i in range(7):
                gx = head_x + int(math.sin(i * 2.4 + self.phase) * 7)
                gy = head_y + int(math.cos(i * 1.8 + self.phase) * 7)
                gdi32.MoveToEx(self.hdc_mem, gx, gy, None)
                gdi32.LineTo(self.hdc_mem, gx + 2, gy + 1)
            gdi32.SelectObject(self.hdc_mem, old_grain)
            gdi32.DeleteObject(grain_pen)

        self.draw_character_gear(
            head_x, head_y, head_r, shoulder_x, shoulder_y, hip_x, hip_y, h1x, h1y, foot_y, f
        )
        self.draw_tsc_awakened_and_art(h1x, h1y, foot_y, f)
        self.draw_tco_effects(head_x, head_y, h1x, h1y, h2x, h2y, f1x, f1y, f2x, f2y, f)
        self.draw_h4k3r_effects(head_x, head_y, foot_y, f)
        self.draw_tdl_effects(foot_y, h1x, h1y, h2x, h2y, f)
        self.draw_character_skill_effects(foot_y)
        self.draw_big_hit_effect(foot_y)

        gdi32.SelectObject(self.hdc_mem, old_pen)
        gdi32.SelectObject(self.hdc_mem, old_brush)
        gdi32.DeleteObject(pen)
        gdi32.DeleteObject(brush)

        r, g, b = self.rgb
        finalize_alpha_buffer(self.bits.value, WIN_W, WIN_H, r, g, b)

        win_pos = POINT(int(self.x - WIN_W // 2), int(self.y - WIN_H + 10))
        win_size = SIZE(WIN_W, WIN_H)
        src_pos = POINT(0, 0)
        blend = BLENDFUNCTION(AC_SRC_OVER, 0, 255, AC_SRC_ALPHA)

        user32.UpdateLayeredWindow(
            self.hwnd,
            self.hdc_screen,
            ctypes.byref(win_pos),
            ctypes.byref(win_size),
            self.hdc_mem,
            ctypes.byref(src_pos),
            0,
            ctypes.byref(blend),
            ULW_ALPHA,
        )

    def cleanup(self):
        self.brain.save()
        gdi32.SelectObject(self.hdc_mem, self.old_bmp)
        gdi32.DeleteObject(self.hbmp)
        gdi32.DeleteDC(self.hdc_mem)
        if self.hwnd:
            user32.DestroyWindow(int(self.hwnd))
            self.hwnd = None


class SharedState:
    def __init__(self):
        self.lock = threading.Lock()
        self.desired_active = {
            "orange_solid": True,
            "orange_hollow": True,
            "hollow_black": True,
            "hollow_gray": True,
            "hollow_red": True,
            "red": True,
        }
        self.char_attitudes = {cid: "neutral" for cid in CHARACTER_ROSTER}
        self.char_hp = {cid: DEFAULT_MAX_HP for cid in CHARACTER_ROSTER}
        for k in CHARACTER_ROSTER:
            self.desired_active.setdefault(k, False)

        self.h4k3r_enabled = False
        self.tdl_vira_enabled = False
        self.tsc_awakened = False
        self.lethal_kills_enabled = True
        self.tsc_can_revive_non_enemies = True
        self.give_h4k3r_coffee_req = False
        self.go_with_links = {}
        self.duel_pairs = set()
        self.killed_by_stickman = {}
        self.last_event_text = "Ready."
        self.quit_requested = False
        self.painter_shapes = []
        self.painter_origin = (0, 0)
        self.painter_bounds = (0, 0)
        self.custom_characters = {}



def open_ava_character_builder(parent, embedded=False, shared_state=None):
    """Build a character editor inside a notebook tab or a standalone window."""
    try:
        from PIL import Image, ImageDraw, ImageTk
    except ImportError:
        from tkinter import messagebox
        messagebox.showerror("Pillow required", "Install the drawing dependency with:\npy -m pip install Pillow", parent=parent)
        return

    from tkinter import colorchooser, filedialog, messagebox
    import json
    import re
    from pathlib import Path

    size = 256
    parts = ("head", "torso", "left_arm", "right_arm", "left_leg", "right_leg", "extra")
    default_script = '''"""AVA custom behavior hooks.

A compatible Python runtime can call on_update(character, world, dt)
and on_ability(character, world, target).
"""
def on_update(character, world, dt):
    character["energy"] = min(character.get("max_energy", 100),
                              character.get("energy", 100) + 0.5 * dt)

def on_ability(character, world, target):
    return {"type": "none"}
'''
    if embedded:
        win = parent
    else:
        win = tk.Toplevel(parent)
        win.title("AVA Character Builder")
        win.geometry("1050x710")
        win.minsize(900, 600)
    layers = {p: Image.new("RGBA", (size, size), (0, 0, 0, 0)) for p in parts}
    undo = {p: [] for p in parts}
    current = tk.StringVar(value="head")
    color = {"value": "#222222"}
    brush = tk.IntVar(value=8)
    erase = tk.BooleanVar(value=False)
    char_name = tk.StringVar(value="My AVA")
    char_id = tk.StringVar(value="my_ava")
    hp = tk.IntVar(value=100)
    speed = tk.DoubleVar(value=3.0)
    script = {"value": default_script}
    last = {"point": None}
    refs = {"canvas": None, "canvas_img": None, "preview": None, "preview_img": None}

    shell = ttk.Frame(win, padding=10); shell.pack(fill="both", expand=True)
    # Put the primary controls in a full-width row ABOVE the split editor.
    # This keeps them visible even when the embedded tab has a narrow layout.
    global_tools = ttk.LabelFrame(shell, text="TOOLS — select a drawing tool", padding=8)
    global_tools.pack(side="top", fill="x", pady=(0, 8))
    global_tool_row = ttk.Frame(global_tools); global_tool_row.pack(fill="x")
    left = ttk.Frame(shell); left.pack(side="left", fill="both", expand=True)
    right = ttk.Frame(shell, width=330); right.pack(side="right", fill="y", padx=(12, 0)); right.pack_propagate(False)
    # Keep file actions at the top so they remain visible in the fixed-size panel.
    ttk.Label(right, text="Character files", font=("Segoe UI", 13, "bold")).pack(anchor="w")
    ttk.Button(right, text="Export character folder", command=lambda: export_pack()).pack(fill="x", pady=(5, 3))
    ttk.Button(right, text="Import character folder", command=lambda: import_pack()).pack(fill="x", pady=(0, 8))
    ttk.Separator(right).pack(fill="x", pady=6)
    ttk.Label(left, text="Draw character parts", font=("Segoe UI", 15, "bold")).pack(anchor="w")
    bar = ttk.Frame(left); bar.pack(fill="x", pady=8)
    ttk.Label(bar, text="Layer").pack(side="left")
    selector = ttk.Combobox(bar, textvariable=current, values=parts, state="readonly", width=12)
    selector.pack(side="left", padx=4)

    def refresh_canvas():
        bg = Image.new("RGBA", (size, size), "#303846")
        bg.alpha_composite(layers[current.get()])
        refs["canvas_img"] = ImageTk.PhotoImage(bg)
        canvas.delete("all"); canvas.create_image(0, 0, anchor="nw", image=refs["canvas_img"])

    def refresh_preview():
        out = Image.new("RGBA", (260, 260), "#303846")
        layout = {"head": (91,10,78,78), "torso": (88,86,84,105),
                  "left_arm": (45,92,48,92), "right_arm": (167,92,48,92),
                  "left_leg": (91,174,34,72), "right_leg": (135,174,34,72),
                  "extra": (0,0,260,260)}
        for p in parts:
            if layers[p].getbbox():
                x,y,w,h = layout[p]
                out.alpha_composite(layers[p].resize((w,h), Image.Resampling.LANCZOS), (x,y))
        refs["preview_img"] = ImageTk.PhotoImage(out)
        refs["preview"].configure(image=refs["preview_img"])

    def choose_color():
        picked = colorchooser.askcolor(color["value"], parent=win)[1]
        if picked: color["value"] = picked

    def coords(event):
        return max(0,min(size-1,event.x)), max(0,min(size-1,event.y))

    def paint(event):
        p = current.get(); xy = coords(event); draw = ImageDraw.Draw(layers[p])
        width = max(1,int(brush.get())); x,y = xy; radius = width/2
        fill = (0,0,0,0) if erase.get() else (*bytes.fromhex(color["value"][1:]),255)
        if last["point"] is None:
            draw.ellipse((x-radius,y-radius,x+radius,y+radius), fill=fill)
        else:
            draw.line((*last["point"],x,y), fill=fill, width=width)
            draw.ellipse((x-radius,y-radius,x+radius,y+radius), fill=fill)
        last["point"] = xy; refresh_canvas(); refresh_preview()

    def start_stroke(event):
        p = current.get(); undo[p].append(layers[p].copy())
        if len(undo[p]) > 30: undo[p].pop(0)
        last["point"] = coords(event); paint(event)

    def undo_part():
        p=current.get()
        if undo[p]: layers[p]=undo[p].pop(); refresh_canvas(); refresh_preview()

    def clear_part():
        p=current.get(); undo[p].append(layers[p].copy())
        layers[p]=Image.new("RGBA",(size,size),(0,0,0,0)); refresh_canvas(); refresh_preview()

    # Large, full-width toolbar: these controls are intentionally outside
    # the drawing pane so they cannot be pushed below the visible canvas.
    ttk.Button(global_tool_row, text="BRUSH", command=lambda: erase.set(False)).pack(side="left", padx=4, ipadx=10, ipady=5)
    ttk.Button(global_tool_row, text="ERASER", command=lambda: erase.set(True)).pack(side="left", padx=4, ipadx=10, ipady=5)
    ttk.Button(global_tool_row, text="PICK COLOR", command=choose_color).pack(side="left", padx=4, ipadx=6, ipady=5)
    ttk.Label(global_tool_row, text="Brush size").pack(side="left", padx=(12, 3))
    ttk.Scale(global_tool_row, from_=1, to=32, variable=brush, orient="horizontal", length=130).pack(side="left")
    ttk.Button(global_tool_row, text="UNDO", command=undo_part).pack(side="left", padx=4, ipadx=6, ipady=5)
    ttk.Button(global_tool_row, text="CLEAR LAYER", command=clear_part).pack(side="left", padx=4, ipadx=6, ipady=5)
    def make_runtime_character():
        if shared_state is None:
            messagebox.showerror("Runtime unavailable", "The live AVA runtime is not connected to this builder.", parent=win)
            return None
        try:
            from PIL import Image, ImageOps
            assembled = Image.new("RGBA", (260, 260), (0, 0, 0, 0))
            layout = {"head": (91,10,78,78), "torso": (88,86,84,105),
                      "left_arm": (45,92,48,92), "right_arm": (167,92,48,92),
                      "left_leg": (91,174,34,72), "right_leg": (135,174,34,72),
                      "extra": (0,0,260,260)}
            for part_name in parts:
                part = layers[part_name]
                if part.getbbox():
                    x, y, w, h = layout[part_name]
                    assembled.alpha_composite(part.resize((w, h), Image.Resampling.LANCZOS), (x, y))
            if assembled.getbbox() is None:
                messagebox.showwarning("Empty character", "Draw at least one visible part before using this character.", parent=win)
                return None
            def to_bgra(image):
                rgba = image.resize((WIN_W, WIN_H), Image.Resampling.LANCZOS).tobytes()
                out = bytearray(len(rgba))
                for i in range(0, len(rgba), 4):
                    rr, gg, bb, aa = rgba[i:i+4]
                    out[i:i+4] = bytes(((bb * aa) // 255, (gg * aa) // 255, (rr * aa) // 255, aa))
                return bytes(out)
            cid = "custom_" + (re.sub(r"[^a-zA-Z0-9_-]+", "_", char_id.get()).strip("_-").lower() or "my_ava")
            hp_value = max(1, min(100000, int(hp.get())))
            speed_value = max(0.25, min(30.0, float(speed.get())))
            runtime_data = {
                "name": char_name.get().strip() or "Custom AVA", "id": cid,
                "hp": hp_value, "move_speed": speed_value,
                "sprite_right": to_bgra(assembled),
                "sprite_left": to_bgra(ImageOps.mirror(assembled)),
            }
            with shared_state.lock:
                shared_state.custom_characters[cid] = runtime_data
                shared_state.desired_active[cid] = True
                shared_state.char_attitudes[cid] = "neutral"
                shared_state.char_hp[cid] = hp_value
                shared_state.killed_by_stickman.pop(cid, None)
                shared_state.last_event_text = runtime_data["name"] + " summoned from Character Builder."
            refresh_preview()
            runtime_status.configure(text=runtime_data["name"] + " is active in the live runtime.")
            return cid
        except Exception as exc:
            messagebox.showerror("Could not use character", str(exc), parent=win)
            return None

    ttk.Button(global_tool_row, text="USE CHARACTER", command=make_runtime_character).pack(
        side="right", padx=4, ipadx=10, ipady=5
    )
    canvas=tk.Canvas(left,width=size,height=size,bg="#303846",highlightthickness=2,highlightbackground="#718096")
    canvas.pack(anchor="nw"); refs["canvas"]=canvas
    canvas.bind("<ButtonPress-1>",start_stroke); canvas.bind("<B1-Motion>",paint)
    canvas.bind("<ButtonRelease-1>",lambda _e:last.update(point=None))
    selector.bind("<<ComboboxSelected>>",lambda _e:refresh_canvas())
    ttk.Label(left,text="Each part exports as a transparent PNG layer.").pack(anchor="w",pady=8)

    ttk.Label(right,text="Character settings",font=("Segoe UI",15,"bold")).pack(anchor="w")
    for label,var in (("Name",char_name),("ID",char_id),("HP",hp),("Move speed",speed)):
        row=ttk.Frame(right); row.pack(fill="x",pady=3)
        ttk.Label(row,text=label,width=13).pack(side="left")
        ttk.Entry(row,textvariable=var).pack(side="left",fill="x",expand=True)
    ttk.Separator(right).pack(fill="x",pady=10)
    ttk.Label(right,text="Assembled preview",font=("Segoe UI",11,"bold")).pack(anchor="w")
    preview=ttk.Label(right); preview.pack(anchor="w",pady=5); refs["preview"]=preview
    ttk.Button(right,text="Refresh preview",command=refresh_preview).pack(anchor="w")
    ttk.Button(right, text="Use / Summon", command=make_runtime_character).pack(fill="x", pady=(6, 4))
    def disable_runtime_character():
        cid = "custom_" + (re.sub(r"[^a-zA-Z0-9_-]+", "_", char_id.get()).strip("_-").lower() or "my_ava")
        if shared_state is not None:
            with shared_state.lock:
                shared_state.desired_active[cid] = False
                shared_state.last_event_text = char_name.get().strip() + " disabled."
            runtime_status.configure(text="Custom stick disabled.")
    ttk.Button(right, text="Disable custom stick", command=disable_runtime_character).pack(fill="x", pady=(0, 4))
    runtime_status = ttk.Label(right, text="Use / Summon loads this design into the live desktop runtime.", wraplength=310)
    runtime_status.pack(fill="x", pady=(0, 6))
    ttk.Separator(right).pack(fill="x",pady=10)

    def edit_script():
        editor_win=tk.Toplevel(win); editor_win.title("Python behavior.py"); editor_win.geometry("720x520")
        editor=tk.Text(editor_win,font=("Consolas",10),wrap="none",undo=True)
        editor.pack(fill="both",expand=True); editor.insert("1.0",script["value"])
        def save():
            script["value"]=editor.get("1.0","end-1c"); editor_win.destroy()
        ttk.Button(editor_win,text="Save script",command=save).pack(anchor="e",padx=8,pady=8)

    def export_pack():
        parent_dir=filedialog.askdirectory(parent=win,title="Choose parent folder")
        if not parent_dir: return
        cid=re.sub(r"[^a-zA-Z0-9_-]+","_",char_id.get()).strip("_-").lower() or "my_ava"
        folder=Path(parent_dir)/cid
        try:
            (folder/"sprites"/"parts").mkdir(parents=True,exist_ok=True)
            (folder/"scripts").mkdir(exist_ok=True)
            part_data={}
            for p,img in layers.items():
                rel=f"sprites/parts/{p}.png"; img.save(folder/rel); part_data[p]={"file":rel}
            data={"format":"ava-python-character-v1","name":char_name.get(),"id":cid,
                  "stats":{"hp":int(hp.get()),"move_speed":float(speed.get())},
                  "parts":part_data,"behavior_script":"scripts/behavior.py"}
            (folder/"character.json").write_text(json.dumps(data,indent=2)+"\n",encoding="utf-8")
            (folder/"scripts"/"behavior.py").write_text(script["value"].rstrip()+"\n",encoding="utf-8")
            (folder/"README.txt").write_text(
                "AVA Python character pack\n\ncharacter.json: metadata and sprite paths\n"
                "sprites/parts/: transparent PNG layers\nscripts/behavior.py: Python hooks\n\n"
                "Expected hooks: on_update(character, world, dt), on_ability(character, world, target).\n"
                "A compatible AVA runtime must load the pack and call these hooks. Only run trusted scripts.\n",
                encoding="utf-8")
            messagebox.showinfo("Export complete",f"Created:\n{folder}",parent=win)
        except Exception as exc:
            messagebox.showerror("Export failed",str(exc),parent=win)

    def import_pack():
        selected=filedialog.askdirectory(parent=win,title="Select character folder")
        if not selected: return
        folder=Path(selected)
        try:
            data=json.loads((folder/"character.json").read_text(encoding="utf-8"))
            char_name.set(data.get("name","My AVA")); char_id.set(data.get("id","my_ava"))
            stats=data.get("stats",{}); hp.set(stats.get("hp",100)); speed.set(stats.get("move_speed",3.0))
            for p,info in data.get("parts",{}).items():
                if p in layers:
                    asset=folder/info["file"]
                    if asset.is_file(): layers[p]=Image.open(asset).convert("RGBA").resize((size,size))
            script_path=folder/data.get("behavior_script","scripts/behavior.py")
            if script_path.is_file(): script["value"]=script_path.read_text(encoding="utf-8")
            refresh_canvas(); refresh_preview()
        except Exception as exc:
            messagebox.showerror("Import failed",str(exc),parent=win)

    ttk.Label(right,text="Python behavior hooks",font=("Segoe UI",11,"bold")).pack(anchor="w")
    ttk.Button(right,text="Edit Python script",command=edit_script).pack(anchor="w",pady=4)
    ttk.Label(right,text="Scripts are exported, not executed here. Only run code you trust.",
              foreground="#a33",wraplength=310).pack(anchor="w",pady=10)
    refresh_canvas(); refresh_preview()


def start_control_panel(shared_state):
    root = tk.Tk()
    root.title("AvA Stickman Panel")
    # Leave the control panel at the normal Windows z-order (not always-on-top).
    root.geometry("1100x760")
    root.minsize(820, 560)
    root.resizable(True, True)
    try:
        root.state("zoomed")
    except tk.TclError:
        pass

    notebook = ttk.Notebook(root)
    notebook.pack(fill="both", expand=True, padx=8, pady=8)

    char_tab = ttk.Frame(notebook)
    notebook.add(char_tab, text="Characters")

    tk.Label(char_tab, text="Summon / Disable Stickmen & HP", font=("Segoe UI", 10, "bold")).pack(
        padx=10, pady=(8, 4)
    )

    grid_frame = tk.Frame(char_tab)
    grid_frame.pack(padx=10, pady=4)

    status_labels = {}
    hp_labels = {}

    def refresh_labels():
        with shared_state.lock:
            for cid, lbl in status_labels.items():
                active = shared_state.desired_active.get(cid, False)
                dead = cid in shared_state.killed_by_stickman and not active
                hp_val = shared_state.char_hp.get(cid, DEFAULT_MAX_HP)
                hp_lbl = hp_labels[cid]
                if active:
                    lbl.config(text="ACTIVE", fg="#1b8a2a")
                    hp_lbl.config(
                        text=f"{int(round(hp_val))}/{int(DEFAULT_MAX_HP)} HP",
                        fg="#c62828" if hp_val < TSC_AWAKEN_HP_THRESHOLD else "#1f2937",
                    )
                elif dead:
                    lbl.config(text="DEAD", fg="#c62828")
                    hp_lbl.config(text=f"0/{int(DEFAULT_MAX_HP)} HP", fg="#c62828")
                else:
                    lbl.config(text="OFF", fg="#888888")
                    hp_lbl.config(text=f"--/{int(DEFAULT_MAX_HP)} HP", fg="#888888")

    def summon_char(cid):
        with shared_state.lock:
            shared_state.desired_active[cid] = True
            shared_state.char_hp[cid] = DEFAULT_MAX_HP
            shared_state.killed_by_stickman.pop(cid, None)
        refresh_labels()

    def disable_char(cid):
        with shared_state.lock:
            shared_state.desired_active[cid] = False
            shared_state.char_hp[cid] = DEFAULT_MAX_HP
            shared_state.killed_by_stickman.pop(cid, None)
            if cid == "orange_hollow":
                shared_state.tsc_awakened = False
            if cid == "hollow_red":
                shared_state.tdl_vira_enabled = False
            shared_state.go_with_links.pop(cid, None)
            shared_state.go_with_links = {
                k: v for k, v in shared_state.go_with_links.items() if v != cid
            }
            shared_state.duel_pairs = {
                p for p in shared_state.duel_pairs if cid not in p
            }
        refresh_labels()

    def summon_all():
        with shared_state.lock:
            for cid in CHARACTER_ROSTER:
                shared_state.desired_active[cid] = True
                shared_state.char_hp[cid] = DEFAULT_MAX_HP
            shared_state.killed_by_stickman.clear()
        refresh_labels()

    def disable_all():
        with shared_state.lock:
            for cid in CHARACTER_ROSTER:
                shared_state.desired_active[cid] = False
                shared_state.char_hp[cid] = DEFAULT_MAX_HP
            shared_state.tsc_awakened = False
            shared_state.tdl_vira_enabled = False
            shared_state.killed_by_stickman.clear()
            shared_state.go_with_links.clear()
            shared_state.duel_pairs.clear()
        refresh_labels()

    for idx, (cid, (label_text, _rgb, _hollow, _spec)) in enumerate(CHARACTER_ROSTER.items()):
        tk.Label(grid_frame, text=label_text, width=25, anchor="w", font=("Segoe UI", 9)).grid(
            row=idx, column=0, padx=(0, 6), pady=1
        )
        hp_lbl = tk.Label(grid_frame, text="100/100 HP", width=11, anchor="e", font=("Segoe UI", 8, "bold"))
        hp_lbl.grid(row=idx, column=1, padx=(0, 4), pady=1)
        hp_labels[cid] = hp_lbl

        lbl = tk.Label(grid_frame, text="OFF", width=7, font=("Segoe UI", 8, "bold"))
        lbl.grid(row=idx, column=2, padx=2, pady=1)
        status_labels[cid] = lbl

        tk.Button(
            grid_frame,
            text="Summon",
            width=7,
            command=lambda c=cid: summon_char(c),
        ).grid(row=idx, column=3, padx=2, pady=1)

        tk.Button(
            grid_frame,
            text="Disable",
            width=7,
            command=lambda c=cid: disable_char(c),
        ).grid(row=idx, column=4, padx=2, pady=1)

    bulk_frame = tk.Frame(char_tab)
    bulk_frame.pack(padx=10, pady=(6, 10))
    tk.Button(bulk_frame, text="Summon All", width=12, command=summon_all).pack(side="left", padx=4)
    tk.Button(bulk_frame, text="Disable All", width=12, command=disable_all).pack(side="left", padx=4)

    painter_tab = ttk.Frame(notebook)
    notebook.add(painter_tab, text="Full-screen Painter")

    painter_toolbar = ttk.Frame(painter_tab, padding=6)
    painter_toolbar.pack(fill="x")
    painter_tool = tk.StringVar(value="brush")
    painter_color = {"value": "#e53935"}
    painter_start = {"point": None, "preview": None, "points": []}
    painter_brush_size = tk.IntVar(value=8)
    painter_canvas = tk.Canvas(
        painter_tab, bg="#202936", cursor="crosshair",
        highlightthickness=2, highlightbackground="#718096"
    )
    painter_canvas.pack(fill="both", expand=True, padx=6, pady=(0, 6))
    ttk.Label(painter_toolbar, text="Tool").pack(side="left")
    ttk.Combobox(
        painter_toolbar, textvariable=painter_tool,
        values=("brush", "eraser", "rectangle", "circle", "triangle", "line"),
        state="readonly", width=11
    ).pack(side="left", padx=5)
    ttk.Label(painter_toolbar, text="Size").pack(side="left", padx=(8, 2))
    ttk.Scale(
        painter_toolbar, from_=1, to=40, orient="horizontal",
        variable=painter_brush_size, length=115
    ).pack(side="left")
    painter_size_label = ttk.Label(painter_toolbar, text="8 px")
    painter_size_label.pack(side="left", padx=3)
    painter_brush_size.trace_add(
        "write", lambda *_: painter_size_label.configure(
            text=f"{painter_brush_size.get()} px"
        )
    )

    def choose_painter_color():
        from tkinter import colorchooser
        picked = colorchooser.askcolor(painter_color["value"], parent=root)[1]
        if picked:
            painter_color["value"] = picked
            painter_color_btn.configure(text=picked, foreground=picked)

    painter_color_btn = ttk.Button(
        painter_toolbar, text=painter_color["value"], command=choose_painter_color
    )
    painter_color_btn.pack(side="left", padx=5)
    painter_hint = ttk.Label(
        painter_toolbar, text="Drag inside the canvas to create a solid falling shape."
    )
    painter_hint.pack(side="left", padx=8)

    def painter_redraw():
        painter_canvas.delete("all")
        with shared_state.lock:
            shapes = [dict(item) for item in shared_state.painter_shapes]
            shared_state.painter_origin = (
                painter_canvas.winfo_rootx(), painter_canvas.winfo_rooty()
            )
            shared_state.painter_bounds = (
                painter_canvas.winfo_width(), painter_canvas.winfo_height()
            )
        for shape in shapes:
            x, y, w, h = shape["x"], shape["y"], shape["w"], shape["h"]
            if shape["kind"] == "circle":
                painter_canvas.create_oval(
                    x, y, x+w, y+h, fill=shape["color"],
                    outline="#ffffff", width=2
                )
            elif shape["kind"] == "triangle":
                painter_canvas.create_polygon(
                    x + w / 2, y, x + w, y + h, x, y + h,
                    fill=shape["color"], outline="#ffffff", width=2
                )
            elif shape["kind"] == "line":
                painter_canvas.create_line(
                    x, y, x+w, y+h, fill=shape["color"], width=8,
                    capstyle=tk.ROUND
                )
            elif shape["kind"] == "brush":
                pts = shape.get("points", [])
                if len(pts) == 1:
                    px, py = pts[0]
                    radius = max(1, shape.get("size", 8)) / 2
                    painter_canvas.create_oval(
                        x + px - radius, y + py - radius,
                        x + px + radius, y + py + radius,
                        fill=shape["color"], outline=shape["color"]
                    )
                elif len(pts) > 1:
                    coords = []
                    for px, py in pts:
                        coords.extend((x + px, y + py))
                    painter_canvas.create_line(
                        *coords, fill=shape["color"],
                        width=shape.get("size", 8), capstyle=tk.ROUND,
                        joinstyle=tk.ROUND, smooth=True, splinesteps=12
                    )
            else:
                painter_canvas.create_rectangle(
                    x, y, x+w, y+h, fill=shape["color"],
                    outline="#ffffff", width=2
                )
        if painter_start["preview"]:
            if painter_tool.get() == "brush":
                pts = painter_start.get("points", [])
                if len(pts) == 1:
                    px, py = pts[0]
                    radius = max(1, painter_brush_size.get()) / 2
                    painter_canvas.create_oval(
                        px-radius, py-radius, px+radius, py+radius,
                        fill=painter_color["value"], outline=painter_color["value"]
                    )
                elif len(pts) > 1:
                    coords = [v for point in pts for v in point]
                    painter_canvas.create_line(
                        *coords, fill=painter_color["value"],
                        width=painter_brush_size.get(), capstyle=tk.ROUND,
                        joinstyle=tk.ROUND, smooth=True
                    )
            else:
                x1, y1, x2, y2 = painter_start["preview"]
                painter_canvas.create_rectangle(
                    x1, y1, x2, y2, outline="#ffffff", dash=(4, 3), width=2
                )
        root.after(80, painter_redraw)

    def painter_erase_at(px, py):
        radius = max(4, painter_brush_size.get()) / 2
        with shared_state.lock:
            shared_state.painter_shapes[:] = [
                shape for shape in shared_state.painter_shapes
                if not (
                    shape["x"] - radius <= px <= shape["x"] + shape["w"] + radius
                    and shape["y"] - radius <= py <= shape["y"] + shape["h"] + radius
                )
            ]

    def painter_press(event):
        point = painter_clamp(event)
        if painter_tool.get() == "eraser":
            painter_erase_at(*point)
            return
        painter_start["point"] = point
        painter_start["points"] = [point] if painter_tool.get() == "brush" else []
        painter_start["preview"] = (point[0], point[1], point[0], point[1])

    def painter_clamp(event):
        return (
            max(0, min(max(1, painter_canvas.winfo_width() - 1), event.x)),
            max(0, min(max(1, painter_canvas.winfo_height() - 1), event.y)),
        )

    def painter_drag(event):
        x1, y1 = painter_clamp(event)
        if painter_tool.get() == "eraser":
            painter_erase_at(x1, y1)
            return
        if painter_start["point"] is None:
            return
        x0, y0 = painter_start["point"]
        if painter_tool.get() == "brush":
            points = painter_start["points"]
            if not points or (x1 - points[-1][0]) ** 2 + (y1 - points[-1][1]) ** 2 >= 4:
                points.append((x1, y1))
            painter_start["preview"] = (x0, y0, x1, y1)
        else:
            painter_start["preview"] = (x0, y0, x1, y1)

    def painter_release(event):
        if painter_tool.get() == "eraser" or painter_start["point"] is None:
            return
        x0, y0 = painter_start["point"]
        x1, y1 = painter_clamp(event)
        kind = painter_tool.get()
        points = list(painter_start.get("points", []))
        painter_start["point"] = None
        painter_start["preview"] = None
        painter_start["points"] = []
        if kind == "brush":
            if not points or points[-1] != (x1, y1):
                points.append((x1, y1))
            left = min(p[0] for p in points)
            top = min(p[1] for p in points)
            local_points = [(float(px-left), float(py-top)) for px, py in points]
            width = max(1.0, max(p[0] for p in points) - left)
            height = max(1.0, max(p[1] for p in points) - top)
            with shared_state.lock:
                shared_state.painter_shapes.append({
                    "kind": "brush", "x": float(left), "y": float(top),
                    "w": width, "h": height, "vy": 0.0,
                    "points": local_points, "size": int(painter_brush_size.get()),
                    "color": painter_color["value"], "hit_cooldown": 0.0,
                    "landed": False,
                })
            return
        if kind == "line":
            x, y = x0, y0
            w, h = x1 - x0, y1 - y0
            # Give diagonal lines a small but nonzero solid collision area.
            left, top = min(x0, x1), min(y0, y1)
            w, h = max(8, abs(w)), max(8, abs(h))
            x, y = left, top
        else:
            x, y = min(x0, x1), min(y0, y1)
            w, h = max(12, abs(x1-x0)), max(12, abs(y1-y0))
        with shared_state.lock:
            shared_state.painter_shapes.append({
                "kind": kind, "x": float(x), "y": float(y),
                "w": float(w), "h": float(h), "vy": 0.0,
                "color": painter_color["value"], "hit_cooldown": 0.0,
                "landed": False,
            })

    def undo_painter():
        with shared_state.lock:
            if shared_state.painter_shapes:
                shared_state.painter_shapes.pop()

    def clear_painter():
        with shared_state.lock:
            shared_state.painter_shapes.clear()

    ttk.Button(painter_toolbar, text="Undo", command=undo_painter).pack(side="right", padx=4)
    painter_canvas.bind("<ButtonPress-1>", painter_press)
    painter_canvas.bind("<B1-Motion>", painter_drag)
    painter_canvas.bind("<ButtonRelease-1>", painter_release)
    ttk.Button(painter_toolbar, text="Clear all", command=clear_painter).pack(side="right")
    painter_redraw()

    builder_tab = ttk.Frame(notebook)
    notebook.add(builder_tab, text="Character Builder")
    open_ava_character_builder(builder_tab, embedded=True, shared_state=shared_state)

    rel_tab = ttk.Frame(notebook)
    notebook.add(rel_tab, text="Attitude & Lore")

    labels = [meta[0] for meta in CHARACTER_ROSTER.values()]
    label_to_id = {meta[0]: cid for cid, meta in CHARACTER_ROSTER.items()}

    mode_frame = tk.LabelFrame(rel_tab, text="Per-Stickman Cursor Attitude", padx=10, pady=6)
    mode_frame.pack(fill="x", padx=10, pady=(6, 4))

    status_var = tk.StringVar(value="Ready.")

    att_row = tk.Frame(mode_frame)
    att_row.pack(fill="x")
    att_char = ttk.Combobox(att_row, values=labels, state="readonly", width=22)
    att_char.set(labels[1])
    att_char.pack(side="left", padx=(0, 6))

    att_mode_var = tk.StringVar(value=ATTITUDE_LABELS["neutral"])
    att_mode_box = ttk.Combobox(
        att_row,
        values=[ATTITUDE_LABELS[m] for m in ATTITUDE_MODES],
        state="readonly",
        width=20,
        textvariable=att_mode_var,
    )
    att_mode_box.pack(side="left")

    label_to_mode = {v: k for k, v in ATTITUDE_LABELS.items()}

    def sync_selected_attitude(_event=None):
        cid = label_to_id[att_char.get()]
        with shared_state.lock:
            cur = shared_state.char_attitudes.get(cid, "neutral")
        att_mode_var.set(ATTITUDE_LABELS[cur])

    def apply_char_attitude():
        cid = label_to_id[att_char.get()]
        mode_key = label_to_mode[att_mode_var.get()]
        with shared_state.lock:
            shared_state.char_attitudes[cid] = mode_key
            if mode_key != "neutral":
                shared_state.desired_active[cid] = True
                shared_state.killed_by_stickman.pop(cid, None)
            shared_state.last_event_text = f"{att_char.get()} -> {ATTITUDE_LABELS[mode_key]}"
            status_var.set(shared_state.last_event_text)
        refresh_labels()

    att_char.bind("<<ComboboxSelected>>", sync_selected_attitude)
    tk.Button(mode_frame, text="Apply Attitude", command=apply_char_attitude).pack(
        anchor="w", pady=(4, 0)
    )

    lore_frame = tk.LabelFrame(rel_tab, text="Lore Forms, Kills & Respawn", padx=10, pady=6)
    lore_frame.pack(fill="x", padx=10, pady=4)

    form_row = tk.Frame(lore_frame)
    form_row.pack(fill="x", pady=(0, 4))
    tk.Label(form_row, text="Hollow Gray Form:").pack(side="left", padx=(0, 6))
    gray_form_var = tk.StringVar(value="Victim")
    gray_form_box = ttk.Combobox(
        form_row,
        values=["Victim", "H4CK3R"],
        state="readonly",
        width=12,
        textvariable=gray_form_var,
    )
    gray_form_box.pack(side="left", padx=(0, 12))

    tk.Label(form_row, text="TDL Form:").pack(side="left", padx=(0, 6))
    tdl_form_var = tk.StringVar(value="TDL")
    tdl_form_box = ttk.Combobox(
        form_row,
        values=["TDL", "viraTDL"],
        state="readonly",
        width=10,
        textvariable=tdl_form_var,
    )
    tdl_form_box.pack(side="left")

    def on_gray_form_select(_event=None):
        is_h4k3r = gray_form_var.get() == "H4CK3R"
        with shared_state.lock:
            shared_state.h4k3r_enabled = is_h4k3r
            if is_h4k3r:
                shared_state.desired_active["hollow_gray"] = True
                shared_state.killed_by_stickman.pop("hollow_gray", None)
            shared_state.last_event_text = (
                "Hollow Gray form set to H4CK3R"
                if is_h4k3r
                else "Hollow Gray form set to Victim"
            )
            status_var.set(shared_state.last_event_text)
        refresh_labels()

    def on_tdl_form_select(_event=None):
        is_vira = tdl_form_var.get() == "viraTDL"
        with shared_state.lock:
            shared_state.tdl_vira_enabled = is_vira
            if is_vira:
                shared_state.desired_active["hollow_red"] = True
                shared_state.killed_by_stickman.pop("hollow_red", None)
            shared_state.last_event_text = (
                "Hollow Red form set to viraTDL"
                if is_vira
                else "Hollow Red form set to TDL"
            )
            status_var.set(shared_state.last_event_text)
        refresh_labels()

    gray_form_box.bind("<<ComboboxSelected>>", on_gray_form_select)
    tdl_form_box.bind("<<ComboboxSelected>>", on_tdl_form_select)

    btn_lore_row = tk.Frame(lore_frame)
    btn_lore_row.pack(fill="x", pady=(2, 4))

    def press_toggle_tsc():
        with shared_state.lock:
            shared_state.desired_active["orange_hollow"] = True
            shared_state.killed_by_stickman.pop("orange_hollow", None)
            shared_state.tsc_awakened = not shared_state.tsc_awakened
            shared_state.last_event_text = (
                "TSC Awakened: ON" if shared_state.tsc_awakened else "TSC Awakened: OFF"
            )
            status_var.set(shared_state.last_event_text)
        refresh_labels()

    def press_give_coffee():
        with shared_state.lock:
            shared_state.desired_active["hollow_gray"] = True
            shared_state.killed_by_stickman.pop("hollow_gray", None)
            shared_state.h4k3r_enabled = True
            shared_state.give_h4k3r_coffee_req = True
            shared_state.last_event_text = "Gave H4CK3R coffee! Load reset & boosted."
            status_var.set(shared_state.last_event_text)
        refresh_labels()

    tk.Button(btn_lore_row, text="Toggle TSC Awaken", command=press_toggle_tsc).pack(
        side="left", padx=(0, 6)
    )
    tk.Button(btn_lore_row, text="give H4CK3R coffee", command=press_give_coffee).pack(
        side="left"
    )

    lethal_var = tk.BooleanVar(value=True)

    def toggle_lethal():
        with shared_state.lock:
            shared_state.lethal_kills_enabled = lethal_var.get()
            shared_state.last_event_text = (
                "H4K3R/TDL/TCO/TSC(Awaken)/KingOrange staff kills: ON"
                if lethal_var.get()
                else "Lethal stickman kills: OFF"
            )
            status_var.set(shared_state.last_event_text)

    tk.Checkbutton(
        lore_frame,
        text="H4K3R, TDL, TCO, TSC (Awaken) & King Orange staff can kill stickmen",
        variable=lethal_var,
        command=toggle_lethal,
    ).pack(anchor="w")

    revive_var = tk.BooleanVar(value=True)

    def toggle_revive():
        with shared_state.lock:
            shared_state.tsc_can_revive_non_enemies = revive_var.get()
            shared_state.last_event_text = (
                "TSC can revive non-enemy stickmen: ON"
                if revive_var.get()
                else "TSC revive rule: OFF"
            )
            status_var.set(shared_state.last_event_text)

    tk.Checkbutton(
        lore_frame,
        text="TSC respawns non-enemy stickmen killed by another stickman",
        variable=revive_var,
        command=toggle_revive,
    ).pack(anchor="w")

    gowith_frame = tk.LabelFrame(rel_tab, text="Go With", padx=10, pady=6)
    gowith_frame.pack(fill="x", padx=10, pady=4)

    row1 = tk.Frame(gowith_frame)
    row1.pack(fill="x")
    tk.Label(row1, text="Make").pack(side="left")
    go_a = ttk.Combobox(row1, values=labels, state="readonly", width=16)
    go_a.set(labels[0])
    go_a.pack(side="left", padx=4)
    tk.Label(row1, text="go with").pack(side="left")
    go_b = ttk.Combobox(row1, values=labels, state="readonly", width=16)
    go_b.set(labels[1])
    go_b.pack(side="left", padx=4)

    def set_go_with():
        a_id = label_to_id[go_a.get()]
        b_id = label_to_id[go_b.get()]
        if a_id == b_id:
            status_var.set("Pick two different stickmen to go together.")
            return
        with shared_state.lock:
            shared_state.desired_active[a_id] = True
            shared_state.desired_active[b_id] = True
            shared_state.killed_by_stickman.pop(a_id, None)
            shared_state.killed_by_stickman.pop(b_id, None)
            shared_state.go_with_links[a_id] = b_id
            shared_state.duel_pairs = {
                p for p in shared_state.duel_pairs if not (a_id in p and b_id in p)
            }
            shared_state.last_event_text = f"{go_a.get()} will go with {go_b.get()}"
            status_var.set(shared_state.last_event_text)
        refresh_labels()

    def clear_go_with():
        a_id = label_to_id[go_a.get()]
        with shared_state.lock:
            shared_state.go_with_links.pop(a_id, None)
            shared_state.last_event_text = f"Cleared go-with for {go_a.get()}"
            status_var.set(shared_state.last_event_text)

    btn_row1 = tk.Frame(gowith_frame)
    btn_row1.pack(fill="x", pady=(4, 0))
    tk.Button(btn_row1, text="Go Together", command=set_go_with).pack(side="left", padx=(0, 6))
    tk.Button(btn_row1, text="Clear Link", command=clear_go_with).pack(side="left")

    fight_frame = tk.LabelFrame(rel_tab, text="Attack Each Other", padx=10, pady=6)
    fight_frame.pack(fill="x", padx=10, pady=4)

    row2 = tk.Frame(fight_frame)
    row2.pack(fill="x")
    tk.Label(row2, text="Make").pack(side="left")
    atk_a = ttk.Combobox(row2, values=labels, state="readonly", width=16)
    atk_a.set(labels[1])
    atk_a.pack(side="left", padx=4)
    tk.Label(row2, text="and").pack(side="left")
    atk_b = ttk.Combobox(row2, values=labels, state="readonly", width=16)
    atk_b.set(labels[4])
    atk_b.pack(side="left", padx=4)

    def start_fight():
        a_id = label_to_id[atk_a.get()]
        b_id = label_to_id[atk_b.get()]
        if a_id == b_id:
            status_var.set("Pick two different stickmen to attack each other.")
            return
        pair = tuple(sorted((a_id, b_id)))
        with shared_state.lock:
            shared_state.desired_active[a_id] = True
            shared_state.desired_active[b_id] = True
            shared_state.killed_by_stickman.pop(a_id, None)
            shared_state.killed_by_stickman.pop(b_id, None)
            shared_state.go_with_links.pop(a_id, None)
            shared_state.go_with_links.pop(b_id, None)
            shared_state.duel_pairs.add(pair)
            shared_state.last_event_text = f"Fighting: {atk_a.get()} vs {atk_b.get()}"
            status_var.set(shared_state.last_event_text)
        refresh_labels()

    def stop_fights():
        with shared_state.lock:
            shared_state.duel_pairs.clear()
            shared_state.last_event_text = "Stopped all stickman fights."
            status_var.set(shared_state.last_event_text)

    btn_row2 = tk.Frame(fight_frame)
    btn_row2.pack(fill="x", pady=(4, 0))
    tk.Button(btn_row2, text="Attack Each Other", command=start_fight).pack(side="left", padx=(0, 6))
    tk.Button(btn_row2, text="Stop Fights", command=stop_fights).pack(side="left")

    tk.Label(rel_tab, textvariable=status_var, font=("Segoe UI", 9, "italic"), wraplength=420).pack(
        padx=10, pady=(4, 8)
    )

    def poll_panel_sync():
        if not root.winfo_exists():
            return
        refresh_labels()
        with shared_state.lock:
            h_en = shared_state.h4k3r_enabled
            v_en = shared_state.tdl_vira_enabled
            l_en = shared_state.lethal_kills_enabled
            r_en = shared_state.tsc_can_revive_non_enemies
            ev_txt = shared_state.last_event_text
        want_gray = "H4CK3R" if h_en else "Victim"
        if gray_form_var.get() != want_gray:
            gray_form_var.set(want_gray)
        want_tdl = "viraTDL" if v_en else "TDL"
        if tdl_form_var.get() != want_tdl:
            tdl_form_var.set(want_tdl)
        if lethal_var.get() != l_en:
            lethal_var.set(l_en)
        if revive_var.get() != r_en:
            revive_var.set(r_en)
        if status_var.get() != ev_txt:
            status_var.set(ev_txt)
        root.after(200, poll_panel_sync)

    refresh_labels()
    sync_selected_attitude()
    root.after(200, poll_panel_sync)

    def on_close():
        with shared_state.lock:
            shared_state.quit_requested = True
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)
    root.mainloop()


def create_pet_window(ex_style, class_name, hinst, start_x, floor_y):
    return user32.CreateWindowExW(
        ex_style,
        class_name,
        "Pet",
        WS_POPUP | WS_VISIBLE,
        int(start_x - WIN_W // 2),
        int(floor_y - WIN_H + 10),
        WIN_W,
        WIN_H,
        None,
        None,
        hinst,
        None,
    )


def _is_tsc_enemy(victim_cid, duel_pairs, char_attitudes):
    if victim_cid == "hollow_red":
        return True
    if ("hollow_red", victim_cid) in duel_pairs or (victim_cid, "hollow_red") in duel_pairs:
        return True
    for a_id, b_id in duel_pairs:
        if "orange_hollow" in (a_id, b_id) and victim_cid in (a_id, b_id):
            return True
    if char_attitudes.get(victim_cid) == "attractive":
        return True
    return False


def main():
    try:
        shcore.SetProcessDpiAwareness(2)
    except Exception:
        pass

    screen_w = user32.GetSystemMetrics(0)
    screen_h = user32.GetSystemMetrics(1)
    work_area = RECT()
    user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(work_area), 0)
    floor_y = work_area.bottom - 4 if work_area.bottom > 0 else screen_h - 44

    hinst = kernel32.GetModuleHandleW(None)
    wnd_proc_cb = WNDPROC(def_wnd_proc)
    class_name = "AvAWindowPet"

    wc = WNDCLASSEX()
    wc.cbSize = ctypes.sizeof(WNDCLASSEX)
    wc.lpfnWndProc = wnd_proc_cb
    wc.hInstance = hinst
    wc.lpszClassName = class_name
    user32.RegisterClassExW(ctypes.byref(wc))

    hdc_screen = user32.GetDC(0)
    ex_style = (
        WS_EX_LAYERED
        | WS_EX_TRANSPARENT
        | WS_EX_TOPMOST
        | WS_EX_TOOLWINDOW
        | WS_EX_NOACTIVATE
    )

    shared = SharedState()
    panel_thread = threading.Thread(target=start_control_panel, args=(shared,), daemon=True)
    panel_thread.start()

    active_pets = {}
    render_frame = False
    cursor = POINT()
    user32.GetCursorPos(ctypes.byref(cursor))
    prev_cx, prev_cy = cursor.x, cursor.y
    cursor_knock_vx = 0.0
    cursor_knock_vy = 0.0
    prev_lmb = False
    prev_rmb = False
    msg = MSG()
    last_time = time.perf_counter()
    win_cache_timer = 0.0
    windows = []

    def knock_cursor(kvx, kvy):
        nonlocal cursor_knock_vx, cursor_knock_vy
        cursor_knock_vx += kvx
        cursor_knock_vy += kvy

    def notify_tsc_awakened():
        with shared.lock:
            shared.tsc_awakened = True
            shared.last_event_text = "TSC awakened after a critical hit!"

    def kill_stickman_by_stickman(killer_cid, victim_cid):
        if killer_cid == victim_cid:
            return
        with shared.lock:
            if not shared.lethal_kills_enabled:
                return
            shared.desired_active[victim_cid] = False
            shared.char_hp[victim_cid] = 0.0
            if victim_cid == "orange_hollow":
                shared.tsc_awakened = False
            shared.killed_by_stickman[victim_cid] = killer_cid
            shared.go_with_links.pop(victim_cid, None)
            shared.go_with_links = {
                k: v for k, v in shared.go_with_links.items() if v != victim_cid
            }
            shared.duel_pairs = {
                p for p in shared.duel_pairs if victim_cid not in p
            }
            k_name = CHARACTER_ROSTER.get(killer_cid, (killer_cid,))[0]
            v_name = CHARACTER_ROSTER.get(victim_cid, (victim_cid,))[0]
            shared.last_event_text = f"{k_name} killed {v_name}!"

    def tsc_revive_stickman(victim_cid):
        with shared.lock:
            if not shared.tsc_can_revive_non_enemies:
                return
            if victim_cid not in shared.killed_by_stickman:
                return
            if _is_tsc_enemy(victim_cid, shared.duel_pairs, shared.char_attitudes):
                return
            shared.killed_by_stickman.pop(victim_cid, None)
            shared.desired_active[victim_cid] = True
            shared.char_hp[victim_cid] = DEFAULT_MAX_HP
            v_name = CHARACTER_ROSTER.get(victim_cid, (victim_cid,))[0]
            shared.last_event_text = f"TSC respawned {v_name}!"

    try:
        while True:
            while user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
                user32.TranslateMessage(ctypes.byref(msg))
                user32.DispatchMessageW(ctypes.byref(msg))

            with shared.lock:
                if shared.quit_requested:
                    break
                desired = dict(shared.desired_active)
                char_attitudes = dict(shared.char_attitudes)
                go_with_links = dict(shared.go_with_links)
                duel_pairs = set(shared.duel_pairs)
                killed_map = dict(shared.killed_by_stickman)
                tsc_revive_on = shared.tsc_can_revive_non_enemies
                h4k3r_enabled = shared.h4k3r_enabled
                tdl_vira_enabled = shared.tdl_vira_enabled
                tsc_awakened = shared.tsc_awakened
                coffee_req = shared.give_h4k3r_coffee_req
                shared.give_h4k3r_coffee_req = False

            revivable_for_tsc = []
            if tsc_revive_on and "orange_hollow" in active_pets:
                for v_cid, _k_cid in killed_map.items():
                    if not _is_tsc_enemy(v_cid, duel_pairs, char_attitudes):
                        revivable_for_tsc.append(v_cid)

            for cid, want_on in desired.items():
                if want_on and cid not in active_pets:
                    with shared.lock:
                        custom_data = shared.custom_characters.get(cid)
                    if custom_data is not None:
                        _lbl = custom_data.get("name", cid)
                        rgb, hollow, has_spec = (230, 230, 230), False, False
                        custom_hp = custom_data.get("hp", DEFAULT_MAX_HP)
                    else:
                        _lbl, rgb, hollow, has_spec = CHARACTER_ROSTER[cid]
                        custom_hp = DEFAULT_MAX_HP
                    start_x = random.uniform(screen_w * 0.2, screen_w * 0.8)
                    hwnd = create_pet_window(ex_style, class_name, hinst, start_x, floor_y)
                    pet = StickmanPet(
                        cid,
                        hwnd,
                        hdc_screen,
                        start_x,
                        floor_y,
                        rgb,
                        hollow_head=hollow,
                        has_special=has_spec,
                        max_hp=custom_hp,
                        custom_data=custom_data,
                    )
                    if cid == "hollow_gray" and h4k3r_enabled:
                        pet.set_h4k3r_form(True)
                    if cid == "hollow_red" and tdl_vira_enabled:
                        pet.set_vira_form(True)
                    if cid == "orange_hollow" and tsc_awakened:
                        pet.trigger_awaken()
                    active_pets[cid] = pet
                    with shared.lock:
                        shared.char_hp[cid] = pet.hp
                elif not want_on and cid in active_pets:
                    pet = active_pets.pop(cid)
                    pet.cleanup()

            if "orange_hollow" in active_pets:
                tsc_pet = active_pets["orange_hollow"]
                if tsc_awakened and not tsc_pet.is_awakened:
                    tsc_pet.trigger_awaken()
                elif not tsc_awakened and tsc_pet.is_awakened:
                    tsc_pet.is_awakened = False

            if "hollow_red" in active_pets:
                tdl_pet = active_pets["hollow_red"]
                if tdl_pet.vira_form != tdl_vira_enabled:
                    tdl_pet.set_vira_form(tdl_vira_enabled)

            if "hollow_gray" in active_pets:
                gray_pet = active_pets["hollow_gray"]
                if gray_pet.h4k3r_form != h4k3r_enabled:
                    gray_pet.set_h4k3r_form(h4k3r_enabled)
                if coffee_req:
                    gray_pet.give_coffee()

            now = time.perf_counter()
            dt = min(0.05, now - last_time)
            last_time = now

            win_cache_timer -= dt
            if win_cache_timer <= 0:
                ignore_set = {p.hwnd for p in active_pets.values()}
                windows = get_visible_windows(screen_w, screen_h, ignore_set)
                win_cache_timer = 0.2

            user32.GetCursorPos(ctypes.byref(cursor))
            cur_x, cur_y = cursor.x, cursor.y
            if abs(cursor_knock_vx) > 0.5 or abs(cursor_knock_vy) > 0.5:
                cur_x = int(max(0, min(screen_w - 1, cur_x + cursor_knock_vx)))
                cur_y = int(max(0, min(screen_h - 1, cur_y + cursor_knock_vy)))
                user32.SetCursorPos(cur_x, cur_y)
                cursor_knock_vx *= 0.72
                cursor_knock_vy *= 0.72
            else:
                cursor_knock_vx = 0.0
                cursor_knock_vy = 0.0

            cvx = cur_x - prev_cx
            cvy = cur_y - prev_cy
            prev_cx, prev_cy = cur_x, cur_y
            lmb_down = bool(user32.GetAsyncKeyState(VK_LBUTTON) & 0x8000)
            rmb_down = bool(user32.GetAsyncKeyState(VK_RBUTTON) & 0x8000)

            enemy_map = {}
            for a_id, b_id in duel_pairs:
                if a_id in active_pets and b_id in active_pets:
                    enemy_map[a_id] = active_pets[b_id]
                    enemy_map[b_id] = active_pets[a_id]

            threats = [
                p
                for cid, p in active_pets.items()
                if char_attitudes.get(cid) == "attractive"
                or (cid in enemy_map and math.hypot(p.x - cur_x, p.y - cur_y) < 220)
            ]

            # Gravity + persistent painter-shape collisions. Shapes are
            # measured in the painter canvas coordinate system.
            with shared.lock:
                painter_shapes = shared.painter_shapes
                painter_origin_x, painter_origin_y = shared.painter_origin
                painter_w, painter_h = shared.painter_bounds[-2:]
                painter_platforms = []
                for shape in painter_shapes:
                    shape["hit_cooldown"] = max(0.0, shape.get("hit_cooldown", 0.0) - dt)
                    painter_platforms.append({
                        "left": painter_origin_x + shape["x"],
                        "top": painter_origin_y + shape["y"],
                        "right": painter_origin_x + shape["x"] + shape["w"],
                        "bottom": painter_origin_y + shape["y"] + shape["h"],
                    })
                    if not shape.get("landed", False):
                        shape["vy"] = min(900.0, shape.get("vy", 0.0) + 1500.0 * dt)
                        shape["y"] += shape["vy"] * dt
                        if painter_h > 0 and shape["y"] + shape["h"] >= painter_h:
                            shape["y"] = max(0.0, painter_h - shape["h"])
                            shape["vy"] = 0.0
                            shape["landed"] = True
                for cid, pet in list(active_pets.items()):
                    for shape in painter_shapes:
                        sx = painter_origin_x + shape["x"]
                        sy = painter_origin_y + shape["y"]
                        sw, sh = shape["w"], shape["h"]
                        # Character collision bounds approximate the visible stick.
                        if (pet.x + 25 >= sx and pet.x - 25 <= sx + sw
                                and pet.y >= sy and pet.y - 112 <= sy + sh):
                            if shape["hit_cooldown"] <= 0.0:
                                pet.hp = max(0.0, pet.hp - 8.0)
                                pet.big_hit_timer = max(pet.big_hit_timer, 0.18)
                                pet.big_hit_power = 0.7
                                shape["hit_cooldown"] = 0.65
                                if pet.hp <= 0:
                                    pet.hp = 0.0
                                    # The shared lock is already held by this collision pass.
                                    shared.desired_active[cid] = False
                                    shared.killed_by_stickman[cid] = "painter"
                                    shared.last_event_text = f"{cid} was hit by a painter object"
            render_frame = not render_frame
            for cid, pet in list(active_pets.items()):
                if cid not in active_pets:
                    continue
                with shared.lock:
                    still_enabled = shared.desired_active.get(cid, False)
                if not still_enabled:
                    dead_pet = active_pets.pop(cid, None)
                    if dead_pet is not None:
                        dead_pet.cleanup()
                    continue
                buddy_id = go_with_links.get(cid)
                buddy = active_pets.get(buddy_id) if buddy_id and buddy_id != cid else None
                enemy = enemy_map.get(cid)
                att = char_attitudes.get(cid, "neutral")
                defender_target = None
                if att == "defend" and threats:
                    defender_target = min(
                        threats, key=lambda t: math.hypot(t.x - pet.x, t.y - pet.y)
                    )
                pet.update(
                    dt,
                    screen_w,
                    windows,
                    cur_x,
                    cur_y,
                    cvx,
                    cvy,
                    lmb_down,
                    prev_lmb,
                    rmb_down,
                    prev_rmb,
                    buddy_target=buddy,
                    enemy_target=enemy,
                    defender_target=defender_target,
                    attitude=att,
                    knock_cursor_cb=knock_cursor,
                    kill_target_cb=kill_stickman_by_stickman,
                    on_tsc_awaken_cb=notify_tsc_awakened,
                    revivable_stickmen=revivable_for_tsc if pet.is_tsc else None,
                    revive_stickman_cb=tsc_revive_stickman if pet.is_tsc else None,
                    painter_platforms=painter_platforms,
                )
                if cid in active_pets:
                    with shared.lock:
                        shared.char_hp[cid] = pet.hp
                    if render_frame:
                        pet.render()

            prev_lmb = lmb_down
            prev_rmb = rmb_down
            time.sleep(0.016)
    except KeyboardInterrupt:
        pass
    finally:
        for pet in active_pets.values():
            pet.cleanup()
        user32.ReleaseDC(0, hdc_screen)


if __name__ == "__main__":
    main()
