*This project has been created as part of the 42 curriculum by kkomurat.*

# Fly-in

## Description

Fly-in is a route-planning simulator that moves a fleet of drones from a start zone to an end zone in as few turns as possible.

A map is given as a graph made of zones (hubs) and the bidirectional connections between them. Zones and connections limit how many drones can use them at the same time, and the movement cost depends on the zone type. The program plans the movement of every drone within these constraints and prints each turn to the terminal in color.

| Zone type | Movement cost | Description |
| --- | --- | --- |
| `normal` | 1 turn | Standard zone (default) |
| `priority` | 1 turn | Preferred when the number of turns is the same |
| `restricted` | 2 turns | The drone is on the connection for the first turn and arrives on the second |
| `blocked` | No entry | Cannot be part of a route |

No graph library is used: the search algorithm is implemented from scratch.

## Instructions

### Requirements

- Python 3.10 or later
- `venv` and `pip` (used by `make install`)
- `tkinter` (only for the graphical view; included with most Python installations, or available as `python3-tk` on Debian and Ubuntu)

The dependencies are listed in `requirements.txt`. `make install` installs them in the `.venv` virtual environment.

### Installation and execution

```sh
make install
make run
```

By default, `make run` uses `maps/easy/01_linear_path.txt`. Set `MAP` to use another map:

```sh
make run MAP=maps/hard/01_maze_nightmare.txt
```

To also watch the drones move in a window, use `make visual`:

```sh
make visual MAP=maps/hard/01_maze_nightmare.txt
```

You can also run the program without the Makefile. It takes one map file as its argument, and `--visual` opens the graphical view:

```sh
.venv/bin/python Fly-in.py maps/easy/01_linear_path.txt
.venv/bin/python Fly-in.py --visual maps/easy/01_linear_path.txt
```

### Makefile rules

| Command | Action |
| --- | --- |
| `make install` | Create the `.venv` virtual environment and install the dependencies |
| `make run` | Run the program (choose a map with `MAP=`) |
| `make visual` | Run the program and open the graphical view (choose a map with `MAP=`) |
| `make debug` | Run the program in `pdb` (choose a map with `MAP=`) |
| `make lint` | Run `flake8` and `mypy` |
| `make lint-strict` | Run `flake8` and `mypy --strict` |
| `make clean` | Remove caches and other temporary files |
| `make fclean` | Run `clean` and also remove `.venv` |

### Map file format

```text
# Comment
nb_drones: 5
start_hub: hub 0 0 [color=green]
end_hub: goal 10 10 [color=yellow]
hub: roof1 3 4 [zone=restricted color=red]
hub: corridorA 4 3 [zone=priority max_drones=2]
connection: hub-roof1
connection: hub-corridorA [max_link_capacity=2]
```

- `nb_drones` must be the first line, not counting comments and blank lines.
- The metadata in `[...]` is optional. `max_drones` and `max_link_capacity` default to 1.
- The start and end zones have no capacity limit, so `max_drones` is ignored there.
- Zone names cannot contain `-` or spaces.

If the file is malformed or no route reaches the end zone, the program prints a message and exits.

## Usage example

Input (`maps/easy/01_linear_path.txt`):

```text
nb_drones: 2

start_hub: start 0 0 [color=green]
hub: waypoint1 1 0 [color=blue]
hub: waypoint2 2 0 [color=blue]
end_hub: goal 3 0 [color=red]

connection: start-waypoint1
connection: waypoint1-waypoint2
connection: waypoint2-goal
```

Expected output (shown in color in the terminal):

```text
D1-waypoint1
D1-waypoint2 D2-waypoint1
D1-goal D2-waypoint2
D2-goal
```

Each line is one turn and lists only the drones that moved during that turn.

- `D<ID>-<zone>`: the drone arrived in a zone
- `D<ID>-<from>-<to>`: the drone is on the connection to a `restricted` zone

## Algorithm and implementation strategy

### Overview

The program uses prioritized planning: it plans the drones one at a time and records each chosen route in a reservation table.

1. Read and validate the map.
2. Compute the minimum number of turns from each zone to the end zone.
3. Search for a route for one drone, checking the reservation table for free capacity.
4. Record the route in the reservation table and move on to the next drone.
5. Once every drone has a route, print the movements turn by turn.

Drones planned later avoid places that are already full by taking another route or waiting. This one mechanism spreads drones across routes, handles waiting and prevents conflicts.

### Searching through time

The search is Dijkstra's algorithm, where each state is a `(zone, turn)` pair. From each state, it tries these actions:

| Action | Arrival | Capacity checked |
| --- | --- | --- |
| Wait | 1 turn later | The current zone, 1 turn later |
| Move to `normal` / `priority` | 1 turn later | The connection and the destination, 1 turn later |
| Move to `restricted` | 2 turns later | The connection 1 turn later, and the destination 2 turns later |

- **Priority:** the heap is ordered by (turns, priority value). Each `priority` zone on a route lowers its priority value by 1, so among routes with the same number of turns, those are evaluated first.
- **No waiting on connections:** before a drone leaves for a `restricted` zone, the search checks that the zone will have room 2 turns later. A drone therefore never gets stuck on a connection.
- **Reusing freed capacity:** zone usage is counted at the end of each turn, so a drone can enter a space that another drone leaves during the same turn.

### Bounding the search

A drone can wait any number of times, so the search needs a limit to be sure to end. The limit is the last reserved turn plus the minimum number of turns from start to end. A state is not expanded if its current turn plus its minimum number of turns to the end exceeds this limit. These minimum values are computed once and reused for every drone. They also reveal, before the search begins, whether the end zone cannot be reached from the start.

### Complexity

Let V be the number of zones, E the number of connections, T the turn limit and N the number of drones.

- **Time:** O((V + E) · T · log(V · T)) per drone, multiplied by N for the whole fleet
- **Memory:** O((V + E) · T) for one search, O((V + E) · T) for the reservation table and O(N · T) for all the routes

### Limitations

Routes already planned are never changed afterwards, so the result is not guaranteed to be optimal on every map. On the provided maps, it matches the optimum given in the subject:

| Map | Drones | Result (turns) | Optimum (turns) |
| --- | ---: | ---: | ---: |
| easy/01_linear_path | 2 | 4 | 4 |
| easy/02_simple_fork | 4 | 4 | 4 |
| easy/03_basic_capacity | 4 | 4 | 4 |
| medium/01_dead_end_trap | 5 | 8 | 8 |
| medium/02_circular_loop | 6 | 10 | 10 |
| medium/03_priority_puzzle | 5 | 6 | 6 |
| hard/01_maze_nightmare | 8 | 13 | 13 |
| hard/02_capacity_hell | 12 | 16 | 16 |
| hard/03_ultimate_challenge | 15 | 26 | 26 |
| challenger/01_the_impossible_dream | 25 | 43 | 43 |

### File structure

`Fly-in.py` is the entry point, and the modules it uses are in the `flyin/` package.

| File | Role |
| --- | --- |
| `Fly-in.py` | Entry point: connects the components and prints errors |
| `flyin/parser.py` | Reads and validates map files (`MapParser`) |
| `flyin/map_data.py` | Data models for zones, connections and the map (pydantic) |
| `flyin/path_finder.py` | Route search (`PathFinder`) |
| `flyin/reservation_table.py` | Zone and connection reservations (`ReservationTable`) |
| `flyin/simulation_engine.py` | Turn progression and output (`SimulationEngine`, `Drone`, `ColorFormatter`) |
| `flyin/visualizer.py` | Optional graphical view (`Visualizer`) |
| `maps/` | Maps provided with the subject |

## Visual representation

### Colored terminal output

When a drone arrives in a zone, its entry is printed in the `color` that the map gives to that zone. A zone always has the same color, which makes it easier to see how far each drone has gone and where traffic builds up.

- Basic colors use the standard ANSI codes. Others, such as `orange` and `purple`, use 256-color codes.
- `black` is shown as gray so that it stays readable on a black background.
- Zones with no color or an unsupported one (such as `rainbow`) are printed without color.
- Drones on a connection are also printed without color, which sets them apart from arrivals in colored zones.

### Graphical view

With `--visual`, the program prints the usual output and then opens a `tkinter` window that animates the same simulation. Seeing the whole map at once makes it easier to follow how drones split across routes, wait and avoid each other. Stepping back and forth helps when examining a particular turn.

- Zones are drawn at their map coordinates in their own color. A gold ring marks `priority`, a dashed red ring marks `restricted` and an X marks `blocked`.
- The number below a zone shows how many drones are there and its capacity, such as `2/3`. The start and end zones have no limit, so only the count is shown.
- Thicker lines are connections with a higher capacity.
- A drone moving to a `restricted` zone is halfway along the connection at the end of its first turn.
- The top of the window shows the current turn, the number of delivered drones and the movements of that turn.
- Zone names are hidden when the map is too crowded. Hover over a zone to see its name, type and capacity.

| Action | Button | Key |
| --- | --- | --- |
| Play / pause | `Play` / `Pause` | Space |
| Next turn | `Next >` | Right arrow |
| Previous turn | `< Prev` | Left arrow |
| Back to the start | `Reset` | Home |
| Close the window | | Esc |

A slider sets the playback speed. If `tkinter` or a display is not available, the program prints a message and the terminal output still works.

## Resources

### References

- D. Silver, "Cooperative Pathfinding" (2005): multi-agent route planning with a reservation table
- [Python `heapq`](https://docs.python.org/3/library/heapq.html)
- [Pydantic](https://docs.pydantic.dev/)
- [Python `tkinter`](https://docs.python.org/3/library/tkinter.html)
- [ANSI escape code](https://en.wikipedia.org/wiki/ANSI_escape_code)

### Use of AI

Claude Code was used for the following tasks:

- **Design discussions:** the approach to the reservation table and the search through time, including pseudocode
- **Display colors:** a proposed color code table for `ColorFormatter`
- **Checks:** running the provided maps and looking for constraint violations
- **Project structure:** suggesting the `flyin/` package layout
- **Graphical view:** choosing the library and writing `flyin/visualizer.py`, along with the `--visual` option and the `make visual` rule
- **Documentation:** writing the docstrings, drafting this README and translating it into English

The graphical view and the docstrings were written directly by Claude Code at the author's request. For the rest of the code, the author reviewed the AI's suggestions and integrated them.
