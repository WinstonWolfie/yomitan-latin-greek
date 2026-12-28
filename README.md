# Latin and Ancient Greek dictionaries for Yomitan

Build three independent offline dictionaries for [Yomitan](https://yomitan.wiki/). Look up inflected Latin with or without macrons and Ancient Greek with or without diacritics. For example, *amāmus* finds *amo*, and both *λόγον* and *λογον* find *λόγος*.

This repository contains the builders and editorial additions. The build downloads the source texts and produces ZIPs locally.

## Choose a dictionary

| Local file under `dist/` | Direction | Headwords | What appears in the popup |
| --- | --- | ---: | --- |
| `la-grc/Latino-Graecum.zip` | Latin → Ancient Greek | 3,373 | Greek equivalents of Latin words |
| `grc-la/Graeco-Latinum.zip` | Ancient Greek → Latin | 5,207 | Latin equivalents of Greek words |
| `grc-grc/Hesychius.zip` | Ancient Greek → Ancient Greek | 49,037 | Glosses of unusual words and senses |

Counts cover distinct headwords. Inflection redirects are excluded. When spelling variants share the same gloss, a lookup shows it once. Removing accents can merge distinct words, so check the accented heading before choosing a sense.

## How these editions differ from the originals

**Latino-Graecum and Graeco-Latinum.** López Pozo’s original dictionary starts with Spanish headwords and gives Greek and Latin equivalents. These editions use the Spanish entries to identify possible matches, filter them, and incorporate editorial corrections. Both directions draw on the same 7,080 Latin–Greek pairs. The popups omit the Spanish headings and sense labels, so a list can bring together translations that apply in different contexts. For example, *repudio* can mean refusing a request or dismissing a spouse. The [source notes](#sources-and-limitations) explain which Greek verbs fit each sense.

**Hesychius.** This edition groups glosses under normalized Greek headwords, removes duplicate glosses and some damaged text, and adds 26 editorial explanations. These appear alongside the ancient glosses without separate labels. Follow the Ἡσύχιος link to check the source wording before quoting it.

**All three editions** add inflected forms and spelling variants for lookup. For example, searching *λόγον* takes you to *λόγος*. These extra forms do not count as new dictionary entries.

## Build

Use Python 3.14 and curl 7.71 or later. Run these commands from the repository root, preferably in a virtual environment.

```sh
python -m pip install -r requirements.txt
python build.py all
python build.py test
```

The first build requires internet access and may take several minutes. The two reference lexicons alone add about 438 MB of downloads. The builder verifies every download against [sources.json](sources.json). Interrupted transfers are retried. If a download still fails, rerun the same command. Later builds reuse the local `.cache/` directory. No neighboring repositories are required.

| Command | Result |
| --- | --- |
| `python build.py greek` | Build both bilingual dictionaries and Hesychius |
| `python build.py fetch` | Download and verify all inputs without building |
| `python build.py test` | Check all three ZIPs, README counts, example lookups and bilingual pair consistency |

Run one build at a time because the builders share a cache. If a checksum differs, check the upstream file against the pinned version before changing the manifest. The build validates dictionary metadata and every term bank against Yomitan schemas and checks the generated lookup forms. Keep the build cache for the alignment checks. The offline tests read every lookup row and check that the bilingual lists agree in both directions. They check link syntax without opening websites. They do not verify translation quality or browser import.

## Import into Yomitan

1. Remove previous versions of these dictionaries before importing the replacements. Open Yomitan settings and select the source language, Latin or Ancient Greek.
2. Open the dictionary manager and import the desired ZIPs without extracting them.

Keep dictionary deinflection enabled. Each lemma has one entry per dictionary. Forms such as *vitae* and *mortem* point to *vita* and *mors*. A form can still lead to several distinct lemmas.

### Send multiple definitions to one Anki note

1. In Yomitan settings, set **Result grouping mode** to **Group by term**. This groups identical headwords even when their readings differ.
2. In the [Anki field mapping](https://yomitan.wiki/anki/), set the definition field to `{glossary}`.
3. Look up *λόγος*. If Wiktionary, Graeco-Latinum and Hesychius appear together, click **Add to Anki** on the grouped result once to include all three definitions in one note.

If results stay separate, compare the displayed headwords. Differences in spelling, diacritics or choice of lemma can prevent grouping.

Every entry starts with an offline definition or translation. Only the links below it require a connection. **↗** opens a headword lookup and **≈** opens an approximate scan. A lookup may have no matching entry on the external site.

## Sources and limitations

### Latin ↔ Ancient Greek

**Use the bilingual results as possible translations for particular senses.** Check the context before making an Anki card. An entry can include words that are unsuitable in other senses, and missing entries do not rule out a translation.

For example, *repudio* gives παραιτέομαι for declining or refusing and ἀπολύω or ἀποπέμπω for dismissal or divorce. The unmarked spelling *repudio* can also be the dative or ablative of *repudium*. That separate noun entry gives ἀποπομπή and ἀπόπεμψις. Similarly, *voluit* leads to *volo* (want) and *volavit* to *volo (volare)* (fly).

The builder reads [Francisco López Pozo’s 1997 trilingual dictionary](https://github.com/nikita-moor/latin-dictionary/tree/master/LopezPozo1997). It processes explicitly labelled secondary senses separately and skips ambiguous or damaged readings. Each automatic pair must pass two checks.

1. The Latin headword must have a single supported grammatical category and lemma identity. Greek tense evidence identifies verbs. The builder estimates noun versus adjective from the genders attested in Eulexis. This heuristic can miss common-gender nouns and adjectives with incomplete paradigms.
2. The pair must share a short English gloss in [Lewis & Short and LSJ from Perseus](https://github.com/PerseusDL/lexica/tree/1c34cdf756c63cf37db61bd366d733431dbd7aa0/CTS_XML_TEI/perseus/pdllex). The comparison uses the first 12 distinct eligible glosses on each side, reduced to five for many-to-many lists. English glosses are used only during the build. A shared English word can have different meanings in the two entries.

These conservative checks omit many valid equivalents. Editorial entries bypass them. [Core pairs](data/lexica/core.tsv) reserve both sides of a translation, [Latin revisions](data/lexica/latin.tsv) replace individual Latin entries, and [Greek revisions](data/lexica/senses.tsv) replace individual Greek entries last. Both ZIPs use the resulting pair list. The local `.cache/alignment-audit.json` records each evaluated candidate’s Latin lemma, Greek lemma, source type and decision before editorial changes.

For example, *ὅρος* gives *finis, limes, terminus*, *ὄρος* gives *mons*, and *ὀρός* gives *serum lactis*. Typing *ορος* finds all three.

Latin entries link to [Forcellinus Electronicus Novus](https://www.lexica.linguax.com/forc2.php?searchedLG=amo) for Latin definitions. All three dictionaries link to Logeion. In both bilingual dictionaries, *Schrevel ≈* opens an approximate scan using the [Schrevel page indexes](https://github.com/latin-dict/Schrevel1831). The page may lack the word. Neither bilingual archive transcribes Schrevel or Hederich.

### Hesychius

The dictionary combines source glosses with [26 editorial explanations](data/lexica/supplement.txt) without extra headings. When both appear, the editorial explanation comes first. An Ἡσύχιος link opens the original lookup. Entries supplied only by the editors link to Logeion alone. Hesychius often explains an uncommon sense of an otherwise familiar word.

The [Greek Wikisource contributors’ Γλῶσσαι](https://el.wikisource.org/wiki/Γλώσσαι) text comes via [dmhruprecht/hesychius](https://github.com/dmhruprecht/hesychius). The adapted text retains [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The builder normalizes headings, removes manuscript sigla and damaged clauses, and skips entries without a usable Greek gloss. Short synonyms and parenthetical citations are retained. The cleanup is automatic and can omit valid readings.

### Morphology and distribution

Inflections come from [Alatius/latin-macronizer](https://github.com/Alatius/latin-macronizer) and [Eulexis](https://github.com/PhVerkerk/Eulexis_off_line). The builders use [Yomitan schemas](https://github.com/yomidevs/yomitan/tree/master/ext/data/schemas).

The repository excludes third-party downloads, generated data and ZIPs. Review each source’s terms before distributing compiled dictionaries, especially the uncertain rights to the López Pozo conversion. The GitHub workflow builds and checks the files without publishing them.

## Acknowledgments

The Yomitan adaptations were developed with the help of GPT-6.3 Astra. The original dictionaries and reference works are credited [above](#sources-and-limitations).

## Contributing corrections

Include the lookup form, displayed headword, dictionary name and supporting passage. Edit the [editorial additions](data/lexica/) for individual corrections. For systematic extraction issues see [the builders](src/lexica/). Rebuild and run the [lookup tests](tests/examples.py).
