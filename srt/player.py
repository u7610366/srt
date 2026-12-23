#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Kazuki Nakatomi
# SPDX-License-Identifier: BSD-3-Clause
"""ROS 2 node for playing shiritori via topics using script.csv katakana readings."""

from collections import defaultdict
import csv
from pathlib import Path
import random
import sys
from typing import Dict, List, Optional, Set, Tuple

from ament_index_python.packages import PackageNotFoundError, get_package_share_directory
import rclpy
from rclpy.node import Node
from std_msgs.msg import String

SMALL_TO_LARGE_KATA = str.maketrans('ァィゥェォッャュョヮ', 'アイウエオツヤユヨワ')
HIRA_TO_KATA_OFFSET = 0x60
LONG_VOWEL_MARKS = frozenset('ー－―‐-〜～')
RESET_COMMAND = '__reset__'


def hira_to_kata(text: str) -> str:
    """Convert hiragana characters to katakana."""
    out: List[str] = []
    for ch in text.strip():
        if 'ぁ' <= ch <= 'ゔ':
            out.append(chr(ord(ch) + HIRA_TO_KATA_OFFSET))
        else:
            out.append(ch)
    return ''.join(out)


def normalize_kana_char(ch: str) -> Optional[str]:
    """Normalize a single kana char to large katakana; return None if non-kana."""
    if 'ぁ' <= ch <= 'ゔ':
        ch = chr(ord(ch) + HIRA_TO_KATA_OFFSET)
    if ch == 'ヵ':
        ch = 'カ'
    elif ch == 'ヶ':
        ch = 'ケ'
    if not ('ァ' <= ch <= 'ヴ'):
        return None
    ch = ch.translate(SMALL_TO_LARGE_KATA)
    if ch == 'ヲ':
        return 'オ'
    return ch


def first_kana(reading: str) -> Optional[str]:
    """Return the normalized first katakana character of reading."""
    for ch in reading.strip():
        if ch in LONG_VOWEL_MARKS:
            continue
        norm = normalize_kana_char(ch)
        if norm is not None:
            return norm
    return None


def last_kana(reading: str) -> Optional[str]:
    """Return the normalized last katakana character, handling long-vowel marks.

    Trailing long-vowel marks ('ー', '-', etc.), whitespace, and symbols are
    skipped. Small kana (e.g., 'ャ', 'ュ', 'ョ', 'ッ') are converted to large
    kana, and 'ヲ' is normalized to 'オ'.
    """
    for ch in reversed(reading.strip()):
        if ch in LONG_VOWEL_MARKS:
            continue
        norm = normalize_kana_char(ch)
        if norm is not None:
            return norm
    return None


def load_dictionary(
    csv_path: Path,
) -> Tuple[Dict[str, List[Tuple[str, str]]], Dict[str, str]]:
    """Load vocabulary strictly from headerless 'KATAKANA_READING,WORD' script.csv.

    The left column (index 0) is treated as the katakana pronunciation basis for
    shiritori. Leading '#' SPDX comment lines and blank lines are skipped.

    Returns:
        (words_by_head, word_to_reading)
    """
    words_by_head: Dict[str, List[Tuple[str, str]]] = defaultdict(list)
    word_to_reading: Dict[str, str] = {}
    seen_pairs: Set[Tuple[str, str]] = set()

    with csv_path.open('r', encoding='utf-8-sig', newline='') as fin:
        for raw_line in fin:
            line = raw_line.strip()
            if not line or line.startswith('#'):
                continue

            try:
                row = next(csv.reader([line]))
            except (csv.Error, StopIteration):
                continue

            if len(row) < 2:
                continue

            reading = hira_to_kata(row[0].strip())
            word = row[1].strip()
            if not reading or not word:
                continue

            head = first_kana(reading)
            tail = last_kana(reading)
            if head is None or tail is None or head == 'ン':
                continue

            word_to_reading.setdefault(word, reading)
            pair = (reading, word)
            if pair in seen_pairs:
                continue
            seen_pairs.add(pair)
            words_by_head[head].append(pair)

    return words_by_head, word_to_reading


def parse_message(raw_data: str) -> Tuple[str, str, Optional[str]]:
    """Parse '/shiritori/word' payload.

    Supported formats:
        - 'sender:reading:word' (inter-node protocol; reading is katakana)
        - 'sender:word'
        - 'word' (treated as sender='external')
    """
    text = raw_data.strip()
    if not text:
        return 'external', '', None

    parts = text.split(':')
    if len(parts) >= 3:
        sender = parts[0].strip() or 'external'
        reading = parts[1].strip() or None
        word = ':'.join(parts[2:]).strip()
        return sender, word, reading
    if len(parts) == 2:
        sender = parts[0].strip() or 'external'
        word = parts[1].strip()
        return sender, word, None
    return 'external', text, None


class ShiritoriPlayer(Node):
    """Single reusable ROS 2 node that plays shiritori from script.csv."""

    def __init__(self) -> None:
        super().__init__('player')

        self.declare_parameter('player_name', 'player_1')
        self.declare_parameter('dict_path', '')
        self.declare_parameter('auto_start', False)
        self.declare_parameter('reply_delay_sec', 0.5)
        self.declare_parameter('max_turns', 0)
        self.declare_parameter('seed', -1)

        self.player_name = str(self.get_parameter('player_name').value)
        dict_path_param = str(self.get_parameter('dict_path').value).strip()
        self.auto_start = bool(self.get_parameter('auto_start').value)
        self.reply_delay_sec = max(
            0.05,
            float(self.get_parameter('reply_delay_sec').value),
        )
        self.max_turns = max(0, int(self.get_parameter('max_turns').value))
        seed = int(self.get_parameter('seed').value)

        self.rng = random.Random(None if seed < 0 else seed)
        csv_path = self._resolve_dict_path(dict_path_param)
        if csv_path is None or not csv_path.is_file():
            raise FileNotFoundError(
                'script.csv が見つかりません。'
                'パッケージ同梱の script.csv または dict_path パラメータを確認してください。'
            )

        self.words_by_head, self.word_to_reading = load_dictionary(csv_path)
        total_words = sum(len(items) for items in self.words_by_head.values())
        if total_words == 0:
            raise ValueError(
                f'script.csv から有効な語彙を読み込めませんでした: {csv_path}'
            )

        self.used_readings: Set[str] = set()
        self.turn_count = 0
        self.game_over = False
        self.pending_timer = None
        self.start_timer = None

        self.word_pub = self.create_publisher(String, '/shiritori/word', 10)
        self.status_pub = self.create_publisher(String, '/shiritori/status', 10)
        self.word_sub = self.create_subscription(
            String,
            '/shiritori/word',
            self._on_word,
            10,
        )

        self.get_logger().info(
            f'Ready: player={self.player_name}, dict={csv_path.name}, '
            f'words={total_words}, auto_start={self.auto_start}'
        )

        if self.auto_start:
            self.start_timer = self.create_timer(1.0, self._on_start_timer)

    def _resolve_dict_path(self, dict_path_param: str) -> Optional[Path]:
        if dict_path_param:
            return Path(dict_path_param)
        try:
            share_dir = Path(get_package_share_directory('srt'))
            candidate = share_dir / 'script.csv'
            if candidate.is_file():
                return candidate
        except PackageNotFoundError:
            pass

        local_candidate = Path(__file__).resolve().parent.parent / 'script.csv'
        if local_candidate.is_file():
            return local_candidate
        return None

    def _publish_status(self, text: str) -> None:
        msg = String()
        msg.data = text
        self.status_pub.publish(msg)

    def _publish_word(self, reading: str, word: str) -> None:
        self.used_readings.add(reading)
        self.turn_count += 1
        msg = String()
        msg.data = f'{self.player_name}:{reading}:{word}'
        self.word_pub.publish(msg)
        self.get_logger().info(
            f'SAY {self.player_name}: {word} ({reading}) [turn={self.turn_count}]'
        )

        if self.max_turns > 0 and self.turn_count >= self.max_turns:
            self.game_over = True
            self._publish_status(f'draw:{self.player_name}:max_turns_reached')
            self.get_logger().info(
                f'MAX_TURNS {self.player_name}: {self.turn_count} ターンで終了します。'
            )

    def _reset_state(self) -> None:
        self._cancel_pending_timer()
        self.used_readings.clear()
        self.turn_count = 0
        self.game_over = False
        self._publish_status(f'reset:{self.player_name}')
        self.get_logger().info(f'RESET {self.player_name}')

    def _cancel_pending_timer(self) -> None:
        if self.pending_timer is not None:
            self.pending_timer.cancel()
            self.destroy_timer(self.pending_timer)
            self.pending_timer = None

    def _pick_word(self, target_head: Optional[str]) -> Optional[Tuple[str, str]]:
        if target_head is None:
            candidates = [
                pair
                for bucket in self.words_by_head.values()
                for pair in bucket
                if pair[0] not in self.used_readings
            ]
        else:
            candidates = [
                pair
                for pair in self.words_by_head.get(target_head, [])
                if pair[0] not in self.used_readings
            ]

        if not candidates:
            return None

        safe_candidates = [
            pair for pair in candidates if last_kana(pair[0]) != 'ン'
        ]
        pool = safe_candidates if safe_candidates else candidates
        return self.rng.choice(pool)

    def _resolve_reading(self, word: str, reading: Optional[str]) -> Optional[str]:
        if reading:
            return hira_to_kata(reading)
        if word in self.word_to_reading:
            return self.word_to_reading[word]
        return hira_to_kata(word)

    def _on_start_timer(self) -> None:
        if self.start_timer is not None:
            self.start_timer.cancel()
            self.destroy_timer(self.start_timer)
            self.start_timer = None

        if self.game_over or self.used_readings:
            return

        choice = self._pick_word(None)
        if choice is None:
            self.game_over = True
            self._publish_status(f'lose:{self.player_name}:no_words')
            return

        reading, word = choice
        self._publish_status(f'start:{self.player_name}')
        self._publish_word(reading, word)

    def _on_word(self, msg: String) -> None:
        sender, word, reading = parse_message(msg.data)

        if word == RESET_COMMAND:
            self._reset_state()
            return

        if sender == self.player_name:
            return

        if self.game_over:
            return

        if not word:
            self.get_logger().warning('INVALID: 空のメッセージを受信したため無視します。')
            self._publish_status(f'invalid:{self.player_name}:empty')
            return

        resolved_reading = self._resolve_reading(word, reading)
        if not resolved_reading:
            self.get_logger().warning(f'INVALID: 読みを解決できません: {word}')
            self._publish_status(f'invalid:{self.player_name}:unknown_reading')
            return

        tail = last_kana(resolved_reading)
        if tail is None:
            self.get_logger().warning(
                f'INVALID: かな文字を判定できない入力を受信しました: {word}'
            )
            self._publish_status(f'invalid:{self.player_name}:non_kana')
            return

        if resolved_reading in self.used_readings:
            self.game_over = True
            self._publish_status(
                f'win:{self.player_name}:opponent_repeated_word:{word}'
            )
            self.get_logger().info(
                f'WIN {self.player_name}: 重複単語 ({word} / {resolved_reading}) を検出しました。'
            )
            return

        self.used_readings.add(resolved_reading)

        if tail == 'ン':
            self.game_over = True
            self._publish_status(
                f'win:{self.player_name}:opponent_ended_with_n:{word}'
            )
            self.get_logger().info(
                f'WIN {self.player_name}: 相手が「ン」で終わりました ({word} / {resolved_reading})。'
            )
            return

        self.get_logger().info(
            f'HEAR {self.player_name} <- {sender}: {word} ({resolved_reading}) -> [{tail}]'
        )
        self._schedule_reply(tail)

    def _schedule_reply(self, target_head: str) -> None:
        self._cancel_pending_timer()

        def _reply_once() -> None:
            self._cancel_pending_timer()
            if self.game_over:
                return
            choice = self._pick_word(target_head)
            if choice is None:
                self.game_over = True
                self._publish_status(
                    f'lose:{self.player_name}:no_word_for_{target_head}'
                )
                self.get_logger().info(
                    f'LOSE {self.player_name}: 「{target_head}」から始まる'
                    '未使用の単語がありません。'
                )
                return

            reading, word = choice
            self._publish_word(reading, word)
            if last_kana(reading) == 'ン':
                self.game_over = True
                self._publish_status(
                    f'lose:{self.player_name}:ended_with_n:{word}'
                )
                self.get_logger().info(
                    f'LOSE {self.player_name}: 「ン」で終わりました ({word})。'
                )

        self.pending_timer = self.create_timer(self.reply_delay_sec, _reply_once)


def main(args=None) -> None:
    rclpy.init(args=args)
    try:
        node = ShiritoriPlayer()
    except (FileNotFoundError, ValueError, OSError, csv.Error) as exc:
        print(f'[ERROR] {exc}', file=sys.stderr)
        if rclpy.ok():
            rclpy.shutdown()
        return

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
