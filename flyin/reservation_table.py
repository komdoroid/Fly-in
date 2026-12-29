"""HubとConnectionの予約状況の管理。"""
from flyin.map_data import (
        Hub,
        Connection,
        )
from flyin.map_data import State, EdgeKey


class ReservationTable:
    """HubとConnectionの使用数をターンごとに記録する予約表

    Attributes:
        hub_usage: (Hub名, ターン)ごとのドローン数
        link_usage: (接続キー, ターン)ごとのドローン数
    """
    def __init__(self, start_hub: str, end_hub: str) -> None:
        """空の予約表を作成する。

        Args:
            start_hub(str): スタートのHub名。容量は無制限として扱う
            end_hub(str): ゴールのHub名。容量は無制限として扱う
        """
        # (hub, turn) -> 台数
        self.hub_usage: dict[State, int] = {}
        # (edge, turn) -> 台数
        self.link_usage: dict[tuple[EdgeKey, int], int] = {}
        self._last_turn: int = 0
        self._unlimited: set[str] = {start_hub, end_hub}

    def hub_free(self, hub: Hub, turn: int) -> bool:
        """指定したターンにHubの容量に空きがあるか確認する。

        Args:
            hub(Hub): 確認したいHub
            turn(int): Hubに滞在するターン

        Returns:
            bool: 空きがあればTrue。スタートとゴールは常にTrue。
        """
        is_free: bool = True
        if hub.name in self._unlimited:
            return is_free
        if not hub.max_drones:
            return is_free
        if hub.max_drones <= self.hub_usage.get((hub.name, turn), 0):
            is_free = False
        return is_free

    def link_free(self, conn: Connection, turn: int) -> bool:
        """指定したターンにConnectionの容量に空きがあるか確認する。

        Args:
            conn(Connection): 確認したいConnection
            turn(int): Connectionを通過するターン

        Returns:
            bool: 空きがあればTrue。
        """
        is_free: bool = True
        if not conn.max_link_capacity:
            return is_free
        if (conn.max_link_capacity
                <= self.link_usage.get((conn.connected_hub, turn), 0)):
            is_free = False
        return is_free

    def reserve(self, path: list[State]) -> None:
        """1機分の経路を予約表に登録する。

        Connectionは出発の次のターン、Hubは到着したターンの使用数を増やす。
        スタートとゴールは容量が無制限なので、Hubの使用数には数えない。

        Args:
            path(list[State]): スタートからゴールまでの(Hub名, ターン)の列
        """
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
        """予約済みの経路のうち、最も遅いターンを返す。

        Returns:
            int: 予約済みの最終ターン。予約がなければ0。
        """
        return self._last_turn
