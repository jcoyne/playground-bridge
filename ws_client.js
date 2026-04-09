function connectWsServer() {
  if (window.cliWebSocket) {
    console.log("WebSocket already connected")
    return
  }
  const ws = new WebSocket("ws://localhost:8080")
  window.cliWebSocket = ws

  ws.onopen = () => {
    console.log("✅ Connected to CLI server")
  }

  ws.onmessage = event => {
    console.log("📨 Received:", event.data)
    const command = JSON.parse(event.data)

    switch (command.type) {
      case "eval":
        const result = eval(command.code)
        ws.send(JSON.stringify({ type: "result", data: result }))
        break

      case "click":
        document.querySelector(command.selector)?.click()
        break

      case "type":
        const textarea = document.querySelector(command.selector)
        if (textarea) {
          textarea.value = command.text
          textarea.dispatchEvent(new Event("input", { bubbles: true }))
        }
        break
    }
  }

  ws.onerror = error => console.error("❌ WebSocket error:", error)
  ws.onclose = () => {
    console.log("🔌 Disconnected from CLI")
    window.cliWebSocket = null
  }
}

connectWsServer()
