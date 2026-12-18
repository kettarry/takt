.PHONY: ci
ci:
	git diff --cached --check "$$(git hash-object -t tree /dev/null)"
	git ls-files -z | python3 -B check_sources.py
