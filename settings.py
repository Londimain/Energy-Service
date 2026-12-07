import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import sqlite3
from datetime import datetime

from config import load_config, save_config
from icons import set_app_icon


class SettingsWindow:
    def __init__(self, parent, current_path, on_save):
        self.top = tk.Toplevel(parent)
        self.top.withdraw()  # Скрываем окно до полной загрузки

        self.top.title("Настройки")
        self.top.geometry("550x300")
        self.top.configure(bg='#2b2b2b')
        self.top.resizable(False, False)
        set_app_icon(self.top)

        self.top.grab_set()
        self.on_save = on_save

        # Локальный конфиг (UI-настройки: последний выбранный год)
        self.local_config = load_config()

        # Нормы ТЭР загружаем из общей БД
        self.ter_norms = self._load_norms_from_db(current_path)

        # Одноразовая миграция: если в БД норм нет, а в старом локальном конфиге есть
        if not self.ter_norms:
            old_norms = self.local_config.get('ter_norms', {})
            migrated = {k: v for k, v in old_norms.items() if k != 'last_selected_year'}
            if migrated:
                self.ter_norms = migrated
                if self._save_norms_to_db(current_path):
                    self.local_config.pop('ter_norms', None)
                    save_config(self.local_config)

        # --- Блок 1: Путь к БД ---
        tk.Label(
            self.top,
            text="Путь к файлу базы данных (Energy.db):",
            bg='#2b2b2b',
            fg='#ffffff',
            font=('Segoe UI', 11, 'bold')
        ).pack(anchor='w', padx=15, pady=(15, 5))

        self.path_var = tk.StringVar(value=current_path)
        self.entry = ttk.Entry(self.top, textvariable=self.path_var, font=('Segoe UI', 10))
        self.entry.pack(fill='x', padx=15, pady=(0, 5))

        # Enter в поле пути вызывает сохранение
        self.entry.bind('<Return>', lambda e: self.save())

        self._bind_clipboard_shortcuts(self.top)
        self._bind_clipboard_shortcuts(self.entry)

        # --- Блок 2: Кнопки управления путем (Обзор / Локальная) ---
        path_btn_frame = ttk.Frame(self.top, style='TFrame')
        path_btn_frame.pack(fill='x', padx=15, pady=5)
        path_btn_frame.columnconfigure(0, weight=1, uniform="btn")
        path_btn_frame.columnconfigure(1, weight=1, uniform="btn")

        ttk.Button(path_btn_frame, text="Обзор...", command=self.browse, style='Action.TButton').grid(
            row=0, column=0, padx=(0, 5), sticky="ew", ipady=2)
        ttk.Button(path_btn_frame, text="Использовать локальную", command=self.use_local, style='Action.TButton').grid(
            row=0, column=1, padx=(5, 0), sticky="ew", ipady=2)

        # --- Блок 3: Нормы ТЭР ---
        norms_frame = tk.LabelFrame(self.top, text=" Нормы ТЭР для источника тепловой энергии (Гкал) ",
                                    bg='#2b2b2b', fg='#ffffff', font=('Segoe UI', 10, 'bold'))
        norms_frame.pack(fill='x', padx=15, pady=10)

        # Выбор года
        year_frame = tk.Frame(norms_frame, bg='#2b2b2b')
        year_frame.pack(fill='x', padx=10, pady=(5, 0))

        tk.Label(year_frame, text="Год:", bg='#2b2b2b', fg='#ffffff', font=('Segoe UI', 10)).pack(side=tk.LEFT)

        self.year_var = tk.StringVar()
        self.year_combo = ttk.Combobox(year_frame, textvariable=self.year_var, width=8, state="readonly")
        self.year_combo['values'] = [str(y) for y in range(2020, 2041)]
        self.year_combo.pack(side=tk.LEFT, padx=5)

        self.year_combo.bind("<<ComboboxSelected>>", self._on_year_select)

        # Поля для 4 кварталов
        q_frame = tk.Frame(norms_frame, bg='#2b2b2b')
        q_frame.pack(fill='x', padx=10, pady=(5, 10))

        self.q_vars = [tk.StringVar() for _ in range(4)]
        for i in range(4):
            col_frame = tk.Frame(q_frame, bg='#2b2b2b')
            col_frame.pack(side=tk.LEFT, expand=True, fill='x', padx=2)

            tk.Label(col_frame, text=f"{i+1} квартал", bg='#2b2b2b', fg='#ffffff',
                     font=('Segoe UI', 9), anchor='center').pack(fill='x')

            entry = ttk.Entry(col_frame, textvariable=self.q_vars[i], width=10, font=('Segoe UI', 10), justify='center')
            entry.pack(fill='x', padx=2, pady=(2, 0))

            entry.bind('<Delete>', lambda e, idx=i: self.q_vars[idx].set(""))
            entry.bind('<Return>', lambda e: self.save())

            self._bind_clipboard_shortcuts(entry)

        # Выбираем текущий год компьютера по умолчанию. 
        # Если текущего года нет в списке, берем последний сохраненный или первый из списка.
        current_year = str(datetime.now().year)
        saved_year = self.local_config.get('last_selected_year')
        if current_year in self.year_combo['values']:
            self.year_var.set(current_year)
        elif saved_year and saved_year in self.year_combo['values']:
            self.year_var.set(saved_year)
        else:
            self.year_var.set(self.year_combo['values'][0])

        self.current_year = self.year_var.get()
        self._load_year_data()

        # --- Блок 4: Кнопки сохранения ---
        action_btn_frame = ttk.Frame(self.top, style='TFrame')
        action_btn_frame.pack(fill='x', padx=15, pady=(5, 10))

        action_btn_frame.columnconfigure(0, weight=1, uniform="btn")
        action_btn_frame.columnconfigure(1, weight=1, uniform="btn")

        ttk.Button(action_btn_frame, text="Сохранить", command=self.save, style='Action.TButton').grid(
            row=0, column=0, padx=(0, 5), sticky="ew", ipady=2)
        ttk.Button(action_btn_frame, text="Отмена", command=self.top.destroy, style='Action.TButton').grid(
            row=0, column=1, padx=(5, 0), sticky="ew", ipady=2)

        # Центрируем окно перед показом
        self.top.update_idletasks()
        x = (self.top.winfo_screenwidth() // 2) - (550 // 2)
        y = (self.top.winfo_screenheight() // 2) - (300 // 2)
        self.top.geometry(f'+{x}+{y}')

        self.top.deiconify()
        self.entry.focus_set()

    def _load_norms_from_db(self, db_path):
        """Загружает нормы ТЭР из указанной БД в виде {год: {квартал: значение}}."""
        result = {}
        try:
            conn = sqlite3.connect(db_path)
            c = conn.cursor()
            c.execute('''CREATE TABLE IF NOT EXISTS ter_norms (
                            year TEXT PRIMARY KEY,
                            q1 REAL,
                            q2 REAL,
                            q3 REAL,
                            q4 REAL
                         )''')
            c.execute("SELECT year, q1, q2, q3, q4 FROM ter_norms")
            rows = c.fetchall()
            conn.commit()
            conn.close()
            for year, q1, q2, q3, q4 in rows:
                result[year] = {
                    "1": q1 if q1 is not None else "",
                    "2": q2 if q2 is not None else "",
                    "3": q3 if q3 is not None else "",
                    "4": q4 if q4 is not None else "",
                }
        except Exception as e:
            print(f"Ошибка загрузки норм ТЭР из БД: {e}")
        return result

    def _save_norms_to_db(self, db_path):
        """Сохраняет нормы ТЭР в указанную БД (перезаписывает таблицу целиком)."""
        try:
            conn = sqlite3.connect(db_path)
            c = conn.cursor()
            c.execute('''CREATE TABLE IF NOT EXISTS ter_norms (
                            year TEXT PRIMARY KEY,
                            q1 REAL,
                            q2 REAL,
                            q3 REAL,
                            q4 REAL
                         )''')
            c.execute("DELETE FROM ter_norms")

            def to_float(v):
                if v == '' or v is None:
                    return None
                try:
                    return float(v)
                except (ValueError, TypeError):
                    return None

            for year, data in self.ter_norms.items():
                if year == 'last_selected_year':
                    continue
                q1 = to_float(data.get('1', ''))
                q2 = to_float(data.get('2', ''))
                q3 = to_float(data.get('3', ''))
                q4 = to_float(data.get('4', ''))
                if q1 is None and q2 is None and q3 is None and q4 is None:
                    continue
                c.execute("INSERT INTO ter_norms (year, q1, q2, q3, q4) VALUES (?, ?, ?, ?, ?)",
                          (year, q1, q2, q3, q4))

            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Ошибка сохранения норм ТЭР в БД: {e}")
            return False

    def _bind_clipboard_shortcuts(self, widget):
        def on_ctrl_key(event):
            if not (event.state & 0x4):
                return

            k = event.keysym.lower()
            target = event.widget
            if not isinstance(target, (ttk.Entry, tk.Entry)):
                return

            if k in ('c', 'с', 'cyrillic_es') or event.keycode == 67:
                target.event_generate('<<Copy>>')
                return "break"
            elif k in ('v', 'м', 'cyrillic_em') or event.keycode == 86:
                target.event_generate('<<Paste>>')
                return "break"
            elif k in ('x', 'ч', 'cyrillic_che') or event.keycode == 88:
                target.event_generate('<<Cut>>')
                return "break"
            elif k in ('a', 'ф', 'cyrillic_ef') or event.keycode == 65:
                target.select_range(0, 'end')
                target.icursor('end')
                return "break"

        widget.bind('<Control-KeyPress>', on_ctrl_key)

    def _on_year_select(self, event=None):
        # Сохраняем введенные данные в ТОТ ГОД, который был выбран ДО смены
        self._save_year_data(self.current_year)
        # Обновляем переменную на новый выбранный год
        self.current_year = self.year_var.get()
        # Загружаем данные для нового года
        self._load_year_data()

    def _save_year_data(self, year):
        if not year:
            return
        year_data = {}
        for i in range(4):
            val = self.q_vars[i].get().strip().replace(',', '.')
            if val:
                try:
                    year_data[str(i + 1)] = float(val)
                except ValueError:
                    year_data[str(i + 1)] = ""
            else:
                year_data[str(i + 1)] = ""
        self.ter_norms[year] = year_data

    def _load_year_data(self):
        year = self.year_var.get()
        year_data = self.ter_norms.get(year, {})
        for i in range(4):
            val = year_data.get(str(i + 1), "")
            if isinstance(val, (int, float)) and val == 0:
                val = ""
            self.q_vars[i].set(str(val) if val != "" else "")

    def browse(self):
        path = filedialog.askopenfilename(
            title="Выберите файл базы данных",
            filetypes=[("SQLite Database", "*.db"), ("All Files", "*.*")]
        )
        if path:
            self.path_var.set(path)
            # Перезагружаем нормы из выбранной БД, чтобы не записать в неё старые значения
            self._save_year_data(self.current_year)
            self.ter_norms = self._load_norms_from_db(path)
            self._load_year_data()

    def use_local(self):
        self.path_var.set("Energy.db")
        self._save_year_data(self.current_year)
        self.ter_norms = self._load_norms_from_db("Energy.db")
        self._load_year_data()

    def save(self):
        new_path = self.path_var.get().strip()
        if not new_path:
            messagebox.showerror("Ошибка", "Путь не может быть пустым!", parent=self.top)
            return

        try:
            conn = sqlite3.connect(new_path)
            conn.close()
        except Exception as e:
            messagebox.showerror("Ошибка", f"Неверный путь к БД:\n{e}", parent=self.top)
            return

        # Сохраняем данные по текущему году перед записью в БД
        self._save_year_data(self.current_year)

        # Записываем нормы в БД по актуальному пути
        if not self._save_norms_to_db(new_path):
            messagebox.showerror("Ошибка", "Не удалось сохранить нормы ТЭР в базу данных.", parent=self.top)
            return

        # В локальном конфиге оставляем только UI-настройки
        self.local_config['last_selected_year'] = self.current_year
        self.local_config.pop('ter_norms', None)
        save_config(self.local_config)

        self.on_save(new_path)
        self.top.destroy()