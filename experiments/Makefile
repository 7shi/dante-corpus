include ../model.mk
.PHONY: plan draft replay

CANTICLE ?= inferno
OUT ?= tmp/drafts
STAGE ?= all
MAX_CALLS ?= 1000
RUN = cd .. && uv run python -m experiments.generate
ARGS = $(CANTICLE) $(CANTO) --out "$(OUT)" --stage $(STAGE)

# A draft of one canto or several (CANTO=4,14 or 1-5) from the text: grammar, entities, coreference, subjects, possessives. Calls the model.
# What is already answered is not asked again. STAGE=coref goes on from a draft whose grammar was corrected,
# STAGE=subjects (of infinitives and gerunds) and STAGE=possessives (whose suo, loro, nostro and vostro are) from one whose coreference is there.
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
	@test -n "$(CANTO)" || { echo "usage: make draft CANTICLE=inferno CANTO=10 (or 4,14 or 1-5) [MODEL=...] [STAGE=coref|subjects|possessives]"; exit 2; }
