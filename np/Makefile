include ../model.mk

CANTICLES = inferno purgatorio paradiso
STARTED_AT ?= $(shell date +%s)
export STARTED_AT

.PRECIOUS: %.log

all: np

np:
	uv run np.py $(CANTICLES) -m $(MODEL) --log np.log --started-at $(STARTED_AT)

check:
	uv run np.py $(CANTICLES) --check --strict

fix:
	uv run np.py $(CANTICLES) --fix -m $(MODEL) --log np-fix.log --started-at $(STARTED_AT)

.PHONY: all np check fix
