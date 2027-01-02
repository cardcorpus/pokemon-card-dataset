---
name: cardcorpus
description: Use when writing code or answering questions with Pokémon TCG card data from the CardCorpus open dataset (pokemon.cardcorpus.com/v1 or this repository's v1/ files) - sets, cards, variants, pictures, prices, printed text, the same card in other languages, reprints, every card of a Pokémon or artist.
---

# CardCorpus: Pokémon card data

CardCorpus is open, static JSON: every Pokémon TCG set and card in every
language it was printed in (16 catalogs, from English and Japanese to Thai
and Polish), each card's variants, its pictures, prices, printed text, and the
links between prints. No key, no sign-up, CORS open, CC BY 4.0.

- Live API: `https://pokemon.cardcorpus.com/v1/` (updated more often).
- The same files as a dated snapshot: `v1/` in this repository, or the zip at
  `https://github.com/cardcorpus/pokemon-card-dataset/releases/latest/download/cardcorpus-dataset.zip`.

Paths below are relative to `v1/`. Read JSON, never scrape the website.

## Before writing code

1. Read `index.json`. `files` lists every file pattern (such as
   `sets/{set}.json`) with its JSON Schema; `catalogs` lists the catalog ids;
   `pointers` says how a pointer finds its file; `pictures` and `prices`
   are url patterns.
2. Read the schema of each file you will use (`schema/`). Every field has a
   `description`; generate types from the schemas instead of guessing shapes.
3. For an idea you don't know (pointers, variants, links), read the matching
   section of `docs/guide.md`. `docs/reference.md` lists every field.
4. Never guess an address. Follow `index.json` `files`. A wrong address
   answers a JSON 404 that says where to start.

## Where things are

| You want | Read |
|---|---|
| Every set of a catalog | `sets/{catalog}.json` (`sets/english.json`, `sets/japanese.json`) |
| A set's cards and each card's variants | `sets/{set}.json`, where a set id is like `english/base-set` |
| Cards of other sets that came in the same product (a Trainer Kit's promo) | the set's `alsoIncludes`: pointers to variants, not counted in its `cardCount` |
| Search, filter or sort every card of a catalog | `cards/{catalog}.json` (one compact list, about 8 MB) |
| What a card prints (attacks, abilities, text, weakness, retreat) | `text/{set}.json` |
| The same card in another language, reprints, parallels | the card's painting file, below |
| Every card of a Pokémon in one catalog, oldest first | `pokemon-cards/{catalog}/{species}.json` (National Pokédex number; `pokemon.json` lists them). Read each catalog for every language |
| Every card an artist drew in one catalog | `artists/{catalog}/{artist}.json` (`artists.json` lists them). Read each catalog for every language |
| Promos given out at an event or in a product | `distributions/{distribution}.json` |
| Cards that play the same in a deck, whatever the art (English) | the card's `play`, then `plays/{id}.json` |
| What a coded value means (rarity, finish, role, language) | `vocabulary.json`: a `label`, and a `tell` for how to spot it |

## How to read it

- A **pointer** is an object with `$kind` plus the ids that find its target,
  such as `{"$kind": "card", "set": "english/base-set", "id": "4"}`. Look up
  `index.json` `pointers[$kind]`, fill its `file` from the pointer's ids,
  then walk its `path`.
- **Links between cards** live in the card's painting file, not its set
  file. Take the card's `painting.id` from its set file, fetch
  `paintings/{id}.json`, and read `prints[card.set][card.id].links`:
  `counterparts` (keyed by catalog id, such as `counterparts.french`),
  `reprintOf`, `reprints` and `parallels`. Every card a link names is in
  the same file's `prints`, with its name, number and picture. A card with
  no `painting` has no links.
- **Pictures** are ids. Fill one into `pictures.sized` with a width from
  `pictures.widths`: `https://img.cardcorpus.com/s1/{width}/{id}.avif`.
  To download every card picture at once, use
  https://huggingface.co/datasets/cardcorpus/pokemon-card-pictures
  on Hugging Face: every picture as a 960 px AVIF beside its card ids, about
  22 GB of Parquet (`hf download cardcorpus/pokemon-card-pictures
  --repo-type dataset --include "data/*"`). It is copied from a dataset
  release, so cards added since may be missing. Set logos, set symbols and
  Pokémon are in its `sets-and-pokemon/*`, holo foil layers in `foil/*`.
  Don't write your own crawler for the image host: to host a copy of the
  API and its pictures, use
  https://raw.githubusercontent.com/cardcorpus/pokemon-card-dataset/main/tools/mirror.py
  (https://www.cardcorpus.com/docs/self-host).
- **Prices** are per set, keyed by card id then variant id:
  `https://prices.cardcorpus.com/{set}.json` (TCGplayer in USD, Cardmarket
  in EUR); one card's history is
  `https://prices.cardcorpus.com/history/{set}/{card}.json`.
- **Absent means unknown; `null` means known to be none.** For example a
  card with `rarity: null` prints no rarity mark, while one with no
  `rarity` is not known yet. The schema says which fields can be `null`. An
  absent list is empty, and counts are always present.
- **Ids are opaque and permanent.** Store ids, not names or urls. If a
  stored address stops resolving, look it up in `moved.json`.
- Printed text in English is checked against the card; other languages are
  published text not yet checked (`checked: "source"`).

## Being a good client

- Send a User-Agent with your app's name and a url or email, such as
  `MyCardApp/1.2 (+https://example.com)`. Python's bare `urllib` may be
  refused; `requests`, pandas and DuckDB are fine.
- Files are cached for 5 minutes and carry an `ETag`: send it back as
  `If-None-Match` and an unchanged file answers `304` with no body.
- Use one `cards/{catalog}.json` for search rather than fetching every set
  file. DuckDB's `read_json` takes a list of urls, so all catalogs make one
  table.
- Credit the data, such as "Card data from CardCorpus (cardcorpus.com)".
  Pokémon names and card pictures belong to their owners.

## More

- Docs for people, each page also Markdown at its url plus `.md`:
  https://www.cardcorpus.com/docs
- Everything in one file for a model: https://www.cardcorpus.com/llms-full.txt
- A step-by-step React app built on these files:
  https://www.cardcorpus.com/docs/tutorial
- Python, pandas and DuckDB: https://www.cardcorpus.com/docs/python
- Moving from pokemontcg.io: https://www.cardcorpus.com/docs/pokemontcg-io
- A wrong or missing card: open an issue in this repository with a link to
  a page or picture that shows it.
