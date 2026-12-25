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
                 place: Hub,
                 path: list[State],) -> None:
        self.id: int = id
        self.place: Hub | tuple[str, str] = place
        self.path: list[State] = path
        self.next_hub_index: int = 1
        self.schedule: list[str] = self._build_schedule()

    def _build_schedule(self) -> list[str]:
        schedule: list[str] = []
        # len(self.path) - 1まで見るのであらかじめ先頭を格納しておく
        if (not self.path) or (len(self.path) < 2):
            return schedule
        schedule.append(self.schedule[0])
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

    def increament_next_hub_index(self) -> None:
        self.next_hub_index += 1

    def get_next_hub_name(self) -> str:
        return self.path[self.next_hub_index][0]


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
            drone = Drone(i, start_hub, path)
            drones.append(drone)
        return drones

    def log_processor(self, drone: Drone) -> str:
        """ 移動したDroneインスタンスから標準出力のログ要素を作成する

        Args:
            drone: Drone

        Returns:
            None

        Raises:

        """
        # ここでColorFormatterをインスタンス化
        # Hubの場合のみ、colorを取得して、フォーマッターに渡す。
        if isinstance(drone.place, Hub):
            cf = ColorFormatter()
            color: str | None = drone.place.color
            return cf.paint(f"D{drone.id}-{drone.place.name}", color)
        if isinstance(drone.place, tuple):
            return f"D{drone.id}-{'-'.join(drone.place)}"

    def advance_one_turn(self) -> tuple[int, str]:
        """ 全ドローンの動きを１ターン進め、標準出力に情報を表示する。

        Args:

        Returns:

        Raises:

        Examples:
            使用例を記載する（doctest形式も可能）。
        """
        delivered_num: int = 0
        log_output = ""
        for d in self.drones:
            if d.next_hub_index == len(d.path):
                delivered_num += 1
                continue

            log_output = " ".join([log_output, self.log_processor(d)])
            next_zone: Hub = self.path_finder.hubs_by_name[
                    d.get_next_hub_name()]

            d.update_place(next_zone)
            d.increament_next_hub_index()

        return delivered_num, log_output

    def run_all_turns(self) -> None:
        """ すべてのターンを実行する。
        Args:

        Returns:

        Raises:

        Examples:
            使用例を記載する（doctest形式も可能）
        """
        for d in self.drones:
            print(d.schedule)
        while True:
            delivered_num, log_output = self.advance_one_turn()
            print(log_output)
            if self.drone_nums == delivered_num:
                break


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
