ArcNave Desktop for Windows (x64)
=================================

Option A — Connect to GCloud GPU VM (on-demand):
1. Start your GCloud VM and run on the VM:
     bash ~/arcnave/deploy/gcloud/start-arcnave-vm.sh
2. On Windows, double-click:
     Start-ArcNave-GCloud.bat
   (Opens a keepalive IAP SSH tunnel with automatic 3-second reconnect,
    enables remote file uploads, and launches ArcNave.exe.)
   To connect to a different GCloud VM, place an optional arcnave-gcloud.env
   file next to the script with VM_NAME, VM_ZONE, and VM_PROJECT.

Option B — Connect to On-Prem / Office LAN Linux GPU Server (no gcloud needed):
1. On Windows, double-click:
     Start-ArcNave-LAN.bat
   (Supports either an auto-reconnecting OpenSSH tunnel or a direct HTTPS URL.
    Optional arcnave-lan.env file saves SSH_TARGET or ARCNAVE_SERVER_URL.)

Option C — Already have your own tunnel or local server on port 4096:
   Double-click:
     Launch-ArcNave.bat

License: Includes MIT-licensed open-source components from OpenCode.
