from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
import threading
import http.server
import socketserver

PORT = 8000
httpd = None

class ServerApp(App):
    def build(self):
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
        global httpd
        if httpd is None:
            handler = http.server.SimpleHTTPRequestHandler
            httpd = socketserver.TCPServer(("0.0.0.0", PORT), handler)
            threading.Thread(target=httpd.serve_forever, daemon=True).start()
            self.status.text = f"Server on port {PORT}"

    def stop_server(self, instance):
        global httpd
        if httpd is not None:
            httpd.shutdown()
            httpd.server_close()
            httpd = None
            self.status.text = "Server is off"

if __name__ == '__main__':
    ServerApp().run()
