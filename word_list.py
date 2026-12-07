"""Word categories and shuffled queues."""

import random
from collections import deque
from game import word_list

# Separate words into different categories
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
        # Get the words from the selected category
        self.words = CATEGORIES[category]
        
        # Create an empty queue and fill it with words
        self.remaining = deque()
        self.refill()

    def refill(self):
        """Shuffle a copy without changing the original word list."""
        # Copy and shuffle the original list
        words = self.words.copy()
        random.shuffle(words)

        # Add the shuffled words to the queue
        self.remaining.extend(words)

    def next_word(self):
        """Remove and return the word at the front of the queue."""
        # Refill the queue if all words have been used
        if not self.remaining:
            self.refill()

        # Remove the first word to prevent repetition within the cycle
        return self.remaining.popleft()


def suggest_words(category, limit=3):
    """Greedily choose guesses that cover frequent new letters."""

    # Get the selected word category
    words = CATEGORIES[category]
    frequency = {}

    # Count how many words contain each letter
    # Use a set so repeated letters are only counted once per word
    for word in words:
        for letter in set(word):
            frequency[letter] = frequency.get(letter, 0) + 1

    # Keep track of covered letters and recommended words
    covered = set()
    suggestions = []

    # Continue until the recommendation limit is reached
    while len(suggestions) < limit:

        best_word = None
        best_score = 0

        # Calculate a score for every word in the category
        for word in words:

            score = 0

            # Only score letters that have not been covered yet
            for letter in set(word):
                if letter not in covered:
                    score += frequency[letter]

            # Keep track of the word with the highest score
            if score > best_score:
                best_word = word
                best_score = score

        # Stop if no words provide any new letters
        if best_word is None:
            break

        # Add the best word and mark its letters as covered
        suggestions.append(best_word)
        covered.update(best_word)

    return suggestions