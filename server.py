import argparse
import asyncio
import json
import random
from collections import deque
from unicodedata import name
from game import compare_input, validate_guess
from word_list import CATEGORIES, WordDeck, suggest_words
from stats_manager import StatsManager
from turn_manager import TurnManager


class GameServer:
    def __init__(self, attempts=6, stats_file="profiles.json", category="all"):
        self.attempts = attempts
        self.category = category    # Store the category currently being used by the server
        self.words = CATEGORIES[category]   # words hints may suggest from
        self.deck = WordDeck(category)      # shuffled queue: no repeats until cycle ends
        self.stats = StatsManager(stats_file)
        self.lobby = deque()   # players who play in the next/current round
        self.waiting = deque() # QUEUE: players who joined mid-round, admitted FIFO
        self.writers = {}      # name -> StreamWriter
        self.round = None      # dict while a round is running
        self.turn_manager = TurnManager()

    # sending
    async def send(self, writer, msg):
        try:
            writer.write((json.dumps(msg) + "\n").encode())
            await writer.drain()
        except (ConnectionError, OSError):
            pass

    async def broadcast(self, msg, skip=None):
        await asyncio.gather(*(self.send(w, msg)
                               for n, w in self.writers.items() if n != skip))

    # per-client task
    async def handle_client(self, reader, writer):
        name = None
        try:
            while True:
                line = await reader.readline()
                if not line:
                    break
                try:
                    msg = json.loads(line)
                except json.JSONDecodeError:
                    await self.send(writer, {"type": "error", "message": "bad JSON"})
                    continue

                kind = msg.get("type")
                if name is None:
                    if kind != "join":
                        await self.send(writer, {"type": "error", "message": "join first"})
                        continue
                    name = await self.join(msg.get("name", "").strip(), writer)
                    continue

                if kind == "start":
                    await self.start_round()
                elif kind == "guess":
                    await self.guess(name, str(msg.get("word", "")).lower())
                elif kind == "hint":
                    await self.hint(name, writer)
                elif kind in ("categories", "suggest"): # Handle requests related to the word list
                    await self.word_request(msg, writer)
                elif kind in ("leaderboard", "record_score"):
                    await self.leaderboard_request(msg, writer)
                else:
                    await self.send(writer, {"type": "error", "message": "unknown command"})
        finally:
            if name:
                await self.leave(name)
            writer.close()

    async def leaderboard_request(self, msg, writer):
        reply = await asyncio.to_thread(self.stats.handleJsonMessage, msg)
        await self.send(writer, reply)

    # lobby 
    async def join(self, name, writer):
        if not name or name in self.writers:
            await self.send(writer, {"type": "error", "message": "name empty or taken"})
            return None
        self.writers[name] = writer
        if self.round:
            self.waiting.append(name)          # O(1) enqueue, joins next round
        else:
            self.lobby.append(name)
            self.turn_manager.add_player(name)
        await self.send(writer, {"type": "joined", "name": name, "lobby": list(self.lobby)})
        if name in self.waiting:
            await self.send(writer, {"type": "info",
                                     "message": "Round in progress - you'll join the next one"})
        await self.broadcast({"type": "info", "message": f"{name} joined"}, skip=name)
        return name

    async def leave(self, name):
        self.turn_manager.remove_player(name)
        self.writers.pop(name, None)
        if name in self.lobby:
            self.lobby.remove(name)
        if name in self.waiting:
            self.waiting.remove(name)
        await self.broadcast({"type": "info", "message": f"{name} left"})
        if self.round and name in self.round["left"]:
            del self.round["left"][name]
            self.round["history"].pop(name, None)
            if not any(v > 0 for v in self.round["left"].values()):
                await self.end_round(None)

    # round
    async def start_round(self):
        if self.round or not self.lobby:
            return

        players = list(self.lobby)

        self.turn_manager.clear()
        for player in players:
            self.turn_manager.add_player(player)

        self.round = {
        "secret": self.deck.next_word(),
        "left": {player: self.attempts for player in players},
        "history": {player: [] for player in players},
    }

        await self.broadcast({
            "type": "round_start",
            "attempts": self.attempts,
            "players": players,
    })
        await self.broadcast({
            "type": "turn",
            "player": self.turn_manager.get_current_player(),
    })

    async def guess(self, name, word):
        r = self.round
        w = self.writers[name]

        if not r or name not in r["left"]:
            return await self.send(w, {
            "type": "error",
            "message": "no active round for you",
        })

        if name != self.turn_manager.get_current_player():
            return await self.send(w, {
                "type": "error",
                "message": "It is not your turn",
        })

        if r["left"][name] <= 0:
            return await self.send(w, {
                "type": "error",
                "message": "no attempts left",
        })

        if not validate_guess(word):
            return await self.send(w, {
                "type": "error",
                "message": "need exactly 5 letters",
        })

        result = compare_input(word, r["secret"])
        r["history"][name].append((word, result))
        r["left"][name] -= 1
        left = r["left"][name]

        won = word == r["secret"]
        out_of_attempts = not any(
        remaining > 0 for remaining in r["left"].values()
    )

    # Advance only if the round continues. Players with no attempts left
    # are excluded from the next turn selection.
        if not won and not out_of_attempts:
            eligible_players = {
            player
            for player, remaining in r["left"].items()
            if remaining > 0
        }

            if not self.turn_manager.finish_turn(name, eligible_players):
                return await self.send(w, {
                    "type": "error",
                    "message": "Could not advance the turn",
            })

        await self.send(w, {
            "type": "feedback",
            "word": word,
            "result": result,
            "left": left,
        })

        # Other players receive the feedback colors, not the guessed word.
        await self.broadcast({
            "type": "progress",
            "player": name,
            "result": result,
            "left": left,
        }, skip=name)

        if won or out_of_attempts:
            await self.end_round(name if won else None)
        else:
            await self.broadcast({
                "type": "turn",
                "player": self.turn_manager.get_current_player(),
            })

    async def word_request(self, msg, writer):
        """Handle requests for word categories and suggestions."""

        # Get the type of request sent by the client
        kind = msg.get("type")

        # Return the available categories and the current category
        if kind == "categories":
            await self.send(writer, {
                "type": "categories",
                "categories": list(CATEGORIES),
                "current": self.category
            })

        elif kind == "suggest":
            # Use the current category if none is provided
            category = msg.get("category", self.category)

            # Check if the requested category is valid
            if not isinstance(category, str) or category not in CATEGORIES:
                await self.send(writer, {
                    "type": "error",
                    "message": "Invalid category"
                })
                return

            # Run the greedy algorithm in a separate worker thread
            # so the server can continue handling other requests
            suggestions = await asyncio.to_thread(
                suggest_words, category
            )

            # Send the recommended words back to the client
            await self.send(writer, {
                "type": "suggestions",
                "category": category,
                "words": suggestions
            })

    async def hint(self, name, writer):
        r = self.round
        if not r or name not in r["history"]:
            return await self.send(writer, {"type": "error", "message": "no active round"})
        word = suggest_words(self.words, r["history"][name])
        await self.send(writer, {"type": "hint", "word": word})

    async def end_round(self, winner):
        if self.round is None:             # another task already ended this round
            return
        r, self.round = self.round, None   # clear first so no other task re-enters
        used = {p: self.attempts - left for p, left in r["left"].items()}
        await self.broadcast({"type": "round_end", "winner": winner, "word": r["secret"]})
        while self.waiting:                       # FIFO: first to wait, first admitted
            self.lobby.append(self.waiting.popleft())
            self.turn_manager.clear()

        for player in self.lobby:
            self.turn_manager.add_player(player)
        # File I/O off the event loop so other clients keep being served.
        for p, n in used.items():
            await asyncio.to_thread(self.stats.record_profile, p, n, p == winner)


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=5000)
    ap.add_argument("--attempts", type=int, choices=[4, 6, 8], default=6)
    ap.add_argument("--profile", default="profiles.json")
    ap.add_argument("--category", choices=list(CATEGORIES), default="all")
    args = ap.parse_args()

    gs = GameServer(args.attempts, args.profile, args.category)
    server = await asyncio.start_server(gs.handle_client, args.host, args.port)
    print(f"Wordle server on {args.host}:{args.port}")
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    asyncio.run(main())