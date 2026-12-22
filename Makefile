PYTHON ?= python3
HISTORY_FLAGS ?=   # pass --real-only to leave the synthetic demo records out
.PHONY: all test data run eval serve clean
all:
	$(MAKE) -C engine_shrink
	$(MAKE) -C engine_health
test:
	$(MAKE) -C engine_shrink test
	$(MAKE) -C engine_health test
data:
	cd data && $(PYTHON) apply_catalog_fixes.py && $(PYTHON) make_synthetic_evidence.py && $(PYTHON) build_history.py $(HISTORY_FLAGS)
	$(PYTHON) data/validate.py
run: all data
	./engine_shrink/shrink data out/shrink_results.json
	./engine_health/health data out/health_results.json
	$(PYTHON) scripts/publish_web.py
eval:
	$(PYTHON) data/evaluate.py
serve:
	$(PYTHON) -m http.server --directory web
clean:
	$(MAKE) -C engine_shrink clean
	$(MAKE) -C engine_health clean
	rm -f out/*.json
