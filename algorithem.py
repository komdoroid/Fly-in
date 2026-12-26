import heapq
from map_data import (
        State,
        ZoneType,
        Hub,
        Connection,
        GraphStructure,
        )
from reservation_table import ReservationTable


class PathFinder:
    def __init__(self, graph_structure: GraphStructure) -> None:
        # SimulationEngineを実装して全体のドローンの動きを制御する事
        self.start_hub: str = graph_structure.start_hub
        self.end_hub: str = graph_structure.end_hub

        self.hubs_by_name: dict[str, Hub] = self._build_hubs_by_name(
                graph_structure.hub_list
                )
        self.connections_by_name: dict[tuple[str, str], Connection] = (
                self._build_connections_by_name(
                    graph_structure.connection_list)
                )

        self.adjacency_list: dict[str, list[str]] = (
                self._build_adjacency_list(graph_structure))
        # 各Zoneからゴールまでのコストを記録した変数
        self.dist_to_end: dict[str, int] = self._build_dist_to_end()

    def _build_hubs_by_name(self, hub_list: list[Hub]) -> dict[str, Hub]:
        hubs_by_name: dict[str, Hub] = {}
        for hub in hub_list:
            hubs_by_name[hub.name] = hub

        return hubs_by_name

    def _build_connections_by_name(
            self, connection_list: list[Connection]
            ) -> dict[tuple[str, str], Connection]:
        connections_by_name: dict[tuple[str, str], Connection] = {}
        for connection in connection_list:
            connections_by_name[connection.connected_hub] = connection

        return connections_by_name

    def _build_adjacency_list(
            self,
            gs: GraphStructure
            ) -> dict[str, list[str]]:
        adj_list: dict[str, list[str]] = {}
        for hub in gs.hub_list:
            if hub.zone_type == ZoneType.BLOCKED:
                continue
            adj_list[hub.name] = []
        for connection in gs.connection_list:
            zone1, zone2 = connection.connected_hub
            # 現在のHub.nameが含まれている、かつ、その接続先を取得する
            if (self.hubs_by_name[zone1].zone_type == ZoneType.BLOCKED
                    or self.hubs_by_name[zone2].zone_type == ZoneType.BLOCKED):
                continue
            adj_list[zone1].append(zone2)
            adj_list[zone2].append(zone1)

        return adj_list

    def _build_dist_to_end(self) -> dict[str, int]:
        dist_to_end: dict[str, int] = {self.end_hub: 0}
        queue: list[tuple[int, str]] = [(0, self.end_hub)]

        # GoalがBlockedの場合
        if self.end_hub not in self.adjacency_list:
            return {}

        while queue:
            # Goalから探索を開始することで、ゴールまでの距離が求まる
            cost, zone = heapq.heappop(queue)

            if cost > dist_to_end[zone]:
                continue

            for v in self.adjacency_list[zone]:
                if self.hubs_by_name[zone].zone_type == ZoneType.RESTRICTED:
                    weight = 2
                else:
                    weight = 1
                if v not in dist_to_end or cost + weight < dist_to_end[v]:
                    dist_to_end[v] = cost + weight
                    heapq.heappush(queue, (cost + weight, v))

        return dist_to_end

    def get_start_instance(self) -> Hub:
        return self.hubs_by_name[self.start_hub]

    def get_end_instance(self) -> Hub:
        return self.hubs_by_name[self.end_hub]

    def plan(self, table: ReservationTable) -> None | list[State]:
        graph = self.adjacency_list
        start = self.start_hub

        # 経路復元用：直前のZoneを保持
        prev: dict[State, State] = {}

        # 優先度付きキュー (優先度, コスト, Zone Name)
        queue: list[tuple[int, int, str]] = [(0, 0, start)]

        # 訪問済み確認用
        # ターンが違ったら別状態なので同一Hub、同一ターンのみ重複として削除
        visited: set[State] = set()

        # ゴールに到達可能なグラフであることを確認
        shortest: None | int = self.dist_to_end.get(self.start_hub)
        if shortest is None:
            return None
        max_turn: int = table.last_turn() + shortest

        while queue:
            # 同じコストで到達可能な場合は先に評価したルートが優先される
            # 'priority'が小さい方が優先的に評価される
            cost, priority, zone = heapq.heappop(queue)

            # 訪問済みならスキップ
            if (zone, cost) in visited:
                continue

            # 未訪問だったので、訪問済みリストに追加して次に進む
            visited.add((zone, cost))

            # ゴールなら経路を復元して返す
            if zone == self.end_hub:
                start_to_end: list[State] = [(zone, cost)]
                # 逆順でpathが得られるので、反転する
                while start_to_end[-1] != (self.start_hub, 0):
                    if start_to_end[-1] not in prev:
                        return None
                    start_to_end.append(prev[start_to_end[-1]])
                start_to_end.reverse()
                return start_to_end

            # ターン上限を超えていないことを確認
            # 現状のResarbationTable最大値 + 最短Dijkstraがターン上限
            # これを１ドローン中に超えることはない
            if cost + self.dist_to_end[zone] > max_turn:
                continue

            # 今いるZoneから次の状態への移行を列挙する
            # normal or priorityの場合: 通過するconnectionと移動先Hubのチェック
            # priorityの場合は優先度変数を-1
            # restrictedの場合: 通過するconnectionと2ターン後の移動先Hubのチェック
            for v in graph[zone]:
                next_hub = self.hubs_by_name[v]
                zone_type = next_hub.zone_type
                prio = priority
                # 通過するconnection名を作成
                hub_a, hub_b = sorted((zone, v))
                through_conn = self.connections_by_name[(hub_a, hub_b)]

                if (zone_type == ZoneType.NORMAL
                        or zone_type == ZoneType.PRIORITY):
                    if zone_type == ZoneType.PRIORITY:
                        prio = priority - 1

                    # 次Hubとそこに行くために通過するconnetionのチェック
                    if (table.hub_free(next_hub, cost + 1)
                            and table.link_free(through_conn, cost + 1)):
                        # 移動が可能なのでprev, queueを更新
                        if (v, cost + 1) not in prev:
                            prev[(v, cost + 1)] = (zone, cost)
                        heapq.heappush(queue, (cost + 1, prio, v))

                if zone_type == ZoneType.RESTRICTED:
                    # 次Hubとそこに行くために通過するconnetionのチェック
                    # restrictedは２ターン後に次のHubに移動することに注意
                    if (table.hub_free(next_hub, cost + 2)
                            and table.link_free(through_conn, cost + 1)):
                        # 移動が可能なのでprev, queueを更新
                        if (v, cost + 2) not in prev:
                            prev[(v, cost + 2)] = (zone, cost)
                        heapq.heappush(queue, (cost + 2, prio, v))

            # 待機
            if (table.hub_free(self.hubs_by_name[zone], cost + 1)):
                if (zone, cost + 1) not in prev:
                    prev[(zone, cost + 1)] = (zone, cost)
                heapq.heappush(queue, (cost + 1, priority, zone))
        # queueをすべて確認してGoalたどり着かない
        return None
