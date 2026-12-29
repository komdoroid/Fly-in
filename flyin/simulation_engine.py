"""シミュレーションの進行と結果の出力。"""
from flyin.map_data import State
from flyin.path_finder import PathFinder
from flyin.reservation_table import ReservationTable


class UnreachableError(Exception):
    """スタートからゴールへの経路が存在しないことを示す例外"""
    ...


class Drone:
    """ドローン1機の経路と現在地を保持するクラス

    Attributes:
        id: ドローンの識別番号
        place: 現在地。Hub名、または移動中のConnection名
        path: (Hub名, ターン)の列で表した経路
        schedule: 各ターン終了時の位置。添字がターン数に対応する
    """
    def __init__(self,
                 id: int,
                 place: str,
                 path: list[State],) -> None:
        """ドローンを作成し、経路からターンごとの予定を組み立てる。

        Args:
            id(int): ドローンの識別番号
            place(str): 初期位置のHub名
            path(list[State]): (Hub名, ターン)の列で表した経路
        """
        self.id: int = id
        self.place: str = place
        self.path: list[State] = path
        self.schedule: list[str] = self._build_schedule()

    def _build_schedule(self) -> list[str]:
        """経路を、ターンごとの位置のリストに変換する。

        2ターンかかるrestrictedへの移動では、途中の位置として
        '移動元-移動先'の形式のConnection名を入れる。

        Returns:
            list[str]: 各ターン終了時の位置。経路の要素が2つ未満なら空のリスト。
        """
        schedule: list[str] = []
        # len(self.path) - 1まで見るのであらかじめ先頭を格納しておく
        if (not self.path) or (len(self.path) < 2):
            return schedule
        schedule.append(self.path[0][0])
        for i in range(len(self.path) - 1):
            # 2つずつ見て移動先をscheduleに追加する
            from_z, from_t = self.path[i]
            to_z, to_t = self.path[i + 1]

            # ターン差が2の場合はrestrictedへの移動。
            # なのでコネクションとrestricted Hubを追加
            if (to_t - from_t == 2):
                schedule.append(f'{from_z}-{to_z}')
                schedule.append(to_z)
            elif (to_t - from_t == 1):
                schedule.append(to_z)
            else:
                continue

        return schedule


class SimulationEngine:
    """全ドローンの経路を計画し、ターンごとの動きを出力するクラス

    Attributes:
        reservation_table: HubとConnectionの予約表
        drone_nums: ドローンの台数
        path_finder: 経路探索に使うPathFinder
        drones: 経路を計画済みのドローンの一覧
    """
    def __init__(self,
                 drone_nums: int,
                 path_finder: PathFinder,
                 table: ReservationTable
                 ) -> None:
        """全ドローンの経路を計画し、シミュレーションの準備をする。

        Args:
            drone_nums(int): ドローンの台数
            path_finder(PathFinder): 経路探索に使うPathFinder
            table(ReservationTable): HubとConnectionの予約表

        Raises:
            UnreachableError: ゴールへの経路が見つからない場合
        """
        self.reservation_table: ReservationTable = table
        self.drone_nums: int = drone_nums
        self.path_finder: PathFinder = path_finder
        self.drones: list[Drone] = self._build_drones()

    def _build_drones(self) -> list[Drone]:
        """1機ずつ経路を計画して予約し、ドローンの一覧を作成する。

        Returns:
            list[Drone]: 経路を計画済みのドローンの一覧

        Raises:
            UnreachableError: ゴールへの経路が見つからない場合
        """
        drones: list[Drone] = []

        for i in range(1, self.drone_nums + 1):
            path: list[State] | None = self.path_finder.plan(
                    self.reservation_table)
            # Noneが返る場合は到達不能マップ
            if path is None:
                raise UnreachableError("This is an unreachable map. "
                                       "Please check the configuration file")

            # ReservationTable.reserve()で経路を予約する
            self.reservation_table.reserve(path)

            start_hub = self.path_finder.get_start_instance()
            drone = Drone(i, start_hub.name, path)
            drones.append(drone)
        return drones

    def log_processor(self, drone: Drone, turn: int) -> str:
        """1機分の移動を表す出力用の文字列を作成する。

        Hubに到着した場合は、Hubの色を付ける。

        Args:
            drone(Drone): 移動したドローン
            turn(int): 対象のターン

        Returns:
            str: 'D<ID>-<Hub名>'または'D<ID>-<Connection名>'の形式の文字列
        """
        # ここでColorFormatterをインスタンス化
        # Hubの場合のみ、colorを取得して、フォーマッターに渡す。
        entry = drone.schedule[turn]
        hub = self.path_finder.hubs_by_name.get(entry)
        if hub is not None:
            cf = ColorFormatter()
            color: str | None = hub.color
            return cf.paint(f"D{drone.id}-{hub.name}", color)
        else:
            return f"D{drone.id}-{entry}"

    def advance_one_turn(self, turn: int) -> tuple[int, str]:
        """全ドローンの動きを1ターン進め、出力用の1行を作成する。

        待機中のドローンと、到着済みのドローンは出力に含めない。

        Args:
            turn(int): 進めるターン

        Returns:
            tuple[int, str]: 前のターンまでに到着済みのドローン数と、出力用の1行
        """
        delivered_num: int = 0
        log_output = []
        for d in self.drones:
            # 到達済みチェック
            if len(d.schedule) <= turn:
                delivered_num += 1
                continue
            # 待機チェック
            if d.schedule[turn] == d.schedule[turn - 1]:
                continue

            log_output.append(self.log_processor(d, turn))
            # 場所の更新はここでのみ行う
            d.place = d.schedule[turn]

        return delivered_num, ' '.join(log_output)

    def run_all_turns(self) -> None:
        """全ドローンが到着するまで、1ターンずつ進めて標準出力に表示する。"""
        # scheduleのindex 0 にはスタート地点が格納されているので開始は1から
        turn = 1
        while True:
            delivered_num, log_output = self.advance_one_turn(turn)
            if self.drone_nums == delivered_num:
                break
            print(log_output)
            turn += 1


class ColorFormatter:
    """ゾーンの色名をANSIエスケープシーケンスに変換するクラス"""
    _CODES: dict[str, str] = {
        # 基本8色
        'black': '90', 'red': '31', 'green': '32', 'yellow': '33',
        'blue': '34', 'magenta': '35', 'cyan': '36', 'white': '37',
        # 256色拡張 (38;5;n)
        'orange': '38;5;214', 'gold': '38;5;220', 'brown': '38;5;130',
        'darkred': '38;5;88', 'maroon': '38;5;89', 'crimson': '38;5;161',
        'purple': '38;5;90', 'violet': '38;5;213', 'lime': '38;5;46',
        }

    _RESET: str = '\033[0m'

    def paint(self, text: str, color: str | None) -> str:
        """文字列に色を付ける。

        Args:
            text(str): 色を付ける文字列
            color(str | None): 色名。大文字と小文字は区別しない

        Returns:
            str: 色を付けた文字列。色の指定がない場合や未対応の色なら元の文字列。
        """
        if color is None:
            return text
        code = self._CODES.get(color.lower())
        if code is None:
            return text
        return f'\033[{code}m{text}{self._RESET}'
