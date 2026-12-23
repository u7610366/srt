# しりとりノード
![test](https://github.com/u7610366/srt/actions/workflows/test.yml/badge.svg)

ROS 2 のトピック通信でしりとりを行うパッケージです。同じ実行ファイル `player` を2つ起動した自動対戦や、1ノードへの応答確認に対応しています。

## インストール方法

事前にROS 2 Jazzy Jaliscoをインストールしておきます。

もし`ros2_ws`内部に`src`ディレクトリが無い場合、以下の手順で作成してください。
```bash
$ mkdir -p ~/ros2_ws/src
```

以下の手順で、パッケージを`src`内部にクローンし、colcon buildを実行してください。

```bash
$ cd ~/ros2_ws/src
$ git clone https://github.com/u7610366/srt
$ cd ~/ros2_ws
$ colcon build
$ source install/setup.bash
```

## 使用方法

### 2ノードでの自動対戦

```bash
$ ros2 launch srt shiritori.launch.py
```

`player_a` と `player_b` が `/shiritori/word` を介して自動でしりとりを行います。

### 1ノードでの応答確認

1つ目の端末で `player` を起動します（引数なしで起動できます）。

```bash
$ ros2 run srt player
```

2つ目の端末から単語を送ると、次の単語を `/shiritori/word` に返します。

```bash
$ ros2 topic pub --once /shiritori/word std_msgs/msg/String "{data: 'ルビー'}"
```

状態をリセットする場合は `__reset__` を送ります。

```bash
$ ros2 topic pub --once /shiritori/word std_msgs/msg/String "{data: '__reset__'}"
```

## 必要なソフトウェア
- Python
  - テスト済みバージョン: 3.12
- ROS 2
  - テスト済みバージョン: Jazzy Jalisco

## テスト環境
- Ubuntu 24.04 LTS

## ライセンス
- このソフトウェアパッケージは、3条項BSDライセンスの下、再頒布および使用が許可されます。
- 一部に `Apache-2.0` ライセンスの要素を含みます。全文および通知は `LICENSES/Apache-2.0.txt` および `LICENSES/NOTICE.txt` を参照してください。
  - © 2026 Kazuki Nakatomi

## クレジット及び謝辞

このパッケージの構成は、千葉工業大学ロボットシステム学の [講義資料](https://github.com/tarolab-cit/lectures/tree/main/robosys2026/)（上田隆一氏）をもとに作成しました。

このパッケージの `script.csv` は、[WorksApplications/SudachiDict](https://github.com/WorksApplications/SudachiDict)（Apache License 2.0）の辞書ソース（`small_lex.csv`）をもとに、しりとり用の語彙を抽出・整形して作成しました。

- 元データ: SudachiDict（Works Applications Co., Ltd. / Apache License 2.0）
  - 含まれるデータ: UniDic (国立国語研究所) および NEologd の一部
- 改変内容: 名詞と読みの抽出、不要な列の削除・整形を行い、`script.csv` として保存。
- ライセンス条文: リポジトリ内の `LICENSES/Apache-2.0.txt` および元リポジトリの [LEGAL](https://github.com/WorksApplications/SudachiDict/blob/develop/LEGAL) を参照してください。
