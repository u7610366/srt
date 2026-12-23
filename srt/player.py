# SPDX-FileCopyrightText: 2026 Kazuki Nakatomi
# SPDX-License-Identifier: BSD-3-Clause


def main():
    rclpy.init()              #変更: ここで最初に初期化
    node = Talker()           #変更: TalkerのNodeオブジェクトを作成
    rclpy.spin(node)          #あとは__init__が呼ばれてすべてが動き出す
