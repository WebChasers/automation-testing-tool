import subprocess
import time
import os

def run_adb(command: list) -> str:
    result = subprocess.run(
        ["adb"] + command,
        capture_output=True,
        text=True
    )
    return result.stdout.strip()


def install_apk(apk_path: str) -> str:
    print(f"[ADB] Installing: {apk_path}")
    output = run_adb(["install", "-r", apk_path])
    print(f"[ADB] Install result: {output}")

    # "Performing Streamed Install" + "Success" come as separate lines
    # So check that "FAILURE" is NOT in output instead
    if "FAILURE" in output or "Exception" in output:
        raise Exception(f"APK install failed: {output}")

    print(f"[ADB] APK installed successfully!")
    package_name = get_package_name(apk_path)
    return package_name


def get_package_name(apk_path: str) -> str:
    sdk_path = os.environ.get("ANDROID_HOME", "F:\\MyAndriod\\SDK")
    build_tools_path = os.path.join(sdk_path, "build-tools")

    if not os.path.exists(build_tools_path):
        raise Exception(f"Build-tools not found at: {build_tools_path}")

    versions = sorted(os.listdir(build_tools_path))
    if not versions:
        raise Exception("No build-tools versions found.")

    aapt_path = os.path.join(build_tools_path, versions[-1], "aapt.exe")

    if not os.path.exists(aapt_path):
        raise Exception(f"aapt.exe not found at: {aapt_path}")

    result = subprocess.run(
        [aapt_path, "dump", "badging", apk_path],
        capture_output=True, text=True
    )

    for line in result.stdout.split("\n"):
        if line.startswith("package:"):
            parts = line.split("'")
            if len(parts) >= 2:
                return parts[1]

    raise Exception("Could not extract package name from APK.")