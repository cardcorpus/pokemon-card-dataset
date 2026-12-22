# CardCorpus dataset

The most complete record of Pokémon Trading Card Game cards available,
covering every language they have been printed in: every set, every card, its printings and variants, and
the links between them (the same card in another language, reprints,
shared paintings, Pokémon and characters, artists, distributions).

This snapshot was published on **2026-12-22.2**. It holds:

- 2,345 sets
- 230,592 cards
- 335,154 variants (holo, reverse holo, stamps and the like)
- 944,100 links between the same card in different languages
- 20,206 paintings shared across cards
- 2,795 promo distributions
- 1,025 Pokémon species
- 429 characters
- 498 artists

## Getting it

- **Browse** the files here, under [`v1/`](v1/).
- **Download everything** at once from the
  [latest release](../../releases/latest), always at
  https://github.com/cardcorpus/pokemon-card-dataset/releases/latest/download/cardcorpus-dataset.zip
  (156 MB, 1528 MB unpacked) with a `SHA256SUMS` file.
- **Query the live copy** at
  [pokemon.cardcorpus.com/v1/index.json](https://pokemon.cardcorpus.com/v1/index.json).
  It has the same layout and is updated more often than this repository.

## Layout

Start at [`v1/index.json`](v1/index.json). Its `files` list names every
file with its JSON Schema (in [`v1/schema/`](v1/schema/)), and `pointers`
explains how a reference to a set, card or copy finds its file.

| file | what it holds |
|---|---|
| `v1/sets/<catalog>.json`, `v1/sets/<catalog>/<set>.json` | every set, then each set's cards, printings and variants |
| `v1/cards/<catalog>.json` | a compact list of every card of a catalog |
| `v1/pokemon.json`, `v1/pokemon-cards/`, `v1/pokemon-families/` | Pokémon, their forms and evolutions, and their cards |
| `v1/characters.json`, `v1/characters/` | trainers and other characters, and their cards |
| `v1/artists.json`, `v1/artists/` | artists and their cards |
| `v1/paintings.json`, `v1/paintings/<id>.json` | each painting with every print of it and the links between cards: the same card in other languages, reprints, parallels |
| `v1/distributions.json`, `v1/distributions/`, `v1/distribution-series/` | how promos and stamped cards were given out |
| `v1/collections.json` | curated collections |
| `v1/marketplaces.json`, `v1/marketplaces/` | TCGplayer and Cardmarket product ids |
| `v1/moved.json` | every earlier address that no longer resolves, and where it went |

[`v1/docs/guide.md`](v1/docs/guide.md) explains the ideas the files share
(pointers, ids, a card's copies, the links between cards, pictures and
prices), and [`v1/docs/reference.md`](v1/docs/reference.md) lists every
field of every file.

Pictures are not included. Each picture is an id, and `v1/index.json`'s
`pictures` turns it into an image url.

To download every card picture at once, use
[cardcorpus/pokemon-card-pictures](https://huggingface.co/datasets/cardcorpus/pokemon-card-pictures)
on Hugging Face: every picture as a 960 px AVIF beside its card ids, about
15 GB of Parquet. It is copied from a dataset release, so cards added since
may be missing.

```sh
hf download cardcorpus/pokemon-card-pictures --repo-type dataset --local-dir cardcorpus-pictures
```

## For coding agents

[`skills/cardcorpus/SKILL.md`](skills/cardcorpus/SKILL.md) is an agent
skill: it tells a coding agent where everything is and how to read it. Add
it to an agent that reads skills, for example with
`npx skills add cardcorpus/pokemon-card-dataset`, or copy the folder into
the agent's skills folder. Any other agent can start from
https://www.cardcorpus.com/llms.txt.

## Reporting a mistake

If something looks wrong, such as a missing card, a wrong date or a link
between two cards that aren't the same, please
[open an issue](../../issues/new/choose) and link a page or picture that
shows it. Reports are read in batches. A fix is researched, made upstream
and shows up here in the next snapshot.

The files here are generated, so pull requests that change them can't be
merged; an issue is the way to suggest a change.

## Related

[cardcorpus/pokemon-card-scanner](https://github.com/cardcorpus/pokemon-card-scanner)
recognizes cards in photos, down to the exact print, and names them with this
dataset's ids.

## Licence

The data is licensed under [CC BY 4.0](LICENSE). Credit "CardCorpus" with a
link to this repository or cardcorpus.com. See [NOTICE](NOTICE) for the
trademarks and copyrights of others that the licence doesn't cover.
