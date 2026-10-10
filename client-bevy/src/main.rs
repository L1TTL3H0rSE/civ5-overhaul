use std::collections::BTreeMap;
mod assets;
mod loaders;
mod locale;
mod lua;
mod render;
mod ui;
mod vectors;
pub type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
pub fn require(ok: bool, message: &str) -> Result<()> {
    if ok { Ok(()) } else { Err(message.into()) }
}
fn run(start: std::time::Instant) -> Result<i32> {
    let mut args = BTreeMap::new();
    let mut words = std::env::args().skip(1).peekable();
    while let Some(key) = words.next() {
        require(key.starts_with("--"), "expected option")?;
        let value = if words.peek().is_some_and(|s| !s.starts_with("--")) {
            words.next().unwrap()
        } else {
            "1".into()
        };
        args.insert(key, value);
    }
    assets::self_test()?;
    if args.contains_key("--self-test") {
        lua::Host::self_test()?;
        println!("PASS parser/hash/loader and failed Lua lifecycle self-checks");
        return Ok(0);
    }
    let install = args.get("--install").map(String::as_str).unwrap_or("");
    let mods = args.get("--mods").map(String::as_str).unwrap_or("");
    if let Some(path) = args.get("--vectors") {
        println!("{}", vectors::run(install, mods, &assets::json_file(path)?));
        return Ok(0);
    }
    if args.contains_key("--loader-tests") {
        let result = loaders::run(&mut assets::Vfs::new(install, mods)?)?;
        println!("{result}");
        return Ok(i32::from(
            result["tests"]
                .as_array()
                .unwrap()
                .iter()
                .any(|r| r["status"] != "PASS"),
        ));
    }
    if args.contains_key("--m1") {
        return render::run(&args, start);
    }
    Err("expected --m1, --vectors, --loader-tests or --self-test".into())
}
fn main() {
    let start = std::time::Instant::now();
    let result = run(start);
    match result {
        Ok(code) => std::process::exit(code),
        Err(e) => {
            eprintln!("FAIL: {e}");
            std::process::exit(1);
        }
    }
}
