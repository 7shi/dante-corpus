include ../model.mk

CANTICLES = inferno purgatorio paradiso
STARTED_AT ?= $(shell date +%s)
export STARTED_AT

.PRECIOUS: %.log

all: case

case:
	uv run case.py $(CANTICLES) -m $(MODEL) --log case.log --started-at $(STARTED_AT)

regen:
	rm -f $(foreach c,$(CANTICLES),$(c)/*.tsv)
	uv run case.py $(CANTICLES) -m $(MODEL) --log case.log --started-at $(STARTED_AT)

check:
	uv run case.py $(CANTICLES) --check

stats:
	uv run case.py $(CANTICLES) --stats

clean:
	uv run case.py $(CANTICLES) --clean

.PHONY: all case regen check stats clean
