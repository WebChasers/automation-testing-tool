import time
import os
import subprocess
from appium.webdriver.webdriver import WebDriver as AppiumWebDriver
from appium.options.common.base import AppiumOptions
from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException


def create_driver(package_name: str, apk_path: str):
    """Create Appium driver - with increased timeouts for slow emulator."""
    from appium.webdriver.webdriver import WebDriver as AppiumWebDriver
    from appium.options.common.base import AppiumOptions

    activity = get_launcher_activity(package_name)
    print(f"[Appium] Package: {package_name}, Activity: {activity}")

    options = AppiumOptions()
    options.load_capabilities({
        "platformName": "Android",
        "appium:automationName": "UiAutomator2",
        "appium:deviceName": "emulator-5554",
        "appium:appPackage": package_name,
        "appium:appActivity": activity,
        "appium:noReset": True,
        "appium:newCommandTimeout": 120,
        "appium:uiautomator2ServerLaunchTimeout": 60000,
        "appium:uiautomator2ServerInstallTimeout": 60000,
        "appium:androidDeviceReadyTimeout": 60,
        "appium:adbExecTimeout": 60000
    })

    driver = AppiumWebDriver(
        command_executor="http://127.0.0.1:4723",
        options=options
    )
    driver.implicitly_wait(10)
    return driver

    driver = AppiumWebDriver(
        command_executor="http://127.0.0.1:4723",
        options=options
    )
    driver.implicitly_wait(5)
    return driver

    driver = AppiumWebDriver(
        command_executor="http://127.0.0.1:4723",
        capabilities=capabilities
    )
    driver.implicitly_wait(5)
    return driver


def get_launcher_activity(package_name: str) -> str:
    """Get the main launcher activity of the app using ADB."""
    try:
        result = subprocess.run(
            ["adb", "shell", "cmd", "package", "resolve-activity",
             "--brief", package_name],
            capture_output=True, text=True
        )
        lines = result.stdout.strip().split("\n")
        for line in lines:
            if "/" in line and package_name in line:
                return line.split("/")[1].strip()
    except Exception as e:
        print(f"[ADB] Could not get activity: {e}")
    return ".MainActivity"


def take_screenshot(driver, save_folder: str, name: str) -> str:
    """Take a screenshot and save it."""
    path = os.path.join(save_folder, f"{name}.png")
    driver.save_screenshot(path)
    print(f"[Screenshot] Saved: {path}")
    return path


def find_element_safe(driver, by, value, timeout=6):
    """Try to find element, return None if not found."""
    try:
        return WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((by, value))
        )
    except TimeoutException:
        return None


def interact_and_capture(package_name: str, apk_path: str,
                          description: str, save_folder: str) -> list:
    screenshot_paths = []
    driver = None
    email, password = extract_credentials(description)

    try:
        print("[Appium] Connecting to Appium server...")
        driver = create_driver(package_name, apk_path)
        time.sleep(4)

        # Screenshot 1 - Initial login screen
        path = take_screenshot(driver, save_folder, "screen_1_initial")
        screenshot_paths.append(path)
        print("[Step 1] Initial screen captured.")

        # --- Find email using resource-id ---
        email_field = find_element_safe(
            driver,
            AppiumBy.ANDROID_UIAUTOMATOR,
            'new UiSelector().resourceId("com.veroflow.testapp.debug:id/etEmail")',
            timeout=8
        )

        if email_field:
            email_field.clear()
            driver.hide_keyboard()
            time.sleep(1)
            email_field.click()
            email_field.send_keys(email)
            print(f"[Step 2] Email field found.")
            time.sleep(1)
            driver.hide_keyboard()
            time.sleep(1)
            path = take_screenshot(driver, save_folder, "screen_2_email_entered")
            screenshot_paths.append(path)
            print("[Step 2] Email entered and captured.")
        else:
            print("[Step 2] Email field NOT found!")

        # --- Find password using resource-id ---
        password_field = find_element_safe(
            driver,
            AppiumBy.ANDROID_UIAUTOMATOR,
            'new UiSelector().resourceId("com.veroflow.testapp.debug:id/etPassword")',
            timeout=8
        )

        if password_field:
            password_field.clear()
            password_field.click()
            password_field.send_keys(password)
            print(f"[Step 3] Password entered.")
            time.sleep(1)
            driver.hide_keyboard()
            time.sleep(1)
            path = take_screenshot(driver, save_folder, "screen_3_password_entered")
            screenshot_paths.append(path)
            print("[Step 3] Password captured.")
        else:
            print("[Step 3] Password field NOT found!")

        # --- Find login button using resource-id ---
        login_btn = find_element_safe(
            driver,
            AppiumBy.ANDROID_UIAUTOMATOR,
            'new UiSelector().resourceId("com.veroflow.testapp.debug:id/btnLogin")',
            timeout=8
        )

        if login_btn:
            login_btn.click()
            print("[Step 4] Login button clicked.")
            time.sleep(3)
            path = take_screenshot(driver, save_folder, "screen_4_after_login")
            screenshot_paths.append(path)
            print("[Step 4] After login captured.")
        else:
            print("[Step 4] Login button NOT found!")

        # Final screenshot
        time.sleep(2)
        path = take_screenshot(driver, save_folder, "screen_5_final")
        screenshot_paths.append(path)
        print("[Step 5] Final screen captured.")

        # --- Check for logout button on home screen ---
        logout_btn = find_element_safe(
            driver,
            AppiumBy.ANDROID_UIAUTOMATOR,
            'new UiSelector().resourceId("com.veroflow.testapp.debug:id/btnLogout")',
            timeout=5
        )
        if logout_btn:
            path = take_screenshot(driver, save_folder, "screen_6_home_logout")
            screenshot_paths.append(path)
            print("[Step 6] Home screen with logout captured.")

    except Exception as e:
        print(f"[Appium Error] {e}")
        if not screenshot_paths:
            raise Exception(f"Appium interaction failed: {str(e)}")

    finally:
        if driver:
            driver.quit()
            print("[Appium] Driver closed.")

    return screenshot_paths


def extract_credentials(description: str):
    """Extract email and password from description text."""
    import re

    email = "test@example.com"
    password = "123456"

    try:
        if description:
            email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', description)
            if email_match:
                email = email_match.group(0)

            pass_match = re.search(
                r'password[:\s]+(\S+)', description, re.IGNORECASE
            )
            if pass_match:
                password = pass_match.group(1).strip(".,)")
            else:
                num_match = re.search(r'\b\d{4,8}\b', description)
                if num_match:
                    password = num_match.group(0)

    except Exception as e:
        print(f"[Credentials] Parse error: {e} — using defaults")

    print(f"[Credentials] Email: {email}, Password: {password}")
    return email, password