include ../../model.mk
STARTED_AT ?= $(shell date +%s)
export STARTED_AT
.PRECIOUS: %.log
.PHONY: timing-plan timing-run timing-score timing-adjudicate

PASSAGES ?= experiments/petrarch/rvf03.txt experiments/petrarch/rvf04.txt
OUT ?= tmp/petrarch-timing
REPORT ?=
TIMING = cd ../.. && uv run python -m experiments.petrarch.timing_study --passages $(PASSAGES) --out "$(OUT)" --model "$(MODEL)" --started-at $(STARTED_AT)

timing-plan:
	$(TIMING) --dry-run

timing-run:
	@test "$(origin MODEL)" = "command line" && test -n "$(MODEL)" || { echo 'Supply MODEL=provider:model explicitly'; exit 2; }
	$(TIMING)

timing-score:
	$(TIMING) --score-only

timing-adjudicate:
	@test -n "$(REPORT)" || { echo 'Supply REPORT=path/to/timing-*.json'; exit 2; }
	cd ../.. && uv run python -m experiments.petrarch.timing_study --adjudicate "$(REPORT)"
