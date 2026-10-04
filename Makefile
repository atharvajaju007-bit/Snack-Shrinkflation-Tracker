PYTHON ?= python3
.PHONY: all test sample-data run eval serve clean
all:
	$(MAKE) -C engine_shrink
	$(MAKE) -C engine_health
test:
	$(MAKE) -C engine_shrink test
	$(MAKE) -C engine_health test
sample-data:
	cd data && $(PYTHON) make_sample_data.py && $(PYTHON) make_history.py && $(PYTHON) validate.py
run: all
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
