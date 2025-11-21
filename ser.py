import socket
import threading
import sys
import subprocess
import platform

global_message = ""
lock = threading.Lock()

HOST = "0.0.0.0"  # listen on all interfaces
PORT = 5000

def allow_firewall():
    """Prompt Windows firewall to allow Python for private networks"""
    if platform.system() != "Windows":
        return
    python_exe = sys.executable
    print(f"[firewall] attempting to allow {python_exe} through firewall...")
    cmd = f'netsh advfirewall firewall add rule name="PythonTCPServer" dir=in action=allow program="{python_exe}" enable=yes profile=Private'
    try:
        subprocess.run(["powershell", "-Command", f"Start-Process cmd -ArgumentList '/c {cmd}' -Verb RunAs"], check=True)
        print("[firewall] rule added (if user allowed UAC prompt)")
    except Exception as e:
        print("[firewall] could not add rule:", e)
        print("[firewall] manually allow Python through firewall for LAN clients")

def handle_client(conn, addr):
    global global_message
    try:
        while True:
            data = conn.recv(65536)
            if not data:
                break
            cmd = data.decode('utf-8', errors='ignore').strip()
            if cmd.startswith("PUSH "):
                msg = cmd[5:]
                with lock:
                    global_message = msg
                print(f"[{addr}] pushed message ({len(msg)} chars)")
                conn.sendall(b"OK\n")
            elif cmd == "FETCH":
                with lock:
                    response = global_message
                conn.sendall(response.encode('utf-8') + b"\n")
            else:
                conn.sendall(b"INVALID\n")
    except Exception as e:
        print(f"[{addr}] error: {e}")
    finally:
        conn.close()

def run_server():
    allow_firewall()
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind((HOST, PORT))
    s.listen()
    print(f"[server] listening on {HOST}:{PORT}")
    print("Server LAN IP (for clients):", socket.gethostbyname(socket.gethostname()))
    while True:
        conn, addr = s.accept()
        threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()

if __name__ == "__main__":
    run_server()
