include ../model.mk

CANTICLES = inferno purgatorio paradiso
STARTED_AT ?= $(shell date +%s)
export STARTED_AT

.PRECIOUS: %.log

all: dep

dep:
	uv run dep.py $(CANTICLES) -m $(MODEL) --log dep.log --started-at $(STARTED_AT)

check:
	uv run dep.py $(CANTICLES) --check --strict

fix-labels:
	uv run dep.py $(CANTICLES) --fix-labels

fix:
	uv run dep.py $(CANTICLES) --fix -m $(MODEL) --log dep-fix.log --started-at $(STARTED_AT)

.PHONY: all dep check fix-labels fix
