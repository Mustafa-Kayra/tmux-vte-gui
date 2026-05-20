#!/usr/bin/env python3
import sys
import os
import subprocess
import gi

# Specify exact library versions before importing
gi.require_version('Gtk', '4.0')
gi.require_version('Vte', '3.91')
gi.require_version('Gdk', '4.0')
gi.require_version('Pango', '1.0')

from gi.repository import Gtk, Vte, Gdk, GLib, Pango

class InputDialog(Gtk.Window):
    """A clean, non-deprecated modal dialog for taking text input."""
    def __init__(self, parent, title, prompt_text, default_value="", callback=None):
        super().__init__(title=title, transient_for=parent, modal=True)
        self.set_default_size(320, 140)
        self.callback = callback

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.set_margin_top(15)
        box.set_margin_bottom(15)
        box.set_margin_start(15)
        box.set_margin_end(15)
        
        label = Gtk.Label(label=prompt_text)
        label.set_halign(Gtk.Align.START)
        box.append(label)
        
        self.entry = Gtk.Entry()
        self.entry.set_text(default_value)
        self.entry.connect("activate", self.on_ok)
        box.append(self.entry)
        
        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_box.set_halign(Gtk.Align.END)
        
        cancel_btn = Gtk.Button(label="Cancel")
        cancel_btn.connect("clicked", lambda btn: self.destroy())
        btn_box.append(cancel_btn)
        
        ok_btn = Gtk.Button(label="OK")
        ok_btn.connect("clicked", self.on_ok)
        btn_box.append(ok_btn)
        
        box.append(btn_box)
        self.set_child(box)
        
    def on_ok(self, widget):
        text = self.entry.get_text().strip()
        if self.callback:
            self.callback(text)
        self.destroy()


class SessionDialog(Gtk.Window):
    """A clean, non-deprecated modal list dialog to switch tmux sessions."""
    def __init__(self, parent, sessions, current_session, callback):
        super().__init__(title="Switch Session", transient_for=parent, modal=True)
        self.set_default_size(280, 320)
        self.callback = callback
        
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.set_margin_top(15)
        box.set_margin_bottom(15)
        box.set_margin_start(15)
        box.set_margin_end(15)
        
        label = Gtk.Label(label="Select a tmux session to switch to:")
        label.set_halign(Gtk.Align.START)
        box.append(label)
        
        sw = Gtk.ScrolledWindow()
        sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        sw.set_vexpand(True)
        
        self.listbox = Gtk.ListBox()
        self.listbox.set_selection_mode(Gtk.SelectionMode.SINGLE)
        
        for sess in sessions:
            row = Gtk.ListBoxRow()
            row.session_name = sess
            
            lbl = Gtk.Label()
            lbl.set_halign(Gtk.Align.START)
            lbl.set_margin_top(6)
            lbl.set_margin_bottom(6)
            lbl.set_margin_start(8)
            lbl.set_margin_end(8)
            
            if sess == current_session:
                lbl.set_markup(f"<b>{sess} (current)</b>")
            else:
                lbl.set_text(sess)
                
            row.set_child(lbl)
            self.listbox.append(row)
            
        sw.set_child(self.listbox)
        box.append(sw)
        
        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_box.set_halign(Gtk.Align.END)
        
        cancel_btn = Gtk.Button(label="Cancel")
        cancel_btn.connect("clicked", lambda btn: self.destroy())
        btn_box.append(cancel_btn)
        
        ok_btn = Gtk.Button(label="Switch")
        ok_btn.connect("clicked", self.on_ok)
        btn_box.append(ok_btn)
        
        box.append(btn_box)
        self.set_child(box)
        
    def on_ok(self, widget):
        selected_row = self.listbox.get_selected_row()
        if selected_row and hasattr(selected_row, "session_name"):
            self.callback(selected_row.session_name)
        self.destroy()


class TmuxVteWindow(Gtk.ApplicationWindow):
    def __init__(self, app, session_name):
        super().__init__(application=app, title=f"Terminal - {session_name}")
        self.session_name = session_name
        self.cached_windows = []
        
        # Apply CSS styling
        self.load_css()
        self.set_default_size(950, 650)
        
        # Create HeaderBar
        header_bar = Gtk.HeaderBar()
        self.set_titlebar(header_bar)
        
        # Title label (placed left)
        self.title_label = Gtk.Label(label=self.session_name)
        self.title_label.add_css_class("title")
        header_bar.pack_start(self.title_label)
        
        # "New Tab" Button (placed right)
        new_tab_btn = Gtk.Button()
        new_tab_btn.set_icon_name("tab-new-symbolic")
        new_tab_btn.add_css_class("action-btn")
        new_tab_btn.add_css_class("new-tab-btn")
        new_tab_btn.set_tooltip_text("New Tab (Ctrl+Shift+T)")
        new_tab_btn.connect("clicked", self.on_new_tab_clicked)
        
        # "Split" Button with Dropdown Popover (placed right)
        self.split_menu_btn = Gtk.MenuButton()
        self.split_menu_btn.set_icon_name("view-grid-symbolic")
        self.split_menu_btn.add_css_class("action-btn")
        self.split_menu_btn.set_tooltip_text("Split Pane (Ctrl+Shift+E / Ctrl+Shift+D)")
        
        split_popover = Gtk.Popover()
        split_layout = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        
        split_h_btn = Gtk.Button(label="Split Horizontally")
        split_h_btn.connect("clicked", lambda b: self.on_split_h_clicked())
        split_layout.append(split_h_btn)
        
        split_v_btn = Gtk.Button(label="Split Vertically")
        split_v_btn.connect("clicked", lambda b: self.on_split_v_clicked())
        split_layout.append(split_v_btn)
        
        split_popover.set_child(split_layout)
        self.split_menu_btn.set_popover(split_popover)
        
        # "Session" Button with Dropdown Popover (placed right)
        self.session_menu_btn = Gtk.MenuButton()
        self.session_menu_btn.set_icon_name("open-menu-symbolic")
        self.session_menu_btn.add_css_class("action-btn")
        self.session_menu_btn.set_tooltip_text(f"Session: {self.session_name}")
        
        session_popover = Gtk.Popover()
        session_layout = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        
        rename_sess_btn = Gtk.Button(label="Rename Current Session")
        rename_sess_btn.connect("clicked", self.on_rename_session_clicked)
        session_layout.append(rename_sess_btn)
        
        new_sess_btn = Gtk.Button(label="Open New Session")
        new_sess_btn.connect("clicked", self.on_new_session_clicked)
        session_layout.append(new_sess_btn)
        
        switch_sess_btn = Gtk.Button(label="Switch Session")
        switch_sess_btn.connect("clicked", self.on_switch_session_clicked)
        session_layout.append(switch_sess_btn)
        
        kill_sess_btn = Gtk.Button(label="Kill Current Session")
        kill_sess_btn.connect("clicked", self.on_kill_session_clicked)
        session_layout.append(kill_sess_btn)
        
        session_popover.set_child(session_layout)
        self.session_menu_btn.set_popover(session_popover)
        
        # Pack items on the right side in reverse order
        header_bar.pack_end(self.session_menu_btn)
        header_bar.pack_end(self.split_menu_btn)
        header_bar.pack_end(new_tab_btn)
        
        # Main layout container
        main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(main_box)
        
        # Scrollable container for tmux window tabs (below header bar)
        tab_scroll = Gtk.ScrolledWindow()
        tab_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.NEVER)
        tab_scroll.add_css_class("tab-bar-container")
        
        self.tab_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        self.tab_box.add_css_class("tab-container")
        tab_scroll.set_child(self.tab_box)
        main_box.append(tab_scroll)
        
        # Scrolled window wrapper for VTE terminal
        self.terminal_scrolled = Gtk.ScrolledWindow()
        self.terminal_scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.NEVER) # Let tmux handle scrollbacks
        self.terminal_scrolled.set_vexpand(True)
        self.terminal_scrolled.set_hexpand(True)
        main_box.append(self.terminal_scrolled)
        
        # Instantiate VTE Terminal
        self.terminal = Vte.Terminal.new()
        self.terminal.add_css_class("vte-terminal")
        self.terminal.set_mouse_autohide(True)
        self.terminal.set_scroll_on_output(True)
        self.terminal.set_scroll_on_keystroke(True)
        self.apply_terminal_theme()
        
        self.terminal_scrolled.set_child(self.terminal)
        
        # Setup tmux and run it inside the VTE terminal
        self.init_tmux_session()
        
        # Event controller for keybindings
        key_controller = Gtk.EventControllerKey()
        key_controller.connect("key-pressed", self.on_key_pressed)
        self.add_controller(key_controller)
        
        # Close window when shell/tmux client exits
        self.terminal.connect("child-exited", self.on_child_exited)
        
        # Set up periodic polling for tmux window status (every 500ms)
        GLib.timeout_add(500, self.poll_status)

    def load_css(self):
        """Loads styles.css to style the application."""
        css_provider = Gtk.CssProvider()
        script_dir = os.path.dirname(os.path.abspath(__file__))
        css_path = os.path.join(script_dir, "styles.css")
        try:
            css_provider.load_from_path(css_path)
            Gtk.StyleContext.add_provider_for_display(
                Gdk.Display.get_default(),
                css_provider,
                Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
            )
        except Exception as e:
            print(f"Warning: Failed to load CSS stylesheet: {e}", file=sys.stderr)

    def apply_terminal_theme(self):
        """Applies Catppuccin Mocha terminal colors and font."""
        try:
            desc = Pango.FontDescription.from_string("JetBrainsMono Nerd Font 11")
            self.terminal.set_font(desc)
        except Exception as e:
            print(f"Warning: Failed to set monospace font: {e}", file=sys.stderr)
            
        catppuccin_colors = [
            "#45475a", "#f38ba8", "#a6e3a1", "#f9e2af",
            "#89b4fa", "#f5c2e7", "#94e2d5", "#bac2de",
            "#585b70", "#f38ba8", "#a6e3a1", "#f9e2af",
            "#89b4fa", "#f5c2e7", "#94e2d5", "#a6adc8"
        ]
        
        def make_rgba(hex_color):
            rgba = Gdk.RGBA()
            rgba.parse(hex_color)
            return rgba
            
        try:
            palette = [make_rgba(c) for c in catppuccin_colors]
            self.terminal.set_colors(
                make_rgba('#cdd6f4'), # Foreground
                make_rgba('#1e1e2e'), # Background
                palette
            )
        except Exception as e:
            print(f"Warning: Failed to apply terminal color palette: {e}", file=sys.stderr)

    def init_tmux_session(self):
        """Spawns tmux session and connects VTE terminal."""
        # Ensure session exists (detached)
        subprocess.run(['tmux', 'new-session', '-d', '-s', self.session_name], capture_output=True)
        # Apply session settings
        subprocess.run(['tmux', 'set-option', '-t', self.session_name, 'mouse', 'on'], capture_output=True)
        subprocess.run(['tmux', 'set-option', '-t', self.session_name, 'status', 'off'], capture_output=True)
        
        argv = ['/usr/bin/tmux', 'attach-session', '-t', self.session_name]
        
        self.terminal.spawn_async(
            pty_flags=Vte.PtyFlags.DEFAULT,
            working_directory=None,
            argv=argv,
            envv=None,
            spawn_flags=GLib.SpawnFlags.DEFAULT,
            child_setup=None,
            timeout=-1,
            cancellable=None,
            callback=self.on_spawn_complete,
            user_data=None
        )

    def on_spawn_complete(self, terminal, pid, error, user_data):
        if error:
            print(f"Error: Failed to spawn tmux process: {error.message}", file=sys.stderr)
            self.show_error_dialog(f"Failed to spawn tmux client: {error.message}")
        else:
            print(f"Successfully attached to tmux session '{self.session_name}' (PID: {pid})")

    def show_error_dialog(self, message):
        dialog = Gtk.Window(title="Error", transient_for=self, modal=True)
        dialog.set_default_size(250, 100)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        box.set_margin_top(15)
        box.set_margin_bottom(15)
        box.set_margin_start(15)
        box.set_margin_end(15)
        
        lbl = Gtk.Label(label=message)
        box.append(lbl)
        
        btn = Gtk.Button(label="Close")
        btn.connect("clicked", lambda b: dialog.destroy())
        box.append(btn)
        
        dialog.set_child(box)
        dialog.present()

    def on_child_exited(self, terminal, status):
        print(f"tmux child process exited (status: {status}). Closing wrapper window.")
        self.destroy()

    def poll_status(self):
        """Timer callback that polls tmux status. Stops if window is closed."""
        if not self.get_realized():
            return False
        self.update_tabs()
        return True

    def update_tabs(self):
        """Queries tmux and syncs active window tabs and session label."""
        try:
            # Check if session name was renamed externally
            res_sess = subprocess.run(
                ['tmux', 'display-message', '-t', self.session_name, '-p', '#S'],
                capture_output=True, text=True
            )
            if res_sess.returncode == 0:
                actual_sess = res_sess.stdout.strip()
                if actual_sess != self.session_name:
                    self.session_name = actual_sess
                    self.session_menu_btn.set_tooltip_text(f"Session: {self.session_name}")
                    self.title_label.set_text(self.session_name)
                    self.set_title(f"Terminal - {self.session_name}")

            # List windows in the current session
            res = subprocess.run(
                ['tmux', 'list-windows', '-t', self.session_name, '-F', '#I:#W:#{window_active}'],
                capture_output=True, text=True, check=True
            )
            
            lines = res.stdout.strip().split('\n')
            windows = []
            for line in lines:
                if not line:
                    continue
                parts = line.split(':', 2)
                if len(parts) == 3:
                    idx_str, name, active_str = parts
                    windows.append((int(idx_str), name, active_str == '1'))
            
            # Rebuild widgets only if window state has updated
            if windows != self.cached_windows:
                self.cached_windows = windows
                self.rebuild_tab_widgets(windows)
                
        except Exception as e:
            # Handles issues like temporary command failures when tmux is initializing or closing
            pass

    def rebuild_tab_widgets(self, windows):
        """Recreates the visual tab buttons based on active tmux windows."""
        # Clean existing children
        while (child := self.tab_box.get_first_child()) is not None:
            self.tab_box.remove(child)
            
        for idx, name, active in windows:
            # Container box for the tab item (not a button itself)
            tab_item = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
            tab_item.add_css_class("tab-item")
            if active:
                tab_item.add_css_class("active")
                
            # Tab label button (flat button)
            lbl_btn = Gtk.Button(label=f"{idx}: {name}")
            lbl_btn.add_css_class("tab-lbl-btn")
            lbl_btn.connect("clicked", lambda b, i=idx: self.on_tab_clicked(i))
            
            # Setup Gesture on the label button for Double Click to Rename
            gesture = Gtk.GestureClick.new()
            gesture.set_button(1)
            gesture.connect("pressed", lambda g, n_press, x, y, i=idx: self.on_tab_pressed(n_press, i))
            lbl_btn.add_controller(gesture)
            
            tab_item.append(lbl_btn)
            
            # Tab Close Button (x) as a separate sibling button
            close_btn = Gtk.Button(label="×")
            close_btn.add_css_class("tab-close-btn")
            close_btn.connect("clicked", lambda b, i=idx: self.on_close_tab_clicked(i))
            tab_item.append(close_btn)
            
            self.tab_box.append(tab_item)

    def on_tab_clicked(self, idx):
        self.run_tmux(['select-window', '-t', f"{self.session_name}:{idx}"])
        self.update_tabs()

    def on_close_tab_clicked(self, idx):
        self.run_tmux(['kill-window', '-t', f"{self.session_name}:{idx}"])
        self.update_tabs()

    def on_tab_pressed(self, n_press, idx):
        if n_press == 2:
            InputDialog(
                self,
                "Rename Tab",
                f"Enter new name for window {idx}:",
                default_value="",
                callback=lambda new_name, i=idx: self.rename_window(i, new_name)
            ).present()

    def rename_window(self, idx, new_name):
        if not new_name:
            return
        self.run_tmux(['rename-window', '-t', f"{self.session_name}:{idx}", new_name])
        self.update_tabs()

    # Action Trigger Functions
    def on_new_tab_clicked(self, btn):
        self.run_tmux(['new-window', '-t', self.session_name])
        self.update_tabs()

    def on_split_h_clicked(self):
        self.run_tmux(['split-window', '-h', '-t', self.session_name])
        self.split_menu_btn.get_popover().popdown()
        self.update_tabs()

    def on_split_v_clicked(self):
        self.run_tmux(['split-window', '-v', '-t', self.session_name])
        self.split_menu_btn.get_popover().popdown()
        self.update_tabs()

    def on_rename_session_clicked(self, btn):
        self.session_menu_btn.get_popover().popdown()
        InputDialog(
            self,
            "Rename Session",
            "Enter new name for current session:",
            default_value=self.session_name,
            callback=self.rename_session
        ).present()

    def rename_session(self, new_name):
        if not new_name:
            return
        try:
            subprocess.run(['tmux', 'rename-session', '-t', self.session_name, new_name], check=True)
            self.session_name = new_name
            self.session_menu_btn.set_tooltip_text(f"Session: {self.session_name}")
            self.title_label.set_text(self.session_name)
            self.set_title(f"Terminal - {self.session_name}")
        except Exception as e:
            print(f"Error renaming session: {e}", file=sys.stderr)

    def on_new_session_clicked(self, btn):
        self.session_menu_btn.get_popover().popdown()
        InputDialog(
            self,
            "Open New Session",
            "Enter name for the new session (starts in a new window):",
            default_value="gtkmux-new",
            callback=self.create_session
        ).present()

    def create_session(self, name):
        if not name:
            return
        # Start a new window within this Python GtkApplication instance
        app = self.get_application()
        new_win = TmuxVteWindow(app, name)
        new_win.present()

    def on_switch_session_clicked(self, btn):
        self.session_menu_btn.get_popover().popdown()
        try:
            res = subprocess.run(['tmux', 'list-sessions', '-F', '#S'], capture_output=True, text=True, check=True)
            sessions = res.stdout.strip().split('\n')
            SessionDialog(self, sessions, self.session_name, self.switch_session).present()
        except Exception as e:
            print(f"Error listing sessions: {e}", file=sys.stderr)

    def switch_session(self, new_session_name):
        """Attaches the terminal to a different tmux session."""
        self.session_name = new_session_name
        self.session_menu_btn.set_tooltip_text(f"Session: {self.session_name}")
        self.title_label.set_text(self.session_name)
        self.set_title(f"Terminal - {self.session_name}")
        
        # Ensure targeted session runs in the background
        subprocess.run(['tmux', 'new-session', '-d', '-s', self.session_name], capture_output=True)
        subprocess.run(['tmux', 'set-option', '-t', self.session_name, 'mouse', 'on'], capture_output=True)
        subprocess.run(['tmux', 'set-option', '-t', self.session_name, 'status', 'off'], capture_output=True)
        
        # Recreate Terminal attachment
        self.terminal_scrolled.set_child(None)
        
        self.terminal = Vte.Terminal.new()
        self.terminal.add_css_class("vte-terminal")
        self.terminal.set_mouse_autohide(True)
        self.terminal.set_scroll_on_output(True)
        self.terminal.set_scroll_on_keystroke(True)
        self.apply_terminal_theme()
        self.terminal.connect("child-exited", self.on_child_exited)
        
        self.terminal_scrolled.set_child(self.terminal)
        
        # Attach VTE to new session
        argv = ['/usr/bin/tmux', 'attach-session', '-t', self.session_name]
        self.terminal.spawn_async(
            pty_flags=Vte.PtyFlags.DEFAULT,
            working_directory=None,
            argv=argv,
            envv=None,
            spawn_flags=GLib.SpawnFlags.DEFAULT,
            child_setup=None,
            timeout=-1,
            cancellable=None,
            callback=self.on_spawn_complete,
            user_data=None
        )
        
        self.update_tabs()

    def on_kill_session_clicked(self, btn):
        self.session_menu_btn.get_popover().popdown()
        try:
            subprocess.run(['tmux', 'kill-session', '-t', self.session_name], check=True)
            # Query if there are other sessions remaining
            res = subprocess.run(['tmux', 'list-sessions', '-F', '#S'], capture_output=True, text=True)
            if res.returncode == 0 and res.stdout.strip():
                sessions = res.stdout.strip().split('\n')
                # Switch to first available
                self.switch_session(sessions[0])
            else:
                # Switch/Create a default session if no more exist
                self.switch_session("gtkmux")
        except Exception as e:
            print(f"Error killing session: {e}", file=sys.stderr)

    def run_tmux(self, args):
        """Helper to run tmux commands securely in background."""
        try:
            subprocess.run(['tmux'] + args, check=True, capture_output=True)
        except Exception as e:
            print(f"Error running tmux command: {e}", file=sys.stderr)

    def on_key_pressed(self, controller, keyval, keycode, state):
        """Key event interceptor to redirect GUI shortcuts to tmux commands."""
        is_ctrl = bool(state & Gdk.ModifierType.CONTROL_MASK)
        is_shift = bool(state & Gdk.ModifierType.SHIFT_MASK)
        is_alt = bool(state & Gdk.ModifierType.ALT_MASK)

        # Get character value of keypress
        char = ""
        if Gdk.keyval_to_unicode(keyval) != 0:
            char = chr(Gdk.keyval_to_unicode(keyval)).lower()

        # Keyboard combinations matching: Ctrl+Shift
        if is_ctrl and is_shift:
            if char == 't':
                # Create New Tab
                self.run_tmux(['new-window', '-t', self.session_name])
                self.update_tabs()
                return True
            elif char == 'w':
                # Close Current Pane
                self.run_tmux(['kill-pane', '-t', self.session_name])
                self.update_tabs()
                return True
            elif char == 'e':
                # Split Horizontally (Vertical Pane split layout)
                self.run_tmux(['split-window', '-h', '-t', self.session_name])
                self.update_tabs()
                return True
            elif char == 'd':
                # Split Vertically (Horizontal Pane split layout)
                self.run_tmux(['split-window', '-v', '-t', self.session_name])
                self.update_tabs()
                return True

        # Keyboard combinations matching: Ctrl
        if is_ctrl:
            if keyval == Gdk.KEY_Tab:
                if is_shift:
                    # Switch to Previous Tab
                    self.run_tmux(['select-window', '-t', f"{self.session_name}:-"])
                else:
                    # Switch to Next Tab
                    self.run_tmux(['select-window', '-t', f"{self.session_name}:+"])
                self.update_tabs()
                return True

        # Keyboard combinations matching: Alt
        if is_alt:
            if keyval == Gdk.KEY_Left:
                self.run_tmux(['select-pane', '-L', '-t', self.session_name])
                return True
            elif keyval == Gdk.KEY_Right:
                self.run_tmux(['select-pane', '-R', '-t', self.session_name])
                return True
            elif keyval == Gdk.KEY_Up:
                self.run_tmux(['select-pane', '-U', '-t', self.session_name])
                return True
            elif keyval == Gdk.KEY_Down:
                self.run_tmux(['select-pane', '-D', '-t', self.session_name])
                return True
            elif char in '123456789':
                # Switch to Tab 1-9
                self.run_tmux(['select-window', '-t', f"{self.session_name}:{char}"])
                self.update_tabs()
                return True

        return False  # Let all other key events flow directly into the terminal


class TmuxVteApp(Gtk.Application):
    def __init__(self, session_name="gtkmux"):
        super().__init__(application_id='org.example.TmuxVte')
        self.session_name = session_name
        
    def do_activate(self):
        win = TmuxVteWindow(self, self.session_name)
        win.present()


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Lightweight GTK4/VTE tmux Terminal Wrapper")
    parser.add_argument("-s", "--session", default="gtkmux", help="Name of the tmux session (default: gtkmux)")
    args = parser.parse_known_args()[0]
    
    app = TmuxVteApp(session_name=args.session)
    
    # Run application bypassing default argv parsing to ignore our custom CLI args
    app.run([sys.argv[0]])

if __name__ == "__main__":
    main()
