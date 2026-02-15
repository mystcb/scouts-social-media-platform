# Quick Start Guide - Scouts Social Platform Client

## Prerequisites

- Node.js 18+ installed
- Server running (see main project README)

## Setup Steps

### 1. Install Dependencies

```bash
cd client
npm install
```

### 2. Configure API URL

Create a `.env` file:

```bash
cp .env.example .env
```

Edit `.env` and update the API URL to match your server's address:

```
VITE_API_URL=http://192.168.1.100:5000
```

Replace `192.168.1.100` with your computer's local IP address.

### 3. Start Development Server

For desktop testing:
```bash
npm run dev
```

For mobile device access:
```bash
npm run dev -- --host
```

### 4. Access the App

- **Desktop**: Open `http://localhost:5173`
- **Mobile**: Open `http://YOUR_IP:5173` (e.g., `http://192.168.1.100:5173`)

## Usage

1. **Register**: Create a new account with username and password
2. **Login**: Sign in with your credentials
3. **Create Post**: Click the ✏️ button to compose a new post
4. **Add Video**: Use the video button in compose to upload videos
5. **Like Posts**: Click the heart icon on any post
6. **View Replies**: Click the reply count to see conversations
7. **Edit Profile**: Navigate to Profile to customize your avatar

## Mobile Testing

The app is optimized for iOS Safari. To test on your iPhone/iPad:

1. Ensure your mobile device is on the same WiFi network
2. Start the dev server with `--host` flag
3. Open Safari on your device
4. Navigate to `http://YOUR_COMPUTER_IP:5173`

## Troubleshooting

**Can't connect from mobile device:**
- Verify both devices are on the same WiFi network
- Check firewall settings allow connections on port 5173
- Ensure you're using the correct IP address

**Videos won't play:**
- Check video format (MP4, MOV, WebM supported)
- Ensure file size is under 100MB
- Verify server is running and accessible

**Login fails:**
- Verify server is running
- Check API URL in `.env` is correct
- Ensure server is accessible from your device
