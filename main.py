import os
import socket
import threading
import http.server
import socketserver
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.core.clipboard import Clipboard
from kivy.utils import platform

if platform == 'android':
    from android.permissions import request_permissions, Permission, check_permission

PORT = 8000
POSSIBLE_DIRS = [
    "/storage/emulated/0/Pictures",
    "/storage/emulated/0/DCIM/Camera",
    "/storage/emulated/0/DCIM",
    "/storage/emulated/0/Download",
    "/storage/emulated/0",
]
CURRENT_DIR = "/storage/emulated/0/Pictures"

class ReusableTCPServer(socketserver.TCPServer):
    allow_reuse_address = True

def get_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip

class ServerApp(App):
    def build(self):
        self.httpd = None
        self.thread = None
        self.ip = get_ip()
        self.dir_index = 0

        if platform == 'android':
            request_permissions([
                Permission.READ_EXTERNAL_STORAGE,
                Permission.WRITE_EXTERNAL_STORAGE
            ])

        layout = BoxLayout(orientation='vertical', padding=20, spacing=15)

        self.status = Label(text="Server is off", font_size='18sp')
        layout.add_widget(self.status)

        self.ip_label = Label(text=f"IP: {self.ip}", font_size='18sp')
        layout.add_widget(self.ip_label)

        self.dir_label = Label(text=f"Folder: {CURRENT_DIR}", font_size='14sp')
        layout.add_widget(self.dir_label)

        btn_copy = Button(text="Copy IP", size_hint=(1, 0.15))
        btn_copy.bind(on_press=self.copy_ip)
        layout.add_widget(btn_copy)

        btn_dir = Button(text="Change Folder", size_hint=(1, 0.15))
        btn_dir.bind(on_press=self.change_dir)
        layout.add_widget(btn_dir)

        btn_start = Button(text="Start Server", size_hint=(1, 0.25))
        btn_start.bind(on_press=self.start_server)
        layout.add_widget(btn_start)

        btn_stop = Button(text="Stop Server", size_hint=(1, 0.25))
        btn_stop.bind(on_press=self.stop_server)
        layout.add_widget(btn_stop)

        return layout

    def change_dir(self, instance):
        if self.httpd is not None:
            self.status.text = "Stop server first"
            return
        self.dir_index = (self.dir_index + 1) % len(POSSIBLE_DIRS)
        new_dir = POSSIBLE_DIRS[self.dir_index]
        if os.path.exists(new_dir):
            global CURRENT_DIR
            CURRENT_DIR = new_dir
            self.dir_label.text = f"Folder: {CURRENT_DIR}"
            self.status.text = "Folder changed"
        else:
            self.status.text = f"Not found: {new_dir}"

    def copy_ip(self, instance):
        Clipboard.copy(self.ip)
        self.status.text = "IP copied to clipboard"

    def start_server(self, instance):
        if self.httpd is not None:
            return
        if not os.path.exists(CURRENT_DIR):
            self.status.text = f"Error: path not found: {CURRENT_DIR}"
            return
        handler = lambda *args, **kwargs: http.server.SimpleHTTPRequestHandler(
            *args, directory=CURRENT_DIR, **kwargs
        )
        try:
            self.httpd = ReusableTCPServer(("0.0.0.0", PORT), handler)
            self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
            self.thread.start()
            self.status.text = f"Server on port {PORT}\nhttp://{self.ip}:{PORT}"
        except Exception as e:
            self.status.text = f"Error: {e}"

    def stop_server(self, instance):
        if self.httpd is not None:
            self.httpd.shutdown()
            self.httpd.server_close()
            self.httpd = None
            self.thread = None
            self.status.text = "Server is off"

if __name__ == '__main__':
    ServerApp().run()
