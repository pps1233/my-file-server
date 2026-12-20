import os
import socket
import threading
from kivy.app import App
from kivy.core.text import LabelBase, DEFAULT_FONT
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.core.window import Window
from kivy.core.audio import SoundLoader
from kivy.clock import Clock
from kivy.graphics import Color, RoundedRectangle
from kivy.utils import platform

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    HAS_RTL = True
except Exception:
    HAS_RTL = False

if platform == 'android':
    from android.permissions import request_permissions, Permission

PORT = 5000
SOUND_FILE = "notify.wav"

try:
    LabelBase.register(name='Vazir', fn_regular='Vazir.ttf')
    FONT = 'Vazir'
except Exception:
    FONT = DEFAULT_FONT

def fa(text):
    if not HAS_RTL:
        return text
    try:
        reshaped = arabic_reshaper.reshape(text)
        return get_display(reshaped)
    except Exception:
        return text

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

class BubbleLabel(Label):
    def __init__(self, **kwargs):
        self.bg_color = kwargs.pop('bg_color', (0.12, 0.14, 0.2, 1))
        super().__init__(**kwargs)
        with self.canvas.before:
            Color(*self.bg_color)
            self.rect = RoundedRectangle(radius=[14])
        self.bind(pos=self.update_rect, size=self.update_rect)
        self.bind(size=lambda *a: setattr(self, 'text_size', (self.width - 20, None)))

    def update_rect(self, *args):
        self.rect.pos = (self.x + 5, self.y)
        self.rect.size = (self.width - 10, self.height)

class ChatApp(App):
    def build(self):
        Window.clearcolor = (0.05, 0.06, 0.09, 1)
        self.conn = None
        self.server_socket = None
        self.running = True
        self.username = "کاربر"
        self.sound = None

        if os.path.exists(SOUND_FILE):
            try:
                self.sound = SoundLoader.load(SOUND_FILE)
            except Exception:
                self.sound = None

        if platform == 'android':
            request_permissions([Permission.INTERNET])

        self.root_layout = BoxLayout(orientation='vertical', padding=15, spacing=12)

        # ---------- منوی اولیه ----------
        self.menu = BoxLayout(orientation='vertical', spacing=12)

        title = Label(text=fa("همهمه"), font_size='40sp', bold=True, color=(0.6, 0.9, 1, 1), font_name=FONT)
        self.menu.add_widget(title)

        subtitle = Label(text=fa("شبکه چت محلی بدون اینترنت"), font_size='14sp', color=(0.6, 0.6, 0.7, 1), font_name=FONT)
        self.menu.add_widget(subtitle)

        self.name_input = TextInput(
            hint_text=fa("نام شما (مثلاً علی)"), multiline=False,
            size_hint=(1, 0.1), font_size='16sp', font_name=FONT,
            background_color=(0.12, 0.14, 0.2, 1), foreground_color=(1, 1, 1, 1),
            cursor_color=(0.6, 0.9, 1, 1)
        )
        self.menu.add_widget(self.name_input)

        self.ip_label = Label(text=fa(f"آی‌پی شما: {get_ip()}"), font_size='15sp', color=(0.7, 0.8, 1, 1), font_name=FONT)
        self.menu.add_widget(self.ip_label)

        btn_server = Button(
            text=fa("شروع سرور"), size_hint=(1, 0.15), font_size='18sp', font_name=FONT,
            background_color=(0.1, 0.5, 0.3, 1), color=(1, 1, 1, 1)
        )
        btn_server.bind(on_press=self.start_server)
        self.menu.add_widget(btn_server)

        self.ip_input = TextInput(
            hint_text=fa("آی‌پی سرور (مثلاً 192.168.1.10)"), multiline=False,
            size_hint=(1, 0.1), font_size='16sp', font_name=FONT,
            background_color=(0.12, 0.14, 0.2, 1), foreground_color=(1, 1, 1, 1),
            cursor_color=(0.6, 0.9, 1, 1)
        )
        self.menu.add_widget(self.ip_input)

        btn_client = Button(
            text=fa("اتصال به‌عنوان کلاینت"), size_hint=(1, 0.15), font_size='18sp', font_name=FONT,
            background_color=(0.1, 0.3, 0.6, 1), color=(1, 1, 1, 1)
        )
        btn_client.bind(on_press=self.join_client)
        self.menu.add_widget(btn_client)

        btn_help = Button(
            text=fa("راهنما"), size_hint=(1, 0.1), font_size='16sp', font_name=FONT,
            background_color=(0.25, 0.25, 0.35, 1), color=(1, 1, 1, 1)
        )
        btn_help.bind(on_press=self.show_help)
        self.menu.add_widget(btn_help)

        self.status_label = Label(text=fa("یک حالت را انتخاب کنید"), font_size='13sp', color=(0.7, 0.7, 0.8, 1), font_name=FONT)
        self.menu.add_widget(self.status_label)

        self.root_layout.add_widget(self.menu)

        # ---------- صفحه چت ----------
        self.chat_box = BoxLayout(orientation='vertical', spacing=10)

        top_bar = BoxLayout(size_hint=(1, 0.1), spacing=10)
        btn_back = Button(text=fa("منو"), size_hint=(0.25, 1), font_size='14sp', font_name=FONT,
                          background_color=(0.2, 0.2, 0.3, 1), color=(1, 1, 1, 1))
        btn_back.bind(on_press=self.back_to_menu)
        top_bar.add_widget(btn_back)

        header = Label(text=fa("همهمه — چت زنده"), font_size='18sp', bold=True,
                       color=(0.6, 0.9, 1, 1), font_name=FONT)
        top_bar.add_widget(header)
        self.chat_box.add_widget(top_bar)

        self.scroll = ScrollView(size_hint=(1, 0.68))
        self.messages = BoxLayout(orientation='vertical', size_hint_y=None, spacing=8, padding=(5, 5))
        self.messages.bind(minimum_height=self.messages.setter('height'))
        self.scroll.add_widget(self.messages)
        self.chat_box.add_widget(self.scroll)

        input_row = BoxLayout(size_hint=(1, 0.12), spacing=10)
        self.msg_input = TextInput(
            hint_text=fa("پیام خود را بنویسید..."), multiline=False, size_hint=(0.75, 1),
            font_size='16sp', font_name=FONT, background_color=(0.12, 0.14, 0.2, 1),
            foreground_color=(1, 1, 1, 1), cursor_color=(0.6, 0.9, 1, 1)
        )
        input_row.add_widget(self.msg_input)
        btn_send = Button(
            text=fa("ارسال"), size_hint=(0.25, 1), font_size='16sp', font_name=FONT,
            background_color=(0.1, 0.4, 0.7, 1), color=(1, 1, 1, 1)
        )
        btn_send.bind(on_press=self.send_message)
        input_row.add_widget(btn_send)
        self.chat_box.add_widget(input_row)

        # ---------- صفحه راهنما ----------
        self.help_box = BoxLayout(orientation='vertical', spacing=12, padding=10)
        help_title = Label(text=fa("راهنمای استفاده"), font_size='24sp', bold=True, color=(0.6, 0.9, 1, 1), font_name=FONT, size_hint=(1, 0.15))
        self.help_box.add_widget(help_title)

        help_text = (
            "1. یکی از گوشی‌ها سرور را روشن می‌کند.\n"
            "2. آی‌پی نمایش‌داده‌شده را به گوشی دوم می‌دهید.\n"
            "3. گوشی دوم به‌عنوان کلاینت وصل می‌شود.\n"
            "4. هر دو می‌توانند پیام بفرستند.\n"
            "5. برای خروج به منو دکمه «منو» را بزنید."
        )
        help_lbl = Label(text=fa(help_text), font_size='14sp', color=(1, 1, 1, 1), font_name=FONT,
                         halign='right', valign='top', size_hint=(1, 0.75))
        help_lbl.bind(size=lambda *a: setattr(help_lbl, 'text_size', (help_lbl.width, None)))
        self.help_box.add_widget(help_lbl)

        btn_back_help = Button(text=fa("بازگشت"), size_hint=(1, 0.15), font_size='16sp', font_name=FONT,
                               background_color=(0.2, 0.2, 0.3, 1), color=(1, 1, 1, 1))
        btn_back_help.bind(on_press=self.back_to_menu)
        self.help_box.add_widget(btn_back_help)

        return self.root_layout

    def play_sound(self):
        if self.sound:
            try:
                self.sound.stop()
                self.sound.play()
            except Exception:
                pass

    def add_message(self, text, is_me=False, is_system=False):
        if is_system:
            color = (0.6, 0.6, 0.7, 1)
            bg = (0.12, 0.13, 0.18, 1)
        elif is_me:
            color = (0.3, 1, 0.5, 1)
            bg = (0.1, 0.25, 0.18, 1)
        else:
            color = (0.5, 0.8, 1, 1)
            bg = (0.1, 0.18, 0.3, 1)

        lbl = BubbleLabel(
            text=fa(text), size_hint_y=None, height=50, halign='right', valign='middle',
            color=color, bg_color=bg, font_name=FONT
        )
        self.messages.add_widget(lbl)
        Clock.schedule_once(lambda dt: setattr(self.scroll, 'scroll_y', 0), 0.1)

    def show_chat(self):
        self.root_layout.clear_widgets()
        self.root_layout.add_widget(self.chat_box)

    def show_help(self, instance):
        self.root_layout.clear_widgets()
        self.root_layout.add_widget(self.help_box)

    def back_to_menu(self, instance):
        self.root_layout.clear_widgets()
        self.root_layout.add_widget(self.menu)

    def start_server(self, instance):
        self.username = self.name_input.text.strip() or "میزبان"
        self.status_label.text = fa("در حال راه‌اندازی سرور...")
        threading.Thread(target=self._server_loop, daemon=True).start()

    def _server_loop(self):
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind(("0.0.0.0", PORT))
            self.server_socket.listen(1)
            Clock.schedule_once(lambda dt: self.show_chat(), 0)
            Clock.schedule_once(lambda dt: self.add_message(f"[سیستم] منتظر اتصال روی پورت {PORT}...", is_system=True), 0)
            conn, addr = self.server_socket.accept()
            self.conn = conn
            Clock.schedule_once(lambda dt: self.add_message(f"[سیستم] متصل شد: {addr[0]}", is_system=True), 0)
            threading.Thread(target=self._receive_loop, daemon=True).start()
        except Exception as e:
            Clock.schedule_once(lambda dt: setattr(self.status_label, 'text', fa(f"خطای سرور: {e}")), 0)

    def join_client(self, instance):
        ip = self.ip_input.text.strip()
        self.username = self.name_input.text.strip() or "کاربر"
        if not ip:
            self.status_label.text = fa("ابتدا آی‌پی سرور را وارد کنید")
            return
        self.status_label.text = fa(f"در حال اتصال به {ip}...")
        threading.Thread(target=self._client_loop, args=(ip,), daemon=True).start()

    def _client_loop(self, ip):
        try:
            self.conn = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.conn.connect((ip, PORT))
            Clock.schedule_once(lambda dt: self.show_chat(), 0)
            Clock.schedule_once(lambda dt: self.add_message(f"[سیستم] به {ip} متصل شد", is_system=True), 0)
            threading.Thread(target=self._receive_loop, daemon=True).start()
        except Exception as e:
            Clock.schedule_once(lambda dt: setattr(self.status_label, 'text', fa(f"خطای اتصال: {e}")), 0)

    def _receive_loop(self):
        while self.running:
            try:
                data = self.conn.recv(1024)
                if not data:
                    Clock.schedule_once(lambda dt: self.add_message("[سیستم] ارتباط قطع شد", is_system=True), 0)
                    break
                msg = data.decode('utf-8')
                Clock.schedule_once(lambda dt, m=msg: self._on_receive(m), 0)
            except Exception:
                break

    def _on_receive(self, msg):
        self.add_message(msg, is_me=False)
        self.play_sound()

    def send_message(self, instance):
        msg = self.msg_input.text.strip()
        if not msg or not self.conn:
            return
        full = f"{self.username}: {msg}"
        try:
            self.conn.sendall(full.encode('utf-8'))
            self.add_message(f"من ({self.username}): {msg}", is_me=True)
            self.msg_input.text = ""
        except Exception as e:
            self.add_message(f"[سیستم] خطای ارسال: {e}", is_system=True)

if __name__ == '__main__':
    ChatApp().run()
