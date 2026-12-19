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

PORT = 8000
BASE_DIR = "/storage/emulated/0"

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
        layout = BoxLayout(orientation='vertical', padding=20, spacing=20)

        self.status = Label(text="Server is off", font_size='18sp')
        layout.add_widget(self.status)

        self.ip_label = Label(text=f"IP: {self.ip}", font_size='18sp')
        layout.add_widget(self.ip_label)

        btn_copy = Button(text="Copy IP", size_hint=(1, 0.2))
        btn_copy.bind(on_press=self.copy_ip)
        layout.add_widget(btn_copy)

        btn_start = Button(text="Start Server", size_hint=(1, 0.3))
        btn_start.bind(on_press=self.start_server)
        layout.add_widget(btn_start)

        btn_stop = Button(text="Stop Server", size_hint=(1, 0.3))
        btn_stop.bind(on_press=self.stop_server)
        layout.add_widget(btn_stop)

        return layout

    def copy_ip(self, instance):
        Clipboard.copy(self.ip)
        self.status.text = "IP copied to clipboard"

    def start_server(self, instance):
        if self.httpd is not None:
            return
        if not os.path.exists(BASE_DIR):
            self.status.text = f"Error: path not found: {BASE_DIR}"
            return
        handler = lambda *args, **kwargs: http.server.SimpleHTTPRequestHandler(
            *args, directory=BASE_DIR, **kwargs
        )
        try:
            self.httpd = ReusableTCPServer(("0.0.0.0", PORT), handler)
            self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
            self.thread.start()
            self.status.text = f"Server on port {PORT}\nAddress: http://{self.ip}:{PORT}"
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
