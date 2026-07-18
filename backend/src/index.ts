import express from "express";
import cors from "cors";
import dotenv from "dotenv";
import { spawn } from "child_process";
import path from "path";
import fs from "fs";

dotenv.config({ path: path.resolve(__dirname, "../../.env") });

const app = express();
const PORT = process.env.BACKEND_PORT || 4000;
const PROJECT_ROOT = path.resolve(__dirname, "../../");
const OUTPUTS_DIR = path.join(PROJECT_ROOT, process.env.OUTPUT_DIR || "outputs");

app.use(cors());
app.use(express.json());

// Serve chart images from outputs directory
app.use("/outputs", express.static(OUTPUTS_DIR));

// GET /api/status - health check
app.get("/api/status", (_req, res) => {
  res.json({ status: "ok" });
});

// GET /api/latest - return the latest run's report payload
app.get("/api/latest", (_req, res) => {
  try {
    const runs = fs
      .readdirSync(OUTPUTS_DIR)
      .filter((d) => /^\d{8}$/.test(d))
      .sort()
      .reverse();

    if (!runs.length) {
      return res.status(404).json({ error: "No runs found. Run main.py first." });
    }

    const latestDir = path.join(OUTPUTS_DIR, runs[0]);
    const reportPath = path.join(latestDir, "report.json");

    if (!fs.existsSync(reportPath)) {
      return res.status(404).json({ error: "No report.json found. Run main.py first." });
    }

    const payload = JSON.parse(fs.readFileSync(reportPath, "utf-8"));
    return res.json({ run_date: runs[0], ...payload });
  } catch (err) {
    return res.status(500).json({ error: String(err) });
  }
});

// GET /api/runs - list all available run dates
app.get("/api/runs", (_req, res) => {
  try {
    const runs = fs
      .readdirSync(OUTPUTS_DIR)
      .filter((d) => /^\d{8}$/.test(d))
      .sort()
      .reverse();
    res.json({ runs });
  } catch {
    res.json({ runs: [] });
  }
});

// GET /api/run/:date - return a specific run's payload
app.get("/api/run/:date", (req, res) => {
  const { date } = req.params;
  const reportPath = path.join(OUTPUTS_DIR, date, "report.json");
  if (!fs.existsSync(reportPath)) {
    return res.status(404).json({ error: "Run not found." });
  }
  const payload = JSON.parse(fs.readFileSync(reportPath, "utf-8"));
  return res.json({ run_date: date, ...payload });
});

// POST /api/run-scan - trigger Python pipeline, stream logs
app.post("/api/run-scan", (req, res) => {
  res.setHeader("Content-Type", "text/event-stream");
  res.setHeader("Cache-Control", "no-cache");
  res.setHeader("Connection", "keep-alive");

  const python = process.platform === "win32" ? "python" : "python3";
  const child = spawn(python, ["main.py", "--json"], { cwd: PROJECT_ROOT });

  let jsonBuffer = "";
  let capturingJson = false;

  child.stdout.on("data", (chunk: Buffer) => {
    const text = chunk.toString();
    for (const line of text.split("\n")) {
      if (line.trim().startsWith("{")) capturingJson = true;
      if (capturingJson) {
        jsonBuffer += line + "\n";
      } else {
        res.write(`data: ${JSON.stringify({ log: line })}\n\n`);
      }
    }
  });

  child.stderr.on("data", (chunk: Buffer) => {
    res.write(`data: ${JSON.stringify({ log: chunk.toString() })}\n\n`);
  });

  child.on("close", (code) => {
    if (jsonBuffer) {
      try {
        const payload = JSON.parse(jsonBuffer);
        // Save report.json alongside report.md
        const runDate = payload.run_date?.replace(/-/g, "") || new Date().toISOString().slice(0, 10).replace(/-/g, "");
        const outDir = path.join(OUTPUTS_DIR, runDate);
        fs.mkdirSync(outDir, { recursive: true });
        fs.writeFileSync(path.join(outDir, "report.json"), JSON.stringify(payload, null, 2));
        res.write(`data: ${JSON.stringify({ done: true, payload })}\n\n`);
      } catch {
        res.write(`data: ${JSON.stringify({ error: "Failed to parse pipeline output." })}\n\n`);
      }
    } else {
      res.write(`data: ${JSON.stringify({ done: true, exit_code: code })}\n\n`);
    }
    res.end();
  });
});

app.listen(PORT, () => {
  console.log(`Backend running on http://localhost:${PORT}`);
});
