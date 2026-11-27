PY := python

.PHONY: site dist check audit validate

site:
	$(PY) tools/build_site.py

dist:
	$(PY) build_dist.py

check:
	$(PY) tests/smoke.py

audit:
	$(PY) novel/seam_audit.py dist/hippo_150k_colour.glb work/hippo_150000.npz

validate:
	node tools/validate_glb.js dist/*.glb
