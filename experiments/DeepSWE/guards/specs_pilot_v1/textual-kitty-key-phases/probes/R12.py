# R12: Kitty key-code 0 with associated text uses the text as both key and character.
from guardlib import fail, one_key

for seq in ["\x1b[0;;229u", "\x1b[0;1;229u"]:
    ev = one_key(seq)
    if ev.key != "å" or ev.character != "å":
        fail(f"XTermParser().feed({seq!r}) (key-code 0, associated text U+00E5): expected key and character "
             f"'å', got key={ev.key!r} character={ev.character!r}")
