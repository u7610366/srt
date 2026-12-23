#しりとりノード
![test](https://github.com/u7610366/mypkg/actions/workflows/test.yml/badge.svg)

## インストール方法

事前にROS 2 Jazzy Jaliscoをインストールしておきます。

もしros2_ws内部にsrcファイルが無い場合、以下の手順で策してください。
```bash
$ mkdir -p ~/ros2_ws/src
```

以下の手順で、ノードをsrc内部にクローンし、colconbuildを実行してください。

```bash
$ cd ~/ros2_ws/src
$ git clone https://github.com/u7610366/mypkg
$ cd ~/ros2_ws
$ colcon build
$ source install/setup.bash
```

## 使用方法

## 必要なソフトウェア
- Python
  - テスト済みバージョン: 3.12
- ROS 2
  - テスト済みバージョン: Jazzy Jalisco

## テスト環境
- Ubuntu 24.04 LTS

## ライセンス
- このソフトウェアパッケージは、3条項BSDライセンスの下、再頒布および使用が許可されます。
  - © 2026 Kazuki Nakatomi

## クレジット及び謝辞

- このパッケージの構成は、千葉工業大学ロボットシステム学の [講義資料](https://github.com/tarolab-cit/lectures/tree/main/robosys2026/)（上田隆一氏）をもとに作成しました。
