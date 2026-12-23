# SPDX-FileCopyrightText: 2026 Kazuki Nakatomi
# SPDX-License-Identifier: BSD-3-Clause

import launch
import launch_ros.actions


def generate_launch_description():
    talker = launch_ros.actions.Node(
        package='srt',      #パッケージの名前を指定
        executable='talker',  #実行するファイルの指定
        )
    listener = launch_ros.actions.Node(
        package='mypkg',
        executable='listener',
        output='screen'       #ログを端末に出すための設定
        )
    return launch.LaunchDescription([talker, listener])
