// Bonvoy Late Checkout demo app (synthetic). No dependencies: `npm run dev`.
// Serves http://localhost:5173/late-checkout and a mock decision API.
// The UI contains PLANTED gaps for Stage 3 - do not fix them before the lab.
const http = require("http");
const fs = require("fs");
const path = require("path");

const PORT = Number(process.env.PORT || 5173);
const HOST = "127.0.0.1";
const PAGE = path.join(__dirname, "public", "index.html");
const TIER_MAX = { Gold: "14:00", Platinum: "16:00", Titanium: "16:00", Ambassador: "16:00" };
const SCENARIOS = { normal: 72, busy: 94 }; // synthetic forecast occupancy (%)

function send(res, code, body, type = "application/json") {
  res.writeHead(code, { "Content-Type": type, "Cache-Control": "no-store" });
  res.end(typeof body === "string" ? body : JSON.stringify(body));
}

function decide({ tier, time, scenario }) {
  if (!TIER_MAX[tier]) return { status: "declined", reason: "NOT_ELIGIBLE" };
  if (scenario === "down") return { status: "error", reason: "OCCUPANCY_UNAVAILABLE" };
  const occupancy = SCENARIOS[scenario] ?? SCENARIOS.normal;
  if (time > TIER_MAX[tier]) return { status: "declined", reason: "TIME_EXCEEDS_TIER", latest: TIER_MAX[tier], occupancy };
  if (occupancy > 90) return { status: "declined", reason: "HIGH_OCCUPANCY", occupancy };
  return { status: "approved", time, occupancy };
}

const server = http.createServer((req, res) => {
  const url = new URL(req.url, `http://${req.headers.host}`);
  if (req.method === "GET" && (url.pathname === "/" || url.pathname === "/late-checkout")) {
    return send(res, 200, fs.readFileSync(PAGE, "utf8"), "text/html; charset=utf-8");
  }
  if (req.method === "POST" && url.pathname === "/api/late-checkout") {
    let raw = "";
    req.on("data", (c) => { raw += c; if (raw.length > 10000) req.destroy(); });
    req.on("end", () => {
      let body;
      try { body = JSON.parse(raw || "{}"); } catch { return send(res, 400, { error: "invalid JSON" }); }
      const result = decide(body);
      // Simulated decision latency so a loading state would be visible (the build has none: gap G4).
      setTimeout(() => send(res, result.status === "error" ? 503 : 200, result), 1200);
    });
    return;
  }
  send(res, 404, { error: "not found" });
});

server.listen(PORT, HOST, () => console.log(`Demo app: http://localhost:${PORT}/late-checkout`));
