import asyncio
import json

# Send a request and wait for the expected response
async def send_request(reader, writer, request, expected):
    # Convert the request into JSON and send it to the server
    writer.write((json.dumps(request) + "\n").encode())
    await writer.drain()

    # Keep reading until the expected response is received
    while True:
        line = await reader.readline()

        # Check if the server disconnected
        if not line:
            raise ConnectionError("Server disconnected")

        # Convert the response back into a dictionary
        response = json.loads(line)

        if response["type"] == expected:
            return response

        # Stop the test if the server returns an error
        if response["type"] == "error":
            raise RuntimeError(response["message"])


# Simulate a player connecting to the server
async def test_player(name, category):
    # Connect to the local server on port 5000
    reader, writer = await asyncio.open_connection(
        "127.0.0.1", 5000
    )

    try:
        # Join the server using the player's name
        await send_request(reader, writer, {
            "type": "join",
            "name": name
        }, "joined")

        # Request recommendations for the selected category
        response = await send_request(reader, writer, {
            "type": "suggest",
            "category": category
        }, "suggestions")

        # Check that the correct category and some words were returned
        assert response["category"] == category
        assert len(response["words"]) > 0

        # Display the recommendations received by the player
        print(name, "received:", response["words"])

    finally:
        # Close the connection even if the test fails
        writer.close()
        await writer.wait_closed()


async def main():
    # Run both player tasks concurrently
    # Apply a timeout of 10 seconds to the test
    await asyncio.wait_for(
        asyncio.gather(
            test_player("Player1", "food"),
            test_player("Player2", "animals")
        ),
        timeout=10
    )

    # Both players successfully received their recommendations
    print("Both clients received their recommendations.")


# Run the asynchronous test
if __name__ == "__main__":
    asyncio.run(main())