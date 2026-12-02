# Windows relaunch can show an empty profile when two launch contexts resolve the same data path differently

Draft for the Orca issue tracker. Observed on Windows x64 with an existing installation, a custom launcher, and a packaged desktop host. The original recovery used Orca 1.4.285. A fresh installation using only the stock updater still needs a control run.

## What the user saw

A desktop relaunch after an update showed the default workspace. Existing projects, bots and group conversations had disappeared from the UI. The earlier data still existed in another physical directory. Opening the same logical profile path from different Windows process contexts produced different file origins.

## Evidence

A read-only check on the affected machine resolved the main profile database and each existing SQLite sidecar independently. Both checks used the same logical path, ending in `profiles\local-default\profile-state.db`. No Orca window was launched by the check.

| Process that ran the probe | Main DB | WAL | SHM |
| --- | --- | --- | --- |
| Process from the packaged host | Package LocalCache | Native Roaming | Native Roaming |
| Process started via Windows Explorer | Native Roaming | Native Roaming | Native Roaming |

An earlier recovery preserved both stores, checked consistent copies, then restored the populated profile into the native location. The app's own reader recovered the expected projects and conversations. A local launcher that delegates to Explorer was tested with a substitute executable. The next real updater handoff through that launcher remains untested.

## Proposed clean reproduction

1. In a disposable Windows account, install a specified Orca build and record the installation type. Create a synthetic project, bot, group and message. Close it normally.
2. Use Explorer for both an initial launch and a relaunch. Check which synthetic objects survive and record the physical origin of the main database and any existing sidecars.
3. In a separate disposable profile, repeat with the packaged host as the initial parent, then relaunch from Explorer. Record the host packaging type, launch arguments, app version and the same observations.
4. Repeat with an actual update and capture the updater's relaunch context. Compare the result with an ordinary restart of the same version. Record absent sidecars as absent; never fabricate them in a live profile.

## Expected behavior and suggested change

Show the effective data location when startup selects an apparently empty profile. Carry an explicitly selected profile through the updater handoff where possible. If Orca detects a second store, show a read-only diagnostic and offer an explicit recovery path after backup. A maintainer can validate the fix by checking the same synthetic conversation before and after updating, from both launch contexts.

[Microsoft file redirection reference](https://github.com/microsoft/MSIX-PackageSupportFramework/blob/main/fixups/FileRedirectionFixup/readme.md) · [SQLite WAL](https://sqlite.org/wal.html) · [Orca contribution guide](https://github.com/stablyai/orca/blob/main/.github/CONTRIBUTING.md)
