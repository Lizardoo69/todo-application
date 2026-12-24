# To-Do List

A simple desktop to-do list built with Python and Tkinter. It needs no extra packages.

## Features

- Add a task by typing it and pressing **Enter** (or clicking **Add task**).
- Select a task and click **Mark as done** (or double-click it) to mark it done or undone.
- Select a task and click **Delete** (or press the **Delete** key) to remove it.
- Click **Clear completed** to remove all finished tasks in the current group at once.
- Use the **Group** button in the bottom-right corner to keep tasks in separate lists.
  - Pick a group from the menu to switch to it; new tasks are added to the active group.
  - Choose **New group…** to create one (up to 24 characters), **Rename this group…** to rename it, or **Delete this group…** to remove it.
  - Deleting a group moves its tasks into **General**; General itself cannot be renamed or deleted.
- Tasks, groups and the active group are saved to `tasks.json` in this folder, so they are still there the next time you open the app.
- Older task files that only contain a plain list of tasks are upgraded automatically: those tasks appear in **General**.

## Design

- Coffee-pastel palette: steamed milk, caramel, mocha, blush and cream.
- Black outlines around the input, list and buttons.
- Buttons have a small offset shadow and press down when clicked.
- The window keeps a **16:20 (4:5)** portrait shape. It opens at up to 640×800 and scales down to fit smaller screens (for example 512×640 on a 1536×864 display), never smaller than 480×600.

## Run it

You need Python 3 with Tkinter (included with the standard Python installer on Windows and macOS).

```bash
python todo.py
```

On some Linux systems you may first need to install Tkinter, for example:

```bash
sudo apt install python3-tk
```

## Windows executable

A ready-to-run `dist/ToDoList.exe` is included, so the app can be opened without Python installed. Move it anywhere you like — it saves `tasks.json` in the same folder as the `.exe`.

To rebuild it (after `pip install pyinstaller`):

```bash
pyinstaller --onefile --windowed --name ToDoList todo.py
```

## Files

- `todo.py` — the whole application.
- `dist/ToDoList.exe` — the packaged Windows app.
- `tasks.json` — created automatically the first time you add a task; stores your tasks and groups.
