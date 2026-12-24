# Contributing

Thank you for helping. Bug reports, documentation fixes, ideas and code are all welcome.

## Ask or report

Search the [existing issues](https://github.com/Devilkil/Prompt-to-3d/issues) first, then open a new one with the matching form. For a poor 3D result, include the prompt or image, the quality preset and the GPU. Report security problems as described in [SECURITY.md](SECURITY.md).

## Set up

Follow the [quick start](README.md#quick-start). You do not need a GPU for the interface, the API, accounts, storage or the documentation. The tests replace the AI models with stand-ins.

## Make a change

1. For anything larger than a small fix, open an issue first so we can agree on the approach.
2. Fork the repository and create a branch from `main`.
3. Keep the change to one topic, and add or update tests when behaviour changes.
4. Run the checks below.
5. Open a pull request that says what changed and how you checked it. Add screenshots for visual changes.

```bash
# in PT3-backend, with the virtual environment active
python -m unittest discover -s tests

# in PT3-frontend
npm run lint
npm run build
```

GitHub runs the same checks on every pull request. If your change affects generation and you could not test it on a GPU, say so. That is fine, and it tells the reviewer what to try.

## Style

- Match the code around your change.
- When you add a setting, add it to `app/config.py`, the `.env` examples and [docs/configuration.md](docs/configuration.md).
- Add a line to [CHANGELOG.md](CHANGELOG.md) under an "Unreleased" heading when users will notice the change.
- Never commit model weights, generated files, databases or `.env` files.

## Good places to start

- A waiting list for jobs, instead of the "busy" answer
- Mesh simplification before export
- Texture generation, using the paint stage of Hunyuan3D
- More tests for the storage and admin routes

## Releases

For maintainers: update the version in `PT3-backend/app/main.py` and `PT3-frontend/package.json`, move the changelog entries under the new version, then create a `vX.Y.Z` tag and a GitHub release with the same notes.

By contributing, you agree that your work is released under the [MIT License](LICENSE), and to follow the [code of conduct](CODE_OF_CONDUCT.md).
