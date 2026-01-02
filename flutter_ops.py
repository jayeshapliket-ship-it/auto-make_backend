# from utils import run_cmd
# from config import FLUTTER_PROJECT_PATH

# def build_apk(clean=True):
#     print("Building Flutter APK (release)")

#     if clean:
#         run_cmd([ "flutter", "clean"], cwd=FLUTTER_PROJECT_PATH)

#     run_cmd([ "flutter", "pub", "get"], cwd=FLUTTER_PROJECT_PATH)
#     run_cmd(
#         [ "flutter", "build", "apk", "--release"],
#         cwd=FLUTTER_PROJECT_PATH
#     )

from utils import run_cmd, log_step, read_pubspec_version
import time
from pathlib import Path


def build_apk(project_path, apk_name=None):
    """
    Performs a clean Flutter APK release build.
    
    Args:
        project_path: Path to the Flutter project
        apk_name: Custom APK name (optional). If not provided, will try to generate
                  from pubspec.yaml version, or default to "app-release.apk"
    
    Returns:
        dict with status, build info, and apk_path
    """
    start_time = time.time()
    log_step("build", "start", f"Building Flutter APK at {project_path}")

    try:
        # Try to read version from pubspec.yaml if apk_name not provided
        version_info = None
        if not apk_name:
            version_info = read_pubspec_version(project_path)
            if version_info and version_info.get("version_name"):
                # Generate APK name from version (e.g., "app-v1.0.0.apk")
                version_name = version_info["version_name"].replace(".", "-")
                apk_name = f"app-v{version_name}.apk"
                log_step("build", "info", f"Auto-generated APK name: {apk_name}")
            else:
                apk_name = "app-release.apk"
                log_step("build", "info", f"Using default APK name: {apk_name}")

        # Step 1: Clean
        log_step("build", "info", "Running flutter clean")
        run_cmd(["flutter", "clean"], cwd=project_path)

        # Step 2: Get dependencies
        log_step("build", "info", "Running flutter pub get")
        run_cmd(["flutter", "pub", "get"], cwd=project_path)

        # Step 3: Build APK
        log_step("build", "info", "Running flutter build apk --release")
        run_cmd(["flutter", "build", "apk", "--release"], cwd=project_path)

        # Step 4: Locate and rename APK
        default_apk_path = Path(project_path) / "build/app/outputs/flutter-apk/app-release.apk"
        if not default_apk_path.exists():
            raise FileNotFoundError(f"APK not found at expected path: {default_apk_path}")

        custom_apk_path = default_apk_path.parent / apk_name
        
        # If target name exists and is different, remove it first
        if custom_apk_path.exists() and custom_apk_path != default_apk_path:
            log_step("build", "info", f"Removing existing APK: {apk_name}")
            custom_apk_path.unlink()
        
        # Rename to custom name
        default_apk_path.rename(custom_apk_path)
        
        # Get APK size
        apk_size_mb = custom_apk_path.stat().st_size / (1024 * 1024)

        end_time = time.time()
        duration = end_time - start_time
        
        result = {
            "status": "success",
            "build_type": "apk",
            "mode": "release",
            "clean_build": True,
            "duration_sec": round(duration, 2),
            "apk_path": str(custom_apk_path),
            "apk_name": apk_name,
            "apk_size_mb": round(apk_size_mb, 2),
            "message": "APK build completed successfully"
        }
        
        # Add version info if available
        if version_info:
            result["version_info"] = version_info
        
        log_step("build", "success", f"APK built: {apk_name} ({apk_size_mb:.2f} MB)", duration)
        return result

    except Exception as e:
        end_time = time.time()
        duration = end_time - start_time
        error_msg = str(e)
        log_step("build", "failed", error_msg, duration)
        
        return {
            "status": "failed",
            "build_type": "apk",
            "mode": "release",
            "clean_build": True,
            "duration_sec": round(duration, 2),
            "error": error_msg,
            "step": "build"
        }
