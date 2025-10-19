const express = require("express");
const http = require("http");
const { Server } = require("socket.io");
const axios = require("axios");

const app = express();
const server = http.createServer(app);
const io = new Server(server);

app.use(express.static("public"));

server.listen(3000, () => {
  console.log("✅ Dashboard running on http://localhost:3000");
});

io.on("connection", (socket) => {
  console.log("🟢 Client connected");
});

// Poll Python server every few seconds for traffic data
setInterval(async () => {
  try {
    const res = await axios.get("http://localhost:5001/traffic");
    io.emit("traffic_update", res.data);
  } catch (err) {
    console.log("⚠️ Can't fetch traffic data:", err.message);
  }
}, 3000);
