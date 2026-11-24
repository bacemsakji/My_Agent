# SAKJI AI

A production-quality, local-first personal AI computer assistant. Control your Windows PC from your smartphone using natural language through a beautiful chat interface.

---

## ✨ Features

- 🤖 **AI Agent** powered by Qwen 2.5 (via Ollama) — no paid APIs required
- 📁 **File Management** — list, read, create, edit, delete files safely
- 🖥️ **Windows Control** — open/close apps, list processes, get system info
- 💻 **Terminal Execution** — secure PowerShell command runner with allowlist
- 🖱️ **Desktop Automation** — mouse, keyboard, screenshots (with emergency stop)
- 💬 **Real-time Chat** — WebSocket streaming with tool status indicators
- 📱 **Mobile-First** — PWA-ready React frontend, works great on smartphones
- 🔒 **Secure** — JWT auth, path restrictions, command allowlist, Tailscale VPN
- 🗃️ **Persistent Memory** — SQLite conversation and tool execution history

---

## 📋 Requirements

- Windows 10/11
- Python 3.11+ (tested on 3.13)
- Node.js 18+ and npm
- [Ollama](https://ollama.ai) with `qwen2.5:3b` model

---

## 🚀 Quick Start

### 1. Install dependencies

**Python:**
```bash
pip install -r requirements.txt
```

**Node.js (frontend):**
```bash
cd frontend
npm install
```

### 2. Configure

Copy `.env.example` to `.env` and edit:
```bash
copy .env.example .env
```

**Important:** Change `ADMIN_PASSWORD` before remote use!

### 3. Pull the AI model

```bash
ollama pull qwen2.5:3b
```

### 4. Start everything

```bash
start.bat
```

This will:
1. ✅ Check Ollama is running
2. ✅ Verify the model is available
3. ✅ Start the FastAPI backend on port 8000
4. ✅ Start the React frontend on port 5173
5. ✅ Open the app in your browser

### 5. Login

Open http://localhost:5173 and login with:
- **Username:** `sakji`
- **Password:** `sakji123`

---

## 📂 Project Structure

```
sakji-ai/
├── backend/
│   ├── main.py                 # FastAPI application
│   ├── agent/
│   │   ├── engine.py           # AI agent loop + tool calling
│   │   └── prompts.py          # System prompts
│   ├── tools/
│   │   ├── files.py            # File management (9 tools)
│   │   ├── windows.py          # Windows control (6 tools)
│   │   ├── terminal.py         # Secure terminal (2 tools)
│   │   └── desktop.py          # Desktop automation (7 tools)
│   ├── security/
│   │   ├── authentication.py   # JWT auth
│   │   ├── permissions.py      # Path & app security
│   │   └── validator.py        # Input validation
│   ├── database/
│   │   ├── models.py           # SQLAlchemy models
│   │   └── repository.py       # DB operations
│   ├── services/
│   │   └── ollama.py           # Ollama API client
│   └── config/
│       └── settings.py         # Pydantic settings
├── frontend/
│   └── src/
│       ├── App.tsx             # Main app layout
│       ├── components/
│       │   ├── Chat.tsx        # Chat UI + tool cards
│       │   └── Sidebar.tsx     # Navigation sidebar
│       ├── pages/
│       │   ├── LoginPage.tsx   # Auth page
│       │   ├── StatusPage.tsx  # PC monitoring
│       │   ├── ActivityPage.tsx # Tool execution log
│       │   └── SettingsPage.tsx # Configuration
│       ├── hooks/
│       │   ├── useAuth.tsx     # Auth context
│       │   └── useWebSocket.ts # WS streaming
│       └── services/
│           └── api.ts          # API client
├── tests/
│   └── test_all.py             # Automated tests
├── start.bat                   # Windows startup script
├── stop.bat                    # Shutdown script
├── requirements.txt
├── .env.example
└── README.md
```

---

## 📱 Remote Access via Tailscale

Access SAKJI AI from your smartphone securely:

1. **Install Tailscale** on your Windows PC and phone ([tailscale.com](https://tailscale.com))
2. **Login** to the same Tailscale account on both devices
3. **Get your PC's Tailscale IP** from the Tailscale app (looks like `100.x.x.x`)
4. **Update `.env`:**
   ```env
   CORS_ORIGINS=http://localhost:5173,http://100.x.x.x:5173
   ```
5. **Restart the backend**
6. **On your phone**, open: `http://100.x.x.x:5173`

> ⚠️ Tailscale creates a private encrypted tunnel — your backend is never exposed to the internet.

---

## 🤖 Example Commands

| You say | SAKJI does |
|---------|-----------|
| "List my Downloads folder" | Lists all files with sizes |
| "Find my Jenkinsfile" | Searches recursively in allowed dirs |
| "Read my config.py" | Shows file content |
| "Create a new Python script" | Creates file, shows content |
| "Open VS Code" | Launches VS Code |
| "What's my CPU usage?" | Shows CPU, RAM, disk stats |
| "Take a screenshot" | Captures screen, shows preview |
| "List running processes" | Shows top processes by memory |
| "Run git status in my project" | Executes git command securely |

**Contextual follow-ups work:**
```
You: Find my config.json
AI:  Found it at C:\Users\sakji\Projects\app\config.json
You: Read it
AI:  [shows file contents]
You: Change the port to 9000
AI:  Here's the proposed change... [diff shown]. Confirm?
```

---

## 🔒 Security Features

| Feature | Implementation |
|---------|---------------|
| Authentication | JWT tokens (7-day expiry) |
| Path Security | Allowlist + path traversal prevention |
| Command Security | Blocklist + prefix allowlist |
| App Security | Allowlist for launchable apps |
| Input Validation | Pydantic + custom sanitizer |
| Audit Logging | All tool calls logged to SQLite |
| Emergency Stop | Global kill switch for automation |
| Network | Private via Tailscale VPN |

---

## 🧪 Running Tests

```bash
cd sakji-ai
python tests/test_all.py
```

Tests cover: settings, security, auth, database, file tools, Windows tools, terminal tools, Ollama connection, and agent engine.

---

## ⚙️ Configuration Reference

| Variable | Default | Description |
|----------|---------|-------------|
| `ADMIN_USERNAME` | `sakji` | Login username |
| `ADMIN_PASSWORD` | `sakji123` | Login password (**change this!**) |
| `SECRET_KEY` | `...` | JWT signing key (**change this!**) |
| `OLLAMA_URL` | `http://localhost:11434` | Ollama server URL |
| `OLLAMA_MODEL` | `qwen2.5:3b` | Model to use |
| `OLLAMA_TEMPERATURE` | `0.3` | Response creativity (0-1) |
| `HOST` | `0.0.0.0` | Backend bind address |
| `PORT` | `8000` | Backend port |
| `COMMAND_TIMEOUT` | `30` | Max seconds for commands |
| `MAX_TOOL_CALLS` | `10` | Max tool calls per message |
| `CORS_ORIGINS` | `localhost:5173` | Allowed frontend origins |

---

## 🛠️ Troubleshooting

### "Cannot connect to Ollama"
- Run `ollama serve` in a terminal
- Check `ollama list` shows `qwen2.5:3b`
- Verify port 11434 is not blocked by firewall

### "Path access denied"
- Add the directory to `ALLOWED_DIRECTORIES` in `.env`
- Restart the backend

### "Command blocked"
- Only specific commands are allowed (git, python, npm, echo, dir, etc.)
- Request dangerous operations through the AI with confirmation

### WebSocket disconnected
- Check the backend is running: `http://localhost:8000/api/health`
- Look at `logs/backend.log` for errors
- The frontend will auto-reconnect in 3 seconds

### Frontend build fails
- Delete `frontend/node_modules` and re-run `npm install`
- Ensure Node.js 18+ is installed

### Remote access from phone doesn't work
- Verify Tailscale is connected on both devices
- Check CORS_ORIGINS in `.env` includes your Tailscale IP
- Ensure Windows Firewall allows port 8000 and 5173

---

## 📈 Development Phases

- ✅ **Phase 1** (Complete): Backend + Agent + File/Windows/Terminal tools + Chat UI
- 🚧 **Phase 2**: Desktop automation (mouse/keyboard), PowerShell streaming
- 📋 **Phase 3**: Tailscale auth, smartphone testing
- 📋 **Phase 4**: Browser automation (Playwright), multi-step planning

---

## 📄 License

Personal use. Keep your backend private behind Tailscale.
