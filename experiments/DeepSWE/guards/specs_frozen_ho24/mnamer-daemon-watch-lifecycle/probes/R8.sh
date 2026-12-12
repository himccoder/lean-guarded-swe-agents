#!/bin/bash
# --validate-daemon-config: error cases exit 2 (never 1), message mentions config/structure
. /guard/probes/lib.sh
mn --validate-daemon-config
[ "$LASTRC" = 2 ] || fail "ran --validate-daemon-config without --daemon-config; expected exit 2, observed $LASTRC: $LASTOUT"
mn --validate-daemon-config --daemon-config "$W/nope.json"
[ "$LASTRC" = 2 ] || fail "ran --validate-daemon-config with a config path that does not exist; expected exit 2, observed $LASTRC: $LASTOUT"
# sanity: the validator must exist and accept a valid config (otherwise every error case below would pass trivially)
printf '%s' '{"watch":[{"path":"/x","movie_directory":"/y"}]}' > "$W/ok.json"
mn --validate-daemon-config --daemon-config "$W/ok.json"
[ "$LASTRC" = 0 ] || fail "--validate-daemon-config on a valid config {\"watch\":[{\"path\":\"/x\",\"movie_directory\":\"/y\"}]}: expected exit 0, observed $LASTRC" "output: $LASTOUT"
i=0
bad() {  # bad 'json text' 'description'
  i=$((i+1)); printf '%s' "$1" > "$W/bad$i.json"
  mn --validate-daemon-config --daemon-config "$W/bad$i.json"
  [ "$LASTRC" = 2 ] || fail "--validate-daemon-config on invalid config ($2): $1" "expected exit 2, observed $LASTRC" "output: $LASTOUT"
  echo "$LASTOUT" | grep -qiE 'config|structure' || fail "--validate-daemon-config on invalid config ($2) exited 2 but the message should mention config/structure; observed: $LASTOUT"
}
bad '{"watch": "not-a-list"}' "watch is not an array"
bad '{"watch":[{"path":"/x"}]}' "entry missing movie_directory"
bad '{"watch":[{"movie_directory":"/y"}]}' "entry missing path"
bad '{"watch":[{"path":5,"movie_directory":"/y"}]}' "path not a string"
bad '{"watch":[{"path":"/x","movie_directory":7}]}' "movie_directory not a string"
bad '{"watch":[{"path":"/x","movie_directory":"/y"},{"path":"/z"}]}' "second entry invalid"
bad '{"watch":[{"path":"/x","movie_directory":"/y","exclude":"*.tmp"}]}' "exclude is a string, not an array"
bad '{"watch":[{"path":"/x","movie_directory":"/y","exclude":["*.tmp",3]}]}' "exclude contains a non-string"
bad 'this is not json' "not JSON"
exit 0
