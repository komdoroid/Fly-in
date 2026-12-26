"""マップを表すデータモデルと型の定義。"""
from pydantic import (BaseModel,
                      Field,
                      field_validator,
                      )
from enum import Enum
from typing import TypeAlias


State: TypeAlias = tuple[str, int]
EdgeKey: TypeAlias = tuple[str, str]


class HubRole(Enum):
    '''hubの役割をまとめたEnum

    Attributes:
        HUB: 通常のハブ
        START: スタートポイント
        END: エンドポイント
    '''
    HUB = 'hub'
    START = 'start'
    END = 'end'


class ZoneType(Enum):
    '''Zoneの種類をまとめたEnum

    Attributes:
        NORMAL: 通常のZone
        BLOCKED: 立ち入り禁止Zone
        RESTRICTED: 移動に2ターンかかるZone
        PRIORITY: 優先的に使用されるZone
    '''
    NORMAL = 'normal'
    BLOCKED = 'blocked'
    RESTRICTED = 'restricted'
    PRIORITY = 'priority'


class Hub(BaseModel):
    """Hubの情報を保持するデータクラス

    Attributes:
        name: Hubの名前。'-'は使用できない
        coordinates: Hubの座標(x, y)
        color: 表示に使う色名。指定がなければNone
        hub_role: Hubの役割
        zone_type: Zoneの種類
        max_drones: 同時に滞在できるドローン数の上限
    """
    name: str = Field(max_length=256)
    coordinates: tuple[int, int]
    color: str | None = Field(default=None, max_length=256)
    hub_role: HubRole = HubRole.HUB
    zone_type: ZoneType = ZoneType.NORMAL
    max_drones: int | None = Field(default=1, ge=1)

    @field_validator("name")
    @classmethod
    def check_name(cls, name: str) -> str:
        """Hubの名前に'-'が含まれていないことを確認する。

        Args:
            name(str): Hubの名前

        Returns:
            str: 確認済みの名前

        Raises:
            ValueError: 名前に'-'が含まれている場合
        """
        if '-' in name:
            raise ValueError("Please do not include '-' in 'name'")
        return name


class Connection(BaseModel):
    """Connectionの情報を保持するデータクラス

    Attributes:
        connected_hub: 接続する2つのHub名。名前順に並べて保持する
        max_link_capacity: 同時に通過できるドローン数の上限
    """
    connected_hub: tuple[str, str]
    max_link_capacity: int | None = Field(default=1, ge=1)
    # zoneA-zoneB, zoneB-zoneAのような重複がないことを保証する必要がある


class GraphStructure(BaseModel):
    """MapのGraph構造を保持するデータクラス

    Attributes:
        start_hub: スタートのHub名
        end_hub: ゴールのHub名
        hub_list: スタートとゴールを含むすべてのHub
        connection_list: すべてのConnection
    """
    start_hub: str
    end_hub: str
    hub_list: list[Hub] = Field(min_length=2)
    connection_list: list[Connection] = Field(min_length=1)


class MapData(BaseModel):
    """Mapのデータを保持するデータクラス

    Attributes:
        nb_drones: ドローンの台数
        graph_structure: MapのGraph構造
    """
    nb_drones: int = Field(ge=1)
    graph_structure: GraphStructure
