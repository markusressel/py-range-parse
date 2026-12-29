# Releasing py-range-parse

Tags are the version with a `v`, e.g. `v1.1.0`, and must match `VERSION_NUMBER` in `setup.py`. The commands take the
version without the `v`. Releases are cut with releasekit, the maintainer's release tool, configured in
[`releasekit.toml`](releasekit.toml).

1. **Write the release notes.** This collects the changes since the last release, with a guide for the notes:

   ```shell
   releasekit release changes -o /tmp/changes.md
   ```

   Write `/tmp/notes.md` from it: `### Upgrade notes`, `### Added`, `### Fixed` and the other headings of Keep a
   Changelog that apply. Without notes, the release gets GitHub's list of the pull requests. This shows the result:

   ```shell
   releasekit release notes --notes /tmp/notes.md
   ```

2. **Prepare** on an up-to-date `master` without local changes. It proposes the version, sets it in `setup.py`, and
   commits and pushes that after you confirm:

   ```shell
   releasekit release prepare --notes /tmp/notes.md
   ```

3. **Publish** once CI has passed for that commit:

   ```shell
   releasekit release publish 1.1.0 --notes /tmp/notes.md
   ```

   It creates the GitHub release after you confirm, which creates the tag. The tag starts the workflow
   [Upload Python Package](.github/workflows/python_publish.yaml), which uploads the package to PyPI. releasekit waits
   for it.

A version on PyPI can't be replaced: a mistake needs a new version. The upload uses an API token of PyPI, stored as the
secret `PYPI_PASSWORD` of the GitHub repository. If PyPI rejects the token, create a new one there, update the secret and
run the failed workflow again.
