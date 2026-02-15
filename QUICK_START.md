# Scouts Social Platform - Quick Start Guide

Quick reference for Scout Leaders to get up and running fast.

## Prerequisites

- Python 3.8+ installed
- Node.js 18+ installed
- Local WiFi network

## First Time Setup (5 minutes)

1. **Download and extract the project**

2. **Run the setup script:**

   **macOS/Linux:**
   ```bash
   chmod +x setup_and_run.sh
   ./setup_and_run.sh
   ```

   **Windows:**
   ```cmd
   setup_and_run.bat
   ```

3. **Note the server address** displayed after build completes:
   ```
   🌐 Local Network: http://192.168.1.144:5000
   ```

## Starting the Server (Every Time)

**macOS/Linux:**
```bash
./start_server.sh
```

**Windows:**
```cmd
start_server.bat
```

## Using a Different Port

If port 5000 is already in use:

```bash
./setup_and_run.sh 8080        # macOS/Linux
setup_and_run.bat 8080         # Windows
```

## Connecting Mobile Devices

1. **Same WiFi:** Ensure mobile devices are on the same WiFi as the server
2. **Open Safari:** On each device, open Safari browser
3. **Enter Address:** Type the server address (e.g., `http://192.168.1.144:5000`)
4. **Bookmark:** Save the page for easy access
5. **Register:** Create an account and start using!

## Tips for Scout Leaders

- ✏️ Write the server address on a whiteboard
- 🧪 Test the connection yourself first
- 💻 Keep the server computer awake and connected
- 📱 Have Scouts bookmark the page
- ⏸️ Press CTRL+C to stop the server

## Quick Troubleshooting

### Can't Connect from Mobile

1. Verify both devices on same WiFi network
2. Check firewall allows Python connections:
   - **Mac:** System Preferences → Security & Privacy → Firewall
   - **Windows:** Windows Defender Firewall → Allow Python
3. Try accessing `http://127.0.0.1:5000` from server computer first

### Port Already in Use

```bash
# Use a different port
./setup_and_run.sh 8080
```

On Mac, port 5000 is often used by AirPlay. Disable it in:
System Preferences → Sharing → AirPlay Receiver

### Python/Node.js Not Found

- **Python:** Download from [python.org](https://www.python.org/downloads/)
- **Node.js:** Download from [nodejs.org](https://nodejs.org/)

After installing, restart your terminal and try again.

### Videos Won't Upload

- Check format: MP4, MOV, or WEBM
- Check size: Under 100MB
- Use Safari browser on iOS for best compatibility

## Resetting Data

To start fresh for a new session:

```bash
# Stop server (CTRL+C), then:

# macOS/Linux
rm server/scouts_social.db

# Windows
del server\scouts_social.db

# Restart server
./start_server.sh
```

## Command Reference

```bash
# Full setup and build
./setup_and_run.sh              # macOS/Linux
setup_and_run.bat               # Windows

# Quick start (after setup)
./start_server.sh               # macOS/Linux
start_server.bat                # Windows

# Custom port
./setup_and_run.sh 8080         # macOS/Linux
setup_and_run.bat 8080          # Windows

# Direct Python command
python run_server.py            # Default port 5000
python run_server.py --port 8080  # Custom port
python run_server.py --no-debug   # Production mode
```

## Educational Activities

1. **Session 1:** Account creation and interface exploration
2. **Session 2:** Posting practice and appropriate content
3. **Session 3:** Engagement (likes, replies, conversations)
4. **Session 4:** Privacy and digital footprint discussion
5. **Session 5:** Video content creation and sharing
6. **Session 6:** Reflection and real-world connections

## Need More Help?

See the full README.md for:
- Detailed installation instructions
- Comprehensive troubleshooting
- API documentation
- Development mode setup
- Testing instructions

## Support

- Check server terminal for error messages
- Verify prerequisites are installed
- Ensure same WiFi network
- See README.md for detailed troubleshooting
