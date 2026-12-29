// This widget is independent from the optional, locally managed okolitsa-menu.
namespace OkolitsaCatalog {
    public class StyleButton : Niti.Widget {
        private Gtk.Button button;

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

        private void update_language () {
            bool en = shell_english ();
            button.tooltip_text = en ? "Okolitsa · Appearance and menu" : "Околица · Оформление и меню";
            button.update_property (Gtk.AccessibleProperty.LABEL, en ? "Okolitsa settings" : "Управление Околицей", -1);
        }

        construct {
            button = new Gtk.Button ();
            button.add_css_class ("bar-widget");
            update_language ();
            var hover = new Gtk.EventControllerMotion ();
            hover.enter.connect ((x, y) => update_language ());
            button.add_controller (hover);
            var mark = new Gtk.DrawingArea () {
                content_width = 20, content_height = 20,
                halign = Gtk.Align.CENTER, valign = Gtk.Align.CENTER
            };
            mark.set_draw_func ((area, cr, width, height) => {
                double factor = double.min (width, height) / 24;
                cr.translate ((width - 24 * factor) / 2, (height - 24 * factor) / 2);
                cr.scale (factor, factor);
                var color = area.get_color ();
                cr.set_source_rgba (color.red, color.green, color.blue, color.alpha);
                cr.set_line_cap (Cairo.LineCap.ROUND);
                cr.set_line_width (1.95);
                for (int i = 0; i < 3; i++) {
                    double y = 5 + 7 * i;
                    double x = i == 1 ? 16 : (i == 0 ? 8 : 10);
                    cr.move_to (3, y);
                    cr.line_to (x - 2.3, y);
                    cr.move_to (x + 2.3, y);
                    cr.line_to (21, y);
                    cr.new_sub_path ();
                    cr.arc (x, y, 2.3, 0, Math.PI * 2);
                }
                cr.stroke ();
            });
            button.set_child (mark);
            button.clicked.connect (() => {
                // Running under the compositor keeps the window alive while
                // the user explicitly asks the profile installer to restart Niti.
                string panel = Path.build_filename (Environment.get_user_data_dir (),
                    "niti-vala", "extensions", "okolitsa-shell", "current", "panel.py");
                try {
                    new Subprocess.newv ({"/usr/bin/niri", "msg", "action", "spawn", "--",
                        "/usr/bin/python3", "-I", "-B", panel}, SubprocessFlags.NONE);
                } catch (Error e) {
                    warning ("Околица: %s", e.message);
                }
            });
        }

        public override Gtk.Widget get_root () { return button; }
    }
}

public void peas_register_types (GLib.TypeModule module) {
    var obj = (Peas.ObjectModule) module;
    obj.register_extension_type (typeof (Niti.Widget), typeof (OkolitsaCatalog.StyleButton));
}
