"""Wordle network client.

Two concurrent tasks: one prints whatever the server sends one reads the keyboard.

Commands: /start  /board  /categories  /suggest [category]  /quit
Anything else is treated as a guess.
"""

import argparse
import asyncio
import json

MY_NAME = ""   


async def send(writer, msg):
    writer.write((json.dumps(msg) + "\n").encode())
    await writer.drain()


def show(msg):
    t = msg.get("type")
    if t == "joined":
        print(f"Joined. Lobby: {', '.join(msg['lobby'])}. Type /start to begin.")
    elif t == "round_start":
        print(f"\n=== Round! {msg['attempts']} attempts. Players: {', '.join(msg['players'])} ===")
    # NEW: turn announcements
    elif t == "turn":
        if msg["player"] == MY_NAME:
            print("  >>> YOUR TURN - type a guess <<<")
        else:
            print(f"  It is {msg['player']}'s turn")
    elif t == "feedback":
        print(f"  {msg['word'].upper()}  {''.join(msg['result'])}  ({msg['left']} left)")
    elif t == "progress":
        print(f"  [{msg['player']}] {''.join(msg['result'])}  ({msg['left']} left)")
    # CHANGED: removed the "hint" display (feature deleted)
    elif t == "round_end":
        who = msg["winner"] or "nobody"
        print(f"=== Round over. Winner: {who}. Word: {msg['word']}. /start for another ===")
    elif t == "leaderboard":
        for i, p in enumerate(msg["rows"], 1):
            print(f"  {i}. {p['username']} played {p['games_played']} "
                  f"won {p['games_won']} best {p['attempts_used']}")
    # NEW: word list features
    elif t == "categories":
        print(f"  Categories: {', '.join(msg['categories'])} (current: {msg['current']})")
    elif t == "suggestions":
        print(f"  Starter words for '{msg['category']}': {', '.join(msg['words'])}")
    elif t in ("info", "error"):
        print(f"  [{t}] {msg['message']}")


async def receiver(reader):
    while True:
        line = await reader.readline()
        if not line:
            print("Server closed the connection.")
            return
        show(json.loads(line))


async def keyboard(writer):
    while True:
        text = (await asyncio.to_thread(input)).strip().lower()
        if not text:
            continue
        parts = text.split()
        cmd = parts[0]
        if cmd == "/quit":
            return
        elif cmd == "/start":
            await send(writer, {"type": "start"})
        elif cmd == "/board":
            await send(writer, {"type": "leaderboard"})
        # NEW: /categories and /suggest [category]
        elif cmd == "/categories":
            await send(writer, {"type": "categories"})
        elif cmd == "/suggest":
            msg = {"type": "suggest"}
            if len(parts) > 1:
                msg["category"] = parts[1]
            await send(writer, msg)
        elif cmd.startswith("/"):
            print("  Unknown command.")
        else:
            await send(writer, {"type": "guess", "word": cmd})


async def main():
    global MY_NAME
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=5000)
    ap.add_argument("--name", required=True)
    args = ap.parse_args()
    MY_NAME = args.name

    reader, writer = await asyncio.open_connection(args.host, args.port)
    await send(writer, {"type": "join", "name": args.name})

    tasks = [asyncio.create_task(receiver(reader)), asyncio.create_task(keyboard(writer))]
    await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    for t in tasks:
        t.cancel()
    writer.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass