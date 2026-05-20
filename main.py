import os
import shutil
import uuid
from fastapi import FastAPI, File, UploadFile, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from adb_controller import install_apk
from appium_controller import interact_and_capture

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/screenshots", StaticFiles(directory="screenshots"), name="screenshots")

UPLOAD_FOLDER = "uploads"
SCREENSHOT_FOLDER = "screenshots"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(SCREENSHOT_FOLDER, exist_ok=True)


@app.post("/test")
async def run_test(
    apk: UploadFile = File(...),
    description: str = Form(...)
):
    try:
        # Step 1: Save APK
        unique_id = str(uuid.uuid4())[:8]
        apk_filename = f"{unique_id}_{apk.filename}"
        apk_path = os.path.join(UPLOAD_FOLDER, apk_filename)

        with open(apk_path, "wb") as f:
            shutil.copyfileobj(apk.file, f)
        print(f"[✓] APK saved: {apk_path}")

        # Step 2: Install APK via ADB
        package_name = install_apk(apk_path)
        print(f"[✓] Installed: {package_name}")

        # Step 3: Interact with app + capture screenshots via Appium
        screenshot_paths = interact_and_capture(
            package_name, apk_path, description, SCREENSHOT_FOLDER
        )
        print(f"[✓] Screenshots: {len(screenshot_paths)}")

        # Build URLs
        screenshot_urls = [
            f"http://localhost:8000/screenshots/{os.path.basename(p)}"
            for p in screenshot_paths
        ]

        return JSONResponse(content={
            "status": "success",
            "package": package_name,
            "description": description,
            "screenshots_captured": len(screenshot_paths),
            "screenshot_urls": screenshot_urls
        })

    except Exception as e:
        print(f"[ERROR] {e}")
        return JSONResponse(status_code=500, content={"error": str(e)})