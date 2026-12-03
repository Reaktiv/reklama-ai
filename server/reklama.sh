#!/usr/bin/env bash
# reklama-ai boshqaruvi:  ./reklama.sh start|stop|restart|status|logs
S="reklama-live reklama-zaxira reklama-status"
IP=$(hostname -I | awk '{print $1}')
case "${1:-status}" in
  start|stop|restart) systemctl --user "$1" $S ;;
  logs) journalctl --user -u reklama-live -n 50 --no-pager ;;
  status) ;;
  *) echo "Ishlatish: $0 start|stop|restart|status|logs"; exit 1 ;;
esac
for u in $S; do printf "%-16s %s\n" "$u" "$(systemctl --user is-active $u)"; done
for p in 8001:jonli 8002:zaxira 8090:holat; do
  code=$(curl -s -o /dev/null -m 3 -w "%{http_code}" "http://127.0.0.1:${p%%:*}/")
  printf "%-8s http://%s:%s  -> %s\n" "${p##*:}" "$IP" "${p%%:*}" "$code"
done
nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv,noheader
