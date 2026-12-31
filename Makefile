# A building worktree can reuse the primary checkout's host interpreter.
-include build/session.mk
PYTHON ?= $(if $(wildcard .venv/bin/python),.venv/bin/python,python3)
BLENDER ?= /Applications/Blender.app/Contents/MacOS/Blender
export BLENDER
export CASTLE_HOST_PYTHON := $(PYTHON)
BASE = build/castle_greybox.blend
CAMPUS = build/study/campus/castle_study.blend
OPEN = "$(PYTHON)" -m src.blender_queue -b
RUN = --python-exit-code 1 -P
VIEWS = above below wp2 court garden entry wp12 lancets flyers bridge wp3 wp5 wp6 wp7
WORKERS ?= 1
export WORKERS
SELECT = $(if $(SOURCE),--source "$(SOURCE)",--layers $(LAYERS))
LAYERS ?= hall court

.PHONY: check refs refs-complete reference-cameras reference-cameras-portable test plan preview draft base-check study verify review

check: test refs
	"$(PYTHON)" -m src.verify.check_checkpoint
	"$(PYTHON)" -m src.verify.rear_checkpoint check

.PHONY: disk inventory consumers check-receipt sessions session session-check release-session
disk:
	"$(PYTHON)" -m src.storage $(if $(COPY_BYTES),--copies "$(COPY_BYTES)") $(if $(ARRAY_BYTES),--arrays "$(ARRAY_BYTES)") $(if $(FRAME_BYTES),--frames "$(FRAME_BYTES)") $(if $(ARCHIVE_BYTES),--archives "$(ARCHIVE_BYTES)") $(if $(DOWNLOAD_BYTES),--downloads "$(DOWNLOAD_BYTES)")

inventory:
	"$(PYTHON)" -B -m src.receipts --index build/consumers.json

consumers:
	@test -n "$$FILE" || { echo 'Specify FILE=path/to/model.blend'; exit 2; }
	"$(PYTHON)" -B -m src.receipts --file "$$FILE"

check-receipt:
	@test -n "$$RECEIPT" || { echo 'Specify RECEIPT=path/to/provenance/receipt.json'; exit 2; }
	"$(PYTHON)" -B -m src.receipts --verify "$$RECEIPT"

sessions session session-check release-session:
	"$(PYTHON)" -m src.sessions $@ --feature "$$FEATURE" --module "$$MODULE"

test: check-studio
	"$(PYTHON)" -B -m unittest -b src.structure.test_guard src.structure.test_pair
	"$(PYTHON)" -m unittest -b src.refinement.test_remote src.refinement.test_farm
	"$(PYTHON)" -m unittest -b src.verify.test_health src.verify.test_linked_cameras src.verify.test_viewer_links src.verify.test_camera_retention src.verify.test_blend_pack src.test_storage src.test_receipts
	"$(PYTHON)" -B studies/lake/reconstruction/test_restore.py
	"$(PYTHON)" -m unittest -b src.study.test_references src.study.test_review src.verify.test_plate_camera src.verify.test_rear_checkpoint src.verify.test_rear_clean src.rear.test_layout src.rear.test_upper src.rear.test_approach src.rear.test_foreground src.rear.test_geometry src.refinement.test_recipe src.test_sessions

refs:
	"$(PYTHON)" src/study/references.py

refs-complete:
	"$(PYTHON)" src/study/references.py --complete

CAMERA_BASE ?= build/lake/l3d/J/candidate.blend
CAMERA_OUTPUT ?= build/reference-cameras/J-linked.blend
reference-cameras: refs-complete $(CAMERA_BASE)
	"$(PYTHON)" -m src.storage --enforce --label "linked inspection" --copies 10000000
	WORKERS=1 $(OPEN) --factory-startup --disable-autoexec $(RUN) src/verify/linked_cameras.py -- build --source "$(CAMERA_BASE)" --output "$(CAMERA_OUTPUT)"

reference-cameras-portable: refs-complete $(CAMERA_BASE)
	"$(PYTHON)" -m src.storage --enforce --label "packed inspection" --copy "$(CAMERA_BASE)" --copies 150000000
	WORKERS=1 $(OPEN) "$(CAMERA_BASE)" --disable-autoexec $(RUN) src/verify/inspection_cameras.py

plan preview:
	"$(PYTHON)" src/study/jobs.py $(SELECT) --workers $(WORKERS) $(if $(filter plan,$@),--plan)

# Build all layers in isolation without rendering or replacing the full study.
draft: refs
	"$(PYTHON)" -m src.storage --enforce --label "campus draft" --copies 500000000
	$(OPEN) $(BASE) $(RUN) src/study/build.py -- --name draft --views
	$(OPEN) build/study/draft/castle_study.blend $(RUN) src/study/check.py -- --geometry-only

.PHONY: structure check-structure
structure:
	"$(PYTHON)" -B -m src.verify.structure_inputs
	"$(PYTHON)" -B -m src.storage --enforce --label "structural pair" --copies 2200000000
	"$(PYTHON)" -B -m src.structure.packet
	WORKERS=1 CYCLES_DEVICE_TYPE=METAL $(OPEN) --factory-startup --disable-autoexec $(RUN) src/structure/build_pair.py

check-structure:
	"$(PYTHON)" -B -m unittest -b src.structure.test_guard src.structure.test_pair
	"$(PYTHON)" -B -m src.structure.release

base-check:
	$(OPEN) --factory-startup $(RUN) src/verify/layout_sync.py -- --engine CYCLES --skip-renders
	$(OPEN) $(BASE) $(RUN) src/verify/audit_phase1.py
	$(OPEN) $(BASE) $(RUN) src/verify/check_bay_cap.py -- build/qa/without_cap.blend

study: refs base-check
	"$(PYTHON)" -m src.storage --enforce --label "campus" --copies 500000000 --frames 1000000000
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
	"$(PYTHON)" -m src.storage --enforce --label "rear assembly" --copies 3000000000 --arrays 1000000000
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
	"$(PYTHON)" -m src.verify.clean $(if $(filter command line,$(origin CLEAN_APPLY)),--apply "$$CLEAN_APPLY")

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
RENDER_HOST ?= auto
LAKE_MODE ?= clear
.PHONY: refine render-pilot render-status render-away render-home lake-plan lake-review lake-queue refine-queue

render-status render-away render-home:
	"$(PYTHON)" -m src.refinement.routing $(patsubst render-%,%,$@)

lake-plan lake-review lake-queue:
	"$(PYTHON)" -m src.refinement.lake_review $(if $(filter lake-plan,$@),--plan) $(if $(filter lake-queue,$@),--queue) --also "$$ALSO" --host "$(RENDER_HOST)" --mode "$(LAKE_MODE)" --before "$(BEFORE)" --after "$(AFTER)"

render-pilot:
	"$(PYTHON)" -m src.refinement.remote "$(if $(filter auto mac,$(RENDER_HOST)),metal,$(RENDER_HOST))"

refine:
	"$(PYTHON)" -m src.refinement.run "$(REFINE_PHASE)" --recipe "$(RECIPE)" --render-host "$(RENDER_HOST)" $(if $(CANDIDATE),--candidate "$(CANDIDATE)")


refine-queue:
	"$(PYTHON)" -m src.refinement.run review --queue --recipe "$(RECIPE)" --render-host "$(RENDER_HOST)"

FARM_ACTIONS = render-start render-stop render-jobs render-dashboard render-pause render-resume render-recover render-cancel
.PHONY: $(FARM_ACTIONS)
$(FARM_ACTIONS):
	"$(PYTHON)" -m src.refinement.farm $(patsubst render-%,%,$@) --job "$$JOB"

# Offline diagnostics. Keep the original check target and publication gates independent.
.PHONY: health health-study health-mac health-worker check-walk check-r4 check-studies check-checkpoints check-reconstruction check-viewers

health:
	"$(PYTHON)" -B -m src.verify.health host
	"$(PYTHON)" -B -m unittest -b src.verify.test_health src.verify.test_plate_camera

health-study:
	"$(PYTHON)" -B -m src.verify.health study

health-mac:
	"$(PYTHON)" -B -m src.verify.health mac

health-worker:
	"$(PYTHON)" -B -m src.verify.health worker $(if $(RECEIPT),--receipt "$$RECEIPT")

check-walk:
	"$(PYTHON)" -B -m src.verify.walk_evidence

R4_REPORTS ?= build/lake/recon4
check-r4:
	"$(PYTHON)" -B -m src.verify.walk_evidence --reconstruction "$(R4_REPORTS)"

check-studies: test
	"$(PYTHON)" -B -c 'from src.verify.check_checkpoint import links; links()'

check-reconstruction:
	"$(PYTHON)" -B studies/lake/reconstruction/restore.py verify
	"$(PYTHON)" -B studies/lake/reconstruction/restore.py needs . --group studio --hash
	PYTHONPATH="$(CURDIR)" "$(PYTHON)" -B studies/lake/reconstruction/check_study.py --scratch $(if $(PRIVATE_ROOT),--private "$$PRIVATE_ROOT")

check-viewers:
	"$(PYTHON)" -B -m unittest -b src.verify.study_viewers
	"$(PYTHON)" -B -m src.verify.viewer_links check --require-linked --exercise-js

check-checkpoints:
	@status=0; \
	"$(PYTHON)" -B -m src.verify.check_checkpoint || status=1; \
	"$(PYTHON)" -B -m src.verify.rear_checkpoint check || status=1; \
	exit $$status

# The operator's single local workspace and isolated numerical tools. No render or promotion.
.PHONY: studio studio-serve studio-start studio-status studio-restart studio-stop studio-notes check-studio check-studio-http check-tools
studio:
	"$(PYTHON)" -B -m src.studio start

studio-serve studio-start studio-status studio-restart studio-stop studio-notes:
	"$(PYTHON)" -B -m src.studio $(patsubst studio-%,%,$@)

check-studio:
	"$(PYTHON)" -B -m unittest discover -s src/studio -t . -p 'test_*.py'

check-studio-http:
	"$(PYTHON)" -B -m src.studio.check_http

check-tools: check-studio
	"$(PYTHON)" -B -m unittest -b src.incremental.test_store src.scene_archive.test_archive src.visual_score.test_score

.PHONY: scene-inventory incremental check-incremental incremental-preview incremental-derive visual-score
scene-inventory:
	"$(PYTHON)" -B -m src.scene_archive inventory

export REVISIONS ?= Z Z2
incremental:
	"$(PYTHON)" -B -m src.incremental verify $$REVISIONS

check-incremental: incremental
	"$(PYTHON)" -B -m src.incremental.audit $$REVISIONS

incremental-preview:
	WORKERS=1 "$(PYTHON)" -B -m src.incremental preview $$REVISIONS

incremental-derive:
	@test -n "$$REVISION" || { echo "Specify REVISION=name with an existing private recipe"; exit 2; }
	"$(PYTHON)" -B -m src.incremental derive "$$REVISION"

visual-score:
	"$(PYTHON)" -B -m src.visual_score $(if $(SCORE_RUN),--run "$$SCORE_RUN") $(if $(DELTA),--delta "$$DELTA")

.PHONY: check-z2
check-z2:
	"$(PYTHON)" -B -m src.z2.check
