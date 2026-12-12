# R15: text-reporting Kitty keys carry the same metadata as the same key without associated text.
from guardlib import attr, fail, one_key

pairs = [
    ("\x1b[97u", "\x1b[97;1;97u"),
    ("\x1b[97u", "\x1b[97;;97u"),
    ("\x1b[97:65;2u", "\x1b[97:65;2;65u"),
]
for plain_seq, text_seq in pairs:
    plain, text = one_key(plain_seq), one_key(text_seq)
    for name in ("key", "character", "modifiers", "base_key", "shifted_key", "phase"):
        a = attr(plain, name, f"Key parsed from {plain_seq!r}")
        b = attr(text, name, f"Key parsed from {text_seq!r}")
        if a != b:
            fail(f"{text_seq!r} (with associated text) gives {name}={b!r} but {plain_seq!r} (same key, no text) "
                 f"gives {name}={a!r}; text-reporting keys must keep the same metadata")
ev = one_key("\x1b[97;1;97u")
if ev.key != "a" or ev.character != "a" or attr(ev, "modifiers", "") != () or attr(ev, "base_key", "") != "a":
    fail(f"XTermParser().feed('\\x1b[97;1;97u'): expected key='a' character='a' modifiers=() base_key='a', got "
         f"key={ev.key!r} character={ev.character!r} modifiers={ev.modifiers!r} base_key={ev.base_key!r}")
