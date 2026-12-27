# Working in this repository

## Commits

The user commits and pushes, here and in the site's repository. Stage if asked
and supply the message.

## What a change involves

1. Run `make image`. It updates `rosetta_xmas.bin`, which is in the repository.
2. Run `make test`. It requires MAME and `ROSETTA_DUMPS`, described in
   `README.md`.
3. Run `make publish SITE=<path>`, where the path is a checkout of
   `piersfinlayson/piersfinlayson.github.io`. It rebuilds `gallery.png` and
   copies the page to `rosetta/index.html` in that checkout, which is served at
   https://piers.rocks/rosetta/. The page contains the image, its source lines
   and every machine's picture, so any change to `src/` makes it out of date.
4. Tell the user that both repositories have changes to commit.

If `src/header.s` changes, or a routine it jumps to moves, update `VIEWS` in
`tools/page.py`. The addresses there are typed in.

Adding a machine means an entry in `MACHINES` and `ABOUT` in
`test/machines.py`, in `MAPPED` if it isn't at 0-1FFF, and in the table and the
machine count in `README.md` and `tools/page.html`.

A push runs `.github/workflows/ci.yml`, which builds the image on Linux and runs
the tests on macOS.

## Tests

- MAME always runs with `SDL_VIDEODRIVER=dummy`. Without it macOS switches
  Space, even with `-video none`. Use `mame()` in `test/run.py`.
- Blank files stand in only for ROMs the machine doesn't read while the image
  is running. If a chip has to work, add its dump to the machine's `dumps` so
  the test fails without it.
- MAME starts with memory cleared and real machines don't. Initialise every
  variable.

## The image

- It is 8KB and nearly full. `python3 build.py -v` lists the free bytes.
- The first 1KB is all that the Central Data 2650 has and the first 2KB is all
  that the Channel F has, so their code and data are there.
- The bytes in `src/header.s` are each used by several CPUs.

## Documents

- State what is true today. Don't write about future work.
- Don't put home directories or other local paths in a file.
