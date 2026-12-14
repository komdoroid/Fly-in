from map_data import (
        Hub,
        Connection,
        )
from map_data import State, EdgeKey


class ReservationTable:
    hub_usage: dict[State, int]                 # (hub, turn) -> 台数
    link_usage: dict[tuple[EdgeKey, int], int]  # (edge, turn) -> 台数
    _last_turn: int

    def __init__(self, start_hub: str, end_hub: str) -> None:
        self.hub_usage = {}
        self.link_usage = {}
        self._last_turn = 0
        self._unlimited: set[str] = {start_hub, end_hub}

    def hub_free(self, hub: Hub, turn: int) -> bool:
        ''' 移動しようとしているHubのcapacityに余裕があるか確認する

        Args:
            hub(Hub): 判定したいHub
            turn(int): Hubを利用するターン

        Returns:
            bool: hubに移動可能True / hubに移動不可False

        Raises:
            ParseError: 'key1=value1 key2=value2'の形式でない場合

        Examples:
            使用例を記載する（doctest形式も可能）。
        '''
        is_free: bool = True
        if hub.name in self._unlimited:
            return is_free
        if not hub.max_drones:
            return is_free
        if hub.max_drones <= self.hub_usage.get((hub.name, turn), 0):
            is_free = False
        return is_free

    def link_free(self, conn: Connection, turn: int) -> bool:
        ''' 移動しようとしているconnectionのcapacityに余裕があるか確認する

        Args:
            connection(Connection): 判定したいConnection
            turn(int): connectionを利用するターン

        Returns:
            dict: 追加情報(xxxx=yyyy)をkey/valueに分割して格納した辞書。

        Raises:
            ParseError: 'key1=value1 key2=value2'の形式でない場合

        Examples:
            使用例を記載する（doctest形式も可能）。
        '''
        is_free: bool = True
        if not conn.max_link_capacity:
            return is_free
        if (conn.max_link_capacity
                <= self.link_usage.get((conn.connected_hub, turn), 0)):
            is_free = False
        return is_free

    def reserve(self, path: list[State]) -> None:
        # (start, 0) -> (hub_a, 1) -> ...のように続く
        for i in range(len(path) - 1):
            depa = path[i]
            dest = path[i + 1]
            # 移動であることがわかるのでlink_usageを更新
            if depa[0] != dest[0]:
                hub_a, hub_b = sorted((depa[0], dest[0]))
                # 出発の次のターンで判定する
                # 到着のターンで判定するとrestrictedの場合に意図したターンとずれる
                link_key = ((hub_a, hub_b), depa[1] + 1)
                self.link_usage[link_key] = self.link_usage.get(
                        link_key, 0) + 1

            # start/end でなかった場合はDrone数を+1
            if dest[0] not in self._unlimited:
                hub_key = (dest[0], dest[1])
                self.hub_usage[dest[0], dest[1]] = self.hub_usage.get(
                        hub_key, 0) + 1

            self._last_turn = max(self._last_turn, dest[1])

    def last_turn(self) -> int:
        return self._last_turn
