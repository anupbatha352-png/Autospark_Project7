"""Build a local macOS app; its existing project/runtime stay on this Mac."""
from pathlib import Path
import platform
import plistlib
import subprocess
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parents[1]
output = root / 'desktop/build/AutoSpark Analytics.app'
output.parent.mkdir(parents=True, exist_ok=True)
cache = root / '.tools/swift-module-cache'
cache.mkdir(parents=True, exist_ok=True)
with TemporaryDirectory(prefix='autospark-native-') as temp:
    app = Path(temp) / 'AutoSpark Analytics.app'
    macos = app / 'Contents/MacOS'
    macos.mkdir(parents=True)
    (app / 'Contents/Resources').mkdir()
    subprocess.run(['swiftc', '-module-cache-path', str(cache), '-swift-version', '5',
                    '-target', platform.machine() + '-apple-macosx13.0',
                    str(root / 'desktop/AutoSpark.swift'), '-o', str(macos / 'AutoSpark'),
                    '-framework', 'Cocoa', '-framework', 'WebKit'], check=True)
    info = dict(CFBundleName='AutoSpark Analytics', CFBundleDisplayName='AutoSpark Analytics',
                CFBundleIdentifier='local.autospark.analytics', CFBundleExecutable='AutoSpark',
                CFBundlePackageType='APPL', CFBundleShortVersionString='0.1.0', CFBundleVersion='1',
                LSMinimumSystemVersion='13.0', NSHighResolutionCapable=True,
                NSAppTransportSecurity={'NSAllowsLocalNetworking': True}, AutoSparkProjectRoot=str(root))
    with (app / 'Contents/Info.plist').open('wb') as stream:
        plistlib.dump(info, stream)
    subprocess.run(['codesign', '--force', '--sign', '-', str(app)], check=True)
    subprocess.run(['codesign', '--verify', '--deep', '--strict', str(app)], check=True)
    subprocess.run(['/usr/bin/ditto', '--norsrc', '--noextattr', str(app), str(output)], check=True)
print(f'Built: {output}')
