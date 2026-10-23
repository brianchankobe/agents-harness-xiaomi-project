#!/system/bin/sh
# limit_cores.sh
# 降低所有核的最高频点30%

for cpu in /sys/devices/system/cpu/cpu[0-7]; do
    max_freq=$(cat $cpu/cpufreq/cpuinfo_max_freq)
    target_freq=$((max_freq * 70 / 100))
    echo $target_freq > $cpu/cpufreq/scaling_max_freq
    echo "$cpu | orignal max freq: $max_freq kHz | new max freq: $(cat $cpu/cpufreq/scaling_max_freq) kHz"
done
