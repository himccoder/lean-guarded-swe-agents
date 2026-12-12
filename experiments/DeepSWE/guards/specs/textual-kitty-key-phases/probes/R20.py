# R20 (preserve): legacy alt+space (ESC + space) keeps character=" ".
from klib import parse, fail, done

seq = "\x1b "
keys, err = parse(seq)
if err:
    fail(err)
elif len(keys) != 1 or keys[0].character != " ":
    fail(f"feed({seq!r}): expected one Key event with character=' ', got {[(k.key, k.character) for k in keys]}")
done("legacy alt+space character: ")
