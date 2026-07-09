.PHONY: build test

install:
	devbox install && \
	devbox run "pip install --upgrade twine build 'psycopg[binary]' && pip install -e ."

build:
	devbox run "python -m build && twine check dist/*"

publish:
	devbox run "python -m twine upload dist/*"

test:
	devbox run "python -m unittest"
