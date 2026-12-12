# R19: legacy ESC-prefixed fallback for Enter, Space, Backspace and Ctrl+letter yields the alt-prefixed
#      public key names used for these keys ("alt+enter", "alt+space", "alt+backspace", "alt+ctrl+<letter>").
import string
from klib import parse, fail, done

CASES = [("\x1b\r", "alt+enter"), ("\x1b ", "alt+space"), ("\x1b\x08", "alt+backspace")]
for letter in string.ascii_lowercase:
    if letter in "him":  # ^H, ^I, ^M are Backspace, Tab, Enter
        continue
    CASES.append(("\x1b" + chr(ord(letter) - 96), f"alt+ctrl+{letter}"))
for seq, key in CASES:
    keys, err = parse(seq)
    if err:
        fail(err)
    elif [k.key for k in keys] != [key]:
        fail(f"feed({seq!r}) (ESC-prefixed legacy fallback): expected keys [{key!r}], got {[k.key for k in keys]}")
done("legacy ESC-prefixed key names: ")
