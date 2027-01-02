# CardCorpus API guide

CardCorpus is an open dataset of Pokémon Trading Card Game cards in English,
Japanese and Simplified Chinese, published as plain JSON files at
`https://pokemon.cardcorpus.com/v1/`. There is no key and no sign-up, every file
allows cross-origin reads, and no server code runs on a read.

This guide explains the ideas the files share. Every field of every file is
in the [field reference](https://pokemon.cardcorpus.com/v1/docs/reference.md), which
is generated from the JSON Schemas under `/v1/schema/`. The schema
descriptions point back here by section.

## Quick start

1. Open [`/v1/index.json`](https://pokemon.cardcorpus.com/v1/index.json). It lists
   every file with its schema (`files`), how to follow a pointer
   (`pointers`), and the url recipes for pictures, prices and marketplace
   links.
2. Open `/v1/sets/{catalog}.json` for a catalog's sets, then `/v1/sets/{set}.json` for one
   set with all its cards and each card's variants.
3. To find a card by name or number across every set, read
   `/v1/cards/{catalog}.json`, one file per catalog: `cards/english.json`,
   `cards/japanese.json`, `cards/zh-hans.json`.
4. To show a coded value (a rarity, a finish, a role) as words, look it up
   in `/v1/vocabulary.json`.

A set id contains a slash (`english/base-set`) and goes into a url as
it is: `https://pokemon.cardcorpus.com/v1/sets/english/base-set.json`. Do not
url-encode the id as a whole, since `english%2Fbase-set` is not a
path the server has. Encode each part between slashes if you encode at all.

## Conventions

- **Absent means unknown or not applicable.** There are no nulls, and an
  absent list is an empty one. The one exception is a reprint's `differs:
  []`, which says nothing we compare differs.
- **Every count is always present**, 0 and 1 included, and is named for its
  unit: `cardCount`, `variantCount`, `printCount`, `setCount`.
- **Ids are opaque and never change once published.** See
  [Identifiers](#identifiers).
- **Card and variant.** A *card* is one entry of a set's checklist. A
  *variant* is one physical version of that card you can own: a print run, a
  finish, a stamp, an error. In the files a variant is an entry of the card's
  `variants`, and a pointer to one has `$kind: "variant"`. The price files
  call a variant a copy: their `copies` are keyed by variant id.
- **Catalog is not language.** A set's `catalog` is the numbering structure
  it is filed in: `english`, `japanese`, `zh-hans`, `zh-hant`, `thai`, `indonesian`, `french` or `korean`. Its `language`
  is the language its cards are printed in. Almost every `english`
  set is English, but the French McDonald's sets are `english` too,
  so read `language` when you mean a language. The vocabulary's label for
  the `english` catalog is "English" because that is what a list of
  catalogs shows it as; it is a display name, not a claim about every card.
- **Lists have a stated order**, given in each file's schema description.
  Lists of cards across sets run oldest first.

## Identifiers

Public ids are slugs. An id never changes once published, even when the
name, number or finish it was first derived from is corrected, so treat an
id as opaque and don't read meaning out of it (`unlimited-holo` is a name,
not a statement about the finish).

| Thing | Id | Unique within |
| --- | --- | --- |
| Set | `<catalog>/<slug>`, `english/base-set` | everything |
| Card | usually its number, `4`; a name slug where a number repeats or is missing | its set |
| Variant | a slug of its physical axes, `first-edition-holo`, or `plain` | its card |
| Species | its National Pokédex number, **a number**: `6` | everything |
| Form | `"6"` for the default form, `"6:mega-x"` otherwise, a string | everything |
| Era | `<catalog>/<slug>`, `english/original-series` | everything |
| Artist, character, distribution, line, family | a slug | everything |

A card is addressed by its set's id and its own, a variant by its set's,
its card's and its own. Card ids are not unique across sets.

A species id is the only id that is a number. Every other id is a string,
so compare species ids as numbers (or convert both sides to strings) rather
than with a strict comparison against a string.

Only a merge, a split, a move or a removal retires an address.
`/v1/moved.json` lists every retired address and what became of it:
`{"from": <pointer>, "merged": <pointer>}`, `"moved"`, `"split": [<pointer>,
…]` or `"removed": true`. You only need it when a pointer you stored stops
resolving.

## Pointers

Wherever a file names another entity it uses a pointer: an object whose
`$kind` says what it points at and whose other keys are the ids that find
it.

```json
{ "$kind": "card", "set": "english/base-set", "id": "4" }
```

Whatever has a `$kind` says its own id as `id`, the same `id` its target has
in its own file. The ids beside it say what it is in: a card's `set`, a
variant's `set` and `card`. A card reads the same wherever you meet it, as a
pointer in a list or as the card itself in its set's file.

`index.json`'s `pointers` says how to resolve each kind: fill the `{…}` in
`file` from the pointer's ids and open it, then walk `path` in order, at
each step picking from `list` the item whose `match` field equals the
pointer's `by` field. One short function resolves every kind.

| `$kind` | Ids | File | Then pick |
| --- | --- | --- | --- |
| `set` | `id` | `sets/{id}.json` | the file |
| `card` | `set`, `id` | `sets/{set}.json` | `cards` by `id` |
| `variant` | `set`, `card`, `id` | `sets/{set}.json` | `cards` by `card`, then its `variants` by `id` |
| `set-version` | `set`, `id` | `sets/{set}.json` | `versions` |
| `painting` | `id` | `paintings/{id}.json` | the file |
| `era` | `id` | `eras.json` | `eras` |
| `line` | `id` | `lines.json` | `lines` |
| `species` | `id` | `pokemon.json` | `species` by `dex` |
| `form` | `species`, `id` | `pokemon.json` | `species` by `dex`, then its `forms` by `id` |
| `pokemon-family` | `id` | `pokemon-families/{id}.json` | the file |
| `artist` | `id` | `artists.json` | `artists` |
| `character` | `id` | `characters.json` | `characters` |
| `distribution` | `id` | `distributions/{id}.json` | the file |
| `distribution-series` | `id` | `distribution-series/{id}.json` | the file |
| `collection` | `id` | `collections.json` | `collections` |

A pointer often carries more than its ids, so you can show the target
without opening its file. Every extra key is one of two things:

- **a variant of the target's own field**, equal to it: a `name`, a `picture`,
  a `language`. The build fails if a variant differs from the target;
- **a fact about the link itself**, which the target doesn't have: a
  reprint's `differs`, a counterpart's `printCount`, a
  person's `roles` on a card, a set link's `relation`.

If the target has a field of that name, the key is a variant. If it doesn't,
the key is a fact of the link. A species or form pointer carries the
`name`, so most pages never need `pokemon.json` (about 200 KB compressed)
just to label a card's Pokémon.

## Sets

`sets/{catalog}.json` lists every set of a catalog by era, release date, then `position`
(which orders sets of one day), then name. Each has its `type`
(`expansion`, `special_expansion`, `promo`, `deck`, `box`, `prize`,
`tie_in` or `energy`), its `era` (an era pointer with its `name`), its
`language`, when it came out (`released`), and its `code`, `logo` and
`symbol`. A set is in one language: its `name` is as it prints it, and
`englishName` is its name in English ([Names](#names)).

The set list comes a catalog at a time: `sets/english.json`,
`sets/japanese.json`, `sets/zh-hans.json`. There is no file of every
catalog's sets; `index.json` lists the catalogs in `catalogs`, each with its
`id`, `name`, main `language`, the `languages` its cards are printed in and
its `setCount`, `cardCount` and `variantCount`, so for all of
them read each one's list. A set's id is two segments, `{catalog}/{slug}`,
so `sets/english.json` is a catalog's list and
`sets/english/base-set.json` is a set.

A set file adds its description, print runs, versions, sections, links to
other sets (`links`, set pointers with a `relation` of `equivalent`,
`subset_of`, `merged_into` or `companion`) and every card (`cards`).

A few products held cards that print another set's number: the 2018 Sun &
Moon Trainer Kit's Alolan Sandslash half is 30 cards, two of them the promo
SM127. Those are listed once, in the set whose number they print, and the
product points at them in `alsoIncludes`, a variant pointer each. They
aren't in the product's own `cards` or `cardCount`, so add them for
everything it held.

## A card

A card says where it is the same way wherever you meet it: `$kind`
(`"card"`), `set` and `id`, which is also the pointer to it. A card in a
set file has those, `name` and `englishName` ([Names](#names)), `number` (`printed`, the number
as the card prints it, and `short`, that number without its set total:
`4` for `4/102`, and the whole number where it has no total, `No. 006`),
`rarity`, `cardType`, `language`, `credit` and `artists`, `released`,
`species` and `characters`, `picture`, its `variants` and its
`links` to other cards. A card in a list across sets is the same card with
fewer fields ([Card lists](#card-lists)), so code written for a listed
card also takes a set file's card.

### Names

Every card and set has a `name`, as it prints it in its language, and an
`englishName`. A Japanese Charizard is `"name": "リザードン", "englishName":
"Charizard"`; on an English card the two are the same. Search and sort by
`englishName` to find a card across languages, and show `name` to show the
card as printed. Where no source gives the printed name yet (most Simplified
Chinese cards before 2025, and every set so far), `name` is the English
name too. Every card pointer that copies a card's `name` copies its
`englishName` beside it.

### Subtitles

Some cards print a smaller name beside their own to say which of several
cards of one name they are: every Professor's Research from Sword & Shield on
prints its professor, and every Boss's Orders its boss. That is the card's
`englishSubtitle`: `"englishName": "Professor's Research",
"englishSubtitle": "Professor Oak"`. It isn't part of the name, because the
game counts every Professor's Research as one card whatever professor it
shows. A subtitle is always one of the card's `characters`. `subtitle` is
the same name as the card prints it, in its language, beside its printed
`name`: `"name": "Recherches Professorales", "subtitle": "Professeur Chen"`
on a French card. To show it the way the card does, join the two:
"Professor's Research (Professor Oak)". Card pointers that copy a card's
`name` copy its `subtitle` and `englishSubtitle` too.

### Which variant field do I use?

A card has several fields that name one of its variants. They answer
different questions, and each differs from the others in stated cases:

| Field | Question it answers | When it differs |
| --- | --- | --- |
| `variants` | What are all the variants of this card? | The full list, in role order. |
| `defaultVariant` | Which one variant stands for the card (a tile, a price)? | Always present. The standard variant, or the first test print on a test-only card. |
| `picture.front.of` | Whose photo is the card's picture? | Usually `defaultVariant`. It differs on about 390 cards whose default variant has no photo of its own: it then names the variant standing in, or the original card's variant on a reprint with no photo at all. Read it instead of assuming the picture shows the default variant. |
| `printRuns` | Which variants are the card's print runs, in printing order? | Only on a card printed in more than one run. |
| `collectingVariations` | Which variants are the same thing apart from their print run? | Groups of `variants` that differ only by edition: "Holo" holds 1st Edition, Shadowless and Unlimited holos. For apps that let someone record "the holo one" without saying which run. `masterSet` marks the groups in the master set. |
| `defaultCollectingVariation` | Which group is `defaultVariant` in? | Always present. |
| `defaultCollectingCopy` | Should a quick "I own this" save the exact variant as well as the group? | Present only where the default group has more than one print run, and then always equal to `defaultVariant`. Absent otherwise. It is a flag in the shape of an id. |

On a variant:

| Field | Meaning | When it differs |
| --- | --- | --- |
| `edition` | The edition the variant is, a physical fact about it: `first_edition`, `shadowless`, `unlimited`. | Absent where the variant's edition isn't recorded. |
| `printRun` | Which of the set's `printRuns` the variant came out in. | Equal to `edition` wherever both are present. It is `unlimited` on about 1,400 variants with no `edition` whose set has runs, and absent on about 1,000 variants whose `edition` has no known place among the set's runs. Use `printRun` to look a run up in the set's `printRuns`, and `edition` to say what the variant is. |

If you only want to show a card, read `defaultVariant` and `picture`. If you
only want to list its variants, read `variants`. The collecting fields are
there for collection apps and can be ignored otherwise.

## Version roles

Each variant has a `role`, what it is on its card, and `variants` lists them
in this order: `standard` (the variant with nothing of its own; one per card,
except on a test-only card), `print_run` (another edition in the standard
variant's finish), `parallel` (another finish from the same packs, such as a
reverse holo), `serial_code` (another printed code of the same version),
`special` (a stamp, material or distribution the standard variant lacks),
`error`, `test` (never sold) and `oversized`. The master set is the
standard variant plus its parallels. `vocabulary.json` labels each role.

A variant exposes only the physical axes that apply to it: `finish`,
`material`, `edition`, `serialCode`, `stamp` and `errorState`. A variant with
no `finish` has an unknown one, never silently non-holo.

## Telling variants apart

Each variant says how it differs from the card's other variants:

- `name`: what to call it beside the others ("1st Edition", "Reverse
  Holo", "Standard").
- `differsFromStandard`: its axes the standard variant doesn't share, as
  `{"finish": "reverse_holo"}`.
- `tell`: how to spot it on the card, in a sentence (`{"text": …}`).
- `printRun`: see [Which variant field do I use?](#which-variant-field-do-i-use).

A card whose set prints its painting on other cards too says what tells it
from them in `differsInSet`, on the card: the axes of its default variant
that not all of those cards share, such as `{"finish": "pokeball_pattern"}`.
A card with parallels always has it, `{}` where nothing tells it from them.

## Print runs

A set some of whose cards were printed more than once lists its
`printRuns`, earliest first, each by `edition`, with `released` and a
`tell` where they have been researched, and `standard: true` on the
run whose variants are the set's standard ones where that isn't Unlimited.
A card printed in more than one run lists its own `printRuns` as variant
pointers in the same order.

## Edition mark

A variant's `editionMark` is the edition mark it prints: `first_edition` for
the 1st Edition symbol. It usually follows from `edition`, and is stated
apart because a few variants print a mark their edition doesn't imply.

## e-Reader strip

Cards from the e-Reader years print a strip along the bottom. A variant's
`eReaderStrip` says what is printed there, as its own picture shows it:
`dot_code`, `holo_bars` or `blank`; absent where nobody has looked. A
card's `eReaderLayout` says where the strip is: `e_card` (along the bottom
and down the left edge) or `ex` (one strip along the bottom).

## Rarity

A card's `rarity` is the rarity mark printed on it, in its era's wording
("Holo Rare", "Double Rare", "Illustration Rare"). A card that prints no
mark has no `rarity`. The finish is not part of the rarity: a foil Common
is a Common. To sort or filter by how showy a card is, look the word up in
`vocabulary.json`'s `rarity` group for its `tier`, then read that tier's
`rank` in `rarityTier` (from 0; "holo and up" is a rank of 3 or more).

## Regulation marks

Since Sword & Shield in English (Sun & Moon in Japanese, Korean and
Chinese), a card prints one capital letter in its bottom corner beside its
set code: its regulation mark. A card's `regulationMark` is that letter
(`"G"`). Standard play goes by it, each year's rotation dropping the oldest
letters. A card that prints no mark has no `regulationMark`. A reprint keeps
the letter it prints, which can be older than its set's other cards'.

## Format legality

An English card's `legality` says whether it may be played in the
Standard and Expanded formats today: `{"standard": "legal", "expanded":
"legal"}`, each `legal`, `banned` or `notLegal`. Standard goes by
regulation mark (`H`, `I`, `J` since April 2026), Expanded by mark (`D` on)
or by set (Black & White to Sun & Moon). A Prize Pack or other stamped copy
is legal where its original is; an older print of a Trainer or Energy card
is legal wherever a card that plays the same is, and in Expanded so is an
older print of a Pokémon. Jumbo cards, World Championships deck cards, My First Battle and Trainer Deck A and B cards, and
Pokémon TCG Classic cards (but its basic Energy) are never legal. Cards on the ban list are `banned`.
French, German, Italian, Spanish, Portuguese and Latin American Spanish
cards (and the old Dutch, Russian and Polish ones) have `legality` too, by
the same rules: each is an English card in translation, so it is legal where
that English card is. Unlimited isn't given.

Japanese, Korean, Chinese, Thai and Indonesian cards are played by their own
organizers' rules, so their `legality` gives their organizer's Standard
and its wider format under the same keys: `expanded` is Japan's Extra, the
Asia-wide format, or China's Open, each by series with its own ban list.
Korea runs no wider format, so a Korean card's `expanded` is always
`notLegal`. `formats.json` names each catalog's organizer and formats, the
marks or eras each takes, and since when.

## Release dates

`released.date` is when something first came out, as precisely as is
known: `2001`, `2001-09` or `2001-09-22`. A card in an ordinary set has its
set's date. A promo series' cards came out one by one, so each has a date
of its own, or no date where it isn't known yet.

Every card also has `released.sort`, a string to sort cards oldest first
by. Compare it as plain strings and read nothing else from it. Every list
of cards across sets is already in this order.

## Pictures

A picture is an id, 32 hex digits. `index.json`'s `pictures` turns it into
a url: `sized` with `{id}` and a `{width}` from `widths` (240, 480 or
960 px, AVIF). Show the smallest variant at least as wide as you draw it.

To download every card picture at once, use
[cardcorpus/pokemon-card-pictures](https://huggingface.co/datasets/cardcorpus/pokemon-card-pictures)
on Hugging Face: every picture as a 960 px AVIF beside its card ids, about
22 GB of Parquet. It is copied from a dataset release, so cards added since
may be missing. The set logos, set symbols, Pokémon and holo foil layers are
there too, in folders of their own. Fetch single pictures from the image host.

To host your own copy of these files and their pictures, and keep it up to
date, use the [mirror script](https://www.cardcorpus.com/docs/self-host).

Pictures belong to variants. A card's `picture.front.image` is the picture
to show for the card, and `picture.front.of` names the variant it is a
picture of. A variant whose `picture.front` has an `of` shows another variant's
photo standing in for one it lacks; say so rather than presenting it as
that variant's. `picture.front.watermark` names whose watermark a picture
carries, `picture.back.image` is a photo of an unusual back, and
`oversized: true` marks a jumbo.

## Foil

A variant's `foil` holds what you need to draw its holo foil catching the
light:

```json
"foil": {
  "effect": "sv_ultra",
  "area": "etched",
  "image": "8a41…",
  "mask": "c07e…",
  "etch": "51d0…"
}
```

`image` is a digital render of the variant, usually 733 by 1024. `mask` lies over
it, stretched to the same box, usually at half its size: white where the card shines, black where it
doesn't, grey where it partly does. `etch`, on textured cards only, is the
texture the shine follows. All three are picture ids, turned into urls like
any other ([Pictures](#pictures)). Draw the foil over `image`, not over
`picture`: a scan or photo is cut differently, and the mask won't line up.

`effect` names how it shines. How you draw each is up to you.

| `effect` | On |
| --- | --- |
| `flat_silver` | Reverse holos, Ascended Heroes' energy-symbol variants: a plain sheen, no rainbow |
| `sv_holo` | Holo Rares and holo promos |
| `sun_pillar` | Double Rares, Ultra Rares, Illustration Rares, many promos: thin slanted rays |
| `sv_ultra` | Special Illustration Rares, Hyper Rares, textured ex |
| `sv_ultra_scodix` | Paldean Fates' gold Hyper Rares, with raised parts |
| `ultra_gold_rainbow` | Mega Hyper Rares |
| `rainbow` | 30th Celebration's holos, Prismatic Evolutions' Poké Ball and Master Ball variants |
| `cosmos` | Cosmos holos: dots and circles |
| `tinsel` | Tinsel holos: short level strands |
| `cracked_ice` | Cracked ice holos: shards |
| `ace_foil` | ACE SPEC Rares |
| `pikachu`, `rgb` | 30th Celebration's Pikachu Rares and RGB Rare Mews |
| `stamped` | Cards where only the stamp shines |

More may come; draw one you don't know as a plain sheen.

Most foil variants from Scarlet & Violet on have one. In Japanese, Korean, Thai,
Indonesian and Chinese it is the foil of the same card's English variant in the
same finish, fitted to that language's picture. No `foil` on a holo means we
have no mask for it, not that it doesn't shine: older cards, Asian cards whose
finish was never printed in English, and Black Bolt's and White Flare's Poké
Ball and Master Ball variants have none.

## Which link is which

A card's links say one of two things about another card.

**It is the same card.** The same card printed again, so the name, the
text and the picture are all the same card's:

- `counterparts`: the card in another language.
- `reprintOf` and `reprints`: the card printed again later in the same
  language, with what `differs` (a stamp, a finish, a number).
- `parallels`: the card again in the same set, in another finish under
  another number.

**It only shares the picture.** A different card, with its own name, text
or number, that happens to print the same painting:

- `painting`: a pointer to the painting itself, which lists every print of
  it, in every language, grouped into the cards they are.

So a reprint always shares its original's painting, but two cards sharing a
painting are not always reprints of each other: a promo with new text, or a
later card reusing an old picture, is another card of the painting. Those
are not listed on the card: follow `painting` and read the painting's other
`cards` ([Paintings](#paintings)).

**It plays the same.** A card with the same name and text that works the
same, whatever its picture, so one may stand in for the other in a deck:

- `play`: a pointer to the play, which lists every such card ([Plays](#plays)).

### Links

A card's `painting` is in its set file. Its links (`counterparts`,
`reprintOf`, `reprints`, `parallels`) are in that painting's file, `/v1/paintings/{id}.json`, on the card's print
there: every print of a painting lists its own. What a list of a set's
cards shows of them is a field of the card: `differsInSet` on every card
with parallels, and `relation` on a borrowed picture's `of`. So a page of a set's cards reads only the set
file. The links are most of a card's weight, so they are fetched only by
those that want them, and with them come the cards they name.

A painting file's `prints` are keyed by set id and then card id, so a card
finds its own print, with its links, as `prints[card.set][card.id]`:

```js
const painting = await get(`paintings/${card.painting.id}.json`);
const links = painting.prints[card.set][card.id].links ?? {};
const french = links.counterparts?.french;           // the same card in French
const tile = french && painting.prints[french.set][french.id];
```

Each link is a card pointer and what the link itself says, nothing else.
Every card it names is in the same file's `prints`, found the same way, with
its name, number, language and picture, ready to draw. A card redrawn for
another language prints another painting; its print is in `prints` too,
with its own `painting`, and in none of the file's `cards`. To show a
linked card's set name, read its catalog's set list,
`/v1/sets/{catalog}.json`.

A card that no other card shares its painting with has no `painting`, and
no links, except where it is the same card as one redrawn in another
language: then it has a painting file of its own, with just itself.

## Counterparts

A card's `counterparts` (on its print in its painting's file) name the card it
is the same card as in each other catalog, keyed by the catalog's id
(`index.json`'s `catalogs`), one a catalog, in the catalogs' order:
`counterparts.japanese`, `counterparts.french`. Each entry is a card pointer
with `printCount`, how many prints it has in its language, and, where the
link is borrowed from another print of this card, `via` (`original`, from
the card it reprints, or `reprint`, from its first print in its set). Its
print in the same file says its `language`: its set's, or a foreign print's
own. Where a card has several prints in a
language, the entry is the one we researched as the match, else the
earliest; the others are that card's `reprints` and `parallels`.

## Reprints

A later print of a card in another set of its language lists
`reprintOf` on its print in its painting's file: a card pointer to the first print, with `differs`, what
sets the reprint apart (`stamp`, `finish`, `number`, `border`, `text` and
so on, or an empty list where the two are identical). The original lists the same links,
pointing back, under `reprints`. A reprint shares its original's painting,
so both are prints in that file.

## Parallels

A card printed more than once in its own set, each print under its own
number, lists the others as `parallels` on its print in its painting's file, in number order.
On the card in its set file, `differsInSet` says what tells it from them.

## Paintings

A card's `painting` names the painting it prints, where another card
prints it too. A painting has an id of its own, the English name of its
first print and a short code, such as `charizard-2dke`, and its file is
`paintings/{id}.json`. The id never changes, so a stored painting pointer
keeps working.

The file's `firstPrint` is a card pointer to the card that first printed
it. Base Set Charizard prints a painting first seen in the Japanese
Expansion Pack, so following the card's `painting` pointer opens
`paintings/charizard-2dke.json`, whose `firstPrint` is Expansion Pack's
No. 006. If an earlier print is found, `firstPrint` changes and the id
stays. `paintings.json` lists every painting printed on more than one
card.

A painting's `cards` list its prints card by card, one list of card
pointers for each different card that uses it, each in order. A card is one
card with its reprints, its parallels and the same card in other languages,
which all play the same. Most paintings have one. A second is a card that
reuses the picture with other game text: the Charizard painting has Base
Set's Charizard and its reprints in one list (38 prints) and Evolutions'
Charizard in another (7 prints). To show "other cards with this picture" on
a card page, find the list holding the card and show the others, each by one
of its prints (`prints[set][id]`).

## Plays

A card's `play` names the cards that play the same as it, whatever their
picture: the same name, and text that works the same way. The official
rules let an older print stand in for a card with the same name only when
its text is functionally identical, and a play is the cards that pass that
test together. Base Set's Switch ("Switch 1 of your own Benched Pokémon with
your Active Pokémon") and Scarlet & Violet's ("Switch your Active Pokémon
with 1 of your Benched Pokémon") are one play, with every other Switch
printed in between. Cards whose effects differ are separate plays, even
when the difference is small: Rainbow Energy that does 10 damage and one
that places a damage counter are two. An official erratum counts as the
card's text: Pokémon has corrected Potion to heal 30, so the old Potion that
removes 2 damage counters plays as the new one, and every Potion is one
play.

A play has an id of its own, its cards' English name and a short code, such
as `switch-4175`, and its file is `plays/{id}.json`: its `name`, its
`cardCount` and its `cards`, oldest first, each a card pointer with what a
tile draws and the `painting` it prints. Only plays of more than one card
have a file; a card with no `play` plays like no other card. A painting's
`cards` and a play cut the same prints two ways: a painting is one picture
on any text, a play one text under any picture.

Plays are English only for now. A translation sometimes words a card so it
plays differently from the English, so other languages' cards join plays
once their own text has been read.


Each card in a play file says why it is there, in `basis`, judged from what
it prints, read off its picture: `identical`, it prints the play's wording;
`wording`, it words it differently in a way that plays the same; `errata`, an
official erratum makes it play the same; `unread`, its picture isn't read
yet, so it is there as a reprint. A play whose cards play by an official
erratum lists it in `errata`, with the corrected `text` (an erratum to every
card of a name) or `parts` (one to a printing) and what it `change`d.

## Printed text

`text/{set}.json` lists what each card of an English set prints, word for
word, read off its picture: its name and level as printed, abilities with
their printed labels (Poké-Power, Ability, …), attacks with their cost and
damage, trainer and energy text one paragraph a string, rule boxes and rule
lines, weakness and resistance values only where printed, retreat, and the
Pokédex flavor text. `checked` says how sure it is: `agreed` (a blind read
matches other transcriptions), `judged` (they differed and a closer look at
the picture settled each part) or `picture` (only the read gives it); `unsure`
names any part a closer look couldn't settle. It is the print, so an older
card keeps its old wording; how it plays now, errata included, is its play's.

Other languages have their text too, in the same shape, from official card
lists and other card databases, not yet checked against the cards:
`checked` is `source`. The words are the card's language; `kind`, `subtype`,
`stage`, types, costs, weakness and resistance use the English words, so the
same card compares part by part across languages. A source sometimes leaves
a part out (what a card evolves from, flavor text, a rule box) or runs a
trainer's rule line into its text. Where a source leaves out a Pokémon's stage or what it
evolves from, it is taken from the same card's English print when the
Pokémon's evolution line agrees.

A Pokémon that other cards evolve from has `evolvesTo` beside its `text`:
the names of its catalog's cards that print "Evolves from" its name
(Charmeleon: Charizard, Charizard ex, Mega Charizard X ex, …). It is the
printed text read the other way round, so it names cards, not species.

## Pieces

A LEGEND or V-UNION is printed in pieces, each its own card. Each piece
lists `pieces`: the `format` (`legend` or `v_union`), the pieces as card pointers in reading
order, and this card's `position` among them, from 1.

## Versions

A set sold in more than one version, where the version decides some of the
cards, lists them in `versions`. A card found in only some names them in
`onlyInSetVersions` as set-version pointers; a card without it is in every
version. A numberless card whose name another version's card shares is told
apart by those versions: show it as "Pikachu (blue)".

A few sets hold two different cards with the same name that the numbering
doesn't tell apart. Each says which of the pair it is in `printVersion`, 1
or 2:

- The Celadon City Gym deck has two Erika's Oddish, different cards both
  numbered No. 043. One has `printVersion: 1`, the other `printVersion: 2`.
- Pikachu World Collection has two numberless Pikachu. The blue binder's
  has `printVersion: 1` and the green binder's `printVersion: 2`; here
  `onlyInSetVersions` tells them apart as well.

`printVersion` counts within the pair. It is not a pointer into the set's
`versions`; that is `onlyInSetVersions`.

## Set tells

A set whose cards' paintings are printed elsewhere too says how to tell
its print from the others in `tell`: its set symbol and numbering. A card that differs carries its own `tell`.

## Printed codes

`printedCode` on a set is the set code and language mark its cards print
where they name their set, as printed (in the set code's letter case):
`"printedCode": "PBL FR"`. The same set prints
"PBL EN" in English, "PBL LA" in Latin American Spanish; Japanese and
Korean cards print the code alone ("SV9a"), Simplified Chinese joins its
"C" to it ("CSV3C"). It is `null` when the cards print no code (Base
Set). A set with no `printedCode` hasn't been checked yet. Each language's
mark is its `codeMark` in `vocabulary.json`, and a set's `printedCode` is
its `code` with that mark, with a few exceptions (the Sun & Moon era Asian
sets print "AS1a" with no mark).

## Lines

Some products came out as several sets, each with its own checklist: the
four decks of a year's World Championships, the two halves of a Trainer
Kit. Each such set names its `line` (a line pointer with the line's `name`
and the set's `part`), and `lines.json` lists every line with its sets.

## Foreign prints

A set holds the cards its product held, in whatever language each is
printed. Every card gives the language its text is in as `language`: its
set's, or another for a foreign print.

## Distributions

A distribution is how variants reached people outside booster packs: a
product, a program, an event, a shop, a campaign, a magazine. A variant's
`distributions` are distribution pointers with the `name` and `category`,
plus `as` (`prize` or `staff`) and `region` where they apply.
`distributions.json` lists every one; `distributions/{id}.json` has its
description, the sets it handed out whole and every other variant it handed
out; a distribution that recurs belongs to a series
(`distribution-series/{id}.json`).

## Descriptions

A set, card, variant or distribution with a story has a `description`:
`text`, plain text with paragraphs split by a blank line.

## Card lists

Files that look across sets list cards so that you open one file, not
every set file: `artists/{catalog}/{artist}.json`,
`characters/{catalog}/{character}.json`,
`pokemon-cards/{catalog}/{species}.json`, `paintings/{id}.json` and
`distributions/{distribution}.json`. Each card in a list is its card
pointer with copies of the fields a tile draws from: `name`, `number`,
`rarity`, `cardType`, `language`, `released`, `credit`, `artists`,
`species`, `picture`, `defaultVariant` and its painting. A distribution's
variants add the variant under `variant`. Every list runs oldest first.

An artist's, a character's and a Pokémon's cards come a catalog at a time:
one file for each catalog that has cards of it. The entry in `artists.json`,
`characters.json` or `pokemon.json` lists them as `catalogs`, so open the one
you show, or each of them and merge by `released.sort` for every language.

The schemas name the two shapes. `CardSummary` is the card of a list, and
`Card`, the card of a set file, is a `CardSummary` with the rest of its
fields; a type generator writes `Card = CardSummary & { … }`.

`cards/{catalog}.json` lists every card of a catalog in one slim list, for
search: one a catalog (`english`, `japanese`, `zh-hans` and the rest), each a few megabytes.

## Species and forms

`pokemon.json` lists every species in National Pokédex order with its
names by language, types, forms in brief and how many cards show it.
`pokemon-families/{family}.json` gives an evolution family in full, with
the `transitions` between forms. A card's `species` lists the species it
shows, each once with its `name`. An entry has `forms` only when the card
shows something other than the ordinary form alone, as on a Gigantamax
Flapple: `{ "species": 841, "name": "Flapple", "forms": [{ "id":
"841:gmax", "name": "Gigantamax Flapple" }] }`. So `forms` is usually
absent (an ordinary Pokémon), sometimes one entry (a Mega, a Gigantamax,
a regional form), and now and then two or more, when the card shows
several forms of the species at once. The ordinary form is listed with
the others where the card shows it too: Tatsugiri's card of all three has
`978`, `978:droopy` and `978:stretchy`. A card's `characters` lists the characters on it, each
with the `name` the card gives them and a `role` of `subject` or `owner`
(Misty is the `owner` on Misty's Psyduck).

## Vocabulary

`vocabulary.json` has a `label` for every coded value the other files use,
and where there is one a `tell` (how to spot it on a card). Its groups are `role`, `differs`, `finish`, `material`,
`edition`, `stamp`, `errorState`, `distribution`, `rarity`, `rarityTier`,
`catalog`, `language`, `setType`, `setLink`, `cardType` and
`piece`. The vocabulary only gains values: a value is never renamed in
place.

## Marketplace ids

`marketplaces/{set}.json` names the TCGplayer and Cardmarket products that
sell a set's cards: per card, every product id, and per variant the one
product that prices it (`tcgplayer: {product, subtype}`, `cardmarket:
{product, reverseHolo?}`). `index.json`'s `marketplaces` turns a product
id into a link. Only a set with at least one paired card has a file;
`marketplaces.json` lists them.

To go the other way, from a product id you already hold (a price feed's,
a collection export's) to our card, `ids/tcgplayer.json` and
`ids/cardmarket.json` give every product we pair in one file. Their
`cards` give each product id with our card as a pointer, or with one
variant of it where the card sells as more than one product and only that
variant sells as this one:

```json
"42382": { "$kind": "variant", "set": "english/base-set", "card": "4", "id": "unlimited-holo" },
"106999": { "$kind": "card", "set": "english/base-set", "id": "4" }
```

TCGplayer sells Base Set's Charizard as two products: 42382, its Unlimited
holo, and 106999, its 1st Edition and Shadowless prints, whose subtype
(`1st-edition-holofoil`, `unlimited-holofoil`) `marketplaces/{set}.json`
pairs with each variant. Cardmarket sells a card's European prints as one
product, which pairs with the English card; the French, German and other
cards name it in their counterparts. A product that is not in a file has no
card of ours paired with it; `ids/tcgplayer-unpaired.json` and
`ids/cardmarket-unpaired.json` say why for each ([Unpaired ids](#unpaired-ids)).

## pokemontcg.io ids

`ids/pokemontcg-io.json` is for moving data saved under pokemontcg.io's
card ids (`base1-4`, `sv3pt5-25`) onto ours. Its `cards` give each of
those ids with our card as a pointer, or with one variant of it where
pokemontcg.io lists that variant as a card of its own:

```json
"base1-4": { "$kind": "card", "set": "english/base-set", "id": "4" }
```

Each id names one card of ours, and no card of ours has two. A card can
be in another catalog than English where pokemontcg.io lists a card
printed only in another language (`dpp-DP54` is a French card). An id
that is not in the file has no card of ours: `ids/pokemontcg-io-unpaired.json`
says why ([Unpaired ids](#unpaired-ids)). Many of our English cards have no
pokemontcg.io id, such as stamped copies and Prize Pack cards, which are
cards of their own here.

## TCGdex ids

`ids/tcgdex.json` is for data saved under TCGdex's card ids. TCGdex gives
the English, French, German, Italian, Spanish and Portuguese prints of a
set the same card id (`swsh3-136`), and the Japanese, Korean, Chinese, Thai
and Indonesian prints another (`SV2a-001`), so an id names a card only
with its language. `cards` is keyed by TCGdex's language code first, then
by its card id, each with our card as a pointer:

```json
"en": { "swsh3-136": { "$kind": "card", "set": "english/darkness-ablaze", "id": "136" } },
"fr": { "swsh3-136": { "$kind": "card", "set": "french/darkness-ablaze", "id": "136" } }
```

The languages are TCGdex's codes: `en`, `ja`, `zh-cn`, `ko`, `zh-tw`, `th`,
`id`, `fr`, `de`, `it`, `es`, `pt` and `es-mx` (our Latin American
Spanish). Each id names one card of ours. Where TCGdex numbers a card
otherwise than it prints (a few Korean and Japanese secret rares), the id
is paired by what TCGdex says the card is, its name, so the pointer can
name a card with another number. TCGdex also lists seven Traditional
Chinese sets under `zh-cn`; their ids point at our Traditional Chinese
cards. An id that is not in the file has no card of ours paired with it:
`ids/tcgdex-unpaired.json` says why ([Unpaired ids](#unpaired-ids)).

## Unpaired ids

Beside each file of `ids/` is one that accounts for the rest of that
dataset's ids: `ids/pokemontcg-io-unpaired.json`,
`ids/tcgplayer-unpaired.json`, `ids/cardmarket-unpaired.json` and
`ids/tcgdex-unpaired.json`. Together with its pairings file it holds every
card id the dataset lists, so an id you hold is in one or the other. Each
id is in one of two groups, keyed as its pairings file is (TCGdex's by
language first), with why in a sentence:

```json
"checked": { "fr": { "smp-SM04": "Never printed in French: in French this promo was only in the Pokémon TCG Live app." } },
"notYet": { "de": { "swsh4-64": "Not paired yet: no card in our german/vivid-voltage is paired with it." } }
```

- `checked`: we looked, and no card of ours is this id, nor will be. The
  card was never printed in that language (in many cases it was only ever
  in the online game there), never released at all, or the id is one
  listing for several of our cards.
- `notYet`: not paired yet. Most often we don't hold that card, or that set
  in that language, yet; sometimes we hold it and haven't paired it. The
  reason says whether its set is paired with one of ours, and which. A
  later release may pair it, and then it moves to the pairings file.

`checkedCount` and `notYetCount` count each group.

## Prices

Prices change daily, so they are served from their own host,
`https://prices.cardcorpus.com`, by the same set, card and variant ids.
`index.json`'s `prices` gives the urls:

- `latest`, `/{set}.json`: a set's prices on each marketplace's newest
  day, as `cards[card][variant].tcgplayer` (US dollars) and `.cardmarket`
  (euros). `price` is the number to show: TCGplayer's market price, or
  Cardmarket's trend.
- `sets`, `/sets.json?sets={sets}`: the `price` of every variant in up to 64
  sets at once, their ids joined by commas.
- `history`, `/history/{set}/{card}.json`: a card's daily `price` for each
  variant, one number or `null` per day of `days`.
- `rates`, `/rates.json`: exchange rates per euro.

A variant with listings but no recent sales has no `price`, only TCGplayer's
`low`, `mid` and `high`, which are asking prices and can be anything a
seller types. Don't show them as the card's value. A set or card with no
prices answers 404.

## Schemas

Each file has a JSON Schema (draft 2020-12) under `/v1/schema/`, named in
`index.json`'s `files` and in each response's `Link: <…>;
rel="describedby"` header. Every field has a `description`. An `x-cc`
annotation says what JSON Schema can't: `ref` (the kind a pointer points
at), `vocabulary` (the group a value comes from), `picture` (a picture
id), `label` (the field that names an object) and `record` (a list item
that sums up a record with its own file). The shapes a file shares are
defined once under `$defs` with a `title` (`CardSummary`, `Card`,
`Variant`), which a type generator uses as the type's name.
