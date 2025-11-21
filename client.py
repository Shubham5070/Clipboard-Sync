# client.py
import socket
import pyperclip

SERVER_PORT = 5000
SERVER_IP = "127.0.0.1"  # default (can be updated)


def set_server_ip(ip: str, port: int = None):
    """
    Set the server IP and optionally update port.
    """
    global SERVER_IP, SERVER_PORT
    if ip and ip != "0.0.0.0":
        SERVER_IP = ip.strip()
    else:
        SERVER_IP = "127.0.0.1"

    if port:
        SERVER_PORT = port


def push_clipboard():
    """
    Push the current clipboard content to the global server.
    """
    text = pyperclip.paste()
    if not text:
        return "[client] clipboard empty, nothing to push"

    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.connect((SERVER_IP, SERVER_PORT))
        s.sendall(f"PUSH {text}".encode("utf-8"))
        _ = s.recv(1024)  # ack
        s.close()
        return f"[client] pushed clipboard to global ({SERVER_IP}:{SERVER_PORT})"
    except Exception as e:
        return f"[client] push error: {e}"


def fetch_global():
    """
    Fetch the global clipboard content from the server and copy to local clipboard.
    """
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.connect((SERVER_IP, SERVER_PORT))
        s.sendall(b"FETCH")
        data = s.recv(65536)
        text = data.decode("utf-8", errors="ignore").strip()
        s.close()

        if text:
            pyperclip.copy(text)
            return f"[client] fetched global clipboard from {SERVER_IP}:{SERVER_PORT}"
        return "[client] global clipboard empty"
    except Exception as e:
        return f"[client] fetch error: {e}"
