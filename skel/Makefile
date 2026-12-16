include ../model.mk

CANTICLES = inferno purgatorio paradiso
STARTED_AT ?= $(shell date +%s)
export STARTED_AT

.PRECIOUS: %.log

all: skel

skel:
	uv run skel.py $(CANTICLES) -m $(MODEL) --log skel.log --started-at $(STARTED_AT)

check:
	uv run skel.py $(CANTICLES) --check --strict

stats:
	uv run skel.py $(CANTICLES) --stats

repair:
	uv run skel.py $(CANTICLES) --repair

fix:
	uv run skel.py $(CANTICLES) --fix -m $(MODEL) --log skel-fix.log --started-at $(STARTED_AT)

.PHONY: all skel check stats repair fix
