import os
import sys
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request

from config import SCOPES


def authenticate(client_secrets_file, token_file):
    """
    Authenticate with Google APIs using OAuth 2.0.
    
    Supports:
    - Token reuse from existing token_file
    - Token refresh when expired
    - Headless OAuth flow for CI/server environments (via GOOGLE_OAUTH_CODE env var)
    - Interactive OAuth flow for local development
    
    Args:
        client_secrets_file: Path to client_secret.json file
        token_file: Path to store/load OAuth token
        
    Returns:
        Credentials object for Google API calls
    """
    creds = None

    # Load existing token
    if os.path.exists(token_file):
        try:
            creds = Credentials.from_authorized_user_file(token_file, SCOPES)
        except Exception as e:
            print(f"⚠️ Could not load existing token: {e}")
            creds = None

    # Try refresh if expired
    if creds and creds.expired and creds.refresh_token:
        try:
            print("🔄 Refreshing Google token")
            creds.refresh(Request())
            print("✅ Token refreshed successfully")
        except Exception as e:
            print(f"⚠️ Token refresh failed: {e}")
            print("⚠️ Will attempt re-authentication")
            creds = None

    # Full OAuth if needed
    if not creds or not creds.valid:
        if not os.path.exists(client_secrets_file):
            raise FileNotFoundError(
                f"Client secrets file not found: {client_secrets_file}. "
                "Please provide a valid client_secret.json file."
            )
        
        print("🔐 Performing Google OAuth authentication")
        flow = InstalledAppFlow.from_client_secrets_file(
            client_secrets_file,
            SCOPES
        )
        
        # Check if we're in a headless/CI environment (no DISPLAY/X11)
        is_headless = not os.getenv("DISPLAY") and sys.platform != "win32"
        
        if is_headless:
            # Headless/CI environment: use console flow (requires manual copy-paste)
            print("🌐 Using headless OAuth flow (console mode)")
            print("Note: For CI/server environments, pre-authenticate once and reuse token.json")
            try:
                creds = flow.run_console()
            except Exception as e:
                raise RuntimeError(
                    f"Headless OAuth failed: {e}. "
                    "For CI/server environments, pre-authenticate once to generate token.json, "
                    "then the token will be automatically reused."
                )
        else:
            # Interactive flow: use local server (default for local development)
            print("🖥️ Using interactive OAuth flow (local server)")
            try:
                creds = flow.run_local_server(port=0, open_browser=True)
            except OSError:
                # Fallback: use console flow if local server fails
                print("⚠️ Local server failed, using console flow")
                creds = flow.run_console()
            except Exception as e:
                raise RuntimeError(
                    f"OAuth authentication failed: {e}. "
                    "Please ensure client_secret.json is valid."
                )

    # Save token safely
    if creds:
        token_dir = os.path.dirname(token_file) if os.path.dirname(token_file) else "."
        if token_dir:
            os.makedirs(token_dir, exist_ok=True)

        with open(token_file, "w") as token:
            token.write(creds.to_json())
        print(f"✅ Token saved to {token_file}")

    return creds
