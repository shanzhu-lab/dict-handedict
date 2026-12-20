# Contributing

A contribution comes in under the license of the files it changes, as [`REUSE.toml`](REUSE.toml) states it.
There is nothing to sign.

## Data

The dictionary is built from HanDeDict and wordfreq, and no entry is kept here by hand.
A correction of an entry goes to HanDeDict, at https://handedict.zydeo.net/, where it comes in under HanDeDict's license, and reaches this repository with the next export.

## Code

The code is under MIT OR Apache-2.0, at your option.
Unless you explicitly state otherwise, any contribution intentionally submitted for inclusion in the work by you, as defined in the Apache-2.0 license, shall be dual licensed as above, without any additional terms or conditions.

## Checks

Run the hooks before you open a pull request:

```sh
nix develop -c prek run --all-files
nix flake check
```
