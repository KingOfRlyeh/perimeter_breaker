# Word-Code Breaker

A simple A1Z26 cipher solver that combines numeric-word matching with
linear algebra-style constraints.  Supports three modes of encoding:

* **standard** — A=1, B=2, …, Z=26
* **zero**     — A=0, B=1, …, Z=25
* **ascii**    — Uses the character's ASCII code

Dictionaries of words are used to map code sequences back to possible text
solutions.  The solver can enforce algebraic equations between letter values
and can also require that certain sequences of letters form valid words.

## Features

* Load dictionary files (`dictionaries/<language>.txt`) with obscure or puzzle‑specific words.
* Add algebraic constraints such as `A + B = C` or `2*X - Y = 5`.
* Register **word patterns** consisting of variable names; the solver will
  search the dictionary for matching words and propagate values.
* Interactive CLI for experimenting with modes, constraints and lookups.

## Getting Started

1. **Clone the repository** or copy `perimeter_breaker.py` (or `main.py`
   if you prefer that name) into a workspace.
2. Ensure Python 3.8+ is installed.
3. (Optionally) place a word list under `dictionaries/english.txt` (or
   `spanish.txt`, etc.).  One word per line; blank lines and lines starting
   with `#` are ignored.

```bash
# example using Windows launcher
py perimeter_breaker.py
```

Running the script with no arguments executes a sample problem.  The last
line of `main()` in `perimeter_breaker.py` can be uncommented to drop into the
interactive prompt after showing the example.

## Dictionary Files

Dictionary files live in the `dictionaries` folder relative to the script.
Each file should be plain text, one word per line.  Words are case-insensitive
and automatically lowercased.  If no file is found for the requested language,
a tiny built-in fallback set of common short words is used instead.

You can download large word lists from:

* [SCOWL](http://wordlist.aspell.net/)
* [dwyl/english-words](https://github.com/dwyl/english-words)
* Scrabble lists such as ENABLE, TWL06, SOWPODS
* Language-specific repositories (e.g. Spanish, German, etc.)

## Programmatic Usage

```python
# import from whatever file name you are using
from perimeter_breaker import WordCodeBreaker
# from main import WordCodeBreaker  # alternate filename

breaker = WordCodeBreaker()
breaker.initialize(mode="standard", language="english")

# add algebraic constraints
breaker.add_constraint("A + B = C")
breaker.add_constraint("2*X - Y = 5")

# add word patterns (space- or comma-separated variable names)
breaker.solver.add_word_pattern("f,unknown2,unknown3,c,unknown4,b")

# find all assignments satisfying everything
delta = breaker.solve_full()
for assignment in delta:
    print(assignment)

# look up specific code sequences
codes = {1: [1,8,5]}   # THE in standard mode
print(breaker.solve_codes(codes))
```

`solve_codes` ignores algebraic/word constraints; it just finds dictionary
words matching given number sequences.

## Interactive CLI

Launch the script and you’ll see a prompt where you can enter commands
interactively.

```
=== Word-Code Breaker ===
Commands: init, constraint, pattern, solve_all, quit

Cipher mode (standard/zero/ascii) [standard]:
Language (english/spanish/german) [english]:

> constraint
Enter constraint (e.g., 'A + B = C'): A + B = C
✓ Constraint added

> pattern
Enter word pattern (names separated by space/comma): f,unknown2,unknown3,c,unknown4,b
✓ Word pattern added

> solve_all
searching for solutions...
Found 1 solution(s):
  Solution 1: {'a': 1, 'b': 2, 'c': 3, ...}
search complete (0.45s)

> quit
```

* `init` – re-initialize mode/language
* `constraint` – add a linear equation between letter values
* `pattern` – register a word template of variable names
* `solve_all` – find all assignments satisfying constraints and word patterns
* `quit` – exit

## Advanced Notes

* Variables are **case-insensitive letters or identifiers** such as
  `unknown1`.  In algebraic expressions they are replaced with their numeric
  values and Python's `eval()` is used to check equality.
* Word patterns allow you to mix known letters (`a`, `b`, `c`, …) with
  placeholders such as `unknown4`.  When solving, the code searches the
  dictionary for words of the proper length and equates the corresponding
  variables to the letter values.
* Unconstrained letters not mentioned in any equation are only restricted by
  the dictionary words in which they appear; there is no additional domain
  restriction.
* The built-in solving algorithm simply brute-forces the patterns (it
  backtracks over candidate words).  Prior to search the solver now groups
  words by length to avoid unnecessary scanning, but with very large
  dictionaries (tens of thousands of entries) and multiple patterns the search
  can still take a noticeable amount of time, especially when no solution
  exists.  In those cases the program may appear to "hang" while it works.
  You can reduce the dictionary size manually or interrupt the process with
  Ctrl+C.  The example in `main()` prints timing information so you can see
  progress.

## Example Problem

The `main()` function in `perimeter_breaker.py` contains a worked example matching the following
constraint set:

```
b + d + c = 9
c + a + f = 31
f + unknown1 = 37
(f,unknown2,unknown3,c,unknown4,b) forms a valid word
(unknown5,unknown6,unknown7,d,unknown8,a,unknown2,unknown1) forms a valid word
(unknown9,f,b,c,unknown8) forms a valid word
(c,e,e,c,d,unknown4) forms a valid word
```

Run the script to attempt solving the problem and inspect the output.

---

Feel free to adapt or extend this tool for your own puzzle‑solving needs!