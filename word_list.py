"""Word categories and shuffled queues."""

import random
from collections import deque
from game import word_list


CATEGORIES = {
    "all": word_list,

    "food": [
        "apple", "bread", "drink", "flour", "fruit",
        "grape", "juice", "lemon", "mango", "peach"
    ],

    "nature": [
        "beach", "cloud", "earth", "flame", "grass",
        "green", "light", "night", "ocean", "plant",
        "river", "space", "water"
    ],

    "animals": [
        "horse", "mouse"
    ]
}


class WordDeck:
    """Draw each word once per shuffled cycle."""

    def __init__(self, category):
        self.words = CATEGORIES[category]
        self.remaining = deque()
        self.refill()

    def refill(self):
        """Shuffle a copy without changing the original word list."""
        words = self.words.copy()
        random.shuffle(words)
        self.remaining.extend(words)

    def next_word(self):
        """Remove and return the word at the front of the queue."""
        if not self.remaining:
            self.refill()

        return self.remaining.popleft()


def suggest_words(category, limit=3):
    """Greedily choose guesses that cover frequent new letters."""

    words = CATEGORIES[category]
    frequency = {}

    for word in words:
        for letter in set(word):
            frequency[letter] = frequency.get(letter, 0) + 1

    covered = set()
    suggestions = []

    while len(suggestions) < limit:

        best_word = None
        best_score = 0

        for word in words:

            score = 0

            for letter in set(word):
                if letter not in covered:
                    score += frequency[letter]

            if score > best_score:
                best_word = word
                best_score = score

        if best_word is None:
            break

        suggestions.append(best_word)
        covered.update(best_word)

    return suggestions