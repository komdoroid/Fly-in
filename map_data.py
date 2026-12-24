from pydantic import (BaseModel,
                      Field,
                      model_validator,
                      field_validator,
                      classmethod)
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
    '''
    Hubの情報を保持するデータクラス
    '''
    name: str = Field(max_length=256)
    coordinates: tuple[int, int]
    color: str | None = Field(default=None, max_length=256)
    hub_role: HubRole = HubRole.HUB
    zone_type: ZoneType = ZoneType.NORMAL
    max_drones: int | None = Field(default=1, ge=1)

    @field_validator("name")
    @classmethod
    def check_name(cls, name: str) -> str:
        if '-' in name:
            raise ValueError("Please do not include '-' in 'name'")
        return name


class Connection(BaseModel):
    '''
    Connectionの情報を保持するデータクラス
    '''
    connected_hub: tuple[str, str]
    max_link_capacity: int | None = Field(default=1, ge=1)
    # zoneA-zoneB, zoneB-zoneAのような重複がないことを保証する必要がある


class GraphStructure(BaseModel):
    '''
    MapのGraph構造を保持するデータクラス
    '''
    start_hub: str
    end_hub: str
    hub_list: list[Hub] = Field(min_length=2)
    connection_list: list[Connection] = Field(min_length=1)


class MapData(BaseModel):
    '''
    Mapのデータを保持するデータクラス
    '''
    nb_drones: int = Field(ge=1)
    graph_structure: GraphStructure
