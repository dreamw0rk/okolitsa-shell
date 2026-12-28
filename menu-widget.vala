// Native Niti.Widget. The menu owns its own Wayland layer and application ID.
namespace Okolitsa {
    public class MenuKey : Niti.Widget {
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

        construct {
            changed = iface.changed["icon-theme"].connect (icons_changed);
            button.add_css_class ("bar-widget");
            button.add_css_class ("okolitsa-key");
            button.tooltip_text = "Околица  ·  Super + Alt + Space";
            button.update_property (Gtk.AccessibleProperty.LABEL, "Командное меню Околицы", -1);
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
            button.clicked.connect (() => {
                try {
                    var program = Path.build_filename (Environment.get_home_dir (), ".local", "bin", "okolitsa-menu");
                    new GLib.Subprocess.newv ({ program }, SubprocessFlags.NONE);
                } catch (Error e) {
                    warning ("Околица — %s", e.message);
                }
            });
        }

        public override Gtk.Widget get_root () { return button; }
    }
}

public void peas_register_types (GLib.TypeModule module) {
    var obj = (Peas.ObjectModule) module;
    obj.register_extension_type (typeof (Niti.Widget), typeof (Okolitsa.MenuKey));
}
