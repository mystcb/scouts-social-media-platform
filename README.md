# Scouts Social Platform

An offline educational social media application for teaching Scouts about safe social media practices.

## Overview

The Scouts Social Platform is a local, offline social media application that runs on Mac or PC and serves a Twitter/X-like interface to mobile devices via local WiFi. It operates completely offline with no internet connection required, providing a safe, controlled environment for learning social media literacy.

## Features

- 🔐 User authentication and profiles with secure password hashing
- 📝 Text posts with 280 character limit
- 💬 Reply functionality for conversations
- ❤️ Like system for post engagement
- 🎥 Video upload and playback (mp4, mov, webm)
- ⚡ Real-time updates via WebSocket
- 📱 Mobile-responsive interface optimized for iOS Safari
- 🖼️ Custom avatars (preset, upload, or camera)
- 💾 Data persistence across server restarts
- 🎨 Dark/light theme support

## Requirements

- **Python:** 3.8 or higher
- **Node.js:** 18 or higher (for building the frontend)
- **Operating System:** macOS or Windows
- **Network:** Local WiFi network (no internet required)
- **Mobile Devices:** iOS devices with Safari browser (recommended)

## Quick Start for Scout Leaders

### First Time Setup

1. **Install Prerequisites**
   - **Node.js**: Download from [nodejs.org](https://nodejs.org/) (LTS version)
   - **Python**: 
     - macOS: Usually pre-installed (check with `python3 --version`)
     - Windows: Download from [python.org](https://www.python.org/downloads/)

2. **Download the Project**
   ```bash
   # If using git
   git clone <repository-url>
   cd scouts-social-platform
   
   # Or extract the downloaded ZIP file and navigate to the folder
   ```

3. **Run the Setup Script**
   
   This script will install all dependencies, build the frontend, and start the server.
   
   **macOS/Linux:**
   ```bash
   chmod +x setup_and_run.sh
   ./setup_and_run.sh
   ```
   
   **Windows:**
   ```cmd
   setup_and_run.bat
   ```

4. **Note the Server Address**
   
   After the build completes, you'll see:
   ```
   🌐 Access URLs:
      • Local Network: http://192.168.1.144:5000
   ```
   
   **Write down this address!** You'll need it for connecting mobile devices.

### Starting the Server (Every Time After Setup)

Once you've completed the first-time setup, you can use the simpler start scripts:

**macOS/Linux:**
```bash
./start_server.sh
```

**Windows:**
```cmd
start_server.bat
```

Or use the full setup script if you want to rebuild the frontend:
```bash
./setup_and_run.sh        # macOS/Linux
setup_and_run.bat         # Windows
```

### Using a Custom Port

If port 5000 is already in use (common on macOS with AirPlay), specify a different port:

```bash
./setup_and_run.sh 8080        # macOS/Linux
setup_and_run.bat 8080         # Windows
```

### Connecting Mobile Devices

1. **Ensure Same WiFi Network**
   - Both the server computer and all mobile devices must be on the **same WiFi network**
   - No internet connection is required

2. **On Each Scout's Device:**
   - Open Safari browser
   - Type the Local Network address (e.g., `http://192.168.1.144:5000`)
   - Bookmark the page for easy access

3. **Register and Start Using:**
   - Create a new account with username and password
   - Start posting, liking, and interacting!

### Tips for Scout Leaders

- Write the server address on a whiteboard for Scouts to reference
- Test the connection yourself before the session
- Keep the server computer awake and connected to WiFi
- Have Scouts bookmark the page on their devices
- The server must stay running during the entire session

### Stopping the Server

Press `CTRL+C` in the terminal window. The server will shut down gracefully and save all data.

## Detailed Installation

### macOS/Linux

1. **Check Python Version**
   ```bash
   python3 --version
   ```
   Ensure you have Python 3.8 or higher. If not, download from [python.org](https://www.python.org/downloads/)

2. **Check Node.js Version**
   ```bash
   node --version
   ```
   Ensure you have Node.js 18 or higher. If not, download from [nodejs.org](https://nodejs.org/)

3. **Navigate to Project Directory**
   ```bash
   cd scouts-social-platform
   ```

4. **Create Virtual Environment**
   ```bash
   python3 -m venv venv
   ```

5. **Activate Virtual Environment**
   ```bash
   source venv/bin/activate
   ```
   You should see `(venv)` in your terminal prompt

6. **Install Python Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

7. **Build the Frontend**
   ```bash
   cd client
   npm install
   npm run build
   cd ..
   ```

8. **Start the Server**
   ```bash
   python run_server.py
   ```

### Windows

1. **Check Python Version**
   ```cmd
   python --version
   ```
   Ensure you have Python 3.8 or higher. If not, download from [python.org](https://www.python.org/downloads/)

2. **Check Node.js Version**
   ```cmd
   node --version
   ```
   Ensure you have Node.js 18 or higher. If not, download from [nodejs.org](https://nodejs.org/)

3. **Navigate to Project Directory**
   ```cmd
   cd scouts-social-platform
   ```

4. **Create Virtual Environment**
   ```cmd
   python -m venv venv
   ```

5. **Activate Virtual Environment**
   ```cmd
   venv\Scripts\activate.bat
   ```
   You should see `(venv)` in your command prompt

6. **Install Python Dependencies**
   ```cmd
   pip install -r requirements.txt
   ```

7. **Build the Frontend**
   ```cmd
   cd client
   npm install
   npm run build
   cd ..
   ```

8. **Start the Server**
   ```cmd
   python run_server.py
   ```

## Advanced Usage

### Command Line Options

```bash
# Start with default settings (port 5000)
python run_server.py

# Use a custom port
python run_server.py --port 8080

# Disable debug mode (for production)
python run_server.py --no-debug

# Custom host and port
python run_server.py --host 192.168.1.100 --port 3000

# View all options
python run_server.py --help
```

### Development Mode

For frontend development with hot-reload:

**Terminal 1 - Backend:**
```bash
source venv/bin/activate  # macOS/Linux
# OR
venv\Scripts\activate.bat  # Windows

python run_server.py
```

**Terminal 2 - Frontend:**
```bash
cd client
npm run dev
```

Then access the development server at `http://localhost:5173`

For mobile testing during development:
```bash
cd client
npm run dev -- --host
```

Then access at `http://YOUR_IP:5173` from mobile devices.

## Project Structure

```
scouts-social-platform/
├── server/                    # Flask backend application
│   ├── app.py                # Main Flask app with API endpoints
│   ├── config.py             # Configuration settings
│   ├── database.py           # Database manager
│   ├── auth_manager.py       # Authentication and sessions
│   ├── user_manager.py       # User profile management
│   ├── post_manager.py       # Post and reply management
│   ├── media_manager.py      # Video upload and streaming
│   ├── broadcast_manager.py  # WebSocket real-time updates
│   ├── hashtag_manager.py    # Hashtag processing
│   └── test_*.py             # Test files
├── client/                    # React frontend application
│   ├── src/
│   │   ├── components/       # React components
│   │   │   ├── Auth/         # Login/Register
│   │   │   ├── Feed/         # Main feed
│   │   │   ├── Post/         # Post display
│   │   │   ├── Compose/      # Create posts
│   │   │   ├── Profile/      # User profile
│   │   │   └── ...
│   │   ├── context/          # React context providers
│   │   │   ├── AuthContext.jsx
│   │   │   └── WebSocketContext.jsx
│   │   ├── services/         # API and WebSocket services
│   │   └── utils/            # Utility functions
│   ├── public/               # Static assets
│   └── dist/                 # Built frontend (generated)
├── uploads/                   # User-uploaded content
│   ├── videos/               # Video files
│   └── avatars/              # User avatars
├── run_server.py             # Main server startup script
├── setup_and_run.sh          # Complete setup script (macOS/Linux)
├── setup_and_run.bat         # Complete setup script (Windows)
├── start_server.sh           # Quick start script (macOS/Linux)
├── start_server.bat          # Quick start script (Windows)
├── requirements.txt          # Python dependencies
└── README.md                 # This file
```

## Troubleshooting

### Server Won't Start

**Problem:** Python not found or wrong version
```bash
# Check Python version
python3 --version  # macOS/Linux
python --version   # Windows
```
**Solution:** Install Python 3.8+ from [python.org](https://www.python.org/downloads/)

---

**Problem:** Node.js not found
```bash
# Check Node.js version
node --version
```
**Solution:** Install Node.js 18+ from [nodejs.org](https://nodejs.org/)

---

**Problem:** Virtual environment not activated
```
Error: No module named 'flask'
```
**Solution:** Activate the virtual environment:
```bash
source venv/bin/activate      # macOS/Linux
venv\Scripts\activate.bat     # Windows
```
You should see `(venv)` in your prompt.

---

**Problem:** Port already in use
```
Error: Address already in use
```
**Solution:** Use a different port:
```bash
python run_server.py --port 8080
```

On macOS, port 5000 is often used by AirPlay. You can:
- Use a different port (recommended)
- Disable AirPlay Receiver in System Preferences → Sharing

---

**Problem:** Dependencies won't install
**Solution:**
```bash
# Update pip first
pip install --upgrade pip

# Then install dependencies
pip install -r requirements.txt

# On macOS, you may need Xcode Command Line Tools
xcode-select --install
```

---

**Problem:** Frontend build fails
**Solution:**
```bash
cd client

# Delete node_modules and try again
rm -rf node_modules package-lock.json  # macOS/Linux
# OR
rmdir /s node_modules                   # Windows
del package-lock.json                   # Windows

# Reinstall and rebuild
npm install
npm run build
```

### Mobile Devices Can't Connect

**Problem:** Can't reach server from mobile device

**Solutions:**

1. **Verify Same WiFi Network**
   - Both devices must be on the same WiFi network
   - Check WiFi settings on both devices
   - Ensure mobile device is not using cellular data

2. **Check Firewall Settings**
   
   **macOS:**
   - System Preferences → Security & Privacy → Firewall
   - Click "Firewall Options"
   - Ensure Python is allowed to accept incoming connections
   
   **Windows:**
   - Control Panel → Windows Defender Firewall
   - Click "Allow an app through firewall"
   - Ensure Python is allowed for Private networks

3. **Test from Server Computer First**
   - Open browser on server computer
   - Navigate to `http://127.0.0.1:5000`
   - If this works, the issue is network-related
   - If this fails, check server logs for errors

4. **Check Router Settings**
   - Some routers have "AP Isolation" or "Client Isolation" enabled
   - This prevents devices from communicating with each other
   - Check router settings and disable this feature
   - Often found in guest network settings

5. **Try Different Port**
   ```bash
   python run_server.py --port 8080
   ```

6. **Restart Everything**
   - Restart the server
   - Restart your router
   - Restart mobile devices

### Database Issues

**Problem:** Database corruption or errors
```
Error: database disk image is malformed
```

**Solution:** Reset the database (WARNING: This deletes all data):
```bash
# Stop the server first (Ctrl+C)

# macOS/Linux
rm server/scouts_social.db

# Windows
del server\scouts_social.db

# Restart the server
python run_server.py
```

---

**Problem:** Database locked
```
Error: database is locked
```

**Solution:**
- Ensure only one server instance is running
- Close any database browser tools
- Restart the server

### Video Upload Issues

**Problem:** Videos won't upload

**Solutions:**

1. **Check Video Format**
   - Supported formats: mp4, mov, webm
   - Convert unsupported formats using a video converter

2. **Check File Size**
   - Maximum size: 100MB
   - Compress large videos before uploading

3. **Check Disk Space**
   ```bash
   # macOS/Linux
   df -h .
   
   # Windows
   dir
   ```
   Ensure you have sufficient free space

4. **Check Upload Directory**
   - Verify `uploads/videos/` directory exists
   - Ensure it has write permissions

**Problem:** Videos won't play on mobile

**Solutions:**
- Use Safari browser (best compatibility)
- Check video codec (H.264 recommended)
- Try a different video file
- Ensure video is under 100MB

### Performance Issues

**Problem:** Server is slow or unresponsive

**Solutions:**

1. **Check System Resources**
   - Close unnecessary applications
   - Ensure sufficient RAM available
   - Check CPU usage

2. **Reduce Connected Clients**
   - Server is designed for 20-30 concurrent users
   - Limit number of simultaneous connections

3. **Disable Debug Mode**
   ```bash
   python run_server.py --no-debug
   ```

4. **Reset Database for New Sessions**
   - Large databases may slow queries
   - Consider resetting for new Scout sessions

### Common Error Messages

**Error:** `401 Unauthorized`
- Session may have expired
- Logout and login again
- Clear browser cookies

**Error:** `413 Payload Too Large`
- File exceeds maximum size (100MB)
- Compress or reduce file size

**Error:** `500 Internal Server Error`
- Check server logs in terminal
- Look for Python error messages
- Restart the server

## Educational Use

This platform is designed for teaching Scouts about:

- **Social Media Literacy:** Understanding how social platforms work
- **Digital Citizenship:** Responsible online behavior
- **Online Safety:** Privacy and security awareness
- **Content Creation:** Thoughtful posting and engagement
- **Community Building:** Positive interactions and respect

### Lesson Plan Ideas

1. **Introduction Session**
   - Create accounts and explore the interface
   - Discuss similarities to real social media platforms

2. **Posting Practice**
   - Learn about appropriate content and tone
   - Practice writing clear, respectful posts
   - Understand the 280 character limit

3. **Engagement**
   - Practice liking and replying respectfully
   - Discuss the impact of likes and comments
   - Learn about constructive feedback

4. **Privacy Discussion**
   - Discuss what information to share online
   - Talk about profile pictures and personal information
   - Understand the concept of digital footprint

5. **Video Content**
   - Practice creating and sharing video content
   - Discuss video safety and appropriateness
   - Learn about content moderation

6. **Reflection**
   - Review posts and interactions
   - Discuss lessons learned
   - Connect to real-world social media use

## API Endpoints

The server provides a RESTful API at `/api/*`:

### Authentication
- `POST /api/auth/register` - Register new user
- `POST /api/auth/login` - Login user
- `POST /api/auth/logout` - Logout user
- `GET /api/auth/me` - Get current user info

### Users
- `GET /api/users/:id` - Get user profile
- `PUT /api/users/:id` - Update user profile
- `POST /api/users/:id/avatar` - Upload avatar

### Posts
- `GET /api/posts` - Get feed (paginated)
- `GET /api/posts/:id` - Get single post with replies
- `POST /api/posts` - Create new post
- `POST /api/posts/:id/reply` - Reply to post

### Likes
- `POST /api/posts/:id/like` - Like a post
- `DELETE /api/posts/:id/like` - Unlike a post
- `GET /api/posts/:id/likes` - Get like information

### Media
- `POST /api/media/video` - Upload video
- `GET /api/media/video/:id` - Stream video

### Admin (if enabled)
- `GET /api/admin/users` - List all users
- `PUT /api/admin/users/:id/role` - Update user role
- `DELETE /api/admin/users/:id` - Delete user

All endpoints (except auth) require authentication via `Authorization: Bearer <session_id>` header.

## WebSocket Events

Real-time updates are provided via WebSocket:

### Client → Server
- `authenticate` - Authenticate WebSocket connection
- `subscribe_feed` - Subscribe to feed updates
- `request_sync` - Request current state

### Server → Client
- `new_post` - New post created
- `new_reply` - New reply added
- `like_update` - Like/unlike update
- `authenticated` - Authentication successful
- `sync_state` - Current state for reconnection

## Testing

Run the test suite to verify functionality:

```bash
# Activate virtual environment first
source venv/bin/activate  # macOS/Linux
venv\Scripts\activate.bat  # Windows

# Run all tests
python -m pytest server/ -v

# Run specific test file
python -m pytest server/test_auth_user.py -v

# Run with coverage
python -m pytest server/ --cov=server --cov-report=html
```

## Security Notes

This platform is designed for educational use in a controlled environment:

- ✅ No internet connectivity required or used
- ✅ All data stays on the local server
- ✅ Passwords are hashed using bcrypt
- ✅ Sessions are managed with secure tokens
- ✅ CORS configured for local network only

**Note:** This is an educational tool, not production-ready software. Additional security measures would be needed for public deployment.

## Data Management

### Data Storage

All data is stored locally:
- **Database:** `server/scouts_social.db` (SQLite)
- **Videos:** `uploads/videos/`
- **Avatars:** `uploads/avatars/`

Data persists across server restarts.

### Resetting Data

To start fresh for a new Scout session:

```bash
# Stop the server (Ctrl+C)

# Delete the database
rm server/scouts_social.db        # macOS/Linux
del server\scouts_social.db       # Windows

# Optionally delete uploaded files
rm -rf uploads/videos/*           # macOS/Linux
rm -rf uploads/avatars/*          # macOS/Linux
# OR
del /q uploads\videos\*           # Windows
del /q uploads\avatars\*          # Windows

# Restart the server
python run_server.py
```

### Backing Up Data

To save data from a session:

```bash
# Create backup directory
mkdir backup_2024_01_15

# Copy database and uploads
cp server/scouts_social.db backup_2024_01_15/
cp -r uploads/ backup_2024_01_15/
```

## Browser Compatibility

### Recommended
- **iOS Safari** - Primary target, fully tested
- **Chrome** (desktop) - Fully supported
- **Safari** (macOS) - Fully supported

### Supported
- **Firefox** (desktop) - Supported
- **Edge** (desktop) - Supported
- **Chrome** (Android) - Mostly supported

### Notes
- Video playback works best in Safari (iOS and macOS)
- Some features may not work in older browsers
- Mobile experience is optimized for iOS Safari

## Support and Documentation

### Getting Help

1. Check the troubleshooting section above
2. Review error messages displayed by the server
3. Verify all prerequisites are met
4. Ensure devices are on the same WiFi network
5. Check the server logs in the terminal

### Additional Resources

- **Quick Start:** See "Quick Start for Scout Leaders" section above
- **Server Setup:** See "Detailed Installation" section above
- **Development:** See "Development Mode" section above

## Contributing

This is an educational project. Contributions should focus on:
- Improving educational value
- Enhancing safety features
- Better mobile experience
- Clearer documentation
- Bug fixes and stability

## License

This project is licensed under the [Creative Commons Attribution 4.0 International License (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/).

You are free to:
- Use this software for any purpose, including commercial use
- Modify and adapt the code
- Distribute and share the software

Under the following terms:
- **Attribution**: You must give appropriate credit, provide a link to the license, and indicate if changes were made

See the [LICENSE](LICENSE) file for full details.

## Acknowledgments

Built for Scouts to learn about social media in a safe, controlled environment.

### Attribution

If you use this project, please provide attribution by:
- Including a link to this repository
- Mentioning the original author in your documentation or credits
- Indicating any modifications you've made

Example attribution:
```
Based on Scouts Social Platform by [Your Name]
https://github.com/[your-username]/scouts-social-platform
Licensed under CC BY 4.0
```
