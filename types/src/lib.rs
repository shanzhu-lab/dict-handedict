//! Reads the dict-handedict build: HanDeDict, the Chinese–German
//! dictionary, in CEDICT format, each entry with its HanDeDict ID and its
//! Zipf frequency, the most frequent first.
//!
//! [`read`] reads `dict-handedict.u8` of a build and rejects a file of
//! another [`SCHEMA`].

use std::fmt;
use std::path::{Path, PathBuf};

/// The schema version this crate reads, the major version of the releases
/// that hold it.
pub const SCHEMA: u32 = 1;

const SCHEMA_LINE: &str = "#! schema=";

/// One entry of the dictionary.
#[derive(Debug, Clone, PartialEq)]
pub struct Entry {
    /// The ID that names the entry on HanDeDict's site, such as `j50lW6h`.
    pub id: String,
    /// The Zipf frequency of the simplified headword, the base-10
    /// logarithm of its count per billion words, to two decimals. 0 for a
    /// single character wordfreq has no frequency for.
    pub zipf: f64,
    /// The headword in traditional characters.
    pub traditional: String,
    /// The headword in simplified characters.
    pub simplified: String,
    /// The pinyin, with tone numbers and `u:` for `ü`, as HanDeDict writes
    /// it: `lu:4 se4`.
    pub pinyin: String,
    /// The glosses, in the order of the file, as they stand between its
    /// slashes.
    pub glosses: Vec<String>,
}

/// Reads `dict-handedict.u8` at `path`, its entries in the order of the
/// file.
///
/// # Errors
///
/// When the file cannot be read, holds another schema version than
/// [`SCHEMA`], or has a line that is not where the format puts it.
pub fn read(path: impl AsRef<Path>) -> Result<Vec<Entry>, Error> {
    let path = path.as_ref();
    let at = |kind| Error {
        path: path.to_path_buf(),
        kind,
    };
    let text = std::fs::read_to_string(path).map_err(|err| at(ErrorKind::Io(err)))?;
    parse(&text).map_err(at)
}

fn parse(text: &str) -> Result<Vec<Entry>, ErrorKind> {
    let mut lines = text.lines().zip(1..);
    let schema = lines
        .next()
        .and_then(|(line, _)| line.strip_prefix(SCHEMA_LINE))
        .map(|version| version.parse::<u32>().ok());
    match schema {
        Some(Some(SCHEMA)) => {}
        Some(Some(found)) => return Err(ErrorKind::Schema(Some(found))),
        Some(None) | None => return Err(ErrorKind::Schema(None)),
    }
    for (line, number) in lines.by_ref() {
        if line.is_empty() {
            break;
        }
        if !line.starts_with('#') {
            return Err(ErrorKind::Line(
                number,
                "the header is followed by an empty line before the first entry",
            ));
        }
    }
    let mut entries = Vec::new();
    while let Some((comment, number)) = lines.next() {
        let (id, zipf) = frequency(comment).ok_or(ErrorKind::Line(
            number,
            "an entry is preceded by `# <HanDeDict ID> <Zipf frequency>`",
        ))?;
        let (line, number) = lines.next().ok_or(ErrorKind::Line(
            number + 1,
            "the file ends where an entry should follow its comment",
        ))?;
        let entry = entry(id, zipf, line).ok_or(ErrorKind::Line(
            number,
            "an entry is `traditional simplified [pinyin] /gloss/…/`",
        ))?;
        entries.push(entry);
    }
    if entries.is_empty() {
        return Err(ErrorKind::Empty);
    }
    Ok(entries)
}

fn frequency(line: &str) -> Option<(&str, f64)> {
    let (id, zipf) = line.strip_prefix("# ")?.split_once(' ')?;
    let zipf: f64 = zipf.parse().ok()?;
    let valid = !id.is_empty()
        && id.chars().all(|c| c.is_ascii_alphanumeric())
        && zipf.is_finite()
        && zipf >= 0.0;
    valid.then_some((id, zipf))
}

fn entry(id: &str, zipf: f64, line: &str) -> Option<Entry> {
    let (headwords, rest) = line.split_once(" [")?;
    let (traditional, simplified) = headwords.split_once(' ')?;
    let (pinyin, glosses) = rest.split_once("] /")?;
    let glosses = glosses.strip_suffix('/')?;
    let word = |text: &str| !text.is_empty() && !text.contains(char::is_whitespace);
    if !word(traditional) || !word(simplified) || pinyin.contains(['[', ']']) {
        return None;
    }
    Some(Entry {
        id: id.to_owned(),
        zipf,
        traditional: traditional.to_owned(),
        simplified: simplified.to_owned(),
        pinyin: pinyin.to_owned(),
        glosses: glosses.split('/').map(str::to_owned).collect(),
    })
}

/// Why a file could not be read.
#[derive(Debug)]
pub struct Error {
    path: PathBuf,
    kind: ErrorKind,
}

#[derive(Debug)]
enum ErrorKind {
    Io(std::io::Error),
    Schema(Option<u32>),
    Line(usize, &'static str),
    Empty,
}

impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        let path = self.path.display();
        match &self.kind {
            ErrorKind::Io(err) => write!(f, "reading {path}: {err}"),
            ErrorKind::Schema(Some(found)) => write!(
                f,
                "{path} holds schema {found}, and this reader reads schema {SCHEMA}, \
                 the one of the dict-handedict releases {SCHEMA}.x.y"
            ),
            ErrorKind::Schema(None) => write!(
                f,
                "{path} does not begin with `{SCHEMA_LINE}<version>`, and this reader reads \
                 schema {SCHEMA}, the one of the dict-handedict releases {SCHEMA}.x.y"
            ),
            ErrorKind::Line(number, expected) => write!(
                f,
                "{path} is no dict-handedict build: line {number} is out of place, as {expected}"
            ),
            ErrorKind::Empty => write!(f, "{path} is no dict-handedict build: it has no entries"),
        }
    }
}

impl std::error::Error for Error {
    fn source(&self) -> Option<&(dyn std::error::Error + 'static)> {
        match &self.kind {
            ErrorKind::Io(err) => Some(err),
            ErrorKind::Schema(_) | ErrorKind::Line(..) | ErrorKind::Empty => None,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const HEADER: &str = "\
#! schema=1
# HanDeDict, nach Worthäufigkeit sortiert
#
# Lizenz: CC BY-SA 4.0

";

    fn file(name: &str, text: &str) -> PathBuf {
        let path =
            std::env::temp_dir().join(format!("dict-handedict-{}-{name}.u8", std::process::id()));
        std::fs::write(&path, text).unwrap();
        path
    }

    #[test]
    fn reads_the_entries_in_the_order_of_the_file() {
        let entries = read(file(
            "dataset",
            &format!(
                "{HEADER}\
# j50lW6h 7.79
的 的 [de5] /subordinierende Strukturpartikel/von (Possessiv)/
# m7Pd3 4.2
綠色 绿色 [lu:4 se4] /grün (Adj)/
# a1 0.00
龘 龘 [da2] /Drache im Flug (S)/
"
            ),
        ))
        .unwrap();
        assert_eq!(
            entries[1],
            Entry {
                id: "m7Pd3".into(),
                zipf: 4.2,
                traditional: "綠色".into(),
                simplified: "绿色".into(),
                pinyin: "lu:4 se4".into(),
                glosses: vec!["grün (Adj)".into()],
            }
        );
        assert_eq!(entries[0].glosses.len(), 2);
        assert_eq!(entries[2].zipf, 0.0);
    }

    #[test]
    fn rejects_another_schema_before_reading_further() {
        let err = read(file("schema-2", "#! schema=2\nanything\n")).unwrap_err();
        assert!(matches!(err.kind, ErrorKind::Schema(Some(2))), "{err}");
        assert!(err.to_string().contains("releases 1.x.y"), "{err}");
    }

    #[test]
    fn rejects_a_file_without_schema() {
        let err = read(file(
            "no-schema",
            "# HanDeDict\n\n# a 1.00\n的 的 [de5] /x/\n",
        ))
        .unwrap_err();
        assert!(matches!(err.kind, ErrorKind::Schema(None)), "{err}");
    }

    #[test]
    fn rejects_an_entry_without_its_frequency() {
        let err = read(file("no-frequency", &format!("{HEADER}的 的 [de5] /x/\n"))).unwrap_err();
        assert!(matches!(err.kind, ErrorKind::Line(6, _)), "{err}");
    }

    #[test]
    fn rejects_a_malformed_entry() {
        let err = read(file(
            "malformed",
            &format!("{HEADER}# a 1.00\n的 的 de5 /x/\n"),
        ))
        .unwrap_err();
        assert!(matches!(err.kind, ErrorKind::Line(7, _)), "{err}");
    }

    #[test]
    fn rejects_a_comment_without_its_entry() {
        let err = read(file("dangling", &format!("{HEADER}# a 1.00\n"))).unwrap_err();
        assert!(matches!(err.kind, ErrorKind::Line(7, _)), "{err}");
    }

    #[test]
    fn rejects_a_negative_frequency() {
        let err = read(file(
            "negative",
            &format!("{HEADER}# a -1.00\n的 的 [de5] /x/\n"),
        ))
        .unwrap_err();
        assert!(matches!(err.kind, ErrorKind::Line(6, _)), "{err}");
    }

    #[test]
    fn rejects_a_file_without_entries() {
        let err = read(file("empty", HEADER)).unwrap_err();
        assert!(matches!(err.kind, ErrorKind::Empty), "{err}");
    }
}
