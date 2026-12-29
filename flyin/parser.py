"""マップファイルの読み込みと検証。"""
from typing import Any
from enum import Enum
from flyin.map_data import (
        HubRole,
        MapData,
        GraphStructure,
        Hub,
        Connection
        )


class ParseError(Exception):
    """マップファイルの内容に誤りがあることを示す例外"""
    ...


class MapKeyType(Enum):
    """マップファイルの行頭に書くキーをまとめたEnum

    Attributes:
        NB_DRONES: ドローンの台数
        START_HUB: スタートのHub
        END_HUB: ゴールのHub
        HUB: 通常のHub
        CONNECTION: Hub同士の接続
    """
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
    """マップファイルを読み込み、検証してMapDataに変換するクラス

    Attributes:
        map_file: マップファイルのパス
        nb_drones: ドローンの台数
        hub_list: 読み込んだHubの一覧
        connection_list: 読み込んだConnectionの一覧
        hub_names: 登録済みのHub名。重複と未定義の確認に使う
        conn_names: 登録済みの接続キー。重複の確認に使う
        start_name: スタートのHub名
        end_name: ゴールのHub名
    """
    def __init__(self, map_file: str) -> None:
        """読み込むファイルを設定し、結果の格納先を初期化する。

        Args:
            map_file(str): マップファイルのパス
        """
        self.map_file: str = map_file
        self.nb_drones: int
        self.hub_list: list[Hub] = []
        self.connection_list: list[Connection] = []
        # 重複確認用
        self.hub_names: set[str] = set()
        self.conn_names: set[tuple[str, str]] = set()
        self.start_name: str
        self.end_name: str

    def _nb_drones_parse(self, nb_drones: str) -> int:
        """nb_dronesの値を整数に変換する。

        Args:
            nb_drones(str): マップファイルから読み取ったnb_dronesの値

        Returns:
            int: ドローンの台数

        Raises:
            ParseError: 数字以外が含まれる場合、または1未満の場合
        """
        if not nb_drones.isdigit():
            raise ParseError("Values must be specified as numbers.")
        if int(nb_drones) < 1:
            raise ParseError("nb_drones must be a positive integer.")
        return int(nb_drones)

    def _check_brackets(self, value: str) -> None:
        """追加情報を囲む括弧が正しいことを確認する。

        括弧がない場合は正常とする。ある場合は、'['と']'が1つずつで、
        末尾が']'であることを確認する。

        Args:
            value(str): キーを除いた1行分の値

        Raises:
            ParseError: 括弧の数や位置が正しくない場合
        """
        if ('[' not in value) and (']' not in value):
            return
        if ((value.count('[') != 1) or
                (value.count(']') != 1) or (not value.endswith(']'))):
            raise ParseError("Metadata must be enclosed in a single '[...]'")

    def _additional_info_parse(self, info: str) -> dict[str, Any]:
        """追加情報をキーと値に分割する。

        Args:
            info(str): 括弧を除いた追加情報('key1=value1 key2=value2'の形式)

        Returns:
            dict[str, Any]: 追加情報の辞書。追加情報がなければ空の辞書。

        Raises:
            ParseError: 'key=value'の形式でない場合
        """
        try:
            for pair in info.split():
                if "=" not in pair:
                    raise ParseError("Additional info format is 'xxxx=yyyy'.")
            return dict(pair.split('=') for pair in info.split())
        except ValueError as e:
            raise ParseError(e)

    def _parse_zone(self, value: str, role: HubRole) -> tuple[Hub, str]:
        """ゾーン定義(start_hub / end_hub / hub)の値をパースする。

        スタートとゴールに指定されたmax_dronesは無視する。

        Args:
            value(str): マップファイルから読み取ったゾーン定義の値
            role(HubRole): Hubの役割

        Returns:
            tuple[Hub, str]: 作成したHubとHub名

        Raises:
            ParseError: 括弧、項目数、座標、追加情報の形式が正しくない場合
            ValidationError: ゾーンの種類や容量などの値が不正な場合
        """
        # 追加情報の[]をチェック
        self._check_brackets(value)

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

    def _connection_parse(self, value: str, hub_names: set[str]) -> Connection:
        """connectionの値をパースする。

        a-bとb-aを同じ接続として扱えるように、Hub名は名前順に並べる。

        Args:
            value(str): マップファイルから読み取ったconnectionの値
            hub_names(set[str]): 定義済みのHub名

        Returns:
            Connection: 作成したConnection

        Raises:
            ParseError: 形式が正しくない場合、または未定義のHub名を含む場合
            ValidationError: 容量の値が不正な場合
        """
        # 追加情報の[]をチェック
        self._check_brackets(value)

        # 追加情報があるか確認
        mandatory_info, _, additional_info = value.partition('[')
        # [xxx xxx]が含まれている場合はこれをパース
        meta = self._additional_info_parse(additional_info.strip(']'))

        kwargs: dict[str, Any] = {}
        if 'max_link_capacity' in meta:
            kwargs['max_link_capacity'] = meta['max_link_capacity']
        splited_connection = [
                name.strip() for name in mandatory_info.strip().split('-')]
        if len(splited_connection) != 2:
            raise ParseError(
                    'Please enter it in the following format'
                    ': (connection: hub1-roof1)'
                    )
        # 可変長の形で渡すとmypyが認識してくれないのでアンパック
        hub_a, hub_b = sorted(splited_connection)
        if ((hub_a not in hub_names) or
                (hub_b not in hub_names)):
            raise ParseError(
                    'The hub name included in '
                    'this connection has not been defined')
        return Connection(
                connected_hub=(hub_a, hub_b),
                **kwargs
                )

    def _check_first_line(self, seen: set[MapKeyType]
                          ) -> None:
        """nb_dronesが先頭行(コメントと空行を除く)にあることを確認する。

        Args:
            seen(set[MapKeyType]): すでに出現した、一度だけ書けるキー

        Raises:
            ParseError: nb_dronesより先に別のキーが出現した場合
        """
        if MapKeyType.NB_DRONES not in seen:
            raise ParseError(
                    'The "nb_drones" line must be at the beginning of the '
                    'file'
                    )
        return

    def _check_uniqu_keys(self,  key_type: MapKeyType, seen: set[MapKeyType]
                          ) -> None:
        """一度だけ書けるキーが重複していないことを確認する。

        Args:
            key_type(MapKeyType): 確認するキー
            seen(set[MapKeyType]): すでに出現した、一度だけ書けるキー

        Raises:
            ParseError: キーがすでに出現している場合
        """
        if key_type in seen:
            raise ParseError(
                    f"'{key_type.value}' is defined "
                    "more than once"
                    )
        return

    def _split_key_value(self, content: str, line_nb: int) -> tuple[str, str]:
        """1行を':'でキーと値に分割し、前後の空白を除く。

        Args:
            content(str): コメントを除いた1行分の文字列
            line_nb(int): エラーメッセージに表示する行番号

        Returns:
            tuple[str, str]: キーと値

        Raises:
            ParseError: ':'が含まれていない場合
        """
        key, sep, value = content.partition(':')
        if not sep:
            raise ParseError(
                    f"{line_nb}: "
                    "The separator in the map file is incorrect")
        return key.strip(), value.strip()

    def _check_missing_keys(self, seen: set[MapKeyType]) -> None:
        """必須のキーがすべて出現したことを確認する。

        Args:
            seen(set[MapKeyType]): 出現した必須のキー

        Raises:
            ParseError: 出現していない必須のキーがある場合
        """
        missing = UNIQU_KEYS - seen
        names = ' '.join(sorted(key.value for key in missing))
        if missing:
            raise ParseError(f"Missing required key(s) : {names}")

    def _register_zone(self, key_type: MapKeyType, hub: Hub, name: str
                       ) -> None:
        """Hubを登録する。スタートとゴールの場合は名前も記録する。

        Args:
            key_type(MapKeyType): ゾーン定義のキー
            hub(Hub): 登録するHub
            name(str): Hub名

        Raises:
            ParseError: 同じ名前のHubが登録済みの場合
        """
        if name in self.hub_names:
            raise ParseError(f"duplicate hub '{name}'")
        self.hub_names.add(name)
        self.hub_list.append(hub)
        if key_type == MapKeyType.START_HUB:
            self.start_name = name
        if key_type == MapKeyType.END_HUB:
            self.end_name = name

    def _process_line(self, key: str, value: str, seen: set[MapKeyType]
                      ) -> None:
        """1行分のキーを確認し、キーに応じて値をパースして登録する。

        Args:
            key(str): 行のキー
            value(str): 行の値
            seen(set[MapKeyType]): すでに出現した、一度だけ書けるキー。
                該当するキーが出現した場合は、ここに追加する

        Raises:
            ParseError: 行の内容や順番が正しくない場合、または重複がある場合
            ValueError: 未知のキーや不正な値が含まれる場合
        """
        key_type = MapKeyType(key)

        # 'nb_dronesが先頭行
        if key_type != MapKeyType.NB_DRONES:
            self._check_first_line(seen)

        # 一度しか出現しないKeyの場合は重複チェック
        if key_type in UNIQU_KEYS:
            # 重複した場合は例外をraise
            self._check_uniqu_keys(key_type, seen)
            seen.add(key_type)

        match key:
            case MapKeyType.NB_DRONES.value:
                self.nb_drones = self._nb_drones_parse(value)
            case (MapKeyType.START_HUB.value
                  | MapKeyType.END_HUB.value
                  | MapKeyType.HUB.value):
                hub, name = self._parse_zone(
                        value, ROLE_OF[key_type])
                self._register_zone(key_type, hub, name)
            case MapKeyType.CONNECTION.value:
                conn = self._connection_parse(value, self.hub_names)
                a, b = conn.connected_hub
                if conn.connected_hub in self.conn_names:
                    raise ParseError(
                            f"duplicate connection '{a}-{b}'")
                self.conn_names.add(conn.connected_hub)
                self.connection_list.append(conn)
            case _:
                raise ParseError(
                        "The key name in the map "
                        "file is incorrect")

    def main_process(self) -> MapData:
        """マップファイルを読み込み、検証してMapDataに変換する。

        Returns:
            MapData: マップファイルの内容

        Raises:
            ParseError: 行の内容に誤りがある場合、または必須のキーがない場合
            ValidationError: Connectionが1つも定義されていない場合
            OSError: ファイルを開けない場合
        """
        with open(self.map_file, 'r') as f:
            seen: set[MapKeyType] = set()
            for line_nb, line in enumerate(f, start=1):
                content = line.partition('#')[0].strip()
                if not content:
                    continue
                key, value = self._split_key_value(content, line_nb)
                try:
                    self._process_line(key, value, seen)
                except (ParseError, ValueError) as e:
                    raise ParseError(f"{line_nb}: {e}") from e
        # ループ後にUNIQU_KEYSの中から出現しなかったものをチェック
        self._check_missing_keys(seen)

        # 最後にMapData Classにデータを詰めてreturn
        return MapData(nb_drones=self.nb_drones,
                       graph_structure=GraphStructure(
                           start_hub=self.start_name,
                           end_hub=self.end_name,
                           hub_list=self.hub_list,
                           connection_list=self.connection_list
                           )
                       )
