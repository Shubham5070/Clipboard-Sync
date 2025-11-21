import socket
import threading
import sys
import subprocess
import platform
import ctypes
import time

global_message = ""
lock = threading.Lock()

# OLD
# HOST = "172.16.103.66"  # Default listen on all interfaces

# NEW
HOST = "0.0.0.0"  # Listen on all interfaces (any current LAN IP)
PORT = 5000        # Default port


def set_server_port(port: int):
    global PORT
    if port and isinstance(port, int):
        PORT = port


def allow_firewall():
    """
    Add a firewall rule for incoming TCP on PORT.
    Must be run as admin.
    """
    if platform.system() != "Windows":
        return

    import ctypes
    if not ctypes.windll.shell32.IsUserAnAdmin():
        print(f"[firewall] Please run as administrator to allow port {PORT}.")
        return

    cmd = f'netsh advfirewall firewall add rule name="ClipboardServer{PORT}" dir=in action=allow protocol=TCP localport={PORT}'
    try:
        subprocess.run(cmd, shell=True, check=True)
        print(f"[firewall] Rule added for TCP port {PORT}.")
    except Exception as e:
        print("[firewall] Could not add rule:", e)



def handle_client(conn, addr):
    global global_message
    try:
        while True:
            data = conn.recv(65536)
            if not data:
                break
            cmd = data.decode("utf-8", errors="ignore").strip()

            if cmd.startswith("PUSH "):
                msg = cmd[5:]
                with lock:
                    global_message = msg
                print(f"[server] {addr} pushed message ({len(msg)} chars)")
                conn.sendall(b"OK\n")

            elif cmd == "FETCH":
                with lock:
                    response = global_message
                conn.sendall(response.encode("utf-8") + b"\n")

            else:
                conn.sendall(b"INVALID\n")
    except Exception as e:
        print(f"[server] error with {addr}: {e}")
    finally:
        conn.close()


def get_lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "172.16.103.66"


def run_server():
    allow_firewall()
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    # Always bind to the machine’s current LAN IP
    lan_ip = get_lan_ip()
    try:
        s.bind((lan_ip, PORT))
    except Exception as e:
        print(f"[server] failed to bind on {lan_ip}:{PORT} → {e}")
        return

    s.listen()
    print(f"[server] listening on {lan_ip}:{PORT}")   # now always prints

    # 🔥 Accept connections in a loop
    while True:
        try:
            conn, addr = s.accept()
            print(f"[server] connected by {addr}")
            threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()
        except Exception as e:
            print(f"[server] accept error: {e}")
            break

