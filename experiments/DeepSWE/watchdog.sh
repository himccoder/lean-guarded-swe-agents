#!/bin/bash
# Watchdog for a running DeepSWE agent job.
#  - Every 5 min: log the DeepSeek balance and the power source (AC/battery).
#  - If the balance falls below MIN_USD, send SIGINT to the job's `pier run` process so
#    in-flight trials end as cancelled instead of failing on insufficient_balance.
#    Resume after a top-up by rerunning the same run_agent.sh command, or
#    `.venv-pier/bin/pier jobs resume -p tmp/runs/deepswe/<job>`. Both drop cancelled trials.
#  - Exits when the job's pier process is gone.
#
# Usage: experiments/DeepSWE/watchdog.sh <job_name> [min_usd]   (log: tmp/runs/deepswe/<job>.watchdog.log)
set -u
cd "$(dirname "$0")/../.."
JOB=$1; MIN_USD=${2:-1}
LOG=tmp/runs/deepswe/$JOB.watchdog.log
KEY=$(sed -nE 's/^[[:space:]]*(export[[:space:]]+)?DEEPSEEK_API_KEY[[:space:]]*=[[:space:]]*"?([^"[:space:]]+)"?.*/\2/p' .env | head -1)

sleep 60   # let pier start
while true; do
  PID=$(pgrep -f "pier run .*--job-name $JOB( |$)" | head -1)
  if [ -z "$PID" ]; then echo "[$(date)] pier process for $JOB gone; watchdog exiting" >> "$LOG"; exit 0; fi
  BAL=$(curl -s --max-time 20 https://api.deepseek.com/user/balance -H "Authorization: Bearer $KEY" \
        | python3 -I -c 'import sys,json;d=json.load(sys.stdin);print(next((b["total_balance"] for b in d["balance_infos"] if b["currency"]=="USD"),"?"))' 2>/dev/null || echo "?")
  PWR=$(pmset -g batt | head -1 | sed -E "s/.*'(.*)'.*/\1/")
  PCT=$(pmset -g batt | grep -oE '[0-9]+%' | head -1)
  echo "[$(date)] balance=\$$BAL power=$PWR $PCT" >> "$LOG"
  if [ "$BAL" != "?" ] && python3 -I -c "import sys; sys.exit(0 if float('$BAL') < float('$MIN_USD') else 1)"; then
    echo "[$(date)] balance \$$BAL < \$$MIN_USD -> SIGINT pier ($PID)" >> "$LOG"
    kill -INT "$PID"; exit 3
  fi
  sleep 300
done
