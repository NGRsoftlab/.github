# NGR Softlab · GitHub profile

[Organization](https://github.com/NGRsoftlab) · [English](profile/README.md) · [Русский](profile/README.ru.md) · [Artwork](branding/BRAND_GUIDE.md)

The public organization profile lives in `profile/README.md`. The two language editions share one project catalog.

## Updating the catalog

[Update project catalog](https://github.com/NGRsoftlab/.github/actions/workflows/catalog.yml) runs at 03:17 UTC daily, on relevant pushes to main and on manual dispatch. The workflow reads public GitHub REST metadata and commits only changed profile files in this repository. Branch rules must allow that push. A failed request preserves the existing catalog.

Edit the copy around the catalog markers directly in each README. The generator owns the section between `<!-- catalog:start -->` and `<!-- catalog:end -->`. Keep both markers.

New public projects are grouped by name, topics and primary language. Unknown projects can appear under Other. Forks, mirrors, archived, disabled and explicitly deprecated projects are filtered out. GitHub does not mark every manual copy as a fork. Update the exclusions in `scripts/catalog.py` for exceptions.

The baseline in `scripts/projects.json` provides bilingual descriptions and categories. When the source description changes, both editions show the current GitHub description in its original language. To restore localized copy, update both summaries and set `about_hash` to the result of `signature(description)` in the generator. A blank description uses the curated text if available. Names match case-insensitively. A rename is handled as a new project.

## Local checks

Run from the repository root with Python 3.10 or later. No third-party packages are needed.

```sh
python3 -B -m unittest discover -s tests -v
python3 -B scripts/catalog.py
git diff -- profile/
```

The optional `--sample` flag renders the initial catalog offline and replaces both catalog sections. Use it only for previews in a working copy.

[GitHub profile documentation](https://docs.github.com/en/organizations/collaborating-with-groups-in-organizations/customizing-your-organizations-profile) · [Repository API](https://docs.github.com/en/rest/repos/repos#list-organization-repositories) · [Scheduled runs](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)
