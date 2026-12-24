import sys
from map_data import MapData
from algorithem import PathFinder
from parser import MapParser, ParseError
from simulation_engine import SimulationEngine, UnreachableError
from reservation_table import ReservationTable


def flyin(map_file: str) -> int:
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
        return 0
    except (ParseError,
            UnreachableError,
            OSError,
            ValueError) as e:
        print(e)
        return 1


def main() -> int:
    if len(sys.argv) != 2:
        print(f"Usage: python3 {sys.argv[0]} <map_file>",
              file=sys.stderr)
        return 1
    return (flyin(sys.argv[1]))


if __name__ == '__main__':
    sys.exit(main())
