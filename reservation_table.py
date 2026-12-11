from map_data import (
        ZoneType,
        Hub,
        Connection,
        GraphStructure,
        )


class ReservationTable:
    hub_usage: dict[tuple[str, int], int]    # (hub, turn) -> 台数
    link_usage: dict[tuple[str, int], int]   # (edge, turn) -> 台数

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
        return is_free

    def reserve(self) -> None:
        ...
