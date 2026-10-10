use std::{path::PathBuf, process::Command};

fn main() {
    println!("cargo:rerun-if-changed=src/client.manifest");
    let root = PathBuf::from(std::env::var_os("CARGO_MANIFEST_DIR").unwrap());
    let out = PathBuf::from(std::env::var_os("OUT_DIR").unwrap());
    let rc = out.join("manifest.rc");
    let res = out.join("manifest.res");
    let obj = out.join("manifest.o");
    std::fs::write(
        &rc,
        format!(
            "1 24 \"{}\"\n",
            root.join("src/client.manifest")
                .display()
                .to_string()
                .replace('\\', "/")
        ),
    )
    .unwrap();
    let tools = "C:/Dev/_Personal/_Mods/civ5/toolchain/llvm19/bin";
    for mut command in [
        {
            let mut c = Command::new(format!("{tools}/llvm-rc.exe"));
            c.arg("/fo").arg(&res).arg(&rc);
            c
        },
        {
            let mut c =
                Command::new("C:/Dev/_Personal/_Mods/civ5/toolchain/llvm/bin/llvm-cvtres.exe");
            c.arg("/machine:x64")
                .arg(format!("/out:{}", obj.display()))
                .arg(&res);
            c
        },
    ] {
        println!("cargo:warning=manifest command: {command:?}");
        assert!(
            command
                .status()
                .expect("existing LLVM resource tools")
                .success()
        );
    }
    println!("cargo:rustc-link-arg={}", obj.display());
}
