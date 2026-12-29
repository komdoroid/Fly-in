"""tkinterによるシミュレーションの可視化。"""
import math
import signal
import tkinter as tk
from tkinter import font
from flyin.map_data import GraphStructure, Hub, HubRole, ZoneType
from flyin.simulation_engine import Drone

FRAME_MS: int = 33
MARGIN_X: int = 80
MARGIN_Y: int = 70
BACKGROUND: str = '#f7f7f5'
LINE_COLOR: str = '#b5b5b0'
TEXT_COLOR: str = '#222222'
DEFAULT_COLOR: str = '#d8d8d4'
DRONE_COLOR: str = '#1f2937'
LEGEND: str = (
        'gold ring: priority   red dashed ring: restricted   X: blocked'
        '   |   Space: play/pause   Left/Right: step   Home: reset'
        '   Esc: quit')


class VisualizerError(Exception):
    """GUIを表示できないことを示す例外"""


class Visualizer:
    """計画済みのドローンの動きをウィンドウに表示するクラス

    時刻(time)を小数のターン数で管理する。整数ならそのターンの終了時点、
    途中の値なら次のターンへ移動中であることを表す。

    Attributes:
        hubs: Hub名からHubを引く辞書
        graph: MapのGraph構造
        drones: 経路を計画済みのドローンの一覧
        last_turn: 全ドローンが到着するターン
        time: 現在の時刻
        target: 再生を止める時刻。timeより大きい間は再生中
        positions: Hub名から画面上の座標を引く辞書
        radius: Hubの円の半径
    """
    def __init__(self, graph: GraphStructure, drones: list[Drone]) -> None:
        """ウィンドウを作成する。

        Args:
            graph(GraphStructure): MapのGraph構造
            drones(list[Drone]): 経路を計画済みのドローンの一覧

        Raises:
            VisualizerError: 画面が使えず、ウィンドウを開けない場合
        """
        self.graph: GraphStructure = graph
        self.hubs: dict[str, Hub] = {h.name: h for h in graph.hub_list}
        self.drones: list[Drone] = drones
        self.last_turn: int = max(len(d.schedule) for d in drones) - 1
        self.time: float = 0.0
        self.target: float = 0.0
        self.positions: dict[str, tuple[float, float]] = {}
        self.radius: float = 0.0
        try:
            self.root: tk.Tk = tk.Tk()
        except tk.TclError as e:
            raise VisualizerError(f"Cannot open a window: {e}") from e
        self._build_widgets()
        self._bind_keys()

    def run(self) -> None:
        """ウィンドウを表示し、閉じられるまで待つ。"""
        # Ctrl+Cで、トレースバックを出さずに終了できるようにする
        signal.signal(signal.SIGINT, signal.SIG_DFL)
        self._tick()
        self.root.mainloop()

    # ---- 画面の部品 ----

    def _build_widgets(self) -> None:
        """情報欄、描画領域、操作ボタンを配置する。"""
        self.root.title('Fly-in')
        self.root.geometry('1200x650')
        self.root.minsize(640, 420)
        self.name_font = font.Font(size=9)

        self.status = tk.Label(
                self.root, anchor='w', font=('TkDefaultFont', 13, 'bold'))
        self.status.pack(fill='x', padx=10, pady=(8, 0))
        self.moves = tk.Label(
                self.root, anchor='nw', justify='left', height=3)
        self.moves.pack(fill='x', padx=10)

        # 描画領域より先に下側を配置し、小さい画面でもボタンを残す
        tk.Label(self.root, text=LEGEND).pack(side='bottom', pady=(0, 6))
        self._build_controls()

        self.canvas = tk.Canvas(
                self.root, background=BACKGROUND, highlightthickness=0)
        self.canvas.pack(fill='both', expand=True)
        self.canvas.bind('<Configure>', lambda _: self._redraw())

    def _build_controls(self) -> None:
        """操作ボタンと速度の調整バーを配置する。"""
        bar = tk.Frame(self.root)
        bar.pack(side='bottom', pady=6)
        # takefocus=False: Spaceキーがボタンの操作と重ならないようにする
        tk.Button(bar, text='Reset', width=8, takefocus=False,
                  command=self.reset).pack(side='left')
        tk.Button(bar, text='< Prev', width=8, takefocus=False,
                  command=self.step_back).pack(side='left')
        self.play_button = tk.Button(
                bar, text='Play', width=8, takefocus=False,
                command=self.toggle_play)
        self.play_button.pack(side='left')
        tk.Button(bar, text='Next >', width=8, takefocus=False,
                  command=self.step_forward).pack(side='left')
        self.speed = tk.Scale(
                bar, from_=0.5, to=5.0, resolution=0.5, length=160,
                orient='horizontal', label='Turns / second', takefocus=False)
        self.speed.set(1.5)
        self.speed.pack(side='left', padx=(16, 0))

    def _bind_keys(self) -> None:
        """キーボード操作を割り当てる。"""
        self.root.bind('<space>', lambda _: self.toggle_play())
        self.root.bind('<Right>', lambda _: self.step_forward())
        self.root.bind('<Left>', lambda _: self.step_back())
        self.root.bind('<Home>', lambda _: self.reset())
        self.root.bind('<Escape>', lambda _: self.root.destroy())

    # ---- 操作 ----

    def toggle_play(self) -> None:
        """再生と一時停止を切り替える。最後まで進んでいれば最初から再生する。"""
        if self.time < self.target:
            self.target = self.time
            return
        if self.time >= self.last_turn:
            self.time = 0.0
        self.target = self.last_turn

    def step_forward(self) -> None:
        """次のターンの終わりまで動かして止める。"""
        self.target = min(math.floor(self.time) + 1, self.last_turn)

    def step_back(self) -> None:
        """1つ前のターンの終わりに戻して止める。"""
        self.time = self.target = max(math.ceil(self.time) - 1, 0)

    def reset(self) -> None:
        """最初の状態に戻して止める。"""
        self.time = self.target = 0.0

    def _tick(self) -> None:
        """時刻を1コマ分進めて描画し、次のコマを予約する。"""
        if self.time < self.target:
            step = self.speed.get() * FRAME_MS / 1000
            self.time = min(self.time + step, self.target)
        self._draw_frame()
        self.root.after(FRAME_MS, self._tick)

    # ---- 位置の計算 ----

    def _update_layout(self) -> None:
        """マップの座標を、現在のウィンドウの大きさに合わせて変換する。"""
        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()
        xs = [h.coordinates[0] for h in self.graph.hub_list]
        ys = [h.coordinates[1] for h in self.graph.hub_list]
        # 全Hubが一直線に並ぶ場合は幅が0になるので、1以上にする
        span_x = max(max(xs) - min(xs), 1)
        span_y = max(max(ys) - min(ys), 1)
        scale_x = (width - 2 * MARGIN_X) / span_x
        scale_y = (height - 2 * MARGIN_Y) / span_y
        self.radius = max(5.0, min(26.0, scale_x * 0.3, scale_y * 0.3))

        mid_x = (max(xs) + min(xs)) / 2
        mid_y = (max(ys) + min(ys)) / 2
        for hub in self.graph.hub_list:
            x, y = hub.coordinates
            # 画面のy軸は下向きなので、上下を反転する
            self.positions[hub.name] = (
                    width / 2 + (x - mid_x) * scale_x,
                    height / 2 - (y - mid_y) * scale_y)

        longest = max(self.name_font.measure(name) for name in self.hubs)
        self.show_names: bool = longest + 8 <= scale_x

    def _place_at(self, drone: Drone, turn: int) -> str:
        """指定したターンの終了時に、ドローンがいる場所を返す。

        Args:
            drone(Drone): 対象のドローン
            turn(int): 対象のターン

        Returns:
            str: Hub名、または'移動元-移動先'の形式のConnection名
        """
        return drone.schedule[min(turn, len(drone.schedule) - 1)]

    def _group_by_place(self, turn: int) -> dict[str, list[int]]:
        """指定したターンの終了時に、各場所にいるドローンをまとめる。

        Args:
            turn(int): 対象のターン

        Returns:
            dict[str, list[int]]: 場所をキー、ドローンの番号を値とする辞書
        """
        groups: dict[str, list[int]] = {}
        for drone in self.drones:
            groups.setdefault(self._place_at(drone, turn), []).append(drone.id)
        return groups

    def _drone_positions(self, turn: int) -> dict[int, tuple[float, float]]:
        """指定したターンの終了時の、全ドローンの画面上の座標を求める。

        Args:
            turn(int): 対象のターン

        Returns:
            dict[int, tuple[float, float]]: ドローンの番号をキーとする座標
        """
        result: dict[int, tuple[float, float]] = {}
        for place, ids in self._group_by_place(turn).items():
            if place in self.hubs:
                x, y = self.positions[place]
            else:
                # 接続上にいる場合は、2つのHubの中間に置く
                hub_a, hub_b = place.split('-')
                ax, ay = self.positions[hub_a]
                bx, by = self.positions[hub_b]
                x, y = (ax + bx) / 2, (ay + by) / 2

            # 同じ場所にいるドローンは、重ならないようにらせん状にずらす
            # スタートとゴールは台数が多くなるので、重ねて置く
            spread = len(ids) > 1 and place not in (
                    self.graph.start_hub, self.graph.end_hub)
            for i, drone_id in enumerate(ids):
                dist = self.radius * 0.55 * math.sqrt(i + 0.5) * spread
                angle = i * math.radians(137.5)
                result[drone_id] = (x + dist * math.cos(angle),
                                    y + dist * math.sin(angle))
        return result

    # ---- 描画 ----

    def _redraw(self) -> None:
        """ウィンドウの大きさに合わせて、すべてを描き直す。"""
        self.canvas.delete('all')
        self.moves.config(wraplength=max(self.canvas.winfo_width() - 20, 1))
        self._update_layout()
        for conn in self.graph.connection_list:
            hub_a, hub_b = conn.connected_hub
            self.canvas.create_line(
                    *self.positions[hub_a], *self.positions[hub_b],
                    fill=LINE_COLOR,
                    width=1 + 2 * min(conn.max_link_capacity or 1, 4))
        for hub in self.graph.hub_list:
            self._draw_hub(hub)
        self._draw_frame()

    def _fill_color(self, hub: Hub) -> str:
        """Hubの塗り色を返す。

        Args:
            hub(Hub): 対象のHub

        Returns:
            str: マップで指定された色。tkinterが扱えない色なら標準の色。
        """
        if hub.color is None:
            return DEFAULT_COLOR
        try:
            self.root.winfo_rgb(hub.color)
        except tk.TclError:
            return DEFAULT_COLOR
        return hub.color

    def _draw_hub(self, hub: Hub) -> None:
        """Hubの円、種類を表す印、名前を描く。

        Args:
            hub(Hub): 描画するHub
        """
        x, y = self.positions[hub.name]
        r = self.radius
        # 同じtagを付けた図形は、マウスを乗せたときにまとめて反応する
        tag = f'hub-{hub.name}'
        self.canvas.create_oval(
                x - r, y - r, x + r, y + r,
                fill=self._fill_color(hub), outline=TEXT_COLOR, tags=tag)

        ring = r + 4
        if hub.zone_type == ZoneType.PRIORITY:
            self.canvas.create_oval(
                    x - ring, y - ring, x + ring, y + ring,
                    outline='goldenrod', width=3, tags=tag)
        elif hub.zone_type == ZoneType.RESTRICTED:
            self.canvas.create_oval(
                    x - ring, y - ring, x + ring, y + ring,
                    outline='red', width=2, dash=(5, 3), tags=tag)
        elif hub.zone_type == ZoneType.BLOCKED:
            for sign in (1, -1):
                self.canvas.create_line(
                        x - ring, y - ring * sign, x + ring, y + ring * sign,
                        fill=TEXT_COLOR, width=3, tags=tag)

        if self.show_names or hub.hub_role != HubRole.HUB:
            self._draw_name(hub)
        self.canvas.tag_bind(
                tag, '<Enter>', lambda _: self._show_details(hub))
        self.canvas.tag_bind(
                tag, '<Leave>', lambda _: self.canvas.delete('details'))

    def _draw_name(self, hub: Hub) -> None:
        """Hubの上に名前を描く。

        Args:
            hub(Hub): 対象のHub
        """
        x, y = self.positions[hub.name]
        self.canvas.create_text(
                x, y - self.radius - 14, text=hub.name,
                font=self.name_font, fill=TEXT_COLOR)

    def _show_details(self, hub: Hub) -> None:
        """描画領域の左上に、Hubの詳しい情報を表示する。

        Args:
            hub(Hub): 対象のHub
        """
        text = f'{hub.name}   zone: {hub.zone_type.value}'
        if hub.hub_role == HubRole.HUB:
            text += f'   max_drones: {hub.max_drones}'
        self.canvas.delete('details')
        self.canvas.create_text(
                12, 12, anchor='nw', text=text, fill=TEXT_COLOR,
                font=('TkDefaultFont', 11, 'bold'), tags='details')

    def _draw_frame(self) -> None:
        """現在の時刻に合わせて、ドローンと情報欄を更新する。"""
        if not self.positions:
            return
        self.canvas.delete('frame')
        self._draw_occupancy()
        self._draw_drones()
        self._update_labels()

    def _draw_occupancy(self) -> None:
        """各Hubの下に、滞在中の台数と容量を描く。"""
        groups = self._group_by_place(math.floor(self.time))
        for hub in self.graph.hub_list:
            if hub.zone_type == ZoneType.BLOCKED:
                continue
            count = len(groups.get(hub.name, []))
            text = str(count)
            if hub.hub_role == HubRole.HUB:
                text += f'/{hub.max_drones}'
            x, y = self.positions[hub.name]
            self.canvas.create_text(
                    x, y + self.radius + 14, text=text,
                    font=self.name_font, fill=TEXT_COLOR, tags='frame')

    def _draw_drones(self) -> None:
        """前後のターンの位置から現在位置を求めて、ドローンを描く。"""
        turn = math.floor(self.time)
        progress = self.time - turn
        before = self._drone_positions(turn)
        after = self._drone_positions(turn + 1)
        r = max(self.radius * 0.45, 7.0)
        # 番号の小さいドローンが手前に来るように、逆順に描く
        for drone in reversed(self.drones):
            if self._place_at(drone, turn) == self.graph.end_hub:
                continue
            (ax, ay), (bx, by) = before[drone.id], after[drone.id]
            x = ax + (bx - ax) * progress
            y = ay + (by - ay) * progress
            # マウスの反応を妨げないように、state='disabled'にする
            self.canvas.create_oval(
                    x - r, y - r, x + r, y + r, fill=DRONE_COLOR,
                    disabledfill=DRONE_COLOR, outline='white',
                    state='disabled', tags='frame')
            self.canvas.create_text(
                    x, y, text=str(drone.id), fill='white',
                    disabledfill='white', state='disabled', tags='frame',
                    font=('TkDefaultFont', -max(int(r), 9), 'bold'))

    def _update_labels(self) -> None:
        """ターン数、到着済みの台数、そのターンの移動、ボタンを更新する。"""
        turn = math.ceil(self.time)
        groups = self._group_by_place(math.floor(self.time))
        delivered = len(groups.get(self.graph.end_hub, []))
        self.status.config(
                text=f'Turn {turn} / {self.last_turn}      '
                     f'Delivered {delivered} / {len(self.drones)}')
        moves = [f'D{d.id}-{self._place_at(d, turn)}' for d in self.drones
                 if turn > 0
                 and self._place_at(d, turn) != self._place_at(d, turn - 1)]
        self.moves.config(text=' '.join(moves))
        playing = self.time < self.target
        self.play_button.config(text='Pause' if playing else 'Play')
