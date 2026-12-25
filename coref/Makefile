include ../model.mk
.PHONY: ask draft check show

CANTICLE ?= inferno
CANTO_ARG = $(if $(CANTO),-c "$(CANTO)",)
LAYER = cd .. && uv run python coref/layer.py

# Calls the model. What is already answered is not asked again.
ask:
	@test -n "$(CANTO)" || { echo "usage: make ask CANTICLE=inferno CANTO=10 [MODEL=...]"; exit 2; }
	cd .. && uv run python coref/ask.py $(CANTICLE) $(CANTO_ARG) -m "$(MODEL)"

draft:
	$(LAYER) draft $(CANTICLE) $(CANTO_ARG)

check:
	$(LAYER) check

show:
	@$(LAYER) show $(CANTICLE) $(CANTO_ARG)
