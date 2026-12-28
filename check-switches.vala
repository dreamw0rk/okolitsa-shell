// Component test with the real extension page, GTK widgets and Staging.
// Run in a disposable build container with the helper stub from check-switches.sh.
static Adw.ExpanderRow? master;
static Adw.SwitchRow[] more;
static Adw.SwitchRow? panel;
static Adw.SwitchRow? shade;
static Adw.SwitchRow? apps;
static Adw.SwitchRow? calendar;
static Adw.SwitchRow? notifications;
static Adw.SwitchRow? power;
static void find_controls (Gtk.Widget w) {
    if (w is Adw.ExpanderRow && ((Adw.ExpanderRow)w).title == "Околица")
        master = (Adw.ExpanderRow) w;
    if (w is Adw.SwitchRow) {
        var s = (Adw.SwitchRow)w;
        if (s.title == "Панель") panel = s;
        if (s.title == "Шторка") shade = s;
        if (s.title == "Меню приложений") apps = s;
        if (s.title == "Календарь") calendar = s;
        if (s.title == "Уведомления") notifications = s;
        if (s.title == "Меню питания") power = s;
        if (s.title in new string[] {"Меню панели", "Переключение и подсказки", "Диалоги", "Настройки", "Окна GTK 4", "Экран блокировки", "Значки Околицы", "Командное меню"}) more += s;
    }
    for (var child = w.get_first_child (); child != null; child = child.get_next_sibling ())
        find_controls (child);
}
static void check_apply (string expected) throws Error {
    var path = Environment.get_home_dir () + "/applied";
    assert (!FileUtils.test (path, FileTest.EXISTS));
    var staging = NitiSettings.Staging.get_default ();
    assert (staging.dirty);
    staging.apply ();
    var context = MainContext.default ();
    for (int i = 0; i < 250; i++) {
        while (context.pending ()) context.iteration (false);
        if (master.is_sensitive () && FileUtils.test (path, FileTest.EXISTS)) break;
        Thread.usleep (10000);
    }
    string args;
    FileUtils.get_contents (path, out args);
    assert (args.strip () == expected);
    assert (!staging.dirty);
    FileUtils.remove (path);
    stdout.printf ("OK %s\n", expected);
}
int main () {
    Adw.init ();
    var page = new TunerNitiExtensions.ExtensionPage ();
    find_controls (page);
    assert (master != null && master.enable_expansion);
    assert (panel.active && shade.active && apps.active);
    try {
        assert (calendar.active && notifications.active && power.active);
        assert (more.length == 8);
        string[] keys = {"widgets","overlays","dialogs","settings","gtk","lock","icons","commands"};
        for (int i=0; i<8; i++) {
            assert (more[i].active);
            more[i].active = false;
            string expected = "set panel shade apps calendar notifications power";
            for (int j=i+1; j<8; j++) expected += " " + keys[j];
            check_apply (expected);
        }
        shade.active = false;
        check_apply ("set panel apps calendar notifications power");
        calendar.active = false;
        check_apply ("set panel apps notifications power");
        notifications.active = false;
        check_apply ("set panel apps power");
        power.active = false;
        check_apply ("set panel apps");
        panel.active = false;
        check_apply ("set apps");
        apps.active = false;
        check_apply ("set");
        assert (!master.enable_expansion);
        master.enable_expansion = true;
        check_apply ("set panel shade apps calendar notifications power widgets overlays dialogs settings gtk lock icons commands");
        master.enable_expansion = false;
        check_apply ("set");
        master.enable_expansion = true;
        check_apply ("set panel shade apps calendar notifications power widgets overlays dialogs settings gtk lock icons commands");
    } catch (Error e) { stderr.printf ("%s\n", e.message); return 1; }
    return 0;
}
