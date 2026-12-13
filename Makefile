PYTHON ?= python3
export PYTHONPATH := src

.PHONY: test examples preview
test:
	$(PYTHON) -m unittest discover -s tests -v
examples:
	$(PYTHON) scripts/run_examples.py
preview:
	$(PYTHON) scripts/make_preview.py
