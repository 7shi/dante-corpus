include ../../model.mk
STARTED_AT ?= $(shell date +%s)
export STARTED_AT
.PRECIOUS: %.log
.PHONY: help build show

CANTICLE ?= all
CANTO ?= all
RUN = cd ../.. && uv run python -m examples.digests $(CANTICLE) $(CANTO)

help:
	@echo "usage: make build|show [CANTICLE=all|inferno,purgatorio] [CANTO=all|1-10,12] [MODEL=...]"

# Default: CANTICLE=all CANTO=all. What is already answered is not asked again.
build:
	$(RUN) -m "$(MODEL)" --started-at $(STARTED_AT) --log tmp/examples/digests.log

# What the model would be given, without a model.
show:
	@$(RUN) --show
