# How the build works

The repository has two parts:
`types/`, the Rust crate `dict-handedict` that reads the build, and `builder/`, the Python script that writes it.
The builder is in Python as wordfreq and the jieba segmenter it splits Chinese with have no Rust counterpart.

## The source

HanDeDict publishes `handedict.u8` in its repository, exported nightly, with the full history of every entry as comment lines.
The flake input `handedict` pins a commit of it in `flake.lock`.
wordfreq and jieba are pinned by `builder/uv.lock`, which the flake reads through uv2nix.
A new release of either changes the frequencies, and is a change of the dataset.

## The build

`builder/build.py` reads the export and writes `result/`:

- `dict-handedict.u8`, [`SCHEMA.md`](SCHEMA.md) says what it holds,
- `NOTICE.md`, from the same values as the header of the dictionary, so the two cannot disagree,
- `LICENSES/`, the texts of CC-BY-SA-4.0 and of HanDeDict's CC-BY-SA-3.0.

The builder stops when HanDeDict's header no longer says CC-BY-SA 3.0, when wordfreq's README no longer says CC BY-SA 4.0, and on any line of the export it cannot read.

`nix flake check` builds the dataset, runs the tests of the crate, reads `result/` back through it with its example `read`, and checks the formatting.
CI also rebuilds the dataset with `nix build --rebuild`, which fails when a second build differs from the first.
Every Monday it builds against the latest export, so a change of format or license upstream shows before the input is updated.

## When HanDeDict changes

1. Run `nix flake update handedict`.
2. Run `nix build` and `nix flake check`, and compare the new `result/` with the last.
3. If the format of `dict-handedict.u8` changes, raise `SCHEMA` in `builder/build.py` and in the crate, and release a new major version.

A release is a tag `v<major>.<minor>.<patch>` on `main`.
The release workflow builds `result/` and attaches it as `dict-handedict-<tag>.tar.gz` with its SHA-256.
