PYTHON ?= python3

.PHONY: render check validate diagrams package
render:
	$(PYTHON) scripts/render.py
check:
	$(PYTHON) scripts/render.py --check
	$(PYTHON) scripts/validate.py
validate:
	$(PYTHON) scripts/validate.py
diagrams:
	bash scripts/render-diagrams.sh
package:
	git archive --format=zip --output=../openshift-evpn-two-site-gitops.zip HEAD
