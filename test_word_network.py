import asyncio
import json


async def send_request(reader, writer, request, expected):
    writer.write((json.dumps(request) + "\n").encode())
    await writer.drain()

    while True:
        line = await reader.readline()

        if not line:
            raise ConnectionError("Server disconnected")

        response = json.loads(line)

        if response["type"] == expected:
            return response

        if response["type"] == "error":
            raise RuntimeError(response["message"])


async def test_player(name, category):
    reader, writer = await asyncio.open_connection(
        "127.0.0.1", 5000
    )

    try:
        await send_request(reader, writer, {
            "type": "join",
            "name": name
        }, "joined")

        response = await send_request(reader, writer, {
            "type": "suggest",
            "category": category
        }, "suggestions")

        assert response["category"] == category
        assert len(response["words"]) > 0

        print(name, "received:", response["words"])

    finally:
        writer.close()
        await writer.wait_closed()


async def main():
    await asyncio.wait_for(
        asyncio.gather(
            test_player("Player1", "food"),
            test_player("Player2", "animals")
        ),
        timeout=10
    )

    print("Both clients received their recommendations.")


if __name__ == "__main__":
    asyncio.run(main())