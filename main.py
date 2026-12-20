import os
import json
import time
import ssl
import threading
import urllib.request
from kivy.app import App
from kivy.core.text import LabelBase, DEFAULT_FONT
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.core.window import Window
from kivy.clock import Clock
from kivy.graphics import Color, RoundedRectangle

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    HAS_RTL = True
except Exception:
    HAS_RTL = False

SUPABASE_URL = "https://psqxdcmiosvnhnklwucl.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InBzcXhkY21pb3N2bmhua2x3dWNsIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTc3NjAxMDEsImV4cCI6MjExMzMzNjEwMX0.JqiQbpgNYGET5Ah3LcDbIbdn_3tZpqVGBmjm7ulVY"

SSL_CONTEXT = ssl._create_unverified_context()

try:
    LabelBase.register(name='Vazir', fn_regular='Vazir.ttf')
    FONT = 'Vazir'
except Exception:
    FONT = DEFAULT_FONT

def fa(text):
    if not HAS_RTL:
        return text
    try:
        return get_display(arabic_reshaper.reshape(text))
    except Exception:
        return text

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
        self.username = "کاربر"
        self.last_ts = 0
        self.running = True
        self.root_layout = BoxLayout(orientation='vertical', padding=15, spacing=12)

        self.menu = BoxLayout(orientation='vertical', spacing=14)
        self.menu.add_widget(Label(text=fa("همهمه"), font_size='40sp', bold=True,
                                   color=(0.6, 0.9, 1, 1), font_name=FONT))
        self.menu.add_widget(Label(text=fa("چت اینترنتی چندنفره"), font_size='14sp',
                                   color=(0.6, 0.6, 0.7, 1), font_name=FONT))

        self.name_input = TextInput(
            hint_text=fa("نام شما"), multiline=False, size_hint=(1, 0.12),
            font_size='16sp', font_name=FONT,
            background_color=(0.12, 0.14, 0.2, 1), foreground_color=(1, 1, 1, 1),
            cursor_color=(0.6, 0.9, 1, 1), base_direction='rtl'
        )
        self.menu.add_widget(self.name_input)

        btn_enter = Button(text=fa("ورود به چت"), size_hint=(1, 0.18), font_size='18sp',
                           font_name=FONT, background_color=(0.1, 0.5, 0.3, 1), color=(1, 1, 1, 1))
        btn_enter.bind(on_press=self.enter_chat)
        self.menu.add_widget(btn_enter)

        self.status_label = Label(text=fa("نام خود را وارد کنید"), font_size='13sp',
                                  color=(0.7, 0.7, 0.8, 1), font_name=FONT)
        self.menu.add_widget(self.status_label)

        self.root_layout.add_widget(self.menu)

        self.chat_box = BoxLayout(orientation='vertical', spacing=10)
        top = BoxLayout(size_hint=(1, 0.1), spacing=10)
        btn_back = Button(text=fa("منو"), size_hint=(0.25, 1), font_size='14sp',
                          font_name=FONT, background_color=(0.2, 0.2, 0.3, 1), color=(1, 1, 1, 1))
        btn_back.bind(on_press=self.back_to_menu)
        top.add_widget(btn_back)
        top.add_widget(Label(text=fa("همهمه — چت زنده"), font_size='18sp', bold=True,
                             color=(0.6, 0.9, 1, 1), font_name=FONT))
        self.chat_box.add_widget(top)

        self.scroll = ScrollView(size_hint=(1, 0.68))
        self.messages = BoxLayout(orientation='vertical', size_hint_y=None, spacing=8, padding=(5, 5))
        self.messages.bind(minimum_height=self.messages.setter('height'))
        self.scroll.add_widget(self.messages)
        self.chat_box.add_widget(self.scroll)

        input_row = BoxLayout(size_hint=(1, 0.12), spacing=10)
        self.msg_input = TextInput(
            hint_text=fa("پیام..."), multiline=False, size_hint=(0.75, 1),
            font_size='16sp', font_name=FONT,
            background_color=(0.12, 0.14, 0.2, 1), foreground_color=(1, 1, 1, 1),
            cursor_color=(0.6, 0.9, 1, 1), base_direction='rtl'
        )
        input_row.add_widget(self.msg_input)
        btn_send = Button(text=fa("ارسال"), size_hint=(0.25, 1), font_size='16sp',
                          font_name=FONT, background_color=(0.1, 0.4, 0.7, 1), color=(1, 1, 1, 1))
        btn_send.bind(on_press=self.send_message)
        input_row.add_widget(btn_send)
        self.chat_box.add_widget(input_row)

        return self.root_layout

    def enter_chat(self, instance):
        name = self.name_input.text.strip()
        if not name:
            self.status_label.text = fa("لطفاً نام خود را وارد کنید")
            return
        self.username = name
        self.root_layout.clear_widgets()
        self.root_layout.add_widget(self.chat_box)
        threading.Thread(target=self._poll_loop, daemon=True).start()

    def back_to_menu(self, instance):
        self.running = False
        self.root_layout.clear_widgets()
        self.root_layout.add_widget(self.menu)

    def add_message(self, text, is_me=False, is_system=False):
        if is_system:
            color, bg = (0.6, 0.6, 0.7, 1), (0.12, 0.13, 0.18, 1)
        elif is_me:
            color, bg = (0.3, 1, 0.5, 1), (0.1, 0.25, 0.18, 1)
        else:
            color, bg = (0.5, 0.8, 1, 1), (0.1, 0.18, 0.3, 1)
        lbl = BubbleLabel(text=fa(text), size_hint_y=None, height=50, halign='right',
                          valign='middle', color=color, bg_color=bg, font_name=FONT)
        self.messages.add_widget(lbl)
        Clock.schedule_once(lambda dt: setattr(self.scroll, 'scroll_y', 0), 0.1)

    def send_message(self, instance):
        msg = self.msg_input.text.strip()
        if not msg:
            return
        url = f"{SUPABASE_URL}/rest/v1/messages"
        body = json.dumps({"user": self.username, "text": msg, "ts": time.time()}).encode('utf-8')
        headers = {
            "apikey": SUPABASE_KEY,
            "Authorization": f"Bearer {SUPABASE_KEY}",
            "Content-Type": "application/json",
            "Prefer": "return=minimal"
        }
        try:
            req = urllib.request.Request(url, data=body, headers=headers, method="POST")
            urllib.request.urlopen(req, timeout=10, context=SSL_CONTEXT)
            self.add_message(f"من ({self.username}): {msg}", is_me=True)
            self.msg_input.text = ""
        except Exception as e:
            self.add_message(f"[سیستم] خطای ارسال: {e}", is_system=True)

    def _poll_loop(self):
        while self.running:
            try:
                url = f"{SUPABASE_URL}/rest/v1/messages?select=*&order=ts.asc"
                headers = {
                    "apikey": SUPABASE_KEY,
                    "Authorization": f"Bearer {SUPABASE_KEY}"
                }
                req = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(req, timeout=10, context=SSL_CONTEXT) as resp:
                    data = json.loads(resp.read().decode('utf-8'))
                if data:
                    for item in data:
                        ts = item.get("ts", 0)
                        if ts > self.last_ts:
                            self.last_ts = ts
                            user = item.get("user", "?")
                            text = item.get("text", "")
                            if user != self.username:
                                Clock.schedule_once(
                                    lambda dt, u=user, t=text: self.add_message(f"{u}: {t}", is_me=False), 0
                                )
            except Exception:
                pass
            time.sleep(3)

if __name__ == '__main__':
    ChatApp().run()
