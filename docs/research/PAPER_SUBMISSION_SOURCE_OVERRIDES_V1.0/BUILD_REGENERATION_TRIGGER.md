# Paper package regeneration trigger

This file is intentionally separate from the archived, checksum-pinned manuscript source override segments.

A push touching this directory triggers `.github/workflows/build-paper-submission.yml`. The workflow reassembles the pinned source archive and reviewed overrides, downloads the eight original experiment artifacts, validates their digests, regenerates derived tables and figures, rebuilds DOCX/PDF assets, renders visual QA pages, checks ZIP integrity and commits the rebuilt submission package.

Do not place secrets, raw third-party datasets or unreviewed content in this directory.


Regeneration request: rebuild the submission package from the latest manuscript branch head after README and reproducibility-index integration. Do not edit the branch during this run.
