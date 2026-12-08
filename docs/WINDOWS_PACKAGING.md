# Windows executable packaging

A Windows `.exe` is not included with the source archive because the build environment is Linux; no Windows executable was built or tested. The project includes a practical **on-Windows** PyInstaller recipe:

1. On Windows 10/11, install Python 3.11 or 3.12.
2. With internet access at **setup time**, double-click `build_windows.bat`.
3. The script sets up a `.venv`, installs the required Python libraries and PyInstaller, and creates the `dist/T19_Invicto_Digital_Twin/` onedir folder.
4. Open the generated `.exe` and test every page and the export functions on Windows. If browser launch is blocked, visit `http://127.0.0.1:8501` locally.
5. Copy the **whole onedir folder** to the demonstration laptop. No external internet is required by the app after packaging, though Windows security rules may ask to allow a loopback listener.

This is a **packaging workflow**, not a guarantee that arbitrary versions of Streamlit and PyInstaller will be frozen successfully. The **source ZIP** is the verified, portable deliverable. If PyInstaller's hidden imports change with new versions, rerun with `--debug=imports` and inspect build warnings.

For an alternative guaranteed local run after dependencies are installed, use `start_windows.bat`.

The app's local webserver binds to 127.0.0.1 and does not require any remote data/API calls. Font files, external imagery, and CDN scripts are not required by the custom glass theme.
