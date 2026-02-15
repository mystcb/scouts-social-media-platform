# Scouts Social Platform - Client

React-based mobile-first web client for the Scouts Social Platform.

## Setup

1. Install dependencies:
```bash
npm install
```

2. Configure the API URL:
```bash
cp .env.example .env
```

Edit `.env` and set `VITE_API_URL` to your server's local network address (e.g., `http://192.168.1.100:5000`).

## Development

Start the development server:
```bash
npm run dev
```

The app will be available at `http://localhost:5173`.

## Building for Production

Build the app:
```bash
npm run build
```

The built files will be in the `dist` directory.

## Mobile Access

To access from mobile devices on the same WiFi network:

1. Start the dev server with `--host` flag:
```bash
npm run dev -- --host
```

2. Access the app using your computer's local IP address (e.g., `http://192.168.1.100:5173`)

## Features

- User authentication (login/register)
- Create posts with text and video
- Like posts
- Reply to posts
- User profiles with avatar customization
- Real-time updates via WebSocket
- Mobile-responsive design optimized for iOS Safari

## Browser Support

- iOS Safari (primary target)
- Chrome/Safari on desktop
- Modern mobile browsers
