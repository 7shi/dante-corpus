.PHONY: check show

CANTICLE ?= inferno
CANTO_ARG = $(if $(CANTO),-c "$(CANTO)",)
LAYER = cd .. && uv run python coref/layer.py

check:
	$(LAYER) check

show:
	@$(LAYER) show $(CANTICLE) $(CANTO_ARG)
