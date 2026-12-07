# Issue tracker

Issues are tracked as local Markdown files under `issues/`, numbered sequentially (`0001-*.md`, `0002-*.md`, ...). There is no GitHub remote and the `gh` CLI is not installed, so GitHub issues are not an option for this repo.

Each issue file starts with a level-1 title, then a short metadata block:

```
Labels: <comma-separated>
Blocked by: <issue file names, or "none">
```

Followed by the issue body. Completed work is recorded by moving the file to `issues/done/` rather than deleting it.
