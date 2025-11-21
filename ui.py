import tkinter as tk
from tkinter import ttk
from threading import Thread
import server
import client
import keyboard
import socket
import time
from pystray import Icon, Menu, MenuItem
from PIL import Image
import sys
import threading

# --- Tray Icon ---
from PIL import Image, ImageDraw

def create_tray_image():
    # Create a transparent image 64x64
    img = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Draw clipboard rectangle (main body)
    draw.rectangle([16, 16, 48, 56], fill="white", outline="black", width=2)

    # Draw clipboard top clip
    draw.rectangle([22, 8, 42, 20], fill="gray", outline="black", width=2)

    # Optional: draw some lines to mimic paper
    for y in range(24, 52, 6):
        draw.line([20, y, 44, y], fill="black", width=1)

    return img

# --- Globals ---
server_port = 5000
hotkey_ids = []
ip_entry = None
join_btn = None
status_label = None
push_hotkeys = ["alt+x"]
fetch_hotkeys = ["alt+c"]

# --- Utils ---
def log_message(msg):
    log_text.configure(state="normal")
    log_text.insert(tk.END, msg + "\n")
    log_text.see(tk.END)
    log_text.configure(state="disabled")

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "172.16.103.66"

# --- Server ---
def start_server():
    global server_port
    log_message("[UI] Starting server...")
    server.set_server_port(server_port)
    Thread(target=server.run_server, daemon=True).start()
    time.sleep(0.5)
    mode_label.config(text=f"Mode: SERVER ({get_local_ip()}:{server_port})")
    update_status()
    log_message("[UI] Server started. Allow firewall if prompted.")

server_ip_connected = None

# --- Client ---
def set_ip():
    global server_ip_connected
    ip = ip_entry.get().strip()
    client.set_server_ip(ip, server_port)
    server_ip_connected = ip  # store the connected server IP
    log_message(f"[client] using server IP: {ip}:{server_port}")
    mode_label.config(text=f"Mode: CLIENT ({ip}:{server_port})")
    update_status()


def push_action():
    if not server_ip_connected:
        log_message("[client] No server IP set. Cannot push clipboard.")
        return
    Thread(target=lambda: log_message(client.push_clipboard())).start()


def fetch_action():
    Thread(target=lambda: log_message(client.fetch_global())).start()

# --- Server + Client ---
def start_both():
    global server_port
    log_message("[UI] Starting Server + Client mode...")

    server.set_server_port(server_port)
    Thread(target=server.run_server, daemon=True).start()
    time.sleep(0.5)

    lan_ip = server.get_lan_ip()
    mode_label.config(text=f"Mode: SERVER+CLIENT\nLAN IP: {lan_ip}")
    log_message(f"[UI] Running as both Server + Client. LAN IP: {lan_ip}")

    client.set_server_ip(lan_ip, server_port)
    global server_ip_connected
    server_ip_connected = lan_ip   # <--- set it here

    if ip_entry:
        ip_entry.config(state=tk.DISABLED)
    if join_btn:
        join_btn.config(state=tk.DISABLED)

    bind_hotkeys()
    log_message("Other PCs can connect using this LAN IP.")

# --- Reset ---
def reset_app():
    global push_hotkeys, fetch_hotkeys, server_port
    push_hotkeys = ["alt+x"]
    fetch_hotkeys = ["Alt+c"]
    server_port = 5000
    bind_hotkeys()
    mode_label.config(text="Mode: Not selected")
    if ip_entry:
        ip_entry.config(state=tk.NORMAL)
        ip_entry.delete(0, tk.END)
        ip_entry.insert(0, get_local_ip())   # << change here
    if join_btn:
        join_btn.config(state=tk.NORMAL)
    log_text.configure(state="normal")
    log_text.delete(1.0, tk.END)
    log_text.configure(state="disabled")
    update_status()
    log_message("[UI] Reset complete")

# --- Hotkeys ---
def bind_hotkeys():
    global hotkey_ids
    for hid in hotkey_ids:
        try:
            keyboard.remove_hotkey(hid)
        except:
            pass
    hotkey_ids.clear()
    for hk in push_hotkeys:
        try:
            hid = keyboard.add_hotkey(hk, push_action)
            hotkey_ids.append(hid)
            log_message(f"[hotkey] Push set to {hk}")
        except Exception as e:
            log_message(f"[error] failed to bind push hotkey {hk}: {e}")
    for hk in fetch_hotkeys:
        try:
            hid = keyboard.add_hotkey(hk, fetch_action)
            hotkey_ids.append(hid)
            log_message(f"[hotkey] Fetch set to {hk}")
        except Exception as e:
            log_message(f"[error] failed to bind fetch hotkey {hk}: {e}")

# --- Help Window ---
# --- Help Window ---
def open_help():
    help_win = tk.Toplevel(root)
    help_win.title("Help")
    help_win.geometry("400x300")
    help_win.resizable(False, False)

    # Frame for text + scrollbar
    frame = tk.Frame(help_win)
    frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    help_text = (
        "Clipboard Network Sync Help\n\n"
        "1. Run this PC as Server or Server+Client.\n"
        "2. Other PCs can join the server using the server IP.\n"
        "3. Push / Fetch clipboard across the network.\n"
        "4. Set Push and Fetch hotkeys in Settings.\n"
        "5. Default hotkeys: alt+x (Push), Alt+c (Fetch).\n"
        "6. Default server port: 5000.\n\n"
        "Tips:\n"
        "- Ensure firewall allows connections on the server port.\n"
        "- Hotkeys work globally, even when the app is minimized.\n"
        "- Reset button clears settings and restores defaults.\n"
        "---------------------JS---------------------"
    )

    # Text widget (read-only)
    text_widget = tk.Text(frame, wrap=tk.WORD, bg="#F8F8F8", relief=tk.FLAT)
    text_widget.insert(tk.END, help_text)
    text_widget.configure(state="disabled")
    text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    # Scrollbar
    scrollbar = ttk.Scrollbar(frame, orient="vertical", command=text_widget.yview)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    text_widget.configure(yscrollcommand=scrollbar.set)


# --- Settings Window ---
def open_settings():
    settings_win = tk.Toplevel(root)
    settings_win.title("Settings")
    settings_win.geometry("360x220")
    settings_win.resizable(False, False)

    ttk.Label(settings_win, text="Push Hotkeys (comma-separated):").grid(row=0, column=0, padx=10, pady=10, sticky="w")
    push_entry = ttk.Entry(settings_win, width=25)
    push_entry.insert(0, ",".join(push_hotkeys))
    push_entry.grid(row=0, column=1, padx=10, pady=10)

    ttk.Label(settings_win, text="Fetch Hotkeys (comma-separated):").grid(row=1, column=0, padx=10, pady=10, sticky="w")
    fetch_entry = ttk.Entry(settings_win, width=25)
    fetch_entry.insert(0, ",".join(fetch_hotkeys))
    fetch_entry.grid(row=1, column=1, padx=10, pady=10)

    ttk.Label(settings_win, text="Server Port:").grid(row=2, column=0, padx=10, pady=10, sticky="w")
    port_entry = ttk.Entry(settings_win, width=10)
    port_entry.insert(0, str(server_port))
    port_entry.grid(row=2, column=1, padx=10, pady=10)

    def save_settings():
        global push_hotkeys, fetch_hotkeys, server_port
        push_hotkeys = [k.strip() for k in push_entry.get().split(",") if k.strip()]
        fetch_hotkeys = [k.strip() for k in fetch_entry.get().split(",") if k.strip()]
        try:
            server_port = int(port_entry.get().strip())
        except:
            server_port = 5000
        bind_hotkeys()
        log_message("[settings] Hotkeys/Port updated")
        settings_win.destroy()

    ttk.Button(settings_win, text="Save", command=save_settings).grid(row=3, column=1, pady=15)

# --- Status Bar ---
def update_status():
    if status_label:
        status_label.config(
            text=f"Hotkeys: Push={'+'.join(push_hotkeys)}, Fetch={'+'.join(fetch_hotkeys)} | Port={server_port}"
        )

# --- Tkinter UI ---
root = tk.Tk()
root.title("Clipboard Network Sync")
root.geometry("540x500")
root.configure(bg="#F0F2F5")
root.withdraw()

style = ttk.Style()
style.configure("TButton", font=("Segoe UI", 10), padding=6)
style.configure("TLabel", font=("Segoe UI", 10))

# --- Top Frame ---
top_frame = tk.Frame(root, bg="#E0E0E0")
top_frame.pack(fill=tk.X, pady=5)

mode_label = ttk.Label(top_frame, text="Mode: Not selected", font=("Segoe UI", 11, "bold"), background="#E0E0E0")
mode_label.pack(side=tk.LEFT, padx=10)

settings_btn = ttk.Button(top_frame, text="⚙ Settings", command=open_settings)
settings_btn.pack(side=tk.RIGHT, padx=2)
reset_btn = ttk.Button(top_frame, text="⟳ Reset", command=reset_app)
reset_btn.pack(side=tk.RIGHT, padx=2)

help_btn = ttk.Button(top_frame, text="Help", command=open_help)
help_btn.pack(side=tk.RIGHT, padx=2)


# --- Server Buttons ---
server_btn = ttk.Button(root, text="Use this PC as Server", command=start_server)
server_btn.pack(pady=5, fill=tk.X, padx=50)

both_btn = ttk.Button(root, text="Run as Server+Client", command=start_both)
both_btn.pack(pady=5, fill=tk.X, padx=50)

# --- Client Section ---
frame_ip = tk.Frame(root, bg="#F0F2F5")
frame_ip.pack(pady=5)
ttk.Label(frame_ip, text="Server IP:").pack(side=tk.LEFT, padx=5)
ip_entry = ttk.Entry(frame_ip, width=22)
ip_entry.insert(0, get_local_ip())   # << change here
ip_entry.pack(side=tk.LEFT, padx=5)
join_btn = ttk.Button(frame_ip, text="Join Server", command=set_ip)
join_btn.pack(side=tk.LEFT, padx=5)

# --- Action Buttons ---
frame_btn = tk.Frame(root, bg="#F0F2F5")
frame_btn.pack(pady=10)
ttk.Button(frame_btn, text="Push Clipboard", command=push_action).pack(side=tk.LEFT, padx=10)
ttk.Button(frame_btn, text="Fetch Clipboard", command=fetch_action).pack(side=tk.LEFT, padx=10)

# --- Log Box ---
log_frame = tk.Frame(root)
log_frame.pack(pady=10, fill=tk.BOTH, expand=True)
log_text = tk.Text(log_frame, height=15, wrap=tk.WORD, bg="#F8F8F8", relief=tk.FLAT)
log_scroll = ttk.Scrollbar(log_frame, orient="vertical", command=log_text.yview)
log_text.configure(yscrollcommand=log_scroll.set)
log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
log_scroll.pack(side=tk.RIGHT, fill=tk.Y)

# --- Bottom Status Bar ---
bottom_frame = tk.Frame(root, bg="#DADADA")
bottom_frame.pack(side=tk.BOTTOM, fill=tk.X)
status_label = ttk.Label(bottom_frame, text="", anchor="w")
status_label.pack(side=tk.LEFT, padx=5)
dev_label = ttk.Label(bottom_frame, text="JS", anchor="e")
dev_label.pack(side=tk.RIGHT, padx=5)

# --- Tray Integration ---
def show_ui(icon=None, item=None):
    root.deiconify()
    root.lift()
    root.after(100, lambda: root.focus_force())

def hide_ui():
    root.withdraw()

def on_start_server(icon, item):
    show_ui()
    start_server()

def on_start_client(icon, item):
    show_ui()
    set_ip()

def on_start_both(icon, item):
    show_ui()
    start_both()

def on_quit(icon, item):
    hide_ui()
    icon.stop()
    root.destroy()
    sys.exit(0)

root.protocol("WM_DELETE_WINDOW", hide_ui)

menu = Menu(
    MenuItem("Start Server", on_start_server),
    MenuItem("Connect as Client", on_start_client),
    MenuItem("Start Server+Client", on_start_both),
    MenuItem("Quit", on_quit),
)
icon = Icon("ClipboardSync", create_tray_image(), "Clipboard Sync", menu)
threading.Thread(target=icon.run, daemon=True).start()

bind_hotkeys()
root.mainloop()
