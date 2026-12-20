import socket
import threading
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.core.window import Window
from kivy.clock import Clock

PORT = 5000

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

class ChatApp(App):
    def build(self):
        Window.clearcolor = (0.08, 0.09, 0.13, 1)
        self.conn = None
        self.server_socket = None
        self.running = True

        self.root_layout = BoxLayout(orientation='vertical', padding=15, spacing=10)

        # منوی اولیه
        self.menu = BoxLayout(orientation='vertical', spacing=15)
        self.menu.add_widget(Label(text="همهمه", font_size='30sp', color=(1, 1, 1, 1)))
        self.ip_label = Label(text=f"آی‌پی شما: {get_ip()}", font_size='16sp', color=(0.8, 0.8, 1, 1))
        self.menu.add_widget(self.ip_label)

        btn_server = Button(text="شروع سرور", size_hint=(1, 0.25), font_size='18sp')
        btn_server.bind(on_press=self.start_server)
        self.menu.add_widget(btn_server)

        self.ip_input = TextInput(
            hint_text="آی‌پی سرور (مثلاً 192.168.1.10)",
            multiline=False, size_hint=(1, 0.15), font_size='16sp'
        )
        self.menu.add_widget(self.ip_input)

        btn_client = Button(text="اتصال به‌عنوان کلاینت", size_hint=(1, 0.25), font_size='18sp')
        btn_client.bind(on_press=self.join_client)
        self.menu.add_widget(btn_client)

        self.status_label = Label(text="یک حالت را انتخاب کنید", font_size='14sp', color=(0.9, 0.9, 0.9, 1))
        self.menu.add_widget(self.status_label)

        self.root_layout.add_widget(self.menu)

        # صفحه چت
        self.chat_box = BoxLayout(orientation='vertical', spacing=10)
        self.scroll = ScrollView(size_hint=(1, 0.8))
        self.messages = BoxLayout(orientation='vertical', size_hint_y=None, spacing=5)
        self.messages.bind(minimum_height=self.messages.setter('height'))
        self.scroll.add_widget(self.messages)
        self.chat_box.add_widget(self.scroll)

        input_row = BoxLayout(size_hint=(1, 0.2), spacing=10)
        self.msg_input = TextInput(hint_text="پیام خود را بنویسید...", multiline=False, size_hint=(0.75, 1), font_size='16sp')
        input_row.add_widget(self.msg_input)
        btn_send = Button(text="ارسال", size_hint=(0.25, 1), font_size='16sp')
        btn_send.bind(on_press=self.send_message)
        input_row.add_widget(btn_send)
        self.chat_box.add_widget(input_row)

        return self.root_layout

    def add_message(self, text):
        lbl = Label(text=text, size_hint_y=None, height=45, halign='right', valign='middle', color=(1, 1, 1, 1))
        lbl.bind(size=lambda *a: setattr(lbl, 'text_size', (lbl.width, None)))
        self.messages.add_widget(lbl)
        Clock.schedule_once(lambda dt: setattr(self.scroll, 'scroll_y', 0), 0.1)

    def show_chat(self):
        self.root_layout.clear_widgets()
        self.root_layout.add_widget(self.chat_box)

    def start_server(self, instance):
        self.status_label.text = "در حال راه‌اندازی سرور..."
        threading.Thread(target=self._server_loop, daemon=True).start()

    def _server_loop(self):
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind(("0.0.0.0", PORT))
            self.server_socket.listen(1)
            Clock.schedule_once(lambda dt: self.show_chat(), 0)
            Clock.schedule_once(lambda dt: self.add_message(f"[سیستم] منتظر اتصال روی پورت {PORT}..."), 0)
            conn, addr = self.server_socket.accept()
            self.conn = conn
            Clock.schedule_once(lambda dt: self.add_message(f"[سیستم] متصل شد: {addr[0]}"), 0)
            threading.Thread(target=self._receive_loop, daemon=True).start()
        except Exception as e:
            Clock.schedule_once(lambda dt: setattr(self.status_label, 'text', f"خطای سرور: {e}"), 0)

    def join_client(self, instance):
        ip = self.ip_input.text.strip()
        if not ip:
            self.status_label.text = "ابتدا آی‌پی سرور را وارد کنید"
            return
        self.status_label.text = f"در حال اتصال به {ip}..."
        threading.Thread(target=self._client_loop, args=(ip,), daemon=True).start()

    def _client_loop(self, ip):
        try:
            self.conn = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.conn.connect((ip, PORT))
            Clock.schedule_once(lambda dt: self.show_chat(), 0)
            Clock.schedule_once(lambda dt: self.add_message(f"[سیستم] به {ip} متصل شد"), 0)
            threading.Thread(target=self._receive_loop, daemon=True).start()
        except Exception as e:
            Clock.schedule_once(lambda dt: setattr(self.status_label, 'text', f"خطای اتصال: {e}"), 0)

    def _receive_loop(self):
        while self.running:
            try:
                data = self.conn.recv(1024)
                if not data:
                    Clock.schedule_once(lambda dt: self.add_message("[سیستم] ارتباط قطع شد"), 0)
                    break
                msg = data.decode('utf-8')
                Clock.schedule_once(lambda dt, m=msg: self.add_message(f"دیگری: {m}"), 0)
            except Exception:
                break

    def send_message(self, instance):
        msg = self.msg_input.text.strip()
        if not msg or not self.conn:
            return
        try:
            self.conn.sendall(msg.encode('utf-8'))
            self.add_message(f"من: {msg}")
            self.msg_input.text = ""
        except Exception as e:
            self.add_message(f"[سیستم] خطای ارسال: {e}")

if __name__ == '__main__':
    ChatApp().run()
