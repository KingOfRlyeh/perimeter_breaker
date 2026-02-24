#!/usr/bin/env python3
"""
Word-Code Breaker: A1Z26 cipher solver with linear algebra constraints.
Supports standard (1-26), zero-based (0-25), and ASCII encoding systems.

Dictionaries are loaded from ``dictionaries/{language}.txt`` files when
available; each file should contain one word per line.  This allows users to
supply their own word lists (including obscure words) without modifying the
code.  If no external file is found, a small built-in word set is used as a
fallback.
"""

import sys
from typing import List, Set, Dict, Tuple, Optional
import re
import itertools


class A1Z26Cipher:
    """Handles A1Z26 encoding/decoding with multiple modes."""
    
    def __init__(self, mode: str = "standard", language: str = "english"):
        """
        Initialize cipher.
        
        Args:
            mode: 'standard' (A=1-Z=26), 'zero' (A=0-Z=25), 'ascii' (ASCII values)
            language: language for dictionary ('english', 'spanish', 'german', etc.)
        """
        self.mode = mode.lower()
        self.language = language.lower()
        # will be set by _load_dictionary if a file is used
        self.dictionary_path: Optional[str] = None
        self.dictionary = self._load_dictionary()
        
        if self.mode not in ["standard", "zero", "ascii"]:
            raise ValueError(f"Unknown mode: {mode}")
    
    def _load_dictionary(self) -> Set[str]:
        """Load word list for the specified language.

        This method first attempts to read a plain text word list from the
        ``dictionaries/{language}.txt`` file relative to the package root.  The
        file should contain one word per line; empty lines and lines starting
        with ``#`` are ignored.  If the file cannot be found or read, a small
        built-in default set of common words is returned instead.

        Using external files allows users to supply their own (possibly
        obscure) wordlists without changing the code.
        """
        import os

        lang = self.language.lower()
        base_dir = os.path.dirname(__file__)
        dict_path = os.path.join(base_dir, "dictionaries", f"{lang}.txt")

        words: Set[str] = set()
        try:
            with open(dict_path, encoding="utf-8") as fp:
                for line in fp:
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    words.add(line.lower())
            if words:
                # keep track of where we loaded from for informational output
                self.dictionary_path = dict_path
                return words
        except FileNotFoundError:
            # fall through to defaults
            pass
        except Exception:
            # we don't want dictionary loading to crash the program
            pass

        # Fallback built-in dictionaries
        dictionaries = {
            "english": {
                "the", "and", "for", "are", "but", "not", "you", "all", "can",
                "her", "was", "one", "our", "out", "day", "get", "has", "him",
                "his", "how", "its", "may", "now", "old", "see", "two", "way",
                "who", "boy", "did", "its", "let", "put", "say", "she", "too",
                "use", "abc", "bad", "cat", "dog", "egg", "fix", "gas", "hot",
                "ice", "job", "key", "leg", "map", "net", "box", "pen", "red",
                "sun", "tax", "van", "wet", "yes", "zoo"
            },
            "spanish": {
                "el", "la", "de", "que", "y", "a", "en", "un", "ser", "se",
                "no", "haber", "por", "con", "su", "para", "es", "uno", "son",
                "tiene", "me", "ya", "o", "este", "sí", "porque", "esta", "son",
                "fue", "han", "ese", "están", "estaba", "estamos", "algunos",
                "algo", "nosotros", "mi", "mis", "tú", "te", "ti", "tu", "tus"
            },
            "german": {
                "die", "und", "in", "den", "von", "zu", "das", "mit", "sich",
                "des", "auf", "für", "ist", "im", "dem", "nicht", "ein", "als",
                "auch", "es", "an", "werden", "aus", "er", "hat", "dass", "sie",
                "nach", "wird", "bei", "einer", "um", "am", "sind", "noch", "wie",
                "einem", "über", "einen", "so", "zum", "war", "haben", "nur",
                "oder", "aber", "vor", "zur", "bis", "mehr", "durch", "man"
            }
        }
        return dictionaries.get(self.language, dictionaries["english"])
    
    def encode_char(self, char: str) -> int:
        """Convert character to numeric value based on mode."""
        if not char.isalpha():
            return None
        
        char = char.upper()
        
        if self.mode == "standard":
            return ord(char) - ord('A') + 1  # A=1, Z=26
        elif self.mode == "zero":
            return ord(char) - ord('A')  # A=0, Z=25
        elif self.mode == "ascii":
            return ord(char)  # ASCII value
    
    def decode_char(self, value: int) -> Optional[str]:
        """Convert numeric value to character based on mode."""
        try:
            if self.mode == "standard":
                if 1 <= value <= 26:
                    return chr(ord('A') + value - 1)
            elif self.mode == "zero":
                if 0 <= value <= 25:
                    return chr(ord('A') + value)
            elif self.mode == "ascii":
                if 65 <= value <= 90 or 97 <= value <= 122:
                    return chr(value)
        except:
            pass
        return None
    
    def encode_word(self, word: str) -> List[int]:
        """Convert word to numeric sequence."""
        return [self.encode_char(c) for c in word if c.isalpha()]
    
    def decode_sequence(self, sequence: List[int]) -> Optional[str]:
        """Convert numeric sequence to word."""
        chars = [self.decode_char(v) for v in sequence]
        if None in chars:
            return None
        return ''.join(chars).lower()
    
    def find_matching_words(self, code_sequence: List[int]) -> List[str]:
        """Find dictionary words matching the code sequence length."""
        matches = []
        for word in self.dictionary:
            if len(word) == len(code_sequence):
                encoded = self.encode_word(word)
                if encoded == code_sequence:
                    matches.append(word)
        return matches


class ConstraintSolver:
    """Solves linear algebra-style constraints on letter relationships."""
    
    def __init__(self, cipher: A1Z26Cipher):
        self.cipher = cipher
        self.constraints: List[Tuple] = []
        # word patterns are lists of variable names; each pattern must
        # correspond to a real dictionary word of the same length
        self.word_patterns: List[List[str]] = []
    
    def add_constraint(self, constraint_str: str) -> bool:
        """
        Add a constraint in the form: "A + B = C", "2*X - Y = 5", "unknown1 + b = 10", etc.
        Variables can be single letters (A-Z) or multi-character names (e.g. unknown1, X, foo_bar).
        Any arithmetic expression is allowed on each side of the = sign.
        
        Args:
            constraint_str: Mathematical constraint string with format "expr = expr"
            
        Returns:
            True if constraint was parsed successfully
        """
        try:
            # Simple parser for constraints like "A + B = C" or "2*A - B = 5"
            if '=' not in constraint_str:
                return False
            
            left, right = constraint_str.split('=')
            left = left.strip()
            right = right.strip()
            
            # Store constraint for later solving
            self.constraints.append((left.strip(), right.strip()))
            return True
        except:
            return False
    
    def evaluate_constraint(self, constraint: Tuple[str, str], 
                          letter_values: Dict[str, int]) -> bool:
        """
        Evaluate if a constraint is satisfied by given letter values.
        
        Args:
            constraint: Tuple of (left_expr, right_expr)
            letter_values: Dict mapping variable names to their numeric values
            
        Returns:
            True if constraint is satisfied
        """
        try:
            left, right = constraint
            
            # Replace variables with their values. Sort by length (longest first)
            # to avoid substring issues (e.g., replace 'unknown1' before 'unknown').
            left_expr = left
            right_expr = right
            
            # sort by length descending so longer variable names are replaced first
            sorted_vars = sorted(letter_values.items(), key=lambda x: len(x[0]), reverse=True)
            for var_name, value in sorted_vars:
                left_expr = left_expr.replace(var_name, f"({value})")
                right_expr = right_expr.replace(var_name, f"({value})")
            
            # Safely evaluate expressions
            left_result = eval(left_expr)
            right_result = eval(right_expr)
            
            return left_result == right_result
        except:
            return False

    def add_word_pattern(self, pattern_str: str) -> bool:
        """
        Add a word‑pattern constraint.

        The string may contain names separated by spaces or commas; for
        example "f,unknown2,unknown3,c,unknown4,b" or
        "unknown5 unknown6 unknown7 d unknown8 a unknown2 unknown1".
        Tokens are arbitrary alphanumeric/underscore sequences.

        Returns True if at least one token was extracted.
        """
        tokens = re.findall(r"[A-Za-z0-9_]+", pattern_str)
        if not tokens:
            return False
        self.word_patterns.append(tokens)
        return True

    def _check_equations(self, letter_values: Dict[str,int]) -> bool:
        """Evaluate only the algebraic constraints; used by the solver."""
        for constraint in self.constraints:
            if not self.evaluate_constraint(constraint, letter_values):
                return False
        return True

    def solve(self) -> List[Dict[str,int]]:
        """
        Back‑tracking search for assignments that satisfy both the linear
        constraints *and* the word patterns.  Each solution is a dict
        mapping variable names → numeric values.
        """
        solutions: List[Dict[str,int]] = []

        # precompute candidate words grouped by length to avoid iterating the
        # entire dictionary every recursion level.  this can drastically speed
        # up large-wordlist searches when patterns have varying lengths.
        candidates_by_length: Dict[int, List[str]] = {}
        for pat in self.word_patterns:
            l = len(pat)
            if l not in candidates_by_length:
                candidates_by_length[l] = [w for w in self.cipher.dictionary if len(w) == l]

        def backtrack(i: int, assignment: Dict[str,int]):
            if i == len(self.word_patterns):
                if self._check_equations(assignment):
                    solutions.append(assignment.copy())
                return

            pattern = self.word_patterns[i]
            length = len(pattern)
            words_to_try = candidates_by_length.get(length, [])
            for word in words_to_try:
                a = assignment.copy()
                ok = True
                for var, ch in zip(pattern, word):
                    val = self.cipher.encode_char(ch)
                    if var in a:
                        if a[var] != val:
                            ok = False
                            break
                    else:
                        a[var] = val
                if not ok:
                    continue
                backtrack(i + 1, a)

        backtrack(0, {})
        return solutions
    
    def check_solution(self, words: Dict[int, str]) -> bool:
        """
        Check if decoded words satisfy all constraints.
        
        Args:
            words: Dict mapping position to decoded word
            
        Returns:
            True if all constraints satisfied
        """
        # Build letter-to-value mapping from decoded words
        letter_values = {}
        for word in words.values():
            for i, char in enumerate(word):
                if char.isalpha():
                    value = self.cipher.encode_char(char)
                    if char.upper() in letter_values:
                        if letter_values[char.upper()] != value:
                            return False  # Conflict
                    letter_values[char.upper()] = value
        
        # Check all constraints
        for constraint in self.constraints:
            if not self.evaluate_constraint(constraint, letter_values):
                return False
        
        return True


class WordCodeBreaker:
    """Main solver for word-code breaking."""
    
    def __init__(self):
        self.cipher: Optional[A1Z26Cipher] = None
        self.solver: Optional[ConstraintSolver] = None
    
    def initialize(self, mode: str = "standard", language: str = "english"):
        """Initialize cipher and constraint solver."""
        self.cipher = A1Z26Cipher(mode, language)
        self.solver = ConstraintSolver(self.cipher)
        info = f"Initialized: mode={mode}, language={language}"
        if self.cipher.dictionary_path:
            info += f" (dictionary loaded from {self.cipher.dictionary_path}, {len(self.cipher.dictionary)} words)"
        else:
            info += f" ({len(self.cipher.dictionary)} built-in words)"
        print(info)
    
    def add_constraint(self, constraint: str) -> bool:
        """Add a constraint for solving."""
        if self.solver is None:
            print("Error: Not initialized. Call initialize() first.")
            return False
        return self.solver.add_constraint(constraint)

    def solve_full(self) -> List[Dict[str,int]]:
        """Solve using both algebraic and word-pattern constraints.

        Returns a list of assignments (variable name → numeric value)
        satisfying every registered equation and every word pattern.
        """
        if self.solver is None:
            print("Error: Not initialized.")
            return []
        return self.solver.solve()
    
    def solve_codes(self, code_sequences: Dict[int, List[int]]) -> Dict[int, List[str]]:
        """
        Solve multiple code sequences.
        
        Args:
            code_sequences: Dict mapping position to list of numeric codes
            
        Returns:
            Dict mapping position to list of matching words
        """
        if self.cipher is None:
            print("Error: Not initialized.")
            return {}
        
        solutions = {}
        for pos, codes in code_sequences.items():
            matches = self.cipher.find_matching_words(codes)
            solutions[pos] = matches
        
        return solutions
    
    def interactive_mode(self):
        """Interactive command-line interface."""
        print("\n=== Word-Code Breaker ===")
        print("Commands: init, constraint, pattern, solve_all, quit\n")
        
        # Initialize
        mode = input("Cipher mode (standard/zero/ascii) [standard]: ").strip() or "standard"
        language = input("Language (english/spanish/german) [english]: ").strip() or "english"
        self.initialize(mode, language)
        
        while True:
            cmd = input("\n> ").strip().lower()
            
            if cmd == "quit":
                break
            elif cmd == "init":
                mode = input("Mode: ").strip() or "standard"
                language = input("Language: ").strip() or "english"
                self.initialize(mode, language)
            elif cmd == "constraint":
                constraint = input("Enter constraint (e.g., 'A + B = C'): ").strip()
                if self.add_constraint(constraint):
                    print("✓ Constraint added")
                else:
                    print("✗ Invalid constraint")
            elif cmd == "pattern":
                pat = input("Enter word pattern (names separated by space/comma): ").strip()
                if self.solver and self.solver.add_word_pattern(pat):
                    print("✓ Word pattern added")
                else:
                    print("✗ Invalid pattern")
            elif cmd == "solve_all":
                import time
                print("searching for solutions...")
                start = time.time()
                solutions = self.solve_full()
                duration = time.time() - start
                if solutions:
                    print(f"Found {len(solutions)} solution(s):")
                    for i, sol in enumerate(solutions, 1):
                        print(f"  Solution {i}: {sol}")
                else:
                    print("No solutions found")
                print(f"search complete ({duration:.2f}s)")
            else:
                print("Unknown command")


def main():
    """Entry point used when running the script directly.

    A previous version of this function contained a hard-coded illustrative
    problem; that example has been removed so that users can start from a
    clean state.  Use the API documented in the README or simply enter
    interactive mode.
    """
    breaker = WordCodeBreaker()
    breaker.initialize(mode="standard", language="english")

    # launch CLI by default; comment out if embedding as a library
    breaker.interactive_mode()


if __name__ == "__main__":
    main()
