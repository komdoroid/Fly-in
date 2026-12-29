"""ドローン1機の経路と現在地の管理。"""
from flyin.map_data import State


class Drone:
    """ドローン1機の経路と現在地を保持するクラス

    Attributes:
        id: ドローンの識別番号
        place: 現在地。Hub名、または移動中のConnection名
        path: (Hub名, ターン)の列で表した経路
        schedule: 各ターン終了時の位置。添字がターン数に対応する
    """
    def __init__(self,
                 id: int,
                 place: str,
                 path: list[State],) -> None:
        """ドローンを作成し、経路からターンごとの予定を組み立てる。

        Args:
            id(int): ドローンの識別番号
            place(str): 初期位置のHub名
            path(list[State]): (Hub名, ターン)の列で表した経路
        """
        self.id: int = id
        self.place: str = place
        self.path: list[State] = path
        self.schedule: list[str] = self._build_schedule()

    def _build_schedule(self) -> list[str]:
        """経路を、ターンごとの位置のリストに変換する。

        2ターンかかるrestrictedへの移動では、途中の位置として
        '移動元-移動先'の形式のConnection名を入れる。

        Returns:
            list[str]: 各ターン終了時の位置。経路の要素が2つ未満なら空のリスト。
        """
        schedule: list[str] = []
        # len(self.path) - 1まで見るのであらかじめ先頭を格納しておく
        if (not self.path) or (len(self.path) < 2):
            return schedule
        schedule.append(self.path[0][0])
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
