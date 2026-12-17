# AutoSpark Analytics macOS application

## Build and install from source

The repository includes the source for a local macOS app. A compiled application and its Python/Java runtimes are not included. First complete [the README setup](../README.md) in your clone. With Apple's development tools installed, run from the project root:

```sh
source scripts/activate.sh
python scripts/build_desktop.py
```

The build produces `desktop/build/AutoSpark Analytics.app` and records this checkout's location in its bundle metadata. With any previous copy of the desktop app closed, copy the generated `.app` to `~/Applications`. Preserve its signature and exclude Finder/resource-fork metadata if necessary. The build is ad-hoc signed for local use; no developer-signed or notarized distribution installer is provided.

Keep this checkout, its `.venv` and its Java installation in place. Copying only the `.app` to another Mac does not install the dependencies. If you move the checkout or create a different clone, rebuild and reinstall the app from that location. Authentication files and server logs are not bundled or committed.

## Use it

After installing your local build, press Command-Space, type **AutoSpark Analytics** and open it. Alternatively, open Finder, press Command-Shift-G and enter `~/Applications`, then double-click the app. While it is running, you can choose **Options → Keep in Dock** from its Dock icon.

The app opens the Streamlit dashboard inside a native macOS WebKit window and starts its own loopback-only server on an available local port. It uses the project's Python, Java and analytical modules.

Closing the window or choosing **AutoSpark Analytics → Quit** stops the server process group owned by that app, including its child processes. Existing manually launched dashboard instances are separate and are not stopped. Current uploads/analysis are session-only and must be selected again next time; original files are not overwritten.

The native window implements file selection and download/save panels. External clicked links are sent to the normal browser. Menu **Reload Dashboard** (Command-R) reloads the view. If Spark's connection ends after sleep/long idle time, quit and reopen the app so it starts a fresh process.

## Source

- `desktop/AutoSpark.swift`: Cocoa/WebKit window, local startup/readiness checks, file/download panels and owned-process shutdown.
- `scripts/desktop_server.py`: creates a separate process group and executes the existing startup script.
- `scripts/build_desktop.py`: compiles against Cocoa/WebKit, writes bundle metadata with the actual project path and ad-hoc signs a temporary staged app.
- `desktop/build/AutoSpark Analytics.app`: generated local build; ignored by Git.

## Logs and recorded verification

Runtime logs are in `.tools/desktop/launcher.log` and `.tools/desktop/server.log`. They are local/ignored, may include exception messages or file paths, and should be reviewed before sharing.

On the original development Mac, the installed app signature verified, its process started a separate loopback server, and logs recorded **Server ready; loading dashboard** and **Dashboard page loaded**. The desktop server integration test checks readiness, dedicated process-group ownership and shutdown without affecting the existing browser server. Invalid-port input is rejected. These are recorded local checks; each new build should be checked on its own Mac.

Native accessibility/screenshot inspection was unavailable during that verification because Computer Use permissions were not granted. File-picker/download panels and visual native-window behavior were therefore not independently exercised through UI automation. The same dashboard's upload/clean/chart/insight workflow is covered by the existing Streamlit AppTest. A manual CSV upload and insight download in the native window remain useful acceptance checks.
