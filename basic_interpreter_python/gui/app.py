"""
gui/app.py
==========
Графический интерфейс интерпретатора на Tkinter.

Возможности:
  * редактор кода с нумерацией строк (gutter), подсветкой синтаксиса,
    буфером обмена (Ctrl+C/V/X/A, правая/средняя кнопка мыши);
  * панели «ПОЛИЗ», «Переменные», «Вывод»;
  * кнопки Запустить / Продолжить / Шаг / Breakpoint / Сброс / Тема;
  * масштабирование Ctrl+колесо мыши;
  * точки останова по клику на gutter;
  * редактирование значений переменных двойным кликом;
  * обработка ошибок лексера/парсера/семантики/выполнения с подсветкой строки.
"""

import re
import tkinter as tk
from tkinter import filedialog, messagebox, ttk, simpledialog
import traceback

from frontend.lexer import Lexer, LexerError
from frontend.parser import Parser, ParseError
from frontend.ast_hooks import SemanticError
from backend.interpreter import Interpreter, InterpreterError
from backend.debugger import Debugger
from core.poliz import disassemble, Op
from core.symbol_table import VarType, Symbol


# ============================================================
# ЦВЕТОВЫЕ ТЕМЫ
# ============================================================
# Словарь с наборами цветов для тёмной и светлой тем.
# Ключи одинаковые, значения — hex-цвета для соответствующих виджетов.
THEMES = {
    "dark": {
        "name": "dark", "bg": "#1e1e1e", "fg": "#d4d4d4", "sel_bg": "#264f78",
        "editor_bg": "#1e1e1e", "editor_fg": "#d4d4d4", "gutter_bg": "#252526",
        "gutter_fg": "#858585", "insert_bg": "white", "kw": "#569cd6",
        "str": "#ce9178", "num": "#b5cea8", "comment": "#6a9955", "bp": "#ff4444",
        "cur_line_mark": "#ffd700", "cur_line_bg": "#2a2d2e", "err_line_bg": "#5a1d1d",
        "err_line_fg": "#ffcccc", "err_mark": "#ffaa00", "poliz_bg": "#1e1e1e",
        "poliz_fg": "#dcdcdc", "out_bg": "#1e1e1e", "out_fg": "#dcdcdc",
        "button_bg": "#333333", "button_active": "#444444", "button_fg": "#d4d4d4",
        "notebook_tab": "#2d2d2d", "notebook_sel": "#1e1e1e", "notebook_fg": "#d4d4d4",
        "notebook_sel_fg": "white", "tree_bg": "#252526", "tree_fg": "#d4d4d4",
        "tree_head_bg": "#333333", "tree_head_fg": "white", "status_bg": "#007acc",
        "status_fg": "white",
    },
    "light": {
        "name": "light", "bg": "#f5f5f5", "fg": "#1e1e1e", "sel_bg": "#add6ff",
        "editor_bg": "#ffffff", "editor_fg": "#1e1e1e", "gutter_bg": "#ececec",
        "gutter_fg": "#808080", "insert_bg": "black", "kw": "#0000ff",
        "str": "#a31515", "num": "#098658", "comment": "#008000", "bp": "#d40000",
        "cur_line_mark": "#b8860b", "cur_line_bg": "#e8f0fe", "err_line_bg": "#ffd6d6",
        "err_line_fg": "#8b0000", "err_mark": "#e6a700", "poliz_bg": "#ffffff",
        "poliz_fg": "#1e1e1e", "out_bg": "#ffffff", "out_fg": "#1e1e1e",
        "button_bg": "#e1e1e1", "button_active": "#cfcfcf", "button_fg": "#1e1e1e",
        "notebook_tab": "#e1e1e1", "notebook_sel": "#f5f5f5", "notebook_fg": "#1e1e1e",
        "notebook_sel_fg": "black", "tree_bg": "#ffffff", "tree_fg": "#1e1e1e",
        "tree_head_bg": "#e1e1e1", "tree_head_fg": "#1e1e1e", "status_bg": "#007acc",
        "status_fg": "white",
    },
}

# Базовые размеры шрифтов при масштабе 1.0
BASE_MAIN_SIZE = 14
BASE_UI_SIZE = 12

# Параметры масштабирования
ZOOM_STEP = 0.1
ZOOM_MIN = 0.5
ZOOM_MAX = 3.0

# Список ключевых слов для подсветки синтаксиса.
# Включает END (отдельно), чтобы подсвечивать «END FUNCTION»/«END SELECT».
KW_LIST = ["DIM", "AS", "INTEGER", "REAL", "STRING", "IF", "THEN", "ELSE", "ENDIF",
           "DO", "LOOP", "WHILE", "UNTIL", "FOR", "TO", "STEP", "NEXT", "SELECT",
           "CASE", "ENDSELECT", "GOTO", "RETURN", "FUNCTION", "ENDFUNCTION",
           "PRINT", "INPUT", "CALL", "AND", "OR", "NOT", "END"]

# Служебные префиксы переменных, которые нельзя редактировать в таблице
SERVICE_PREFIXES = ('__for_limit_', '__for_step_', '__select_')


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("BASIC Interpreter — вариант 3-2-1-A")
        self.geometry("1300x850")

        # Текущая тема
        self.theme_name = "dark"
        self.colors = THEMES[self.theme_name]

        # Ссылки на интерпретатор и отладчик (создаются после компиляции)
        self.interp = None
        self.dbg = None

        # Строка с ошибкой (для подсветки в gutter)
        self.error_line = None

        # Масштаб
        self.zoom = 1.0
        self._zoom_widgets = []

        # Базовый стиль ttk
        ttk.Style(self).theme_use('clam')

        self._build_style()
        self._build_ui()
        self._setup_tags()
        self._apply_theme()

        # Привязка событий редактора
        self.editor.bind("<KeyRelease>", self._highlight_syntax)
        self.editor.bind("<KeyRelease>", self._on_editor_key, add="+")
        self.editor.bind("<<Modified>>", self._on_editor_modified)
        self.editor.edit_modified(False)

        self._bind_zoom()

    # ============================================================
    # 0. ШРИФТЫ И МАСШТАБ
    # ============================================================
    def _font_main(self, bold=False):
        """Шрифт редактора/вывода с учётом масштаба."""
        size = max(6, round(BASE_MAIN_SIZE * self.zoom))
        return ("Consolas", size, "bold") if bold else ("Consolas", size)

    def _font_ui(self, bold=False):
        """Шрифт интерфейса (кнопки, таблица, статус) с учётом масштаба."""
        size = max(6, round(BASE_UI_SIZE * self.zoom))
        return ("Segoe UI", size, "bold") if bold else ("Segoe UI", size)

    def _bind_zoom(self):
        """Привязка Ctrl+колесо мыши (Windows) и Button-4/5 (Linux)."""
        self.bind_all("<Control-MouseWheel>", self._on_ctrl_wheel)
        self.bind_all("<Control-Button-4>",
                      lambda e: self._apply_zoom(self.zoom + ZOOM_STEP))
        self.bind_all("<Control-Button-5>",
                      lambda e: self._apply_zoom(self.zoom - ZOOM_STEP))

    def _on_ctrl_wheel(self, event):
        """Обработчик Ctrl+колесо мыши."""
        if event.delta > 0:
            self._apply_zoom(self.zoom + ZOOM_STEP)
        else:
            self._apply_zoom(self.zoom - ZOOM_STEP)
        return "break"

    def _apply_zoom(self, new_zoom):
        """Применить новый масштаб: перестроить стили, обновить шрифты и gutter."""
        new_zoom = max(ZOOM_MIN, min(ZOOM_MAX, new_zoom))
        if abs(new_zoom - self.zoom) < 1e-3:
            return
        self.zoom = new_zoom
        self._build_style()
        for widget, provider in self._zoom_widgets:
            try:
                widget.configure(font=provider())
            except tk.TclError:
                pass
        self._setup_tags()
        self._redraw_gutter()
        self.status.set(f"Масштаб: {int(round(self.zoom * 100))}%")

    # ============================================================
    # 1. ТЕМА
    # ============================================================
    def toggle_theme(self):
        """Переключить тёмную/светлую тему."""
        self.theme_name = "light" if self.theme_name == "dark" else "dark"
        self.colors = THEMES[self.theme_name]
        self._apply_theme()
        self.status.set(
            f"Тема: {'светлая' if self.theme_name == 'light' else 'тёмная'}")

    def _apply_theme(self):
        """Применить цвета текущей темы ко всем виджетам."""
        c = self.colors
        self.configure(bg=c["bg"])
        self._build_style()
        self.editor.configure(bg=c["editor_bg"], fg=c["editor_fg"],
                              insertbackground=c["insert_bg"], selectbackground=c["sel_bg"])
        self.poliz_view.configure(bg=c["poliz_bg"], fg=c["poliz_fg"],
                                  insertbackground=c["insert_bg"], selectbackground=c["sel_bg"])
        self.out.configure(bg=c["out_bg"], fg=c["out_fg"],
                           insertbackground=c["insert_bg"], selectbackground=c["sel_bg"])
        self.gutter.configure(bg=c["gutter_bg"])
        self.status_bar.configure(bg=c["status_bg"], fg=c["status_fg"])
        try:
            self.editor_menu.configure(
                bg=c["bg"], fg=c["fg"], activebackground=c["sel_bg"], activeforeground=c["fg"])
        except (AttributeError, tk.TclError):
            pass
        self._setup_tags()
        self._redraw_gutter()

    # ============================================================
    # 2. СТИЛЬ
    # ============================================================
    def _build_style(self):
        """Настроить стили ttk для текущей темы и масштаба."""
        c = self.colors
        style = ttk.Style(self)
        style.configure("TFrame", background=c["bg"])
        style.configure(
            "TLabel", background=c["bg"], foreground=c["fg"], font=self._font_ui())
        style.configure("TButton", background=c["button_bg"],
                        foreground=c["button_fg"], font=self._font_ui(), borderwidth=1)
        style.map("TButton", background=[('active', c["button_active"])])
        style.configure("TNotebook", background=c["bg"], borderwidth=0)
        style.configure("TNotebook.Tab", background=c["notebook_tab"], foreground=c["notebook_fg"], padding=[
                        10, 5], font=self._font_ui())
        style.map("TNotebook.Tab", background=[('selected', c["notebook_sel"])], foreground=[
                  ('selected', c["notebook_sel_fg"])])
        rowheight = max(20, round(25 * self.zoom))
        style.configure("Treeview", background=c["tree_bg"], foreground=c["tree_fg"],
                        fieldbackground=c["tree_bg"], font=self._font_main(), rowheight=rowheight)
        style.configure("Treeview.Heading", background=c["tree_head_bg"],
                        foreground=c["tree_head_fg"], font=self._font_ui(bold=True))
        style.map("Treeview", background=[('selected', c["sel_bg"])])
        style.configure("TSeparator", background=c["bg"])

    # ============================================================
    # 3. РАЗМЕТКА
    # ============================================================
    def _build_ui(self):
        """
        Создать всё окно:
          - панель инструментов;
          - левая часть: редактор с gutter и скроллбаром;
          - правая часть: Notebook (ПОЛИЗ / Переменные / Вывод);
          - статус-бар снизу.
        """
        main_frame = ttk.Frame(self)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        paned = ttk.PanedWindow(main_frame, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True)
        left_frame = ttk.Frame(paned)
        paned.add(left_frame, weight=1)

        # --- Панель инструментов ---
        tb = ttk.Frame(left_frame)
        tb.pack(fill=tk.X, pady=(0, 5))
        btn_cfg = {"width": 13, "padding": 7}
        ttk.Button(tb, text="📂 Загрузить", command=self.load,
                   **btn_cfg).pack(side=tk.LEFT, padx=2)
        ttk.Button(tb, text="💾 Сохранить", command=self.save,
                   **btn_cfg).pack(side=tk.LEFT, padx=2)
        ttk.Button(tb, text="📋 Вставить", command=self._clipboard_paste,
                   **btn_cfg).pack(side=tk.LEFT, padx=2)
        ttk.Separator(tb, orient=tk.VERTICAL).pack(
            side=tk.LEFT, fill=tk.Y, padx=5)
        ttk.Button(tb, text="▶ Запустить", command=self.run,
                   **btn_cfg).pack(side=tk.LEFT, padx=2)
        ttk.Button(tb, text="⏩ Продолжить", command=self.cont,
                   **btn_cfg).pack(side=tk.LEFT, padx=2)
        ttk.Button(tb, text="⏭ Шаг", command=self.step,
                   **btn_cfg).pack(side=tk.LEFT, padx=2)
        ttk.Button(tb, text="🔴 Breakpoint", command=self.toggle_bp,
                   **btn_cfg).pack(side=tk.LEFT, padx=2)
        ttk.Button(tb, text="⏹ Сброс", command=self.reset,
                   **btn_cfg).pack(side=tk.LEFT, padx=2)
        ttk.Separator(tb, orient=tk.VERTICAL).pack(
            side=tk.LEFT, fill=tk.Y, padx=5)
        ttk.Button(tb, text="🌓 Тема", command=self.toggle_theme,
                   **btn_cfg).pack(side=tk.LEFT, padx=2)

        # --- Редактор + gutter + скроллбар ---
        editor_frame = ttk.Frame(left_frame)
        editor_frame.pack(fill=tk.BOTH, expand=True)
        self.gutter = tk.Canvas(editor_frame, width=max(
            24, round(28 * self.zoom)), highlightthickness=0, cursor="hand2")
        self.gutter.pack(side=tk.LEFT, fill=tk.Y)
        self.editor = tk.Text(editor_frame, wrap='none', font=self._font_main(
        ), insertbackground=self.colors["insert_bg"], selectbackground=self.colors["sel_bg"], undo=True)
        self.editor.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Буфер обмена: горячие клавиши и средняя кнопка мыши
        self.editor.bind("<Control-c>", lambda e: self._clipboard_copy())
        self.editor.bind("<Control-v>", lambda e: self._clipboard_paste())
        self.editor.bind("<Control-x>", lambda e: self._clipboard_cut())
        self.editor.bind("<Control-a>", lambda e: self._select_all())
        self.editor.bind("<Button-2>", lambda e: self._clipboard_paste())

        # Контекстное меню по правому клику
        self.editor_menu = tk.Menu(self, tearoff=0)
        self.editor_menu.add_command(
            label="Вырезать", command=self._clipboard_cut)
        self.editor_menu.add_command(
            label="Копировать", command=self._clipboard_copy)
        self.editor_menu.add_command(
            label="Вставить", command=self._clipboard_paste)
        self.editor_menu.add_separator()
        self.editor_menu.add_command(
            label="Выделить всё", command=self._select_all)
        self.editor.bind("<Button-3>", self._show_editor_menu)

        scroll_y = ttk.Scrollbar(
            editor_frame, orient=tk.VERTICAL, command=self._on_scroll)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        self._scrollbar = scroll_y
        self.editor.config(yscrollcommand=self._on_yscroll)

        # Клик по gutter — поставить/снять точку останова
        self.gutter.bind("<Button-1>", self._on_gutter_click)
        # Изменение размера окна — перерисовать gutter
        self.editor.bind("<Configure>", lambda e: self._redraw_gutter())
        self._zoom_widgets.append((self.editor, self._font_main))

        # --- Правая часть: Notebook ---
        right_frame = ttk.Frame(paned)
        paned.add(right_frame, weight=1)
        notebook = ttk.Notebook(right_frame)
        notebook.pack(fill=tk.BOTH, expand=True)

        # Вкладка ПОЛИЗ
        poliz_tab = ttk.Frame(notebook)
        notebook.add(poliz_tab, text="📜 ПОЛИЗ")
        self.poliz_view = tk.Text(
            poliz_tab, wrap='none', font=self._font_main(), state=tk.DISABLED)
        self.poliz_view.pack(fill=tk.BOTH, expand=True)
        self._zoom_widgets.append((self.poliz_view, self._font_main))

        # Вкладка Переменные
        vars_tab = ttk.Frame(notebook)
        notebook.add(vars_tab, text="📊 Переменные")
        self.vars_view = ttk.Treeview(vars_tab, columns=(
            'name', 'type', 'value'), show='headings')
        self.vars_view.heading('name', text="Имя")
        self.vars_view.heading('type', text="Тип")
        self.vars_view.heading('value', text="Значение")
        self.vars_view.column('name', width=100)
        self.vars_view.column('type', width=100)
        self.vars_view.column('value', width=100)
        self.vars_view.pack(fill=tk.BOTH, expand=True)
        self.vars_view.bind("<Double-1>", self._on_var_double_click)

        # Вкладка Вывод
        out_tab = ttk.Frame(notebook)
        notebook.add(out_tab, text="📤 Вывод")
        self.out = tk.Text(out_tab, wrap='word',
                           font=self._font_main(), state=tk.DISABLED)
        self.out.pack(fill=tk.BOTH, expand=True)
        self._zoom_widgets.append((self.out, self._font_main))

        # --- Статус-бар ---
        self.status = tk.StringVar(value="Готов")
        self.status_bar = tk.Label(
            self, textvariable=self.status, font=self._font_ui(), anchor="w", padx=10)
        self.status_bar.pack(fill=tk.X, side=tk.BOTTOM)
        self._zoom_widgets.append((self.status_bar, self._font_ui))

    # ============================================================
    # 4. ПОДСВЕТКА СИНТАКСИСА
    # ============================================================
    def _setup_tags(self):
        """Настроить теги подсветки для редактора и панели ПОЛИЗ."""
        c = self.colors
        self.editor.tag_configure(
            "kw", foreground=c["kw"], font=self._font_main(bold=True))
        self.editor.tag_configure("str", foreground=c["str"])
        self.editor.tag_configure("num", foreground=c["num"])
        self.editor.tag_configure("comment", foreground=c["comment"])
        self.editor.tag_configure("current_line", background=c["cur_line_bg"])
        self.editor.tag_configure(
            "error_line", background=c["err_line_bg"], foreground=c["err_line_fg"])
        self.poliz_view.tag_configure(
            "bp", foreground=c["bp"], font=self._font_main(bold=True))

    def _highlight_syntax(self, event=None):
        """
        Подсветить комментарии, строки, ключевые слова и числа.
        Вызывается на KeyRelease; в конце перерисовывает gutter.
        """
        for tag in ("kw", "str", "num", "comment"):
            self.editor.tag_remove(tag, "1.0", tk.END)
        src = self.editor.get("1.0", tk.END)
        for i, line in enumerate(src.split('\n')):
            line_num = i + 1
            if "'" in line:
                start = f"{line_num}.{line.index(chr(39))}"
                self.editor.tag_add("comment", start, f"{line_num}.end")
            in_str, start_str = False, None
            for j, ch in enumerate(line):
                if ch == '"':
                    if in_str:
                        self.editor.tag_add(
                            "str", f"{line_num}.{start_str}", f"{line_num}.{j+1}")
                        in_str = False
                    else:
                        in_str, start_str = True, j
            for match in re.finditer(r'\b[A-Za-z_][A-Za-z0-9_]*\b', line):
                if match.group().upper() in KW_LIST:
                    self.editor.tag_add(
                        "kw", f"{line_num}.{match.start()}", f"{line_num}.{match.end()}")
            for match in re.finditer(r'\b\d+(\.\d+)?\b', line):
                self.editor.tag_add(
                    "num", f"{line_num}.{match.start()}", f"{line_num}.{match.end()}")
        self._redraw_gutter()

    def _on_editor_key(self, event=None):
        """Дополнительный обработчик KeyRelease (перерисовать gutter)."""
        self._redraw_gutter()

    def _highlight_current_line(self, line_num):
        """Подсветить строку, соответствующую текущему PC."""
        self.editor.tag_remove("current_line", "1.0", tk.END)
        if line_num:
            start, end = f"{line_num}.0", f"{line_num}.end"
            self.editor.tag_add("current_line", start, end)
            self.editor.see(start)

    def _clear_error_highlight(self):
        """Снять подсветку строки с ошибкой."""
        self.error_line = None
        self.editor.tag_remove("error_line", "1.0", tk.END)
        self._redraw_gutter()

    def _highlight_error_line(self, line_num):
        """Подсветить строку с ошибкой (если line_num не None)."""
        self.editor.tag_remove("error_line", "1.0", tk.END)
        if not line_num:
            self.error_line = None
            self._redraw_gutter()
            return
        self.error_line = line_num
        try:
            start, end = f"{line_num}.0", f"{line_num}.end"
            self.editor.tag_add("error_line", start, end)
            self.editor.see(start)
            self.editor.mark_set(tk.INSERT, start)
            self.editor.focus_set()
        except tk.TclError:
            pass
        self._redraw_gutter()

    # ============================================================
    # 5. GUTTER
    # ============================================================
    def _line_height(self):
        """Высота строки в пикселях."""
        info = self.editor.dlineinfo("1.0")
        if info:
            return info[3]
        f = self.editor.cget("font")
        return self.editor.tk.call("font", "metrics", f, "-linespace")

    def _redraw_gutter(self):
        """
        Отрисовать gutter:
          * номера строк;
          * ● точка останова;
          * ▶ текущая строка;
          * ▍ строка с ошибкой.
        Ширина gutter рассчитывается по числу цифр.
        """
        self.gutter.delete("all")
        c = self.colors
        line_h = self._line_height()
        top_line = int(self.editor.index("@0,0").split('.')[0])
        bottom_line = int(self.editor.index(
            f"@0,{max(1, self.editor.winfo_height())}").split('.')[0])
        total_lines = int(self.editor.index("end-1c").split('.')[0])
        digits = max(2, len(str(max(1, total_lines))))
        f = self.editor.cget("font")
        char_w = self.editor.tk.call("font", "measure", f, "0")
        new_width = max(24, round((digits + 2) * char_w))
        if int(self.gutter.cget("width")) != new_width:
            self.gutter.configure(width=new_width)
        cur_line = (self.dbg.current_line() if (
            self.dbg and self.interp) else None)
        for line in range(top_line, bottom_line + 1):
            y = (line - top_line) * line_h
            self.gutter.create_text(new_width - 6, y + line_h // 2,
                                    anchor="e", text=str(line), font=f, fill=c["gutter_fg"])
        if self.dbg:
            for line in range(top_line, bottom_line + 1):
                y = (line - top_line) * line_h
                if self.dbg.is_breakpoint_line(line):
                    self.gutter.create_oval(
                        2, y + 4, 14, y + 16, fill=c["bp"], outline=c["bp"], tags=f"bp_{line}")
        if cur_line is not None and top_line <= cur_line <= bottom_line:
            y = (cur_line - top_line) * line_h
            self.gutter.create_polygon(
                2, y + 4, 2, y + 16, 10, y + 10, fill=c["cur_line_mark"], outline="")
        if (self.error_line is not None and top_line <= self.error_line <= bottom_line):
            y = (self.error_line - top_line) * line_h
            self.gutter.create_rectangle(
                2, y + 4, 6, y + 16, fill=c["err_mark"], outline=c["err_mark"])

    def _on_gutter_click(self, event):
        """Клик по gutter: переключить точку останова на строке."""
        if self.interp is None:
            if not self._compile():
                return
        line_h = self._line_height()
        top_line = int(self.editor.index("@0,0").split('.')[0])
        line = top_line + event.y // line_h
        if self.interp.pc_of_line(line) is None:
            self.status.set(f"Строка {line}: нет исполняемых инструкций")
            return
        self.dbg.toggle_breakpoint_line(line)
        self._redraw_gutter()
        self._refresh()

    def _on_yscroll(self, first, last):
        """Обновить скроллбар и gutter при прокрутке."""
        self._scrollbar.set(first, last)
        self._redraw_gutter()

    def _on_scroll(self, *args):
        """Прокрутка редактора (вызывается со скроллбара)."""
        self.editor.yview(*args)
        self._redraw_gutter()

    def _on_editor_modified(self, event=None):
        """Событие <<Modified>>: перерисовать gutter."""
        self._redraw_gutter()
        self.editor.edit_modified(False)

    # ============================================================
    # 5a. БУФЕР ОБМЕНА
    # ============================================================
    def _clipboard_copy(self):
        """Скопировать выделенный текст в буфер."""
        try:
            sel = self.editor.get(tk.SEL_FIRST, tk.SEL_LAST)
        except tk.TclError:
            return "break"
        self.clipboard_clear()
        self.clipboard_append(sel)
        self.status.set("Скопировано в буфер обмена")
        return "break"

    def _clipboard_cut(self):
        """Вырезать выделенный текст в буфер."""
        try:
            sel = self.editor.get(tk.SEL_FIRST, tk.SEL_LAST)
        except tk.TclError:
            return "break"
        self.clipboard_clear()
        self.clipboard_append(sel)
        self.editor.delete(tk.SEL_FIRST, tk.SEL_LAST)
        self._after_edit()
        self.status.set("Вырезано в буфер обмена")
        return "break"

    def _clipboard_paste(self):
        """Вставить текст из буфера (заменяя выделение, если оно есть)."""
        try:
            text = self.clipboard_get()
        except tk.TclError:
            self.status.set("Буфер обмена пуст")
            return "break"
        try:
            self.editor.delete(tk.SEL_FIRST, tk.SEL_LAST)
        except tk.TclError:
            pass
        self.editor.insert(tk.INSERT, text)
        self._after_edit()
        self.status.set(f"Вставлено символов: {len(text)}")
        return "break"

    def _select_all(self):
        """Выделить весь текст в редакторе."""
        self.editor.tag_add(tk.SEL, "1.0", "end-1c")
        self.editor.mark_set(tk.INSERT, "1.0")
        self.editor.see(tk.INSERT)
        return "break"

    def _after_edit(self):
        """Обновить подсветку и gutter после программного изменения текста."""
        self._highlight_syntax()
        self._redraw_gutter()
        self.editor.edit_modified(False)

    def _show_editor_menu(self, event):
        """Показать контекстное меню по правому клику (Button-3)."""
        if getattr(event, "num", None) == 2:
            return "break"
        try:
            self.editor_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.editor_menu.grab_release()
        return "break"

    # ============================================================
    # 6. РЕДАКТИРОВАНИЕ ПЕРЕМЕННЫХ
    # ============================================================
    def _find_symbol(self, name):
        """Найти Symbol по имени в таблице символов."""
        if self.interp is None:
            return None
        for _, chain in self.interp.symtab.dump():
            for s in chain:
                if s.name == name:
                    return s
        return None

    def _is_editable_symbol(self, sym):
        """Можно ли редактировать значение данного символа."""
        if sym is None or sym.is_function:
            return False
        if sym.name.startswith(SERVICE_PREFIXES):
            return False
        return True

    def _on_var_double_click(self, event):
        """
        Двойной клик по строке таблицы переменных:
        диалог ввода нового значения с проверкой типа.
        """
        if self.interp is None:
            if not self._compile():
                return
        row_id = self.vars_view.identify_row(event.y)
        if not row_id:
            return
        values = self.vars_view.item(row_id, 'values')
        if not values:
            return
        name = values[0]
        sym = self._find_symbol(name)
        if not self._is_editable_symbol(sym):
            self.status.set(f"Переменная {name!r} не может быть изменена")
            return
        current = '' if sym.value is None else str(sym.value)
        prompt = (
            f"Новое значение для {name} ({sym.vtype.value}):\nтекущее: {current if current else '—'}")
        new_text = simpledialog.askstring(
            "Изменить значение", prompt, initialvalue=current, parent=self)
        if new_text is None:
            return
        try:
            new_value = self._convert_value(new_text, sym.vtype)
        except ValueError as e:
            messagebox.showerror("Неверное значение", str(e))
            return
        sym.value = new_value
        self.status.set(
            f"Переменная {name} = {sym.value!r} ({sym.vtype.value})")
        self._refresh()

    def _convert_value(self, text, vtype):
        """Преобразовать строку ввода к типу переменной."""
        text = text.strip()
        if vtype == VarType.INT:
            try:
                return int(text)
            except ValueError:
                raise ValueError(f"Ожидалось целое число, получено {text!r}")
        if vtype == VarType.REAL:
            try:
                return float(text)
            except ValueError:
                raise ValueError(
                    f"Ожидалось вещественное число, получено {text!r}")
        return text

    # ============================================================
    # 7. ФАЙЛЫ
    # ============================================================
    def load(self):
        """Загрузить .bas-файл в редактор."""
        p = filedialog.askopenfilename(
            filetypes=[("BASIC", "*.bas"), ("All", "*.*")])
        if p:
            self.editor.delete('1.0', tk.END)
            with open(p, encoding='utf-8') as f:
                self.editor.insert('1.0', f.read())
            self._clear_error_highlight()
            self._highlight_syntax()
            self._redraw_gutter()

    def save(self):
        """Сохранить текст редактора в .bas-файл."""
        p = filedialog.asksaveasfilename(defaultextension=".bas")
        if p:
            with open(p, 'w', encoding='utf-8') as f:
                f.write(self.editor.get('1.0', tk.END))

    # ============================================================
    # 8. ВЫПОЛНЕНИЕ
    # ============================================================
    def _gui_input(self, prompt):
        """Функция ввода, вызываемая интерпретатором для INPUT (диалоговое окно)."""
        res = simpledialog.askstring("Ввод данных", prompt, parent=self)
        return res

    def _compile(self):
        """
        Скомпилировать текст редактора:
          Lexer -> tokens;
          Parser -> poliz, symtab, line_map;
          Interpreter с input_func=self._gui_input;
          Debugger + перенос старых точек останова.
        """
        src = self.editor.get('1.0', tk.END)
        self._clear_error_highlight()
        try:
            tokens = Lexer(src).tokenize()
            poliz, symtab, line_map = Parser(tokens).parse()
        except (LexerError, ParseError, SemanticError) as e:
            line = getattr(e, 'line', None)
            self._highlight_error_line(line)
            self.status.set(
                f"Ошибка компиляции: строка {line}" if line else "Ошибка компиляции")
            messagebox.showerror("Ошибка компиляции", str(e))
            return None
        except Exception as e:
            traceback.print_exc()
            self.status.set("Внутренняя ошибка компиляции (см. консоль)")
            messagebox.showerror(
                "Внутренняя ошибка", f"{type(e).__name__}: {e}\n\nПодробности в консоли.")
            return None

        old_bps = self.dbg.breakpoints if self.dbg else set()
        self.interp = Interpreter(
            poliz, symtab, line_map, input_func=self._gui_input)
        self.dbg = Debugger(self.interp)
        self.dbg.breakpoints = {
            ln for ln in old_bps if self.interp.pc_of_line(ln) is not None}
        self._refresh()
        self._redraw_gutter()
        return True

    def _handle_run_error(self, e: InterpreterError):
        """Показать ошибку выполнения и подсветить строку."""
        line = getattr(e, 'line', None)
        if line is None and self.interp is not None:
            line = self.interp.line_of_pc(e.pc)
        self._highlight_error_line(line)
        self.status.set(
            f"Ошибка выполнения: строка {line}" if line else "Ошибка выполнения")
        messagebox.showerror("Ошибка выполнения", str(e))

    def run(self):
        """Скомпилировать и запустить выполнение до точки останова или конца."""
        if not self._compile():
            return
        self.editor.tag_remove("current_line", "1.0", tk.END)
        try:
            result = self.dbg.run_until_breakpoint()
            if result == 'breakpoint':
                line = self.dbg.current_line()
                self.status.set(f"Пауза: строка {line}, PC={self.interp.pc}")
                self._highlight_current_line(line)
        except InterpreterError as e:
            self._handle_run_error(e)
        except Exception as e:
            traceback.print_exc()
            messagebox.showerror("Ошибка", str(e))
        self._refresh()
        self._redraw_gutter()

    def cont(self):
        """Продолжить выполнение после паузы."""
        if self.interp is None:
            return self.run()
        if self.interp.finished or self.interp.pc >= len(self.interp.poliz):
            return self.run()
        try:
            result = self.dbg.run_until_breakpoint()
            if result == 'breakpoint':
                line = self.dbg.current_line()
                self.status.set(f"Пауза: строка {line}, PC={self.interp.pc}")
                self._highlight_current_line(line)
            else:
                self.status.set("Программа завершена")
                self._highlight_current_line(None)
        except InterpreterError as e:
            self._handle_run_error(e)
        except Exception as e:
            traceback.print_exc()
            messagebox.showerror("Ошибка", str(e))
        self._refresh()
        self._redraw_gutter()

    def step(self):
        """Выполнить одну инструкцию (пошаговый режим)."""
        if self.interp is None:
            if not self._compile():
                return
        try:
            self.dbg.step()
            line = self.dbg.current_line()
            if line is not None:
                self._highlight_current_line(line)
        except InterpreterError as e:
            self._handle_run_error(e)
        except Exception as e:
            traceback.print_exc()
            messagebox.showerror("Ошибка", str(e))
        self._refresh()
        self._redraw_gutter()

    def toggle_bp(self):
        """Поставить/снять точку останова на текущей строке."""
        if self.interp is None:
            if not self._compile():
                return
        line = self.dbg.current_line()
        if line is None:
            return
        self.dbg.toggle_breakpoint_line(line)
        self._refresh()
        self._redraw_gutter()

    def reset(self):
        """Сбросить состояние интерпретатора, панели и подсветку."""
        self.interp = None
        self.dbg = None
        self._clear_error_highlight()
        for view in (self.poliz_view, self.out):
            view.config(state=tk.NORMAL)
            view.delete('1.0', tk.END)
            view.config(state=tk.DISABLED)
        self.vars_view.delete(*self.vars_view.get_children())
        self.editor.tag_remove("current_line", "1.0", tk.END)
        self._redraw_gutter()
        self.status.set("Сброс")

    # ============================================================
    # 9. ОБНОВЛЕНИЕ ПАНЕЛЕЙ
    # ============================================================
    def _refresh(self):
        """
        Обновить панели:
          * ПОЛИЗ (с '>>' текущей инструкцией и '●' брейкпоинтами);
          * Переменные (имя, тип, значение);
          * Вывод;
          * строку статуса.
        """
        if self.interp is None:
            return
        self.poliz_view.config(state=tk.NORMAL)
        self.poliz_view.delete('1.0', tk.END)
        bps = self.dbg.breakpoints if self.dbg else set()
        for i, ins in enumerate(self.interp.poliz):
            mark = '>>' if i == self.interp.pc else '  '
            line = self.interp.line_of_pc(i)
            bp_mark = '●' if line in bps else ' '
            args = ' '.join(map(str, ins[1:]))
            self.poliz_view.insert(
                tk.END, f"{mark} {bp_mark} {i:04d}  {ins[0]:<10} {args}\n")
            if line in bps:
                row = int(self.poliz_view.index("end-1c").split('.')[0])
                self.poliz_view.tag_add("bp", f"{row}.3", f"{row}.4")
        self.poliz_view.config(state=tk.DISABLED)

        self.vars_view.delete(*self.vars_view.get_children())
        for _, chain in self.interp.symtab.dump():
            for s in chain:
                if s.is_function:
                    continue
                val = s.value if s.value is not None else "—"
                self.vars_view.insert(
                    '', tk.END, values=(s.name, s.vtype.value, val))

        self.out.config(state=tk.NORMAL)
        self.out.delete('1.0', tk.END)
        self.out.insert('1.0', '\n'.join(self.interp.output))
        self.out.config(state=tk.DISABLED)

        line = self.interp.line_of_pc(self.interp.pc)
        self.status.set(
            f"PC: {self.interp.pc:03d} | строка: {line} | Стек: {self.interp.stack} | Точек останова: {len(bps)}")
