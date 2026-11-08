#!/bin/bash
# Dispara a tarefa C1 no ossagent (Qwen3.8 via wrapper, que já usa o modellease). Uso: run-C1.sh LOG TASK_FILE
LOG="$1"; TASK_FILE="$2"
TASK="$(cat "$TASK_FILE")"
cd /home/mavigo/Projetos/harness-save || exit 1
ossagent-qwen run "$TASK" --cwd /home/mavigo/Projetos/harness-save --json > "$LOG" 2>&1
RC=$?
~/Projetos/AutoResearchClaw/scripts/tg_notify.sh "ossagent C1 (servidor da Etapa C) terminou, rc=$RC. Log: $LOG" /home/mavigo/Projetos
exit $RC
