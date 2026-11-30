import json
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path
from datetime import datetime

DATA_FILE = Path(__file__).with_name("tasks_data.json")

class TaskFlowApp:
    def __init__(self, root):
        self.root = root
        self.root.title("DayPilot — планировщик задач")
        self.root.geometry("900x620")
        self.root.minsize(760, 520)
        self.root.configure(bg="#151923")

        self.tasks = self.load_tasks()
        self.current_filter = "Все"
        self.search_text = tk.StringVar()

        self.setup_styles()
        self.build_interface()
        self.refresh_tasks()

        self.root.protocol("WM_DELETE_WINDOW", self.close_app)

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "Treeview",
            background="#202635",
            foreground="#edf1f7",
            fieldbackground="#202635",
            rowheight=34,
            borderwidth=0,
            font=("Segoe UI", 10)
        )
        style.configure(
            "Treeview.Heading",
            background="#293246",
            foreground="#cbd5e1",
            font=("Segoe UI", 10, "bold"),
            relief="flat"
        )
        style.map(
            "Treeview",
            background=[("selected", "#385b91")],
            foreground=[("selected", "#ffffff")]
        )
        style.configure(
            "TCombobox",
            fieldbackground="#293246",
            background="#293246",
            foreground="#ffffff",
            arrowcolor="#ffffff",
            padding=7
        )

    def build_interface(self):
        # Верхняя часть окна
        header = tk.Frame(self.root, bg="#151923")
        header.pack(fill="x", padx=28, pady=(22, 12))

        tk.Label(
            header, text="DayPilot",
            bg="#151923", fg="#ffffff",
            font=("Segoe UI", 25, "bold")
        ).pack(anchor="w")

        tk.Label(
            header, text="Твой день — под контролем.",
            bg="#151923", fg="#9aa7bd",
            font=("Segoe UI", 11)
        ).pack(anchor="w", pady=(2, 0))

        # Панель статистики
        stats = tk.Frame(self.root, bg="#202635")
        stats.pack(fill="x", padx=28, pady=10)

        self.total_label = self.make_stat(stats, "ВСЕГО ЗАДАЧ", "0")
        self.active_label = self.make_stat(stats, "АКТИВНЫЕ", "0")
        self.done_label = self.make_stat(stats, "ВЫПОЛНЕНО", "0")

        # Форма добавления
        form = tk.Frame(self.root, bg="#202635")
        form.pack(fill="x", padx=28, pady=10)

        tk.Label(
            form, text="Новая задача",
            bg="#202635", fg="#ffffff",
            font=("Segoe UI", 12, "bold")
        ).grid(row=0, column=0, columnspan=3, sticky="w", padx=15, pady=(13, 8))

        self.task_entry = tk.Entry(
            form, bg="#293246", fg="#ffffff",
            insertbackground="#ffffff", relief="flat",
            font=("Segoe UI", 11)
        )
        self.task_entry.grid(
            row=1, column=0, sticky="ew",
            padx=(15, 8), pady=(0, 15), ipady=9
        )
        self.task_entry.insert(0, "Например: подготовить презентацию")
        self.task_entry.bind("<FocusIn>", self.clear_placeholder)
        self.task_entry.bind("<Return>", lambda event: self.add_task())

        self.priority_box = ttk.Combobox(
            form, values=["Низкий", "Средний", "Высокий"],
            state="readonly", width=12
        )
        self.priority_box.set("Средний")
        self.priority_box.grid(row=1, column=1, padx=8, pady=(0, 15))

        add_button = tk.Button(
            form, text="+ Добавить",
            command=self.add_task,
            bg="#477fe5", fg="#ffffff",
            activebackground="#376bc8", activeforeground="#ffffff",
            relief="flat", cursor="hand2",
            font=("Segoe UI", 10, "bold"), padx=18, pady=9
        )
        add_button.grid(row=1, column=2, padx=(8, 15), pady=(0, 15))
        form.columnconfigure(0, weight=1)

        # Панель фильтрации и поиска
        toolbar = tk.Frame(self.root, bg="#151923")
        toolbar.pack(fill="x", padx=28, pady=(8, 7))

        tk.Label(
            toolbar, text="Список задач",
            bg="#151923", fg="#ffffff",
            font=("Segoe UI", 13, "bold")
        ).pack(side="left")

        self.filter_box = ttk.Combobox(
            toolbar, values=["Все", "Активные", "Выполненные"],
            state="readonly", width=14
        )
        self.filter_box.set("Все")
        self.filter_box.pack(side="right")
        self.filter_box.bind("<<ComboboxSelected>>", self.change_filter)

        search_entry = tk.Entry(
            toolbar, textvariable=self.search_text,
            bg="#202635", fg="#ffffff",
            insertbackground="#ffffff", relief="flat",
            font=("Segoe UI", 10), width=22
        )
        search_entry.pack(side="right", padx=10, ipady=6)
        search_entry.insert(0, "")
        self.search_text.trace_add("write", lambda *_: self.refresh_tasks())

        # Таблица задач
        table_frame = tk.Frame(self.root, bg="#151923")
        table_frame.pack(fill="both", expand=True, padx=28, pady=(0, 8))

        columns = ("status", "title", "priority", "created")
        self.tree = ttk.Treeview(
            table_frame, columns=columns,
            show="headings", selectmode="browse"
        )
        self.tree.heading("status", text="Статус")
        self.tree.heading("title", text="Задача")
        self.tree.heading("priority", text="Приоритет")
        self.tree.heading("created", text="Добавлена")

        self.tree.column("status", width=105, anchor="center")
        self.tree.column("title", width=390)
        self.tree.column("priority", width=115, anchor="center")
        self.tree.column("created", width=145, anchor="center")

        scrollbar = ttk.Scrollbar(
            table_frame, orient="vertical", command=self.tree.yview
        )
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.tree.tag_configure("done", foreground="#8b98aa")
        self.tree.tag_configure("high", foreground="#ff8b8b")
        self.tree.tag_configure("medium", foreground="#f4cb75")
        self.tree.tag_configure("low", foreground="#8ed6ad")

        # Кнопки управления
        actions = tk.Frame(self.root, bg="#151923")
        actions.pack(fill="x", padx=28, pady=(5, 12))

        self.make_action_button(
            actions, "✓ Выполнено / вернуть",
            self.toggle_task, "#287d62"
        ).pack(side="left", padx=(0, 8))

        self.make_action_button(
            actions, "Удалить задачу",
            self.delete_task, "#9a454d"
        ).pack(side="left", padx=8)

        self.make_action_button(
            actions, "Очистить выполненные",
            self.clear_completed, "#414d63"
        ).pack(side="left", padx=8)

        tk.Label(
            self.root, text="DayPilot • Данные сохраняются автоматически",
            bg="#151923", fg="#718096",
            font=("Segoe UI", 9)
        ).pack(pady=(0, 10))

    def make_stat(self, parent, caption, value):
        block = tk.Frame(parent, bg="#202635")
        block.pack(side="left", expand=True, fill="x", padx=15, pady=12)

        number = tk.Label(
            block, text=value, bg="#202635", fg="#ffffff",
            font=("Segoe UI", 20, "bold")
        )
        number.pack(anchor="w")

        tk.Label(
            block, text=caption, bg="#202635", fg="#9aa7bd",
            font=("Segoe UI", 8, "bold")
        ).pack(anchor="w")
        return number

    def make_action_button(self, parent, text, command, color):
        return tk.Button(
            parent, text=text, command=command,
            bg=color, fg="#ffffff",
            activebackground=color, activeforeground="#ffffff",
            relief="flat", cursor="hand2",
            font=("Segoe UI", 9, "bold"), padx=12, pady=9
        )

    def clear_placeholder(self, event):
        if self.task_entry.get() == "Например: подготовить презентацию":
            self.task_entry.delete(0, tk.END)

    def load_tasks(self):
        if not DATA_FILE.exists():
            return []
        try:
            with DATA_FILE.open("r", encoding="utf-8") as file:
                data = json.load(file)
            return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            messagebox.showwarning(
                "Предупреждение",
                "Не удалось прочитать файл задач. Будет создан новый список."
            )
            return []

    def save_tasks(self):
        try:
            with DATA_FILE.open("w", encoding="utf-8") as file:
                json.dump(self.tasks, file, ensure_ascii=False, indent=4)
        except OSError as error:
            messagebox.showerror(
                "Ошибка сохранения",
                f"Не удалось сохранить задачи:\n{error}"
            )

    def add_task(self):
        title = self.task_entry.get().strip()
        if not title or title == "Например: подготовить презентацию":
            messagebox.showinfo("Нет названия", "Сначала введи название задачи.")
            return

        task = {
            "id": str(datetime.now().timestamp()),
            "title": title,
            "priority": self.priority_box.get(),
            "done": False,
            "created": datetime.now().strftime("%d.%m.%Y %H:%M")
        }
        self.tasks.append(task)
        self.save_tasks()
        self.task_entry.delete(0, tk.END)
        self.refresh_tasks()
        self.task_entry.focus_set()

    def selected_task(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("Выбери задачу", "Сначала выбери задачу в списке.")
            return None
        task_id = selection[0]
        return next((task for task in self.tasks if task["id"] == task_id), None)

    def toggle_task(self):
        task = self.selected_task()
        if task is None:
            return
        task["done"] = not task.get("done", False)
        self.save_tasks()
        self.refresh_tasks()

    def delete_task(self):
        task = self.selected_task()
        if task is None:
            return
        if messagebox.askyesno("Подтверждение", "Удалить выбранную задачу?"):
            self.tasks = [item for item in self.tasks if item["id"] != task["id"]]
            self.save_tasks()
            self.refresh_tasks()

    def clear_completed(self):
        completed_count = sum(1 for task in self.tasks if task.get("done", False))
        if completed_count == 0:
            messagebox.showinfo("Список пуст", "Выполненных задач пока нет.")
            return
        if messagebox.askyesno(
            "Подтверждение",
            f"Удалить все выполненные задачи ({completed_count})?"
        ):
            self.tasks = [
                task for task in self.tasks if not task.get("done", False)
            ]
            self.save_tasks()
            self.refresh_tasks()

    def change_filter(self, event=None):
        self.current_filter = self.filter_box.get()
        self.refresh_tasks()

    def refresh_tasks(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        query = self.search_text.get().strip().lower()

        for task in self.tasks:
            done = task.get("done", False)

            if self.current_filter == "Активные" and done:
                continue
            if self.current_filter == "Выполненные" and not done:
                continue
            if query and query not in task.get("title", "").lower():
                continue

            status = "✓ Готово" if done else "○ В процессе"
            priority = task.get("priority", "Средний")
            tag = "done" if done else priority.lower()

            self.tree.insert(
                "", "end", iid=task["id"],
                values=(
                    status,
                    task.get("title", ""),
                    priority,
                    task.get("created", "")
                ),
                tags=(tag,)
            )

        total = len(self.tasks)
        completed = sum(1 for task in self.tasks if task.get("done", False))
        active = total - completed

        self.total_label.config(text=str(total))
        self.active_label.config(text=str(active))
        self.done_label.config(text=str(completed))

    def close_app(self):
        self.save_tasks()
        self.root.destroy()


if __name__ == "__main__":
    window = tk.Tk()
    app = TaskFlowApp(window)
    window.mainloop()
