include ../model.mk

CANTICLES = inferno purgatorio paradiso
STARTED_AT ?= $(shell date +%s)
export STARTED_AT

.PRECIOUS: %.log

all:
	uv run python3 entity.py $(CANTICLES) -m $(MODEL) --log entity.log --started-at $(STARTED_AT)

bootstrap:
	uv run python3 entity.py $(CANTICLES) --bootstrap --force --index

check:
	uv run python3 entity.py $(CANTICLES) --check --strict

stats:
	uv run python3 entity.py $(CANTICLES) --stats

index:
	uv run python3 entity.py $(CANTICLES) --index

.PHONY: all bootstrap check stats index
