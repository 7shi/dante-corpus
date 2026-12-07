include ../model.mk

CANTICLES = inferno purgatorio paradiso

all:
	uv run python3 entity.py $(CANTICLES) -m $(MODEL)

bootstrap:
	uv run python3 entity.py $(CANTICLES) --bootstrap --force --index

check:
	uv run python3 entity.py $(CANTICLES) --check

stats:
	uv run python3 entity.py $(CANTICLES) --stats

index:
	uv run python3 entity.py $(CANTICLES) --index

.PHONY: all bootstrap check stats index
