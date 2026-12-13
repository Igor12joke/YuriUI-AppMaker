import shutil
import re
import ast
import json
import os
import sys
import zipfile
from pathlib import Path

from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

SETTINGS_FILE = Path(__file__).resolve().parent / "creator_settings.json"

VIBE_CODING_PROMPT = """Ты — профессиональный разработчик под операционную систему YuriUI 26.0 (Python + PyQt6, Liquid Glass).

Напиши полностью рабочее приложение для главного скрипта `runme.script` пакета `.ypkg`, строго соблюдая правила:
1. В `runme.script` должен быть класс `YuriApp(QWidget)` с конструктором:
   `def __init__(self, yuri_api, parent=None):`
   где `yuri_api` — объект системного API YuriUI 26.0.
2. Структура пакета `.ypkg` (YuriUI 26.0):
   - `runme.script` — основной код приложения (точка входа).
   - `Assests/` — картинки, иконки, звуки и другие ресурсы. Путь к папке доступен через `yuri_api.get_assets_dir()` или глобальную переменную `ASSETS_DIR`.
   - `Libs/` — дополнительные `.py`-модули (папка автоматически добавлена в `sys.path`, можно делать `import my_module`).
   - `manifest.ini` и `name.txt` — генерируются автоматически в YuriUI App Creator.
3. Макет и визуальный стиль (Liquid Glass):
   - Адаптивная вёрстка под все устройства YuriUI (`mobile`, `tablet`, `pc`, `handheld`): интерфейс должен корректно растягиваться и на узком экране (~420px), и на широком окне ПК/планшета.
   - Современный стиль Liquid Glass: полупрозрачные скруглённые карточки (`border-radius: 16px..22px`), аккуратные отступы, читаемый контраст.
   - Без своих кнопок «Закрыть окно» (закрытие работает через жест/панель YuriUI).
4. Работа с виртуальной валютой YP и уведомлениями через `yuri_api`:
   - `yuri_api.send_money(amount)` — начисление YP (например, за достижения), возвращает `'success'`.
   - `yuri_api.rem_money(amount)` — списание YP (оплата внутри проги), возвращает `'success'` или `'notenough'`.
   - `yuri_api.get_balance()` — получить текущий баланс YP.
   - `yuri_api.show_toast(title, message)` — показать системное уведомление.
   - Не выдавай покупку/бонус, если `rem_money` вернул `'notenough'`.
5. Без лишних внешних зависимостей кроме PyQt6 и стандартной библиотеки Python (либо модулей, которые пользователь положит в `Libs/`).
"""

TEMPLATES = {
    "PyQt6 (Qt6): Игра-кликер (+YP)": """from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QLabel, QPushButton, QVBoxLayout, QWidget


class YuriApp(QWidget):
    def __init__(self, yuri_api, parent=None):
        super().__init__(parent)
        self.api = yuri_api
        lay = QVBoxLayout(self)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.setSpacing(16)

        title = QLabel("YP Clicker (Qt6)")
        title.setFont(QFont("Sans", 20, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.status = QLabel(f"Баланс: {self.api.get_balance()} YP")
        self.status.setAlignment(Qt.AlignmentFlag.AlignCenter)

        btn = QPushButton("Заработать +25 YP")
        btn.setFixedHeight(52)
        btn.setStyleSheet("background:#18bfa5;color:#071514;border-radius:16px;font-weight:bold;padding:0 24px;")
        btn.clicked.connect(self.earn)

        lay.addWidget(title)
        lay.addWidget(self.status)
        lay.addWidget(btn)

    def earn(self):
        res = self.api.send_money(25)
        self.status.setText(f"Ответ: {res} | Баланс: {self.api.get_balance()} YP")
""",
    "PyQt6 (Qt6): Магазин (-YP)": """from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QLabel, QPushButton, QVBoxLayout, QWidget


class YuriApp(QWidget):
    def __init__(self, yuri_api, parent=None):
        super().__init__(parent)
        self.api = yuri_api
        lay = QVBoxLayout(self)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.setSpacing(16)

        title = QLabel("Магазин (Qt6)")
        title.setFont(QFont("Sans", 20, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.status = QLabel("VIP-набор стоит 100 YP")
        self.status.setAlignment(Qt.AlignmentFlag.AlignCenter)

        btn = QPushButton("Купить за 100 YP")
        btn.setFixedHeight(52)
        btn.setStyleSheet("background:#4c66f5;color:#fff;border-radius:16px;font-weight:bold;padding:0 24px;")
        btn.clicked.connect(self.buy)

        lay.addWidget(title)
        lay.addWidget(self.status)
        lay.addWidget(btn)

    def buy(self):
        res = self.api.rem_money(100)
        if res == "success":
            self.status.setText(f"Куплено! Осталось: {self.api.get_balance()} YP")
        else:
            self.status.setText("Недостаточно YP!")
""",
    "HTML5 (WebEngine): Базовый шаблон": """<!DOCTYPE html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<style>
  body{margin:0;background:#0b0f1a;color:#f3f6ff;font-family:sans-serif;display:flex;flex-direction:column;align-items:center;justify-content:center;height:100vh;gap:14px;text-align:center;}
  button{border:none;border-radius:16px;padding:12px 22px;font-weight:bold;font-size:15px;background:#38e2c7;color:#071514;cursor:pointer;}
</style></head>
<body>
  <h2>YP Clicker</h2>
  <p id="msg">Тапай и зарабатывай YP!</p>
  <button onclick="window.parent.postMessage('send.money(25)', '*')">+25 YP</button>
  <script>
    window.addEventListener('message', (e) => {
      document.getElementById('msg').textContent = 'Ответ YuriUI: ' + e.data;
    });
  </script>
</body></html>""",
}

I18N = {
    "ru": {
        "tab_create": "Create",
        "tab_settings": "Settings",
        "title": "Создаватель программ YuriUI 26.0 (.ypkg)",
        "btn_prompt": "Промпт для Создания програм ( Вайб Кодинг )",
        "lbl_name": "Название программы (name.txt):",
        "lbl_desc": "Описание для YuriStore (store.json):",
        "lbl_glyph": "Символ авто-иконки:",
        "lbl_icon": "Или свой файл иконки:",
        "btn_pick_icon": "Выбрать PNG/SVG",
        "lbl_tpl": "Шаблон или импорт файла:",
        "btn_load_tpl": "Загрузить шаблон",
        "btn_import": "Импорт .py / .html",
        "lbl_code": "Код программы (Qt6 / HTML -> runme.script):",
        "btn_build": "Собрать .ypkg",
        "btn_store": "Добавить в store.json",
        "set_title": "Настройки Creator",
        "set_lang": "Язык интерфейса:",
        "set_theme": "Тема оформления:",
        "set_font": "Размер шрифта редактора (px):",
        "set_icon_bg": "Фон авто-иконки 128×128:",
    },
    "uk": {
        "tab_create": "Create",
        "tab_settings": "Settings",
        "title": "Створювач програм YuriUI 26.0 (.ypkg)",
        "btn_prompt": "Промпт для Створення програм ( Вайб Кодінг )",
        "lbl_name": "Назва програми (name.txt):",
        "lbl_desc": "Опис для YuriStore (store.json):",
        "lbl_glyph": "Символ авто-іконки:",
        "lbl_icon": "Або свій файл іконки:",
        "btn_pick_icon": "Обрати PNG/SVG",
        "lbl_tpl": "Шаблон або імпорт файлу:",
        "btn_load_tpl": "Завантажити шаблон",
        "btn_import": "Імпорт .py / .html",
        "lbl_code": "Код програми (Qt6 / HTML -> runme.script):",
        "btn_build": "Зібрати .ypkg",
        "btn_store": "Додати до store.json",
        "set_title": "Налаштування Creator",
        "set_lang": "Мова інтерфейсу:",
        "set_theme": "Тема оформлення:",
        "set_font": "Розмір шрифту редактора (px):",
        "set_icon_bg": "Фон авто-іконки 128×128:",
    },
    "en": {
        "tab_create": "Create",
        "tab_settings": "Settings",
        "title": "YuriUI App Creator 26.0 (.ypkg)",
        "btn_prompt": "Prompt for App Creation ( Vibe Coding )",
        "lbl_name": "App Name (name.txt):",
        "lbl_desc": "Description for YuriStore (store.json):",
        "lbl_glyph": "Auto-icon glyph:",
        "lbl_icon": "Or custom icon file:",
        "btn_pick_icon": "Choose PNG/SVG",
        "lbl_tpl": "Template or import file:",
        "btn_load_tpl": "Load Template",
        "btn_import": "Import .py / .html",
        "lbl_code": "App Code (Qt6 / HTML -> runme.script):",
        "btn_build": "Build .ypkg",
        "btn_store": "Add to store.json",
        "set_title": "Creator Settings",
        "set_lang": "Interface Language:",
        "set_theme": "Theme:",
        "set_font": "Editor Font Size (px):",
        "set_icon_bg": "Auto-icon 128×128 background:",
    },
}


def load_creator_settings() -> dict:
    if SETTINGS_FILE.exists():
        try:
            return json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"lang": "ru", "theme": "dark", "font_size": 13, "icon_bg": "#181818"}


def save_creator_settings(cfg: dict) -> None:
    SETTINGS_FILE.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")


def make_svg_icon(glyph: str, bg_color: str = "#181818") -> str:
    safe = (glyph or "Y").replace("<", "").replace(">", "").replace("&", "")
    fg = "#181818" if bg_color.lower() == "#e5e7eb" else "#cccccc"
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">\n'
        f'  <rect x="0" y="0" width="128" height="128" rx="28" fill="{bg_color}"/>\n'
        '  <rect x="7" y="7" width="114" height="114" rx="22" fill="none" stroke="#808080" stroke-width="14"/>\n'
        f'  <text x="64" y="82" text-anchor="middle" font-size="54" fill="{fg}" font-family="sans-serif">{safe}</text>\n'
        "</svg>\n"
    )


class PromptDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Промпт для создания программ (Вайб Кодинг)")
        self.resize(620, 480)
        lay = QVBoxLayout(self)

        txt = QPlainTextEdit(VIBE_CODING_PROMPT)
        txt.setReadOnly(True)
        txt.setStyleSheet("font-family: monospace; font-size: 12px;")
        lay.addWidget(txt, 1)

        btn_copy = QPushButton("Скопировать промпт")
        btn_copy.setFixedHeight(40)
        btn_copy.clicked.connect(lambda: self.copy_prompt(txt.toPlainText()))
        lay.addWidget(btn_copy)

    def copy_prompt(self, text: str):
        QApplication.clipboard().setText(text)
        QMessageBox.information(self, "OK", "Промпт скопирован в буфер обмена!")



def detect_newest_yuriui_version() -> str:
    here = Path(__file__).resolve().parent
    candidates = [
        here.parent / "yuriui" / "main.py",
        here / "main.py",
        Path.home() / "YuriUI_Development" / "yuriui-suite" / "yuriui" / "main.py",
    ]
    for cand in candidates:
        if cand.is_file():
            try:
                txt = cand.read_text(encoding="utf-8", errors="replace")
                m = re.search(r'^\s*YURIUI_VERSION\s*=\s*["\']([^"\']+)["\']', txt, re.MULTILINE)
                if m:
                    return m.group(1).strip()
            except OSError:
                pass
    return "26.0"



class _MockYuriAPI:
    def __init__(self, dialog, pkg_dir: Path):
        self._dlg = dialog
        self.app_dir = str(pkg_dir)
        self.assets_dir = str(pkg_dir / "Assests")
        self.libs_dir = str(pkg_dir / "Libs")

    def get_assets_dir(self) -> str:
        return self.assets_dir

    def get_libs_dir(self) -> str:
        return self.libs_dir

    def get_balance(self) -> int:
        return int(self._dlg.balance)

    def send_money(self, amount: int) -> str:
        try:
            val = max(0, int(amount))
        except Exception:
            val = 0
        self._dlg.balance += val
        self._dlg.update_balance_label()
        self._dlg.show_sandbox_toast("YuriWallet (Test)", f"+{val} YP")
        return "success"

    def rem_money(self, amount: int) -> str:
        try:
            val = max(0, int(amount))
        except Exception:
            val = 0
        if self._dlg.balance < val:
            self._dlg.show_sandbox_toast("YuriWallet (Test)", "Not enough YP")
            return "notenough"
        self._dlg.balance -= val
        self._dlg.update_balance_label()
        self._dlg.show_sandbox_toast("YuriWallet (Test)", f"-{val} YP")
        return "success"

    def show_toast(self, title: str, message: str):
        self._dlg.show_sandbox_toast(str(title), str(message))


class AppPreviewDialog(QDialog):
    def __init__(self, parent, app_name: str, code: str, extra_assets: list, extra_libs: list, icon_path: str = ""):
        super().__init__(parent)
        import tempfile
        import traceback
        from PyQt6.QtCore import Qt, QTimer

        self.setWindowTitle(f"YuriUI 26.0 Sandbox — {app_name}")
        self.balance = 500
        self._tmp_dir = Path(tempfile.mkdtemp(prefix="yuriui_test_"))
        (self._tmp_dir / "Assests").mkdir(exist_ok=True)
        (self._tmp_dir / "Libs").mkdir(exist_ok=True)
        (self._tmp_dir / "Libs" / "__init__.py").write_text("# Test libs\n", encoding="utf-8")
        (self._tmp_dir / "name.txt").write_text(app_name + "\n", encoding="utf-8")
        (self._tmp_dir / "runme.script").write_text(code, encoding="utf-8")

        if icon_path and os.path.isfile(icon_path):
            shutil.copy2(icon_path, self._tmp_dir / "Assests" / f"icon{Path(icon_path).suffix}")
        for ap in extra_assets:
            if os.path.isfile(ap):
                shutil.copy2(ap, self._tmp_dir / "Assests" / Path(ap).name)
        for lp in extra_libs:
            if os.path.isfile(lp):
                shutil.copy2(lp, self._tmp_dir / "Libs" / Path(lp).name)

        self._dark = True
        self._app_name = app_name
        self._code = code
        self._Qt = Qt
        self._QTimer = QTimer

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(10)

        bar = QHBoxLayout()
        bar.setSpacing(8)

        self.mode_box = QComboBox()
        self.mode_box.addItem("Mobile (420x740)", (420, 740))
        self.mode_box.addItem("Tablet (900x620)", (900, 620))
        self.mode_box.addItem("PC (1060x680)", (1060, 680))
        self.mode_box.addItem("Handheld / XMB (960x540)", (960, 540))
        self.mode_box.currentIndexChanged.connect(self._apply_device_size)

        self.theme_btn = QPushButton("Theme: Dark")
        self.theme_btn.clicked.connect(self._toggle_theme)

        self.bal_lbl = QLabel()
        self.bal_lbl.setStyleSheet("font-weight: bold; color: #38e2c7;")
        self.add_yp_btn = QPushButton("+100 YP")
        self.add_yp_btn.clicked.connect(lambda: self._add_test_yp(100))

        self.toast_lbl = QLabel("")
        self.toast_lbl.setStyleSheet("color: #9fb4ff; font-size: 11px;")

        bar.addWidget(QLabel("Device:"))
        bar.addWidget(self.mode_box)
        bar.addWidget(self.theme_btn)
        bar.addSpacing(8)
        bar.addWidget(self.bal_lbl)
        bar.addWidget(self.add_yp_btn)
        bar.addStretch()
        bar.addWidget(self.toast_lbl)
        root.addLayout(bar)

        self.stage = QWidget()
        self.stage_lay = QVBoxLayout(self.stage)
        self.stage_lay.setContentsMargins(0, 0, 0, 0)
        root.addWidget(self.stage, 1)

        self.update_balance_label()
        self._apply_theme_style()
        self._apply_device_size()
        self._mount_app(traceback)

    def _add_test_yp(self, amount: int):
        self.balance += amount
        self.update_balance_label()

    def update_balance_label(self):
        self.bal_lbl.setText(f"YP: {self.balance}")

    def show_sandbox_toast(self, title: str, msg: str):
        self.toast_lbl.setText(f"[{title}] {msg}")
        self._QTimer.singleShot(3000, lambda: self.toast_lbl.setText(""))

    def _toggle_theme(self):
        self._dark = not self._dark
        self.theme_btn.setText("Theme: Dark" if self._dark else "Theme: Light")
        self._apply_theme_style()

    def _apply_theme_style(self):
        if self._dark:
            self.setStyleSheet("QDialog { background: #0d121f; color: #f3f6ff; } QLabel { color: #f3f6ff; } QPushButton, QComboBox { background: #1e273d; color: #fff; border: 1px solid rgba(255,255,255,0.2); border-radius: 8px; padding: 5px 10px; }")
            self.stage.setStyleSheet("background: #141a2b; border: 1.5px solid rgba(255,255,255,0.22); border-radius: 18px;")
        else:
            self.setStyleSheet("QDialog { background: #e8eef9; color: #151a28; } QLabel { color: #151a28; } QPushButton, QComboBox { background: #ffffff; color: #151a28; border: 1px solid #cbd5e1; border-radius: 8px; padding: 5px 10px; }")
            self.stage.setStyleSheet("background: #f5f8ff; border: 1.5px solid #cbd5e1; border-radius: 18px;")

    def _apply_device_size(self):
        w, h = self.mode_box.currentData()
        self.stage.setFixedSize(w, h)
        self.adjustSize()

    def _mount_app(self, traceback_mod):
        low = self._code.lstrip().lower()
        is_html = low.startswith("<!doctype") or low.startswith("<html") or (
            low.startswith("<") and "class YuriApp" not in self._code
        )
        if not is_html:
            libs_dir = str(self._tmp_dir / "Libs")
            if libs_dir not in sys.path:
                sys.path.insert(0, libs_dir)
            api = _MockYuriAPI(self, self._tmp_dir)
            ns = {
                "__file__": str(self._tmp_dir / "runme.script"),
                "APP_DIR": str(self._tmp_dir),
                "ASSETS_DIR": str(self._tmp_dir / "Assests"),
                "LIBS_DIR": libs_dir,
            }
            try:
                exec(compile(self._code, self._app_name, "exec"), ns)
                cls = ns.get("YuriApp")
                if cls is None:
                    raise RuntimeError("Class YuriApp(QWidget) not found in runme.script")
                widget = cls(api, self.stage)
                self.stage_lay.addWidget(widget)
            except Exception:
                err = QPlainTextEdit(traceback_mod.format_exc())
                err.setReadOnly(True)
                err.setStyleSheet("background: #1b0e14; color: #ff8ea1; font-family: monospace; padding: 10px; border-radius: 12px;")
                self.stage_lay.addWidget(err)
            return

        try:
            from PyQt6.QtCore import QUrl
            from PyQt6.QtWebEngineWidgets import QWebEngineView
            wv = QWebEngineView(self.stage)
            wv.setHtml(self._code, QUrl.fromLocalFile(str(self._tmp_dir.resolve()) + "/"))
            self.stage_lay.addWidget(wv)
        except Exception as exc:
            lbl = QLabel(f"HTML preview requires PyQt6-WebEngine:\n{exc}")
            lbl.setAlignment(self._Qt.AlignmentFlag.AlignCenter)
            self.stage_lay.addWidget(lbl)

    def closeEvent(self, event):
        shutil.rmtree(self._tmp_dir, ignore_errors=True)
        super().closeEvent(event)


class CreatorWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.cfg = load_creator_settings()
        self.setWindowTitle("YuriUI App Creator 26.0 (.ypkg)")
        self.resize(840, 760)
        self.icon_path = ""

        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)

        self.create_tab = QWidget()
        self.settings_tab = QWidget()
        self.tabs.addTab(self.create_tab, "Create")
        self.tabs.addTab(self.settings_tab, "Settings")

        self.build_create_tab()
        self.build_settings_tab()
        self.apply_settings()

    def build_create_tab(self):
        self.extra_assets = []
        self.extra_libs = []
        newest_ver = detect_newest_yuriui_version()

        lay = QVBoxLayout(self.create_tab)
        lay.setContentsMargins(18, 18, 18, 18)
        lay.setSpacing(10)

        top_row = QHBoxLayout()
        self.lbl_title = QLabel()
        self.lbl_title.setFont(QFont("Sans", 15, QFont.Weight.Bold))
        self.btn_prompt = QPushButton()
        self.btn_prompt.setFixedHeight(38)
        self.btn_prompt.setStyleSheet(
            "background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #4c66f5, stop:1 #6c8cff);"
            "color: #fff; font-weight: bold; border-radius: 12px; padding: 0 14px;"
        )
        self.btn_prompt.clicked.connect(lambda: PromptDialog(self).exec())
        top_row.addWidget(self.lbl_title)
        top_row.addStretch()
        top_row.addWidget(self.btn_prompt)
        lay.addLayout(top_row)

        row_meta = QHBoxLayout()
        row_meta.setSpacing(10)

        col_name = QVBoxLayout()
        self.lbl_name = QLabel()
        col_name.addWidget(self.lbl_name)
        self.name_in = QLineEdit("MyYuriApp")
        col_name.addWidget(self.name_in)

        col_desc = QVBoxLayout()
        self.lbl_desc = QLabel()
        col_desc.addWidget(self.lbl_desc)
        self.desc_in = QLineEdit("Приложение для YuriUI 26.0")
        col_desc.addWidget(self.desc_in)

        col_ver = QVBoxLayout()
        col_ver.addWidget(QLabel("ver_of_app:"))
        self.ver_in = QLineEdit("1.0")
        self.ver_in.setFixedWidth(80)
        col_ver.addWidget(self.ver_in)

        col_minv = QVBoxLayout()
        col_minv.addWidget(QLabel(f"min_ver (~ {newest_ver}):"))
        self.min_ver_in = QLineEdit(newest_ver)
        self.min_ver_in.setFixedWidth(95)
        col_minv.addWidget(self.min_ver_in)

        col_glyph = QVBoxLayout()
        self.lbl_glyph = QLabel()
        col_glyph.addWidget(self.lbl_glyph)
        self.glyph_in = QLineEdit("Y")
        self.glyph_in.setFixedWidth(70)
        col_glyph.addWidget(self.glyph_in)

        col_icon = QVBoxLayout()
        self.lbl_icon = QLabel()
        col_icon.addWidget(self.lbl_icon)
        self.btn_pick_icon = QPushButton()
        self.btn_pick_icon.clicked.connect(self.pick_icon)
        col_icon.addWidget(self.btn_pick_icon)

        row_meta.addLayout(col_name, 1)
        row_meta.addLayout(col_desc, 2)
        row_meta.addLayout(col_ver)
        row_meta.addLayout(col_minv)
        row_meta.addLayout(col_glyph)
        row_meta.addLayout(col_icon)
        lay.addLayout(row_meta)

        from PyQt6.QtWidgets import QCheckBox
        dev_row = QHBoxLayout()
        dev_row.setSpacing(12)
        dev_row.addWidget(QLabel("supported_devices:"))
        self.dev_checks = {}
        for d_key in ("tablet", "pc", "mobile", "handheld"):
            cb = QCheckBox(d_key)
            cb.setChecked(True)
            self.dev_checks[d_key] = cb
            dev_row.addWidget(cb)
        dev_row.addStretch()

        self.btn_add_assets = QPushButton("+ Assests/")
        self.btn_add_assets.clicked.connect(self.pick_assets)
        self.btn_add_libs = QPushButton("+ Libs/")
        self.btn_add_libs.clicked.connect(self.pick_libs)
        self.lbl_extra_files = QLabel("Assests: 0 | Libs: 0")
        self.lbl_extra_files.setStyleSheet("font-size: 11px; opacity: 0.8;")
        dev_row.addWidget(self.btn_add_assets)
        dev_row.addWidget(self.btn_add_libs)
        dev_row.addWidget(self.lbl_extra_files)
        lay.addLayout(dev_row)

        self.lbl_tpl = QLabel()
        lay.addWidget(self.lbl_tpl)

        row2 = QHBoxLayout()
        self.tpl_box = QComboBox()
        self.tpl_box.addItems(list(TEMPLATES.keys()))
        self.btn_tpl = QPushButton()
        self.btn_tpl.clicked.connect(lambda: self.code_edit.setPlainText(TEMPLATES[self.tpl_box.currentText()]))
        self.btn_import = QPushButton()
        self.btn_import.clicked.connect(self.import_code)
        row2.addWidget(self.tpl_box, 1)
        row2.addWidget(self.btn_tpl)
        row2.addWidget(self.btn_import)
        lay.addLayout(row2)

        self.lbl_code = QLabel()
        lay.addWidget(self.lbl_code)
        self.code_edit = QPlainTextEdit(TEMPLATES["PyQt6 (Qt6): Игра-кликер (+YP)"])
        lay.addWidget(self.code_edit, 1)

        row3 = QHBoxLayout()
        self.btn_build = QPushButton()
        self.btn_build.setFixedHeight(44)
        self.btn_build.setStyleSheet(
            "background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #4c66f5, stop:1 #38e2c7);"
            "color: #ffffff; font-weight: bold; border-radius: 14px;"
        )
        self.btn_build.clicked.connect(self.export_ypkg)

        self.btn_test = QPushButton("Test / Preview")
        self.btn_test.setFixedHeight(44)
        self.btn_test.setStyleSheet(
            "background: rgba(108, 140, 255, 0.25); color: #eef3ff; "
            "border: 1.5px solid #6c8cff; font-weight: bold; border-radius: 14px; padding: 0 18px;"
        )
        self.btn_test.clicked.connect(self.test_app_sandbox)
        row3.addWidget(self.btn_test)
        row3.addWidget(self.btn_build, 1)
        lay.addLayout(row3)

    def build_settings_tab(self):
        lay = QVBoxLayout(self.settings_tab)
        lay.setContentsMargins(24, 24, 24, 24)
        lay.setSpacing(14)

        self.lbl_set_title = QLabel()
        self.lbl_set_title.setFont(QFont("Sans", 16, QFont.Weight.Bold))
        lay.addWidget(self.lbl_set_title)

        self.lbl_set_lang = QLabel()
        self.lang_box = QComboBox()
        self.lang_box.addItem("Русский", "ru")
        self.lang_box.addItem("Українська", "uk")
        self.lang_box.addItem("English", "en")
        idx_l = self.lang_box.findData(self.cfg.get("lang", "ru"))
        if idx_l >= 0:
            self.lang_box.setCurrentIndex(idx_l)
        self.lang_box.currentIndexChanged.connect(self.on_settings_changed)
        lay.addWidget(self.lbl_set_lang)
        lay.addWidget(self.lang_box)

        self.lbl_set_theme = QLabel()
        self.theme_box = QComboBox()
        self.theme_box.addItem("Dark", "dark")
        self.theme_box.addItem("Light", "light")
        idx_t = self.theme_box.findData(self.cfg.get("theme", "dark"))
        if idx_t >= 0:
            self.theme_box.setCurrentIndex(idx_t)
        self.theme_box.currentIndexChanged.connect(self.on_settings_changed)
        lay.addWidget(self.lbl_set_theme)
        lay.addWidget(self.theme_box)

        self.lbl_set_font = QLabel()
        self.font_spin = QSpinBox()
        self.font_spin.setRange(10, 22)
        self.font_spin.setValue(int(self.cfg.get("font_size", 13)))
        self.font_spin.valueChanged.connect(self.on_settings_changed)
        lay.addWidget(self.lbl_set_font)
        lay.addWidget(self.font_spin)

        self.lbl_set_icon_bg = QLabel()
        self.icon_bg_box = QComboBox()
        self.icon_bg_box.addItem("Тёмный (#181818)", "#181818")
        self.icon_bg_box.addItem("Синий (#182347)", "#182347")
        self.icon_bg_box.addItem("Светлый (#e5e7eb)", "#e5e7eb")
        idx_b = self.icon_bg_box.findData(self.cfg.get("icon_bg", "#181818"))
        if idx_b >= 0:
            self.icon_bg_box.setCurrentIndex(idx_b)
        self.icon_bg_box.currentIndexChanged.connect(self.on_settings_changed)
        lay.addWidget(self.lbl_set_icon_bg)
        lay.addWidget(self.icon_bg_box)

        lay.addStretch()

    def on_settings_changed(self):
        self.cfg["lang"] = self.lang_box.currentData()
        self.cfg["theme"] = self.theme_box.currentData()
        self.cfg["font_size"] = self.font_spin.value()
        self.cfg["icon_bg"] = self.icon_bg_box.currentData()
        save_creator_settings(self.cfg)
        self.apply_settings()

    def apply_settings(self):
        tr = I18N.get(self.cfg.get("lang", "ru"), I18N["ru"])
        self.tabs.setTabText(0, tr["tab_create"])
        self.tabs.setTabText(1, tr["tab_settings"])
        self.lbl_title.setText(tr["title"])
        self.btn_prompt.setText(tr["btn_prompt"])
        self.lbl_name.setText(tr["lbl_name"])
        self.lbl_desc.setText(tr["lbl_desc"])
        self.lbl_glyph.setText(tr["lbl_glyph"])
        self.lbl_icon.setText(tr["lbl_icon"])
        self.btn_pick_icon.setText(tr["btn_pick_icon"])
        self.lbl_tpl.setText(tr["lbl_tpl"])
        self.btn_tpl.setText(tr["btn_load_tpl"])
        self.btn_import.setText(tr["btn_import"])
        self.lbl_code.setText(tr["lbl_code"])
        self.btn_build.setText(tr["btn_build"])
        self.lbl_set_title.setText(tr["set_title"])
        self.lbl_set_lang.setText(tr["set_lang"])
        self.lbl_set_theme.setText(tr["set_theme"])
        self.lbl_set_font.setText(tr["set_font"])
        self.lbl_set_icon_bg.setText(tr["set_icon_bg"])

        fs = int(self.cfg.get("font_size", 13))
        if self.cfg.get("theme", "dark") == "dark":
            self.setStyleSheet(
                "QMainWindow, QWidget { background: #101624; color: #f3f6ff; }"
                "QLineEdit, QComboBox, QSpinBox { background: rgba(31,39,61,0.92); color: #fff; "
                "border: 1px solid rgba(255,255,255,0.18); border-radius: 10px; padding: 6px; }"
                "QPushButton { background: rgba(255,255,255,0.10); color: #fff; "
                "border: 1px solid rgba(255,255,255,0.18); border-radius: 10px; padding: 6px 12px; }"
            )
            self.code_edit.setStyleSheet(
                f"font-family: monospace; font-size: {fs}px; background: #090d18; color: #eef3ff; "
                "border: 1px solid rgba(255,255,255,0.14); border-radius: 12px; padding: 10px;"
            )
        else:
            self.setStyleSheet(
                "QMainWindow, QWidget { background: #eef2fb; color: #11182c; }"
                "QLineEdit, QComboBox, QSpinBox { background: #ffffff; color: #111; "
                "border: 1px solid #cbd5e1; border-radius: 10px; padding: 6px; }"
                "QPushButton { background: rgba(255,255,255,0.85); color: #111; "
                "border: 1px solid #cbd5e1; border-radius: 10px; padding: 6px 12px; }"
            )
            self.code_edit.setStyleSheet(
                f"font-family: monospace; font-size: {fs}px; background: #ffffff; color: #11182c; "
                "border: 1px solid #cbd5e1; border-radius: 12px; padding: 10px;"
            )

    def pick_icon(self):
        p, _ = QFileDialog.getOpenFileName(self, "Icon", "", "Images (*.png *.svg)")
        if p:
            self.icon_path = p

    def pick_assets(self):
        files, _ = QFileDialog.getOpenFileNames(self, "Assests", "", "All Files (*)")
        if files:
            self.extra_assets = list(dict.fromkeys(self.extra_assets + list(files)))
            self.lbl_extra_files.setText(f"Assests: {len(self.extra_assets)} | Libs: {len(self.extra_libs)}")

    def pick_libs(self):
        files, _ = QFileDialog.getOpenFileNames(self, "Libs (.py)", "", "Python (*.py)")
        if files:
            self.extra_libs = list(dict.fromkeys(self.extra_libs + list(files)))
            self.lbl_extra_files.setText(f"Assests: {len(self.extra_assets)} | Libs: {len(self.extra_libs)}")

    def import_code(self):
        p, _ = QFileDialog.getOpenFileName(self, "Code", "", "Code (*.script *.py *.html *.htm *.ycide)")
        if p:
            self.code_edit.setPlainText(Path(p).read_text(encoding="utf-8", errors="replace"))

    def test_app_sandbox(self):
        name = self.name_in.text().strip() or "TestApp"
        code = self.code_edit.toPlainText()
        low = code.lstrip().lower()
        is_html = low.startswith("<!doctype") or low.startswith("<html") or (
            low.startswith("<") and "class YuriApp" not in code
        )
        if not is_html:
            try:
                ast.parse(code, filename="runme.script")
            except SyntaxError as exc:
                QMessageBox.critical(self, "SyntaxError", f"runme.script line {exc.lineno}: {exc.msg}")
                return
        dlg = AppPreviewDialog(
            self,
            name,
            code,
            getattr(self, "extra_assets", []),
            getattr(self, "extra_libs", []),
            getattr(self, "icon_path", ""),
        )
        dlg.exec()

    def export_ypkg(self):
        name = self.name_in.text().strip() or "MyYuriApp"
        slug = "".join(c if c.isalnum() or c in "-_" else "_" for c in name.lower())
        out_path, _ = QFileDialog.getSaveFileName(self, "Save .ypkg", f"{slug}.ypkg", "YuriUI Package (*.ypkg)")
        if not out_path:
            return

        code = self.code_edit.toPlainText()
        low = code.lstrip().lower()
        is_html = low.startswith("<!doctype") or low.startswith("<html") or (
            low.startswith("<") and "class YuriApp" not in code
        )
        if not is_html:
            try:
                ast.parse(code, filename="runme.script")
            except SyntaxError as exc:
                QMessageBox.critical(self, "SyntaxError", f"runme.script line {exc.lineno}: {exc.msg}")
                return

        newest_ver = detect_newest_yuriui_version()
        ver_of_app = self.ver_in.text().strip() or "1.0"
        min_ver = self.min_ver_in.text().strip() or newest_ver
        devs = [k for k, cb in self.dev_checks.items() if cb.isChecked()]
        devices_str = ", ".join(devs) if devs else "tablet, pc, mobile, handheld"

        manifest_txt = (
            f'supported_devices : "{devices_str}"\n'
            f"ver_of_app : {ver_of_app}\n"
            f"supported_yuriui_versioms : {min_ver} ~ {newest_ver}\n"
        )

        with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("Assests/", "")
            zf.writestr("Libs/", "")
            zf.writestr("Libs/__init__.py", "# App libraries\n")
            zf.writestr("name.txt", name + "\n")
            zf.writestr("runme.script", code)
            zf.writestr("manifest.ini", manifest_txt)

            if getattr(self, "icon_path", "") and os.path.exists(self.icon_path):
                ext = Path(self.icon_path).suffix.lower()
                zf.write(self.icon_path, arcname=f"Assests/icon{ext}")
            else:
                zf.writestr(
                    "Assests/icon.svg",
                    make_svg_icon(self.glyph_in.text().strip() or "Y", self.cfg.get("icon_bg", "#181818")),
                )

            for ap in getattr(self, "extra_assets", []):
                if os.path.isfile(ap):
                    zf.write(ap, arcname=f"Assests/{Path(ap).name}")
            for lp in getattr(self, "extra_libs", []):
                if os.path.isfile(lp):
                    zf.write(lp, arcname=f"Libs/{Path(lp).name}")

        QMessageBox.information(
            self,
            "OK",
            f"Saved YuriUI 26.0 package:\n{out_path}\n\n"
            f"manifest.ini:\n{manifest_txt}",
        )


if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = CreatorWindow()
    w.show()
    sys.exit(app.exec())
