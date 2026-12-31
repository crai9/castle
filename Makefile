PYTHON ?= python3

.PHONY: check
check:
	"$(PYTHON)" -B src/z2/check.py
