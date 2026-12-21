import os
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
from kivy.uix.widget import Widget

from kivy.graphics import Color, RoundedRectangle


# ==========================================
# SUPABASE CONFIGURATION
# ==========================================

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


# ==========================================
# COLORS
# ==========================================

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


# ==========================================
# FONT CONFIGURATION
# ==========================================

try:
    LabelBase.register(
        name="Vazir",
        fn_regular="Vazir.ttf"
    )
    FONT = "Vazir"
except Exception:
    FONT = DEFAULT_FONT


# ==========================================
# RTL SUPPORT
# ==========================================

try:
    import arabic_reshaper
    from bidi.algorithm import get_display

    def fa(text):
        try:
            reshaped = arabic_reshaper.reshape(str(text))
            return get_display(reshaped)
        except Exception:
            return str(text)

except ImportError:
    def fa(text):
        return str(text)


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def rgba(hex_color, alpha=1):
    hex_color = hex_color.replace("#", "")
    return (
        int(hex_color[0:2], 16) / 255,
        int(hex_color[2:4], 16) / 255,
        int(hex_color[4:6], 16) / 255,
        alpha
    )


def make_label(text, font_size=14, color=WHITE, halign="center"):
    label = Label(
        text=fa(text),
        font_name=FONT,
        font_size=dp(font_size),
        color=rgba(color),
        halign=halign,
        valign="middle"
    )
    label.bind(
        size=lambda instance, value:
        setattr(instance, "text_size", value)
    )
    return label


# ==========================================
# ROUNDED BOX
# ==========================================

class RoundedBox(BoxLayout):

    def __init__(self, bg_color=CARD, radius=18, **kwargs):
        super().__init__(**kwargs)
        self.bg_color = bg_color
        self.radius = dp(radius)

        with self.canvas.before:
            self.background_color = Color(*rgba(self.bg_color))
            self.background = RoundedRectangle(
                pos=self.pos,
                size=self.size,
                radius=[self.radius]
            )

        self.bind(
            pos=self.update_background,
            size=self.update_background
        )

    def update_background(self, *args):
        self.background.pos = self.pos
        self.background.size = self.size


# ==========================================
# MESSAGE BUBBLE
# ==========================================

class MessageBubble(RoundedBox):

    def __init__(
        self,
        app,
        item_id,
        username,
        message,
        is_me=False,
        **kwargs
    ):
        self.app = app
        self.item_id = item_id
        self.username = username
        self.message = message
        self.is_me = is_me

        bubble_color = MY_COLOR if is_me else OTHER_COLOR

        super().__init__(
            bg_color=bubble_color,
            orientation="vertical",
            size_hint_y=None,
            padding=[dp(12), dp(8), dp(12), dp(8)],
            spacing=dp(5),
            radius=15,
            **kwargs
        )

        self.bind(minimum_height=self.setter("height"))

        header = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(25),
            spacing=dp(5)
        )

        name_label = make_label(
            username,
            font_size=12,
            color=CYAN if is_me else BLUE,
            halign="left"
        )
        header.add_widget(name_label)

        if is_me:
            delete_button = Button(
                text="×",
                font_size=dp(20),
                font_name=FONT,
                color=rgba(RED),
                background_normal="",
                background_color=(0, 0, 0, 0),
                size_hint_x=None,
                width=dp(35)
            )
            delete_button.bind(on_release=self.delete_message)
            header.add_widget(delete_button)

        self.add_widget(header)

        message_label = make_label(
            message,
            font_size=14,
            color=WHITE,
            halign="right"
        )
        message_label.size_hint_y = None
        message_label.bind(
            texture_size=lambda instance, value:
            setattr(
                instance,
                "height",
                max(dp(25), value[1] + dp(5))
            )
        )
        self.add_widget(message_label)

    def delete_message(self, instance):
        self.app.delete_message(
            self.item_id,
            self
        )


# ==========================================
# MAIN APPLICATION
# ==========================================

class ChatApp(App):

    def build(self):
        self.title = "همهمه"
        Window.clearcolor = rgba(BG)

        self.store = JsonStore(os.path.join(self.user_data_dir, "session.json"))
        self.access_token = None
        self.refresh_token = None
        self.user_id = None
        self.username = ""
        self.last_id = 0
        self.poll_thread = None
        self.poll_stop = threading.Event()
        self.is_connected = False

        self.messages_container = None
        self.scroll_view = None
        self.status_label = None

        self.root_layout = BoxLayout(orientation="vertical")
        self.create_menu()
        return self.root_layout

    # ======================================
    # AUTHENTICATION
    # ======================================

    def authenticate(self):
        if self.store.exists("session"):
            try:
                session = self.store.get("session")
                old_refresh = session.get("refresh_token")

                if old_refresh:
                    response = requests.post(
                        AUTH_URL + "/token?grant_type=refresh_token",
                        headers=BASE_HEADERS,
                        json={"refresh_token": old_refresh},
                        timeout=20,
                        verify=SSL_VERIFY
                    )
                    response.raise_for_status()
                    data = response.json()
                    self.save_session(data)
                    return True

            except Exception as error:
                print("Refresh error:", error)

        return self._login()

    def _login(self):
        try:
            response = requests.post(
                AUTH_URL + "/signup",
                headers=BASE_HEADERS,
                json={},
                timeout=20,
                verify=SSL_VERIFY
            )
            response.raise_for_status()
            data = response.json()

            if not data.get("access_token"):
                raise Exception("Authentication token was not returned.")

            self.save_session(data)
            return True

        except Exception as error:
            print("Login error:", error)
            return False

    def save_session(self, data):
        self.access_token = data.get("access_token")
        self.refresh_token = data.get("refresh_token")

        user_data = data.get("user", {})
        self.user_id = user_data.get("id")

        if not self.user_id:
            raise Exception("User ID was not returned.")

        self.store.put(
            "session",
            access_token=self.access_token,
            refresh_token=self.refresh_token,
            user_id=self.user_id
        )

    def auth_headers(self):
        headers = BASE_HEADERS.copy()
        headers["Authorization"] = "Bearer " + self.access_token
        return headers

    # ======================================
    # MENU SCREEN
    # ======================================

    def create_menu(self):
        self.root_layout.clear_widgets()

        main = BoxLayout(
            orientation="vertical",
            padding=[dp(25), dp(35), dp(25), dp(25)],
            spacing=dp(20)
        )

        main.add_widget(Widget())

        title = make_label("همهمه", font_size=38, color=CYAN)
        title.size_hint_y = None
        title.height = dp(70)
        main.add_widget(title)

        subtitle = make_label(
            "یک گفتگوی ساده، سریع و آنلاین",
            font_size=14,
            color=GRAY
        )
        subtitle.size_hint_y = None
        subtitle.height = dp(40)
        main.add_widget(subtitle)

        main.add_widget(Widget())

        card = RoundedBox(
            bg_color=CARD,
            orientation="vertical",
            padding=dp(20),
            spacing=dp(15),
            size_hint_y=None,
            height=dp(210)
        )

        name_title = make_label(
            "نام نمایشی خود را وارد کنید",
            font_size=14,
            color=WHITE
        )
        name_title.size_hint_y = None
        name_title.height = dp(35)
        card.add_widget(name_title)

        self.name_input = TextInput(
            hint_text=fa("نام شما"),
            font_name=FONT,
            font_size=dp(15),
            multiline=False,
            halign="center",
            foreground_color=rgba(WHITE),
            hint_text_color=rgba(GRAY),
            background_normal="",
            background_active="",
            background_color=rgba(INPUT),
            cursor_color=rgba(CYAN),
            padding=dp(15),
            size_hint_y=None,
            height=dp(50)
        )
        card.add_widget(self.name_input)

        enter_button = Button(
            text=fa("ورود به گفتگو"),
            font_name=FONT,
            font_size=dp(16),
            bold=True,
            color=rgba(WHITE),
            background_normal="",
            background_color=rgba(BLUE),
            size_hint_y=None,
            height=dp(50)
        )
        enter_button.bind(on_release=self.enter_chat)
        card.add_widget(enter_button)

        main.add_widget(card)

        self.menu_status = make_label(
            "آماده اتصال",
            font_size=12,
            color=GRAY
        )
        self.menu_status.size_hint_y = None
        self.menu_status.height = dp(35)
        main.add_widget(self.menu_status)

        main.add_widget(Widget())
        self.root_layout.add_widget(main)

    # ======================================
    # CHAT SCREEN
    # ======================================

    def create_chat(self):
        self.root_layout.clear_widgets()

        main = BoxLayout(
            orientation="vertical",
            padding=dp(12),
            spacing=dp(10)
        )

        header = RoundedBox(
            bg_color=CARD,
            orientation="horizontal",
            size_hint_y=None,
            height=dp(65),
            padding=dp(10),
            spacing=dp(8)
        )

        title_layout = BoxLayout(
            orientation="vertical",
            spacing=dp(2)
        )

        title = make_label(
            "همهمه",
            font_size=19,
            color=CYAN,
            halign="left"
        )
        title_layout.add_widget(title)

        self.status_label = make_label(
            "در حال اتصال...",
            font_size=11,
            color=GRAY,
            halign="left"
        )
        title_layout.add_widget(self.status_label)
        header.add_widget(title_layout)

        back_button = Button(
            text=fa("بازگشت"),
            font_name=FONT,
            font_size=dp(12),
            color=rgba(WHITE),
            background_normal="",
            background_color=rgba(INPUT),
            size_hint_x=None,
            width=dp(85)
        )
        back_button.bind(on_release=self.back_to_menu)
        header.add_widget(back_button)
        main.add_widget(header)

        self.scroll_view = ScrollView(
            do_scroll_x=False,
            do_scroll_y=True,
            bar_width=dp(3),
            scroll_type=["bars", "content"]
        )

        self.messages_container = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            spacing=dp(10),
            padding=[dp(3), dp(5), dp(3), dp(10)]
        )
        self.messages_container.bind(
            minimum_height=self.messages_container.setter("height")
        )
        self.scroll_view.add_widget(self.messages_container)
        main.add_widget(self.scroll_view)

        input_card = RoundedBox(
            bg_color=CARD,
            orientation="horizontal",
            size_hint_y=None,
            height=dp(65),
            padding=dp(8),
            spacing=dp(8)
        )

        self.message_input = TextInput(
            hint_text=fa("پیام خود را بنویسید..."),
            font_name=FONT,
            font_size=dp(14),
            multiline=False,
            halign="right",
            foreground_color=rgba(WHITE),
            hint_text_color=rgba(GRAY),
            background_normal="",
            background_active="",
            background_color=rgba(INPUT),
            cursor_color=rgba(CYAN),
            padding=dp(12)
        )
        self.message_input.bind(on_text_validate=self.send_message)
        input_card.add_widget(self.message_input)

        send_button = Button(
            text=fa("ارسال"),
            font_name=FONT,
            font_size=dp(14),
            bold=True,
            color=rgba(WHITE),
            background_normal="",
            background_color=rgba(BLUE),
            size_hint_x=None,
            width=dp(75)
        )
        send_button.bind(on_release=self.send_message)
        input_card.add_widget(send_button)

        main.add_widget(input_card)
        self.root_layout.add_widget(main)

    # ======================================
    # NAVIGATION
    # ======================================

    def back_to_menu(self, instance):
        self.poll_stop.set()
        self.create_menu()

    def enter_chat(self, instance):
        username = self.name_input.text.strip()

        if not username:
            self.menu_status.text = fa("لطفاً نام خود را وارد کنید")
            self.menu_status.color = rgba(RED)
            return

        self.username = username
        self.menu_status.text = fa("در حال اتصال...")
        self.menu_status.color = rgba(GRAY)

        threading.Thread(
            target=self._authenticate_worker,
            daemon=True
        ).start()

    def _authenticate_worker(self):
        success = self.authenticate()
        Clock.schedule_once(
            lambda dt: self._authentication_finished(success),
            0
        )

    def _authentication_finished(self, success):
        if not success:
            if hasattr(self, "menu_status"):
                self.menu_status.text = fa("خطا در اتصال به سرور")
                self.menu_status.color = rgba(RED)
            return

        self.start_chat()

    # ======================================
    # START CHAT
    # ======================================

    def start_chat(self):
        self.poll_stop.set()
        self.poll_stop = threading.Event()
        self.last_id = 0

        self.create_chat()
        self.set_status("در حال اتصال...", GRAY)

        self.poll_thread = threading.Thread(
            target=self._poll_loop,
            daemon=True
        )
        self.poll_thread.start()

    # ======================================
    # ADD MESSAGE
    # ======================================

    def add_message(self, item_id, username, message, is_me=False):
        if self.messages_container is None:
            return

        bubble = MessageBubble(
            app=self,
            item_id=item_id,
            username=username,
            message=message,
            is_me=is_me
        )

        wrapper = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=max(dp(55), bubble.height),
            padding=[dp(2), dp(2), dp(2), dp(2)]
        )

        if is_me:
            wrapper.add_widget(Widget())
            bubble.size_hint_x = 0.82
            wrapper.add_widget(bubble)
        else:
            bubble.size_hint_x = 0.82
            wrapper.add_widget(bubble)
            wrapper.add_widget(Widget())

        bubble.bind(
            minimum_height=lambda instance, value:
            setattr(wrapper, "height", value + dp(4))
        )

        self.messages_container.add_widget(wrapper)

        Clock.schedule_once(
            lambda dt: setattr(self.scroll_view, "scroll_y", 0),
            0.1
        )

    def add_system_message(self, message):
        if self.messages_container is None:
            return

        label = make_label(message, font_size=12, color=GRAY)
        label.size_hint_y = None
        label.height = dp(35)
        self.messages_container.add_widget(label)

    # ======================================
    # CONNECTION STATUS
    # ======================================

    def set_status(self, message, color):
        def update(dt):
            if self.status_label:
                self.status_label.text = fa(message)
                self.status_label.color = rgba(color)

        Clock.schedule_once(update, 0)

    # ======================================
    # SEND MESSAGE
    # ======================================

    def send_message(self, instance):
        message = self.message_input.text.strip()

        if not message:
            return

        self.message_input.text = ""

        threading.Thread(
            target=self._send_worker,
            args=(message,),
            daemon=True
        ).start()

    def _send_worker(self, message):
        try:
            payload = {
                "User": self.username,
                "Text": message,
                "ts": time.time(),
                "sender_id": self.user_id
            }

            response = self._send_request(payload)
            data = response.json()

            if not data:
                raise Exception("Empty response from server")

            item = data[0]
            item_id = item.get("id")

            if item_id is not None:
                self.last_id = max(self.last_id, int(item_id))

            Clock.schedule_once(
                lambda dt: self.add_message(
                    item_id,
                    self.username,
                    message,
                    True
                ),
                0
            )

            self.set_status("متصل به سرور", GREEN)

        except Exception as error:
            print("Send error:", error)

            Clock.schedule_once(
                lambda dt: self.add_system_message("ارسال پیام ناموفق بود"),
                0
            )

            self.set_status("خطا در ارسال", RED)

    def _send_request(self, payload):
        headers = self.auth_headers()
        headers["Prefer"] = "return=representation"

        response = requests.post(
            API_URL,
            headers=headers,
            json=payload,
            timeout=20,
            verify=SSL_VERIFY
        )
        response.raise_for_status()
        return response

    # ======================================
    # POLLING LOOP
    # ======================================

    def _poll_loop(self):
        initial_load = True

        while not self.poll_stop.is_set():
            try:
                headers = self.auth_headers()

                if initial_load:
                    params = {
                        "select": "*",
                        "order": "id.desc",
                        "limit": "100"
                    }
                else:
                    params = {
                        "select": "*",
                        "id": "gt." + str(self.last_id),
                        "order": "id.asc"
                    }

                response = requests.get(
                    API_URL,
                    headers=headers,
                    params=params,
                    timeout=20,
                    verify=SSL_VERIFY
                )
                response.raise_for_status()
                messages = response.json()

                if initial_load:
                    messages.reverse()

                for item in messages:
                    try:
                        item_id = int(item.get("id", 0))
                        username = item.get("User", "ناشناس")
                        message = item.get("Text", "")
                        sender_id = item.get("sender_id")
                        is_me = sender_id == self.user_id

                        if item_id > self.last_id:
                            self.last_id = item_id

                        if not initial_load and is_me:
                            continue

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

                    except Exception as item_error:
                        print("Message parsing error:", item_error)

                initial_load = False
                self.is_connected = True
                self.set_status("متصل به سرور", GREEN)

            except Exception as error:
                self.is_connected = False
                print("Polling error:", error)
                self.set_status("خطا در ارسال", RED)

            self.poll_stop.wait(2)

    # ======================================
    # DELETE MESSAGE
    # ======================================

    def delete_message(self, item_id, bubble):
        threading.Thread(
            target=self._delete_request,
            args=(item_id, bubble),
            daemon=True
        ).start()

    def _delete_request(self, item_id, bubble):
        try:
            headers = self.auth_headers()
            headers["Prefer"] = "return=representation"

            response = requests.delete(
                API_URL,
                headers=headers,
                params={
                    "id": "eq." + str(item_id),
                    "sender_id": "eq." + self.user_id
                },
                timeout=20,
                verify=SSL_VERIFY
            )
            response.raise_for_status()

            Clock.schedule_once(
                lambda dt: self._remove_bubble(bubble),
                0
            )

        except Exception as error:
            print("Delete error:", error)
            self.set_status("خطا در ارسال", RED)

    def _remove_bubble(self, bubble):
        if self.messages_container is None:
            return

        for wrapper in list(self.messages_container.children):
            if bubble.parent == wrapper:
                self.messages_container.remove_widget(wrapper)
                break

    # ======================================
    # APP LIFECYCLE
    # ======================================

    def on_pause(self):
        return True

    def on_resume(self):
        pass

    def on_stop(self):
        self.poll_stop.set()


# ==========================================
# RUN APPLICATION
# ==========================================

if __name__ == "__main__":
    ChatApp().run()
