{
  description = "HanDeDict without its editing history, each entry with its Zipf frequency after wordfreq";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixpkgs-unstable";
    handedict = {
      url = "github:gugray/HanDeDict";
      flake = false;
    };
    rust-overlay = {
      url = "github:oxalica/rust-overlay";
      inputs.nixpkgs.follows = "nixpkgs";
    };
    crane.url = "github:ipetkov/crane";
    treefmt-nix = {
      url = "github:numtide/treefmt-nix";
      inputs.nixpkgs.follows = "nixpkgs";
    };
    pyproject-nix = {
      url = "github:pyproject-nix/pyproject.nix";
      inputs.nixpkgs.follows = "nixpkgs";
    };
    uv2nix = {
      url = "github:pyproject-nix/uv2nix";
      inputs = {
        pyproject-nix.follows = "pyproject-nix";
        nixpkgs.follows = "nixpkgs";
      };
    };
    pyproject-build-systems = {
      url = "github:pyproject-nix/build-system-pkgs";
      inputs = {
        pyproject-nix.follows = "pyproject-nix";
        uv2nix.follows = "uv2nix";
        nixpkgs.follows = "nixpkgs";
      };
    };
  };

  outputs =
    {
      self,
      nixpkgs,
      handedict,
      rust-overlay,
      crane,
      treefmt-nix,
      pyproject-nix,
      uv2nix,
      pyproject-build-systems,
    }:
    let
      inherit (nixpkgs) lib;
      forAllSystems =
        f:
        lib.genAttrs [ "x86_64-linux" "aarch64-linux" "aarch64-darwin" ] (
          system:
          f (
            import nixpkgs {
              inherit system;
              overlays = [ (import rust-overlay) ];
            }
          )
        );

      workspace = uv2nix.lib.workspace.loadWorkspace { workspaceRoot = ./builder; };
      overlay = workspace.mkPyprojectOverlay { sourcePreference = "wheel"; };
      pyprojectOverrides = final: prev: {
        jieba = prev.jieba.overrideAttrs (old: {
          nativeBuildInputs = old.nativeBuildInputs ++ final.resolveBuildSystem { setuptools = [ ]; };
        });
      };

      project =
        pkgs:
        let
          toolchain = pkgs.rust-bin.fromRustupToolchainFile ./rust-toolchain.toml;
          craneLib = (crane.mkLib pkgs).overrideToolchain (_: toolchain);
          cargo = {
            pname = "dict-handedict";
            version = "1.0.0";
            src = craneLib.cleanCargoSource ./.;
            strictDeps = true;
          };
          cargoArtifacts = craneLib.buildDepsOnly cargo;
          reader = craneLib.buildPackage (
            cargo
            // {
              inherit cargoArtifacts;
              cargoExtraArgs = "-p dict-handedict --example read";
              doCheck = false;
            }
          );
          pythonSet =
            (pkgs.callPackage pyproject-nix.build.packages { python = pkgs.python315; }).overrideScope
              (
                lib.composeManyExtensions [
                  pyproject-build-systems.overlays.default
                  overlay
                  pyprojectOverrides
                ]
              );
          venv = pythonSet.mkVirtualEnv "dict-handedict-builder" workspace.deps.default;
          dataset =
            pkgs.runCommand "dict-handedict"
              {
                meta = {
                  description = "HanDeDict without its editing history, each entry with its Zipf frequency after wordfreq";
                  homepage = "https://github.com/shanzhu-lab/dict-handedict";
                  license = [ lib.licenses.cc-by-sa-40 ];
                };
              }
              ''
                ${venv}/bin/python -I ${./builder/build.py} \
                  --input ${handedict}/handedict.u8 \
                  --rev ${handedict.rev} \
                  --licenses ${pkgs.spdx-license-list-data.text}/text \
                  --out $out
              '';
          treefmt = treefmt-nix.lib.evalModule pkgs {
            projectRootFile = "flake.nix";
            programs = {
              nixfmt.enable = true;
              taplo.enable = true;
              ruff-format.enable = true;
              rustfmt = {
                enable = true;
                package = toolchain;
                edition = "2024";
              };
              dprint = {
                enable = true;
                includes = [
                  "*.md"
                  "*.json"
                  "*.yaml"
                  "*.yml"
                ];
                settings = {
                  markdown.textWrap = "maintain";
                  plugins = pkgs.dprint-plugins.getPluginList (
                    plugins: with plugins; [
                      dprint-plugin-markdown
                      dprint-plugin-json
                      g-plane-pretty_yaml
                    ]
                  );
                };
              };
            };
            settings.formatter.dprint.options = [ "--no-gitignore" ];
            settings.global.excludes = [
              "LICENSES/*"
              "*/LICENSE-*"
              "builder/uv.lock"
            ];
          };
        in
        {
          inherit
            toolchain
            craneLib
            cargo
            cargoArtifacts
            reader
            venv
            dataset
            treefmt
            ;
        };
    in
    {
      packages = forAllSystems (
        pkgs:
        let
          inherit (project pkgs) dataset;
        in
        {
          default = dataset;
          dict-handedict = dataset;
        }
      );

      checks = forAllSystems (
        pkgs:
        let
          p = project pkgs;
        in
        {
          package = p.dataset;
          tests = p.craneLib.cargoNextest (p.cargo // { inherit (p) cargoArtifacts; });
          read = pkgs.runCommand "dict-handedict-read" { } ''
            ${p.reader}/bin/read ${p.dataset}/dict-handedict.u8
            touch $out
          '';
          formatting = p.treefmt.config.build.check self;
        }
      );

      devShells = forAllSystems (
        pkgs:
        let
          p = project pkgs;
        in
        {
          default = pkgs.mkShell {
            packages = with pkgs; [
              p.toolchain
              p.treefmt.config.build.wrapper
              p.venv
              prek
              typos
              reuse
              statix
              deadnix
              actionlint
              zizmor
              cargo-deny
              cargo-nextest
              cargo-shear
              uv
              ruff
              ty
            ];
            env = {
              UV_PYTHON = "${p.venv}/bin/python";
              UV_PYTHON_DOWNLOADS = "never";
              UV_NO_SYNC = "1";
            };
          };
        }
      );

      formatter = forAllSystems (pkgs: (project pkgs).treefmt.config.build.wrapper);
    };
}
