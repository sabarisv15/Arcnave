ArcNave Desktop for Windows (x64)
=================================

How to test with your GCloud VM (on-demand, zero permanent VM cost):

1. Start your GCloud VM (arcnave-gpu) when you want to test.
2. On the GCloud VM, start Muse Glimmer 1.5 and the ArcNave sandboxed server:
     bash ~/arcnave/deploy/gcloud/start-arcnave-vm.sh
3. On your Windows PC, extract this ZIP and double-click:
     Start-ArcNave-GCloud.bat
   (It opens a private SSH tunnel to port 4096 and launches ArcNave.exe with
    the ArcNave light theme and your sandboxed harness.)
4. If you already opened your own SSH tunnel or local sandbox server on port 4096,
   double-click:
     Launch-ArcNave.bat
5. When done testing, close ArcNave and stop your GCloud VM.

License: Includes MIT-licensed open-source components from OpenCode.
