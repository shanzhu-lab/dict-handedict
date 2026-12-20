# dict-handedict

[![CI](https://github.com/shanzhu-lab/dict-handedict/actions/workflows/ci.yml/badge.svg)](https://github.com/shanzhu-lab/dict-handedict/actions/workflows/ci.yml)

`dict-handedict` builds [HanDeDict](https://github.com/gugray/HanDeDict) into a Chinese–German dictionary in CEDICT format, each entry with its Zipf frequency after [wordfreq](https://github.com/rspeer/wordfreq), the most frequent first. It leaves out the editing history and the words of several characters that wordfreq has no frequency for, and keeps every entry of a single character. The data is the work of Gábor L Ugray and the contributors of HanDeDict and of Robyn Speer, and is under [CC-BY-SA-4.0](https://creativecommons.org/licenses/by-sa/4.0/).

## Contents

`nix build` writes `result/`:

| File                | Holds                                                              |
| ------------------- | ------------------------------------------------------------------ |
| `dict-handedict.u8` | the dictionary, an entry per line, each under its ID and frequency |
| `NOTICE.md`         | the source, author and license of each file                        |
| `LICENSES/`         | the text of each license                                           |

[`docs/SCHEMA.md`](docs/SCHEMA.md) describes the format.

## Usage

Download the archive of a [release](https://github.com/shanzhu-lab/dict-handedict/releases). Releases follow Semantic Versioning, and the major version is the schema version of the build.

With Nix, build it, or take the flake as an input and use its `packages.<system>.default`:

```sh
nix build github:shanzhu-lab/dict-handedict
```

From Rust, read it through the crate, pinned to a commit:

```toml
dict-handedict = { git = "https://github.com/shanzhu-lab/dict-handedict", rev = "<commit>" }
```

## Development

```sh
nix develop            # the dev shell, or `direnv allow` once
nix build              # result/
nix flake check        # the build, the tests and the formatting
nix fmt                # format every file
prek install           # run the hooks before every commit
prek run --all-files   # run them by hand
nix flake update handedict   # take the latest export of HanDeDict
```

[`docs/BUILD.md`](docs/BUILD.md) says how the build works.

## Sources

| Source                                           | Author                             | License                                                         | Pinned by                        |
| ------------------------------------------------ | ---------------------------------- | --------------------------------------------------------------- | -------------------------------- |
| [HanDeDict](https://github.com/gugray/HanDeDict) | Gábor L Ugray and the contributors | [CC-BY-SA-3.0](https://creativecommons.org/licenses/by-sa/3.0/) | `flake.lock`, as `handedict`     |
| [wordfreq](https://github.com/rspeer/wordfreq)   | Robyn Speer                        | [CC-BY-SA-4.0](https://creativecommons.org/licenses/by-sa/4.0/) | `builder/uv.lock`, as `wordfreq` |

HanDeDict's CC-BY-SA-3.0 lets an adaptation be shared under a later version, so the build is under CC-BY-SA-4.0, the license of wordfreq's data. wordfreq asks that its frequencies go nowhere without the credits of its own sources, which the header of the dictionary and `NOTICE.md` carry.

## License

The data in `result/` is the work of Gábor L Ugray and the contributors of HanDeDict and of Robyn Speer, and is under [CC-BY-SA-4.0](https://creativecommons.org/licenses/by-sa/4.0/). `result/NOTICE.md` names the license of each file. Only the code is under [MIT](types/LICENSE-MIT) or [Apache-2.0](types/LICENSE-APACHE), at your option. [`REUSE.toml`](REUSE.toml) states the license of every file.
