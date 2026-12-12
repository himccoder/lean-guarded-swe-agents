# usage: runts <file.mts>  (cwd /app). Runs a TS probe via tsx using repo sources.
runts() {
	cd /app || exit 2
	timeout 250 node --conditions=ark-ts --import=tsx "$1"
	rc=$?
	if [ $rc -ne 0 ] && [ $rc -ne 1 ] && [ $rc -ne 2 ]; then
		echo "probe runtime error (exit $rc)"; exit 2
	fi
	exit $rc
}
