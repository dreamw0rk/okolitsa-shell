// One Niti.Widget for both distribution formats. Windows run outside the panel.
namespace OkolitsaCatalog {
    public class ShellButton : Niti.Widget {
        private Gtk.Button button = new Gtk.Button ();

        private GLib.Settings iface = new GLib.Settings ("org.gnome.desktop.interface");
        private ulong changed;

        private void icons_changed () {
            var gtk = Gtk.Settings.get_default ();
            var name = iface.get_string ("icon-theme");
            if (gtk != null && name != "" && name != gtk.gtk_icon_theme_name)
                gtk.gtk_icon_theme_name = name;
        }

        public override void dispose () {
            if (changed != 0) { iface.disconnect (changed); changed = 0; }
            base.dispose ();
        }

        private static bool shell_english () {
            string value;
            try {
                FileUtils.get_contents (GLib.Path.build_filename (Environment.get_home_dir (),
                    ".config", "okolitsa-shell", "language"), out value);
                if (value.strip () == "ru" || value.strip () == "en")
                    return value.strip () == "en";
            } catch (FileError e) {}
            string locale = Environment.get_variable ("LC_ALL") ?? "";
            if (locale == "") locale = Environment.get_variable ("LC_MESSAGES") ?? "";
            if (locale == "") locale = Environment.get_variable ("LANG") ?? "";
            if (locale == "C" || locale == "POSIX") return true;
            string list = (Environment.get_variable ("LANGUAGE") ?? "") + ":" + locale;
            foreach (string tag in list.split (":")) {
                var code = tag.down ().split_set ("_-@.", 2)[0];
                if (code == "ru" || code == "en") return code == "en";
            }
            return true;
        }

        private static string profile_path (string name) {
            return Path.build_filename (Environment.get_home_dir (), ".local", "share", "okolitsa-shell", name);
        }

        private static bool menu_enabled () {
            string link = Path.build_filename (Environment.get_home_dir (), ".local", "bin", "okolitsa-menu");
            try {
                return FileUtils.read_link (link) == profile_path ("menu.py") &&
                    FileUtils.test (link, FileTest.IS_EXECUTABLE) &&
                    FileUtils.test (profile_path ("controls.py"), FileTest.IS_REGULAR);
            } catch (FileError e) { return false; }
        }

        private static void open_window (bool controls) {
            string script = Path.build_filename (Environment.get_user_data_dir (), "niti-vala",
                "extensions", "okolitsa-shell", "current", "panel.py");
            if (!controls && menu_enabled ()) {
                script = profile_path ("menu.py");
            } else if (!FileUtils.test (script, FileTest.IS_REGULAR)) {
                script = profile_path ("controls.py");
            }
            if (!FileUtils.test (script, FileTest.IS_REGULAR)) return;
            try {
                // A profile update can restart Niti. Let Niri own the child process.
                new Subprocess (SubprocessFlags.NONE, "niri", "msg", "action", "spawn", "--",
                    "/usr/bin/python3", "-I", "-B", script, null);
            } catch (Error e) {
                warning ("Okolitsa: %s", e.message);
            }
        }

        private void update_language () {
            bool en = shell_english ();
            bool menu = menu_enabled ();
            string label = menu ? (en ? "Okolitsa command menu" : "Командное меню Околицы")
                                : (en ? "Okolitsa settings" : "Управление Околицей");
            button.tooltip_text = menu ? label + "  ·  Super + Alt + Space\n" +
                (en ? "Settings: right-click or Shift+F10" : "Настройки — правая кнопка или Shift+F10") : label;
            button.update_property (Gtk.AccessibleProperty.LABEL, label, -1);
        }

        construct {
            changed = iface.changed["icon-theme"].connect (icons_changed);
            button.add_css_class ("bar-widget");
            button.add_css_class ("okolitsa-key");
            update_language ();
            var hover = new Gtk.EventControllerMotion ();
            var owner = WeakRef (this);
            hover.enter.connect ((x, y) => {
                var widget = owner.get () as ShellButton;
                if (widget != null) widget.update_language ();
            });
            button.add_controller (hover);
            var focus = new Gtk.EventControllerFocus ();
            focus.enter.connect (() => {
                var widget = owner.get () as ShellButton;
                if (widget != null) widget.update_language ();
            });
            button.add_controller (focus);
            var mark = new Gtk.DrawingArea () { content_width = 20, content_height = 20,
                halign = Gtk.Align.CENTER, valign = Gtk.Align.CENTER };
            mark.set_draw_func ((area, cr, w, h) => {
                double k = double.min (w, h) / 24.0;
                cr.translate ((w-24*k)/2, (h-24*k)/2);
                cr.scale (k, k);
                Gdk.RGBA color = area.get_color ();
                cr.set_source_rgba (color.red, color.green, color.blue, color.alpha);
                cr.set_line_cap (Cairo.LineCap.ROUND);
                cr.set_line_join (Cairo.LineJoin.ROUND);
                cr.set_line_width (2.3);
                cr.move_to (2.5, 18.5);
                cr.line_to (12, 3.5);
                cr.line_to (21.5, 18.5);
                cr.line_to (16, 18.5);
                cr.line_to (12, 12);
                cr.line_to (8, 18.5);
                cr.close_path ();
                cr.stroke ();
            });
            button.set_child (mark);
            button.clicked.connect (() => open_window (false));
            var secondary = new Gtk.GestureClick ();
            secondary.set_button (Gdk.BUTTON_SECONDARY);
            secondary.released.connect ((count, x, y) => {
                if (count == 1) open_window (true);
            });
            button.add_controller (secondary);
            var keys = new Gtk.EventControllerKey ();
            keys.key_pressed.connect ((key, code, mods) => {
                if (key != Gdk.Key.Menu && !(key == Gdk.Key.F10 &&
                        (mods & Gdk.ModifierType.SHIFT_MASK) != 0)) return false;
                open_window (true);
                return true;
            });
            button.add_controller (keys);
        }

        public override Gtk.Widget get_root () { return button; }
    }
}

public void peas_register_types (GLib.TypeModule module) {
    var obj = (Peas.ObjectModule) module;
    obj.register_extension_type (typeof (Niti.Widget), typeof (OkolitsaCatalog.ShellButton));
}
