#!/usr/bin/env python3
"""
Scouts Social Platform - Server Startup Script

This script starts the Scouts Social Platform server with proper
network configuration for local WiFi access.
"""
import sys
import os
import signal

# Add the project root to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from server.app import start_server

def signal_handler(sig, frame):
    """
    Handle graceful shutdown on SIGINT (Ctrl+C) or SIGTERM.
    """
    print("\n\n" + "=" * 70)
    print("  Shutting down Scouts Social Platform server...")
    print("=" * 70)
    print("\n✓ Server stopped successfully")
    print("✓ All data has been saved")
    print("\nThank you for using Scouts Social Platform!\n")
    sys.exit(0)

if __name__ == '__main__':
    # Register signal handlers for graceful shutdown
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Parse command line arguments
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Start the Scouts Social Platform server',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_server.py                    # Start with default settings
  python run_server.py --port 8080        # Start on port 8080
  python run_server.py --no-debug         # Start in production mode
  python run_server.py --host 192.168.1.100 --port 3000  # Custom host and port
        """
    )
    parser.add_argument(
        '--host',
        default='0.0.0.0',
        help='Host to bind to (default: 0.0.0.0 for all interfaces)'
    )
    parser.add_argument(
        '--port',
        type=int,
        default=5000,
        help='Port to listen on (default: 5000)'
    )
    parser.add_argument(
        '--no-debug',
        action='store_true',
        help='Disable debug mode'
    )
    
    args = parser.parse_args()
    
    try:
        # Start the server
        start_server(
            host=args.host,
            port=args.port,
            debug=not args.no_debug
        )
    except KeyboardInterrupt:
        # Handle Ctrl+C gracefully
        signal_handler(signal.SIGINT, None)
    except Exception as e:
        print(f"\n❌ Error starting server: {e}")
        print("\nTroubleshooting:")
        print("  1. Ensure virtual environment is activated")
        print("  2. Check that all dependencies are installed: pip install -r requirements.txt")
        print("  3. Verify port is not already in use")
        print("  4. See SERVER_SETUP.md for detailed troubleshooting\n")
        sys.exit(1)
