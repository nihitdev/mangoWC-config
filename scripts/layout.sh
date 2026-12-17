#!/bin/sh
set -eu

case "${1:-pick}" in
    label)
        monitor=$(mmsg get cursorpos | jq -r '.monitor // empty')
        [ -n "$monitor" ] || exit 0
        symbol=$(mmsg get monitor "$monitor" | jq -r '.layout_symbol // empty')

        case "$symbol" in
            S) label=SCR ;;
            T) label=TIL ;;
            G) label=GRD ;;
            M) label=MON ;;
            K) label=DCK ;;
            CT) label=CEN ;;
            RT) label=RGT ;;
            VS) label=VSC ;;
            VT) label=VTL ;;
            VG) label=VGR ;;
            VK) label=VDK ;;
            DW) label=DWL ;;
            F) label=FAI ;;
            VF) label=VFR ;;
            *) exit 0 ;;
        esac
        printf '%s\n' "$label"
        ;;
    pick)
        choice=$(printf '%s\n' 'Scroller' 'Tile' 'Grid' 'Monocle' 'Deck' 'Dwindle' |
            vicinae dmenu --placeholder "Choose a layout" --width 520 --height 340 \
                --no-section --no-quick-look --no-footer) || exit 0

        case "$choice" in
            Scroller) layout=scroller ;;
            Tile) layout=tile ;;
            Grid) layout=grid ;;
            Monocle) layout=monocle ;;
            Deck) layout=deck ;;
            Dwindle) layout=dwindle ;;
            *) exit 0 ;;
        esac
        exec mmsg dispatch "setlayout,$layout"
        ;;
    *) exit 2 ;;
esac
