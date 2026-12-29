"""Fly-inのエントリーポイント。"""
import sys
from flyin.map_data import GraphStructure, MapData
from flyin.path_finder import PathFinder
from flyin.parser import MapParser, ParseError
from flyin.simulation_engine import SimulationEngine, UnreachableError
from flyin.reservation_table import ReservationTable
from flyin.drone import Drone


def show_visual(graph: GraphStructure, drones: list[Drone]) -> None:
    """ドローンの動きをウィンドウに表示する。

    GUIが使えない環境では、メッセージを標準エラー出力に表示して終わる。

    Args:
        graph(GraphStructure): MapのGraph構造
        drones(list[Drone]): 経路を計画済みのドローンの一覧
    """
    # tkinterがない環境でも通常の実行ができるように、ここでimportする
    try:
        from flyin.visualizer import Visualizer, VisualizerError
    except ImportError as e:
        print(f"Visualizer is not available: {e}", file=sys.stderr)
        return
    # ウィンドウを開いたまま強制終了されても、テキスト出力が残るようにする
    sys.stdout.flush()
    try:
        Visualizer(graph, drones).run()
    except VisualizerError as e:
        print(e, file=sys.stderr)


def flyin(map_file: str, visual: bool = False) -> int:
    """マップを読み込み、シミュレーションを実行する。

    想定されるエラーはここで捕捉し、メッセージを標準出力に表示する。

    Args:
        map_file(str): マップファイルのパス
        visual(bool): Trueなら、出力の後にウィンドウでも動きを表示する

    Returns:
        int: 終了コード。正常終了なら0、エラーなら1。
    """
    parser = MapParser(map_file)
    try:
        map_data: MapData = parser.main_process()
        pf = PathFinder(map_data.graph_structure)

        start_hub = map_data.graph_structure.start_hub
        end_hub = map_data.graph_structure.end_hub
        table = ReservationTable(start_hub, end_hub)
        simulation_engine = SimulationEngine(
                drone_nums=map_data.nb_drones,
                path_finder=pf,
                table=table
                )

        simulation_engine.run_all_turns()
        if visual:
            show_visual(map_data.graph_structure, simulation_engine.drones)
        return 0
    except (ParseError,
            UnreachableError,
            OSError,
            ValueError) as e:
        print(e)
        return 1


def main() -> int:
    """コマンドライン引数を確認し、シミュレーションを開始する。

    Returns:
        int: 終了コード。正常終了なら0、引数の誤りやエラーなら1。
    """
    args = sys.argv[1:]
    visual = '--visual' in args
    if visual:
        args.remove('--visual')
    if len(args) != 1:
        print(f"Usage: python3 {sys.argv[0]} [--visual] <map_file>",
              file=sys.stderr)
        return 1
    return flyin(args[0], visual)


if __name__ == '__main__':
    sys.exit(main())
