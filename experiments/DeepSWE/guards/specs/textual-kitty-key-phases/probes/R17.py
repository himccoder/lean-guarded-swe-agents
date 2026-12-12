# R17 (preserve): existing Kitty CSI-u / functional sequences keep their public key names
#                 (incl. caps_lock / num_lock bits being ignored in names).
from klib import parse, fail, done

CASES = [
    ("\x1b[97u", "a"), ("\x1b[97;5u", "ctrl+a"), ("\x1b[97;3u", "alt+a"), ("\x1b[65;4u", "alt+shift+a"),
    ("\x1b[97;4u", "alt+shift+a"), ("\x1b[120;7u", "alt+ctrl+x"), ("\x1b[97;6u", "ctrl+shift+a"),
    ("\x1b[13u", "enter"), ("\x1b[13;3u", "alt+enter"), ("\x1b[13;5u", "ctrl+enter"), ("\x1b[32;3u", "alt+space"),
    ("\x1b[32u", "space"), ("\x1b[127u", "backspace"), ("\x1b[127;3u", "alt+backspace"), ("\x1b[27u", "escape"),
    ("\x1b[9u", "tab"), ("\x1b[9;2u", "shift+tab"), ("\x1b[1;5A", "ctrl+up"), ("\x1b[1;2A", "shift+up"),
    ("\x1b[A", "up"), ("\x1b[1;3D", "alt+left"), ("\x1b[15;5~", "ctrl+f5"), ("\x1b[15~", "f5"), ("\x1b[3~", "delete"),
    ("\x1b[3;5~", "ctrl+delete"), ("\x1b[1;5P", "ctrl+f1"), ("\x1b[57376u", "f13"), ("\x1b[61;5u", "ctrl+equals_sign"),
    ("\x1b[43;5u", "ctrl+plus"), ("\x1b[45;5u", "ctrl+minus"), ("\x1b[47;3u", "alt+slash"),
    ("\x1b[97;65u", "a"), ("\x1b[97;69u", "ctrl+a"), ("\x1b[13;129u", "enter"), ("\x1b[1;133A", "ctrl+up"),
]
for seq, key in CASES:
    keys, err = parse(seq)
    if err:
        fail(err)
    elif [k.key for k in keys] != [key]:
        fail(f"feed({seq!r}): expected keys [{key!r}] (unchanged existing behaviour), got {[k.key for k in keys]}")
ev, _ = parse("\x1b[97u")
if ev and ev[0].character != "a":
    fail(f"feed('\\x1b[97u'): expected character='a' (unchanged), got {ev[0].character!r}")
done("existing Kitty key names changed: ")
