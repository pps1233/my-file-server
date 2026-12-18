import os
import threading
import http.server
import socketserver
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label

PORT = 8000
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

class ReusableTCPServer(socketserver.TCPServer):
    allow_reuse_address = True

class ServerApp(App):
    def build(self):
        self.httpd = None
        self.thread = None
        layout = BoxLayout(orientation='vertical', padding=20, spacing=20)

        self.status = Label(text="Server is off")
        layout.add_widget(self.status)

        btn_start = Button(text="Start Server", size_hint=(1, 0.3))
        btn_start.bind(on_press=self.start_server)
        layout.add_widget(btn_start)

        btn_stop = Button(text="Stop Server", size_hint=(1, 0.3))
        btn_stop.bind(on_press=self.stop_server)
        layout.add_widget(btn_stop)

        return layout

    def start_server(self, instance):
        if self.httpd is not None:
            return
        handler = lambda *args, **kwargs: http.server.SimpleHTTPRequestHandler(
            *args, directory=BASE_DIR, **kwargs
        )
        try:
            self.httpd = ReusableTCPServer(("0.0.0.0", PORT), handler)
            self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
            self.thread.start()
            self.status.text = f"Server on port {PORT}"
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
