# -*- coding: utf-8 -*-
"""
PinDash - Standalone Standalone Compile Automation Script
Combines app.py with external config.json using PyInstaller.
"""

import sys
import os
import subprocess
import shutil
import pathlib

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

    print("📦 Step 1: Installing PyInstaller...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])
        print("✅ PyInstaller installed successfully!")
    except Exception as e:
        print(f"❌ Failed to install PyInstaller: {e}")
        sys.exit(1)

    print("🛠️ Step 2: Running PyInstaller Command...")

    # We construct the PyInstaller compile flags:
    # --onefile: produce a single executable binary
    # --name: set the output executable name to PinDash (PinDash.exe on Windows, PinDash on Linux)
    # --add-data: bundle config.json
    # --noconsole: run as a windowed application without background black cmd windows

    # Path configuration for data files (Format is src;dest for Windows, src:dest for POSIX)
    sep = ";" if os.name == 'nt' else ":"
    data_flag = f"config.json{sep}."

    cmd = [
        "pyinstaller",
        "--onefile",
        "--name=PinDash",
        f"--add-data={data_flag}",
        "--clean",
        # --noconsole is used for GUI apps, but we can also use --collect-all for libraries if needed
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

    print("📂 Step 3: Verifying outputs and copying dependencies...")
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
