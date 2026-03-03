from pynput import keyboard, mouse
from AppKit import NSWorkspace
from Quartz import CGWindowListCopyWindowInfo, kCGWindowListOptionOnScreenOnly, kCGNullWindowID
import threading
import sys
import time

# Controller Setup
mouse_ctrl = mouse.Controller()
left_btn = mouse.Button.left

# --- SCREEN SCALING & UI OFFSETS ---
# Based on your MacBook Air video:
JOY_X_RATIO = 0.155  # Slightly adjusted X center
JOY_Y_RATIO = 0.795  # Adjusted Y center to hit the circle perfectly
MOVE_DIST = 75       # Increased pull distance for better response
TITLE_BAR_OFFSET = 25 # Accounts for the macOS window title bar

active = set()
running = False
lock = threading.Lock()

def get_game_rect():
    """Detects Among Us window position and size on macOS."""
    options = kCGWindowListOptionOnScreenOnly
    window_list = CGWindowListCopyWindowInfo(options, kCGNullWindowID)
    for window in window_list:
        if window.get('kCGWindowOwnerName') == 'Among Us':
            return window.get('kCGWindowBounds')
    return None

def is_game_focused():
    active_app = NSWorkspace.sharedWorkspace().frontmostApplication()
    return active_app.localizedName() == "Among Us" if active_app else False

def get_target():
    rect = get_game_rect()
    if not rect or not is_game_focused():
        return None

    # Calculate joystick center based on window position + title bar compensation
    base_x = rect['X'] + (rect['Width'] * JOY_X_RATIO)
    base_y = rect['Y'] + (rect['Height'] * JOY_Y_RATIO) + TITLE_BAR_OFFSET

    w, s, a, d = 'w' in active, 's' in active, 'a' in active, 'd' in active
    
    target_x, target_y = base_x, base_y
    if w: target_y -= MOVE_DIST
    if s: target_y += MOVE_DIST
    if a: target_x -= MOVE_DIST
    if d: target_x += MOVE_DIST
    
    return (target_x, target_y)

def move_loop():
    global running
    while True:
        with lock:
            if not active:
                mouse_ctrl.release(left_btn)
                running = False
                break
            
            target = get_target()
            if target:
                mouse_ctrl.position = target
                mouse_ctrl.press(left_btn)
            else:
                mouse_ctrl.release(left_btn)
        time.sleep(0.015) # Faster polling for better control

def on_press(key):
    global running
    if hasattr(key, 'char') and key.char == '=':
        mouse_ctrl.release(left_btn)
        sys.exit(0)
    
    mapping = {keyboard.Key.up: 'w', keyboard.Key.down: 's', 
               keyboard.Key.left: 'a', keyboard.Key.right: 'd'}
    k = mapping.get(key) or (key.char if hasattr(key, 'char') else None)
    
    if k in ['w', 's', 'a', 'd']:
        with lock:
            active.add(k)
            if not running:
                running = True
                threading.Thread(target=move_loop, daemon=True).start()

def on_release(key):
    mapping = {keyboard.Key.up: 'w', keyboard.Key.down: 's', 
               keyboard.Key.left: 'a', keyboard.Key.right: 'd'}
    k = mapping.get(key) or (key.char if hasattr(key, 'char') else None)
    with lock:
        if k in active:
            active.discard(k)

print("--- 2026 PRO AUTO-DETECTION ---")
print("Tracking Among Us window size...")
print("Controls: ARROW KEYS | Quit: '='")

with keyboard.Listener(on_press=on_press, on_release=on_release) as l:
    l.join()
