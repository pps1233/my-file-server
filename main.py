import json
import time
import threading

import requests
import certifi

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.core.text import LabelBase, DEFAULT_FONT
from kivy.metrics import dp

from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView

from kivy.graphics import Color, RoundedRectangle
from kivy.utils import get_color_from_hex


# -----------------------------
# SUPABASE CONFIG
# -----------------------------

SUPABASE_URL = "https://psqxdcmiosvnhnklwucl.supabase.co"

SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InBzcXhkY21pb3N2bmhua2x3dWNsIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTc3NjAxMDEsImV4cCI6MjExMzMzNjEwMX0.JqiQbpgNYGET5Ah3LcDbIbdn_3tZpqVGBmjm7ulVY"


API_URL = SUPABASE_URL + "/rest/v1/messages"

HEADERS = {
    "apikey": SUPABASE_KEY,
    "Authorization": "Bearer " + SUPABASE_KEY,
    "Content-Type": "application/json",
    "Prefer": "return=representation"
}

SSL_VERIFY = certifi.where()


# -----------------------------
# COLORS
# -----------------------------

BG = "#090F1D"
CARD = "#111C30"
INPUT = "#18253B"

BLUE = "#328BFF"
CYAN = "#52D8E8"

GREEN = "#31D69B"
WHITE = "#FFFFFF"
GRAY = "#91A0B8"

MY_BUBBLE = "#123C46"
OTHER_BUBBLE = "#172B49"
SYSTEM_BUBBLE = "#252D40"


# -----------------------------
# PERSIAN FONT
# -----------------------------

try:
    LabelBase.register(
        name="Vazir",
        fn_regular="Vazir.ttf"
    )
    FONT = "Vazir"

except Exception:
    FONT = DEFAULT_FONT


# -----------------------------
# RTL
# -----------------------------

try:
    import arabic_reshaper
    from bidi.algorithm import get_display

    HAS_RTL = True

except Exception:
    HAS_RTL = False


def fa(text):

    if not HAS_RTL:
        return str(text)

    try:
        return get_display(
            arabic_reshaper.reshape(str(text))
        )

    except Exception:
        return str(text)


# -----------------------------
# ROUNDED WIDGET
# -----------------------------

class RoundedBox(BoxLayout):

    def __init__(self, color=CARD, radius=18, **kwargs):

        super().__init__(**kwargs)

        self.bg_color = get_color_from_hex(color)
        self.radius = dp(radius)

        with self.canvas.before:

            Color(*self.bg_color)

            self.rect = RoundedRectangle(
                radius=[self.radius]
            )

        self.bind(
            pos=self.update_rect,
            size=self.update_rect
        )

    def update_rect(self, *args):

        self.rect.pos = self.pos
        self.rect.size = self.size


# -----------------------------
# MESSAGE BUBBLE
# -----------------------------

class MessageBubble(BoxLayout):

    def __init__(
        self,
        text,
        username,
        color,
        is_me=False,
        **kwargs
    ):

        super().__init__(
            orientation="vertical",
            size_hint_y=None,
            padding=(dp(12), dp(9)),
            spacing=dp(5),
            **kwargs
        )

        self.size_hint_x = 0.94

        with self.canvas.before:

            Color(*get_color_from_hex(color))

            self.rect = RoundedRectangle(
                radius=[dp(15)]
            )

        self.bind(
            pos=self.update_rect,
            size=self.update_rect
        )

        name_color = GREEN if is_me else CYAN

        name_label = Label(
            text=fa(username),
            font_name=FONT,
            font_size=dp(11),
            color=get_color_from_hex(name_color),
            size_hint_y=None,
            height=dp(20),
            halign="right",
            valign="middle"
        )

        self.add_widget(name_label)

        self.message_label = Label(
            text=fa(text),
            font_name=FONT,
            font_size=dp(14),
            color=get_color_from_hex(WHITE),
            halign="right",
            valign="middle",
            size_hint_y=None
        )

        self.message_label.bind(
            width=self.update_text_size,
            texture_size=self.update_height
        )

        self.add_widget(self.message_label)

        self.height = dp(65)

    def update_text_size(self, instance, width):

        instance.text_size = (
            max(dp(20), width - dp(4)),
            None
        )

    def update_height(self, instance, size):

        instance.height = size[1] + dp(8)

        self.height = (
            instance.height + dp(35)
        )

    def update_rect(self, *args):

        self.rect.pos = self.pos
        self.rect.size = self.size


# -----------------------------
# MAIN APP
# -----------------------------

class ChatApp(App):

    def build(self):

        Window.clearcolor = get_color_from_hex(BG)

        self.username = "کاربر"

        self.running = False

        self.last_id = 0

        self.seen_ids = set()

        self.root = BoxLayout(
            orientation="vertical",
            padding=dp(15),
            spacing=dp(12)
        )

        self.create_menu()

        return self.root

    # -------------------------
    # MENU
    # -------------------------

    def create_menu(self):

        self.menu = BoxLayout(
            orientation="vertical",
            spacing=dp(16),
            padding=(dp(5), dp(35))
        )

        self.menu.add_widget(
            Label(
                text=fa("همهمه"),
                font_name=FONT,
                font_size=dp(43),
                bold=True,
                color=get_color_from_hex(CYAN),
                size_hint_y=None,
                height=dp(75)
            )
        )

        self.menu.add_widget(
            Label(
                text=fa("دنیایی برای گفت‌وگو"),
                font_name=FONT,
                font_size=dp(15),
                color=get_color_from_hex(GRAY),
                size_hint_y=None,
                height=dp(35)
            )
        )

        self.menu.add_widget(
            Label(
                text=fa("به جمع همهمه خوش آمدید"),
                font_name=FONT,
                font_size=dp(17),
                color=get_color_from_hex(WHITE)
            )
        )

        self.name_input = TextInput(
            hint_text=fa("نام نمایشی خود را وارد کنید"),
            multiline=False,
            font_name=FONT,
            font_size=dp(15),
            size_hint_y=None,
            height=dp(55),
            padding=dp(15),
            background_normal="",
            background_active="",
            background_color=get_color_from_hex(INPUT),
            foreground_color=get_color_from_hex(WHITE),
            cursor_color=get_color_from_hex(CYAN),
            hint_text_color=get_color_from_hex(GRAY),
            base_direction="rtl"
        )

        self.menu.add_widget(self.name_input)

        enter = Button(
            text=fa("ورود به همهمه"),
            font_name=FONT,
            font_size=dp(17),
            size_hint_y=None,
            height=dp(55),
            background_normal="",
            background_color=get_color_from_hex(BLUE),
            color=get_color_from_hex(WHITE)
        )

        enter.bind(on_press=self.enter_chat)

        self.menu.add_widget(enter)

        self.status_label = Label(
            text=fa("آماده ورود"),
            font_name=FONT,
            font_size=dp(12),
            color=get_color_from_hex(GRAY)
        )

        self.menu.add_widget(self.status_label)

        self.root.clear_widgets()
        self.root.add_widget(self.menu)

    # -------------------------
    # CHAT SCREEN
    # -------------------------

    def create_chat(self):

        self.chat = BoxLayout(
            orientation="vertical",
            spacing=dp(10)
        )

        # HEADER

        header = RoundedBox(
            color=CARD,
            size_hint_y=None,
            height=dp(65),
            padding=dp(10),
            spacing=dp(8)
        )

        title = Label(
            text=fa("همهمه"),
            font_name=FONT,
            font_size=dp(23),
            bold=True,
            color=get_color_from_hex(CYAN)
        )

        header.add_widget(title)

        self.connection_label = Label(
            text=fa("در حال اتصال..."),
            font_name=FONT,
            font_size=dp(11),
            color=get_color_from_hex(GRAY)
        )

        header.add_widget(self.connection_label)

        back = Button(
            text=fa("منو"),
            font_name=FONT,
            size_hint_x=None,
            width=dp(65),
            background_normal="",
            background_color=get_color_from_hex(INPUT)
        )

        back.bind(on_press=self.back_to_menu)

        header.add_widget(back)

        self.chat.add_widget(header)

        # MESSAGE AREA

        self.scroll = ScrollView(
            size_hint=(1, 1),
            do_scroll_x=False
        )

        self.messages = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            spacing=dp(10),
            padding=(dp(5), dp(10))
        )

        self.messages.bind(
            minimum_height=self.messages.setter("height")
        )

        self.scroll.add_widget(self.messages)

        self.chat.add_widget(self.scroll)

        # INPUT AREA

        footer = RoundedBox(
            color=CARD,
            size_hint_y=None,
            height=dp(68),
            padding=dp(7),
            spacing=dp(8)
        )

        self.msg_input = TextInput(
            hint_text=fa("پیام خود را بنویسید..."),
            multiline=False,
            font_name=FONT,
            font_size=dp(14),
            background_normal="",
            background_active="",
            background_color=get_color_from_hex(INPUT),
            foreground_color=get_color_from_hex(WHITE),
            cursor_color=get_color_from_hex(CYAN),
            hint_text_color=get_color_from_hex(GRAY),
            base_direction="rtl"
        )

        footer.add_widget(self.msg_input)

        send = Button(
            text=fa("ارسال"),
            font_name=FONT,
            font_size=dp(14),
            size_hint_x=None,
            width=dp(80),
            background_normal="",
            background_color=get_color_from_hex(BLUE)
        )

        send.bind(on_press=self.send_message)

        self.msg_input.bind(
            on_text_validate=self.send_message
        )

        footer.add_widget(send)

        self.chat.add_widget(footer)

        self.root.clear_widgets()

        self.root.add_widget(self.chat)

    # -------------------------
    # ENTER
    # -------------------------

    def enter_chat(self, instance):

        name = self.name_input.text.strip()

        if not name:

            self.status_label.text = fa(
                "لطفاً نام خود را وارد کنید"
            )

            return

        self.username = name

        self.running = True

        self.last_id = 0

        self.seen_ids.clear()

        self.create_chat()

        self.add_system_message(
            "به همهمه خوش آمدید!"
        )

        threading.Thread(
            target=self._poll_loop,
            daemon=True
        ).start()

    # -------------------------
    # ADD MESSAGE
    # -------------------------

    def add_message(self, username, text, is_me=False):

        color = MY_BUBBLE if is_me else OTHER_BUBBLE

        bubble = MessageBubble(
            text=text,
            username=username,
            color=color,
            is_me=is_me
        )

        self.messages.add_widget(bubble)

        Clock.schedule_once(
            lambda dt: setattr(
                self.scroll,
                "scroll_y",
                0
            ),
            0.15
        )

    def add_system_message(self, text):

        label = Label(
            text=fa(text),
            font_name=FONT,
            font_size=dp(11),
            color=get_color_from_hex(GRAY),
            size_hint_y=None,
            height=dp(35)
        )

        self.messages.add_widget(label)

    # -------------------------
    # CONNECTION STATUS
    # -------------------------

    def set_status(self, text, color=GRAY):

        def update(dt):

            if hasattr(self, "connection_label"):

                self.connection_label.text = fa(text)

                self.connection_label.color = (
                    get_color_from_hex(color)
                )

        Clock.schedule_once(update, 0)

    # -------------------------
    # SEND MESSAGE
    # -------------------------

    def send_message(self, instance):

        msg = self.msg_input.text.strip()

        if not msg:
            return

        self.msg_input.text = ""

        threading.Thread(
            target=self._send_request,
            args=(msg,),
            daemon=True
        ).start()

    def _send_request(self, msg):

        try:

            body = {
                "user": self.username,
                "text": msg,
                "ts": time.time()
            }

            response = requests.post(
                API_URL,
                headers=HEADERS,
                json=body,
                timeout=(8, 15),
                verify=SSL_VERIFY
            )

            response.raise_for_status()

            data = response.json()

            if data:

                item = data[0]

                item_id = item.get("id")

                if item_id is not None:

                    self.last_id = max(
                        self.last_id,
                        int(item_id)
                    )

                    self.seen_ids.add(int(item_id))

                Clock.schedule_once(
                    lambda dt: self.add_message(
                        self.username,
                        msg,
                        True
                    ),
                    0
                )

            self.set_status(
                "متصل",
                GREEN
            )

        except Exception as e:

            error = str(e)

            Clock.schedule_once(
                lambda dt: self.add_system_message(
                    "خطای ارسال: " + error
                ),
                0
            )

            self.set_status(
                "خطا در اتصال",
                "#FF7777"
            )

    # -------------------------
    # RECEIVE MESSAGES
    # -------------------------

    def _poll_loop(self):

        while self.running:

            try:

                if self.last_id == 0:

                    params = {
                        "select": "id,user,text,ts",
                        "order": "id.desc",
                        "limit": "100"
                    }

                else:

                    params = {
                        "select": "id,user,text,ts",
                        "id": "gt." + str(self.last_id),
                        "order": "id.asc",
                        "limit": "100"
                    }

                response = requests.get(
                    API_URL,
                    headers=HEADERS,
                    params=params,
                    timeout=(8, 15),
                    verify=SSL_VERIFY
                )

                response.raise_for_status()

                data = response.json()

                if self.last_id == 0:

                    data.reverse()

                for item in data:

                    if not self.running:
                        break

                    item_id = int(item["id"])

                    if item_id in self.seen_ids:
                        continue

                    self.seen_ids.add(item_id)

                    self.last_id = max(
                        self.last_id,
                        item_id
                    )

                    username = item.get(
                        "user",
                        "کاربر"
                    )

                    text = item.get(
                        "text",
                        ""
                    )

                    if username == self.username:

                        continue

                    Clock.schedule_once(
                        lambda dt,
                        u=username,
                        t=text: self.add_message(
                            u,
                            t,
                            False
                        ),
                        0
                    )

                self.set_status(
                    "متصل به سرور",
                    GREEN
                )

            except Exception as e:

                error = str(e)

                self.set_status(
                    "عدم اتصال",
                    "#FF7777"
                )

                Clock.schedule_once(
                    lambda dt, err=error:
                    self.add_system_message(
                        "مشکل ارتباط: " + err
                    ),
                    0
                )

            for _ in range(30):

                if not self.running:
                    break

                time.sleep(0.1)

    # -------------------------
    # BACK TO MENU
    # -------------------------

    def back_to_menu(self, instance):

        self.running = False

        self.create_menu()

    def on_stop(self):

        self.running = False


# -----------------------------
# RUN
# -----------------------------

if __name__ == "__main__":

    ChatApp().run()
