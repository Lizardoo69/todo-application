"""A warm, coffee-pastel to-do list built with Python and Tkinter."""

from __future__ import annotations

import json
import tkinter as tk
from pathlib import Path
from tkinter import font as tkfont
from tkinter import messagebox, simpledialog, ttk

TASKS_FILE = Path(__file__).resolve().parent / "tasks.json"

# The window keeps a 16:20 (4:5) portrait shape. It uses the largest size
# that fits comfortably on the screen, up to 640x800.
WINDOW_RATIO = (16, 20)
MAX_WINDOW_SIZE = (640, 800)
MIN_WINDOW_SIZE = (480, 600)

# Coffee-pastel palette
BG = "#F2E6DA"          # steamed milk
CARD = "#FCF8F2"        # milk foam
FIELD = "#FFFDF9"       # fresh cream
INK = "#1D1714"         # espresso black (lines and main text)
MUTED = "#705D4F"       # mocha
DONE = "#8C7766"        # light mocha (completed tasks)
SELECT = "#EAD3BD"      # caramel cream

ADD_COLORS = {"bg": "#D9A06F", "hover": "#E6B386", "pressed": "#C88F5E"}
TOGGLE_COLORS = {"bg": "#D6BDA3", "hover": "#E3CDB6", "pressed": "#C4A98D"}
DELETE_COLORS = {"bg": "#E6AF9F", "hover": "#F0C2B4", "pressed": "#D69B89"}
CLEAR_COLORS = {"bg": "#EBDCCB", "hover": "#F4E8DA", "pressed": "#DECCB8"}
GROUP_COLORS = {"bg": "#DCC7B2", "hover": "#E8D6C4", "pressed": "#CBB39B"}


def pick_font(root: tk.Tk, *candidates: str) -> str:
    """Return the first font from candidates that is available on this computer."""
    available = set(tkfont.families(root))
    for name in candidates:
        if name in available:
            return name
    return tkfont.nametofont("TkDefaultFont").actual("family")


def window_size_for_screen(screen_width: int, screen_height: int) -> tuple[int, int]:
    """Pick the largest 16:20 window that fits comfortably on the screen."""
    ratio_width, ratio_height = WINDOW_RATIO
    unit = min(
        MAX_WINDOW_SIZE[0] // ratio_width,
        int(screen_height * 0.75) // ratio_height,
        int(screen_width * 0.90) // ratio_width,
    )
    unit = max(MIN_WINDOW_SIZE[0] // ratio_width, unit)
    return ratio_width * unit, ratio_height * unit


def load_data() -> tuple[list[dict], list[str], str]:
    """Read tasks, groups and the active group from tasks.json.

    Older files that only contain a list of tasks are still supported; those
    tasks are placed in the "General" group.
    """
    try:
        raw = json.loads(TASKS_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return [], ["General"], "General"

    if isinstance(raw, list):
        # Old format: just a list of tasks.
        raw_tasks, raw_groups, raw_current = raw, None, None
    elif isinstance(raw, dict):
        raw_tasks = raw.get("tasks", [])
        raw_groups = raw.get("groups")
        raw_current = raw.get("current_group")
    else:
        return [], ["General"], "General"

    groups = ["General"]
    if isinstance(raw_groups, list):
        for value in raw_groups:
            if isinstance(value, str):
                name = " ".join(value.split())
                if name and not any(existing.casefold() == name.casefold() for existing in groups):
                    groups.append(name)

    tasks: list[dict] = []
    if isinstance(raw_tasks, list):
        for item in raw_tasks:
            if not isinstance(item, dict) or not isinstance(item.get("text"), str):
                continue
            text = item["text"].strip()
            if not text:
                continue
            raw_group = item.get("group")
            group = " ".join(raw_group.split()) if isinstance(raw_group, str) else "General"
            group = group or "General"
            match = next((name for name in groups if name.casefold() == group.casefold()), None)
            if match is None:
                groups.append(group)
                match = group
            tasks.append({"text": text, "done": bool(item.get("done", False)), "group": match})

    current_group = "General"
    if isinstance(raw_current, str):
        wanted = " ".join(raw_current.split()).casefold()
        match = next((name for name in groups if name.casefold() == wanted), None)
        if match:
            current_group = match

    return tasks, groups, current_group


def save_data(tasks: list[dict], groups: list[str], current_group: str) -> None:
    """Write tasks and groups to the JSON file so they are kept between runs."""
    payload = {"groups": groups, "current_group": current_group, "tasks": tasks}
    try:
        TASKS_FILE.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
    except OSError as error:
        messagebox.showerror("Could not save tasks", f"Your changes could not be saved:\n{error}")


class ShadowButton(tk.Frame):
    """A pastel button with a black outline and a small offset shadow."""

    BORDER = 2
    SHADOW = 4
    HEIGHT = 46
    DISABLED_BG = "#EDE4DA"
    DISABLED_FG = "#A19082"
    DISABLED_LINE = "#B8A99C"
    DISABLED_SHADOW = "#D2C5B8"

    def __init__(
        self,
        parent: tk.Misc,
        *,
        text: str,
        command,
        colors: dict[str, str],
        font: tuple,
        width: int,
        parent_bg: str = BG,
    ) -> None:
        super().__init__(
            parent,
            bg=parent_bg,
            width=width + self.SHADOW,
            height=self.HEIGHT + self.SHADOW,
        )
        self.pack_propagate(False)
        self.grid_propagate(False)

        self._colors = colors
        self._enabled = True
        self._pressed = False

        # The shadow sits behind the face, shifted down and to the right.
        self._shadow = tk.Frame(self, bg=INK)
        self._shadow.place(x=self.SHADOW, y=self.SHADOW, width=width, height=self.HEIGHT)

        # The outer frame draws the black outline; the button sits inside it.
        self._outline = tk.Frame(self, bg=INK)
        self._outline.place(x=0, y=0, width=width, height=self.HEIGHT)

        self._button = tk.Button(
            self._outline,
            text=text,
            command=command,
            font=font,
            bg=colors["bg"],
            fg=INK,
            activebackground=colors["hover"],
            activeforeground=INK,
            disabledforeground=self.DISABLED_FG,
            relief="flat",
            bd=0,
            padx=0,
            pady=0,
            highlightthickness=0,
            takefocus=True,
            cursor="hand2",
        )
        self._button.place(
            x=self.BORDER,
            y=self.BORDER,
            width=width - 2 * self.BORDER,
            height=self.HEIGHT - 2 * self.BORDER,
        )

        self._button.bind("<Enter>", self._on_enter)
        self._button.bind("<Leave>", self._on_leave)
        self._button.bind("<ButtonPress-1>", self._on_press)
        self._button.bind("<ButtonRelease-1>", self._on_release)

    def _on_enter(self, _event: tk.Event | None = None) -> None:
        if self._enabled and not self._pressed:
            self._button.configure(bg=self._colors["hover"])

    def _on_leave(self, _event: tk.Event | None = None) -> None:
        if self._enabled:
            self._pressed = False
            self._outline.place_configure(x=0, y=0)
            self._button.configure(
                bg=self._colors["bg"],
                activebackground=self._colors["hover"],
            )

    def _on_press(self, _event: tk.Event | None = None) -> None:
        if not self._enabled:
            return
        self._pressed = True
        # Pressing pushes the face into its shadow.
        self._outline.place_configure(x=self.SHADOW, y=self.SHADOW)
        self._button.configure(
            bg=self._colors["pressed"],
            activebackground=self._colors["pressed"],
        )

    def _on_release(self, event: tk.Event) -> None:
        if not self._enabled:
            return
        self._pressed = False
        self._outline.place_configure(x=0, y=0)
        inside = 0 <= event.x < self._button.winfo_width() and 0 <= event.y < self._button.winfo_height()
        self._button.configure(
            bg=self._colors["hover"] if inside else self._colors["bg"],
            activebackground=self._colors["hover"],
        )

    def set_text(self, text: str) -> None:
        self._button.configure(text=text)

    def set_enabled(self, enabled: bool) -> None:
        if enabled == self._enabled:
            return
        self._enabled = enabled
        self._pressed = False
        self._outline.place_configure(x=0, y=0)

        if enabled:
            self._outline.configure(bg=INK)
            self._shadow.configure(bg=INK)
            self._button.configure(
                state="normal",
                bg=self._colors["bg"],
                activebackground=self._colors["hover"],
                cursor="hand2",
            )
        else:
            self._outline.configure(bg=self.DISABLED_LINE)
            self._shadow.configure(bg=self.DISABLED_SHADOW)
            self._button.configure(
                state="disabled",
                bg=self.DISABLED_BG,
                activebackground=self.DISABLED_BG,
                cursor="arrow",
            )

    def invoke(self):
        """Activate the button, like clicking it."""
        return self._button.invoke()

    @property
    def enabled(self) -> bool:
        return self._enabled

    @property
    def text(self) -> str:
        return str(self._button.cget("text"))


class TodoApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.body_font = pick_font(root, "Segoe UI", "Helvetica Neue", "DejaVu Sans", "Arial")
        self.display_font = pick_font(root, "Georgia", "Cambria", "DejaVu Serif", "Times New Roman")
        self.tasks, self.groups, self.current_group = load_data()
        self.visible_indices: list[int] = []
        self._group_menu: tk.Menu | None = None
        self._group_var = tk.StringVar(master=root, value=self.current_group)

        self.root.title("My To-Do List")
        self.root.configure(bg=BG)
        self.root.minsize(*MIN_WINDOW_SIZE)
        self._place_window()

        self._configure_styles()
        self._build_ui()
        self._update_group_button()
        self.refresh()
        self.entry.focus_set()

    def _place_window(self) -> None:
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        width, height = window_size_for_screen(screen_width, screen_height)
        x = max(0, (screen_width - width) // 2)
        y = max(8, (screen_height - height) // 12)
        self.root.geometry(f"{width}x{height}+{x}+{y}")

    def _configure_styles(self) -> None:
        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")

        style.configure(
            "Coffee.Vertical.TScrollbar",
            background="#D8C2AC",
            troughcolor=CARD,
            bordercolor=CARD,
            lightcolor="#D8C2AC",
            darkcolor=CARD,
            arrowcolor=INK,
            relief="flat",
            borderwidth=0,
            arrowsize=13,
        )
        style.map(
            "Coffee.Vertical.TScrollbar",
            background=[("pressed", "#BE9E80"), ("active", "#C9AB8F")],
        )

    def _build_ui(self) -> None:
        body = self.body_font
        display = self.display_font

        outer = tk.Frame(self.root, bg=BG, padx=24, pady=22)
        outer.pack(fill="both", expand=True)
        outer.columnconfigure(0, weight=1)
        outer.rowconfigure(3, weight=1)

        # Header
        tk.Label(
            outer,
            text="My To-Do List",
            bg=BG,
            fg=INK,
            font=(display, 28, "bold"),
        ).grid(row=0, column=0, sticky="w")

        tk.Label(
            outer,
            text="A warm little corner for your day. Double-click a task when it's done.",
            bg=BG,
            fg=MUTED,
            font=(body, 10),
        ).grid(row=1, column=0, sticky="w", pady=(6, 16))

        # New task input
        input_row = tk.Frame(outer, bg=BG)
        input_row.grid(row=2, column=0, sticky="ew", pady=(0, 16))
        input_row.columnconfigure(0, weight=1)

        entry_border = tk.Frame(input_row, bg=INK, height=ShadowButton.HEIGHT)
        entry_border.grid(row=0, column=0, sticky="new", padx=(0, 12))
        entry_border.pack_propagate(False)

        self.entry = tk.Entry(
            entry_border,
            bg=FIELD,
            fg=INK,
            insertbackground=INK,
            selectbackground=SELECT,
            selectforeground=INK,
            relief="flat",
            bd=0,
            highlightthickness=0,
            font=(body, 12),
        )
        self.entry.pack(fill="both", expand=True, padx=2, pady=2)
        self.entry.bind("<Return>", self.add_task)

        self.add_button = ShadowButton(
            input_row,
            text="Add task",
            command=self.add_task,
            colors=ADD_COLORS,
            font=(body, 11, "bold"),
            width=112,
            parent_bg=BG,
        )
        self.add_button.grid(row=0, column=1, sticky="nw")

        # Task list card
        card = tk.Frame(outer, bg=CARD, highlightbackground=INK, highlightthickness=2)
        card.grid(row=3, column=0, sticky="nsew")
        card.rowconfigure(0, weight=1)
        card.columnconfigure(0, weight=1)

        self.listbox = tk.Listbox(
            card,
            bg=CARD,
            fg=INK,
            font=(body, 12),
            selectmode=tk.BROWSE,
            activestyle="none",
            borderwidth=0,
            highlightthickness=0,
            selectbackground=SELECT,
            selectforeground=INK,
            selectborderwidth=0,
            exportselection=False,
            height=10,
        )
        self.listbox.grid(row=0, column=0, sticky="nsew", padx=(12, 0), pady=10)

        self.scrollbar = ttk.Scrollbar(
            card,
            orient="vertical",
            command=self.listbox.yview,
            style="Coffee.Vertical.TScrollbar",
        )
        self.scrollbar.grid(row=0, column=1, sticky="ns", pady=6, padx=(2, 6))
        self.listbox.configure(yscrollcommand=self.scrollbar.set)

        self.empty_frame = tk.Frame(card, bg=CARD)
        tk.Label(
            self.empty_frame,
            text="Nothing brewing yet.",
            bg=CARD,
            fg=INK,
            font=(display, 16, "bold"),
        ).pack()
        tk.Label(
            self.empty_frame,
            text="Add your first task above and let's get started.",
            bg=CARD,
            fg=MUTED,
            font=(body, 10),
        ).pack(pady=(5, 0))

        # Bindings
        self.listbox.bind("<<ListboxSelect>>", self.update_buttons)
        self.listbox.bind("<Double-Button-1>", self._on_double_click)
        self.listbox.bind("<space>", self.toggle_selected)
        self.listbox.bind("<Delete>", self.delete_selected)
        self.listbox.bind("<MouseWheel>", self._on_mousewheel)
        self.listbox.bind("<Button-4>", self._on_mousewheel)
        self.listbox.bind("<Button-5>", self._on_mousewheel)
        self.listbox.bind("<Configure>", self._update_scrollbar, add="+")

        # Action buttons
        actions = tk.Frame(outer, bg=BG)
        actions.grid(row=4, column=0, sticky="ew", pady=(12, 8))

        self.toggle_button = ShadowButton(
            actions,
            text="Mark as done",
            command=self.toggle_selected,
            colors=TOGGLE_COLORS,
            font=(body, 11, "bold"),
            width=170,
            parent_bg=BG,
        )
        self.toggle_button.pack(side="left", padx=(0, 8))

        self.delete_button = ShadowButton(
            actions,
            text="Delete",
            command=self.delete_selected,
            colors=DELETE_COLORS,
            font=(body, 11, "bold"),
            width=90,
            parent_bg=BG,
        )
        self.delete_button.pack(side="left")

        self.clear_button = ShadowButton(
            actions,
            text="Clear completed",
            command=self.clear_completed,
            colors=CLEAR_COLORS,
            font=(body, 11, "bold"),
            width=140,
            parent_bg=BG,
        )
        self.clear_button.pack(side="right")

        # Footer
        footer = tk.Frame(outer, bg=BG)
        footer.grid(row=5, column=0, sticky="ew")
        footer.columnconfigure(0, weight=1)

        self.counter = tk.Label(footer, text="", bg=BG, fg=MUTED, font=(body, 10))
        self.counter.grid(row=0, column=0, sticky="w")

        self.group_button = ShadowButton(
            footer,
            text="Group: General ▾",
            command=self._show_group_menu,
            colors=GROUP_COLORS,
            font=(body, 10, "bold"),
            width=156,
            parent_bg=BG,
        )
        self.group_button.grid(row=0, column=1, sticky="e")

    # ------------------------------------------------------------------ actions

    def _save(self) -> None:
        save_data(self.tasks, self.groups, self.current_group)

    def _selected_task_index(self) -> int | None:
        selection = self.listbox.curselection()
        if not selection:
            return None
        row = selection[0]
        if 0 <= row < len(self.visible_indices):
            return self.visible_indices[row]
        return None

    def add_task(self, event: tk.Event | None = None) -> str:
        text = self.entry.get().strip()
        if not text:
            self.root.bell()
            self.entry.focus_set()
            return "break"

        self.tasks.append({"text": text, "done": False, "group": self.current_group})
        self.entry.delete(0, tk.END)
        self._save()
        self.refresh(select=len(self.tasks) - 1)
        self.entry.focus_set()
        return "break"

    def toggle_selected(self, event: tk.Event | None = None) -> str:
        index = self._selected_task_index()
        if index is None:
            return "break"

        self.tasks[index]["done"] = not self.tasks[index]["done"]
        self._save()
        self.refresh(select=index)
        self.listbox.focus_set()
        return "break"

    def delete_selected(self, event: tk.Event | None = None) -> str:
        index = self._selected_task_index()
        if index is None:
            return "break"

        row = self.listbox.curselection()[0]
        del self.tasks[index]
        self._save()
        self.refresh()

        if self.listbox.size() > 0:
            # Select the next task (or the new last one if we removed the last).
            new_row = min(row, self.listbox.size() - 1)
            self.listbox.selection_set(new_row)
            self.listbox.activate(new_row)
            self.listbox.see(new_row)
            self.update_buttons()
            self.listbox.focus_set()
        else:
            self.entry.focus_set()
        return "break"

    def clear_completed(self) -> None:
        self.tasks = [
            task
            for task in self.tasks
            if not (task["group"] == self.current_group and task["done"])
        ]
        self._save()
        self.refresh()
        self.entry.focus_set()

    # ------------------------------------------------------------------- groups

    def _fit_group_name(self, name: str, max_width: int = 84) -> str:
        """Shorten a long group name so it fits inside the group button."""
        font = tkfont.Font(root=self.root, family=self.body_font, size=10, weight="bold")
        if font.measure(name) <= max_width:
            return name
        shortened = name
        while len(shortened) > 1 and font.measure(shortened + "…") > max_width:
            shortened = shortened[:-1]
        return shortened.rstrip() + "…"

    def _update_group_button(self) -> None:
        self._group_var.set(self.current_group)
        self.group_button.set_text(f"Group: {self._fit_group_name(self.current_group)} ▾")
        if self.current_group == "General":
            self.root.title("My To-Do List")
        else:
            self.root.title(f"My To-Do List — {self.current_group}")

    def switch_group(self, name: str) -> None:
        if name == self.current_group or name not in self.groups:
            return
        self.current_group = name
        self._save()
        self._update_group_button()
        self.refresh()
        self.entry.focus_set()

    def _prompt_group_name(
        self,
        title: str,
        prompt: str,
        initial: str = "",
        ignore: str | None = None,
    ) -> str | None:
        raw = simpledialog.askstring(title, prompt, initialvalue=initial, parent=self.root)
        if raw is None:
            return None

        name = " ".join(raw.split())
        if not name:
            messagebox.showinfo(title, "Please enter a name for the group.", parent=self.root)
            return None
        if len(name) > 24:
            messagebox.showinfo(title, "Please use 24 characters or fewer.", parent=self.root)
            return None
        if any(
            existing.casefold() == name.casefold() and existing != ignore
            for existing in self.groups
        ):
            messagebox.showinfo(
                title,
                f'"{name}" already exists. Please choose another name.',
                parent=self.root,
            )
            return None
        return name

    def new_group(self) -> None:
        name = self._prompt_group_name("New group", "Name your new group:")
        if name is None:
            return

        self.groups.append(name)
        self.current_group = name
        self._save()
        self._update_group_button()
        self.refresh()
        self.entry.focus_set()

    def rename_current_group(self) -> None:
        old_name = self.current_group
        if old_name == "General":
            return

        new_name = self._prompt_group_name(
            "Rename group",
            "New name for this group:",
            initial=old_name,
            ignore=old_name,
        )
        if new_name is None or new_name == old_name:
            return

        self.groups[self.groups.index(old_name)] = new_name
        for task in self.tasks:
            if task["group"] == old_name:
                task["group"] = new_name
        self.current_group = new_name
        self._save()
        self._update_group_button()
        self.refresh()
        self.entry.focus_set()

    def delete_current_group(self) -> None:
        name = self.current_group
        if name == "General":
            return

        confirmed = messagebox.askyesno(
            "Delete group",
            f'Delete the group "{name}"?\n\nIts tasks will be moved to General.',
            parent=self.root,
        )
        if not confirmed:
            return

        self.groups.remove(name)
        for task in self.tasks:
            if task["group"] == name:
                task["group"] = "General"
        self.current_group = "General"
        self._save()
        self._update_group_button()
        self.refresh()
        self.entry.focus_set()

    def _show_group_menu(self) -> None:
        menu = tk.Menu(
            self.root,
            tearoff=0,
            bg=CARD,
            fg=INK,
            activebackground=SELECT,
            activeforeground=INK,
            activeborderwidth=0,
            bd=1,
            relief="solid",
            font=(self.body_font, 10),
        )
        self._group_var.set(self.current_group)
        for name in self.groups:
            menu.add_radiobutton(
                label=name,
                variable=self._group_var,
                value=name,
                command=lambda chosen=name: self.switch_group(chosen),
            )
        menu.add_separator()
        menu.add_command(label="New group…", command=self.new_group)
        locked = self.current_group == "General"
        menu.add_command(
            label="Rename this group…",
            command=self.rename_current_group,
            state="disabled" if locked else "normal",
        )
        menu.add_command(
            label="Delete this group…",
            command=self.delete_current_group,
            state="disabled" if locked else "normal",
        )

        self._group_menu = menu
        x = self.group_button.winfo_rootx()
        y = self.group_button.winfo_rooty() + self.group_button.HEIGHT + 2
        # Open above the button when there isn't room below it.
        font = tkfont.Font(root=self.root, family=self.body_font, size=10)
        estimated_height = (len(self.groups) + 4) * (font.metrics("linespace") + 8) + 8
        if y + estimated_height > self.root.winfo_screenheight() - 40:
            y = max(0, self.group_button.winfo_rooty() - estimated_height - 2)
        try:
            menu.tk_popup(x, y)
        finally:
            menu.grab_release()

    # ------------------------------------------------------------- presentation

    def refresh(self, select: int | None = None) -> None:
        """Redraw the task list and status for the active group."""
        self.listbox.delete(0, tk.END)
        self.visible_indices = []
        for index, task in enumerate(self.tasks):
            if task["group"] != self.current_group:
                continue
            row = len(self.visible_indices)
            self.visible_indices.append(index)
            mark = "✓" if task["done"] else "○"
            self.listbox.insert(tk.END, f"  {mark}  {task['text']}")
            if task["done"]:
                self.listbox.itemconfig(row, foreground=DONE)

        total = len(self.visible_indices)
        done = sum(1 for index in self.visible_indices if self.tasks[index]["done"])

        if total == 0:
            self.empty_frame.place(relx=0.5, rely=0.5, anchor="center")
            status = "0 of 0 completed"
        else:
            self.empty_frame.place_forget()
            status = f"{done} of {total} completed"
            if done == total:
                status = "All done — time for a coffee!"

        self.counter.configure(text=status)

        if select is not None and select in self.visible_indices:
            row = self.visible_indices.index(select)
            self.listbox.selection_set(row)
            self.listbox.activate(row)
            self.listbox.see(row)

        self.update_buttons()
        self._update_scrollbar()

    def update_buttons(self, event: tk.Event | None = None) -> None:
        index = self._selected_task_index()
        has_selection = index is not None
        has_completed = any(
            task["group"] == self.current_group and task["done"] for task in self.tasks
        )

        if index is not None and self.tasks[index]["done"]:
            label = "Mark as not done"
        else:
            label = "Mark as done"

        self.toggle_button.set_text(label)
        self.toggle_button.set_enabled(has_selection)
        self.delete_button.set_enabled(has_selection)
        self.clear_button.set_enabled(has_completed)

    # ------------------------------------------------------------------ events

    def _on_double_click(self, event: tk.Event) -> str:
        index = self.listbox.nearest(event.y)
        bbox = self.listbox.bbox(index) if index >= 0 else None
        # Ignore double-clicks on empty space below the last task.
        if not bbox or not (bbox[1] <= event.y < bbox[1] + bbox[3]):
            return "break"

        self.listbox.selection_clear(0, tk.END)
        self.listbox.selection_set(index)
        self.listbox.activate(index)
        return self.toggle_selected()

    def _update_scrollbar(self, event: tk.Event | None = None) -> None:
        """Only show the scrollbar when there are more tasks than fit."""
        first, last = self.listbox.yview()
        if first <= 0.0 and last >= 1.0:
            self.scrollbar.grid_remove()
        else:
            self.scrollbar.grid()

    def _on_mousewheel(self, event: tk.Event) -> str:
        if getattr(event, "num", None) == 4:
            self.listbox.yview_scroll(-1, "units")
        elif getattr(event, "num", None) == 5:
            self.listbox.yview_scroll(1, "units")
        elif event.delta:
            steps = max(1, abs(event.delta) // 120)
            self.listbox.yview_scroll(-steps if event.delta > 0 else steps, "units")
        return "break"


def main() -> None:
    root = tk.Tk()
    TodoApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
