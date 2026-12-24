from typing import Any
from enum import Enum
from pydantic import ValidationError
from map_data import (
        HubRole,
        MapData,
        GraphStructure,
        Hub,
        Connection
        )


class ParseError(Exception):
    ...


class MapKeyType(Enum):
    NB_DRONES = 'nb_drones'
    START_HUB = 'start_hub'
    END_HUB = 'end_hub'
    HUB = 'hub'
    CONNECTION = 'connection'


UNIQU_KEYS: set[MapKeyType] = set(
        {
            MapKeyType.NB_DRONES,
            MapKeyType.START_HUB,
            MapKeyType.END_HUB
        }
        )

ROLE_OF: dict[MapKeyType, HubRole] = {
        MapKeyType.HUB: HubRole.HUB,
        MapKeyType.START_HUB: HubRole.START,
        MapKeyType.END_HUB: HubRole.END
        }


class MapParser:
    def __init__(self, map_file: str) -> None:
        self.map_file: str = map_file
        self.nb_drones: int
        self.hub_list: list[Hub] = []
        self.connection_list: list[Connection] = []

    def nb_drones_parse(self, nb_drones: str) -> int:
        """ nb_dronesの値を返す

        Args:
            nb_drone(str): Mapファイルから読み取ったnb_dronesの値

        Returns:
            int: intに変換したnb_dronesの値。

        Raises:
            ParseError: nb_dronesに数字以外が設定されているnb_dronesの値が負の値。
        """
        if not nb_drones.isdigit():
            raise ParseError("Values must be specified as numbers.")
        if int(nb_drones) < 1:
            raise ParseError("nb_drones must be a positive integer.")
        return int(nb_drones)

    def _additional_info_parse(self, info: str) -> dict[str, Any]:
        ''' Hubの追加条件をパースする

        Args:
            info(str): Mapファイルから読み取ったHubの追加情報全文

        Returns:
            dict: 追加情報(xxxx=yyyy)をkey/valueに分割して格納した辞書。

        Raises:
            ParseError: 'key1=value1 key2=value2'の形式でない場合
        '''
        # xxxx=xxxx yyy y=yyyy
        # 普通にsplitするとxxxx=xxxx, yyy, y=yyyyになる
        # この時点でそれぞれの要素に"="が含まれていることを確認する。
        # 含まれていない場合は追加情報の記述形式が間違っていることを示すエラーメッセージを表示
        try:
            for pair in info.split():
                if "=" not in pair:
                    raise ParseError("Additional info format is 'xxxx=yyyy'.")
            return dict(pair.split('=') for pair in info.split())
        except ValueError as e:
            raise ParseError(e)

    def _parse_zone(self, value: str, role: HubRole) -> tuple[Hub, str]:
        """ starting zoneの情報をパースする

        Args:
            start_hub(str): Mapファイルから読み取ったstart_hubの値

        Returns:
            int: intに変換したnb_dronesの値。

        Raises:
            ParseError: nb_dronesに数字以外が設定されているnb_dronesの値が負の値。
        """
        # ' 'でsplit()しようとすると、追加情報[xxx xxx]もsplitされるので
        # 先に[xxx xxx]情報があるかどうかを調べる
        mandatory_info, _, additional_info = value.partition('[')
        # [xxx xxx]が含まれているの場合はこれをパース
        meta: dict[str, Any] = self._additional_info_parse(
            additional_info.strip(']'))

        kwargs: dict[str, Any] = {}
        if 'zone' in meta:
            kwargs['zone_type'] = meta['zone']
        if 'color' in meta:
            kwargs['color'] = meta['color']
        if 'max_drones' in meta and role == HubRole.HUB:
            # startとendの場合はmax_dronesを無視
            kwargs['max_drones'] = meta['max_drones']
        # 前後の空白を除いたうえで、' 'で分割
        splited_shub = mandatory_info.strip().split()
        if len(splited_shub) != 3:
            raise ParseError(
                    'Please enter it in the following format'
                    ': (start_hub: name 0 0)'
                    )
        try:
            x_coord = int(splited_shub[1])
            y_coord = int(splited_shub[2])
        except ValueError as e:
            raise ParseError(
                    f"coordinates must be integers: "
                    f"'{splited_shub[1]} {splited_shub[2]}'"
                    ) from e
        return (Hub(name=splited_shub[0],
                    coordinates=(x_coord, y_coord),
                    hub_role=role,
                    **kwargs
                    ),
                splited_shub[0])

    def start_parse(self, start_hub: str) -> tuple[Hub, str]:
        """ start zoneの情報をパースする

        Args:
            start_hub(int): Mapファイルから読み取ったstart_hubの値

        Returns:
            Hub: パースした情報から作成した、Hubインスタンス

        Raises:
            ParseError:
            ValidationError:
        """
        return self._parse_zone(start_hub, HubRole.START)

    def end_parse(self, end_hub: str) -> tuple[Hub, str]:
        """ start zoneの情報をパースする

        Args:
            start_hub(int): Mapファイルから読み取ったstart_hubの値

        Returns:
            Hub: パースした情報から作成した、Hubインスタンス

        Raises:
            ParseError:
            ValidationError:
        """
        return self._parse_zone(end_hub, HubRole.END)

    def hub_parse(self, hub: str) -> tuple[Hub, str]:
        """ zoneの情報をパースする

        Args:
            hub(int): Mapファイルから読み取ったhubの値

        Returns:
            Hub: パースした情報から作成した、Hubインスタンス

        Raises:
            ParseError:
            ValidationError:
        """
        return self._parse_zone(hub, HubRole.HUB)

    def connection_parse(self, value: str, hub_names: set[str]) -> Connection:
        # 追加情報があるか確認
        mandatory_info, _, additional_info = value.partition('[')
        # [xxx xxx]が含まれている場合はこれをパース
        meta = self._additional_info_parse(additional_info.strip(']'))

        kwargs: dict[str, Any] = {}
        if 'max_link_capacity' in meta:
            kwargs['max_link_capacity'] = meta['max_link_capacity']
        splited_connection = mandatory_info.strip().split('-')
        if len(splited_connection) != 2:
            raise ParseError(
                    'Please enter it in the following format'
                    ': (connection: hub1-roof1)'
                    )
        # 可変長の形で渡すとmypyが認識してくれないのでアンパック
        hub_a, hub_b = sorted(splited_connection)
        if ((hub_a.strip() not in hub_names) or
                (hub_b.strip() not in hub_names)):
            raise ParseError(
                    'The hub name included in '
                    'this connection has not been defined')
        return Connection(
                connected_hub=(hub_a, hub_b),
                **kwargs
                )

    def _check_first_line(self, key_type: MapKeyType, seen: set[MapKeyType]
                          ) -> None:
        """ 'nb_drones'がファイルの先頭行（コメント除く）に記載されていることを確認する

        Args:
            key_type : コメントを除くファイル先頭行に出てきたMapKeyType
            seen : すでにファイルに出現しているMapKeyType

        Returns:
            None

        Raises:
            ParseError : 'nb_drones'が先頭行でない場合
        """
        if seen:
            raise ParseError(
                    'The "nb_drones" line must be at the beginning of the '
                    'file'
                    )
        return

    def _check_uniqu_keys(self,  key_type: MapKeyType, seen: set[MapKeyType]
                          ) -> None:
        if key_type in seen:
            raise ParseError(
                    f"'{key_type.value}' is defined "
                    "more than once"
                    )
        return

    def main_process(self) -> MapData:
        """関数の概要を1行で簡潔に記述する（サマリー行）。

        ここに必要に応じて、関数の詳細な説明を複数行で記述する。
        セクションの区切りには空行を挟む。

        Args:
            base (float): 累乗される基数（引数の説明）。
            exponent (int, optional): 累乗の指数。デフォルトは 2。

        Returns:
            float: 計算された累乗の結果（戻り値の説明）。

        Raises:
            ValueError: exponent に負の整数が指定された場合（例外の説明）。
        """
        # 重複確認用
        hub_names: set[str] = set()
        conn_names: set[tuple[str, str]] = set()

        with open(self.map_file, 'r') as f:
            seen: set[MapKeyType] = set()
            for line_nb, line in enumerate(f, start=1):
                content = line.partition('#')[0].strip()
                if not content:
                    continue
                key, sep, value = content.partition(':')
                if not sep:
                    raise ParseError(
                            f"{line_nb}: "
                            "The separator in the map file is incorrect")
                key, value = key.strip(), value.strip()
                try:
                    key_type = MapKeyType(key)

                    # 'nb_dronesの場合は先頭行チェック
                    if key_type == MapKeyType.NB_DRONES:
                        self._check_first_line(key_type, seen)

                    # 一度しか出現しないKeyの場合は重複チェック
                    if key_type in UNIQU_KEYS:
                        # 重複した場合は例外をraise
                        self._check_uniqu_keys(key_type, seen)
                        # 例外がraiseされないなら次に進む
                        seen.add(key_type)

                    match key:
                        case MapKeyType.NB_DRONES.value:
                            self.nb_drones = self.nb_drones_parse(value)
                        case (MapKeyType.START_HUB.value
                              | MapKeyType.END_HUB.value
                              | MapKeyType.HUB.value):
                            hub, name = self._parse_zone(
                                    value, ROLE_OF[key_type])
                            if name in hub_names:
                                raise ParseError(f"duplicate hub '{name}'")
                            hub_names.add(name)
                            self.hub_list.append(hub)
                            if key_type == MapKeyType.START_HUB:
                                start_name = name
                            if key_type == MapKeyType.END_HUB:
                                end_name = name
                        case MapKeyType.CONNECTION.value:
                            conn = self.connection_parse(value, hub_names)
                            a, b = conn.connected_hub
                            if conn.connected_hub in conn_names:
                                raise ParseError(
                                        f"duplicate connection '{a}-{b}'")
                            conn_names.add(conn.connected_hub)
                            self.connection_list.append(conn)
                        case _:
                            raise ParseError(
                                    f"{line_nb}: "
                                    "The key name in the map "
                                    "file is incorrect")
                except (ParseError, ValueError) as e:
                    raise ParseError(f"{line_nb}: {e}") from e
        # ループ後にUNIQU_KEYSの中から出現しなかったものをチェック
        missing = UNIQU_KEYS - seen
        if missing:
            raise ParseError(f"Missing required key(s) "
                             f"{missing}"
                             )

        # 最後にMapData Classにデータを詰めてreturn
        return MapData(nb_drones=self.nb_drones,
                       graph_structure=GraphStructure(
                           start_hub=start_name,
                           end_hub=end_name,
                           hub_list=self.hub_list,
                           connection_list=self.connection_list
                           )
                       )
