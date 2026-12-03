# Security and release boundary

This is a debuggable development APK intended for trusted developer devices. It intentionally supports ADB run-as and a launch activity for asset selection. No INTERNET permission, no upload endpoint or cloud service. Do not expose ADB publicly, distribute the debug APK as a production app, or load untrusted assets: native glTF parsing is not sandboxed by the lab. SHA-256 establishes identity, not trust or malware safety.

Keep signing keys, local paths, private avatar models, customer data, access tokens and infrastructure configuration out of Git. The repository excludes generated GLB, Blender and APK files by default. Local debug key passwords are standard debug defaults; never use the key for release signing.

Report suspected defects via GitHub private vulnerability reporting if available, or contact the maintainer privately; do not paste secrets or private GLBs into public issues. No security audit or hardened production release is claimed.
