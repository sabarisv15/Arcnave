ArcNave for macOS (Apple Silicon)
===================================

1. Drag ArcNave onto the Applications folder.
2. Double-click Install-ArcSand.command to set up the local sandbox
   (requires Docker Desktop or OrbStack). It copies the sandbox files to
     ~/Library/Application Support/ArcNave/sandbox
   creates .env there with fresh random tokens, prepares the "general"
   sandbox image, and waits until http://127.0.0.1:8085 reports ready.
3. Open ArcNave from Applications.

What is inside ArcNave.app
  Contents/MacOS/ArcNave                desktop UI
  Contents/Resources/ArcNave-CLI        bundled runtime (OpenCode CLI)
  Contents/Resources/harness/          arc harness 1.0.0: config, plugins, 14 skills
  Contents/Resources/sandbox/          ArcSand runtime (read-only copy)

ArcNave starts the bundled runtime with the bundled harness automatically and
sends every shell command the assistant runs to ArcSand (http://127.0.0.1:8085),
so commands run inside a Docker container, never directly on your Mac. If ArcSand
is not running, commands are refused. Set ARCSAND_ALLOW_HOST_FALLBACK=1 to allow
unsandboxed commands on this Mac anyway.

The bundled config expects a model server:
  VLLM_BASE_URL (for example http://127.0.0.1:8000/v1) and VLLM_API_KEY
Apps started from Finder do not read your shell profile; set the variables with
  launchctl setenv NAME value
or start the app from Terminal:
  /Applications/ArcNave.app/Contents/MacOS/ArcNave

First start: this build is ad-hoc signed and not notarized by Apple. macOS will
refuse to open it on first launch; right-click the app, choose Open, and confirm
(or allow it in System Settings - Privacy & Security). The same applies to
Install-ArcSand.command.

To stop the sandbox: run
  ~/Library/Application Support/ArcNave/sandbox/installers/stop-mac.command
