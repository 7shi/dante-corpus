include ../model.mk
.PHONY: plan draft replay

CANTICLE ?= inferno
OUT ?= tmp/drafts
STAGE ?= all
MAX_CALLS ?= 1000
RUN = cd .. && uv run python -m experiments.generate
ARGS = $(CANTICLE) $(CANTO) --out "$(OUT)" --stage $(STAGE)

# A draft of one canto from its text: grammar, entities, coreference, subjects. Calls the model.
# What is already answered is not asked again. STAGE=coref goes on from a draft whose grammar was corrected,
# STAGE=subjects (of infinitives and gerunds) from one whose coreference is there.
draft: canto
	$(RUN) run $(ARGS) --model "$(MODEL)" --max-calls $(MAX_CALLS)

# The same from the stored answers, without a model.
replay: canto
	$(RUN) replay $(ARGS)

# The questions as they stand, without a model.
plan: canto
	$(RUN) plan $(ARGS)

.PHONY: canto
canto:
	@test -n "$(CANTO)" || { echo "usage: make draft CANTICLE=inferno CANTO=10 [MODEL=...] [STAGE=coref|subjects]"; exit 2; }
