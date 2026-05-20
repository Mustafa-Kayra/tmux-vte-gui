# tmux VTE GUI Terminal Emulator Wrapper

A lightweight Linux terminal emulator wrapper using Python with GTK4 and the VTE widget that embeds `tmux` as the core engine. By utilizing `tmux` under the hood, the wrapper guarantees native performance, truecolor rendering, and seamless layout persistence, all while providing a premium modern GUI container.

## Key Features

- **Tokyo Night Dark Palette**: Custom theme utilizing the Tokyo Night terminal colors for high visual aesthetic.
- **Dynamic GTK Tab Bar**: Displays tmux windows as native GTK tabs that can be clicked to switch, clicked `×` to close, or double-clicked to rename.
- **Minimal Top Header Bar**: Clean glassmorphism-styled header featuring quick split buttons, session management, and tab bar scroll.
- **Tmux Session Management**: Native switch session, rename session, create session (in new GTK windows), and session deletion features.
- **Session Persistence**: Closing the GUI wrapper detaches the underlying tmux sessions cleanly, preserving all splits, layout structures, and active process states. Re-opening the GUI seamlessly re-attaches and restores the exact state.
- **Truecolor & Native Speeds**: Direct VTE engine bindings guarantee high performance, truecolor configurations, and default shell configurations (like Bash, Zsh, or Fish) out-of-the-box.

---

## Arch Linux Installation Steps

Run the following command in terminal to install all required dependencies (GTK4, VTE for GTK4, PyGObject, and tmux):

```bash
sudo pacman -S python-gobject gtk4 vte4 tmux
```

---

## Running the Application

You can launch the terminal emulator wrapper by executing:

```bash
python3 tmux_vte.py
```

### Custom Session Startup
To attach/create a specific tmux session:

```bash
python3 tmux_vte.py --session mysession
# Or short form:
python3 tmux_vte.py -s mysession
```

---

## Keyboard Shortcuts

The GUI keyboard shortcuts are seamlessly mapped to direct tmux backend operations:

| Keybinding | Action Description | tmux Backend Command |
|---|---|---|
| `Ctrl+Shift+T` | Open New Terminal Tab | `tmux new-window` |
| `Ctrl+Shift+W` | Close Active Pane (closes tab if last pane) | `tmux kill-pane` |
| `Ctrl+Shift+E` | Split Pane Horizontally (side-by-side) | `tmux split-window -h` |
| `Ctrl+Shift+D` | Split Pane Vertically (stack top-bottom) | `tmux split-window -v` |
| `Ctrl+Tab` | Switch to Next Tab | `tmux select-window -t :+` |
| `Ctrl+Shift+Tab` | Switch to Previous Tab | `tmux select-window -t :-` |
| `Alt+1` to `Alt+9` | Direct Switch to Tab index 1-9 | `tmux select-window -t :1` to `:9` |
| `Alt+Left` / `Right` | Focus Left/Right split pane | `tmux select-pane -L` / `-R` |
| `Alt+Up` / `Down` | Focus Up/Down split pane | `tmux select-pane -U` / `-D` |
