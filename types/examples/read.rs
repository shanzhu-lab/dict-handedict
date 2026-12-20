use std::io::Write;
use std::process::ExitCode;

fn main() -> ExitCode {
    let Some(path) = std::env::args_os().nth(1) else {
        let _ = writeln!(std::io::stderr(), "usage: read <dict-handedict.u8>");
        return ExitCode::FAILURE;
    };
    match dict_handedict::read(path) {
        Ok(entries) => {
            let _ = writeln!(std::io::stdout(), "{} entries", entries.len());
            ExitCode::SUCCESS
        }
        Err(err) => {
            let _ = writeln!(std::io::stderr(), "{err}");
            ExitCode::FAILURE
        }
    }
}
