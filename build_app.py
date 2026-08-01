# -*- coding: utf-8 -*-
"""
PinDash - Standalone Standalone Compile Automation Script
Configured to download, unpack, and package Python 3.10.11 Embedded Runtime Standalone.
"""

import sys
import os
import subprocess
import shutil
import pathlib
import urllib.request
import zipfile

def setup_embedded_python(current_dir):
    print("📥 Step 1: Handling Embeddable Python Distribution Setup...")
    embed_url = "https://www.python.org/ftp/python/3.10.11/python-3.10.11-embed-amd64.zip"
    runtime_dir = current_dir / "embedded_python_runtime"
    zip_path = current_dir / "python-3.10.11-embed-amd64.zip"

    if not runtime_dir.exists():
        runtime_dir.mkdir(parents=True, exist_ok=True)
        print(f"📡 Downloading official Embedded Python 3.10.11 from: {embed_url}")
        try:
            # Download with progress feedback
            urllib.request.urlretrieve(embed_url, zip_path)
            print("✅ Download completed! Unpacking ZIP payload...")
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(runtime_dir)
            print("✅ Unpacking completed successfully!")

            # Clean up raw ZIP download file
            if zip_path.exists():
                os.remove(zip_path)
        except Exception as e:
            print(f"❌ Failed to download/unpack embedded runtime: {e}")
            sys.exit(1)
    else:
        print("ℹ️ Embedded Python 3.10.11 runtime folder already exists. Skipping download.")

    # Configure python310._pth file for site packages & runtime integrity
    pth_file = runtime_dir / "python310._pth"
    if pth_file.exists():
        print(f"🔧 Modifying python310._pth to enable external C-runtime packages and libraries...")
        try:
            with open(pth_file, "r") as f:
                lines = f.readlines()

            # Uncomment import site
            new_lines = []
            for line in lines:
                if "#import site" in line or "# import site" in line:
                    new_lines.append("import site\n")
                else:
                    new_lines.append(line)

            # Ensure "import site" is strictly present
            if "import site\n" not in new_lines:
                new_lines.append("import site\n")

            with open(pth_file, "w") as f:
                f.writelines(new_lines)
            print("✅ python310._pth configured successfully!")
        except Exception as e:
            print(f"❌ Failed modifying python310._pth: {e}")
            sys.exit(1)

def build_standalone():
    print("==================================================")
    print("🚀 PinDash Automated Standalone Compilation Script")
    print("==================================================")

    current_dir = pathlib.Path(__file__).parent.resolve()
    app_script = current_dir / "app.py"
    config_file = current_dir / "config.json"

    if not app_script.exists():
        print(f"❌ Error: {app_script} does not exist!")
        sys.exit(1)

    if not config_file.exists():
        print(f"❌ Error: {config_file} does not exist!")
        sys.exit(1)

    # Set up Embedded Python
    setup_embedded_python(current_dir)

    print("📦 Step 2: Installing PyInstaller...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])
        print("✅ PyInstaller installed successfully!")
    except Exception as e:
        print(f"❌ Failed to install PyInstaller: {e}")
        sys.exit(1)

    print("🛠️ Step 3: Running PyInstaller Command...")

    # Path configuration for data files (Format is src;dest for Windows, src:dest for POSIX)
    sep = ";" if os.name == 'nt' else ":"
    data_flag = f"config.json{sep}."
    runtime_flag = f"embedded_python_runtime{sep}embedded_python_runtime"

    cmd = [
        "pyinstaller",
        "--onefile",
        "--name=PinDash",
        f"--add-data={data_flag}",
        f"--add-data={runtime_flag}",
        "--clean",
        "--collect-all=customtkinter",
        "--collect-all=undetected_chromedriver",
        app_script.name
    ]

    print(f"Executing: {' '.join(cmd)}")
    try:
        subprocess.check_call(cmd)
        print("✅ PyInstaller execution completed successfully!")
    except Exception as e:
        print(f"❌ PyInstaller execution failed: {e}")
        sys.exit(1)

    print("📂 Step 4: Verifying outputs and copying dependencies...")
    dist_dir = current_dir / "dist"
    output_bin = dist_dir / ("PinDash.exe" if os.name == 'nt' else "PinDash")

    if output_bin.exists():
        print(f"🌟 Success! Standalone binary created at: {output_bin}")

        # Ensure config.json is also copied right next to the executable for easy end-user editing!
        shutil.copy2(config_file, dist_dir / "config.json")
        print(f"✅ Copied config.json next to executable in: {dist_dir}")
        print("🎉 Standalone bundle build completed successfully!")
    else:
        print("❌ Error: Executable could not be found in the dist directory.")
        sys.exit(1)

if __name__ == "__main__":
    build_standalone()
