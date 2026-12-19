//! Atomic sibling-file writes for saving raw tool output without the `tempfile` crate.

use std::fs::{File, OpenOptions};
use std::io::{self, Write};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};

static SAVE_SEQ: AtomicU64 = AtomicU64::new(0);

struct UnlinkGuard {
    path: PathBuf,
    armed: bool,
}

impl Drop for UnlinkGuard {
    fn drop(&mut self) {
        if self.armed {
            std::fs::remove_file(&self.path).ok();
        }
    }
}

fn create_sibling_temp(dir: &Path) -> io::Result<(UnlinkGuard, File)> {
    let pid = std::process::id();
    let mut opts = OpenOptions::new();
    opts.write(true).create_new(true);
    #[cfg(unix)]
    {
        use std::os::unix::fs::OpenOptionsExt as _;
        opts.mode(0o600);
    }
    for _ in 0..64 {
        let seq = SAVE_SEQ.fetch_add(1, Ordering::Relaxed);
        let path = dir.join(format!(".opencode-output-{pid}-{seq}.tmp"));
        match opts.open(&path) {
            Ok(file) => return Ok((UnlinkGuard { path, armed: true }, file)),
            Err(e) if e.kind() == io::ErrorKind::AlreadyExists => continue,
            Err(e) => return Err(e),
        }
    }
    Err(io::Error::new(
        io::ErrorKind::AlreadyExists,
        "failed to allocate unique sibling temp file",
    ))
}

fn write_and_sync(mut file: File, bytes: &[u8]) -> io::Result<()> {
    file.write_all(bytes)?;
    file.sync_all()
}

/// Atomically writes `bytes` to `path` via an exclusive sibling temp file (`create_new`),
/// `sync_all`, handle close, and `std::fs::rename` (which replaces an existing target on Unix and
/// Windows). Removes the sibling temp file automatically on any failure or unwind.
pub(crate) fn write_atomic(path: &Path, bytes: &[u8]) -> io::Result<()> {
    commit(path, |file| write_and_sync(file, bytes))
}

pub(crate) fn copy_atomic(source: &Path, path: &Path) -> io::Result<()> {
    let mut input = File::open(source)?;
    if !input.metadata()?.is_file() { return Err(io::ErrorKind::InvalidInput.into()); }
    commit(path, |mut file| {
        io::copy(&mut input, &mut file)?;
        file.sync_all()
    })
}

fn commit(path: &Path, write: impl FnOnce(File) -> io::Result<()>) -> io::Result<()> {
    let dir = path.parent().ok_or(io::ErrorKind::InvalidInput)?;
    let (mut guard, file) = create_sibling_temp(dir)?;
    // Close `file` before renaming (or error cleanup) so Windows never hits
    // `ERROR_SHARING_VIOLATION` on an open handle.
    write(file)?;
    std::fs::rename(&guard.path, path)?;
    guard.armed = false;
    Ok(())
}

pub(crate) fn export(format: &str, data: &str, path: &Path) -> io::Result<()> {
    if matches!(format, "txt" | "md" | "csv" | "json") {
        return write_atomic(path, data.as_bytes());
    }
    #[cfg(windows)]
    {
        use std::process::{Command,Stdio};
        use std::os::windows::process::CommandExt;
        let python = PathBuf::from(std::env::var_os("LOCALAPPDATA").ok_or(io::ErrorKind::NotFound)?)
            .join(r"Programs\Python\Python312\python.exe");
        // Only the fixed formatter is executable. Model output travels on stdin.
        let mut child = Command::new(python).creation_flags(0x08000000)
            .args(["-I","-B","-c",include_str!("export.py"),format])
            .stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::piped()).spawn()?;
        let sent = child.stdin.take().ok_or(io::ErrorKind::BrokenPipe)?.write_all(data.as_bytes());
        let output = child.wait_with_output()?;
        if !output.status.success() || output.stdout.is_empty() {
            return Err(io::Error::other("Document conversion failed. Check the Python document libraries."));
        }
        sent?;
        write_atomic(path,&output.stdout)
    }
    #[cfg(not(windows))]
    Err(io::ErrorKind::Unsupported.into())
}
