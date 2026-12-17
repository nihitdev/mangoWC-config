#!/usr/bin/env python3
"""Show a small PipeWire volume slider below MangoBar."""
import json
import subprocess

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, Gtk, GtkLayerShell

SINK = "@DEFAULT_AUDIO_SINK@"
WIDTH = 238
MARGIN = 8


def volume_state():
    output = subprocess.check_output(["wpctl", "get-volume", SINK], text=True)
    return round(float(output.split()[1]) * 100), "[MUTED]" in output


def place_popup(window):
    GtkLayerShell.init_for_window(window)
    GtkLayerShell.set_namespace(window, "mangobar-volume")
    GtkLayerShell.set_layer(window, GtkLayerShell.Layer.OVERLAY)
    GtkLayerShell.set_exclusive_zone(window, -1)
    GtkLayerShell.set_keyboard_mode(window, GtkLayerShell.KeyboardMode.ON_DEMAND)
    GtkLayerShell.set_anchor(window, GtkLayerShell.Edge.TOP, True)
    GtkLayerShell.set_anchor(window, GtkLayerShell.Edge.LEFT, True)
    GtkLayerShell.set_margin(window, GtkLayerShell.Edge.TOP, 22)

    display = Gdk.Display.get_default()
    monitor = display.get_primary_monitor() or display.get_monitor(0)
    try:
        cursor = json.loads(subprocess.check_output(["mmsg", "get", "cursorpos"], text=True))
    except (OSError, ValueError, subprocess.CalledProcessError):
        cursor = None
    if cursor:
        monitor = display.get_monitor_at_point(int(cursor["x"]), int(cursor["y"])) or monitor
    geometry = monitor.get_geometry()
    x = int(cursor["x"]) - geometry.x - WIDTH // 2 if cursor else geometry.width - WIDTH - MARGIN
    GtkLayerShell.set_monitor(window, monitor)
    GtkLayerShell.set_margin(window, GtkLayerShell.Edge.LEFT, max(MARGIN, min(x, geometry.width - WIDTH - MARGIN)))


def activate(app):
    existing = next(iter(app.get_windows()), None)
    if existing:
        existing.destroy()
        return

    try:
        volume, muted = volume_state()
    except subprocess.CalledProcessError:
        return
    window = Gtk.ApplicationWindow(application=app, decorated=False, resizable=False)
    window.set_name("volume-popup")
    window.set_default_size(WIDTH, -1)
    place_popup(window)

    css = Gtk.CssProvider()
    css.load_from_data(b"""
        #volume-popup { background-color: #272c1e; color: #e3e3d7;
                        border: 1px solid #606a4d; }
        #volume-popup button { color: #e3e3d7; }
        #volume-popup scale highlight { background-color: #c9e48c; }
        #volume-popup scale slider { background-color: #e3e3d7; }
    """)
    Gtk.StyleContext.add_provider_for_screen(
        window.get_screen(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
    )

    row = Gtk.Box(spacing=6, margin=8)
    mute = Gtk.Button()
    mute.set_relief(Gtk.ReliefStyle.NONE)
    mute.set_tooltip_text("Mute or unmute")
    mute.get_accessible().set_name("Mute or unmute")
    icon = Gtk.Image()
    mute.set_image(icon)
    slider = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
    slider.set_draw_value(False)
    slider.set_value(volume)
    slider.get_accessible().set_name("Output volume")
    percent = Gtk.Label(label=f"{volume}%")
    percent.set_width_chars(4)
    percent.set_xalign(1)

    def update_icon():
        name = "audio-volume-muted-symbolic" if muted else "audio-volume-high-symbolic"
        icon.set_from_icon_name(name, Gtk.IconSize.BUTTON)

    def toggle_mute(_button):
        nonlocal muted
        if subprocess.call(["wpctl", "set-mute", SINK, "toggle"]) == 0:
            muted = not muted
            update_icon()

    def set_volume(scale):
        value = round(scale.get_value())
        if subprocess.call(["wpctl", "set-volume", "-l", "1.0", SINK, f"{value}%"]) == 0:
            percent.set_text(f"{value}%")

    def key_pressed(_window, event):
        if event.keyval == Gdk.KEY_Escape:
            window.destroy()
            return True
        return False

    update_icon()
    mute.connect("clicked", toggle_mute)
    slider.connect("value-changed", set_volume)
    window.connect("key-press-event", key_pressed)
    row.pack_start(mute, False, False, 0)
    row.pack_start(slider, True, True, 0)
    row.pack_start(percent, False, False, 0)
    window.add(row)
    window.show_all()


app = Gtk.Application(application_id="local.mango.VolumePopup")
app.connect("activate", activate)
raise SystemExit(app.run())
