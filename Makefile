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
	"$(PYTHON)" -m unittest -b src.study.test_references src.study.test_review src.verify.test_plate_camera src.rear.test_layout src.rear.test_pass3 src.rear.test_pass4 src.rear.test_pass5 src.rear.test_revision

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

# Independent camera study. Requires the saved full study, never regenerates it.
.PHONY: rear
rear: refs
	$(OPEN) $(BASE) $(RUN) src/rear/extract.py
	"$(PYTHON)" -m src.rear.calibrate
	$(OPEN) $(CAMPUS) $(RUN) src/rear/cameras.py
	$(OPEN) build/study/rear/rear.blend $(RUN) src/study/check.py -- --geometry-only
	"$(PYTHON)" -m src.rear.project
	"$(PYTHON)" -m src.rear.challenges
	"$(PYTHON)" -m src.rear.sections
	"$(PYTHON)" -m src.rear.boards

# Phase 1 comparison only. Rebuild and audit the saved copies one at a time.
.PHONY: rear-layout
rear-layout: rear
	"$(PYTHON)" -m src.rear.placements
	@set -e; for key in base A B C; do \
		$(OPEN) build/study/rear/rear.blend $(RUN) src/rear/layout.py -- $$key; \
	done
	"$(PYTHON)" -m src.rear.evidence
	"$(PYTHON)" -m src.rear.drawings
	"$(PYTHON)" -m src.rear.publish

# Pass 3: high northern range architectural shells and supporting terrain.
.PHONY: rear-pass3
rear-pass3:
	@set -e; for variant in refined groundA; do \
		$(OPEN) build/study/rear/rear.blend $(RUN) src/rear/pass3/assemble.py -- $$variant; \
	done
	"$(PYTHON)" -m src.rear.pass3.render_views refined groundA
	"$(PYTHON)" -m src.rear.pass3.drawings refined groundA
	"$(PYTHON)" -m src.rear.pass3.publish

# Pass 4: left approach, road embankments and middle roofs over Pass 3 Refined.
.PHONY: rear-pass4
rear-pass4:
	$(OPEN) build/study/rear/rear.blend $(RUN) src/rear/pass4/assemble.py -- refined
	"$(PYTHON)" -m src.rear.pass4.render_views refined
	"$(PYTHON)" -m src.rear.pass4.drawings refined
	"$(PYTHON)" -m src.rear.pass4.publish

# Pass 5: foreground enclosure, lower descent stair, retaining segments and rock shelves.
.PHONY: rear-pass5
rear-pass5:
	$(OPEN) build/study/rear/rear.blend $(RUN) src/rear/pass5/assemble.py -- refined
	"$(PYTHON)" -m src.rear.pass5.render_views refined
	"$(PYTHON)" -m src.rear.pass5.drawings refined
	"$(PYTHON)" -m src.rear.pass5.publish

# Independent rear massing correction. Keep Pass 5 Refined as a comparison.
.PHONY: rear-revision rear-build
rear-build: refs
	$(OPEN) build/study/rear/rear.blend $(RUN) src/rear/pass5/assemble.py -- revision

rear-revision: rear-build
	$(MAKE) rear-clay
	"$(PYTHON)" -m src.rear.pass5.render_views revision
	"$(PYTHON)" -m src.rear.revision.review

.PHONY: rear-clay
rear-clay:
	$(OPEN) build/study/pass5/revision/pass5.blend $(RUN) src/rear/revision/clay.py
	$(OPEN) build/study/pass5/refined/pass5.blend $(RUN) src/rear/revision/clay.py

# Isolated material copy. Run rear-build first if the revision is missing.
FINISH = build/study/rear_finish/rear_finish.blend
REAR_VIEWS = stair A B lantern terraces middle road walk descent roofs below slates join above
.PHONY: rear-finish rear-finish-build rear-finish-check rear-finish-render rear-finish-review
rear-finish-build: refs
	$(OPEN) build/study/pass5/revision/pass5.blend $(RUN) src/rear/finish.py -- build

rear-finish-check:
	$(OPEN) $(FINISH) $(RUN) src/rear/finish.py -- verify

rear-finish-render:
	$(OPEN) $(FINISH) $(RUN) src/rear/finish.py -- render $(REAR_VIEWS)

rear-finish-review:
	"$(PYTHON)" -m src.rear.finish_review
	$(MAKE) check

rear-finish: rear-finish-build
	$(MAKE) rear-finish-check
	$(MAKE) rear-finish-render
	$(OPEN) $(FINISH) $(RUN) src/study/check.py
	$(MAKE) rear-finish-review

# Plant only the saved material copy. Reopen before checking and rendering.
LANDSCAPE = build/study/rear_landscape/landscape.blend
.PHONY: rear-landscape rear-landscape-review
rear-landscape: refs
	$(OPEN) $(FINISH) $(RUN) src/rear/landscape.py -- build
	$(OPEN) $(LANDSCAPE) $(RUN) src/rear/landscape.py -- verify
	$(OPEN) $(LANDSCAPE) $(RUN) src/rear/landscape.py -- review
	$(OPEN) $(LANDSCAPE) $(RUN) src/study/check.py
	$(MAKE) rear-landscape-review

rear-landscape-review:
	"$(PYTHON)" -m src.rear.landscape_review
	$(MAKE) check
