# Changelog

## [0.3.0](https://github.com/MahdiFatehi1996/quality4C/compare/quality4c-v0.2.0...quality4c-v0.3.0) (2026-12-06)


### Features

* analyze C projects with CRAP scores ([45a487e](https://github.com/MahdiFatehi1996/quality4C/commit/45a487e2682ab414ed2527eddb38a11f1f903133))
* **ci:** check the docs site on pull requests ([3e8707f](https://github.com/MahdiFatehi1996/quality4C/commit/3e8707f78012292ce0764aba029993e8beaaaa53))
* **ci:** nightly wiring script for the full mutation pass ([493f9f5](https://github.com/MahdiFatehi1996/quality4C/commit/493f9f5c12004e21930e86c7d03e5832cb369658))
* consolidate the suite into one distribution ([b9b22e7](https://github.com/MahdiFatehi1996/quality4C/commit/b9b22e7e9b95e3a745cdbf5aef1791aa8ffcd1c8))
* **docs:** configure the VitePress site ([3c659fc](https://github.com/MahdiFatehi1996/quality4C/commit/3c659fcd8ba57299f6bff7392deb16b5469c7f83))
* **docs:** generate per-tool pages from the tool READMEs ([ef10ce7](https://github.com/MahdiFatehi1996/quality4C/commit/ef10ce7cf19e72d13dda0d4c7b3c560852c5cf36))
* **docs:** generate tool pages from the root README tool sections ([2a13626](https://github.com/MahdiFatehi1996/quality4C/commit/2a1362652e83814a55dcd051e56975a4fde2eb7e))
* **docs:** resolve the displayed version from Q4C_VERSION ([11ea5fa](https://github.com/MahdiFatehi1996/quality4C/commit/11ea5fadbf420ae78585baf09929cb4acf453079))
* find duplicate functions in C projects ([91761d1](https://github.com/MahdiFatehi1996/quality4C/commit/91761d14665a261b26d14edeb822fadffc5ccd9c))
* gate the mutation survivor ratchet ([795bdd1](https://github.com/MahdiFatehi1996/quality4C/commit/795bdd14d93f8c40f2c50eff00c728273e6b3743))
* **gate:** comment ratchet with a reviewed inventory ([ffe516b](https://github.com/MahdiFatehi1996/quality4C/commit/ffe516bc049a34616499f51cb4212698b753ec95))
* **gate:** pre-push quality gate with pytest coverage, crapper and dryer ([e7c5f54](https://github.com/MahdiFatehi1996/quality4C/commit/e7c5f54bca693aaa68ef2cc67467776f8310462a))
* **gate:** read the ratchet baseline from the committed file ([ea97b63](https://github.com/MahdiFatehi1996/quality4C/commit/ea97b63e22dfe8760a27546ffffb5d380df87dd9))
* mutation-test C projects ([8b5fb87](https://github.com/MahdiFatehi1996/quality4C/commit/8b5fb876621042d2a16a222feeefb9d3099de5ae))
* pre-commit Python gate (ruff + mypy) with hook installer ([8a6d6e0](https://github.com/MahdiFatehi1996/quality4C/commit/8a6d6e0a830cb18b5b7f28406ff767964dfdbdd6))


### Bug Fixes

* **docs:** check the version in its footer slot, not anywhere ([07ecd4b](https://github.com/MahdiFatehi1996/quality4C/commit/07ecd4b1e71ff70d8d7ea4524a06c1cc4ec485aa))
* gate green on the single-distribution layout ([0be31ac](https://github.com/MahdiFatehi1996/quality4C/commit/0be31ac6e1ce8cbe04ee96e356db70cc128d0bfd))
* gate works on a fresh clone without package deps installed ([ead601c](https://github.com/MahdiFatehi1996/quality4C/commit/ead601ce3b709acb56b65c3ceeda7982ff2a8c3c))
* **gate:** exclude the generated build tree from the comment ratchet ([9836d64](https://github.com/MahdiFatehi1996/quality4C/commit/9836d64aa810356b147082423bf183b8926f76e4))
* **gate:** fail closed when the environment cannot run the gate ([bd4e5e4](https://github.com/MahdiFatehi1996/quality4C/commit/bd4e5e4c9d605ab316adf05e52ed3d2461efc4a2))
* **gate:** fail the quality gate when dryer exits nonzero ([ce76ecc](https://github.com/MahdiFatehi1996/quality4C/commit/ce76ecc4796a8eceea7cd907ce0dd37d7db09cb9))
* **gate:** mark every script executable ([9b2d045](https://github.com/MahdiFatehi1996/quality4C/commit/9b2d0456220751b86146771b640339d13bd5b632))
* **gate:** name the missing tool in the python gate ([85f6861](https://github.com/MahdiFatehi1996/quality4C/commit/85f6861a8206142b1084f30c7fcdf48b905f72c2))
* keep the gate green on the merged tree ([37c4830](https://github.com/MahdiFatehi1996/quality4C/commit/37c48305fe03ac07a0bc40b6236c229230eeb009))
* mypy covers every tracked Python file ([dde434e](https://github.com/MahdiFatehi1996/quality4C/commit/dde434e75896bfe39caad9a4368ff1f6a281350f))
* satisfy the ruff and mypy default rule sets ([76044af](https://github.com/MahdiFatehi1996/quality4C/commit/76044af1e67e3bacd78582d162edde0c818b0096))


### Documentation

* add the branch protection provisioning checklist ([e7b51d4](https://github.com/MahdiFatehi1996/quality4C/commit/e7b51d4af89aec9f6b3b41a4b655925a1dbdb1b5))
* **ci:** state what the nightly install actually pins ([2690a1c](https://github.com/MahdiFatehi1996/quality4C/commit/2690a1c4ada8c0effbe0dfb2206dffd160ec30e3))
* describe the quality4C suite ([ff09ea1](https://github.com/MahdiFatehi1996/quality4C/commit/ff09ea160344ad4302fc2b266f92302d6ba202af))
* quick start, Learn section, entry-to-Learn links, link check ([b522a0f](https://github.com/MahdiFatehi1996/quality4C/commit/b522a0f8b1b93f049bd2923cb9166ce152c16ca9))
* record C domain glossary and ADRs ([b16abbf](https://github.com/MahdiFatehi1996/quality4C/commit/b16abbf980c3ffdb5df4b9c976515f1ef6915cb1))
* record C domain glossary and ADRs ([e1d17d2](https://github.com/MahdiFatehi1996/quality4C/commit/e1d17d2f7b951715dd586f54f37ae2c5fd29031b))
* record C domain glossary and ADRs ([89188b5](https://github.com/MahdiFatehi1996/quality4C/commit/89188b53d74ddf3f820a99fb15e65b0da5adf005))
* record the applied branch protection settings ([1510002](https://github.com/MahdiFatehi1996/quality4C/commit/151000245fc749858a1c99f0392829c0190f7f19))

## [0.2.0](https://github.com/MahdiFatehi1996/quality4C/compare/quality4c-v0.1.0...quality4c-v0.2.0) (2026-12-06)


### Features

* analyze C projects with CRAP scores ([45a487e](https://github.com/MahdiFatehi1996/quality4C/commit/45a487e2682ab414ed2527eddb38a11f1f903133))
* **ci:** check the docs site on pull requests ([3e8707f](https://github.com/MahdiFatehi1996/quality4C/commit/3e8707f78012292ce0764aba029993e8beaaaa53))
* **ci:** nightly wiring script for the full mutation pass ([493f9f5](https://github.com/MahdiFatehi1996/quality4C/commit/493f9f5c12004e21930e86c7d03e5832cb369658))
* consolidate the suite into one distribution ([b9b22e7](https://github.com/MahdiFatehi1996/quality4C/commit/b9b22e7e9b95e3a745cdbf5aef1791aa8ffcd1c8))
* **docs:** configure the VitePress site ([3c659fc](https://github.com/MahdiFatehi1996/quality4C/commit/3c659fcd8ba57299f6bff7392deb16b5469c7f83))
* **docs:** generate per-tool pages from the tool READMEs ([ef10ce7](https://github.com/MahdiFatehi1996/quality4C/commit/ef10ce7cf19e72d13dda0d4c7b3c560852c5cf36))
* **docs:** generate tool pages from the root README tool sections ([2a13626](https://github.com/MahdiFatehi1996/quality4C/commit/2a1362652e83814a55dcd051e56975a4fde2eb7e))
* **docs:** resolve the displayed version from Q4C_VERSION ([11ea5fa](https://github.com/MahdiFatehi1996/quality4C/commit/11ea5fadbf420ae78585baf09929cb4acf453079))
* find duplicate functions in C projects ([91761d1](https://github.com/MahdiFatehi1996/quality4C/commit/91761d14665a261b26d14edeb822fadffc5ccd9c))
* gate the mutation survivor ratchet ([795bdd1](https://github.com/MahdiFatehi1996/quality4C/commit/795bdd14d93f8c40f2c50eff00c728273e6b3743))
* **gate:** comment ratchet with a reviewed inventory ([ffe516b](https://github.com/MahdiFatehi1996/quality4C/commit/ffe516bc049a34616499f51cb4212698b753ec95))
* **gate:** pre-push quality gate with pytest coverage, crapper and dryer ([e7c5f54](https://github.com/MahdiFatehi1996/quality4C/commit/e7c5f54bca693aaa68ef2cc67467776f8310462a))
* **gate:** read the ratchet baseline from the committed file ([ea97b63](https://github.com/MahdiFatehi1996/quality4C/commit/ea97b63e22dfe8760a27546ffffb5d380df87dd9))
* mutation-test C projects ([8b5fb87](https://github.com/MahdiFatehi1996/quality4C/commit/8b5fb876621042d2a16a222feeefb9d3099de5ae))
* pre-commit Python gate (ruff + mypy) with hook installer ([8a6d6e0](https://github.com/MahdiFatehi1996/quality4C/commit/8a6d6e0a830cb18b5b7f28406ff767964dfdbdd6))


### Bug Fixes

* **docs:** check the version in its footer slot, not anywhere ([07ecd4b](https://github.com/MahdiFatehi1996/quality4C/commit/07ecd4b1e71ff70d8d7ea4524a06c1cc4ec485aa))
* gate green on the single-distribution layout ([0be31ac](https://github.com/MahdiFatehi1996/quality4C/commit/0be31ac6e1ce8cbe04ee96e356db70cc128d0bfd))
* gate works on a fresh clone without package deps installed ([ead601c](https://github.com/MahdiFatehi1996/quality4C/commit/ead601ce3b709acb56b65c3ceeda7982ff2a8c3c))
* **gate:** exclude the generated build tree from the comment ratchet ([9836d64](https://github.com/MahdiFatehi1996/quality4C/commit/9836d64aa810356b147082423bf183b8926f76e4))
* **gate:** fail closed when the environment cannot run the gate ([bd4e5e4](https://github.com/MahdiFatehi1996/quality4C/commit/bd4e5e4c9d605ab316adf05e52ed3d2461efc4a2))
* **gate:** fail the quality gate when dryer exits nonzero ([ce76ecc](https://github.com/MahdiFatehi1996/quality4C/commit/ce76ecc4796a8eceea7cd907ce0dd37d7db09cb9))
* **gate:** mark every script executable ([9b2d045](https://github.com/MahdiFatehi1996/quality4C/commit/9b2d0456220751b86146771b640339d13bd5b632))
* **gate:** name the missing tool in the python gate ([85f6861](https://github.com/MahdiFatehi1996/quality4C/commit/85f6861a8206142b1084f30c7fcdf48b905f72c2))
* keep the gate green on the merged tree ([37c4830](https://github.com/MahdiFatehi1996/quality4C/commit/37c48305fe03ac07a0bc40b6236c229230eeb009))
* mypy covers every tracked Python file ([dde434e](https://github.com/MahdiFatehi1996/quality4C/commit/dde434e75896bfe39caad9a4368ff1f6a281350f))
* satisfy the ruff and mypy default rule sets ([76044af](https://github.com/MahdiFatehi1996/quality4C/commit/76044af1e67e3bacd78582d162edde0c818b0096))


### Documentation

* add the branch protection provisioning checklist ([e7b51d4](https://github.com/MahdiFatehi1996/quality4C/commit/e7b51d4af89aec9f6b3b41a4b655925a1dbdb1b5))
* **ci:** state what the nightly install actually pins ([2690a1c](https://github.com/MahdiFatehi1996/quality4C/commit/2690a1c4ada8c0effbe0dfb2206dffd160ec30e3))
* describe the quality4C suite ([ff09ea1](https://github.com/MahdiFatehi1996/quality4C/commit/ff09ea160344ad4302fc2b266f92302d6ba202af))
* quick start, Learn section, entry-to-Learn links, link check ([b522a0f](https://github.com/MahdiFatehi1996/quality4C/commit/b522a0f8b1b93f049bd2923cb9166ce152c16ca9))
* record C domain glossary and ADRs ([b16abbf](https://github.com/MahdiFatehi1996/quality4C/commit/b16abbf980c3ffdb5df4b9c976515f1ef6915cb1))
* record C domain glossary and ADRs ([e1d17d2](https://github.com/MahdiFatehi1996/quality4C/commit/e1d17d2f7b951715dd586f54f37ae2c5fd29031b))
* record C domain glossary and ADRs ([89188b5](https://github.com/MahdiFatehi1996/quality4C/commit/89188b53d74ddf3f820a99fb15e65b0da5adf005))
* record the applied branch protection settings ([1510002](https://github.com/MahdiFatehi1996/quality4C/commit/151000245fc749858a1c99f0392829c0190f7f19))
