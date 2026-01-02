from utils import run_cmd
from config import FLUTTER_PROJECT_PATH, GIT_BRANCH

def git_update():
    print("🔁 Updating Git repository")
    run_cmd(["git", "fetch"], cwd=FLUTTER_PROJECT_PATH)
    run_cmd(["git", "checkout", GIT_BRANCH], cwd=FLUTTER_PROJECT_PATH)
    run_cmd(["git", "pull", "origin", GIT_BRANCH], cwd=FLUTTER_PROJECT_PATH)
