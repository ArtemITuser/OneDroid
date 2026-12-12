# Migrating an existing firmware installation

OneDroid keeps the prepared iOS system under the app's private `files/` directory:
`files/root/` is the bootable system, and `files/firmware/` contains downloaded firmware
components (including resumable partial downloads). Android does not expose another app's
private directory to OneDroid, even when both apps are on the same phone.

The upstream iDroid package is `dev.idroid.panel`; the OneDroid fork is
`dev.onedroid.panel`. If the old app is still installed, its data can be copied without
downloading the firmware again. Both apps must be debuggable for Android's `run-as` command
to grant access.

On Windows, connect the phone with USB debugging enabled and run from the repository root:

```bat
tools\migrate-existing-installation.cmd
```

The helper copies `root/`, `firmware/`, `watch/`, and the selected-device marker directly
between the two app sandboxes through ADB. It does not uninstall the source app, delete source
files, download anything, or create a temporary 10+ GB archive on the phone. It refuses to
merge into a destination that already has firmware/root data, to avoid mixing installations.

For a different source package name, pass it as the first argument:

```bat
tools\migrate-existing-installation.cmd com.example.oldpackage dev.onedroid.panel
```

After a successful transfer, reopen OneDroid. A restored `root/sbin/launchd` means the prepared
system is already present; restored files under `firmware/` should be recognized as complete
or resumable download data.

## Important limits

- The old app must still be installed. If it was removed with a normal uninstall, Android
  deletes its private data. The current manifest also has `allowBackup=false`, so OneDroid
  cannot restore that data from Android's automatic app backup.
- If `run-as` reports that the old package is not debuggable, this helper cannot read its
  private files. The old app needs an explicit export mechanism or a debuggable build.
- Do not uninstall the old app until the transfer reports success and OneDroid detects the
  restored system.
- Keep the same signing keystore for future APK updates. Changing the signing key can force an
  uninstall; that removes the firmware and the prepared system along with the app data.
