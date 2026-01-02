# Flutter APK Release Automation - Web Interface

A simple, lightweight web interface for the Flutter APK Release Automation Flask backend.

## Features

- ✅ API Health Check
- 🔨 Build Flutter APK
- ☁️ Upload APK to Google Drive
- 📄 Append Release Data to Google Sheets
- 🚀 One-Click Complete Release Pipeline

## Prerequisites

1. **Flask Backend Running**: The Flask API server must be running on `http://localhost:5000` (or configure a different URL)
2. **Modern Web Browser**: Chrome, Firefox, Safari, or Edge (with JavaScript enabled)

## Quick Start

### Step 1: Start the Flask Backend

```bash
# Activate virtual environment (if using one)
source venv/bin/activate  # On macOS/Linux
# OR
venv\Scripts\activate  # On Windows

# Install dependencies (if not already installed)
pip install -r requirements.txt

# Start the Flask server
python app.py
```

The backend should now be running at `http://localhost:5000`

### Step 2: Open the Web Interface

You have two options:

#### Option A: Open Directly in Browser
Simply double-click `index.html` or open it directly in your browser:
- **macOS**: `open index.html`
- **Windows**: Double-click `index.html`
- **Linux**: `xdg-open index.html`

#### Option B: Use a Simple HTTP Server (Recommended)

For better compatibility and to avoid CORS issues, use a simple HTTP server:

**Python 3:**
```bash
python -m http.server 8000
```
Then open: `http://localhost:8000/index.html`

**Python 2:**
```bash
python -m SimpleHTTPServer 8000
```
Then open: `http://localhost:8000/index.html`

**Node.js (if installed):**
```bash
npx http-server -p 8000
```
Then open: `http://localhost:8000/index.html`

### Step 3: Configure API URL (if needed)

If your Flask backend is running on a different host/port, update the **API Base URL** field at the top of the web interface.

## Usage Guide

### 1. API Status Check

- Click the **"Check API Health"** button
- The interface will display whether the backend is running

### 2. Build APK

**Required Fields:**
- **Flutter Project Path**: Full path to your Flutter project directory

**Optional Fields:**
- **APK Name**: Custom APK name (if empty, will auto-generate from `pubspec.yaml`)

**Example:**
```
Flutter Project Path: /Users/hardik/Desktop/my_flutter_app
APK Name: my-app-v1.0.0.apk (or leave empty)
```

### 3. Upload APK to Google Drive

**Required Fields:**
- **APK File Path**: Full path to the APK file to upload
- **APK Name**: Name for the file in Google Drive
- **Client Secrets File**: Path to `client_secret.json`
- **Token File**: Path to `token.json`

**Example:**
```
APK File Path: /Users/hardik/Desktop/my_app.apk
APK Name: my-app-v1.0.0.apk
Client Secrets File: client_secret.json
Token File: token.json
```

### 4. Append Google Sheet Row

**Required Fields:**
- **Sheet ID**: Google Sheets spreadsheet ID
- **Client Secrets File**: Path to `client_secret.json`
- **Token File**: Path to `token.json`

**Optional Fields:**
- Sheet Name, App Name, Platform, Environment, Version Name, Build Number, Git Branch, Uploaded By, Release Notes

### 5. One-Click Release Pipeline

This is the **recommended** method for complete releases. It combines:
1. Building the APK
2. Uploading to Google Drive
3. Logging to Google Sheets

**Required Fields:**
- **Project Path**: Flutter project directory
- **Client Secrets File**: Path to `client_secret.json`
- **Token File**: Path to `token.json`

**Optional Fields:**
- All other fields have defaults or are optional

**Features:**
- ✅ Step-by-step progress indicators
- ✅ Automatic version detection from `pubspec.yaml`
- ✅ Automatic git branch and commit hash detection
- ✅ Detailed logs for troubleshooting
- ✅ Download link after successful upload

## Configuration Tips

### Using Environment Variables

You can set default values using environment variables (configured in `config.py`):

```bash
export DRIVE_FOLDER_ID="your-folder-id"
export SHEET_ID="your-sheet-id"
export SHEET_NAME="Releases"
export ENVIRONMENT="production"
export CLIENT_SECRETS_FILE="client_secret.json"
export TOKEN_FILE="token.json"
```

If these are set, you can leave corresponding fields empty in the web interface.

### Google OAuth Setup

1. Create a Google Cloud Project
2. Enable Google Drive API and Google Sheets API
3. Create OAuth 2.0 credentials
4. Download `client_secret.json`
5. First authentication will open a browser window to authorize
6. Token will be saved in `token.json` for future use

## Troubleshooting

### Backend Not Responding

- Ensure Flask server is running: `python app.py`
- Check the API URL in the web interface matches your server
- Check browser console for CORS errors (use HTTP server instead of file://)

### Build Failures

- Verify Flutter is installed and in PATH
- Check project path is correct
- Ensure Flutter project is valid

### Upload Failures

- Verify Google OAuth credentials are correct
- Check that `client_secret.json` and `token.json` paths are correct
- Ensure token is not expired (will auto-refresh if possible)

### Sheet Update Failures

- Verify Sheet ID and Sheet Name are correct
- Check that the service account has access to the spreadsheet
- Ensure headers exist in the sheet (will be auto-created)

## Browser Compatibility

- ✅ Chrome 60+
- ✅ Firefox 55+
- ✅ Safari 11+
- ✅ Edge 79+

## File Structure

```
autoupload/
├── index.html              # Web interface (this file)
├── app.py                  # Flask backend entry point
├── api.py                  # API routes
├── config.py               # Configuration
├── utils.py                # Utilities
├── flutter_ops.py          # Build operations
├── drive_uploader.py       # Drive upload
├── sheets_ops.py           # Sheets operations
└── google_auth.py          # OAuth authentication
```

## Security Notes

- ⚠️ This interface is for **local use only** or behind a secure network
- ⚠️ Do not expose the Flask backend to the public internet without authentication
- ⚠️ Keep `client_secret.json` and `token.json` secure and never commit them to version control

## Support

For issues or questions:
1. Check the browser console for errors
2. Check Flask backend logs
3. Verify all paths and credentials are correct

