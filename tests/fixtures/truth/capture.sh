# Sourced only by allowlisted host fixtures. Replay output and keep the original exit code.
proof="$RUNNER_TEMP/fleet-proof/$1"
exec 3>&1 > "$proof.log" 2>&1
trap 'code=$?; echo "$code" > "$proof.exit"; cat "$proof.log" >&3; exit "$code"' EXIT
