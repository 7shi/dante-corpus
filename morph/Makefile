include ../model.mk

CANTICLES = inferno purgatorio paradiso
STARTED_AT ?= $(shell date +%s)
export STARTED_AT

.PRECIOUS: %.log

all: morph

morph:
	uv run morph.py $(CANTICLES) -m $(MODEL) --log morph.log --started-at $(STARTED_AT)

check:
	uv run morph.py $(CANTICLES) --check --strict

.PHONY: all morph check
