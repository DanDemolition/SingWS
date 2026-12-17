# -*- mode: python ; coding: utf-8 -*-

from pathlib import Path
import os
import platform
import subprocess
import sys

project_root = Path(SPECPATH)
machine = platform.machine().lower()
brew_root = Path("/opt/homebrew") if machine in {"arm64", "aarch64"} else Path("/usr/local")

# GStreamer has been removed from SingWS. This Intel/universal build no longer
# copies GStreamer (framework plugins, typelibs, scanner, core dylibs) —
# that framework was the single largest thing in the bundle (~315 MiB). `gi`
# is in `excludes` below so PyInstaller cannot pull GStreamer back in.

extra_datas = [(str(project_root / "assets" / "rotation-stage-purple.png"), "assets")]
binaries = []
# Rust master-DSP library (rust/build_dsp.sh). Optional: without it the app falls back to the Python processor.
dsp_dylib = project_root / "native" / "singws_dsp" / "x86_64" / "libsingws_dsp_ffi.dylib"
if dsp_dylib.is_file() and "x86_64" in subprocess.getoutput(f"/usr/bin/lipo -archs '{dsp_dylib}'"):
    binaries.append((str(dsp_dylib), "."))

# Rust background-music engine library (rust/build_bgm.sh). Optional: without it the app falls back to the libmpv music engine.
bgm_dylib = project_root / "native" / "singws_bgm" / "x86_64" / "libsingws_bgm_ffi.dylib"
if bgm_dylib.is_file() and "x86_64" in subprocess.getoutput(f"/usr/bin/lipo -archs '{bgm_dylib}'"):
    binaries.append((str(bgm_dylib), "."))

# Rust video bridge (rust/build_video.sh). Optional: used only when the `video_bridge` setting is "rust"; it dlopens singws_libmpv.2.dylib from beside itself.
video_dylib = project_root / "native" / "singws_video" / "x86_64" / "libsingws_video.dylib"
if video_dylib.is_file() and "x86_64" in subprocess.getoutput(f"/usr/bin/lipo -archs '{video_dylib}'"):
    binaries.append((str(video_dylib), "."))

# Rust analysis helper (rust/build_analyze.sh). Optional: without it analysis_engine stays on libmpv.
analyze_bin = project_root / "native" / "singws_analyze" / "x86_64" / "singws-analyze"
if analyze_bin.is_file() and "x86_64" in subprocess.getoutput(f"/usr/bin/lipo -archs '{analyze_bin}'"):
    binaries.append((str(analyze_bin), "."))

# Rust platform probe (rust/build_mac.sh). Optional: without it platform_shadow only logs "skipped".
mac_probe = project_root / "native" / "singws_mac" / "x86_64" / "singws-mac-probe"
if mac_probe.is_file() and "x86_64" in subprocess.getoutput(f"/usr/bin/lipo -archs '{mac_probe}'"):
    binaries.append((str(mac_probe), "."))

# Rust log-package helper (rust/build_logpack.sh). Optional: without it logpack_shadow is silently skipped.
logpack_bin = project_root / "native" / "singws_logpack" / "x86_64" / "singws-logpack"
if logpack_bin.is_file() and "x86_64" in subprocess.getoutput(f"/usr/bin/lipo -archs '{logpack_bin}'"):
    binaries.append((str(logpack_bin), "."))

# Rust library-scan helper (rust/build_scan.sh). Optional: without it the scan shadow reports "helper not found" after a full scan.
scan_bin = project_root / "native" / "singws_scan" / "x86_64" / "singws-scan-cli"
if scan_bin.is_file() and "x86_64" in subprocess.getoutput(f"/usr/bin/lipo -archs '{scan_bin}'"):
    binaries.append((str(scan_bin), "."))

# Rust host relay message builders (rust/build_relaymsg.sh). Optional: without it relay_msg_shadow is silently skipped.
relaymsg_bin = project_root / "native" / "singws_relaymsg" / "x86_64" / "singws-relaymsg"
if relaymsg_bin.is_file() and "x86_64" in subprocess.getoutput(f"/usr/bin/lipo -archs '{relaymsg_bin}'"):
    binaries.append((str(relaymsg_bin), "."))
# Rust startup settings migrations (rust/build_settingsmig.sh). Optional: without it settings_migrate_shadow is silently skipped.
settingsmig_bin = project_root / "native" / "singws_settingsmig" / "x86_64" / "singws-settingsmig"
if settingsmig_bin.is_file() and "x86_64" in subprocess.getoutput(f"/usr/bin/lipo -archs '{settingsmig_bin}'"):
    binaries.append((str(settingsmig_bin), "."))
# Rust song-end hand-off model (rust/build_songend.sh). Optional: without it the opt-in songend_shadow is silently skipped.
songend_bin = project_root / "native" / "singws_songend" / "x86_64" / "singws-songend"
if songend_bin.is_file() and "x86_64" in subprocess.getoutput(f"/usr/bin/lipo -archs '{songend_bin}'"):
    binaries.append((str(songend_bin), "."))
# Rust KaraFun driver (rust/build_karafun_svc.sh): runs the KaraFun song and sign-in machines when karafun_web_engine=rust. Optional: without it the Python host is used.
karafun_svc_bin = project_root / "native" / "singws_karafun_svc" / "x86_64" / "singws-karafun-svc"
if karafun_svc_bin.is_file() and "x86_64" in subprocess.getoutput(f"/usr/bin/lipo -archs '{karafun_svc_bin}'"):
    binaries.append((str(karafun_svc_bin), "."))
# Rust KaraFun display program (rust/build_karafun_display.sh): KaraFun's web player in Chromium (CEF), drawn on the graphics chip. Required for KaraFun songs.
# Chromium's graphics libraries sit beside it (it looks for them there); Chromium's framework itself is fetched once, after the user agrees.
karafun_display_dir = project_root / "native" / "singws_karafun_display" / "x86_64"
karafun_display_bin = karafun_display_dir / "singws-karafun-display"
if karafun_display_bin.is_file() and "x86_64" in subprocess.getoutput(f"/usr/bin/lipo -archs '{karafun_display_bin}'"):
    binaries.append((str(karafun_display_bin), "."))
    for _kf_lib in ("libEGL.dylib", "libGLESv2.dylib", "libvk_swiftshader.dylib"):
        binaries.append((str(karafun_display_dir / _kf_lib), "."))
    extra_datas.append((str(karafun_display_dir / "vk_swiftshader_icd.json"), "."))

# Rust update rules (rust/build_update.sh). Optional: without it update_shadow is silently skipped.
update_bin = project_root / "native" / "singws_update" / "x86_64" / "singws-update"
if update_bin.is_file() and "x86_64" in subprocess.getoutput(f"/usr/bin/lipo -archs '{update_bin}'"):
    binaries.append((str(update_bin), "."))

# Rust queue-state machine (rust/build_queue_state.sh). Optional: without it queue_state_shadow is silently skipped.
queue_state_bin = project_root / "native" / "singws_queue_state" / "x86_64" / "singws-queue-state"
if queue_state_bin.is_file() and "x86_64" in subprocess.getoutput(f"/usr/bin/lipo -archs '{queue_state_bin}'"):
    binaries.append((str(queue_state_bin), "."))

# Rust network slices (rust/build_netslice.sh). Optional: without it net_slice_shadow is silently skipped.
netslice_bin = project_root / "native" / "singws_netslice" / "x86_64" / "singws-netslice"
if netslice_bin.is_file() and "x86_64" in subprocess.getoutput(f"/usr/bin/lipo -archs '{netslice_bin}'"):
    binaries.append((str(netslice_bin), "."))

for helper in (
    "media_helpers.py",
    "libmpv_media_jobs.py",
    "mpv_playback_iina.py",
    "mpv_karaoke_transport.py",
    "cdg_seek_guard.py",
    "audio_diag.py",
    "libmpv_background_engine.py",
    "song_index.py",
    "singws_eq.py",
    "singws_master_audio.py",
    "rust_master_dsp.py",
    "rust_bgm_engine.py",
    "rust_karaoke_voice.py",
    "soundboard_channels.py",
    "rust_analysis.py",
    "transport_shadow.py",
    "queue_shadow.py",
    "plan_shadow.py",
    "scan_shadow.py",
    "platform_shadow.py",
    "logpack_shadow.py",
    "relay_msg_shadow.py",
    "settings_migrate_shadow.py",
    "songend_shadow.py",
    "songend_drive.py",
    "rust_takeover.py",
    "karafun_web.py",
    "karafun_web_host.py",
    "karafun_web_shadow.py",
    "voice_audio_fallback.py",
    "announcement_box.py",
    "spelling_memory.py",
    "karafun_web_host_rust.py",
    "phrase_shadow.py",
    "karafun_credentials.py",
    "karafun_top100.py",
    "net_slice_shadow.py",
    "queue_state_shadow.py",
    "update_shadow.py",
    "start_shadow.py",
    "settings_shadow.py",
    "store_shadow.py",
    "wire_shadow.py",
    "native_memory.py",
    "system_snapshot.py",
    "mac_keep_awake.py",
):
    helper_path = project_root / helper
    if helper_path.exists():
        extra_datas.append((str(helper_path), "."))

iina_frameworks = Path(os.environ.get("SINGWS_MPV_FRAMEWORKS", "") or
                       (project_root / "native" / "mpv_runtime" / "artifacts" / "x86_64" / "Frameworks"))
bridge_dylib = Path(os.environ.get("SINGWS_MPV_BRIDGE", "") or
                    (iina_frameworks / "libsingws_mpv_bridge.dylib"))
if not iina_frameworks.is_dir() or not bridge_dylib.is_file():
    raise SystemExit("Required bundled native mpv bridge/runtime is missing")
iina_dylibs = sorted(path for path in iina_frameworks.glob("*.dylib") if path != bridge_dylib)
if not iina_dylibs:
    raise SystemExit(f"No dylibs found in {iina_frameworks}")
binaries.extend((str(path), ".") for path in iina_dylibs)
binaries.append((str(bridge_dylib), "."))
print(f"[spec] native mpv stack: {len(iina_dylibs)} dylibs + bridge")

# libssl and libcrypto MUST come from one OpenSSL build. libmpv links
# Homebrew's, Python links the framework's, and the two share sonames, so
# whichever pair the bundle ends up with has to satisfy both. Taking the
# Homebrew pair does: it is the newer build, and an older consumer resolves
# against it. Mixing them does not — a Homebrew libssl beside the framework's
# libcrypto dies on a missing _CRYPTO_calloc, which is exactly what the
# post-build libmpv load test caught.
_already_bundled = {os.path.basename(source) for source, _ in binaries}
# The native libmpv stack links GnuTLS, so use the Python runtime's matching
# OpenSSL pair and avoid pulling a newer Homebrew deployment target into the
# macOS 12 bundle.
for openssl_lib in ("libssl.3.dylib", "libcrypto.3.dylib"):
    if openssl_lib in _already_bundled:
        continue  # libmpv's closure already supplied the matching pair
    # The native mpv runtime links GnuTLS. Use the Python framework's macOS-12
    # OpenSSL pair and prevent dependency analysis from pulling Homebrew's
    # newer deployment target into the bundle.
    candidates = (
        Path(sys.base_prefix) / "lib" / openssl_lib,
        Path(sys.prefix) / "lib" / openssl_lib,
    )
    for candidate in candidates:
        if candidate.exists():
            binaries.append((str(candidate), "."))
            break

# PyInstaller 6.21's Qt dependency validator does not resolve the framework-
# qualified @rpath names used by Qt 6.11 plugins, so it silently excludes even
# the mandatory Cocoa platform plugin. Bundle the runtime plugin groups
# explicitly at the path used by PyInstaller's PyQt6 runtime hook.
qt_plugins_root = (
    Path(sys.prefix)
    / "lib"
    / f"python{sys.version_info.major}.{sys.version_info.minor}"
    / "site-packages"
    / "PyQt6"
    / "Qt6"
    / "plugins"
)
qt_plugin_groups = (
    "iconengines",
    "imageformats",
    "multimedia",
    "networkinformation",
    "platforms",
    "styles",
    "tls",
)
qt_plugin_allowlists = {
    # The shipped GUI runs only on Cocoa. minimal/offscreen belong to tests.
    "platforms": {"libqcocoa.dylib"},
    # QAudioSink/device routing uses Darwin; SingWS has no QMediaPlayer path.
    "multimedia": {"libdarwinmediaplugin.dylib"},
    # SecureTransport is the native macOS TLS backend used by requests/ws.
    "tls": {"libqsecuretransportbackend.dylib"},
}
qt_plugin_excludes = {
    # SingWS accepts ordinary artwork/background formats, not these niche ones.
    "imageformats": {"libqpdf.dylib", "libqtga.dylib", "libqwbmp.dylib"},
}
for plugin_group in qt_plugin_groups:
    plugin_dir = qt_plugins_root / plugin_group
    plugin_files = sorted(plugin_dir.glob("*.dylib"))
    if not plugin_files:
        raise SystemExit(f"Required Qt plugin group is missing: {plugin_dir}")
    allowed = qt_plugin_allowlists.get(plugin_group)
    if allowed is not None:
        plugin_files = [path for path in plugin_files if path.name in allowed]
    excluded = qt_plugin_excludes.get(plugin_group, set())
    plugin_files = [path for path in plugin_files if path.name not in excluded]
    if not plugin_files:
        raise SystemExit(f"Qt plugin allowlist removed every file in: {plugin_dir}")
    for plugin_file in plugin_files:
        binaries.append(
            (str(plugin_file), f"PyQt6/Qt6/plugins/{plugin_group}")
        )

a = Analysis(
    [str(project_root / '0.2.18.1.py')],
    pathex=[str(project_root)],
    binaries=binaries,
    datas=extra_datas,
    hiddenimports=[
        'mutagen',
        'media_helpers',
        'libmpv_media_jobs',
        'libmpv_background_engine',
        'audio_diag',
        'mpv_karaoke_transport',
        'cdg_seek_guard',
        'rust_master_dsp',
        'rust_bgm_engine',
        'rust_karaoke_voice',
        'soundboard_channels',
        'rust_analysis',
        'transport_shadow',
        'queue_shadow',
        'plan_shadow',
        'scan_shadow',
        'platform_shadow',
        'logpack_shadow',
        'relay_msg_shadow',
        'settings_migrate_shadow',
        'songend_shadow',
        'songend_drive', 'rust_takeover',
        'karafun_web',
        'karafun_web_host',
        'karafun_web_shadow',
        'voice_audio_fallback',
        'announcement_box',
        'spelling_memory',
        'karafun_web_host_rust',
        'phrase_shadow',
        'karafun_credentials',
        'karafun_top100',
        'net_slice_shadow',
        'queue_state_shadow',
        'update_shadow',
        'start_shadow',
        'settings_shadow',
        'store_shadow',
        'wire_shadow',
        'native_memory',
        'system_snapshot',
        # The Homebrew backend and the python-mpv module are added below only
        # for the homebrew stack: PyInstaller's ctypes hook resolves
        # ctypes.util.find_library('mpv') for the `mpv` module and bundles
        # Homebrew's libmpv plus its whole macOS-14 closure, which is exactly
        # what the IINA swap exists to remove.
        'mpv_playback_iina',
        'song_index',
        # 10-band graphic EQ added this session — pulls in numpy + scipy.
        'singws_eq',
        'singws_master_audio',
        'mac_keep_awake',
        'numpy',
        'scipy',
        'scipy.signal',
        'scipy.signal._sosfilt',
        'scipy.signal._signaltools',
        'ssl',
        '_ssl',
        '_hashlib',
        'certifi',
        'urllib3.util.ssl_',
        # WebSocket request relay (wss://wskar.com/relay)
        'PyQt6.QtWebSockets',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    # Keep GStreamer and the retired python-mpv/follower stack out of the
    # permanent native-bridge package.
    excludes=['gi', 'gi.repository', 'mpv', 'pytest', '_pytest', 'pygments',
              'setuptools', 'wheel',
              'signalsmith_audio_native'],
    noarchive=False,
    optimize=0,
)


def _keep_runtime_binary(item):
    """Discard Qt hook additions that the desktop app cannot exercise."""
    destination = str(item[0]).replace("\\", "/")
    name = Path(destination).name
    qt_ffmpeg_names = (
        "libavcodec.", "libavformat.", "libavutil.",
        "libswresample.", "libswscale.",
    )
    # PyInstaller also adds top-level symlink TOC entries for these libraries.
    # Remove those with their targets so staging has no dangling links.
    if name.startswith(qt_ffmpeg_names):
        return False
    if "/plugins/generic/" in destination:
        return False
    allowlisted_groups = {
        "/plugins/platforms/": {"libqcocoa.dylib"},
        "/plugins/multimedia/": {"libdarwinmediaplugin.dylib"},
        "/plugins/tls/": {"libqsecuretransportbackend.dylib"},
    }
    for marker, allowed in allowlisted_groups.items():
        if marker in destination and name not in allowed:
            return False
    if "/plugins/imageformats/" in destination and name in qt_plugin_excludes["imageformats"]:
        return False
    # These are the dependency closure of Qt's removed FFmpeg media plugin.
    if "PyQt6/Qt6/lib/" in destination and name.startswith(qt_ffmpeg_names):
        return False
    return True


a.binaries = [item for item in a.binaries if _keep_runtime_binary(item)]

# Fail loudly if GStreamer ever sneaks back into the frozen graph.
_gst_binaries = [item for item in a.binaries if 'gst' in str(item[0]).lower() or 'gstreamer' in str(item[0]).lower()]
if _gst_binaries:
    raise SystemExit(f"GStreamer artifacts unexpectedly present in build: {_gst_binaries[:5]}")


def _keep_target_binary(item):
    """Drop dependencies that cannot execute on the target architecture."""
    source = Path(str(item[1]))
    if not source.exists():
        return True
    result = subprocess.run(
        ["lipo", "-archs", str(source)], capture_output=True, text=True, check=False
    )
    if result.returncode != 0 or "x86_64" in result.stdout.split():
        return True
    print(f"[intel-build] excluding unreachable ARM-only dependency: {source}")
    return False


a.binaries = [item for item in a.binaries if _keep_target_binary(item)]

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='SingWS',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    # This dedicated Intel package requires every native dependency to carry
    # an x86_64 slice.
    target_arch='x86_64',
    codesign_identity=None,
    entitlements_file=str(project_root / 'SingWS.entitlements'),
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='SingWS',
)
# Bundle is named SingWS.app so it lands in /Applications as just "SingWS".
# Version metadata is preserved in Info.plist via info_plist below.
app = BUNDLE(
    coll,
    name='SingWS.app',
    icon=str(project_root / 'SingWS.icns'),
    bundle_identifier='com.singws.app',
    info_plist={
        'CFBundleName': 'SingWS',
        'CFBundleDisplayName': 'SingWS',
        'CFBundleShortVersionString': '1.0.5.0',
        'CFBundleVersion': '1.0.5.0',
        'LSMinimumSystemVersion': '12.3',
        'NSHighResolutionCapable': True,
        'NSLocationWhenInUseUsageDescription': (
            "SingWS uses this Mac's location to set venue coordinates for request signups."
        ),
        'NSLocationUsageDescription': (
            "SingWS uses this Mac's location to set venue coordinates for request signups."
        ),
    },
)
