import os, socket, struct, json, time, math, fcntl
from pathlib import Path
import gi, cairo
gi.require_version('Gtk', '3.0')
gi.require_version('GtkLayerShell', '0.1')
from gi.repository import Gtk, GtkLayerShell as Layer, GLib
lock = open(os.environ['XDG_RUNTIME_DIR']+'/mango-cursor-motion.lock','w')
fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
# Xcursor image chunks contain premultiplied ARGB pixels.
data = (Path.home()/'.icons/Furina/cursors/left_ptr').read_bytes()
_, header, _, count = struct.unpack_from('<4I',data)
entries = [struct.unpack_from('<3I',data,header+i*12) for i in range(count)]
_, size, pos = min((e for e in entries if e[0]==0xfffd0002), key=lambda e:abs(e[1]-40))
offset,_,_,_,w,h,hx,hy,_ = struct.unpack_from('<9I',data,pos)
pixels = bytearray(data[pos+offset:pos+offset+w*h*4])
sprite = cairo.ImageSurface.create_for_data(pixels,cairo.FORMAT_ARGB32,w,h)
win = Gtk.Window()
win.set_app_paintable(True)
win.set_visual(win.get_screen().get_rgba_visual())
Layer.init_for_window(win)
Layer.set_namespace(win,'cursor-motion')
Layer.set_layer(win,Layer.Layer.OVERLAY)
Layer.set_exclusive_zone(win,-1)
Layer.set_keyboard_mode(win,Layer.KeyboardMode.NONE)
for edge in (Layer.Edge.TOP, Layer.Edge.BOTTOM, Layer.Edge.LEFT, Layer.Edge.RIGHT):
    Layer.set_anchor(win,edge,True)
win.input_shape_combine_region(cairo.Region())
# Keep the empty region on the widget across GTK remaps. Exit if it ever receives a pointer.
win.connect('enter-notify-event',lambda *_: os._exit(1))
win.set_accept_focus(False)
win.set_focus_on_map(False)
win.connect_after('map',lambda widget: widget.get_window().set_pass_through(True))
trail=[]
last=None
# Count substantial reversals on either axis within a short interval.
history=[]
hold_until=0
zoom=0
def shake(x,y,now):
    history[:]=[pt for pt in history if now-pt[2]<.55]
    if history and math.hypot(x-history[-1][0],y-history[-1][1])>300:
        history.clear()
    history.append((x,y,now))
    for axis in (0,1):
        peak=history[0][axis]
        direction=turns=0
        for pt in history:
            delta=pt[axis]-peak
            if direction*delta>0:
                peak=pt[axis]
            elif abs(delta)>=42:
                turns+=bool(direction)
                direction=1 if delta>0 else -1
                peak=pt[axis]
                if turns>=3:
                    history[:]=[(x,y,now)]
                    return True
    return False

def draw(widget,cr):
    cr.set_operator(cairo.OPERATOR_CLEAR)
    cr.paint()
    cr.set_operator(cairo.OPERATOR_OVER)
    now=time.monotonic()
    for x,y,t in trail:
        alpha=.135*(1-zoom)*max(0,1-(now-t)/.065)**1.6
        if alpha:
            cr.set_source_surface(sprite,x-hx,y-hy)
            cr.paint_with_alpha(alpha)
    if zoom and last:
        cr.save()
        cr.translate(round(last[0]),round(last[1]))
        scale=1+1.6*zoom
        cr.scale(scale,scale)
        cr.set_source_surface(sprite,-hx,-hy)
        cr.get_source().set_filter(cairo.FILTER_NEAREST)
        cr.paint_with_alpha(min(1,zoom*4))
        cr.restore()
    return True
def tick():
    global last, zoom, hold_until
    try:
        with socket.socket(socket.AF_UNIX) as sock:
            sock.settimeout(.04)
            sock.connect(os.environ['MANGO_INSTANCE_SIGNATURE'])
            sock.sendall(b'get cursorpos\n')
            p=json.loads(sock.recv(1024))
    except (FileNotFoundError, ConnectionRefusedError):
        Gtk.main_quit()
        return False
    except (OSError, ValueError):
        return True
    now=time.monotonic()
    x,y=p['x'],p['y']
    previous=trail[:]
    trail[:]=[pt for pt in trail if now-pt[2]<.065]
    if last:
        a,b,t=last
        d=math.hypot(x-a,y-b)
        if 3<d<220 and now-t<.06:
            n=min(24,math.ceil(d/2))
            for i in range(n):
                u=i/n
                trail.append((a+(x-a)*u,b+(y-b)*u,t+(now-t)*u))
    if shake(x,y,now):
        hold_until=now+.65
    old_zoom=zoom
    dt=min(.05,now-last[2]) if last else 0
    zoom=min(1,zoom+dt/.12) if now<hold_until else max(0,zoom-dt/.32)
    if old_zoom or zoom:
        for px,py in (last[:2],(x,y)):
            win.queue_draw_area(int(px)-3*hx-2,int(py)-3*hy-2,3*w+5,3*h+5)
    last=x,y,now
    if previous or trail:
        xs,ys,_=zip(*(previous+trail))
        win.queue_draw_area(int(min(xs))-hx-2,int(min(ys))-hy-2,
                            int(max(xs)-min(xs))+w+5,int(max(ys)-min(ys))+h+5)
    return True
win.connect('draw',draw)
win.show_all()
GLib.timeout_add(12,tick)
Gtk.main()
