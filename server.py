#!/usr/bin/env python3
import asyncio
import websockets
import json
import sys
import shlex


connected_clients = set()

def welcome_code():
  return """
  window.sendPrompt = function(value) {
    const textarea = document.getElementById('prompt-textarea');
    const valueSetter = Object.getOwnPropertyDescriptor(textarea.__proto__, 'value').set;
    valueSetter.call(textarea, value);

    textarea.dispatchEvent(new Event('input', { bubbles: true }));
    textarea.dispatchEvent(new Event('change', { bubbles: true }));

    const button = document.getElementById('send-button');
    button.click();
  }

  window.getAnswer = function() {
    const lastElement = Array.from(
      document.querySelectorAll('.text-token-text-primary')
  ).at(-1);
    const original = lastElement.querySelector('.text-message');
    const clone = original.cloneNode(true); // Deep clone

    // Remove copy function from top of code blocks
    clone.querySelectorAll('pre > div > div:first-child').forEach(el => el.remove());
    return clone.textContent;
  }
  """

async def handler(websocket):
    connected_clients.add(websocket)
    print(f"✅ Client connected. Total: {len(connected_clients)}")

    # Send eval command immediately upon connection
    welcome_command = json.dumps({
        'type': 'eval',
        'code': welcome_code()
    })
    await websocket.send(welcome_command)
    print(f"📤 Sent welcome eval to new client")

    try:
        async for message in websocket:
            print(f"📨 Received: {message}")
    except websockets.exceptions.ConnectionClosed:
        pass
    finally:
        connected_clients.remove(websocket)
        print(f"❌ Client disconnected. Total: {len(connected_clients)}")

async def send_command(command):
    if not connected_clients:
        print("⚠️  No clients connected")
        return

    message = json.dumps(command)
    await asyncio.gather(
        *[client.send(message) for client in connected_clients],
        return_exceptions=True
    )
    print(f"✉️  Sent to {len(connected_clients)} client(s)")

async def cli_interface():
    while True:
        await asyncio.sleep(0.1)
        # This runs in background, controlled by main()


async def main():
    # Start WebSocket server
    async with websockets.serve(handler, "localhost", 8080):
        print("🚀 WebSocket server running on ws://localhost:8080")
        print("\nCommands:")
        print("  type <selector> <text>")
        print("  click <selector>")
        print("  eval <javascript code>")
        print("  get <selector>")
        print("  send <prompt text>")
        print("  answer")

        # Interactive CLI
        while True:
            try:
                cmd = await asyncio.get_event_loop().run_in_executor(
                    None, input, "\n> "
                )

                # Use shlex to properly parse quotes and spaces
                try:
                    parts = shlex.split(cmd)
                except ValueError as e:
                    print(f"❌ Parse error: {e}")
                    continue

                if not parts:
                    continue

                if parts[0] == 'type' and len(parts) >= 3:
                    await send_command({
                        'type': 'type',
                        'selector': parts[1],
                        'text': ' '.join(parts[2:])
                    })
                elif parts[0] == 'click' and len(parts) == 2:
                    await send_command({
                        'type': 'click',
                        'selector': parts[1]
                    })
                elif parts[0] == 'eval' and len(parts) >= 2:
                    await send_command({
                        'type': 'eval',
                        'code': ' '.join(parts[1:])
                    })
                elif parts[0] == 'get' and len(parts) == 2:
                    await send_command({
                        'type': 'getElement',
                        'selector': parts[1]
                    })
                elif parts[0] == 'send' and len(parts) >= 2:
                    await send_command({
                        'type': 'eval',
                        'code': f'sendPrompt({json.dumps(" ".join(parts[1:]))})'
                    })
                elif parts[0] == 'answer' and len(parts) == 1:
                    await send_command({
                        'type': 'eval',
                        'code': 'getAnswer()'
                    })
                else:
                    print(f"❌ Invalid command: {parts}")

            except EOFError:
                break

if __name__ == "__main__":
    asyncio.run(main())
