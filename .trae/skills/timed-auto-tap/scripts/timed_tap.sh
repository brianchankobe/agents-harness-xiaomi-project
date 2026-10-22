#!/system/bin/sh
# 在设备上运行（需 su 时用 su -c）。监听 logcat，某行日志出现后延迟 D 秒点击 (X,Y)。
# 用法: sh timed_tap.sh <TAG> <ERE> <X> <Y> <INJECT> "<D1 D2 ...>" [DEBOUNCE_S]
#   INJECT: input:<displayId>   → input -d <id> tap（应用窗口内可用）
#           event:<dev>         → sendevent 注入，坐标 ×100（锁屏 / input 无效的屏幕；需 su）
#   延迟依次轮换；DEBOUNCE_S 秒内只触发一次（默认 4）。
# 停止: pkill -9 -f "logcat -v brief -T 1 -s <TAG>"（logcat 结束 → 循环读到 EOF → 脚本退出）
TAG=$1; PAT=$2; X=$3; Y=$4; INJ=$5; DELAYS=$6; DEB=${7:-4}
tap() {
  case "$INJ" in
    input:*) input -d "${INJ#input:}" tap $X $Y ;;
    event:*) D=${INJ#event:}
      sendevent $D 3 47 0; sendevent $D 3 57 200; sendevent $D 1 330 1
      sendevent $D 3 53 $((X*100)); sendevent $D 3 54 $((Y*100)); sendevent $D 0 0 0
      sleep 0.03; sendevent $D 3 57 -1; sendevent $D 1 330 0; sendevent $D 0 0 0 ;;
  esac
}
set -- $DELAYS; N=$#; i=0; last=0
log -t TIMEDTAP "armed tag=$TAG x=$X y=$Y inject=$INJ delays=[$DELAYS]"
logcat -v brief -T 1 -s "$TAG:*" | while read -r line; do
  echo "$line" | grep -qE "$PAT" || continue
  now=$(cut -d. -f1 /proc/uptime); [ $((now - last)) -lt $DEB ] && continue; last=$now
  set -- $DELAYS; k=$((i % N + 1)); eval D=\${$k}; i=$((i+1))
  log -t TIMEDTAP "trigger#$i delay=$D"; sleep $D
  tap; log -t TIMEDTAP "tap#$i done"
done
log -t TIMEDTAP "stopped"
