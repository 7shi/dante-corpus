include ../../model.mk
STARTED_AT ?= $(shell date +%s)
export STARTED_AT
.PRECIOUS: %.log
.PHONY: plan run

PASSAGE ?= paradiso 20 105
GUIDE ?= tools/review/EXAMPLE.md
LOG ?= tmp/reviews/run.log
REVIEW = cd ../.. && uv run python -m tools.review.driver $(PASSAGE) --guide "$(GUIDE)" -m "$(MODEL)" --started-at $(STARTED_AT) --log "$(LOG)"

plan:
	$(REVIEW) --dry-run

run:
	$(REVIEW)
