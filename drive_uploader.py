import time
from pathlib import Path
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from googleapiclient.errors import HttpError
from config import DEFAULT_DRIVE_FOLDER_ID
from google_auth import authenticate
from utils import log_step


def delete_old_apk(drive_service, folder_id, apk_name):
    """
    Delete old APK file with the same name from Google Drive folder.
    
    Args:
        drive_service: Google Drive API service object
        folder_id: Google Drive folder ID
        apk_name: Name of the APK file to search and delete
        
    Returns:
        bool: True if file was found and deleted, False otherwise
    """
    try:
        log_step("upload", "info", f"Checking for existing APK: {apk_name}")
        
        # Search for files with the same name in the folder
        query = f"name='{apk_name}' and '{folder_id}' in parents and trashed=false"
        results = drive_service.files().list(
            q=query,
            fields="files(id, name)",
            pageSize=10
        ).execute()
        
        files = results.get("files", [])
        
        if files:
            for file in files:
                file_id = file["id"]
                log_step("upload", "info", f"Deleting old APK: {file['name']} (ID: {file_id})")
                drive_service.files().delete(fileId=file_id).execute()
            log_step("upload", "success", f"Deleted {len(files)} old APK file(s)")
            return True
        else:
            log_step("upload", "info", "No existing APK found with the same name")
            return False
            
    except HttpError as e:
        log_step("upload", "warning", f"Error while checking/deleting old APK: {e}")
        # Don't fail the upload if deletion fails
        return False


def upload_apk(apk_path, apk_name, client_secrets_file, token_file, drive_folder_id=None, delete_old=True):
    """
    Upload APK to Google Drive with the exact apk_name provided.
    
    Args:
        apk_path: Path to the APK file
        apk_name: Name for the APK file in Drive
        client_secrets_file: Path to client_secret.json
        token_file: Path to token.json
        drive_folder_id: Google Drive folder ID (optional, uses default from config if not provided)
        delete_old: Whether to delete old APK with same name (default: True)
        
    Returns:
        dict with apk_name, apk_size_mb, download_link, file_id
    """
    start_time = time.time()
    log_step("upload", "start", f"Uploading APK to Google Drive: {apk_name}")

    if not isinstance(apk_path, Path):
        apk_path = Path(apk_path)
    
    if not apk_path.exists():
        raise FileNotFoundError(f"APK not found: {apk_path}")

    apk_size_mb = apk_path.stat().st_size / (1024 * 1024)
    
    # Use provided folder_id or default
    folder_id = drive_folder_id or DEFAULT_DRIVE_FOLDER_ID
    if not folder_id:
        raise ValueError("drive_folder_id is required (not provided and no default configured)")

    log_step("upload", "info", f"Authenticating with Google Drive (folder: {folder_id})")
    creds = authenticate(client_secrets_file, token_file)
    drive_service = build("drive", "v3", credentials=creds)

    # Delete old APK if requested
    if delete_old:
        delete_old_apk(drive_service, folder_id, apk_name)

    # Upload the APK
    log_step("upload", "info", f"Uploading {apk_name} ({apk_size_mb:.2f} MB)")
    media = MediaFileUpload(
        str(apk_path),
        mimetype="application/vnd.android.package-archive",
        resumable=True
    )

    try:
        file = drive_service.files().create(
            body={"name": apk_name, "parents": [folder_id]},
            media_body=media,
            fields="id, name, webViewLink"
        ).execute()

        file_id = file["id"]
        log_step("upload", "info", f"APK uploaded, file ID: {file_id}")

        # Make file publicly readable
        log_step("upload", "info", "Setting file permissions to public read")
        drive_service.permissions().create(
            fileId=file_id,
            body={"type": "anyone", "role": "reader"}
        ).execute()

        download_link = f"https://drive.google.com/uc?id={file_id}&export=download"

        end_time = time.time()
        duration = end_time - start_time
        
        result = {
            "apk_name": apk_name,
            "apk_size_mb": round(apk_size_mb, 2),
            "download_link": download_link,
            "file_id": file_id,
            "folder_id": folder_id
        }
        
        log_step("upload", "success", f"Upload completed: {download_link}", duration)
        return result
        
    except HttpError as e:
        end_time = time.time()
        duration = end_time - start_time
        error_msg = f"Google Drive API error: {e}"
        log_step("upload", "failed", error_msg, duration)
        raise RuntimeError(error_msg) from e
    except Exception as e:
        end_time = time.time()
        duration = end_time - start_time
        error_msg = f"Upload failed: {e}"
        log_step("upload", "failed", error_msg, duration)
        raise
