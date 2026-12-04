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

VIBE_CODING_PROMPT = """Ты — профессиональный разработчик под операционную систему YuriUI V3 (Python + PyQt6).

Напиши полностью рабочее приложение в одном файле `app.py` на PyQt6, строго соблюдая правила:
1. В файле должен быть класс `YuriApp(QWidget)` с конструктором:
   `def __init__(self, yuri_api, parent=None):`
   где `yuri_api` — объект системного API YuriUI.
2. Макет:
   - Вертикальный мобильный формат (под ширину ~440px).
   - Без своих кнопок «Закрыть окно» (выход работает через нижний жест YuriUI).
3. Работа с виртуальной валютой YP через `yuri_api`:
   - `yuri_api.send_money(amount)` — начисление YP (например, за достижения в игре), возвращает `'success'`.
   - `yuri_api.rem_money(amount)` — списание YP (оплата внутри проги), возвращает `'success'` или `'notenough'`.
   - `yuri_api.get_balance()` — получить текущий баланс YP.
   - Не выдавай покупку/бонус, если `rem_money` вернул `'notenough'`.
4. Весь код должен находиться в одном файле `app.py` без лишних внешних зависимостей кроме PyQt6.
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
        "title": "YuriUI App Maker v1.0 (.ypkg • Qt6)",
        "btn_prompt": "Промпт для Создания програм ( Вайб Кодинг )",
        "lbl_name": "Название программы (name.txt):",
        "lbl_desc": "Описание для YuriStore (store.json):",
        "lbl_glyph": "Символ авто-иконки:",
        "lbl_icon": "Или свой файл иконки:",
        "btn_pick_icon": "Выбрать PNG/SVG",
        "lbl_tpl": "Шаблон или импорт файла:",
        "btn_load_tpl": "Загрузить шаблон",
        "btn_import": "Импорт .py / .html",
        "lbl_code": "Код программы (Qt6 -> app.py, HTML -> code.ycide):",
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
        "title": "YuriUI App Maker v1.0 (.ypkg • Qt6)",
        "btn_prompt": "Промпт для Створення програм ( Вайб Кодінг )",
        "lbl_name": "Назва програми (name.txt):",
        "lbl_desc": "Опис для YuriStore (store.json):",
        "lbl_glyph": "Символ авто-іконки:",
        "lbl_icon": "Або свій файл іконки:",
        "btn_pick_icon": "Обрати PNG/SVG",
        "lbl_tpl": "Шаблон або імпорт файлу:",
        "btn_load_tpl": "Завантажити шаблон",
        "btn_import": "Імпорт .py / .html",
        "lbl_code": "Код програми (Qt6 -> app.py, HTML -> code.ycide):",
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
        "title": "YuriUI App Maker v1.0 (.ypkg • Qt6)",
        "btn_prompt": "Prompt for App Creation ( Vibe Coding )",
        "lbl_name": "App Name (name.txt):",
        "lbl_desc": "Description for YuriStore (store.json):",
        "lbl_glyph": "Auto-icon glyph:",
        "lbl_icon": "Or custom icon file:",
        "btn_pick_icon": "Choose PNG/SVG",
        "lbl_tpl": "Template or import file:",
        "btn_load_tpl": "Load Template",
        "btn_import": "Import .py / .html",
        "lbl_code": "App Code (Qt6 -> app.py, HTML -> code.ycide):",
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


class CreatorWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.cfg = load_creator_settings()
        self.setWindowTitle("YuriUI App Maker v1.0 (.ypkg • Qt6)")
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
        lay = QVBoxLayout(self.create_tab)
        lay.setContentsMargins(18, 18, 18, 18)
        lay.setSpacing(10)

        top_row = QHBoxLayout()
        self.lbl_title = QLabel()
        self.lbl_title.setFont(QFont("Sans", 15, QFont.Weight.Bold))
        self.btn_prompt = QPushButton()
        self.btn_prompt.setFixedHeight(38)
        self.btn_prompt.setStyleSheet("background: #6c8cff; color: #fff; font-weight: bold; border-radius: 10px; padding: 0 12px;")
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
        self.desc_in = QLineEdit("Приложение для YuriUI на Qt6")
        col_desc.addWidget(self.desc_in)

        col_glyph = QVBoxLayout()
        self.lbl_glyph = QLabel()
        col_glyph.addWidget(self.lbl_glyph)
        self.glyph_in = QLineEdit("Y")
        self.glyph_in.setFixedWidth(90)
        col_glyph.addWidget(self.glyph_in)

        col_icon = QVBoxLayout()
        self.lbl_icon = QLabel()
        col_icon.addWidget(self.lbl_icon)
        self.btn_pick_icon = QPushButton()
        self.btn_pick_icon.clicked.connect(self.pick_icon)
        col_icon.addWidget(self.btn_pick_icon)

        row_meta.addLayout(col_name, 1)
        row_meta.addLayout(col_desc, 2)
        row_meta.addLayout(col_glyph)
        row_meta.addLayout(col_icon)
        lay.addLayout(row_meta)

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
        self.btn_build.setStyleSheet("background: #18bfa5; color: #071514; font-weight: bold; border-radius: 10px;")
        self.btn_build.clicked.connect(self.export_ypkg)

        row3.addWidget(self.btn_build)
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
            self.setStyleSheet("QMainWindow, QWidget { background: #141824; color: #f3f6ff; } QLineEdit, QComboBox, QSpinBox { background: #1f273d; color: #fff; border: 1px solid #354266; border-radius: 8px; padding: 6px; }")
            self.code_edit.setStyleSheet(f"font-family: monospace; font-size: {fs}px; background: #0b0f1a; color: #eef3ff; border-radius: 10px; padding: 8px;")
        else:
            self.setStyleSheet("QMainWindow, QWidget { background: #eef2fb; color: #11182c; } QLineEdit, QComboBox, QSpinBox { background: #ffffff; color: #111; border: 1px solid #cbd5e1; border-radius: 8px; padding: 6px; }")
            self.code_edit.setStyleSheet(f"font-family: monospace; font-size: {fs}px; background: #ffffff; color: #11182c; border: 1px solid #cbd5e1; border-radius: 10px; padding: 8px;")

    def pick_icon(self):
        p, _ = QFileDialog.getOpenFileName(self, "Icon", "", "Images (*.png *.svg)")
        if p:
            self.icon_path = p

    def import_code(self):
        p, _ = QFileDialog.getOpenFileName(self, "Code", "", "Code (*.py *.html *.htm *.ycide)")
        if p:
            self.code_edit.setPlainText(Path(p).read_text(encoding="utf-8", errors="replace"))

    def export_ypkg(self):
        name = self.name_in.text().strip() or "MyYuriApp"
        slug = "".join(c if c.isalnum() or c in "-_" else "_" for c in name.lower())
        out_path, _ = QFileDialog.getSaveFileName(self, "Save .ypkg", f"{slug}.ypkg", "YuriUI Package (*.ypkg)")
        if not out_path:
            return
        code = self.code_edit.toPlainText()
        if not code.strip():
            QMessageBox.warning(self, "Error", "Код программы пустой!")
            return
        is_qt6_py = "class YuriApp" in code or "PyQt6" in code
        if is_qt6_py:
            try:
                compile(code, "app.py", "exec")
            except SyntaxError as exc:
                QMessageBox.critical(self, "Syntax Error", f"Ошибка в Python-коде (строка {exc.lineno}):\n{exc.msg}")
                return
        code_filename = "app.py" if is_qt6_py else "code.ycide"

        with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("name.txt", name)
            zf.writestr(code_filename, code)
            if self.icon_path and os.path.exists(self.icon_path):
                ext = Path(self.icon_path).suffix.lower()
                zf.write(self.icon_path, arcname=f"icon{ext}")
            else:
                zf.writestr("icon.svg", make_svg_icon(self.glyph_in.text().strip() or "Y", self.cfg.get("icon_bg", "#181818")))
        QMessageBox.information(self, "OK", f"Saved ({code_filename}):\n{out_path}")



if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = CreatorWindow()
    w.show()
    sys.exit(app.exec())
