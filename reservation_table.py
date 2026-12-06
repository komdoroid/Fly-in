class ReservationTable:
    hub_usage: dict[tuple[str, int], int]    # (hub, turn) -> 台数
    link_usage: dict[tuple[str, int], int]   # (edge, turn) -> 台数

    def hub_free(self, hub: Hub, turn: int) -> bool:
        ...

    def link_free(self, conn: Connection, turn: int) -> bool:
        ...

    def reserve(self) -> None:
        ...
