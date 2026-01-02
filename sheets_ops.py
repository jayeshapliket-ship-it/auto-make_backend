import time
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from google_auth import authenticate
from utils import log_step
from config import DEFAULT_SHEET_ID, DEFAULT_SHEET_NAME

# from google_auth import authenticate
# from config import (
#     SPREADSHEET_ID,
#     SHEET_NAME,
#     APP_NAME,
#     PLATFORM,
#     ENVIRONMENT,
#     UPLOADED_BY,
#     GIT_BRANCH
# )

HEADERS = [
    "Release Date",
    "Release Time",
    "App Name",
    "Platform",
    "Environment",
    "Version Name",
    "Build Number",
    "Release Type",
    "Git Branch",
    "Commit Hash",
    "Build Status",
    "Artifact Type",
    "File Name",
    "File Size (MB)",
    "Download Link",
    "Uploaded By",
    "QA Status",
    "Approved By",
    "Release Notes",
    "Remarks"
]


def ensure_sheet_exists(sheets_service, sheet_name, sheet_id):
    """
    Check if the sheet tab exists in the spreadsheet.
    If not, create it.
    """
    try:
        log_step("sheet_setup", "info", f"Checking if sheet tab '{sheet_name}' exists")
        
        # Get spreadsheet metadata
        spreadsheet = sheets_service.spreadsheets().get(
            spreadsheetId=sheet_id
        ).execute()
        
        # Check if our sheet exists
        sheets = spreadsheet.get('sheets', [])
        sheet_exists = any(
            sheet['properties']['title'] == sheet_name 
            for sheet in sheets
        )
        
        if sheet_exists:
            log_step("sheet_setup", "info", f"Sheet tab '{sheet_name}' already exists")
            return
        
        # Create the sheet if it doesn't exist
        log_step("sheet_setup", "info", f"Creating new sheet tab '{sheet_name}'")
        sheets_service.spreadsheets().batchUpdate(
            spreadsheetId=sheet_id,
            body={
                "requests": [{
                    "addSheet": {
                        "properties": {
                            "title": sheet_name,
                            "gridProperties": {
                                "rowCount": 1000,
                                "columnCount": 20
                            }
                        }
                    }
                }]
            }
        ).execute()
        log_step("sheet_setup", "success", f"Sheet tab '{sheet_name}' created successfully")
        
    except HttpError as e:
        log_step("sheet_setup", "failed", f"Error checking/creating sheet: {e}")
        raise


def ensure_header_row(sheets_service, sheet_name, sheet_id):
    """
    Check if header row exists in the sheet.
    If not, add it.
    """
    try:
        log_step("sheet_setup", "info", "Checking for header row")
        
        range_name = f"'{sheet_name}'!A1:T1"
        result = sheets_service.spreadsheets().values().get(
            spreadsheetId=sheet_id,
            range=range_name
        ).execute()

        # Check if headers exist
        values = result.get("values", [])
        
        if values and len(values[0]) > 0:
            log_step("sheet_setup", "info", "Headers already exist")
            return
        
        # Add headers if they don't exist
        log_step("sheet_setup", "info", "Adding header row to Google Sheet")
        sheets_service.spreadsheets().values().update(
            spreadsheetId=sheet_id,
            range=f"'{sheet_name}'!A1",
            valueInputOption="USER_ENTERED",
            body={"values": [HEADERS]}
        ).execute()
        log_step("sheet_setup", "success", "Headers added successfully")
        
    except HttpError as e:
        log_step("sheet_setup", "failed", f"Error with headers: {e}")
        raise


# def append_release_row(upload_result):
#     """
#     Append APK release information to the Google Sheet.
    
#     Args:
#         upload_result (dict): Dictionary containing:
#             - apk_name (str): Name of the APK file
#             - apk_size_mb (float): Size of the APK in MB
#             - download_link (str): Download URL for the APK
    
#     Returns:
#         None
#     """
    
#     print("\n" + "="*50)
#     print("📄 UPDATING GOOGLE SHEET")
#     print("="*50)

#     try:
#         # Authenticate and build service
#         creds = authenticate()
#         sheets_service = build("sheets", "v4", credentials=creds)

#         # Step 1: Ensure the sheet tab exists
#         ensure_sheet_exists(sheets_service)
        
#         # Step 2: Ensure headers are in place
#         ensure_header_row(sheets_service)

#         # Step 3: Prepare the data row
#         print("📝 Preparing release data...")
        
#         now_date = time.strftime("%Y-%m-%d")
#         now_time = time.strftime("%H:%M:%S")

#         values = [[
#             now_date,                           # Release Date
#             now_time,                           # Release Time
#             APP_NAME,                           # App Name
#             PLATFORM,                           # Platform
#             ENVIRONMENT,                        # Environment
#             "",                                 # Version Name (empty for now)
#             "",                                 # Build Number (empty for now)
#             "Release",                          # Release Type
#             GIT_BRANCH,                         # Git Branch
#             "",                                 # Commit Hash (empty for now)
#             "Success",                          # Build Status
#             "APK",                              # Artifact Type
#             upload_result["apk_name"],         # File Name
#             upload_result["apk_size_mb"],      # File Size (MB)
#             upload_result["download_link"],    # Download Link
#             UPLOADED_BY,                        # Uploaded By
#             "Pending",                          # QA Status
#             "",                                 # Approved By (empty)
#             "",                                 # Release Notes (empty)
#             ""                                  # Remarks (empty)
#         ]]

#         # Step 4: Append the row to the sheet
#         print("💾 Appending data to sheet...")
        
#         sheets_service.spreadsheets().values().append(
#             spreadsheetId=SPREADSHEET_ID,
#             range=f"'{SHEET_NAME}'!A:T",
#             valueInputOption="USER_ENTERED",
#             insertDataOption="INSERT_ROWS",
#             body={"values": values}
#         ).execute()

#         print("✅ Google Sheet updated successfully!")
#         print(f"   → Date: {now_date} {now_time}")
#         print(f"   → File: {upload_result['apk_name']}")
#         print(f"   → Size: {upload_result['apk_size_mb']} MB")
#         print("="*50 + "\n")
        
#     except HttpError as e:
#         print(f"\n❌ HTTP Error occurred: {e}")
#         print(f"   Details: {e.error_details if hasattr(e, 'error_details') else 'No details available'}")
#         raise
#     except Exception as e:
#         print(f"\n❌ Unexpected error: {e}")
#         raise

def append_release_row(data):
    """
    Append APK release information to Google Sheet.
    
    Args:
        data (dict): Must contain keys:
            - client_secrets_file: Path to client_secret.json (optional, uses default)
            - token_file: Path to token.json (optional, uses default)
            - sheet_id: Google Sheets spreadsheet ID (optional, uses default from config)
            - sheet_name: Name of the sheet tab (optional, uses default from config)
            - release_date, release_time, app_name, platform, environment, etc.
    
    Returns:
        dict with status and sheet info
    """
    start_time = time.time()
    log_step("sheet_update", "start", "Updating Google Sheet with release information")
    
    # Get configuration with defaults
    client_secrets_file = data.get("client_secrets_file") or ""
    token_file = data.get("token_file") or ""
    sheet_name = data.get("sheet_name") or DEFAULT_SHEET_NAME
    sheet_id = data.get("sheet_id") or DEFAULT_SHEET_ID
    
    if not sheet_id:
        raise ValueError("sheet_id is required (not provided and no default configured)")
    if not client_secrets_file:
        raise ValueError("client_secrets_file is required")
    if not token_file:
        raise ValueError("token_file is required")

    try:
        log_step("sheet_update", "info", f"Authenticating with Google Sheets (sheet: {sheet_name})")
        creds = authenticate(client_secrets_file, token_file)
        sheets_service = build("sheets", "v4", credentials=creds)

        log_step("sheet_update", "info", "Ensuring sheet tab and headers exist")
        ensure_sheet_exists(sheets_service, sheet_name, sheet_id)
        ensure_header_row(sheets_service, sheet_name, sheet_id)

        log_step("sheet_update", "info", "Preparing release data row")
        values = [[
            data.get("release_date", ""),
            data.get("release_time", ""),
            data.get("app_name", ""),
            data.get("platform", ""),
            data.get("environment", ""),
            data.get("version_name", ""),
            data.get("build_number", ""),
            data.get("release_type", "Release"),
            data.get("git_branch", ""),
            data.get("commit_hash", ""),
            data.get("build_status", "Success"),
            data.get("artifact_type", "APK"),
            data.get("apk_name", ""),
            data.get("apk_size_mb", ""),
            data.get("download_link", ""),
            data.get("uploaded_by", ""),
            data.get("qa_status", "Pending"),
            data.get("approved_by", ""),
            data.get("release_notes", ""),
            data.get("remarks", "")
        ]]

        log_step("sheet_update", "info", "Appending row to Google Sheet")
        result = sheets_service.spreadsheets().values().append(
            spreadsheetId=sheet_id,
            range=f"'{sheet_name}'!A:T",
            valueInputOption="USER_ENTERED",
            insertDataOption="INSERT_ROWS",
            body={"values": values}
        ).execute()

        end_time = time.time()
        duration = end_time - start_time
        
        rows_appended = result.get("updates", {}).get("updatedRows", 1)
        log_step("sheet_update", "success", 
                f"Row appended to sheet '{sheet_name}' (APK: {data.get('apk_name')})", 
                duration)
        
        return {
            "sheet_id": sheet_id,
            "sheet_name": sheet_name,
            "rows_appended": rows_appended
        }

    except HttpError as e:
        end_time = time.time()
        duration = end_time - start_time
        error_msg = f"Google Sheets API error: {e}"
        log_step("sheet_update", "failed", error_msg, duration)
        raise RuntimeError(error_msg) from e
    except Exception as e:
        end_time = time.time()
        duration = end_time - start_time
        error_msg = f"Sheet update failed: {e}"
        log_step("sheet_update", "failed", error_msg, duration)
        raise
