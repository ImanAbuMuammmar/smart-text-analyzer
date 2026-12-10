"""Smart Text Analyzer project.

This program reads text and gives the user different options to analyze
or change it using data structures we learned in the course.
"""
from __future__ import annotations

import heapq
import re
import string
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

END_TEXT = "$$END_TEXT$$"
EXTRA_PUNCTUATION = "،؛؟«»…ـ"


class TextProcessor:
    """This class reads the text and prepares the data we need."""

    def __init__(self) -> None:
        self.original_text = ""
        self.clean_text = ""
        self.words: list[str] = []
        self.sentences: list[str] = []
        self.sentence_words: list[list[str]] = []
        self.word_count: dict[str, int] = {}
        self.char_count: dict[str, int] = {}
        self.unique_words: set[str] = set()

    @staticmethod
    def normalize_text(text: str) -> str:
        """Make the text lowercase and remove punctuation and extra spaces."""
        # Replace punctuation marks with spaces before splitting the text.
        punctuation_table = str.maketrans(
            {mark: " " for mark in string.punctuation + EXTRA_PUNCTUATION}
        )
        normalized = text.lower().translate(punctuation_table)
        return " ".join(normalized.split())

    @classmethod
    def normalize_words(cls, text: str) -> list[str]:
        """Clean a word or phrase and return it as a list of words."""
        return cls.normalize_text(text).split()

    def input_direct_text(self) -> bool:
        """Read many lines until the user writes the ending phrase."""
        print("\nEnter or paste your text.")
        print(f"Type {END_TEXT} on a new line when finished:")
        lines: list[str] = []

        while True:
            try:
                line = input()
            except (EOFError, KeyboardInterrupt):
                print("\nInput cancelled.")
                return False

            if line.strip() == END_TEXT:
                break
            lines.append(line)

        text = "\n".join(lines)
        if not text.strip():
            print("Error: no text was entered.")
            return False

        self.original_text = text
        print("Text entered successfully.")
        return True

    def input_from_file(self) -> bool:
        """Read the text from a file path entered by the user."""
        file_path = input("Enter the full text-file path: ").strip().strip('"')
        if not file_path:
            print("Error: file path cannot be empty.")
            return False

        try:
            text = Path(file_path).read_text(encoding="utf-8")
        except FileNotFoundError:
            print("File not found. Check the path and try again.")
            return False
        except PermissionError:
            print("Permission denied while reading the file.")
            return False
        except UnicodeDecodeError:
            print("The file is not valid UTF-8 text.")
            return False
        except OSError as error:
            print(f"Could not read the file: {error}")
            return False

        if not text.strip():
            print("Error: the file is empty.")
            return False

        self.original_text = text
        print("Text loaded successfully from the file.")
        return True

    def extract_sentences(self) -> None:
        """Split the text into sentences and ignore empty parts."""
        parts = re.split(r"[.!?؟]+|\n+", self.original_text)
        self.sentences = [part.strip() for part in parts if part.strip()]
        self.sentence_words = [self.normalize_words(sentence) for sentence in self.sentences]

    def preprocess_text(self) -> None:
        self.clean_text = self.normalize_text(self.original_text)

    def build_data_structures(self) -> None:
        # Store the words in a list, then use a set for unique words.
        self.words = self.clean_text.split()
        self.unique_words = set(self.words)
        self.word_count = dict(Counter(self.words))
        self.char_count = dict(
            Counter(character for character in self.clean_text if not character.isspace())
        )

    def refresh_data(self) -> None:
        """Update all lists, sets and dictionaries after the text changes."""
        self.extract_sentences()
        self.preprocess_text()
        self.build_data_structures()

    def load_text(self) -> bool:
        while True:
            print("\nChoose input method:")
            print("1. Enter text directly")
            print("2. Read text from a file")
            print("3. Exit")

            choice = input("Enter your choice: ").strip()
            if choice == "1" and self.input_direct_text():
                self.refresh_data()
                return True
            if choice == "2" and self.input_from_file():
                self.refresh_data()
                return True
            if choice == "3":
                return False
            if choice not in {"1", "2", "3"}:
                print("Invalid choice. Enter 1, 2, or 3.")


class CoreAnalyzer:
    """This class shows text statistics and handles searching."""

    def __init__(self, processor: TextProcessor) -> None:
        self.processor = processor

    def show_dashboard(self) -> None:
        total_characters = sum(self.processor.char_count.values())

        print("\n" + "=" * 45)
        print("TEXT ANALYTICS DASHBOARD")
        print("=" * 45)
        print(f"Total words: {len(self.processor.words)}")
        print(f"Unique words: {len(self.processor.unique_words)}")
        print(f"Characters excluding spaces: {total_characters}")
        print("\nCharacter frequencies:")

        if not self.processor.char_count:
            print("No characters found.")
            return

        for character, count in sorted(self.processor.char_count.items()):
            display_character = repr(character) if character.isspace() else character
            print(f"{display_character}: {count}")

    def find_occurrences(self, query: str) -> list[tuple[int, int]]:
        """Find every exact match and return its sentence and word position."""
        query_words = self.processor.normalize_words(query)
        if not query_words:
            return []

        results: list[tuple[int, int]] = []
        query_length = len(query_words)

        # Check each possible starting position inside every sentence.
        for sentence_index, words in enumerate(self.processor.sentence_words, start=1):
            for position in range(len(words) - query_length + 1):
                if words[position : position + query_length] == query_words:
                    results.append((sentence_index, position + 1))

        return results

    def search_text(self) -> None:
        query = input("Enter a word or phrase to search for: ").strip()
        if not self.processor.normalize_words(query):
            print("Search query cannot be empty or punctuation only.")
            return

        results = self.find_occurrences(query)
        if not results:
            print(f'"{query}" was not found.')
            return

        print(f'\nFound {len(results)} occurrence(s) of "{query}":')
        for sentence_index, word_position in results:
            print(f"- Sentence {sentence_index}, word position {word_position}")


class HistoryManager:
    """This class uses two stacks for undo and redo."""

    def __init__(self) -> None:
        self.undo_stack: list[str] = []
        self.redo_stack: list[str] = []

    def save_state(self, current_text: str) -> None:
        # Save the old text, and clear redo because a new change was made.
        self.undo_stack.append(current_text)
        self.redo_stack.clear()

    def undo(self, current_text: str) -> tuple[str, bool]:
        if not self.undo_stack:
            print("Nothing to undo.")
            return current_text, False

        self.redo_stack.append(current_text)
        print("Undo successful.")
        return self.undo_stack.pop(), True

    def redo(self, current_text: str) -> tuple[str, bool]:
        if not self.redo_stack:
            print("Nothing to redo.")
            return current_text, False

        self.undo_stack.append(current_text)
        print("Redo successful.")
        return self.redo_stack.pop(), True


class TrieNode:
    def __init__(self) -> None:
        self.children: dict[str, TrieNode] = {}
        self.is_end_of_word = False
        self.frequency = 0


class Trie:
    """This Trie is used to find words that start with a prefix."""

    def __init__(self) -> None:
        self.root = TrieNode()

    def insert(self, word: str, frequency: int) -> None:
        node = self.root
        # Move through the Trie one character at a time.
        for character in word.lower():
            node = node.children.setdefault(character, TrieNode())
        node.is_end_of_word = True
        node.frequency = frequency

    def build_trie(self, word_count: dict[str, int]) -> None:
        for word, frequency in word_count.items():
            self.insert(word, frequency)

    def _collect(self, node: TrieNode, prefix: str, results: list[tuple[str, int]]) -> None:
        if node.is_end_of_word:
            results.append((prefix, node.frequency))
        for character, child in node.children.items():
            self._collect(child, prefix + character, results)

    def autocomplete(self, prefix: str, top_n: int = 5) -> list[tuple[str, int]]:
        normalized_words = TextProcessor.normalize_words(prefix)
        if len(normalized_words) != 1 or top_n <= 0:
            return []

        normalized_prefix = normalized_words[0]
        node = self.root
        for character in normalized_prefix:
            if character not in node.children:
                return []
            node = node.children[character]

        results: list[tuple[str, int]] = []
        self._collect(node, normalized_prefix, results)
        results.sort(key=lambda item: (-item[1], item[0]))
        return results[:top_n]


class PredictionEngine:
    """This class predicts the next word using word pairs."""

    def __init__(self, sentence_words: list[list[str]]) -> None:
        self.bigrams: dict[str, dict[str, int]] = {}
        self.build_model(sentence_words)

    def build_model(self, sentence_words: list[list[str]]) -> None:
        # Count every pair of words inside the same sentence.
        for words in sentence_words:
            for current_word, next_word in zip(words, words[1:]):
                next_counts = self.bigrams.setdefault(current_word, {})
                next_counts[next_word] = next_counts.get(next_word, 0) + 1

    def predict_next_words(self, word: str, top_n: int = 3) -> list[tuple[str, int]]:
        normalized_words = TextProcessor.normalize_words(word)
        if len(normalized_words) != 1 or top_n <= 0:
            return []

        predictions = self.bigrams.get(normalized_words[0], {})
        return sorted(predictions.items(), key=lambda item: (-item[1], item[0]))[:top_n]


@dataclass(order=True)
class HuffmanNode:
    frequency: int
    order: int
    character: Optional[str] = field(default=None, compare=False)
    left: Optional["HuffmanNode"] = field(default=None, compare=False)
    right: Optional["HuffmanNode"] = field(default=None, compare=False)


class CompressionEngine:
    """This class compresses the text using Huffman coding."""

    def __init__(self) -> None:
        self.codes: dict[str, str] = {}

    def _generate_codes(self, node: Optional[HuffmanNode], current_code: str = "") -> None:
        if node is None:
            return
        if node.character is not None:
            self.codes[node.character] = current_code or "0"
            return
        self._generate_codes(node.left, current_code + "0")
        self._generate_codes(node.right, current_code + "1")

    def compress(self, text: str, show_metrics: bool = True) -> tuple[str, dict[str, float]]:
        if not text:
            if show_metrics:
                print("Text is empty. Nothing to compress.")
            return "", {
                "original_bits": 0,
                "compressed_bits": 0,
                "space_saved_percent": 0.0,
            }

        # First, count how many times each character appears.
        frequencies = Counter(text)
        heap: list[HuffmanNode] = []
        order = 0

        for character, frequency in frequencies.items():
            heapq.heappush(heap, HuffmanNode(frequency, order, character))
            order += 1

        # Join the two smallest nodes until one tree remains.
        while len(heap) > 1:
            left = heapq.heappop(heap)
            right = heapq.heappop(heap)
            parent = HuffmanNode(left.frequency + right.frequency, order, None, left, right)
            order += 1
            heapq.heappush(heap, parent)

        self.codes = {}
        self._generate_codes(heap[0])
        encoded_text = "".join(self.codes[character] for character in text)

        original_bits = len(text.encode("utf-8")) * 8
        compressed_bits = len(encoded_text)
        saving = (1 - compressed_bits / original_bits) * 100 if original_bits else 0.0
        metrics = {
            "original_bits": float(original_bits),
            "compressed_bits": float(compressed_bits),
            "space_saved_percent": saving,
        }

        if show_metrics:
            print("\n--- Huffman Compression Metrics ---")
            print(f"Original size (UTF-8): {original_bits} bits ({original_bits / 8:.2f} bytes)")
            print(f"Encoded data size: {compressed_bits} bits ({compressed_bits / 8:.2f} bytes)")
            print(f"Estimated space saved: {saving:.2f}%")
            print("Note: encoded size excludes the stored Huffman tree/code table.")

        return encoded_text, metrics


class SmartTextAnalyzer:
    """This class connects all parts of the program with the main menu."""

    def __init__(self) -> None:
        self.processor = TextProcessor()
        self.analyzer = CoreAnalyzer(self.processor)
        self.history = HistoryManager()
        self.trie = Trie()
        self.predictor = PredictionEngine([])
        self.compressor = CompressionEngine()

    def _update_data_structures(self) -> None:
        self.trie = Trie()
        self.trie.build_trie(self.processor.word_count)
        self.predictor = PredictionEngine(self.processor.sentence_words)

    def _apply_text_state(self, new_text: str) -> None:
        self.processor.original_text = new_text
        self.processor.refresh_data()
        self._update_data_structures()

    def replace_word_feature(self) -> None:
        target = input("Enter the word to replace: ").strip()
        replacement = input("Enter the replacement word: ").strip()

        target_words = self.processor.normalize_words(target)
        replacement_words = self.processor.normalize_words(replacement)
        if len(target_words) != 1:
            print("Target must be one valid word.")
            return
        if len(replacement_words) != 1:
            print("Replacement must be one valid word.")
            return

        target_word = target_words[0]
        replacement_word = replacement_words[0]
        pattern = re.compile(rf"(?<!\w){re.escape(target_word)}(?!\w)", re.IGNORECASE)
        # Find all matches before changing the text so we can show the count.
        matches = list(pattern.finditer(self.processor.original_text))

        if not matches:
            print(f'The word "{target}" was not found. No history state was saved.')
            return

        old_text = self.processor.original_text
        new_text = pattern.sub(replacement_word, old_text)
        self.history.save_state(old_text)
        self._apply_text_state(new_text)
        print(
            f'Success: replaced {len(matches)} occurrence(s) of "{target}" '
            f'with "{replacement_word}".'
        )

    def undo_feature(self) -> None:
        new_text, changed = self.history.undo(self.processor.original_text)
        if changed:
            self._apply_text_state(new_text)

    def redo_feature(self) -> None:
        new_text, changed = self.history.redo(self.processor.original_text)
        if changed:
            self._apply_text_state(new_text)

    def autocomplete_feature(self) -> None:
        prefix = input("Enter a prefix: ").strip()
        results = self.trie.autocomplete(prefix)
        if not results:
            print("No suggestions found. Enter one valid word prefix.")
            return

        print("\nSuggestions ranked by frequency:")
        for word, frequency in results:
            print(f"- {word} ({frequency})")

    def prediction_feature(self) -> None:
        word = input("Enter a word: ").strip()
        results = self.predictor.predict_next_words(word)
        if not results:
            print("No prediction is available for that word.")
            return

        print("\nMost probable next words:")
        for next_word, frequency in results:
            print(f"- {next_word} ({frequency} occurrence(s))")

    def show_current_text(self) -> None:
        print("\n--- Current Text ---")
        print(self.processor.original_text)

    def run_menu(self) -> None:
        actions = {
            "1": self.analyzer.show_dashboard,
            "2": self.analyzer.search_text,
            "3": self.replace_word_feature,
            "4": self.undo_feature,
            "5": self.redo_feature,
            "6": self.autocomplete_feature,
            "7": self.prediction_feature,
            "8": lambda: self.compressor.compress(self.processor.original_text),
            "9": self.show_current_text,
        }

        while True:
            print("\n" + "=" * 42)
            print("SMART TEXT ANALYZER - MAIN MENU")
            print("=" * 42)
            print("1. Analytics dashboard")
            print("2. Search for a word or phrase")
            print("3. Replace a word")
            print("4. Undo last replacement")
            print("5. Redo last replacement")
            print("6. Smart autocompletion")
            print("7. Contextual next-word prediction")
            print("8. Huffman text compression")
            print("9. Display current text")
            print("10. Exit")

            choice = input("Enter your choice (1-10): ").strip()
            if choice == "10":
                print("Exiting Smart Text Analyzer. Goodbye!")
                break

            action = actions.get(choice)
            if action is None:
                print("Invalid choice. Enter a number from 1 to 10.")
            else:
                try:
                    action()
                except (EOFError, KeyboardInterrupt):
                    print("\nOperation cancelled.")

    def start_app(self) -> None:
        print("=" * 48)
        print("WELCOME TO THE SMART TEXT ANALYZER")
        print("=" * 48)

        if not self.processor.load_text():
            print("No text loaded. Program closed.")
            return

        self._update_data_structures()
        self.run_menu()


def run_internal_tests() -> None:
    """Simple tests to check the main parts of the program."""
    processor = TextProcessor()
    processor.original_text = "Data structures are useful. Data structures improve programs!"
    processor.refresh_data()

    analyzer = CoreAnalyzer(processor)
    assert analyzer.find_occurrences("data structures") == [(1, 1), (2, 1)]
    assert analyzer.find_occurrences("structures improve") == [(2, 2)]
    assert analyzer.find_occurrences("missing") == []

    trie = Trie()
    trie.build_trie(processor.word_count)
    assert trie.autocomplete("str")[0][0] == "structures"

    predictor = PredictionEngine(processor.sentence_words)
    assert predictor.predict_next_words("data")[0] == ("structures", 2)
    # The last word in a sentence should not connect to the next sentence.
    assert predictor.predict_next_words("useful") == []

    history = HistoryManager()
    unchanged, changed = history.undo(processor.original_text)
    assert not changed and unchanged == processor.original_text
    history.save_state("first")
    previous, changed = history.undo("second")
    assert changed and previous == "first"
    restored, changed = history.redo(previous)
    assert changed and restored == "second"

    compressor = CompressionEngine()
    encoded, metrics = compressor.compress("aaaaaa", show_metrics=False)
    assert encoded == "000000"
    assert metrics["compressed_bits"] == 6

    arabic_encoded, arabic_metrics = compressor.compress("مرحبا", show_metrics=False)
    assert arabic_encoded
    assert arabic_metrics["original_bits"] == len("مرحبا".encode("utf-8")) * 8


if __name__ == "__main__":
    SmartTextAnalyzer().start_app()
