from map_data import (
        State,
        ZoneType,
        Hub,
        )
from algorithem import PathFinder
from reservation_table import ReservationTable


class UnreachableError(Exception):
    ...


class Drone:
    def __init__(self,
                 id: int,
                 place: str,
                 path: list[State],) -> None:
        self.id: int = id
        self.place: str = place
        self.path: list[State] = path
        self.schedule: list[str] = self._build_schedule()

    def _build_schedule(self) -> list[str]:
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

    def update_place(self, next_hub: Hub) -> None:
        if (next_hub.zone_type != ZoneType.RESTRICTED
                or isinstance(self.place, tuple)):
            self.place = next_hub
            return

        # Connectionに移動
        pre_hub_name: str = self.path[self.next_hub_index - 1][0]
        next_hub_name: str = self.path[self.next_hub_index][0]
        next_connection: tuple = tuple(
                sorted([pre_hub_name, next_hub_name]))
        self.place = next_connection


class SimulationEngine:
    def __init__(self,
                 drone_nums: int,
                 path_finder: PathFinder,
                 table: ReservationTable
                 ) -> None:
        self.reservation_table: ReservationTable = table
        self.drone_nums: int = drone_nums
        self.path_finder: PathFinder = path_finder
        self.drones: list[Drone] = self._build_drones()

    def _build_drones(self) -> list[Drone]:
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
        """ 移動したDroneインスタンスから標準出力のログ要素を作成する

        Args:
            drone: Drone

        Returns:
            None

        Raises:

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
        """ 全ドローンの動きを１ターン進め、標準出力に情報を表示する。

        Args:

        Returns:

        Raises:

        Examples:
            使用例を記載する（doctest形式も可能）。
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
        """ すべてのターンを実行する。
        Args:

        Returns:

        Raises:

        Examples:
            使用例を記載する（doctest形式も可能）
        """
        # scheduleのindex 0 にはスタート地点が格納されているので開始は1から
        turn = 1
        while True:
            delivered_num, log_output = self.advance_one_turn(turn)
            if self.drone_nums == delivered_num:
                break
            print(log_output)
            turn += 1


class ColorFormatter:
    '''ゾーンの色名を ANSI エスケープシーケンスに変換する'''
    _CODES: dict[str, str] = {
        'black': '30', 'red': '31', 'green': '32', 'yellow': '33',
        'blue': '34', 'magenta': '35', 'cyan': '36', 'white': '37',
    }
    _RESET: str = '\033[0m'

    def paint(self, text: str, color: str | None) -> str:
        if color is None:
            return text
        code = self._CODES.get(color.lower())
        if code is None:
            return text
        return f'\033[{code}m{text}{self._RESET}'
