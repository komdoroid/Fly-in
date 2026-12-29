.PHONY: install run visual debug lint lint-strict build clean fclean

VENV = .venv
PYTHON := $(VENV)/bin/python
MAP    ?= maps/hard/01_maze_nightmare.txt

install:
	python3 -m venv $(VENV)
	$(PYTHON) -m pip install -r requirements.txt

run:
	$(PYTHON) Fly-in.py $(MAP)

visual:
	$(PYTHON) Fly-in.py --visual $(MAP)

debug:
	$(PYTHON) -m pdb Fly-in.py $(MAP)

lint:
	$(PYTHON) -m flake8 .
	$(PYTHON) -m mypy . --warn-return-any --warn-unused-ignores \
                --ignore-missing-imports --disallow-untyped-defs \
                --check-untyped-defs

lint-strict:
	$(PYTHON) -m flake8 .
	$(PYTHON) -m mypy . --strict

clean:
	rm -rf __pycache__ flyin/__pycache__ .mypy_cache

fclean: clean
	rm -rf $(VENV)
