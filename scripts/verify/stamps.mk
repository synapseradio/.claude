# Decides which test stamps are stale and writes them. scripts/verify/stamps.py
# generates $(STAMPS)/deps.mk and runs this file from the repository root with
# GNU make 4 or later.

STAMPS := .stamps
MODE ?= query

include $(STAMPS)/deps.mk

ifeq ($(MODE),query)
stamp_recipe = $(info $@)
else ifeq ($(MODE),record)
ifndef STARTED
$(error MODE=record needs STARTED, the run's start marker)
endif
stamp_recipe = @mkdir -p '$(@D)' && touch -r '$(STARTED)' '$@'
else
$(error MODE must be query or record, got $(MODE))
endif

$(STAMPS)/%.ok:
	$(stamp_recipe)

.PHONY: query forget
query: $(ALL_STAMPS)
	@:

forget:
	@rm -f -- $(FORGET)
