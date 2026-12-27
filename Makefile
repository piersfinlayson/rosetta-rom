# test and page require MAME and ROSETTA_DUMPS. See README.md.

rom:
	python3 build.py

# Update the copy of the image that is in the repository.
image: rom
	cp build/rosetta_xmas.bin rosetta_xmas.bin

check: rom
	@cmp build/rosetta_xmas.bin rosetta_xmas.bin || \
	    { echo "run make image"; exit 1; }

test: check
	python3 test/run.py
	python3 test/tune.py
	python3 test/drive.py

page: rom
	python3 test/run.py
	python3 test/reads.py
	python3 test/sheet.py gallery.png 7
	python3 tools/page.py

# SITE is a checkout of piersfinlayson/piersfinlayson.github.io.
publish: page
	@test -d "$(SITE)/_posts" || { echo "set SITE to the site's checkout"; exit 1; }
	mkdir -p "$(SITE)/rosetta"
	cp build/explorer.html "$(SITE)/rosetta/index.html"

clean:
	rm -rf build

.PHONY: rom image check test page publish clean
