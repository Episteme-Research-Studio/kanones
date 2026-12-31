@AGENTS.md

# Claude Code notes

- Work in small steps: run `pytest -q` after each change, and the crosscheck after any change to a reading.
- Use plan mode for anything touching `normalise.py`, `grammar.py` or `read.py` (dates or measures),
  the two measures tables, or their R files.
