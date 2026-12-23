# SPDX-FileCopyrightText: 2026 Kazuki Nakatomi
# SPDX-License-Identifier: BSD-3-Clause

import rclpy
from rclpy.node import Node
from std_msgs.msg import Int16


class Listener(Node):                #変更: Nodeクラスを継承したクラスを作成
    def __init__(self):            #オブジェクトができたときに呼ばれる
        super().__init__("listener") #Nodeのオブジェクトとしての初期化
        self.sub = self.create_subscription(Int16, "countup", self.cb, 10)  #型、トピック名、コールバック、キュー長

    def cb(self, msg):             #変更: コールバックをメソッドに（classの中に書く）
        self.get_logger().info("Listen: %d" % msg.data)

def main():
    rclpy.init()              #変更: ここで初期化
    node = Listener()           #変更: Listenerのオブジェクトを作成
    rclpy.spin(node)          #あとは__init__が呼ばれてすべてが動き出す
