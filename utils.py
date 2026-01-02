import subprocess
import logging
import time
import yaml
from pathlib import Path
from datetime import datetime

# Configure structured logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(name)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


def log_step(step_name, status="start", message="", duration=None):
    """
    Log a structured step with status, message, and optional duration.
    
    Args:
        step_name: Name of the step (e.g., "build", "upload", "sheet_update")
        status: Status of the step ("start", "success", "failed")
        message: Additional message to log
        duration: Optional duration in seconds
    """
    log_data = {
        "step": step_name,
        "status": status,
        "timestamp": datetime.now().isoformat()
    }
    
    if message:
        log_data["message"] = message
    
    if duration is not None:
        log_data["duration_sec"] = round(duration, 2)
    
    if status == "start":
        logger.info(f"[{step_name.upper()}] Starting - {message}")
    elif status == "success":
        duration_str = f" (took {duration:.2f}s)" if duration else ""
        logger.info(f"[{step_name.upper()}] Completed - {message}{duration_str}")
    elif status == "failed":
        logger.error(f"[{step_name.upper()}] Failed - {message}")
    
    return log_data


def run_cmd(cmd, cwd=None):
    """
    Run a shell command and raise exception on failure.
    
    Args:
        cmd: List of command and arguments
        cwd: Working directory for the command
        
    Returns:
        CompletedProcess object
    """
    cmd_str = ' '.join(cmd)
    logger.info(f"Running command: {cmd_str} (cwd={cwd})")
    
    try:
        result = subprocess.run(
            cmd,
            cwd=cwd,
            check=True,
            capture_output=True,
            text=True
        )
        if result.stdout:
            logger.debug(f"Command output: {result.stdout}")
        return result
    except subprocess.CalledProcessError as e:
        error_msg = f"Command failed: {cmd_str}"
        if e.stderr:
            error_msg += f"\nError: {e.stderr}"
        logger.error(error_msg)
        raise


def read_pubspec_version(project_path):
    """
    Read version name and build number from pubspec.yaml.
    
    Args:
        project_path: Path to Flutter project root
        
    Returns:
        dict with keys: version_name, build_number, version (full version string)
        Returns None if pubspec.yaml not found or version not available
    """
    pubspec_path = Path(project_path) / "pubspec.yaml"
    
    if not pubspec_path.exists():
        logger.warning(f"pubspec.yaml not found at {pubspec_path}")
        return None
    
    try:
        with open(pubspec_path, 'r', encoding='utf-8') as f:
            pubspec_data = yaml.safe_load(f)
        
        version_str = pubspec_data.get("version", "")
        if not version_str:
            logger.warning("Version field not found in pubspec.yaml")
            return None
        
        # Version format: "1.0.0+1" or "1.0.0"
        parts = version_str.split("+")
        version_name = parts[0]
        build_number = parts[1] if len(parts) > 1 else ""
        
        logger.info(f"Read version from pubspec.yaml: {version_name} (build: {build_number})")
        
        return {
            "version_name": version_name,
            "build_number": build_number,
            "version": version_str
        }
    except Exception as e:
        logger.warning(f"Could not read version from pubspec.yaml: {e}")
        return None


def get_git_info(project_path):
    """
    Get current git branch and commit hash from the project directory.
    
    Args:
        project_path: Path to the git repository
        
    Returns:
        dict with keys: branch, commit_hash
        Returns None if git info cannot be retrieved
    """
    try:
        # Get current branch
        result = run_cmd(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=project_path)
        branch = result.stdout.strip()
        
        # Get commit hash
        result = run_cmd(["git", "rev-parse", "HEAD"], cwd=project_path)
        commit_hash = result.stdout.strip()[:7]  # Short hash (first 7 characters)
        
        logger.info(f"Git info - Branch: {branch}, Commit: {commit_hash}")
        
        return {
            "branch": branch,
            "commit_hash": commit_hash
        }
    except Exception as e:
        logger.warning(f"Could not get git info: {e}")
        return None
