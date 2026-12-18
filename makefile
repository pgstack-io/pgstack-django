.PHONY: install build publish test

install:
	devbox install && \
	devbox run "python -m pip install --upgrade twine build 'psycopg[binary]' && python -m pip install -e ."

build:
	rm -rf -- build dist src/bemi_django.egg-info
	devbox run "python -m build && twine check dist/*"

publish: build
	devbox run "python -m twine upload dist/*"

test:
	devbox run "python -m unittest"
