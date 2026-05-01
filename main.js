const { app, BrowserWindow, ipcMain } = require('electron');
const path  = require('path');
const https = require('https');

// ─────────────────────────────────────────────
//  ADD YOUR CLAUDE API KEY HERE
// ─────────────────────────────────────────────
const CLAUDE_API_KEY = 'YOUR_API_KEY_HERE';
// ─────────────────────────────────────────────

function createWindow() {
  const win = new BrowserWindow({
    width: 420, height: 780,
    title: 'Buddy',
    backgroundColor: '#0f0f0f',
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, 'preload.js'),
    },
  });
  win.loadFile('index.html');
}

app.whenReady().then(createWindow);
app.on('window-all-closed', () => { if (process.platform !== 'darwin') app.quit(); });
app.on('activate', () => { if (BrowserWindow.getAllWindows().length === 0) createWindow(); });

// chat handler — now accepts optional system prompt from renderer
ipcMain.handle('chat', async (event, messages, systemPrompt) => {
  return new Promise((resolve) => {
    const body = JSON.stringify({
      model:      'claude-haiku-4-5-20251001',
      max_tokens: 120,
      system:     systemPrompt || 'You are Buddy, a friendly robot assistant.',
      messages,
    });

    const req = https.request({
      hostname: 'api.anthropic.com',
      path:     '/v1/messages',
      method:   'POST',
      headers: {
        'Content-Type':      'application/json',
        'Content-Length':    Buffer.byteLength(body),
        'x-api-key':         CLAUDE_API_KEY,
        'anthropic-version': '2023-06-01',
      },
    }, res => {
      let data = '';
      res.on('data', c => data += c);
      res.on('end', () => {
        try {
          const p = JSON.parse(data);
          if (p.content?.[0]) resolve({ reply: p.content[0].text.trim() });
          else resolve({ error: p.error?.message || 'No response' });
        } catch { resolve({ error: 'Parse error' }); }
      });
    });
    req.on('error', e => resolve({ error: e.message }));
    req.write(body); req.end();
  });
});
