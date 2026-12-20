"""Strip the editing history from HanDeDict and sort it by wordfreq Zipf frequency."""

import argparse
import re
import shutil
import sys
import textwrap
import warnings
from collections.abc import Callable
from dataclasses import dataclass
from importlib.metadata import metadata
from pathlib import Path

SCHEMA = 1
FILE = "dict-handedict.u8"
REPOSITORY = "https://github.com/shanzhu-lab/dict-handedict"

HANDEDICT_URL = "https://github.com/gugray/HanDeDict"
HANDEDICT_SITE = "https://handedict.zydeo.net/"
HANDEDICT_LICENSE_HEADER = "CC-BY-SA 3.0"
HANDEDICT_LICENSE = "CC-BY-SA-3.0"
HANDEDICT_LICENSE_URL = "https://creativecommons.org/licenses/by-sa/3.0/"

WORDFREQ_URL = "https://github.com/rspeer/wordfreq"
WORDFREQ_LICENSE_README = "Creative Commons Attribution-ShareAlike 4.0"
WORDFREQ_LICENSE = "CC-BY-SA-4.0"
WORDFREQ_DOI = "https://doi.org/10.5281/zenodo.7199437"
WORDLIST = "large"
SUBTLEX_URL = (
    "https://www.ugent.be/pp/experimentele-psychologie/en/research/documents/subtlexch"
)

LICENSE = "CC-BY-SA-4.0"
LICENSE_URL = "https://creativecommons.org/licenses/by-sa/4.0/"
LICENSES = (LICENSE, HANDEDICT_LICENSE)

ENTRY_RE = re.compile(r"^(\S+) (\S+) \[([^\]]*)\] (/.*/)$")
ID_RE = re.compile(r"^# ID-(\S+)$")
VERSION_RE = re.compile(r"^# Ver \S+ (\S+) ")
TIMESTAMP_RE = re.compile(r"^# Datenstand: (\S+)$")
LICENSE_RE = re.compile(r"^# Lizenz: (.+)$")


@dataclass(frozen=True)
class Entry:
    id: str
    traditional: str
    simplified: str
    pinyin: str
    glosses: str


@dataclass(frozen=True)
class Export:
    timestamp: str | None
    license: str | None
    contributors: set[str]
    entries: list[Entry]


@dataclass(frozen=True)
class Build:
    rev: str
    timestamp: str
    contributors: set[str]
    wordfreq_version: str
    kept: int
    total: int


def parse(path: Path) -> Export:
    """Return the current version of each entry of a HanDeDict export, with its header."""
    timestamp = None
    stated_license = None
    contributors = set()
    entries = []
    entry_id = None
    with path.open(encoding="utf-8-sig") as f:
        for raw in f:
            line = raw.rstrip("\n")
            if m := ID_RE.match(line):
                entry_id = m[1]
            elif m := VERSION_RE.match(line):
                contributors.add(m[1])
            elif m := TIMESTAMP_RE.match(line):
                timestamp = m[1]
            elif m := LICENSE_RE.match(line):
                stated_license = m[1].strip()
            elif line and not line.startswith("#"):
                m = ENTRY_RE.match(line)
                if m is None:
                    raise ValueError(f"Malformed entry: {line!r}")
                if entry_id is None:
                    raise ValueError(f"Entry without ID: {line!r}")
                entries.append(Entry(entry_id, *m.groups()))
                entry_id = None
    return Export(timestamp, stated_license, contributors, entries)


def comment_block(text: str) -> str:
    return "".join(f"# {line}".rstrip() + "\n" for line in text.splitlines())


def header(build: Build) -> str:
    names = textwrap.fill(
        ", ".join(sorted(build.contributors, key=str.casefold)),
        width=76,
        initial_indent="  ",
        subsequent_indent="  ",
    )
    return f"#! schema={SCHEMA}\n" + comment_block(f"""\
HanDeDict, nach Worthäufigkeit sortiert
Kollaborativ entwickeltes, freies chinesisch-deutsches Wörterbuch,
ergänzt um Worthäufigkeiten aus wordfreq.
Datenstand: {build.timestamp}

Lizenz: CC BY-SA 4.0
{LICENSE_URL}deed.de

Erstellt mit dict-handedict
{REPOSITORY}

Änderungen gegenüber dem Original:
- Die Änderungsgeschichte wurde entfernt; nur die aktuelle Version jedes
  Eintrags ist enthalten.
- Jeder Eintrag ist mit seiner Zipf-Häufigkeit aus wordfreq versehen (Liste
  "{WORDLIST}" der Sprache "zh"), ermittelt für die vereinfachte Schreibung.
  Zipf = log10(Vorkommen pro Milliarde Wörter).
  0 = in wordfreq nicht als ein Wort enthalten. Für Ausdrücke, die wordfreq
  zerlegt, wird seine aus den Bestandteilen geschätzte Häufigkeit nicht
  übernommen: Sie ist für jede Folge häufiger Zeichen hoch.
- Einträge aus mehreren Zeichen mit der Zipf-Häufigkeit 0 wurden entfernt;
  Einträge aus einem Zeichen sind alle enthalten.
- Die Einträge sind absteigend nach Zipf-Häufigkeit sortiert.
- Die Zeile "# ID-<HanDeDict-ID>" ist ohne das Präfix "ID-" mit der
  Zipf-Häufigkeit zu einer Kommentarzeile zusammengefasst (siehe Format); die
  Leerzeilen zwischen den Einträgen sind entfernt.

Format: kompatibel mit dem CEDICT-Format. Die erste Zeile "#! schema={SCHEMA}"
nennt die Version des Formats. Jedem Eintrag geht die Kommentarzeile
"# <HanDeDict-ID> <Zipf-Wert>" voraus, z. B. "# j50lW6h 7.79".


Quelle der Einträge: HanDeDict
{HANDEDICT_URL} (Commit {build.rev})
Veröffentlicht von Gábor L Ugray unter der Lizenz CC BY-SA 3.0
{HANDEDICT_LICENSE_URL}deed.de

Ursprünglich erstellt mit der Unterstützung der Chinesisch-Deutschen Gesellschaft e.V. Hamburg,
unter der Leitung von Dr. Michael Klaus Engel und Jan Hefti
https://web.archive.org/web/20150325185952/http://www.handedict.de/chinesisch_deutsch.php?mode=dl
https://web.archive.org/web/20150325174145/http://www.handedict.de/chinesisch_deutsch.php?mode=about

Beitragende (Benutzernamen aus der Änderungsgeschichte):
{names}

Die vollständige Änderungsgeschichte jedes Eintrags ist in der Datei
handedict.u8 des oben genannten Commits sowie unter {HANDEDICT_SITE}
einsehbar.


Quelle der Worthäufigkeiten: wordfreq {build.wordfreq_version} von Robyn Speer
{WORDFREQ_URL}
Daten lizenziert unter CC BY-SA 4.0 (Code unter Apache 2.0).
Robyn Speer. (2022). rspeer/wordfreq: v3.0 (v3.0.2). Zenodo.
{WORDFREQ_DOI}

wordfreq enthält Daten aus:
- Google Books Ngrams, http://books.google.com/ngrams
- Google Books Syntactic Ngrams,
  http://commondatastorage.googleapis.com/books/syntactic-ngrams/index.html
- The Leeds Internet Corpus, University of Leeds Centre for Translation Studies,
  http://corpus.leeds.ac.uk/list.html
- Wikipedia, http://www.wikipedia.org
- ParaCrawl, https://paracrawl.eu
- OPUS OpenSubtitles 2018, http://opus.nlpl.eu/OpenSubtitles.php, aus dem
  OpenSubtitles-Projekt, http://www.opensubtitles.org/
- SUBTLEX-CH: Cai, Q., & Brysbaert, M. (2010). SUBTLEX-CH: Chinese word and
  character frequencies based on film subtitles. PLoS One, 5(6), e10729.
  SUBTLEX ist frei verfügbar unter
  {SUBTLEX_URL}
- NewsCrawl 2014, GlobalVoices, OSCAR, Twitter und der Wortliste des
  Jieba-Segmentierers, https://github.com/fxsjy/jieba
""")


def license_link(identifier: str) -> str:
    return f"[`{identifier}`](LICENSES/{identifier}.txt)"


def notice(build: Build) -> str:
    return f"""\
# Notice

## `{FILE}`

HanDeDict, the Chinese-German dictionary, in CEDICT format,
with the Zipf frequency of each entry after wordfreq, the most frequent first:
{build.kept} of its {build.total} entries.
The header of the file carries the same credits, in German.

- Source of the entries: HanDeDict, {HANDEDICT_URL}, commit `{build.rev}`, as of {build.timestamp}.
  Its history of each entry is in `handedict.u8` of that commit and at {HANDEDICT_SITE}.
- Author: Gábor L Ugray and the contributors the header of the file names,
  originally made with the support of the Chinesisch-Deutsche Gesellschaft e.V. Hamburg,
  led by Dr. Michael Klaus Engel and Jan Hefti.
- License of the source: {license_link(HANDEDICT_LICENSE)}, {HANDEDICT_LICENSE_URL}.
- Source of the frequencies: wordfreq {build.wordfreq_version}, {WORDFREQ_URL}, its "{WORDLIST}" list of Chinese.
- Author: Robyn Speer, {WORDFREQ_DOI}.
  wordfreq holds data from Google Books Ngrams (http://books.google.com/ngrams), Google Books Syntactic Ngrams,
  the Leeds Internet Corpus, Wikipedia, ParaCrawl, OPUS OpenSubtitles 2018 from the OpenSubtitles project
  (http://www.opensubtitles.org/), NewsCrawl 2014, GlobalVoices, OSCAR, Twitter and the word list of Jieba,
  and from SUBTLEX-CH by Qing Cai and Marc Brysbaert, which is freely available data, at {SUBTLEX_URL}.
- License of the frequencies: {license_link(WORDFREQ_LICENSE)}, {LICENSE_URL}.
- License: {license_link(LICENSE)}, {LICENSE_URL},
  the later version that {HANDEDICT_LICENSE} allows for an adaptation, and the license of wordfreq's data.
- Changed by dict-handedict, {REPOSITORY}:
  - The history of the entries is left out, and only the current version of each is kept.
  - Each entry has the Zipf frequency of its simplified headword after wordfreq,
    the base-10 logarithm of its count per billion words.
    A word that wordfreq splits into parts counts as 0, and so does a word it does not know.
  - Of the entries of more than one character, those of frequency 0 are left out.
    Every entry of a single character is kept.
  - The entries are sorted by frequency, the most frequent first.
  - The comment `# ID-<HanDeDict ID>` over each entry is written as `# <HanDeDict ID> <Zipf frequency>`,
    the first line of the file is `#! schema={SCHEMA}`, and the empty lines between the entries are left out.
"""


def zipf_of() -> Callable[[str], float]:
    warnings.filterwarnings("ignore", category=SyntaxWarning)
    import jieba  # noqa: PLC0415
    from wordfreq import tokenize, zipf_frequency  # noqa: PLC0415

    jieba.setLogLevel(60)

    def zipf(word: str) -> float:
        if len(tokenize(word, "zh")) != 1:
            return 0.0
        return zipf_frequency(word, "zh", wordlist=WORDLIST)

    return zipf


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input", type=Path, required=True, help="HanDeDict handedict.u8"
    )
    parser.add_argument("--rev", required=True, help="HanDeDict git commit")
    parser.add_argument(
        "--licenses", type=Path, required=True, help="the folder of license texts"
    )
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    meta = metadata("wordfreq")
    if WORDFREQ_LICENSE_README not in str(meta.json.get("description", "")):
        sys.exit("build.py: wordfreq's README no longer says CC BY-SA 4.0, check it")
    export = parse(args.input)
    if export.license != HANDEDICT_LICENSE_HEADER:
        sys.exit(f"build.py: HanDeDict is now licensed {export.license!r}, check it")
    if export.timestamp is None:
        sys.exit("build.py: HanDeDict's header has no „Datenstand“")

    zipf = zipf_of()
    scored = ((zipf(e.simplified), e) for e in export.entries)
    kept = [(z, e) for z, e in scored if z > 0 or len(e.simplified) == 1]
    ranked = sorted(
        kept,
        key=lambda x: (
            -x[0],
            x[1].simplified,
            x[1].traditional,
            x[1].pinyin,
            x[1].glosses,
        ),
    )
    build = Build(
        rev=args.rev,
        timestamp=export.timestamp,
        contributors=export.contributors,
        wordfreq_version=meta["Version"],
        kept=len(ranked),
        total=len(export.entries),
    )

    (args.out / "LICENSES").mkdir(parents=True)
    with (args.out / FILE).open("w", encoding="utf-8") as f:
        f.write(header(build) + "\n")
        f.writelines(
            f"# {e.id} {z:.2f}\n{e.traditional} {e.simplified} [{e.pinyin}] {e.glosses}\n"
            for z, e in ranked
        )
    (args.out / "NOTICE.md").write_text(notice(build), encoding="utf-8")
    for identifier in LICENSES:
        name = f"{identifier}.txt"
        shutil.copyfile(args.licenses / name, args.out / "LICENSES" / name)


if __name__ == "__main__":
    main()
