import sys
from map_data import MapData
from algorithem import PathFinder
from parser import MapParser, ParseError
from simulation_engine import SimulationEngine, UnreachableError
from reservation_table import ReservationTable


def flyin(map_file: str) -> None:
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
    except (ParseError,
            UnreachableError,
            ValueError) as e:
        print(e)
        return


if __name__ == '__main__':
    flyin(sys.argv[1])
