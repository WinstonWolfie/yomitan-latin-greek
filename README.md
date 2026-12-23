# Latin and Ancient Greek dictionaries for Yomitan

Build six independent offline dictionaries for [Yomitan](https://yomitan.wiki/). Look up inflected Latin with or without macrons and Ancient Greek with or without diacritics. For example, *amāmus* finds *amo*, and both *λόγον* and *λογον* find *λόγος*.

This repository contains the builders and editorial additions. The build downloads the source texts and produces ZIPs locally. The three Forcellini companions contain curated study notes and links to the full online lexicon.

## Choose a dictionary

| Local file under `dist/` | Direction | Headwords | What appears in the popup |
| --- | --- | ---: | --- |
| `la-la/Forcellini-Latinum.zip` | Latin → Latin | 108 | Definitions, grammar and selected figurative uses |
| `la-la/Forcellini-Exempla.zip` | Latin → Latin | 27 | Quotations with author and work references |
| `la-mul/Forcellini-Translationes.zip` | Latin → multiple | 43 | Italian, French, English, Spanish, German and Ancient Greek |
| `la-grc/Latino-Graecum.zip` | Latin → Ancient Greek | 7,255 | Greek equivalents of Latin words |
| `grc-la/Graeco-Latinum.zip` | Ancient Greek → Latin | 15,122 | Latin equivalents of Greek words |
| `grc-grc/Hesychius.zip` | Ancient Greek → Ancient Greek | 49,037 | Glosses of unusual words and senses |

Counts cover distinct headwords. Inflection redirects are excluded. When spelling variants share the same gloss, a lookup shows it once. Removing accents can merge distinct words, so check the accented heading before choosing a sense.

## Build

Use Python 3.14 and curl 7.71 or later. Run these commands from the repository root, preferably in a virtual environment.

```sh
python -m pip install -r requirements.txt
python build.py all
python build.py test
```

The first build requires internet access and may take several minutes. The builder verifies every download against [sources.json](sources.json). Interrupted transfers are retried. If a download still fails, rerun the same command. Later builds reuse the local `.cache/` directory. No neighboring repositories are required.

| Command | Result |
| --- | --- |
| `python build.py latin` | Build the three Forcellini dictionaries |
| `python build.py greek` | Build both bilingual dictionaries and Hesychius |
| `python build.py fetch` | Download and verify all inputs without building |
| `python build.py test` | Check all six ZIPs, README counts, example lookups and bilingual pair consistency |

Run one build at a time because the builders share a cache. If a checksum differs, check the upstream file against the pinned version before changing the manifest. The build validates dictionary metadata and every term bank against Yomitan schemas and checks the generated lookup forms. The offline tests read every lookup row and check that the bilingual lists agree in both directions. They check link syntax without opening websites. They do not verify translation quality or browser import.

## Import into Yomitan

1. Remove previous versions of these dictionaries before importing the replacements. Open Yomitan settings and select the source language, Latin or Ancient Greek.
2. Open the dictionary manager and import the desired ZIPs without extracting them.
3. Put Latinum or Hesychius first for monolingual reading. Disable the older *Forcellini · Excerpta Latina* if present to avoid duplicate definitions.

Keep dictionary deinflection enabled. Each lemma has one entry per dictionary. Forms such as *vitae* and *mortem* point to *vita* and *mors*. A form can still lead to several distinct lemmas. Use grouped results to see contributions from different dictionaries together.

Only external links require a connection. Forcellini entries link to the headword on [Forcellinus Electronicus Novus](https://www.lexica.linguax.com/forc2.php?searchedLG=amo), which may request browser verification.

## Sources and limitations

### Forcellini

These are editorial learning aids. All automatically extracted scan passages have been removed. Latinum includes 102 [short definitions](data/forcellini/glosses.txt) and 17 [figurative senses](data/forcellini/figurative.txt), six of which are standalone. Exempla covers 27 headwords with [classical citations](data/forcellini/citations.txt). Translationes covers 43 headwords with [six translations each](data/forcellini/additions.txt), stored after the lemma and grammar in Italian, French, English, German, Spanish and Ancient Greek order.

The link at the bottom of each entry uses [Forcellini headword quantities](https://github.com/nkprasad12/forcellini-words) where available. *Translate* introduces a figurative sense.

### Latin ↔ Ancient Greek

These experimental lists pair words through shared Spanish entries in [Francisco López Pozo’s 1997 trilingual dictionary](https://github.com/nikita-moor/latin-dictionary/tree/master/LopezPozo1997). Two words can share a Spanish translation while differing in sense. The builder uses explicit accents and breathings to distinguish competing lemmas and skips unresolved ambiguous forms. The original PDF conversion has damaged characters, so some entries are missing or imperfectly aligned. The [sense corrections](data/lexica/senses.tsv) override automatic matches for selected Greek words. Each tab-separated row starts with a Greek lemma followed by its Latin equivalents.

For example, *ὅρος* gives *finis, limes, terminus*, *ὄρος* gives *mons*, and *ὀρός* gives *serum lactis*. Typing *ορος* finds all three.

[109 editorial entries](data/lexica/core.tsv) replace selected automatic pairs in both directions.

Logeion links open a lemma search. *Schrevel 1831 ≈* opens an approximate scan using the [Schrevel page indexes](https://github.com/latin-dict/Schrevel1831). The page may lack the word. Neither bilingual archive transcribes Schrevel or Hederich.

### Hesychius

The dictionary combines source glosses with [26 editorial explanations](data/lexica/supplement.txt) without extra headings. When both appear, the editorial explanation comes first. An Ἡσύχιος link opens the original lookup. Entries supplied only by the editors link to Greek Wiktionary. Hesychius often explains an uncommon sense of an otherwise familiar word.

The [Greek Wikisource contributors’ Γλῶσσαι](https://el.wikisource.org/wiki/Γλώσσαι) text comes via [dmhruprecht/hesychius](https://github.com/dmhruprecht/hesychius). The adapted text retains [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The builder normalizes headings, removes manuscript sigla and damaged clauses, and skips entries without a usable Greek gloss. Short synonyms and parenthetical citations are retained. The cleanup is automatic and can omit valid readings.

### Morphology and distribution

Inflections come from [Alatius/latin-macronizer](https://github.com/Alatius/latin-macronizer) and [Eulexis](https://github.com/PhVerkerk/Eulexis_off_line). The builders use [Yomitan schemas](https://github.com/yomidevs/yomitan/tree/master/ext/data/schemas).

The repository excludes third-party downloads, generated data and ZIPs. Review each source’s terms before distributing compiled dictionaries, especially the uncertain rights to the López Pozo conversion. The GitHub workflow builds and checks the files without publishing them.

## Contributing corrections

Include the lookup form, displayed headword, dictionary name and supporting passage. Edit the [Latin additions](data/forcellini/) or [Greek and bilingual additions](data/lexica/) for individual corrections. For systematic extraction issues see [the Latin builder](src/forcellini/) and [the Greek and bilingual builders](src/lexica/). Rebuild the affected dictionaries and run the [lookup tests](tests/examples.py) with all six ZIPs present.
