import os
import time
import subprocess
from pathlib import Path

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.auth.transport.requests import Request


# ================= CONFIG =================

FLUTTER_PROJECT_PATH = "/Users/hardik/Desktop/Work/Flutter Projects/Current/CBT/Code/lesha_mobile"
APK_RELATIVE_PATH = "build/app/outputs/flutter-apk/app-release.apk"

GIT_BRANCH = "feature/R1/issue_fixing"

# 🔐 Google credentials (ABSOLUTE PATHS)
CLIENT_SECRETS_FILE = "client_secret.json"
TOKEN_FILE = "/Users/hardik/keys/google-drive/token.json"

SCOPES = ["https://www.googleapis.com/auth/drive.file"]
DRIVE_FOLDER_ID = "1loWpKn_HFqeLEKt2p0Uk-R6Q3Nq87xtB"

# =========================================


def run_cmd(cmd, cwd=None):
    print(f"➡️ Running: {' '.join(cmd)}")
    subprocess.run(cmd, cwd=cwd, check=True)


# ================== GIT OPERATIONS ==================
def git_update():
    print("🔁 Git fetch, checkout branch, and pull latest changes")
    run_cmd(["git", "fetch"], cwd=FLUTTER_PROJECT_PATH)
    run_cmd(["git", "checkout", GIT_BRANCH], cwd=FLUTTER_PROJECT_PATH)
    run_cmd(["git", "pull", "origin", GIT_BRANCH], cwd=FLUTTER_PROJECT_PATH)


# ================== FLUTTER BUILD ==================
def flutter_build_apk():
    print("🏗 Building Flutter APK (release) using FVM")
    run_cmd(["fvm", "flutter", "clean"], cwd=FLUTTER_PROJECT_PATH)
    run_cmd(["fvm", "flutter", "pub", "get"], cwd=FLUTTER_PROJECT_PATH)
    run_cmd(["fvm", "flutter", "build", "apk", "--release"], cwd=FLUTTER_PROJECT_PATH)


# ================== GOOGLE DRIVE ==================
def authenticate():
    """Authenticate with Google Drive and return credentials using token.json if possible."""
    creds = None

    # 1️⃣ Load token.json if exists
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    # 2️⃣ Refresh if expired
    if creds and creds.expired and creds.refresh_token:
        print("🔄 Refreshing existing token...")
        creds.refresh(Request())

    # 3️⃣ If no valid credentials, do full OAuth login
    if not creds or not creds.valid:
        if not os.path.exists(CLIENT_SECRETS_FILE):
            raise FileNotFoundError(f"client_secret.json not found at {CLIENT_SECRETS_FILE}")

        print("🔐 Performing new authentication via browser...")
        flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRETS_FILE, SCOPES)
        creds = flow.run_local_server(port=0)

    # 4️⃣ Save updated token.json
    os.makedirs(os.path.dirname(TOKEN_FILE), exist_ok=True)
    with open(TOKEN_FILE, "w") as token:
        token.write(creds.to_json())

    return creds


def upload_apk_to_drive():
    print("☁ Uploading APK to Google Drive")

    apk_path = Path(FLUTTER_PROJECT_PATH) / APK_RELATIVE_PATH
    if not apk_path.exists():
        raise FileNotFoundError(f"APK not found at: {apk_path}")

    apk_size_mb = apk_path.stat().st_size / (1024 * 1024)
    print(f"📱 APK size: {apk_size_mb:.2f} MB")

    creds = authenticate()
    drive_service = build("drive", "v3", credentials=creds)

    apk_name = f"app-release-{time.strftime('%Y%m%d-%H%M%S')}.apk"
    file_metadata = {"name": apk_name, "parents": [DRIVE_FOLDER_ID]}

    media = MediaFileUpload(str(apk_path),
                            mimetype="application/vnd.android.package-archive",
                            resumable=True)

    request = drive_service.files().create(body=file_metadata,
                                           media_body=media,
                                           fields="id")

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"⬆ Upload progress: {int(status.progress() * 100)}%")

    file_id = response["id"]

    # Make file public
    drive_service.permissions().create(fileId=file_id,
                                       body={"type": "anyone", "role": "reader"}).execute()

    download_link = f"https://drive.google.com/uc?id={file_id}&export=download"
    print("✅ APK uploaded successfully")
    print(f"🔗 Download link:\n{download_link}")


# ================== MAIN ==================
if __name__ == "__main__":
    try:
        git_update()
        flutter_build_apk()
        upload_apk_to_drive()
    except subprocess.CalledProcessError as e:
        print("❌ Command failed")
        print(e)
    except Exception as e:
        print("❌ Error")
        print(e)
