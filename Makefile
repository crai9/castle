# Host commands use an activated virtual environment or an explicit PYTHON.
PYTHON ?= $(if $(wildcard .venv/bin/python),.venv/bin/python,python3)
BLENDER ?= /Applications/Blender.app/Contents/MacOS/Blender
export BLENDER
BASE = build/castle_greybox.blend
CAMPUS = build/study/campus/castle_study.blend
OPEN = "$(BLENDER)" -b
RUN = --python-exit-code 1 -P
VIEWS = above below wp2 court garden entry wp12 lancets flyers bridge wp3 wp5 wp6 wp7
WORKERS ?= 1
SELECT = $(if $(SOURCE),--source "$(SOURCE)",--layers $(LAYERS))
LAYERS ?= hall court

.PHONY: check refs test plan preview draft base-check study verify review

check: test refs
	"$(PYTHON)" -m src.verify.check_checkpoint
	"$(PYTHON)" -m src.verify.rear_checkpoint check

test:
	"$(PYTHON)" -m unittest -b src.study.test_references src.study.test_review src.verify.test_plate_camera src.verify.test_rear_checkpoint src.verify.test_rear_clean src.rear.test_layout src.rear.test_upper src.rear.test_approach src.rear.test_foreground src.rear.test_geometry src.refinement.test_recipe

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

# Rear assembly is independent of the public campus renders and any previous layout.
REAR_BASE = build/study/rear_campus/castle_study.blend
REAR_SHELL = build/study/pass5/revision/pass5.blend
FINISH = build/study/rear_finish/rear_finish.blend
LANDSCAPE = build/study/rear_landscape/landscape.blend
REAR_VIEWS ?= stair road
.PHONY: rear rear-shell rear-preview rear-verify rear-render rear-review reproduce clean rear-clean

rear-shell: refs base-check
	"$(PYTHON)" -m src.verify.rear_checkpoint begin
	$(OPEN) $(BASE) $(RUN) src/study/build.py -- --name rear_campus --samples 40 --views
	$(OPEN) $(BASE) $(RUN) src/rear/extract.py
	"$(PYTHON)" -m src.rear.calibrate
	$(OPEN) $(REAR_BASE) $(RUN) src/rear/cameras.py
	$(OPEN) build/study/rear/rear.blend $(RUN) src/study/check.py -- --geometry-only
	$(OPEN) build/study/rear/rear.blend $(RUN) src/rear/foreground/assemble.py
	"$(PYTHON)" -m src.rear.foreground.survey

rear: rear-shell
	$(OPEN) $(REAR_SHELL) $(RUN) src/rear/finish.py -- build
	$(OPEN) $(FINISH) $(RUN) src/rear/finish.py -- verify
	$(OPEN) $(FINISH) $(RUN) src/rear/landscape.py -- build
	$(OPEN) $(LANDSCAPE) $(RUN) src/rear/landscape.py -- verify
	"$(PYTHON)" -m src.verify.rear_checkpoint seal

rear-verify:
	$(OPEN) $(FINISH) $(RUN) src/rear/finish.py -- verify
	$(OPEN) $(LANDSCAPE) $(RUN) src/rear/landscape.py -- verify
	"$(PYTHON)" -m src.verify.rear_checkpoint compare

reproduce: check
	$(MAKE) rear
	"$(PYTHON)" -m src.verify.rear_checkpoint compare

rear-preview: refs
	$(OPEN) build/study/rear/rear.blend $(RUN) src/rear/preview.py -- $(REAR_VIEWS)

clean:
	"$(PYTHON)" -m src.verify.clean

# Only an explicit command-line plan ID can enable removal.
export REAR_GROUP ?= all
rear-clean:
ifeq ($(origin REAR_APPLY),command line)
	"$(PYTHON)" -m src.verify.rear_clean --group "$$REAR_GROUP" --apply "$$REAR_APPLY"
else
	"$(PYTHON)" -m src.verify.rear_clean --group "$$REAR_GROUP"
endif

rear-render:
	$(OPEN) $(FINISH) $(RUN) src/rear/finish.py -- render stair A B lantern terraces middle road walk descent roofs below slates join above
	$(OPEN) $(FINISH) $(RUN) src/study/check.py
	$(OPEN) $(LANDSCAPE) $(RUN) src/rear/landscape.py -- review
	$(OPEN) $(LANDSCAPE) $(RUN) src/study/check.py

rear-review:
	"$(PYTHON)" -m src.verify.rear_checkpoint publish
	$(MAKE) check

# Local refinement only. Freeze the baseline before editing, then build, diagnose and review.
REFINE_PHASE ?= diagnose
.PHONY: refine
refine:
	"$(PYTHON)" -m src.refinement.run "$(REFINE_PHASE)" --recipe "$(RECIPE)" $(if $(CANDIDATE),--candidate "$(CANDIDATE)")
