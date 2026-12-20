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

.PHONY: experiment-plan experiment experiment-score
SUITE ?= pilot
COUNT ?= 4
OUT ?= tmp/review-experiment
EXPERIMENT = cd ../.. && uv run python -m tools.review.experiment --suite $(SUITE) --count $(COUNT) --out "$(OUT)" --model "$(MODEL)" --started-at $(STARTED_AT)

experiment-plan:
	$(EXPERIMENT) --dry-run

experiment:
	@test "$(origin MODEL)" = "command line" && test -n "$(MODEL)" || { echo 'Supply MODEL=provider:model explicitly'; exit 2; }
	$(EXPERIMENT)

experiment-score:
	$(EXPERIMENT) --score-only
