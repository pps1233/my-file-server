import time
import threading
import requests
import certifi

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.core.text import LabelBase, DEFAULT_FONT
from kivy.metrics import dp
from kivy.storage.jsonstore import JsonStore

from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView

from kivy.graphics import Color, RoundedRectangle
from kivy.utils import get_color_from_hex


SUPABASE_URL = "https://psqxdcmiosvnhnklwucl.supabase.co"

SUPABASE_KEY = "sb_publishable_XnCyxjR9kbMs_RmNBbfQ4Q_SaLl6P2C"

API_URL = SUPABASE_URL + "/rest/v1/messages"

AUTH_URL = SUPABASE_URL + "/auth/v1"

SSL_VERIFY = certifi.where()

BASE_HEADERS = {
    "apikey": SUPABASE_KEY,
    "Content-Type": "application/json",
    "Accept": "application/json"
}


BG = "#080F1D"
CARD = "#111D32"
INPUT = "#1A2941"

BLUE = "#348BFF"
CYAN = "#51D9E8"
GREEN = "#35D69A"

WHITE = "#FFFFFF"
GRAY = "#9AAAC0"
RED = "#FF707A"

MY_COLOR = "#123E45"
OTHER_COLOR = "#172B49"


try:
    LabelBase.register(
        name="Vazir",
        fn_regular="Vazir.ttf"
    )
    FONT = "Vazir"

except Exception:
    FONT = DEFAULT_FONT


try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    HAS_RTL = True

except Exception:
    HAS_RTL = False


def fa(text):

    text = str(text)

    if not HAS_RTL:
        return text

    try:
        return get_display(
            arabic_reshaper.reshape(text)
        )

    except Exception:
        return text


class RoundedBox(BoxLayout):

    def __init__(self, color=CARD, radius=18, **kwargs):

        super().__init__(**kwargs)

        with self.canvas.before:

            Color(*get_color_from_hex(color))

            self.rect = RoundedRectangle(
                radius=[dp(radius)]
            )

        self.bind(
            pos=self.update_rect,
            size=self.update_rect
        )

    def update_rect(self, *args):

        self.rect.pos = self.pos
        self.rect.size = self.size


class MessageBubble(BoxLayout):

    def __init__(
        self,
        app,
        item_id,
        username,
        message,
        is_me=False,
        **kwargs
    ):

        super().__init__(
            orientation="vertical",
            size_hint_y=None,
            padding=(dp(12), dp(8)),
            spacing=dp(5),
            **kwargs
        )

        self.app = app
        self.item_id = item_id

        self.size_hint_x = 0.94

        bubble_color = MY_COLOR if is_me else OTHER_COLOR

        with self.canvas.before:

            Color(*get_color_from_hex(bubble_color))

            self.rect = RoundedRectangle(
                radius=[dp(15)]
            )

        self.bind(
            pos=self.update_rect,
            size=self.update_rect
        )

        name = Label(
            text=fa(username),
            font_name=FONT,
            font_size=dp(11),
            color=get_color_from_hex(
                GREEN if is_me else CYAN
            ),
            size_hint_y=None,
            height=dp(22),
            halign="right",
            valign="middle"
        )

        self.add_widget(name)

        self.message_label = Label(
            text=fa(message),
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

        if is_me:

            delete = Button(
                text=fa("حذف پیام"),
                font_name=FONT,
                font_size=dp(10),
                size_hint=(None, None),
                size=(dp(75), dp(30)),
                background_normal="",
                background_color=get_color_from_hex(RED)
            )

            delete.bind(
                on_press=self.delete_message
            )

            self.add_widget(delete)

        self.height = dp(65)

    def update_text_size(self, instance, width):

        instance.text_size = (
            max(dp(30), width - dp(5)),
            None
        )

    def update_height(self, instance, size):

        instance.height = size[1] + dp(10)

        extra = dp(32)

        if len(self.children) > 2:
            extra += dp(35)

        self.height = instance.height + extra

    def update_rect(self, *args):

        self.rect.pos = self.pos
        self.rect.size = self.size

    def delete_message(self, instance):

        self.app.delete_message(
            self.item_id,
            self
        )class ChatApp(App):

    def build(self):

        Window.clearcolor = get_color_from_hex(BG)

        self.username = "کاربر"

        self.user_id = None

        self.access_token = None
        self.refresh_token = None

        self.running = False

        self.last_id = 0

        self.seen_ids = set()

        self.store = JsonStore("session.json")

        self.root = BoxLayout(
            orientation="vertical",
            padding=dp(15),
            spacing=dp(12)
        )

        self.create_menu()

        return self.root

    def authenticate(self):

        if self.store.exists("session"):

            old = self.store.get("session")

            refresh = old.get("refresh_token")

            if refresh:

                try:

                    response = requests.post(
                        AUTH_URL + "/token?grant_type=refresh_token",
                        headers=BASE_HEADERS,
                        json={"refresh_token": refresh},
                        timeout=(10, 20),
                        verify=SSL_VERIFY
                    )

                    response.raise_for_status()

                    data = response.json()

                    self.save_session(data)

                    return True

                except Exception:
                    pass

        response = requests.post(
            AUTH_URL + "/signup",
            headers=BASE_HEADERS,
            json={},
            timeout=(10, 20),
            verify=SSL_VERIFY
        )

        response.raise_for_status()

        data = response.json()

        if not data.get("access_token"):
            raise Exception("ورود ناشناس انجام نشد")

        self.save_session(data)

        return True

    def save_session(self, data):

        self.access_token = data["access_token"]

        self.refresh_token = data["refresh_token"]

        self.user_id = data["user"]["id"]

        self.store.put(
            "session",
            access_token=self.access_token,
            refresh_token=self.refresh_token,
            user_id=self.user_id
        )

    def auth_headers(self):

        headers = dict(BASE_HEADERS)

        headers["Authorization"] = (
            "Bearer " + self.access_token
        )

        return headers

    def create_menu(self):

        self.menu = BoxLayout(
            orientation="vertical",
            spacing=dp(15),
            padding=(dp(5), dp(35))
        )

        self.menu.add_widget(
            Label(
                text=fa("همهمه"),
                font_name=FONT,
                font_size=dp(44),
                bold=True,
                color=get_color_from_hex(CYAN),
                size_hint_y=None,
                height=dp(80)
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

        self.name_input = TextInput(
            hint_text=fa("نام نمایشی شما"),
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
            hint_text_color=get_color_from_hex(GRAY),
            cursor_color=get_color_from_hex(CYAN),
            base_direction="rtl"
        )

        self.menu.add_widget(self.name_input)

        enter = Button(
            text=fa("ورود به همهمه"),
            font_name=FONT,
            font_size=dp(17),
            size_hint_y=None,
            height=dp(58),
            background_normal="",
            background_color=get_color_from_hex(BLUE)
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

    def create_chat(self):

        self.chat = BoxLayout(
            orientation="vertical",
            spacing=dp(10)
        )

        header = RoundedBox(
            color=CARD,
            size_hint_y=None,
            height=dp(65),
            padding=dp(8),
            spacing=dp(5)
        )

        header.add_widget(
            Label(
                text=fa("همهمه"),
                font_name=FONT,
                font_size=dp(23),
                bold=True,
                color=get_color_from_hex(CYAN)
            )
        )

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

        self.scroll = ScrollView(
            do_scroll_x=False
        )

        self.messages = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            spacing=dp(10),
            padding=dp(5)
        )

        self.messages.bind(
            minimum_height=self.messages.setter("height")
        )

        self.scroll.add_widget(self.messages)

        self.chat.add_widget(self.scroll)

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
            hint_text_color=get_color_from_hex(GRAY),
            cursor_color=get_color_from_hex(CYAN),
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

    def back_to_menu(self, instance):

        self.running = False

        self.root.clear_widgets()
        self.root.add_widget(self.menu)

    def enter_chat(self, instance):

        name = self.name_input.text.strip()

        if not name:
            self.status_label.text = fa(
                "لطفاً نام خود را وارد کنید"
            )
            return

        self.username = name

        self.status_label.text = fa(
            "در حال اتصال..."
        )

        threading.Thread(
            target=self._login,
            daemon=True
        ).start()

    def _login(self):

        try:

            self.authenticate()

            Clock.schedule_once(
                lambda dt: self.start_chat(),
                0
            )

        except Exception as e:

            error = str(e)

            Clock.schedule_once(
                lambda dt: setattr(
                    self.status_label,
                    "text",
                    fa("خطای ورود: " + error[:150])
                ),
                0
            )

    def start_chat(self):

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
        ).start()    def add_message(
        self,
        item_id,
        username,
        message,
        is_me=False
    ):

        bubble = MessageBubble(
            app=self,
            item_id=item_id,
            username=username,
            message=message,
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

    def add_system_message(self, message):

        label = Label(
            text=fa(message),
            font_name=FONT,
            font_size=dp(11),
            color=get_color_from_hex(GRAY),
            size_hint_y=None,
            height=dp(45),
            halign="center",
            valign="middle"
        )

        label.bind(
            width=lambda instance, width:
            setattr(instance, "text_size", (width, None))
        )

        self.messages.add_widget(label)

    def set_status(self, message, color=GRAY):

        def update(dt):

            if hasattr(self, "connection_label"):

                self.connection_label.text = fa(message)

                self.connection_label.color = (
                    get_color_from_hex(color)
                )

        Clock.schedule_once(update, 0)

    def send_message(self, instance):

        message = self.msg_input.text.strip()

        if not message:
            return

        self.msg_input.text = ""

        threading.Thread(
            target=self._send_request,
            args=(message,),
            daemon=True
        ).start()

    def _send_request(self, message):

        try:

            body = {
                "User": self.username,
                "Text": message,
                "ts": time.time(),
                "sender_id": self.user_id
            }

            headers = self.auth_headers()

            headers["Prefer"] = "return=representation"

            response = requests.post(
                API_URL,
                headers=headers,
                json=body,
                timeout=(10, 20),
                verify=SSL_VERIFY
            )

            response.raise_for_status()

            data = response.json()

            if data:

                item = data[0]

                item_id = int(item["id"])

                self.last_id = max(
                    self.last_id,
                    item_id
                )

                self.seen_ids.add(item_id)

                Clock.schedule_once(
                    lambda dt: self.add_message(
                        item_id,
                        self.username,
                        message,
                        True
                    ),
                    0
                )

            self.set_status(
                "متصل به سرور",
                GREEN
            )

        except Exception as e:

            error = str(e)

            Clock.schedule_once(
                lambda dt: self.add_system_message(
                    "خطای ارسال: " + error[:150]
                ),
                0
            )

            self.set_status(
                "خطا در ارسال",
                RED
            )

    def _poll_loop(self):

        while self.running:

            try:

                if self.last_id == 0:

                    params = {
                        "select": 'id,"User","Text",ts,sender_id',
                        "order": "id.desc",
                        "limit": "100"
                    }

                else:

                    params = {
                        "select": 'id,"User","Text",ts,sender_id',
                        "id": "gt." + str(self.last_id),
                        "order": "id.asc",
                        "limit": "100"
                    }

                response = requests.get(
                    API_URL,
                    headers=self.auth_headers(),
                    params=params,
                    timeout=(10, 20),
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
                        "User",
                        "کاربر"
                    )

                    message = item.get(
                        "Text",
                        ""
                    )

                    sender = item.get("sender_id")

                    is_me = sender == self.user_id

                    Clock.schedule_once(
                        lambda dt,
                        i=item_id,
                        u=username,
                        m=message,
                        mine=is_me:
                        self.add_message(
                            i,
                            u,
                            m,
                            mine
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
                    "خطای دریافت: " + error[:80],
                    RED
                )

            time.sleep(2)

    def delete_message(self, item_id, widget):

        threading.Thread(
            target=self._delete_request,
            args=(item_id, widget),
            daemon=True
        ).start()

    def _delete_request(self, item_id, widget):

        try:

            response = requests.delete(
                API_URL,
                headers=self.auth_headers(),
                params={"id": "eq." + str(item_id)},
                timeout=(10, 20),
                verify=SSL_VERIFY
            )

            response.raise_for_status()

            self.seen_ids.discard(item_id)

            Clock.schedule_once(
                lambda dt: self.messages.remove_widget(widget),
                0
            )

        except Exception as e:

            error = str(e)

            Clock.schedule_once(
                lambda dt: self.add_system_message(
                    "خطای حذف: " + error[:150]
                ),
                0
            )


if __name__ == "__main__":
    ChatApp().run()
