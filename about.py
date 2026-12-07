import tkinter as tk
from tkinter import ttk
import webbrowser
import json
import os

from icons import set_app_icon
from version import VERSION
from resource import resource_path

class AboutWindow:
    def __init__(self, parent, app=None):
        self.top = tk.Toplevel(parent)
        self.top.withdraw() # СКРЫВАЕМ ОКНО ДО ПОЛНОЙ ЗАГРУЗКИ
        self.app = app
        
        self.top.title("О программе")
        self.top.geometry("620x480")
        self.top.configure(bg='#2b2b2b')
        self.top.resizable(False, False)
        set_app_icon(self.top)
        
        self.top.grab_set()

        # Заголовок
        tk.Label(self.top, text="Ежемесячные отчёты", bg='#2b2b2b', fg='#ffffff', 
                 font=('Segoe UI', 16, 'bold')).pack(pady=(20, 5))
        tk.Label(self.top, text=f"Версия {VERSION}", bg='#2b2b2b', fg='#888888', 
                 font=('Segoe UI', 10)).pack(pady=(0, 15))

        # Контейнер для кнопок (внизу)
        btn_frame = ttk.Frame(self.top, style='TFrame')
        btn_frame.pack(fill=tk.X, side=tk.BOTTOM, padx=20, pady=(10, 20))
        
        # Настраиваем 4 колонки для 4 кнопок
        btn_frame.columnconfigure(0, weight=1, uniform="btn")
        btn_frame.columnconfigure(1, weight=1, uniform="btn")
        btn_frame.columnconfigure(2, weight=1, uniform="btn")
        btn_frame.columnconfigure(3, weight=1, uniform="btn")
        
        # Кнопка-переключатель
        self.toggle_btn = ttk.Button(btn_frame, text="История версий", style='Action.TButton', command=self.toggle_view)
        self.toggle_btn.grid(row=0, column=0, padx=(0, 5), sticky="ew", ipady=2)

        # Кнопка проверки обновлений
        update_btn = ttk.Button(btn_frame, text="Обновления", style='Action.TButton', command=self.check_updates)
        update_btn.grid(row=0, column=1, padx=5, sticky="ew", ipady=2)

        repo_btn = ttk.Button(btn_frame, text="Репозиторий", style='Action.TButton', command=self.open_repo)
        repo_btn.grid(row=0, column=2, padx=5, sticky="ew", ipady=2)
        
        close_btn = ttk.Button(btn_frame, text="Закрыть", style='Action.TButton', command=self.top.destroy)
        close_btn.grid(row=0, column=3, padx=(5, 0), sticky="ew", ipady=2)

        # Текстовое поле для контента (с прокруткой, чтобы история влезала)
        text_frame = tk.Frame(self.top, bg='#2b2b2b')
        text_frame.pack(fill=tk.BOTH, expand=True, padx=30)

        scroll = ttk.Scrollbar(text_frame, orient=tk.VERTICAL)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.text_widget = tk.Text(text_frame, bg='#2b2b2b', fg='#ffffff', font=('Segoe UI', 10), 
                       bd=0, highlightthickness=0, wrap=tk.WORD, yscrollcommand=scroll.set)
        self.text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.config(command=self.text_widget.yview)

        # Настройка тегов для красивого отображения
        self.text_widget.tag_configure("category", foreground="#00ff88", font=('Segoe UI', 11, 'bold'))
        self.text_widget.tag_configure("desc", foreground="#dddddd")
        self.text_widget.tag_configure("version", foreground="#00ff88", font=('Segoe UI', 11, 'bold'))
        self.text_widget.tag_configure("date", foreground="#888888", font=('Segoe UI', 9))
        self.text_widget.tag_configure("notes", foreground="#dddddd", font=('Segoe UI', 10))

        # Флаг режима (True = О программе, False = История)
        self.show_about_mode = True
        self.display_about_content()

        # Центрируем окно перед показом
        self.top.update_idletasks()
        x = (self.top.winfo_screenwidth() // 2) - (620 // 2)
        y = (self.top.winfo_screenheight() // 2) - (480 // 2)
        self.top.geometry(f'+{x}+{y}')
        
        self.top.deiconify() # ПОКАЗЫВАЕМ ОКНО

    def toggle_view(self):
        """Переключает вид между 'О программе' и 'Историей версий'"""
        self.show_about_mode = not self.show_about_mode
        if self.show_about_mode:
            self.toggle_btn.config(text="История версий")
            self.display_about_content()
        else:
            self.toggle_btn.config(text="О программе")
            self.display_history_content()

    def display_about_content(self):
        """Заполняет текстовое поле описанием программы"""
        self.text_widget.config(state=tk.NORMAL)
        self.text_widget.delete("1.0", tk.END)
        
        self.text_widget.insert(tk.END, "Назначение:\n", "category")
        self.text_widget.insert(tk.END, "Программа предназначена для ведения, учета и анализа ежемесячных отчётов по потреблению электроэнергии, воды и газа.\n\n", "desc")
        
        self.text_widget.insert(tk.END, "Основные возможности:\n", "category")
        self.text_widget.insert(tk.END, "• Учет показаний по трем точкам (Винзавод 1, 2, БН)\n", "desc")
        self.text_widget.insert(tk.END, "• Расчет разницы потребления (с предыдущей записи или с начала месяца)\n", "desc")
        self.text_widget.insert(tk.END, "• Автоматический пересчет газа в Т.У.Т и Гкал (коэффициент задается в настройках ТЭР)\n", "desc")
        self.text_widget.insert(tk.END, "• Поддержка локальной и сетевой базы данных\n", "desc")
        self.text_widget.insert(tk.END, "• Автоматическое обновление данных в реальном времени\n", "desc")
        self.text_widget.insert(tk.END, "• Защита программы паролем\n\n", "desc")

        self.text_widget.insert(tk.END, "Техническая информация:\n", "category")
        self.text_widget.insert(tk.END, "Технологии: Python 3, Tkinter, SQLite\n", "desc")
        self.text_widget.insert(tk.END, "База данных по умолчанию: Energy.db\n\n", "desc")
        
        self.text_widget.insert(tk.END, "Разработчик: Ильенков С.М.\n", "desc")
        self.text_widget.insert(tk.END, "Организация: ОАО \"Компания МогНат\"\n", "desc")
        
        self.text_widget.config(state=tk.DISABLED)
        self.text_widget.yview_moveto(0) # Прокручиваем в начало

    def display_history_content(self):
        """Заполняет текстовое поле историей обновлений из version.json"""
        self.text_widget.config(state=tk.NORMAL)
        self.text_widget.delete("1.0", tk.END)

        version_file = resource_path('version.json')
        
        if os.path.exists(version_file):
            try:
                with open(version_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                history = data.get('history', [])
                
                # Если истории нет, но есть текущие примечания — показываем их
                if not history and data.get('latest_version'):
                    history = [{
                        "version": data['latest_version'],
                        "date": "Текущая версия",
                        "notes": data.get('release_notes', '')
                    }]
                
                if not history:
                    self.text_widget.insert(tk.END, "История обновлений пока пуста.", "notes")
                else:
                    for item in history:
                        v = item.get('version', 'Неизвестно')
                        d = item.get('date', '')
                        notes = item.get('notes', '')
                        
                        self.text_widget.insert(tk.END, f"Версия {v} ", "version")
                        if d:
                            self.text_widget.insert(tk.END, f"({d})\n", "date")
                        else:
                            self.text_widget.insert(tk.END, "\n")
                            
                        self.text_widget.insert(tk.END, f"{notes}\n\n", "notes")
            except Exception as e:
                self.text_widget.insert(tk.END, f"Ошибка чтения истории:\n{e}", "notes")
        else:
            self.text_widget.insert(tk.END, "Файл version.json не найден.", "notes")

        self.text_widget.config(state=tk.DISABLED)
        self.text_widget.yview_moveto(0) # Прокручиваем в начало

    def check_updates(self):
        if self.app:
            self.app.check_updates(parent_window=self.top)
        else:
            from tkinter import messagebox
            messagebox.showinfo("Ошибка", "Функция проверки обновлений недоступна.", parent=self.top)

    def open_repo(self):
        webbrowser.open("https://github.com/Londimain/Energy-Service")