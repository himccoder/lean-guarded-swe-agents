#!/bin/bash
# existing behaviour preserved: usage error exit 2, --version, --config-dump keys/defaults, invalid args
. /guard/probes/lib.sh
mn
[ "$LASTRC" = 2 ] || fail "running mnamer with no arguments must still exit 2 (usage); observed $LASTRC"
case "$LASTOUT" in *usage*|*Usage*|*USAGE*|*mnamer*) ;; *) fail "no-argument run should still print the usage text; observed: $LASTOUT";; esac
mn --junk-flag-zzz
[ "$LASTRC" = 2 ] || fail "unknown argument must still exit 2; observed $LASTRC: $LASTOUT"
case "$LASTOUT" in *"invalid arguments: --junk-flag-zzz"*) ;; *) fail "unknown argument message should be 'invalid arguments: --junk-flag-zzz'; observed: $LASTOUT";; esac
mn --config-dump --config-ignore
[ "$LASTRC" = 0 ] || fail "--config-dump exited $LASTRC"
python - "$LASTOUT" <<'PY' || fail "--config-dump no longer reports the pre-existing settings with their default values (batch=false, hits=5, movie_format, replace_after, ...); observed: $(echo "$LASTOUT" | head -c 300)"
import json,sys
d=json.loads(sys.argv[1])
exp={"batch":False,"hits":5,"lower":False,"recurse":False,"scene":False,"verbose":False,"no_guess":False,"no_overwrite":False,"no_style":False,
"movie_api":"tmdb","episode_api":"tvmaze","movie_format":"{name} ({year}).{extension}","episode_format":"{series} - S{season:02}E{episode:02} - {title}.{extension}",
"replace_after":{"&":"and","@":"at",";":","},"replace_before":{}}
for k,v in exp.items(): assert d.get(k)==v,(k,d.get(k))
PY
mkdir -p "$W/t"; echo x > "$W/t/made up movie.mp4"
mn --test --batch --no-guess --no-style "$W/t"
[ "$LASTRC" = 0 ] || fail "normal (non-daemon) run: mnamer --test --batch --no-guess <dir> exited $LASTRC (expected 0): $LASTOUT"
[ -f "$W/t/made up movie.mp4" ] || fail "normal run in --test mode must not move files"
exit 0
