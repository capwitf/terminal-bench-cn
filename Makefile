.PHONY: install lint format test check-tasks oracle dry-run analyze paper clean

PYTHON ?= python3

install:
	uv sync --locked --extra dev

lint:
	ruff check .
	black --check .

format:
	ruff check . --fix
	black .

test:
	$(PYTHON) -m pytest tests

check-tasks:
	$(PYTHON) -m scripts.check_tasks tasks

oracle:
	$(PYTHON) -m scripts.harbor_verify

dry-run:
	$(PYTHON) -m scripts.tbcn run --dry-run --language both --repetitions 5 --seed 20260717

analyze:
	@test -n "$(RUN_DIR)" || (echo "RUN_DIR=results/<run-id> is required" && exit 2)
	$(PYTHON) -m scripts.analysis $(RUN_DIR)/trials.jsonl --out-dir $(RUN_DIR)

paper:
	@test -n "$(RUN_DIR)" || (echo "RUN_DIR=results/<run-id> is required" && exit 2)
	$(PYTHON) -m scripts.check_paper $(RUN_DIR)/summary.json
	cp $(RUN_DIR)/results_table.tex paper/figs/results_table.tex
	cp $(RUN_DIR)/failure_table.tex paper/figs/failure_table.tex
	cp $(RUN_DIR)/results.tex paper/figs/results.tex
	cd paper && pdflatex -interaction=nonstopmode main.tex && bibtex main && pdflatex main.tex && pdflatex main.tex

clean:
	rm -rf logs
	rm -f paper/main.aux paper/main.log paper/main.bbl paper/main.blg paper/main.out paper/main.pdf
