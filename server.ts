import express from 'express';
import path from 'path';
import { spawn } from 'child_process';
import { fileURLToPath } from 'url';

const app = express();
const PORT = 3000;

// Resolve ES Modules dirname equivalents
const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

app.use(express.json());

// 1. Core API Request Proxy to Python Backend
app.all('/api/*', async (req, res) => {
  const pythonUrl = `http://127.0.0.1:3050${req.originalUrl}`;
  try {
    const options: RequestInit = {
      method: req.method,
      headers: {
        'Content-Type': 'application/json'
      }
    };
    
    // Forward parsed JSON body for writing queries
    if (req.method !== 'GET' && req.method !== 'HEAD') {
      options.body = JSON.stringify(req.body);
    }
    
    const response = await fetch(pythonUrl, options);
    const data = await response.json();
    res.status(response.status).json(data);
  } catch (err: any) {
    console.error(`[Express] Proxy error for ${req.originalUrl}: ${err.message}`);
    res.status(502).json({
      success: false,
      message: "FoodShare AI Python REST Back-end server is currently offline or unreachable."
    });
  }
});

// 2. Serve Elegant static HTML client resources
const staticPath = path.join(__dirname, 'FoodShareAI');
app.use(express.static(staticPath));

// Fallback directory routes
app.get('/', (req, res) => {
  res.sendFile(path.join(staticPath, 'index.html'));
});

// 3. Child Process Manager to Spawn python/main.py automatically on launch
console.log("--------------------------------------------------");
console.log("[Express] Spawning Python API Server on port 3050...");
const pythonScript = path.join(staticPath, 'python', 'main.py');
const pythonProcess = spawn('python3', [pythonScript]);

pythonProcess.stdout.on('data', (data) => {
  console.log(`[Python Server]: ${data.toString().trim()}`);
});

pythonProcess.stderr.on('data', (data) => {
  console.error(`[Python Error]: ${data.toString().trim()}`);
});

pythonProcess.on('close', (code) => {
  console.log(`[Python] Server process terminated with code (${code})`);
});

// Safe resource disposal on Node process exit
const cleanup = () => {
  console.log("[Express] Shutting down, killing Python child process...");
  pythonProcess.kill();
};
process.on('exit', cleanup);
process.on('SIGINT', () => {
  cleanup();
  process.exit();
});
process.on('SIGTERM', () => {
  cleanup();
  process.exit();
});

// Bind server to port 3000 (Ingress router mapping)
app.listen(PORT, '0.0.0.0', () => {
  console.log(`[Express] FoodShare AI Gateway online on http://localhost:${PORT}`);
  console.log(`[Express] Serving static assets from: ${staticPath}`);
  console.log("--------------------------------------------------");
});
