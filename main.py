import threading
import time
import tkinter as tk
from tkinter import ttk
import ctypes
import json
import os

user32 = ctypes.windll.user32

VK_XBUTTON1 = 0x05
VK_XBUTTON2 = 0x06
MOUSEEVENTF_MOVE = 0x0001

def move_mouse_raw(dx, dy):
    ctypes.windll.user32.mouse_event(MOUSEEVENTF_MOVE, dx, dy, 0, 0)

def is_lmb_held():
    return user32.GetAsyncKeyState(0x01) & 0x8000 != 0

def is_xbutton1_pressed():
    return user32.GetAsyncKeyState(VK_XBUTTON1) & 0x8000 != 0

def is_xbutton2_pressed():
    return user32.GetAsyncKeyState(VK_XBUTTON2) & 0x8000 != 0

running = False
compensation_px = 3
interval_ms = 10
xbtn1_was_pressed = False
xbtn2_was_pressed = False
updating = False
current_profile_index = -1
current_profile_name = None

SETTINGS_FILE = "recoil_profiles.json"

def load_profiles():
    if os.path.exists(SETTINGS_FILE):
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_profiles_file():
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(profiles, f, ensure_ascii=False, indent=2)

profiles = load_profiles()

def compensation_loop():
    global running, xbtn1_was_pressed, xbtn2_was_pressed

    while True:
        xbtn1_now = is_xbutton1_pressed()
        if xbtn1_now and not xbtn1_was_pressed:
            running = not running
            root.after(0, _refresh_ui)
        xbtn1_was_pressed = xbtn1_now

        xbtn2_now = is_xbutton2_pressed()
        if xbtn2_now and not xbtn2_was_pressed:
            root.after(0, next_profile)
        xbtn2_was_pressed = xbtn2_now

        if running and is_lmb_held():
            move_mouse_raw(0, compensation_px)

        time.sleep(interval_ms / 1000)

def _refresh_ui():
    if running:
        status_label.config(text="● Активен", fg="#3bb56c")
        toggle_btn.config(text="Выключить (Mouse4)")
    else:
        status_label.config(text="● Остановлен", fg="#e24b4a")
        toggle_btn.config(text="Включить (Mouse4)")

def toggle_gui():
    global running
    running = not running
    _refresh_ui()

def update_profile_badge(name=None):
    """Обновляет плашку активного профиля на вкладке Настройки."""
    global current_profile_name
    current_profile_name = name
    if name:
        profile_badge.config(text=f"⚙ Профиль: {name}", fg="#f09f27")
    else:
        profile_badge.config(text="⚙ Профиль: не выбран", fg="gray")

def apply_values(px, ms):
    global updating, compensation_px, interval_ms
    updating = True
    try:
        strength_var.set(px)
        interval_var.set(ms)
        strength_slider.set(px)
        interval_slider.set(ms)
        compensation_px = px
        interval_ms = ms
        px_label.config(text=f"{px} px")
        ms_label.config(text=f"{ms} мс")
    finally:
        updating = False

def next_profile():
    global current_profile_index
    names = list(profiles.keys())
    if not names:
        profile_status.config(text="Нет профилей!", fg="#e24b4a")
        return
    current_profile_index = (current_profile_index + 1) % len(names)
    name = names[current_profile_index]
    p = profiles[name]
    apply_values(p["px"], p["ms"])
    profile_name_var.set(name)
    profile_list.selection_clear(0, tk.END)
    profile_list.selection_set(current_profile_index)
    profile_list.see(current_profile_index)
    profile_status.config(text=f"[Mouse5] Профиль: {name}", fg="#f09f27")
    update_profile_badge(name)

def on_slider_change(*args):
    global updating, compensation_px, interval_ms
    if updating:
        return
    updating = True
    try:
        s = int(round(strength_slider.get()))
        i = int(round(interval_slider.get()))
        strength_var.set(s)
        interval_var.set(i)
        compensation_px = s
        interval_ms = i
        px_label.config(text=f"{s} px")
        ms_label.config(text=f"{i} мс")
    finally:
        updating = False

def on_spinbox_change(*args):
    global updating, compensation_px, interval_ms
    if updating:
        return
    updating = True
    try:
        s = max(1, min(20, int(strength_var.get())))
        i = max(1, min(50, int(interval_var.get())))
        strength_var.set(s)
        interval_var.set(i)
        strength_slider.set(s)
        interval_slider.set(i)
        compensation_px = s
        interval_ms = i
        px_label.config(text=f"{s} px")
        ms_label.config(text=f"{i} мс")
    except (ValueError, tk.TclError):
        pass
    finally:
        updating = False

def save_profile():
    name = profile_name_var.get().strip()
    if not name:
        profile_status.config(text="Введите название!", fg="#e24b4a")
        return
    profiles[name] = {"px": int(strength_var.get()), "ms": int(interval_var.get())}
    save_profiles_file()
    refresh_profile_list()
    profile_status.config(text=f"Сохранено: {name}", fg="#3bb56c")

def load_profile(event=None):
    global current_profile_index
    sel = profile_list.curselection()
    if not sel:
        return
    current_profile_index = sel[0]
    name = profile_list.get(sel[0])
    p = profiles[name]
    apply_values(p["px"], p["ms"])
    profile_name_var.set(name)
    profile_status.config(text=f"Загружен: {name}", fg="#3bb56c")
    update_profile_badge(name)

def delete_profile():
    global current_profile_index
    sel = profile_list.curselection()
    if not sel:
        return
    name = profile_list.get(sel[0])
    del profiles[name]
    save_profiles_file()
    current_profile_index = -1
    refresh_profile_list()
    profile_status.config(text=f"Удалён: {name}", fg="#e24b4a")
    if current_profile_name == name:
        update_profile_badge(None)

def refresh_profile_list():
    profile_list.delete(0, tk.END)
    for name in profiles:
        profile_list.insert(tk.END, name)

# --- GUI ---
root = tk.Tk()
root.title("Recoil Compensation")
root.geometry("380x460")
root.resizable(False, False)
root.attributes("-topmost", True)

nb = ttk.Notebook(root)
nb.pack(fill="both", expand=True, padx=8, pady=8)

# ====== Вкладка 1: Настройки ======
tab1 = ttk.Frame(nb, padding=16)
nb.add(tab1, text="  Настройки  ")

# Плашка активного профиля
profile_badge = tk.Label(tab1, text="⚙ Профиль: не выбран",
                         fg="gray", font=("Arial", 10, "bold"),
                         bg="#f0f0f0", relief="flat", padx=8, pady=4,
                         anchor="w")
profile_badge.grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 12))

ttk.Label(tab1, text="Сила компенсации (px/тик)").grid(row=1, column=0, columnspan=3, sticky="w")
strength_var = tk.IntVar(value=3)
strength_slider = ttk.Scale(tab1, from_=1, to=20, variable=strength_var, command=on_slider_change)
strength_slider.grid(row=2, column=0, sticky="ew", padx=(0, 6))
px_label = ttk.Label(tab1, text="3 px", width=6)
px_label.grid(row=2, column=1, sticky="w")
sb1 = ttk.Spinbox(tab1, from_=1, to=20, textvariable=strength_var, width=5)
sb1.grid(row=2, column=2)
sb1.bind("<Return>", on_spinbox_change)
sb1.bind("<FocusOut>", on_spinbox_change)
sb1.bind("<ButtonRelease>", on_spinbox_change)

ttk.Label(tab1, text="Интервал (мс)").grid(row=3, column=0, columnspan=3, sticky="w", pady=(12, 0))
interval_var = tk.IntVar(value=10)
interval_slider = ttk.Scale(tab1, from_=1, to=50, variable=interval_var, command=on_slider_change)
interval_slider.grid(row=4, column=0, sticky="ew", padx=(0, 6))
ms_label = ttk.Label(tab1, text="10 мс", width=6)
ms_label.grid(row=4, column=1, sticky="w")
sb2 = ttk.Spinbox(tab1, from_=1, to=50, textvariable=interval_var, width=5)
sb2.grid(row=4, column=2)
sb2.bind("<Return>", on_spinbox_change)
sb2.bind("<FocusOut>", on_spinbox_change)
sb2.bind("<ButtonRelease>", on_spinbox_change)

tab1.columnconfigure(0, weight=1)

toggle_btn = tk.Button(tab1, text="Включить (Mouse4)", command=toggle_gui,
                       bg="#3bb56c", fg="white", font=("Arial", 11, "bold"),
                       relief="flat", padx=12, pady=7)
toggle_btn.grid(row=5, column=0, columnspan=3, pady=(20, 6), sticky="ew")

status_label = tk.Label(tab1, text="● Остановлен", fg="#e24b4a", font=("Arial", 10))
status_label.grid(row=6, column=0, columnspan=3)

ttk.Label(tab1, text="Mouse4 — вкл/выкл      Mouse5 — следующий профиль",
          font=("Arial", 9), foreground="gray").grid(row=7, column=0, columnspan=3, pady=(8, 0))

# ====== Вкладка 2: Профили ======
tab2 = ttk.Frame(nb, padding=14)
nb.add(tab2, text="  Профили  ")

ttk.Label(tab2, text="Название:").grid(row=0, column=0, sticky="w")
profile_name_var = tk.StringVar()
ttk.Entry(tab2, textvariable=profile_name_var, width=22).grid(row=0, column=1, sticky="ew", padx=(6, 0))

btn_frame = ttk.Frame(tab2)
btn_frame.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(8, 0))
tk.Button(btn_frame, text="💾 Сохранить текущие", command=save_profile,
          bg="#378add", fg="white", relief="flat", padx=10, pady=5,
          font=("Arial", 10, "bold")).pack(side="left", padx=(0, 6))
tk.Button(btn_frame, text="🗑 Удалить", command=delete_profile,awww
          bg="#e24b4a", fg="white", relief="flat", padx=10, pady=5,
          font=("Arial", 10)).pack(side="left")

ttk.Label(tab2, text="Сохранённые профили:").grid(row=2, column=0, columnspan=2, sticky="w", pady=(14, 2))

list_frame = ttk.Frame(tab2)
list_frame.grid(row=3, column=0, columnspan=2, sticky="nsew")
scrollbar = ttk.Scrollbar(list_frame)
scrollbar.pack(side="right", fill="y")
profile_list = tk.Listbox(list_frame, yscrollcommand=scrollbar.set, height=7,
                          selectmode="single", font=("Arial", 11))
profile_list.pack(side="left", fill="both", expand=True)
scrollbar.config(command=profile_list.yview)
profile_list.bind("<<ListboxSelect>>", load_profile)

tk.Button(tab2, text="⬆ Загрузить выбранный", command=load_profile,
          bg="#3bb56c", fg="white", relief="flat", padx=10, pady=6,
          font=("Arial", 10, "bold")).grid(row=4, column=0, columnspan=2, sticky="ew", pady=(10, 4))

profile_status = tk.Label(tab2, text="", font=("Arial", 9))
profile_status.grid(row=5, column=0, columnspan=2)

tab2.columnconfigure(1, weight=1)

refresh_profile_list()

threading.Thread(target=compensation_loop, daemon=True).start()

root.mainloop()