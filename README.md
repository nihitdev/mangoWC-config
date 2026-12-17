# MangoWM dotfiles

My current MangoWM setup uses MangoBar, Vicinae, Alacritty and a wallpaper picker. The active configuration is [config.conf](config.conf). The optional cursor helper adds a fading trail and enlarges the pointer when you shake it.

## Setup

Back up existing settings before copying. From the repository root, run these commands to merge the files into your home directory. Matching files will be overwritten.

```sh
mkdir -p ~/.config/mango ~/.config/mangobar ~/.local/bin
rsync -a --exclude='/.git' --exclude='/extras' --exclude='/README.md' --exclude='/LICENSE' --exclude='/.gitignore' ./ ~/.config/mango/
cp -a extras/mangobar/. ~/.config/mangobar/
install -m755 extras/bin/mango-terminal ~/.local/bin/mango-terminal
```

Include ~/.local/bin in your PATH. Install MangoBar separately at ~/.local/bin/mangobar. The cursor helper uses Python 3, PyGObject, Pycairo, GTK 3, gtk-layer-shell and the Furina cursor at ~/.icons/Furina/cursors/left_ptr. The wallpaper tools use Pillow, Quickshell, Matugen and awww. Review config.conf for other application bindings and hardware settings before starting a new MangoWM session.

| Shortcut | Action |
| --- | --- |
| Super + Enter | Open Alacritty |
| Super + Space | Launch apps |
| Super + Alt + Space | Pick a wallpaper |
| Super + Shift + R | Reload MangoWM settings |
| Super + Shift + F12 | Stop cursor effects for this session |

The MIT license covers my original work. Third-party artwork and other third-party materials retain their respective rights.
