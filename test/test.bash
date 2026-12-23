#!/bin/bash
# SPDX-FileCopyrightText: 2026 Kazuki Nakatomi
# SPDX-License-Identifier: BSD-3-Clause

set -e
dir=~
[ "$1" != "" ] && dir="$1"

cd "$dir/ros2_ws"
source /opt/ros/jazzy/setup.bash
colcon build
source install/setup.bash

PLAYER_PID=""
cleanup() {
    if [ -n "$PLAYER_PID" ] && kill -0 "$PLAYER_PID" 2>/dev/null; then
        kill "$PLAYER_PID" 2>/dev/null || true
        wait "$PLAYER_PID" 2>/dev/null || true
    fi
}
trap cleanup EXIT

wait_for_log() {
    local file="$1"
    local pattern="$2"
    local max_wait="${3:-15}"
    local elapsed=0
    while [ "$elapsed" -lt "$max_wait" ]; do
        if grep -qE "$pattern" "$file" 2>/dev/null; then
            return 0
        fi
        sleep 1
        elapsed=$((elapsed + 1))
    done
    echo "TIMEOUT waiting for pattern '$pattern' in $file" >&2
    cat "$file" >&2 || true
    return 1
}

rm -f /tmp/srt_launch.log
rc=0
timeout 100 ros2 launch srt shiritori.launch.py > /tmp/srt_launch.log 2>&1 || rc=$?
if [ "$rc" -ne 0 ] && [ "$rc" -ne 124 ]; then
    echo "ros2 launch failed with exit code $rc" >&2
    cat /tmp/srt_launch.log >&2 || true
    exit "$rc"
fi
cat /tmp/srt_launch.log
grep -q 'SAY player_aho:' /tmp/srt_launch.log
grep -q 'SAY player_b:' /tmp/srt_launch.log

rm -f /tmp/srt_single.log
ros2 run srt player > /tmp/srt_single.log 2>&1 &
PLAYER_PID=$!

wait_for_log /tmp/srt_single.log 'Ready: player=player_1' 20

ros2 topic pub --once /shiritori/word std_msgs/msg/String "{data: 'ルビー'}"
wait_for_log /tmp/srt_single.log 'HEAR player_1 <- external: ルビー.*-> \[ビ\]' 10
wait_for_log /tmp/srt_single.log 'SAY player_1:' 10

ros2 topic pub --once /shiritori/word std_msgs/msg/String "{data: 'オモチャ'}"
wait_for_log /tmp/srt_single.log 'HEAR player_1 <- external: オモチャ.*-> \[ヤ\]' 10

ros2 topic pub --once /shiritori/word std_msgs/msg/String "{data: 'りんご'}"
wait_for_log /tmp/srt_single.log 'HEAR player_1 <- external: りんご.*-> \[ゴ\]' 10

ros2 topic pub --once /shiritori/word std_msgs/msg/String "{data: 'ヲ'}"
wait_for_log /tmp/srt_single.log 'HEAR player_1 <- external: ヲ.*-> \[オ\]' 10

ros2 topic pub --once /shiritori/word std_msgs/msg/String "{data: '12345!!!'}"
wait_for_log /tmp/srt_single.log 'INVALID:.*12345!!!' 10

ros2 topic pub --once /shiritori/word std_msgs/msg/String "{data: 'ーー'}"
wait_for_log /tmp/srt_single.log 'INVALID:.*ーー' 10

ros2 topic pub --once /shiritori/word std_msgs/msg/String "{data: ''}"
wait_for_log /tmp/srt_single.log 'INVALID: 空のメッセージ' 10

ros2 topic pub --once /shiritori/word std_msgs/msg/String "{data: 'スイカ'}"
wait_for_log /tmp/srt_single.log 'HEAR player_1 <- external: スイカ.*-> \[カ\]' 10

ros2 topic pub --once /shiritori/word std_msgs/msg/String "{data: '__reset__'}"
wait_for_log /tmp/srt_single.log 'RESET player_1' 10

ros2 topic pub --once /shiritori/word std_msgs/msg/String "{data: 'ゴリラ'}"
wait_for_log /tmp/srt_single.log 'HEAR player_1 <- external: ゴリラ' 10
ros2 topic pub --once /shiritori/word std_msgs/msg/String "{data: 'ゴリラ'}"
wait_for_log /tmp/srt_single.log 'WIN player_1: 重複単語' 10

ros2 topic pub --once /shiritori/word std_msgs/msg/String "{data: '__reset__'}"
elapsed=0
while [ "$elapsed" -lt 10 ]; do
    if [ "$(grep -c 'RESET player_1' /tmp/srt_single.log 2>/dev/null || true)" -ge 2 ]; then
        break
    fi
    sleep 1
    elapsed=$((elapsed + 1))
done
ros2 topic pub --once /shiritori/word std_msgs/msg/String "{data: 'ラーメン'}"
wait_for_log /tmp/srt_single.log 'WIN player_1: 相手が「ン」で終わりました' 10

cat /tmp/srt_single.log
echo "ALL TESTS PASSED"
