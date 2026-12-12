use std::io;
use std::process::Command;

#[test]
fn cli_version_and_invalid_as_of_rejected() -> io::Result<()> {
    let bin = env!("CARGO_BIN_EXE_garden-audit");
    let ver = Command::new(bin).arg("--version").output()?;
    assert!(ver.status.success());
    assert_eq!(
        String::from_utf8_lossy(&ver.stdout).trim(),
        "garden-audit 4.1.0 (rust)"
    );
    let zero_prose = Command::new(bin)
        .args([".", "--prose", "--prose-budget-bytes", "0"])
        .output()?;
    assert_eq!(zero_prose.status.code(), Some(2));
    let unicode_date = Command::new(bin)
        .args([".", "--debt", "--as-of", "\u{ff12}\u{ff10}\u{ff12}\u{ff16}-01-01"])
        .output()?;
    assert_eq!(unicode_date.status.code(), Some(2));
    let invalid_cal = Command::new(bin)
        .args([".", "--debt", "--as-of", "2026-02-31"])
        .output()?;
    assert_eq!(invalid_cal.status.code(), Some(2));
    Ok(())
}
