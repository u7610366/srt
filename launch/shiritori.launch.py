# SPDX-FileCopyrightText: 2026 Kazuki Nakatomi
# SPDX-License-Identifier: BSD-3-Clause

import launch
import launch_ros.actions

def generate_launch_description():
    player_a = launch_ros.actions.Node(
        package='srt',
        executable='player',
        name='player_a',
        output='screen',
        parameters=[
            {
                'player_name': 'player_a',
                'auto_start': True,
                'reply_delay_sec': 0.3,
                'max_turns': 10,
            }
        ],
    )

    player_b = launch_ros.actions.Node(
        package='srt',
        executable='player',
        name='player_b',
        output='screen',
        parameters=[
            {
                'player_name': 'player_b',
                'auto_start': False,
                'reply_delay_sec': 0.3,
                'max_turns': 10,
            }
        ],
    )
    return launch.LaunchDescription([player_a, player_b])
