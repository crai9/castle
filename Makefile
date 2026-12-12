# Host commands use an activated virtual environment or an explicit PYTHON.
PYTHON ?= $(if $(wildcard .venv/bin/python),.venv/bin/python,python3)
BLENDER ?= /Applications/Blender.app/Contents/MacOS/Blender
export BLENDER
BASE = build/castle_greybox.blend
CAMPUS = build/study/campus/castle_study.blend
OPEN = "$(BLENDER)" -b
RUN = --python-exit-code 1 -P
VIEWS = above below wp2 court garden entry wp12 lancets flyers bridge wp3 wp5 wp6 wp7
WORKERS ?= 2
SELECT = $(if $(SOURCE),--source "$(SOURCE)",--layers $(LAYERS))
LAYERS ?= hall court

.PHONY: check refs test plan preview draft base-check study verify review

check: test refs
	"$(PYTHON)" -m src.verify.check_checkpoint

test:
	"$(PYTHON)" -m unittest -b src.study.test_references src.study.test_review src.verify.test_plate_camera

refs:
	"$(PYTHON)" src/study/references.py

plan preview:
	"$(PYTHON)" src/study/jobs.py $(SELECT) --workers $(WORKERS) $(if $(filter plan,$@),--plan)

# Build all layers in isolation without rendering or replacing the full study.
draft: refs
	$(OPEN) $(BASE) $(RUN) src/study/build.py -- --name draft --views
	$(OPEN) build/study/draft/castle_study.blend $(RUN) src/study/check.py -- --geometry-only

base-check:
	$(OPEN) --factory-startup $(RUN) src/verify/layout_sync.py -- --engine CYCLES --skip-renders
	$(OPEN) $(BASE) $(RUN) src/verify/audit_phase1.py
	$(OPEN) $(BASE) $(RUN) src/verify/check_bay_cap.py -- build/qa/without_cap.blend

study: refs base-check
	$(OPEN) $(BASE) $(RUN) src/study/build.py -- --name campus --samples 40 --views $(VIEWS)
	$(MAKE) verify

verify:
	$(OPEN) $(CAMPUS) $(RUN) src/study/check.py

# Only this target updates the public viewer files.
review:
	"$(PYTHON)" src/study/review.py
	$(MAKE) check
