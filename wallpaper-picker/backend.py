#!/usr/bin/env python3
import colorsys, fcntl, hashlib, json, os, re, signal, subprocess, sys, tempfile, time
from pathlib import Path
from PIL import Image
H = Path.home()
CONFIG = Path(os.environ.get('XDG_CONFIG_HOME', str(H/'.config')))
MANGO = CONFIG/'mango'
DATA = Path(os.environ.get('XDG_DATA_HOME', str(H/'.local/share')))
CACHE = Path(os.environ.get('XDG_CACHE_HOME', str(H/'.cache')))/'mango-wallpapers'
CURRENT = MANGO/'current-wallpaper'
DEFAULT = MANGO/'starwars.png'
THUMBNAILS = CACHE.with_name('wallpaper-carousel')
CACHE.mkdir(parents=True, exist_ok=True)
HISTORY = CACHE/'history.json'
STATIC = {'.png', '.jpg', '.jpeg', '.webp', '.bmp', '.avif', '.gif'}
VIDEO = {'.mp4', '.mkv', '.webm', '.mov'}
def history():
    try: return json.loads(HISTORY.read_text())
    except (OSError, ValueError): return []
def run(*args):
    return subprocess.run(args, check=True, capture_output=True, text=True).stdout

def index():
    items = []
    THUMBNAILS.mkdir(parents=True, exist_ok=True)
    roots = [H/'Pictures/Wallpapers']
    for root in roots:
        for p in sorted(root.rglob('*')):
            if not p.is_file() or p.suffix.lower() not in STATIC | VIDEO: continue
            vid = p.suffix.lower() in VIDEO
            key = hashlib.sha256(f'{p}:{p.stat().st_mtime_ns}'.encode()).hexdigest()
            thumb = THUMBNAILS/(key+'.jpg')
            try:
                if not thumb.exists():
                    if vid:
                        run('ffmpeg', '-v', 'error', '-y', '-i', str(p), '-frames:v', '1', '-vf', 'scale=800:-2', str(thumb))
                    else:
                        with Image.open(p) as im:
                            im.thumbnail((900, 600))
                            im.convert('RGB').save(thumb, quality=85)
                with Image.open(thumb) as im:
                    rgb = im.convert('RGB').resize((1,1)).getpixel((0,0))
                hue, sat, val = colorsys.rgb_to_hsv(*(v/255 for v in rgb))
                bucket = 'Mono' if sat < .15 else ['Red','Orange','Yellow','Green','Green','Blue','Blue','Purple','Purple','Pink','Pink','Red'][int(hue*12)%12]
                items.append(dict(name=p.name, path=str(p), url=p.as_uri(), thumb=thumb.as_uri(), video=vid, bucket=bucket))
            except (OSError, subprocess.CalledProcessError): continue
    current = CURRENT if CURRENT.is_file() else DEFAULT
    if DEFAULT.is_file() and not any(item['path'] == str(DEFAULT) for item in items):
        items.insert(0, dict(name='Star Wars', path=str(DEFAULT), url=DEFAULT.as_uri(),
                             thumb=DEFAULT.as_uri(), video=False, bucket='Blue'))
    monitors = json.loads(run('mmsg', 'get', 'all-monitors'))['monitors']
    pointer = json.loads(run('mmsg', 'get', 'cursorpos')).get('monitor')
    monitors = [dict(name=m['name'], focused=m['name'] == pointer) for m in monitors if m['active']]
    print(json.dumps(dict(items=items, history=history(), current=str(current.resolve()),
                          monitors=monitors)))

def launch(*args):
    return subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, start_new_session=True)


def session_processes(name):
    signature = os.environ.get('MANGO_INSTANCE_SIGNATURE')
    if not signature:
        return []
    expected = f'MANGO_INSTANCE_SIGNATURE={signature}'.encode()
    found = []
    for proc in Path('/proc').iterdir():
        if not proc.name.isdecimal():
            continue
        try:
            if ((proc/'comm').read_text().strip() == name
                    and expected in (proc/'environ').read_bytes().split(b'\0')):
                found.append(int(proc.name))
        except OSError:
            continue
    return found


def stop(pids):
    for pid in pids:
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass


def set_wallpaper(path, output):
    old_video = session_processes('mpvpaper')
    old_static = session_processes('swaybg')
    if path.suffix.lower() in VIDEO:
        if output != 'all':
            raise ValueError('Video wallpapers apply to all monitors')
        video = launch('mpvpaper', '-p', '-o', 'no-audio loop-file=inf hwdec=auto-safe',
                       'ALL', str(path))
        time.sleep(.4)
        if video.poll() is not None:
            raise RuntimeError('mpvpaper could not start')
        subprocess.run(['awww', 'kill'], capture_output=True)
    else:
        if subprocess.run(['awww', 'query'], capture_output=True).returncode:
            launch('awww-daemon')
            for _ in range(30):
                if subprocess.run(['awww', 'query'], capture_output=True).returncode == 0:
                    break
                time.sleep(.1)
            else:
                raise RuntimeError('awww daemon could not start')
        command = ['awww', 'img', str(path), '--resize', 'crop',
                   '--transition-type', 'fade', '--transition-duration', '1']
        if output != 'all':
            command += ['--outputs', output]
        run(*command)
    stop(old_static + old_video)


def atomically_write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, delete=False) as file:
        file.write(text)
        temp = Path(file.name)
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def palette(path):
    with tempfile.TemporaryDirectory(dir=CACHE) as temp:
        frame = path
        if path.suffix.lower() in VIDEO:
            frame = Path(temp)/'frame.png'
            run('ffmpeg', '-v', 'error', '-i', str(path), '-frames:v', '1',
                '-vf', 'scale=640:-2', str(frame))
        result = json.loads(run('matugen', '--config', str(MANGO/'wallpaper-picker/matugen.toml'),
                                '--dry-run', '--json', 'hex', '--prefer', 'less-saturation',
                                'image', str(frame)))
    return {name: entry['dark']['color'] for name, entry in result['colors'].items()}


def apply_theme(colors):
    bar_file = CONFIG/'mangobar/style.css'
    bar = bar_file.read_text()
    for name, role in {'base': 'surface', 'text': 'on_surface',
                       'blue': 'primary', 'muted': 'on_surface_variant', 'red': 'error'}.items():
        bar = re.sub(rf'(^@define-color {name} )#[0-9a-fA-F]{{6}};', rf'\g<1>{colors[role]};',
                     bar, flags=re.MULTILINE)

    terminal_file = MANGO/'alacritty.toml'
    terminal = terminal_file.read_text()
    for section, values in {
        'primary': {'background': 'surface', 'foreground': 'on_surface'},
        'cursor': {'text': 'on_primary', 'cursor': 'primary'},
        'selection': {'text': 'on_secondary_container', 'background': 'secondary_container'},
    }.items():
        block = rf'(?ms)(^\[colors\.{section}\]\n)(.*?)(?=^\[|\Z)'
        def recolor(match):
            body = match[2]
            for key, role in values.items():
                body = re.sub(rf'^{key}\s*=.*$', f'{key} = "{colors[role]}"', body,
                              flags=re.MULTILINE)
            return match[1] + body
        terminal = re.sub(block, recolor, terminal)

    theme = f'''[meta]
name = "Mango Wallpaper"
description = "Matugen palette with the Mango frosted-glass theme"
variant = "dark"
inherits = "mango-midnight"

[colors.core]
accent = "{colors['primary']}"
accent_foreground = "{colors['on_primary']}"
background = "{colors['surface_container']}"
foreground = "{colors['on_surface']}"
secondary_background = "{colors['surface_container_high']}"
border = "{colors['outline_variant']}"

[colors.main_window]
border = "{colors['outline']}"
footer = {{ background = "{colors['surface_container']}" }}

[colors.text]
muted = "{colors['on_surface_variant']}"
placeholder = "{colors['on_surface_variant']}"
selection = {{ background = "{colors['primary']}", foreground = "{colors['on_primary']}" }}

[colors.input]
border_focus = "{colors['primary']}"

[colors.list.item.selection]
background = "{colors['secondary_container']}"
foreground = "{colors['on_secondary_container']}"
secondary_background = "{colors['secondary_container']}"
secondary_foreground = "{colors['primary']}"
'''
    atomically_write(terminal_file, terminal)
    atomically_write(DATA/'vicinae/themes/mango-wallpaper.toml', theme)
    old_bar = session_processes('mangobar')
    if bar != bar_file.read_text():
        atomically_write(bar_file, bar)
        if old_bar:
            new_bar = launch('mangobar')
            time.sleep(.25)
            if new_bar.poll() is not None:
                raise RuntimeError('MangoBar could not reload its theme')
            stop(old_bar)
    if subprocess.run(['vicinae', 'ping'], capture_output=True).returncode == 0:
        run('vicinae', 'theme', 'set', 'mango-wallpaper')


def apply(filepath, output):
    path = Path(filepath).resolve(strict=True)
    if not path.is_file() or path.suffix.lower() not in STATIC | VIDEO:
        raise ValueError('Unsupported wallpaper')
    colors = palette(path)
    set_wallpaper(path, output)
    link = CURRENT.with_suffix('.new')
    link.unlink(missing_ok=True)
    link.symlink_to(path)
    link.replace(CURRENT)
    recent = ([str(path)] + [item for item in history() if item != str(path)])[:100]
    atomically_write(HISTORY, json.dumps(recent))
    apply_theme(colors)
    print(json.dumps({'ok': True, 'history': recent}))


if __name__ == '__main__':
    try:
        action = sys.argv[1]
        if action == 'index':
            index()
        else:
            with (CACHE/'apply.lock').open('a') as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                if action == 'apply':
                    apply(sys.argv[2], sys.argv[3])
                elif action == 'restore':
                    set_wallpaper(CURRENT.resolve() if CURRENT.is_file() else DEFAULT, 'all')
                else:
                    raise ValueError(f'Unknown command: {action}')
    except Exception as error:
        print(json.dumps({'error': str(error)}))
        sys.exit(1)
