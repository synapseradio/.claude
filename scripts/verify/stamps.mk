# Decides which test stamps are stale. scripts/verify/stamps.py generates
# $(STAMPS)/deps.mk and runs this file from the repository root with GNU make 4
# or later; it writes and removes the stamps itself.

STAMPS := .stamps

include $(STAMPS)/deps.mk

$(STAMPS)/%.ok:
	$(info $@)

.PHONY: query
query: $(ALL_STAMPS)
	@:
