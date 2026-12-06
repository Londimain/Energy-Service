import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import sqlite3
from datetime import datetime
from config import load_config, save_config

from icons import set_app_icon


class SettingsWindow:
    def __init__(self, parent, current_path, on_save):
        self.top = tk.Toplevel(parent)
        self.top.withdraw() # Скрываем окно до полной загрузки
        
        self.top.title("Настройки")
        self.top.geometry("550x300")
        self.top.configure(bg='#2b2b2b')
        self.top.resizable(False, False)
        set_app_icon(self.top)
        
        self.top.grab_set()
        self.on_save = on_save

        # Загружаем конфигурацию для получения норм ТЭР
        self.config = load_config()
        self.ter_norms = self.config.get('ter_norms', {})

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
        # Заполняем года от 2020 до 2040
        self.year_combo['values'] = [str(y) for y in range(2020, 2041)]
        self.year_combo.pack(side=tk.LEFT, padx=5)
        
        # Привязываем событие выбора года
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
            
            # Привязка клавиши Delete (очищает поле) и Enter (сохраняет и закрывает)
            entry.bind('<Delete>', lambda e, idx=i: self.q_vars[idx].set(""))
            entry.bind('<Return>', lambda e: self.save())
            
            self._bind_clipboard_shortcuts(entry)

        # Инициализация значений (выбираем текущий год при запуске)
        current_year = str(datetime.now().year)
        if current_year in self.year_combo['values']:
            self.year_var.set(current_year)
        else:
            self.year_var.set(self.year_combo['values'][0])
            
        self.current_year = self.year_var.get() # Отслеживаем предыдущий год
        self._load_year_data()

        # --- Блок 4: Кнопки сохранения (Сохранить / Отмена) ---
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
        # Сохраняем текущие введенные данные в ТОТ ГОД, который был выбран ДО смены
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
                    year_data[str(i + 1)] = "" # Если введено не число
            else:
                year_data[str(i + 1)] = "" # Если поле пустое
        self.ter_norms[year] = year_data

    def _load_year_data(self):
        year = self.year_var.get()
        year_data = self.ter_norms.get(year, {})
        for i in range(4):
            val = year_data.get(str(i + 1), "")
            # Если сохранился 0 или 0.0, показываем пустое поле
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

    def use_local(self):
        self.path_var.set("Energy.db")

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

        # Сохраняем данные по текущему году перед выходом
        self._save_year_data(self.current_year)
        
        # Запоминаем, какой год был выбран последним
        self.ter_norms['last_selected_year'] = self.current_year
        
        # Обновляем конфигурацию
        self.config['ter_norms'] = self.ter_norms
        save_config(self.config)

        self.on_save(new_path)
        self.top.destroy()