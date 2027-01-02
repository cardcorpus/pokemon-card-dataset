# CardCorpus dataset

The most complete record of Pokémon Trading Card Game cards available,
covering every language they have been printed in: every set, every card, its printings and variants, and
the links between them (the same card in another language, reprints,
shared paintings, Pokémon and characters, artists, distributions).

This snapshot was published on **2027-01-02**. It holds:

- 2,356 sets
- 231,723 cards
- 337,675 variants (holo, reverse holo, stamps and the like)
- 953,420 links between the same card in different languages
- 20,248 paintings shared across cards
- 3,273 promo distributions
- 1,025 Pokémon species
- 429 characters
- 498 artists

## Coverage

How much of each language is filled in, as of this snapshot:

| Language | Sets | Cards | Picture | Rarity | Illustrator | Card text |
|---|---:|---:|---:|---:|---:|---:|
| English | 324 | 25,336 | 99.8% | 100% | 99.9% | 99.9% |
| Japanese | 451 | 28,535 | 99.7% | 99.9% | 99.9% | 93% |
| Simplified Chinese | 141 | 13,490 | 100% | 100% | 100% | 98% |
| Korean | 284 | 20,706 | 99.5% | 99% | 99.9% | 95% |
| Traditional Chinese | 137 | 15,265 | 99.5% | 100% | 99.9% | 96% |
| Thai | 105 | 14,023 | 97% | 100% | 99% | 85% |
| Indonesian | 96 | 14,140 | 98% | 100% | 99.9% | 94% |
| French | 186 | 21,063 | 99.9% | 100% | 100% | 99.6% |
| German | 181 | 21,050 | 99.7% | 100% | 100% | 99% |
| Italian | 176 | 20,790 | 99% | 100% | 100% | 93% |
| Spanish | 128 | 17,462 | 99% | 100% | 100% | 99% |
| Portuguese | 113 | 15,959 | 98% | 100% | 100% | 94% |
| Latin American Spanish | 19 | 2,363 | 99.8% | 100% | 100% | 98% |
| Dutch | 3 | 228 | 100% | 100% | 100% | 100% |
| Russian | 10 | 1,073 | 97% | 100% | 100% | 10% |
| Polish | 2 | 240 | 94% | 100% | 100% | 10% |
| **All** | 2,356 | 231,723 | 99% | 99.9% | 99.9% | 95% |

**Picture** counts cards with a picture of their own. **Rarity** and
**Illustrator** include cards that were checked and print none. **Card text**
counts cards whose attacks, abilities and rules are recorded; outside English,
most of it hasn't been checked against the card yet.

The [coverage page](https://pennysleeve.app/coverage) has the latest numbers in more detail, and
lists the sets known to be printed in a language but not added yet.

## Getting it

- **Browse** the files here, under [`v1/`](v1/).
- **Download everything** at once from the
  [latest release](../../releases/latest), always at
  https://github.com/cardcorpus/pokemon-card-dataset/releases/latest/download/cardcorpus-dataset.zip
  (165 MB, 1587 MB unpacked) with a `SHA256SUMS` file.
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
`pictures` turns it into an image url. You can hotlink those urls or mirror
the pictures: see [License and image use](https://www.cardcorpus.com/docs/license).

To download every card picture at once, use
[cardcorpus/pokemon-card-pictures](https://huggingface.co/datasets/cardcorpus/pokemon-card-pictures)
on Hugging Face: every picture as a 960 px AVIF beside its card ids, about
22 GB of Parquet. It is copied from a dataset release, so cards added since
may be missing. The set logos, set symbols, Pokémon and holo foil layers are
there too, in folders of their own.

```sh
hf download cardcorpus/pokemon-card-pictures --repo-type dataset --local-dir cardcorpus-pictures --include "data/*"
```

## Hosting your own copy

[`tools/mirror.py`](tools/mirror.py) copies the dataset and every picture to a
folder any web server can serve, with the same paths as our hosts. Run it
again to fetch only what is new. It needs Python 3.9 or later and nothing
else.

```sh
python3 mirror.py cardcorpus --base-url https://cards.example.com
```

[Host your own copy](https://www.cardcorpus.com/docs/self-host) has the sizes,
the options and a web server config.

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

## License and image use

Yes, you can use this commercially. The data is licensed under
[CC BY 4.0](LICENSE): credit "CardCorpus" with a link to this repository or
cardcorpus.com. You can also hotlink or mirror our card pictures, but the
artwork belongs to its copyright owners, and we can't give permission for it.

[License and image use](https://www.cardcorpus.com/docs/license) answers the
usual questions. [NOTICE](NOTICE) lists the trademarks and copyrights of
others that the license doesn't cover.
