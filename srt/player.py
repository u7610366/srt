# SPDX-FileCopyrightText: 2026 Kazuki Nakatomi
# SPDX-License-Identifier: BSD-3-Clause

import rclpy
from rclpy.node import Node
from std_msgs.msg import Int16
#変更: ここにあったrclpy.init()、node = ...、pub = ...、n = 0の4行は消す

class Talker(Node):                #変更: Nodeクラスを継承した自作クラスを作成。Nodeが使えるので継承という。
    def __init__(self):            #オブジェクトができたときに呼ばれる
        super().__init__("talker") #継承したNodeのオブジェクトとしての初期化
        self.pub = self.create_publisher(Int16, "countup", 10) #selfは自分を参照するという意味
        self.create_timer(0.5, self.cb)
        self.n = 0

    def cb(self):             #変更: コールバックをメソッドに（classの中に書く）
        msg = Int16()
        msg.data = self.n     #変更: 属性には必ずselfをつける
        self.pub.publish(msg) #変更
        self.n += 1           #変更: global nは不要


def main():
    rclpy.init()              #変更: ここで最初に初期化
    node = Talker()           #変更: TalkerのNodeオブジェクトを作成
    rclpy.spin(node)          #あとは__init__が呼ばれてすべてが動き出す
