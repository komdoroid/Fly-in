*This project has been created as part of the 42 curriculum by kkomurat.*

# Fly-in

## Description

Fly-in is a route-planning simulator that moves a fleet of drones from a start zone to an end zone in as few turns as possible.

A map is given as a graph made of zones (hubs) and the bidirectional connections between them. Zones and connections limit how many drones can use them at the same time, and the movement cost depends on the zone type. The program plans the movement of every drone within these constraints and prints each turn to the terminal in color.

| Zone type | Movement cost | Description |
| --- | --- | --- |
| `normal` | 1 turn | Standard zone (default) |
| `priority` | 1 turn | Preferred when the number of turns is the same |
| `restricted` | 2 turns | The drone is on the connection for the first turn and arrives on the second |
| `blocked` | No entry | Cannot be part of a route |

No graph library is used: the search algorithm is implemented from scratch.

## Instructions

### Requirements

- Python 3.10 or later
- `venv` and `pip` (used by `make install`)
- `tkinter` (only for the graphical view; included with most Python installations, or available as `python3-tk` on Debian and Ubuntu)

The dependencies are listed in `requirements.txt`. `make install` installs them in the `.venv` virtual environment.

### Installation and execution

```sh
make install
make run
```

By default, `make run` uses `maps/hard/01_maze_nightmare.txt`. Set `MAP` to use another map:

```sh
make run MAP=maps/easy/01_linear_path.txt
```

To also watch the drones move in a window, use `make visual`:

```sh
make visual MAP=maps/hard/01_maze_nightmare.txt
```

You can also run the program without the Makefile. It takes one map file as its argument, and `--visual` opens the graphical view:

```sh
.venv/bin/python Fly-in.py maps/easy/01_linear_path.txt
.venv/bin/python Fly-in.py --visual maps/easy/01_linear_path.txt
```

### Makefile rules

| Command | Action |
| --- | --- |
| `make install` | Create the `.venv` virtual environment and install the dependencies |
| `make run` | Run the program (choose a map with `MAP=`) |
| `make visual` | Run the program and open the graphical view (choose a map with `MAP=`) |
| `make debug` | Run the program in `pdb` (choose a map with `MAP=`) |
| `make lint` | Run `flake8` and `mypy` |
| `make lint-strict` | Run `flake8` and `mypy --strict` |
| `make clean` | Remove caches and other temporary files |
| `make fclean` | Run `clean` and also remove `.venv` |

### Map file format

```text
# Comment
nb_drones: 5
start_hub: hub 0 0 [color=green]
end_hub: goal 10 10 [color=yellow]
hub: roof1 3 4 [zone=restricted color=red]
hub: corridorA 4 3 [zone=priority max_drones=2]
connection: hub-roof1
connection: hub-corridorA [max_link_capacity=2]
```

- `nb_drones` must be the first line, not counting comments and blank lines.
- The metadata in `[...]` is optional. `max_drones` and `max_link_capacity` default to 1.
- The start and end zones have no capacity limit, so `max_drones` is ignored there.
- Zone names cannot contain `-` or spaces.

If the file is malformed or no route reaches the end zone, the program prints a message and exits.

## Usage example

Input (`maps/easy/01_linear_path.txt`):

```text
nb_drones: 2

start_hub: start 0 0 [color=green]
hub: waypoint1 1 0 [color=blue]
hub: waypoint2 2 0 [color=blue]
end_hub: goal 3 0 [color=red]

connection: start-waypoint1
connection: waypoint1-waypoint2
connection: waypoint2-goal
```

Expected output (shown in color in the terminal):

```text
D1-waypoint1
D1-waypoint2 D2-waypoint1
D1-goal D2-waypoint2
D2-goal
```

Each line is one turn and lists only the drones that moved during that turn.

- `D<ID>-<zone>`: the drone arrived in a zone
- `D<ID>-<from>-<to>`: the drone is on the connection to a `restricted` zone

## Algorithm and implementation strategy

### Overview

The program uses prioritized planning: it plans the drones one at a time and records each chosen route in a reservation table.

1. Read and validate the map.
2. Compute the minimum number of turns from each zone to the end zone.
3. Search for a route for one drone, checking the reservation table for free capacity.
4. Record the route in the reservation table and move on to the next drone.
5. Once every drone has a route, print the movements turn by turn.

Drones planned later avoid places that are already full by taking another route or waiting. This one mechanism spreads drones across routes, handles waiting and prevents conflicts.

### Searching through time

The search is Dijkstra's algorithm, where each state is a `(zone, turn)` pair. From each state, it tries these actions:

| Action | Arrival | Capacity checked |
| --- | --- | --- |
| Wait | 1 turn later | The current zone, 1 turn later |
| Move to `normal` / `priority` | 1 turn later | The connection and the destination, 1 turn later |
| Move to `restricted` | 2 turns later | The connection 1 turn later, and the destination 2 turns later |

- **Priority:** the heap is ordered by (turns, priority value). Each `priority` zone on a route lowers its priority value by 1, so among routes with the same number of turns, those are evaluated first.
- **No waiting on connections:** before a drone leaves for a `restricted` zone, the search checks that the zone will have room 2 turns later. A drone therefore never gets stuck on a connection.
- **Reusing freed capacity:** zone usage is counted at the end of each turn, so a drone can enter a space that another drone leaves during the same turn.

### Bounding the search

A drone can wait any number of times, so the search needs a limit to be sure to end. The limit is the last reserved turn plus the minimum number of turns from start to end. A state is not expanded if its current turn plus its minimum number of turns to the end exceeds this limit. These minimum values are computed once and reused for every drone. They also reveal, before the search begins, whether the end zone cannot be reached from the start.

### Complexity

Let V be the number of zones, E the number of connections, T the turn limit and N the number of drones.

- **Time:** O((V + E) · T · log(V · T)) per drone, multiplied by N for the whole fleet
- **Memory:** O((V + E) · T) for one search, O((V + E) · T) for the reservation table and O(N · T) for all the routes

### Limitations

Routes already planned are never changed afterwards, so the result is not guaranteed to be optimal on every map. On the provided maps, it matches the optimum given in the subject:

| Map | Drones | Result (turns) | Optimum (turns) |
| --- | ---: | ---: | ---: |
| easy/01_linear_path | 2 | 4 | 4 |
| easy/02_simple_fork | 4 | 4 | 4 |
| easy/03_basic_capacity | 4 | 4 | 4 |
| medium/01_dead_end_trap | 5 | 8 | 8 |
| medium/02_circular_loop | 6 | 10 | 10 |
| medium/03_priority_puzzle | 5 | 6 | 6 |
| hard/01_maze_nightmare | 8 | 13 | 13 |
| hard/02_capacity_hell | 12 | 16 | 16 |
| hard/03_ultimate_challenge | 15 | 26 | 26 |
| challenger/01_the_impossible_dream | 25 | 43 | 43 |

### File structure

`Fly-in.py` is the entry point, and the modules it uses are in the `flyin/` package.

| File | Role |
| --- | --- |
| `Fly-in.py` | Entry point: connects the components and prints errors |
| `flyin/parser.py` | Reads and validates map files (`MapParser`) |
| `flyin/map_data.py` | Data models for zones, connections and the map (pydantic) |
| `flyin/path_finder.py` | Route search (`PathFinder`) |
| `flyin/reservation_table.py` | Zone and connection reservations (`ReservationTable`) |
| `flyin/drone.py` | Route and position of one drone (`Drone`) |
| `flyin/simulation_engine.py` | Turn progression and output (`SimulationEngine`) |
| `flyin/color_formatter.py` | Terminal colors (`ColorFormatter`) |
| `flyin/visualizer.py` | Optional graphical view (`Visualizer`) |
| `maps/` | Maps provided with the subject |

## Visual representation

### Colored terminal output

When a drone arrives in a zone, its entry is printed in the `color` that the map gives to that zone. A zone always has the same color, which makes it easier to see how far each drone has gone and where traffic builds up.

- Basic colors use the standard ANSI codes. Others, such as `orange` and `purple`, use 256-color codes.
- `black` is shown as gray so that it stays readable on a black background.
- Zones with no color or an unsupported one (such as `rainbow`) are printed without color.
- Drones on a connection are also printed without color, which sets them apart from arrivals in colored zones.

### Graphical view

With `--visual`, the program prints the usual output and then opens a `tkinter` window that animates the same simulation. Seeing the whole map at once makes it easier to follow how drones split across routes, wait and avoid each other. Stepping back and forth helps when examining a particular turn.

- Zones are drawn at their map coordinates in their own color. A gold ring marks `priority`, a dashed red ring marks `restricted` and an X marks `blocked`.
- The number below a zone shows how many drones are there and its capacity, such as `2/3`. The start and end zones have no limit, so only the count is shown.
- Thicker lines are connections with a higher capacity.
- A drone moving to a `restricted` zone is halfway along the connection at the end of its first turn.
- The top of the window shows the current turn, the number of delivered drones and the movements of that turn.
- Zone names are hidden when the map is too crowded. Hover over a zone to see its name, type and capacity.

| Action | Button | Key |
| --- | --- | --- |
| Play / pause | `Play` / `Pause` | Space |
| Next turn | `Next >` | Right arrow |
| Previous turn | `< Prev` | Left arrow |
| Back to the start | `Reset` | Home |
| Close the window | | Esc |

A slider sets the playback speed. If `tkinter` or a display is not available, the program prints a message and the terminal output still works.

## Resources

### References

- D. Silver, "Cooperative Pathfinding" (2005): multi-agent route planning with a reservation table
- [Python `heapq`](https://docs.python.org/3/library/heapq.html)
- [Pydantic](https://docs.pydantic.dev/)
- [Python `tkinter`](https://docs.python.org/3/library/tkinter.html)
- [ANSI escape code](https://en.wikipedia.org/wiki/ANSI_escape_code)

### Use of AI

Claude Code was used for the following tasks:

- **Design discussions:** the approach to the reservation table and the search through time, including pseudocode
- **Display colors:** a proposed color code table for `ColorFormatter`
- **Graphical view:** choosing the library and writing `flyin/visualizer.py`, along with the `--visual` option and the `make visual` rule
- **Documentation:** writing the docstrings, drafting this README and translating it into English

The graphical view and the docstrings were written directly by Claude Code at the author's request. For the rest of the code, the author reviewed the AI's suggestions and integrated them.

---

# Fly-in

## 概要

Fly-inは、複数のドローンをスタートのゾーンからゴールのゾーンまで、できるだけ少ないターン数で移動させる経路計画シミュレーターです。

マップは、ゾーン(ハブ)と、それらをつなぐ双方向の接続からなるグラフとして与えられます。ゾーンと接続には同時に使えるドローン数の上限があり、移動コストはゾーンの種類によって変わります。プログラムはこれらの制約の中で全ドローンの動きを計画し、ターンごとの動きを色付きでターミナルに表示します。

| ゾーンの種類 | 移動コスト | 説明 |
| --- | --- | --- |
| `normal` | 1ターン | 標準のゾーン(デフォルト) |
| `priority` | 1ターン | ターン数が同じ場合に優先される |
| `restricted` | 2ターン | 1ターン目は接続上にいて、2ターン目に到着する |
| `blocked` | 進入不可 | 経路に含めることができない |

グラフ用のライブラリは使わず、探索アルゴリズムを一から実装しています。

## 使い方

### 必要な環境

- Python 3.10以降
- `venv`と`pip`(`make install`で使用)
- `tkinter`(グラフィカル表示でのみ使用。多くのPython環境に付属しており、DebianやUbuntuでは`python3-tk`として入手できます)

依存パッケージは`requirements.txt`に記載しています。`make install`を実行すると、仮想環境`.venv`にインストールされます。

### インストールと実行

```sh
make install
make run
```

`make run`は、デフォルトで`maps/hard/01_maze_nightmare.txt`を使います。別のマップを使う場合は`MAP`を指定します。

```sh
make run MAP=maps/easy/01_linear_path.txt
```

ドローンの動きをウィンドウでも見る場合は、`make visual`を使います。

```sh
make visual MAP=maps/hard/01_maze_nightmare.txt
```

Makefileを使わずに実行することもできます。引数にはマップファイルを1つ指定します。`--visual`を付けると、グラフィカル表示が開きます。

```sh
.venv/bin/python Fly-in.py maps/easy/01_linear_path.txt
.venv/bin/python Fly-in.py --visual maps/easy/01_linear_path.txt
```

### Makefileのルール

| コマンド | 動作 |
| --- | --- |
| `make install` | 仮想環境`.venv`を作成し、依存パッケージをインストールする |
| `make run` | プログラムを実行する(`MAP=`でマップを指定) |
| `make visual` | プログラムを実行し、グラフィカル表示を開く(`MAP=`でマップを指定) |
| `make debug` | プログラムを`pdb`で実行する(`MAP=`でマップを指定) |
| `make lint` | `flake8`と`mypy`を実行する |
| `make lint-strict` | `flake8`と`mypy --strict`を実行する |
| `make clean` | キャッシュなどの一時ファイルを削除する |
| `make fclean` | `clean`に加えて`.venv`も削除する |

### マップファイルの形式

```text
# コメント
nb_drones: 5
start_hub: hub 0 0 [color=green]
end_hub: goal 10 10 [color=yellow]
hub: roof1 3 4 [zone=restricted color=red]
hub: corridorA 4 3 [zone=priority max_drones=2]
connection: hub-roof1
connection: hub-corridorA [max_link_capacity=2]
```

- コメントと空行を除いて、`nb_drones`を最初の行に書く必要があります。
- `[...]`内のメタデータは省略できます。`max_drones`と`max_link_capacity`のデフォルト値は1です。
- スタートとゴールのゾーンには容量の上限がないため、`max_drones`を指定しても無視されます。
- ゾーン名に`-`と空白は使えません。

ファイルの形式が正しくない場合や、ゴールに到達できる経路がない場合は、メッセージを表示して終了します。

## 実行例

入力(`maps/easy/01_linear_path.txt`):

```text
nb_drones: 2

start_hub: start 0 0 [color=green]
hub: waypoint1 1 0 [color=blue]
hub: waypoint2 2 0 [color=blue]
end_hub: goal 3 0 [color=red]

connection: start-waypoint1
connection: waypoint1-waypoint2
connection: waypoint2-goal
```

期待される出力(ターミナルでは色付きで表示されます):

```text
D1-waypoint1
D1-waypoint2 D2-waypoint1
D1-goal D2-waypoint2
D2-goal
```

1行が1ターンに対応し、そのターンに移動したドローンだけを表示します。

- `D<ID>-<ゾーン>`: ドローンがゾーンに到着した
- `D<ID>-<移動元>-<移動先>`: ドローンが`restricted`のゾーンへ向かう接続上にいる

## アルゴリズムと実装方針

### 全体の流れ

ドローンに順番を付けて計画する方式(prioritized planning)を採用しています。1機ずつ経路を計画し、決まった経路を予約表に記録します。

1. マップを読み込み、内容を検証する。
2. 各ゾーンからゴールまでの最短ターン数を計算する。
3. 予約表で容量の空きを確認しながら、1機分の経路を探索する。
4. 経路を予約表に記録し、次のドローンに進む。
5. 全ドローンの経路が決まったら、ターンごとの動きを表示する。

後から計画するドローンは、すでに満員の場所を避けて、別の経路を通るか待機します。この1つの仕組みで、経路の分散、待機、衝突の防止をまとめて実現しています。

### 時間を含めた探索

探索にはダイクストラ法を使い、`(ゾーン, ターン)`の組を1つの状態として扱います。各状態から、次の行動を試します。

| 行動 | 到着 | 確認する容量 |
| --- | --- | --- |
| 待機 | 1ターン後 | 1ターン後の、今いるゾーン |
| `normal` / `priority`への移動 | 1ターン後 | 1ターン後の、接続と移動先 |
| `restricted`への移動 | 2ターン後 | 1ターン後の接続と、2ターン後の移動先 |

- **優先順位:** ヒープは(ターン数, 優先度の値)の順に並びます。経路上の`priority`のゾーン1つにつき優先度の値が1下がるため、ターン数が同じ経路の中では、`priority`を多く通る経路が先に評価されます。
- **接続上で待機しない:** `restricted`のゾーンへ出発する前に、2ターン後にそのゾーンに空きがあることを確認します。そのため、ドローンが接続上で動けなくなることはありません。
- **空いた容量の再利用:** ゾーンの使用数は各ターンの終了時点で数えます。そのため、あるドローンが出て空いた場所に、同じターンのうちに別のドローンが入れます。

### 探索範囲の制限

ドローンは何度でも待機できるため、探索を必ず終わらせるには上限が必要です。上限は、予約済みの最後のターンに、スタートからゴールまでの最短ターン数を足した値です。現在のターンにゴールまでの最短ターン数を足した値がこの上限を超える状態からは、探索を進めません。この最短ターン数は一度だけ計算し、全ドローンで使い回します。スタートからゴールに到達できないことも、探索を始める前にこの値からわかります。

### 計算量

ゾーン数をV、接続数をE、ターンの上限をT、ドローン数をNとします。

- **時間:** 1機あたりO((V + E) · T · log(V · T))。全体ではそのN倍
- **メモリ:** 1回の探索でO((V + E) · T)、予約表でO((V + E) · T)、全ドローンの経路でO(N · T)

### 制限事項

一度決めた経路は後から変更しないため、すべてのマップで最適な結果になるとは限りません。課題で提供されたマップでは、課題に記載された最適値と一致しています。

| マップ | ドローン数 | 結果(ターン) | 最適値(ターン) |
| --- | ---: | ---: | ---: |
| easy/01_linear_path | 2 | 4 | 4 |
| easy/02_simple_fork | 4 | 4 | 4 |
| easy/03_basic_capacity | 4 | 4 | 4 |
| medium/01_dead_end_trap | 5 | 8 | 8 |
| medium/02_circular_loop | 6 | 10 | 10 |
| medium/03_priority_puzzle | 5 | 6 | 6 |
| hard/01_maze_nightmare | 8 | 13 | 13 |
| hard/02_capacity_hell | 12 | 16 | 16 |
| hard/03_ultimate_challenge | 15 | 26 | 26 |
| challenger/01_the_impossible_dream | 25 | 43 | 43 |

### ファイル構成

`Fly-in.py`がエントリーポイントで、そこから使うモジュールは`flyin/`パッケージにまとめています。

| ファイル | 役割 |
| --- | --- |
| `Fly-in.py` | エントリーポイント。各部品をつなぎ、エラーを表示する |
| `flyin/parser.py` | マップファイルの読み込みと検証(`MapParser`) |
| `flyin/map_data.py` | ゾーン、接続、マップのデータモデル(pydantic) |
| `flyin/path_finder.py` | 経路探索(`PathFinder`) |
| `flyin/reservation_table.py` | ゾーンと接続の予約管理(`ReservationTable`) |
| `flyin/drone.py` | ドローン1機の経路と現在地(`Drone`) |
| `flyin/simulation_engine.py` | ターンの進行と出力(`SimulationEngine`) |
| `flyin/color_formatter.py` | ターミナルの色付け(`ColorFormatter`) |
| `flyin/visualizer.py` | 任意で使えるグラフィカル表示(`Visualizer`) |
| `maps/` | 課題で提供されたマップ |

## 視覚的な表現

### ターミナルの色付き出力

ドローンがゾーンに到着すると、マップでそのゾーンに指定された`color`で表示します。同じゾーンは常に同じ色になるため、各ドローンがどこまで進んだか、どこが混雑しているかがわかりやすくなります。

- 基本色には標準のANSIコードを使います。`orange`や`purple`などには256色のコードを使います。
- `black`は、黒い背景でも読めるように灰色で表示します。
- 色の指定がないゾーンと、対応していない色(`rainbow`など)のゾーンは、色なしで表示します。
- 接続上のドローンも色なしで表示するため、色付きのゾーンへの到着と区別できます。

### グラフィカル表示

`--visual`を付けると、通常の出力の後に`tkinter`のウィンドウが開き、同じシミュレーションをアニメーションで表示します。マップ全体を一度に見渡せるため、ドローンが経路を分け合い、待機し、互いを避ける様子を追いやすくなります。1ターンずつ前後に移動できるので、特定のターンを詳しく調べるときにも役立ちます。

- ゾーンは、マップの座標の位置に、それぞれの色で描かれます。金色の輪は`priority`、赤い破線の輪は`restricted`、Xは`blocked`を表します。
- ゾーンの下の数字は、`2/3`のように、そこにいるドローン数と容量を示します。スタートとゴールには上限がないため、ドローン数だけを表示します。
- 線が太いほど、接続の容量が大きいことを表します。
- `restricted`のゾーンへ移動中のドローンは、1ターン目の終了時に接続の中間に表示されます。
- ウィンドウの上部には、現在のターン、到着済みのドローン数、そのターンの動きを表示します。
- マップが混み合っている場合、ゾーン名は表示しません。ゾーンにカーソルを合わせると、名前、種類、容量を確認できます。

| 操作 | ボタン | キー |
| --- | --- | --- |
| 再生 / 一時停止 | `Play` / `Pause` | スペース |
| 次のターン | `Next >` | 右矢印 |
| 前のターン | `< Prev` | 左矢印 |
| 最初に戻る | `Reset` | Home |
| ウィンドウを閉じる | | Esc |

再生速度はスライダーで変更できます。`tkinter`または画面表示が使えない環境では、メッセージを表示します。その場合もターミナルへの出力は動作します。

## 参考資料

### 参考文献

- D. Silver, "Cooperative Pathfinding" (2005): 予約表を使った複数エージェントの経路計画
- [Python `heapq`](https://docs.python.org/3/library/heapq.html)
- [Pydantic](https://docs.pydantic.dev/)
- [Python `tkinter`](https://docs.python.org/3/library/tkinter.html)
- [ANSIエスケープコード](https://en.wikipedia.org/wiki/ANSI_escape_code)

### AIの利用

Claude Codeを次の作業に使用しました。

- **設計の相談:** 予約表と、時間を含めた探索の進め方(疑似コードを含む)
- **表示色:** `ColorFormatter`で使う色コード表の提案
- **グラフィカル表示:** ライブラリの選定と`flyin/visualizer.py`の作成、`--visual`オプションと`make visual`ルールの追加
- **ドキュメント:** docstringの作成、このREADMEの下書きと英訳

グラフィカル表示とdocstringは、作者の依頼によりClaude Codeが直接作成しました。それ以外のコードは、作者がAIの提案を確認したうえで取り入れました。
