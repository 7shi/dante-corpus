CANTICLES = inferno purgatorio paradiso

all: split quotes

download:
	$(MAKE) -C src download

split:
	$(MAKE) -C src split

quotes:
	$(MAKE) -C quotes

check:
	uv run dante-corpus check

clean:
	$(MAKE) -C src clean
	$(MAKE) -C quotes clean

.PHONY: all download split quotes check clean
