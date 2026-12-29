# Okolitsa for ALT Atomic Niri

[Русский](../README.md) · [Screenshots](https://dreamw0rk.github.io/takt/?lang=en&project=okolitsa#gallery) · [Signed release](https://altlinux.space/mindw0rk/okolitsa-shell/releases/tag/v6.2.0)

Okolitsa is a user extension for the Niti shell. Its panel widget opens a command menu and lets you choose which of 14 desktop components to style. Choose **Interface language** in the panel widget or **Settings → Interface language** in the command menu. Highlight Takt and press Enter to launch it, or Right to choose a tool. The native build takes precedence over Flatpak. Choose System default, Русский or English. Unsupported locales fall back to English. [Takt](https://github.com/dreamw0rk/takt) is a separate, optional launcher.

## Preview · Pocket

Type `takt pocket` in the command menu. The shortcut is offered only if the selected Takt desktop entry advertises the Pocket action. Takt owns the shelf and the data. Okolitsa just launches it.

## Preview · Command search

Open Universal Search in the menu, then type `>` in Takt. Without Takt, the menu opens Niti search. Try `> theme nord`, `> wallpaper`, `> focus 45`, `> focus stop` or `> updates`. Takt owns desktop actions and focus. Only theme and wallpaper actions come from the optional profile. The focus timer preserves an existing Do Not Disturb setting. The theme gallery is optional.

## Install from the Niti catalog

You need a running Niti session with Forgejo release support, the `balanced` or `full` profile and an x86_64 or aarch64 system. The profile uses native libraries built for NitiVala `7d88b11` and NiriSettings `b391763`. Verify compatibility before applying it to another build.

1. Open **Settings → Extensions → Add plugin by link** and paste this repository URL.

   ```text
   https://altlinux.space/mindw0rk/okolitsa-shell
   ```

2. Choose **Околица**. Before installing, review the requested permissions and verify publisher `mindw0rk` and the [Minisign key](../packaging/niti/okolitsa-shell.pub) fingerprint.

   ```text
   SHA256:8c1e9da940fd0b74832d51766ee22bce2c3d379128b771a1d310625c1a541150
   ```

3. Click the sliders icon on the panel. You can open the menu immediately. Select **Установить оформление** to apply the desktop profile. This can restart the panel and app grid. The widget runs inside the panel process and can read and write files, use the session bus and run commands as your user.

Once the profile is installed, press **Super + Alt + Space** for commands and **Super + G** for the app grid. Use **Ctrl + D** in Takt search to toggle a favorite. The [Omarchy gallery](../themes/README.md) is optional.

**Development builds.** A single triangle button opens the menu on left-click and the controls on right-click or Shift+F10. Before setup and when commands are off, left-click opens the controls too. Update the catalog extension first, then update the installed profile. The existing catalog button keeps its position, falling back to the old menu position. System pages open in the distribution’s NiriSettings. Use **Super + Alt + Space → Appearance → Configure Okolitsa** to manage the profile. Before upgrading, quit Settings with Ctrl+Q. The upgrade backs up managed launchers and the verified old executable under `~/.local/state/okolitsa-shell/legacy-settings/`. Yantar keeps the palettes and wallpapers. Stock Settings shows color swatches.

New installs use the system Niti grid and search. Changing the app menu style leaves service configuration and favorites alone. Updating an older profile keeps its current grid mode. Choose **Use system grid** in the widget or run `~/.local/bin/okolitsa-shell grid stock`. The favorites strip and Ctrl+D inside the grid may disappear. Use `grid status` to check the mode. Only upgraded profiles with verified copies of their old libraries can use `grid legacy` to switch back.

For a full rollback, first choose **Удалить оформление** in the widget, then disable and remove the widget in Niti Settings. Removing the widget alone leaves the profile in place.

## License

The original code and artwork of Okolitsa are licensed under the [GNU GPL version 3](../LICENSE) or, at your option, any later version ([`GPL-3.0-or-later`](../NOTICE)). Third-party components retain their respective licenses.

[Report a bug](https://github.com/dreamw0rk/okolitsa-shell/issues/new/choose) · [Third-party licenses](../LICENSES/README.md)
