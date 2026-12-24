# Changelog

This file lists the notable changes in each version. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/).

## [2.1.0] - 2026-12-25

The first tagged release.

### Security

- **Admin access is now off by default.** Before, the user ID `admin` was an administrator, so whoever registered that name first could open the admin routes. If you rely on this, set `ADMIN_USER_IDS=["admin"]` before you update.
- The login rate limit can no longer be avoided by sending a made-up `X-Forwarded-For` header.
- Updated the web interface's development packages. `npm audit` reported 22 problems before and none now.

### Added

- Guides for deployment, configuration, the API, the architecture and LoRA training.
- Automated tests, linting and builds on every push and pull request.
- `is_admin` in the user profile returned by the API.
- Contributing guide, security policy, code of conduct, and issue and pull request templates.

### Changed

- `scripts/cloud_setup.sh` installs Hunyuan3D-2.1, the app's default. It used to install 2.0.
- The Docker image selects the Hunyuan3D-2.0 weights that match the package inside it.
- `cloud_setup.sh` and `deploy.sh` moved to `scripts/`, and the deployment guides moved to `docs/`.
- The admin panel follows `ADMIN_USER_IDS` instead of a fixed name.
- The viewer frames models more closely.

### Fixed

- Models appeared as flat white shapes in the viewer. Surface detail is visible now.
- The last progress step could stay unfinished after the model was ready.
- The "Generated Model" heading was cut off, and its download button was out of place.
- A model without a concept image showed an unrelated stock photo. It now says that no image is available.
- The password hint said 8 characters, but the minimum is 12.
- Removed a "forgot password" link that did nothing.
- Repaired unreadable characters in the deployment guide and scripts.
- Corrected the README, which described an API route that does not exist and said there was no licence.

## 2.0.0 - 2026-08-16

Not tagged. A summary of the work between March and August 2026.

### Added

- Text to 3D with SDXL and Hunyuan3D, and image to 3D from an upload.
- Accounts, private job history and an admin review workflow.
- Postgres and Cloudflare R2 as alternatives to local storage.
- Quality presets, SDXL LoRA support and training scripts.
- Docker image and GPU server scripts.
- MIT licence.

[2.1.0]: https://github.com/Devilkil/Prompt-to-3d/releases/tag/v2.1.0
