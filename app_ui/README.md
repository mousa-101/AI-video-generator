# Windows and Android clients

Phase 4 owns the shared Flutter UI and platform bridges. Use one project state model for the prompt, reference uploads, storyboard review, renderer selection, progress, retry, playback and export. Support keyboard navigation, responsive touch targets, readable contrast, RTL layout and clear error messages.

Use a local interface to the packaged Windows service. Store pairing credentials in platform-protected storage. Android can render a typed or cached Track A plan locally and send heavy jobs over an authenticated LAN connection. Keep the local and remote modes explicitly labelled. No bundled provider credentials.

Build targets are a complete Windows x64 folder and a signed release APK for arm64. Test on actual devices before claiming acceptance. See [acceptance cases](../docs/ACCEPTANCE.md).
