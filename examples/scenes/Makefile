include ../../model.mk
STARTED_AT ?= $(shell date +%s)
export STARTED_AT
.PRECIOUS: %.log
.PHONY: titles digest show canto

CANTICLE ?= inferno
RUN = cd ../.. && uv run python -m examples.scenes.$(1) $(CANTICLE) $(CANTO)

# One canto or several (CANTO=1 or 1-10,12). Calls the model. What is already answered is not asked again.
titles digest: canto
	$(call RUN,$@) -m "$(MODEL)" --started-at $(STARTED_AT) --log tmp/examples/$@.log

# What the model would be given for the digest, without a model.
show: canto
	@$(call RUN,digest) --show

canto:
	@test -n "$(CANTO)" || { echo "usage: make titles|digest|show CANTICLE=inferno CANTO=1 (or 4,14 or 1-10,12) [MODEL=...]"; exit 2; }
