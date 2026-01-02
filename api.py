# api.py
import time
from datetime import datetime
from flask import Blueprint, request, jsonify
from flutter_ops import build_apk
from sheets_ops import append_release_row
from drive_uploader import upload_apk
from pathlib import Path
from config import (
    DEFAULT_DRIVE_FOLDER_ID,
    DEFAULT_CLIENT_SECRETS_FILE,
    DEFAULT_TOKEN_FILE,
    DEFAULT_SHEET_ID,
    DEFAULT_SHEET_NAME,
    DEFAULT_ENVIRONMENT
)
from utils import log_step, get_git_info, read_pubspec_version

api = Blueprint("api", __name__)

@api.route("/build-apk", methods=["POST"])
def build_apk_endpoint():
    data = request.get_json()
    project_path = data.get("project_path")
    apk_name = data.get("apk_name", "app-release.apk")

    if not project_path:
        return jsonify({"status": "failed", "error": "project_path is required"}), 400

    result = build_apk(project_path, apk_name)
    return jsonify(result)


@api.route("/drive-upload-apk", methods=["POST"])
def upload_apk_endpoint():
    data = request.get_json()

    apk_path = data.get("apk_path")
    apk_name = data.get("apk_name")
    client_secrets_file = data.get("client_secrets_file")
    token_file = data.get("token_file")

    result = upload_apk(
        Path(apk_path),
        apk_name,
        client_secrets_file,
        token_file
    )
    return jsonify({"status": "success", "data": result})


@api.route("/append-sheet-row", methods=["POST"])
def append_sheet_row_endpoint():
    data = request.get_json()
    append_release_row(data)
    return jsonify({"status": "success"})


@api.route("/release-apk", methods=["POST"])
def release_apk_endpoint():
    """
    Complete APK release pipeline: Build -> Upload -> Log to Sheets
    
    Request body (JSON):
    Required:
        - project_path: Path to Flutter project root
        
    Optional (will use defaults from config/env if not provided):
        - apk_name: Custom APK name (auto-generated from pubspec.yaml if not provided)
        - client_secrets_file: Path to client_secret.json
        - token_file: Path to token.json
        - drive_folder_id: Google Drive folder ID
        - sheet_id: Google Sheets spreadsheet ID
        - sheet_name: Google Sheets tab name
        - environment: Environment name (dev, staging, production)
        - app_name: Application name
        - platform: Platform name (default: "Android")
        - uploaded_by: Name of person/system triggering release
        - release_type: Type of release (default: "Release")
        - delete_old_apk: Whether to delete old APK with same name (default: true)
        - release_notes: Release notes
        - remarks: Additional remarks
    
    Returns:
        Unified JSON response with status, steps, data, and duration
    """
    pipeline_start_time = time.time()
    log_step("pipeline", "start", "Starting APK release pipeline")
    
    # Initialize response structure
    response = {
        "status": "pending",
        "step": None,
        "steps": {},
        "data": {},
        "error": None,
        "duration_sec": 0
    }
    
    try:
        # Parse and validate input
        data = request.get_json() or {}
        
        # Required parameters
        project_path = data.get("project_path")
        if not project_path:
            response.update({
                "status": "failed",
                "step": "validation",
                "error": "project_path is required"
            })
            return jsonify(response), 400
        
        project_path = Path(project_path).resolve()
        if not project_path.exists():
            response.update({
                "status": "failed",
                "step": "validation",
                "error": f"Project path does not exist: {project_path}"
            })
            return jsonify(response), 400
        
        # Optional parameters with defaults
        apk_name = data.get("apk_name")
        client_secrets_file = data.get("client_secrets_file") or DEFAULT_CLIENT_SECRETS_FILE
        token_file = data.get("token_file") or DEFAULT_TOKEN_FILE
        drive_folder_id = data.get("drive_folder_id") or DEFAULT_DRIVE_FOLDER_ID
        sheet_id = data.get("sheet_id") or DEFAULT_SHEET_ID
        sheet_name = data.get("sheet_name") or DEFAULT_SHEET_NAME
        environment = data.get("environment") or DEFAULT_ENVIRONMENT
        app_name = data.get("app_name") or "Flutter App"
        platform = data.get("platform") or "Android"
        uploaded_by = data.get("uploaded_by") or "API"
        release_type = data.get("release_type") or "Release"
        delete_old_apk = data.get("delete_old_apk", True)
        release_notes = data.get("release_notes", "")
        remarks = data.get("remarks", "")
        
        # Validate required configuration
        if not client_secrets_file:
            response.update({
                "status": "failed",
                "step": "validation",
                "error": "client_secrets_file is required (not provided and no default configured)"
            })
            return jsonify(response), 400
        
        if not token_file:
            response.update({
                "status": "failed",
                "step": "validation",
                "error": "token_file is required (not provided and no default configured)"
            })
            return jsonify(response), 400
        
        if not drive_folder_id:
            response.update({
                "status": "failed",
                "step": "validation",
                "error": "drive_folder_id is required (not provided and no default configured)"
            })
            return jsonify(response), 400
        
        if not sheet_id:
            response.update({
                "status": "failed",
                "step": "validation",
                "error": "sheet_id is required (not provided and no default configured)"
            })
            return jsonify(response), 400
        
        log_step("validation", "success", "Input validation passed")
        response["steps"]["validation"] = {"status": "success"}
        
        # Step 1: Build APK
        try:
            log_step("build", "start", f"Building APK for project at {project_path}")
            build_result = build_apk(str(project_path), apk_name)
            response["steps"]["build"] = build_result
            
            if build_result["status"] != "success":
                response.update({
                    "status": "failed",
                    "step": "build",
                    "error": build_result.get("error", "Build failed"),
                    "duration_sec": round(time.time() - pipeline_start_time, 2)
                })
                return jsonify(response), 500
            
            apk_path = Path(build_result["apk_path"])
            final_apk_name = build_result.get("apk_name", apk_name or "app-release.apk")
            
            # Extract version info from build result if available
            version_info = build_result.get("version_info")
            
        except Exception as e:
            error_msg = f"Build step failed: {str(e)}"
            log_step("build", "failed", error_msg)
            response.update({
                "status": "failed",
                "step": "build",
                "error": error_msg,
                "steps": {
                    "validation": response["steps"].get("validation", {}),
                    "build": {"status": "failed", "error": str(e)}
                },
                "duration_sec": round(time.time() - pipeline_start_time, 2)
            })
            return jsonify(response), 500
        
        # Step 2: Upload to Google Drive
        try:
            log_step("upload", "start", f"Uploading APK to Google Drive: {final_apk_name}")
            upload_result = upload_apk(
                apk_path=apk_path,
                apk_name=final_apk_name,
                client_secrets_file=client_secrets_file,
                token_file=token_file,
                drive_folder_id=drive_folder_id,
                delete_old=delete_old_apk
            )
            response["steps"]["upload"] = {"status": "success", "data": upload_result}
            
        except Exception as e:
            error_msg = f"Upload step failed: {str(e)}"
            log_step("upload", "failed", error_msg)
            response.update({
                "status": "failed",
                "step": "upload",
                "error": error_msg,
                "steps": {
                    "validation": response["steps"].get("validation", {}),
                    "build": response["steps"].get("build", {}),
                    "upload": {"status": "failed", "error": str(e)}
                },
                "duration_sec": round(time.time() - pipeline_start_time, 2)
            })
            return jsonify(response), 500
        
        # Step 3: Get additional metadata
        git_info = get_git_info(str(project_path))
        
        # Prepare sheet data
        now = datetime.now()
        release_date = now.strftime("%Y-%m-%d")
        release_time = now.strftime("%H:%M:%S")
        
        # Use version info from build result, or try to read from pubspec.yaml
        if not version_info:
            version_info = read_pubspec_version(str(project_path))
        
        version_name = version_info.get("version_name", "") if version_info else ""
        build_number = version_info.get("build_number", "") if version_info else ""
        
        sheet_data = {
            "client_secrets_file": client_secrets_file,
            "token_file": token_file,
            "sheet_id": sheet_id,
            "sheet_name": sheet_name,
            "release_date": release_date,
            "release_time": release_time,
            "app_name": app_name,
            "platform": platform,
            "environment": environment,
            "version_name": version_name,
            "build_number": build_number,
            "release_type": release_type,
            "git_branch": git_info.get("branch", "") if git_info else "",
            "commit_hash": git_info.get("commit_hash", "") if git_info else "",
            "build_status": "Success",
            "artifact_type": "APK",
            "apk_name": final_apk_name,
            "apk_size_mb": upload_result.get("apk_size_mb", 0),
            "download_link": upload_result.get("download_link", ""),
            "uploaded_by": uploaded_by,
            "qa_status": "Pending",
            "approved_by": "",
            "release_notes": release_notes,
            "remarks": remarks
        }
        
        # Step 4: Update Google Sheets
        try:
            log_step("sheet_update", "start", f"Updating Google Sheet: {sheet_name}")
            sheet_result = append_release_row(sheet_data)
            response["steps"]["sheet_update"] = {"status": "success", "data": sheet_result}
            
        except Exception as e:
            error_msg = f"Sheet update step failed: {str(e)}"
            log_step("sheet_update", "failed", error_msg)
            response.update({
                "status": "failed",
                "step": "sheet_update",
                "error": error_msg,
                "steps": {
                    "validation": response["steps"].get("validation", {}),
                    "build": response["steps"].get("build", {}),
                    "upload": response["steps"].get("upload", {}),
                    "sheet_update": {"status": "failed", "error": str(e)}
                },
                "duration_sec": round(time.time() - pipeline_start_time, 2)
            })
            return jsonify(response), 500
        
        # Pipeline completed successfully
        pipeline_end_time = time.time()
        pipeline_duration = pipeline_end_time - pipeline_start_time
        
        response.update({
            "status": "success",
            "step": "completed",
            "data": {
                "apk_name": final_apk_name,
                "apk_path": str(apk_path),
                "apk_size_mb": upload_result.get("apk_size_mb", 0),
                "download_link": upload_result.get("download_link", ""),
                "file_id": upload_result.get("file_id", ""),
                "folder_id": drive_folder_id,
                "sheet_id": sheet_id,
                "sheet_name": sheet_name,
                "version_name": version_name,
                "build_number": build_number,
                "environment": environment,
                "git_branch": git_info.get("branch", "") if git_info else "",
                "commit_hash": git_info.get("commit_hash", "") if git_info else ""
            },
            "duration_sec": round(pipeline_duration, 2)
        })
        
        log_step("pipeline", "success", 
                f"APK release pipeline completed: {final_apk_name}", 
                pipeline_duration)
        
        return jsonify(response), 200
        
    except Exception as e:
        # Unexpected error
        pipeline_end_time = time.time()
        pipeline_duration = pipeline_end_time - pipeline_start_time
        error_msg = f"Unexpected error in pipeline: {str(e)}"
        log_step("pipeline", "failed", error_msg, pipeline_duration)
        
        response.update({
            "status": "failed",
            "step": "unknown",
            "error": error_msg,
            "duration_sec": round(pipeline_duration, 2)
        })
        return jsonify(response), 500
