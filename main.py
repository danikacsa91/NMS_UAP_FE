# -*- coding: utf-8 -*-
"""NMS Unofficial Android Port Fordító Eszköz – Android (Kivy) felület."""
import os
import threading
import traceback

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import BooleanProperty, NumericProperty, StringProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.filechooser import FileChooserListView
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.utils import platform

import nms_core

APP_TITLE = nms_core.APP_TITLE
ANDROID = platform == "android"

KV = """
<PathRow>:
    orientation: 'vertical'
    size_hint_y: None
    height: dp(86)
    spacing: dp(2)
    Label:
        text: root.caption
        size_hint_y: None
        height: dp(24)
        halign: 'left'
        valign: 'middle'
        text_size: self.size
    BoxLayout:
        spacing: dp(6)
        TextInput:
            text: root.text
            on_text: root.text = self.text
            multiline: False
            write_tab: False
        Button:
            text: root.button_text
            size_hint_x: None
            width: dp(110)
            on_release: root.dispatch('on_browse')

<CheckRow>:
    size_hint_y: None
    height: dp(48)
    CheckBox:
        id: cb
        size_hint_x: None
        width: dp(48)
        active: root.active
        on_active: root.active = self.active
    Label:
        text: root.text
        halign: 'left'
        valign: 'middle'
        text_size: self.size

BoxLayout:
    orientation: 'vertical'
    padding: dp(10)
    spacing: dp(6)
    Label:
        text: app.title
        bold: True
        font_size: '17sp'
        size_hint_y: None
        height: dp(36)
        halign: 'center'
        text_size: self.width, None
    ScrollView:
        size_hint_y: 0.6
        do_scroll_x: False
        GridLayout:
            id: form
            cols: 1
            spacing: dp(4)
            size_hint_y: None
            height: self.minimum_height
            PathRow:
                id: apk_row
                caption: 'Az APK kiválasztása:'
                text: app.apk_path
                on_text: app.apk_path = self.text
                on_browse: app.browse_apk()
            PathRow:
                id: pak_row
                caption: 'PAK kiválasztása (Language.pak):'
                text: app.pak_path
                on_text: app.pak_path = self.text
                on_browse: app.browse_pak()
            PathRow:
                id: out_row
                caption: 'Kimeneti APK:'
                button_text: 'Mappa...'
                text: app.out_path
                on_text: app.out_path = self.text
                on_browse: app.browse_out()
            CheckRow:
                text: app.sign_text
                active: app.sign
                on_active: app.sign = self.active
            CheckRow:
                text: 'Haladó mód (saját PEM / új generálása)'
                active: app.advanced
                on_active: app.advanced = self.active
            BoxLayout:
                id: adv
                orientation: 'vertical'
                size_hint_y: None
                height: dp(340) if app.advanced else 0
                opacity: 1 if app.advanced else 0
                disabled: not app.advanced
                spacing: dp(4)
                Label:
                    text: app.adv_info
                    font_size: '12sp'
                    halign: 'left'
                    valign: 'top'
                    text_size: self.size
                PathRow:
                    caption: 'Saját PEM fájl (üresen: beépített fix kulcs):'
                    text: app.pem_path
                    on_text: app.pem_path = self.text
                    on_browse: app.browse_pem()
                Button:
                    text: 'Új PEM generálása és mentése...'
                    size_hint_y: None
                    height: dp(44)
                    on_release: app.generate_pem()
    Button:
        id: start_btn
        text: 'Indítás'
        size_hint_y: None
        height: dp(54)
        disabled: app.busy
        on_release: app.start()
    ProgressBar:
        max: 1000
        value: app.progress * 1000
        size_hint_y: None
        height: dp(16)
    Label:
        text: app.status
        size_hint_y: None
        height: dp(26)
        halign: 'left'
        valign: 'middle'
        text_size: self.size
    ScrollView:
        id: logscroll
        size_hint_y: 0.4
        do_scroll_x: False
        bar_width: dp(4)
        Label:
            id: logbox
            text: app.log_text
            size_hint_y: None
            height: max(self.texture_size[1] + dp(8), logscroll.height)
            text_size: self.width - dp(8), None
            halign: 'left'
            valign: 'top'
            font_size: '12sp'
"""

ADV_INFO = (
    "Ha nem érted, jobb ha kihagyod! ;)\n\n"
    "Alapértelmezésben (ha a mező üres) a program a beépített FIX kulcsot használja. "
    "FIGYELMEZTETÉS: ha saját vagy újonnan generált PEM kulccsal írsz alá, azt a fájlt tartsd meg "
    "biztonságos helyen! Ha elveszíted, vagy a játék frissítéseit más kulccsal írod alá, az Android "
    "nem engedi frissíteni az appot – törölni kell a régebbi játékot, amivel a mentéseid is elvesznek."
)


class PathRow(BoxLayout):
    caption = StringProperty("")
    text = StringProperty("")
    button_text = StringProperty("Tallózás...")

    def __init__(self, **kw):
        self.register_event_type("on_browse")
        super().__init__(**kw)

    def on_browse(self, *a):
        pass


class CheckRow(BoxLayout):
    text = StringProperty("")
    active = BooleanProperty(False)


# ------------------------------------------------------------------------------ Android segédek
def storage_root():
    for p in ("/storage/emulated/0", os.path.expanduser("~")):
        if os.path.isdir(p):
            return p
    return "/"


def default_dir():
    d = os.path.join(storage_root(), "Download")
    return d if os.path.isdir(d) else storage_root()


def _sdk_int():
    from jnius import autoclass
    return autoclass("android.os.Build$VERSION").SDK_INT


def has_storage_access():
    if not ANDROID:
        return True
    try:
        from jnius import autoclass
        if _sdk_int() >= 30:
            return bool(autoclass("android.os.Environment").isExternalStorageManager())
        from android.permissions import Permission, check_permission
        return (check_permission(Permission.READ_EXTERNAL_STORAGE)
                and check_permission(Permission.WRITE_EXTERNAL_STORAGE))
    except Exception:
        return True  # ha nem tudjuk megállapítani, ne akadályozzuk a használatot


def request_storage_access():
    from jnius import autoclass
    if _sdk_int() >= 30:
        Intent = autoclass("android.content.Intent")
        Settings = autoclass("android.provider.Settings")
        Uri = autoclass("android.net.Uri")
        activity = autoclass("org.kivy.android.PythonActivity").mActivity
        try:
            intent = Intent(Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION,
                            Uri.parse("package:" + activity.getPackageName()))
            activity.startActivity(intent)
        except Exception:
            activity.startActivity(Intent(Settings.ACTION_MANAGE_ALL_FILES_ACCESS_PERMISSION))
    else:
        from android.permissions import Permission, request_permissions
        request_permissions([Permission.READ_EXTERNAL_STORAGE, Permission.WRITE_EXTERNAL_STORAGE])


def keep_screen_on(on):
    if not ANDROID:
        return
    try:
        from android.runnable import run_on_ui_thread
        from jnius import autoclass
        activity = autoclass("org.kivy.android.PythonActivity").mActivity

        @run_on_ui_thread
        def _do():
            w = activity.getWindow()
            (w.addFlags if on else w.clearFlags)(0x80)  # FLAG_KEEP_SCREEN_ON

        _do()
    except Exception:
        pass


def message(title, text, height=0.45):
    box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(10))
    lbl = Label(text=text, halign="left", valign="middle")
    lbl.bind(size=lambda w, s: setattr(w, "text_size", (s[0], None)))
    box.add_widget(lbl)
    btn = Button(text="OK", size_hint_y=None, height=dp(46))
    box.add_widget(btn)
    pop = Popup(title=title, content=box, size_hint=(0.92, height))
    btn.bind(on_release=pop.dismiss)
    pop.open()
    return pop


def ask(title, text, yes_text, callback, height=0.55):
    box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(10))
    lbl = Label(text=text, halign="left", valign="middle")
    lbl.bind(size=lambda w, s: setattr(w, "text_size", (s[0], None)))
    box.add_widget(lbl)
    row = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(10))
    no = Button(text="Mégse")
    yes = Button(text=yes_text)
    row.add_widget(no)
    row.add_widget(yes)
    box.add_widget(row)
    pop = Popup(title=title, content=box, size_hint=(0.92, height), auto_dismiss=False)
    no.bind(on_release=pop.dismiss)
    yes.bind(on_release=lambda *_: (pop.dismiss(), callback()))
    pop.open()
    return pop


def choose(title, start, callback, exts=None, dirs_only=False, save_name=None):
    """Egyszerű fájl-/mappaválasztó. exts: kiterjesztések (kisbetű); save_name: mentési fájlnév."""
    if not os.path.isdir(start):
        start = default_dir()

    def flt(folder, name):
        full = os.path.join(folder, name)
        if os.path.isdir(full):
            return True
        return bool(exts) and name.lower().endswith(exts) and not dirs_only

    fc = FileChooserListView(path=start, filters=[flt], dirselect=dirs_only)
    box = BoxLayout(orientation="vertical", spacing=dp(6), padding=dp(6))
    pathlbl = Label(text=start, size_hint_y=None, height=dp(24), halign="left", valign="middle", font_size="12sp")
    pathlbl.bind(size=lambda w, s: setattr(w, "text_size", s))
    fc.bind(path=lambda w, p: setattr(pathlbl, "text", p))
    box.add_widget(pathlbl)
    box.add_widget(fc)
    name_in = None
    if save_name is not None:
        from kivy.uix.textinput import TextInput
        name_in = TextInput(text=save_name, multiline=False, size_hint_y=None, height=dp(42))
        box.add_widget(name_in)
    row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
    cancel = Button(text="Mégse")
    ok = Button(text="Kiválaszt")
    row.add_widget(cancel)
    row.add_widget(ok)
    box.add_widget(row)
    pop = Popup(title=title, content=box, size_hint=(0.96, 0.92))

    def done(*_):
        if save_name is not None:
            n = name_in.text.strip()
            if not n:
                return
            result = os.path.join(fc.path, n)
        elif dirs_only:
            result = fc.selection[0] if fc.selection else fc.path
        else:
            if not fc.selection or os.path.isdir(fc.selection[0]):
                return
            result = fc.selection[0]
        pop.dismiss()
        callback(result)

    cancel.bind(on_release=pop.dismiss)
    ok.bind(on_release=done)
    if not dirs_only and save_name is None:
        fc.bind(on_submit=lambda w, sel, touch: done())
    pop.open()


# ------------------------------------------------------------------------------ az app
class NmsApp(App):
    title = APP_TITLE
    apk_path = StringProperty("")
    pak_path = StringProperty("")
    out_path = StringProperty("")
    pem_path = StringProperty("")
    sign = BooleanProperty(True)
    advanced = BooleanProperty(False)
    busy = BooleanProperty(False)
    progress = NumericProperty(0)
    status = StringProperty("Válaszd ki az APK-t és a pak fájlt.")
    log_text = StringProperty("")
    adv_info = StringProperty(ADV_INFO)
    sign_text = StringProperty("Aláírás (APK Signature Scheme v2, beépített fix kulccsal)")

    def build(self):
        Window.softinput_mode = "below_target"
        self._lines = []
        self._perm_popup = None
        self.bind(pem_path=self._upd_sign_text, advanced=self._upd_sign_text)
        return Builder.load_string(KV)

    def _upd_sign_text(self, *_):
        own = self.advanced and self.pem_path.strip()
        self.sign_text = "Aláírás (APK Signature Scheme v2, %s)" % (
            "saját PEM kulccsal" if own else "beépített fix kulccsal")

    # --- életciklus / engedélyek
    def on_start(self):
        if ANDROID:
            Clock.schedule_once(lambda dt: self.check_access(), 0.6)

    def on_pause(self):
        return True

    def on_resume(self):
        if self._perm_popup is not None and has_storage_access():
            self._perm_popup.dismiss()
            self._perm_popup = None

    def check_access(self):
        if has_storage_access():
            return
        self._perm_popup = ask(
            "Fájlhozzáférés szükséges",
            "A program a telefon tárhelyén lévő APK-t és PAK-ot olvassa, az eredményt pedig oda írja.\n\n"
            "A következő képernyőn engedélyezd a „Minden fájl kezelése” (Hozzáférés az összes fájlhoz) "
            "jogot ennek az appnak, majd lépj vissza ide.",
            "Beállítások", request_storage_access)

    # --- tallózók
    def _start_dir(self, path):
        d = os.path.dirname(path) if path else ""
        return d if d and os.path.isdir(d) else default_dir()

    def browse_apk(self):
        def got(p):
            self.apk_path = p
            if not self.out_path.strip():
                self.out_path = os.path.splitext(p)[0] + "_magyar.apk"
        choose("Az APK kiválasztása", self._start_dir(self.apk_path), got, exts=(".apk",))

    def browse_pak(self):
        choose("PAK (NMSARC.Language.pak)", self._start_dir(self.pak_path),
               lambda p: setattr(self, "pak_path", p), exts=(".pak",))

    def browse_out(self):
        cur = self.out_path.strip()
        name = os.path.basename(cur) if cur else "kimenet_magyar.apk"
        choose("Kimeneti mappa és fájlnév", self._start_dir(cur),
               lambda p: setattr(self, "out_path", p), save_name=name)

    def browse_pem(self):
        choose("Saját PEM kulcs kiválasztása", self._start_dir(self.pem_path),
               lambda p: setattr(self, "pem_path", p), exts=(".pem",))

    # --- naplózás
    def add_log(self, text):
        self._lines.append(text)
        self._lines = self._lines[-300:]
        self.log_text = "\n".join(self._lines)
        sv = self.root.ids.logscroll
        Clock.schedule_once(lambda dt: setattr(sv, "scroll_y", 0), 0.05)

    # --- új PEM
    def generate_pem(self):
        def go():
            def save(path):
                self.add_log("Új RSA-2048 kulcs generálása...")
                self.status = "PEM generálása..."

                def work():
                    try:
                        data = nms_core.generate_pem_bytes()
                        with open(path, "wb") as f:
                            f.write(data)
                        Clock.schedule_once(lambda dt: self._pem_done(path, None), 0)
                    except Exception as e:
                        Clock.schedule_once(lambda dt, e=e: self._pem_done(path, e), 0)
                threading.Thread(target=work, daemon=True).start()
            choose("Új PEM kulcs mentése", self._start_dir(self.pem_path), save, save_name="sajat_nms_kulcs.pem")

        ask("FIGYELMEZTETÉS – Új PEM kulcs generálása",
            "Az új PEM fájl egyedi aláírókulcsot és tanúsítványt tartalmaz.\n\n"
            "Feltétlenül tartsd meg biztonságos helyen! Ha elveszíted, a későbbi verziókat nem tudod "
            "ugyanazzal az aláírással ellátni, így az app nem lesz frissíthető (törölni kell a régit).\n\n"
            "Kiválasztod, hová mentse?", "Tovább", go, height=0.7)

    def _pem_done(self, path, err):
        if err:
            self.status = "Hiba."
            message("Hiba", "Nem sikerült legenerálni vagy menteni a PEM fájlt:\n%s" % err)
            return
        self.pem_path = path
        self.status = "Kész."
        self.add_log("Új egyedi PEM kulcs legenerálva és kiválasztva: %s" % path)
        self.add_log("FIGYELEM: ezt a PEM fájlt őrizd meg, különben később nem lesz frissíthető az app!")
        message("Kész", "Az új PEM kulcs elkészült és ki lett választva:\n%s\n\n"
                        "Ne felejtsd el biztonságos helyre elrakni!" % path, 0.55)

    # --- fő folyamat
    def start(self):
        apk, pak, out = self.apk_path.strip(), self.pak_path.strip(), self.out_path.strip()
        if not apk or not pak or not out:
            message("Hiányzó adat", "Töltsd ki mindhárom mezőt.", 0.3)
            return
        if ANDROID and not has_storage_access():
            self.check_access()
            return
        pem = (self.pem_path.strip() or None) if self.advanced else None
        if os.path.exists(out):
            ask("Felülírás", "A kimeneti fájl már létezik. Felülírjam?", "Felülírás",
                lambda: self._run(apk, pak, out, pem), height=0.35)
        else:
            self._run(apk, pak, out, pem)

    def _run(self, apk, pak, out, pem):
        self.busy = True
        self.progress = 0
        self._lines = []
        self.log_text = ""
        keep_screen_on(True)
        sign = self.sign
        ui = lambda fn: Clock.schedule_once(lambda dt: fn(), 0)

        def log(m):
            ui(lambda: self.add_log(m))

        def prog(fr, txt=""):
            def f():
                self.progress = fr
                if txt:
                    self.status = "%s... %d%%" % (txt, int(fr * 100))
            ui(f)

        def work():
            try:
                nms_core.process(apk, pak, out, sign, log, prog, pem_path=pem)
                ui(lambda: self._finished(True, "A kimeneti APK elkészült:\n%s\n\n"
                                          "Telepítéshez nyisd meg a fájlkezelőben." % out))
            except nms_core.ToolError as e:
                ui(lambda: self._finished(False, str(e)))
            except MemoryError:
                ui(lambda: self._finished(False, "Elfogyott a memória."))
            except Exception:
                tb = traceback.format_exc()
                ui(lambda: self._finished(False, "Váratlan hiba:\n" + tb))

        threading.Thread(target=work, daemon=True).start()

    def _finished(self, ok, text):
        keep_screen_on(False)
        self.busy = False
        if ok:
            self.status = "Kész."
            self.progress = 1
            message("Kész", text, 0.45)
        else:
            self.status = "Hiba."
            self.add_log("HIBA: " + text)
            message("Hiba", text[:900], 0.6)


if __name__ == "__main__":
    NmsApp().run()
