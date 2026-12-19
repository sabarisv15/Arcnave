# ArcNave GCloud Deployment Guide (`https://arcnave.in`)

This folder connects all four layers cleanly on a single GCloud GPU VM (`arcnave-gpu`):

```text
Browser (https://arcnave.in)
   │  HTTPS (Caddy + automatic Let's Encrypt TLS, ports 80/443 only)
   ├── /*     ──► /var/www/arcnave (ArcNave Web UI — Wasm/WebGPU + Brotli-11)
   └── /api/* ──► 127.0.0.1:4096   (ArcNave General Harness + per-session Bubblewrap sandbox, Basic Auth)
                        │
                        └──► 127.0.0.1:8080 (Meta Muse Glimmer 1.5 30B Q8_0 via llama-server)
```

## Step-by-Step Setup

1. **DNS (`arcnave.in`):**
   - Point an `A` record for `arcnave.in` to your GCloud VM's external IP (reserve a static IP in GCloud VPC so it stays fixed across restarts).
   - Open GCloud VPC firewall rules for TCP `80` and `443` ONLY. Keep `4096` and `8080` closed to the public internet.

2. **Clone this private repo on the VM:**
   ```bash
   sudo mkdir -p /opt/arcnave && sudo chown "$USER:$USER" /opt/arcnave
   git clone https://github.com/sabarisv15/arcnave.git /opt/arcnave/repo
   ```

3. **Run the one-time bootstrapper:**
   ```bash
   bash /opt/arcnave/repo/deploy/gcloud/setup-vm.sh
   ```

4. **Set your password & model paths:**
   - Edit `/etc/arcnave/arcnave.env` and set a strong `OPENCODE_SERVER_PASSWORD`.
   - Place the Muse Glimmer 1.5 `Q8_0` GGUF, `mmproj` GGUF, and optional `DFlash-2` GGUF inside `/opt/arcnave/models/` (persistent disk, not `/dev/shm`, so VM restarts never lose weights).

5. **Build the ArcNave Web UI & start services:**
   ```bash
   bash /opt/arcnave/repo/deploy/gcloud/build-web.sh
   sudo systemctl enable --now arcnave-llama arcnave-server arcnave-sync.timer caddy
   ```

6. **Open `https://arcnave.in`:**
   - Sign in with the password from `/etc/arcnave/arcnave.env` (Basic Auth username: `opencode`).

## Automatic Reflection (Git Push -> Live UI)

`arcnave-sync.timer` checks `origin/main` every 2 minutes:
- **Skill edits (`harness/skills/*`):** Synced into `~/.config/opencode/skills/` and hot-reloaded automatically with zero downtime.
- **Config / plugin edits (`harness/config/*`, `harness/plugins/*`):** Re-installed and `arcnave-server` restarts cleanly in ~2 seconds.
- **UI edits (`ui/packages/desktop/*`):** Rebuilt via `build-web.sh` and atomically swapped into `/var/www/arcnave`.

To trigger sync immediately without waiting 2 minutes:
```bash
bash /opt/arcnave/repo/deploy/gcloud/sync-harness.sh
```
