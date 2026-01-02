from git_ops import git_update
from flutter_ops import build_apk
from drive_uploader import upload_apk
from sheets_ops import append_release_row

def main():
    # 🔁 Optional: git update if needed
    # git_update()

    # 🏗 Build APK (always clean)
    build_result = build_apk()

    if build_result["status"] != "success":
        raise Exception(build_result.get("error", "Unknown build error"))

    # ☁ Upload APK to Google Drive
    upload_result = upload_apk()

    # 📄 Append release info to Google Sheet
    append_release_row(upload_result)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("❌ Build failed")
        print(e)
