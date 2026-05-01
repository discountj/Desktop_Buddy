# Buddy — AI Scheduling Assistant

Buddy is a desktop robot assistant with an animated face, voice input,
and a calendar for tracking assignments and deadlines.

---

## The two-terminal problem explained

This is the most confusing part, so let's address it first.

When you run `python3 server.py` or `npm start`, that terminal is now
"occupied" running Buddy's brain. It cannot be used for anything else.
You do NOT need to type more commands — just leave it running in the
background and go use Buddy.

```
Terminal window             Browser / App window
─────────────────           ─────────────────────
$ python3 server.py   →     Open Chrome manually
  (leave this running)      Go to http://127.0.0.1:5000
                            ← This is where you use Buddy

  OR

$ npm start           →     Buddy window opens automatically
  (leave this running)      ← This is where you use Buddy
```

The terminal just needs to stay open. You use Buddy in the other window.

---

## Pick ONE method — you do not need both

### Method A — Python + Browser (simpler, no installs needed)

**Best if:** You just want to get started fast.

**Step 1** — Open `server.py` in VS Code. Find this line:
```python
CLAUDE_API_KEY = "YOUR_API_KEY_HERE"
```
Replace with your real key from https://console.anthropic.com and save.

**Step 2** — Open a terminal inside the `Buddy_App_v4` folder:
- Mac: Right-click the folder → New Terminal at Folder
- Windows: Right-click inside the folder → Open in Terminal

Run:
```
python3 server.py
```

You will see:
```
  Buddy running → http://127.0.0.1:5000
```
**Leave this terminal open.** Do not close it or press anything.

**Step 3** — Open Chrome (not Firefox) and go to:
```
http://127.0.0.1:5000
```
Buddy's face appears. You can now chat, use the mic, and manage your schedule.

**To stop Buddy:** Click back into the terminal and press `Ctrl+C`.

---

### Method B — Electron App (no browser needed)

**Best if:** You want Buddy to open as its own standalone app window.

**Step 1** — Install Node.js from https://nodejs.org (LTS version). Do this once.

**Step 2** — Open `main.js` in VS Code. Find this line:
```javascript
const CLAUDE_API_KEY = 'YOUR_API_KEY_HERE';
```
Replace with your real key and save.

**Step 3** — Open a terminal inside the `Buddy_App_v4` folder and run:
```
npm install
```
Wait for it to finish. Only needed once — this downloads Electron (~120 MB).

**Step 4** — Every time you want to use Buddy, run:
```
npm start
```
Buddy's window opens immediately. Leave the terminal running in the background.

**To stop Buddy:** Close the Buddy window, or press `Ctrl+C` in the terminal.

---

## Why not both at the same time?

You only need one. The difference is:

| | Python + Browser | Electron |
|---|---|---|
| Opens in | Chrome tab | Its own app window |
| Requires | Python (usually pre-installed) | Node.js + npm install |
| API key goes in | `server.py` | `main.js` |
| Voice input | Chrome only | Yes |
| Pi compatible | Yes (recommended) | Yes |

---

## Using Buddy

### Talking to Buddy
Type in the text box and press **Enter** or click **Send**.

### Voice input
Click **🎤** — it turns red while listening. Speak, then click it again to send.
Buddy will respond in text and read it out loud.

> Voice requires Chrome or Edge. Does not work in Firefox.

### Adding tasks by voice
Say things like:
- *"Add my history essay due Friday"*
- *"I have a CS exam on the 28th, high priority"*
- *"Add math homework due tomorrow for Calculus"*

Buddy will repeat back what he understood and ask you to confirm.
Say **yes** and he will add it to the calendar.

> Buddy always asks before adding, changing, or deleting anything.
> This is intentional — he will never silently modify your schedule.

### Schedule tab
Click **Schedule** at the top to see your calendar.
- Click any day to see tasks for that day
- Add tasks manually using the sidebar form
- Filter by Today / This Week / High Priority / Done
- Switch between Month and List views

### Human-sounding voice (ElevenLabs)
By default Buddy uses your computer's built-in text-to-speech.
For a much more natural voice:

1. Get a free API key at https://elevenlabs.io (10,000 chars/month free)
2. In the Buddy tab, change the voice dropdown from **Browser** to **ElevenLabs**
3. Paste your ElevenLabs key into the field that appears
4. Pick a voice — Rachel and Daniel sound the most natural

---

## Files explained

```
Buddy_App_v4/
  index.html   — Everything you see: face, chat, calendar
  main.js      — Electron only: holds your Claude key, opens the window
  preload.js   — Electron only: connects main.js to index.html securely
  package.json — Electron only: app configuration
  server.py    — Browser mode only: holds your Claude key, serves the page
  README.md    — This file
```

If you are using **Method A (Python)** → you only need `server.py` + `index.html`

If you are using **Method B (Electron)** → you only need `main.js` + `preload.js` + `package.json` + `index.html`

---

## Raspberry Pi setup

The Pi uses **Method A (Python + Browser)** — it is simpler and works great.

```bash
# 1. Copy the folder to your Pi (run this on your laptop)
scp -r Buddy_App_v4/ pi@raspberrypi.local:/home/pi/

# 2. SSH into the Pi
ssh pi@raspberrypi.local

# 3. Add your API key
nano /home/pi/Buddy_App_v4/server.py
# Find CLAUDE_API_KEY and replace YOUR_API_KEY_HERE with your real key
# Press Ctrl+X then Y then Enter to save

# 4. Start Buddy
cd /home/pi/Buddy_App_v4
python3 server.py

# 5. Open Chromium on the Pi and go to:
#    http://127.0.0.1:5000
```

### Fullscreen face on boot (kiosk mode)
To make Buddy's face appear automatically when the Pi powers on:

```bash
mkdir -p ~/.config/autostart
cat > ~/.config/autostart/buddy.desktop << DESK
[Desktop Entry]
Type=Application
Exec=bash -c "cd /home/pi/Buddy_App_v4 && python3 server.py & sleep 4 && chromium-browser --kiosk --noerrbars http://127.0.0.1:5000"
DESK
```

Reboot the Pi — Buddy opens fullscreen with no browser chrome.

### Voice on the Pi
Plug in a USB microphone and USB speaker.
Chromium on Pi OS supports the Web Speech API, so the 🎤 button works
exactly the same as on desktop.

---

## Troubleshooting

**Blank white page after going to 127.0.0.1:5000**
→ The server is not running. Start `python3 server.py` first, then refresh.

**"Access to localhost was denied" (403 error)**
→ Use `127.0.0.1:5000` not `localhost:5000`. Chrome blocks the word "localhost".

**npm: command not found**
→ Install Node.js from nodejs.org first.

**python: command not found**
→ Try `python3` instead of `python`.

**Mic button does nothing**
→ Must use Chrome or Edge. Firefox does not support Web Speech API.

**Buddy says he'll add a task but the calendar doesn't update**
→ After Buddy asks to confirm, say or type "yes" clearly.
   The task only gets added after you explicitly confirm.

**Tasks disappear when I reopen Buddy**
→ Tasks are stored in browser localStorage.
   Clearing browser data or using a different browser will lose them.

**ElevenLabs voice not working**
→ Check your key is pasted in the EL key field (not server.py).
   Free tier allows 10,000 characters per month.

**Port already in use error**
→ Change `PORT = 5000` to `PORT = 5001` in server.py.
   Also find `127.0.0.1:5000` in index.html and change to `127.0.0.1:5001`.

---

## API Keys reference

| Key | Required | Where to get it | Where to paste it |
|---|---|---|---|
| Claude | Yes | console.anthropic.com | `main.js` (Electron) or `server.py` (Browser) |
| ElevenLabs | No | elevenlabs.io | The EL key field in the Buddy UI |

Keep your Claude key private. Do not share `main.js` or `server.py` with anyone.
