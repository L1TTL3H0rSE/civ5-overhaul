use crate::{Result, assets::Vfs, require};
use serde_json::Value as J;
use std::{
    collections::BTreeMap,
    ffi::{CStr, CString, c_char, c_void},
};

#[derive(Default)]
pub struct Locale {
    pub rows: BTreeMap<String, String>,
}
impl Locale {
    pub fn load(vfs: &mut Vfs) -> Result<Self> {
        let path = "user/cache/Localization-Merged.db";
        require(
            vfs.read(path)?.starts_with(b"SQLite format 3"),
            "localization SQLite header",
        )?;
        let path = CString::new(vfs.physical(path)?.to_string_lossy().as_bytes())?;
        let mut rows = BTreeMap::new();
        // System SQLite; SQLITE_OPEN_READONLY prevents writes to the owner's cache.
        unsafe {
            let dll = libloading::Library::new(PathSystem::sqlite())?;
            let open = dll.get::<unsafe extern "C" fn(
                *const c_char,
                *mut *mut c_void,
                i32,
                *const c_char,
            ) -> i32>(b"sqlite3_open_v2")?;
            let prepare = dll.get::<unsafe extern "C" fn(
                *mut c_void,
                *const c_char,
                i32,
                *mut *mut c_void,
                *mut *const c_char,
            ) -> i32>(b"sqlite3_prepare_v2")?;
            let step = dll.get::<unsafe extern "C" fn(*mut c_void) -> i32>(b"sqlite3_step")?;
            let text = dll.get::<unsafe extern "C" fn(*mut c_void, i32) -> *const c_char>(
                b"sqlite3_column_text",
            )?;
            let finalize =
                dll.get::<unsafe extern "C" fn(*mut c_void) -> i32>(b"sqlite3_finalize")?;
            let close = dll.get::<unsafe extern "C" fn(*mut c_void) -> i32>(b"sqlite3_close")?;
            let mut db = std::ptr::null_mut();
            let mut query = std::ptr::null_mut();
            let rc = open(path.as_ptr(), &mut db, 1, std::ptr::null());
            if rc != 0 {
                if !db.is_null() {
                    close(db);
                }
                return Err("localization readonly open".into());
            }
            let mut rc = prepare(
                db,
                c"SELECT Tag, Text FROM Language_en_US".as_ptr(),
                -1,
                &mut query,
                std::ptr::null_mut(),
            );
            if rc != 0 {
                rc = prepare(
                    db,
                    c"SELECT Tag, Text FROM LocalizedText".as_ptr(),
                    -1,
                    &mut query,
                    std::ptr::null_mut(),
                );
            }
            if rc != 0 {
                close(db);
                return Err("localization schema unavailable".into());
            }
            loop {
                rc = step(query);
                if rc != 100 {
                    break;
                }
                let (k, v) = (text(query, 0), text(query, 1));
                if !k.is_null() && !v.is_null() {
                    rows.insert(
                        CStr::from_ptr(k).to_string_lossy().into_owned(),
                        CStr::from_ptr(v).to_string_lossy().into_owned(),
                    );
                }
            }
            finalize(query);
            close(db);
            require(rc == 101, "localization query failed")?;
        }
        Ok(Self { rows })
    }
    pub fn lookup(&self, key: &str, args: &[J]) -> Result<String> {
        fn arg(v: &J) -> Result<String> {
            Ok(match v {
                J::String(s) => s.clone(),
                J::Number(_) | J::Bool(_) => v.to_string(),
                _ => return Err("Lua argument error".into()),
            })
        }
        for v in args {
            arg(v)?;
        }
        let format = self.rows.get(key).map(String::as_str).unwrap_or(key);
        require(
            self.rows.contains_key(key) || !key.starts_with("TXT_KEY_"),
            &format!("UNKNOWN missing localization key {key}"),
        )?;
        let mut out = String::new();
        let mut rest = format;
        while let Some(p) = rest.find('{') {
            out.push_str(&rest[..p]);
            let end = rest[p..]
                .find('}')
                .ok_or("UNKNOWN unclosed localization substitution")?
                + p;
            let spec = &rest[p + 1..end];
            let spec = spec.strip_prefix('@').unwrap_or(spec);
            let count = spec.bytes().take_while(u8::is_ascii_digit).count();
            let index = spec[..count].parse::<usize>()?;
            let a = args
                .get(
                    index
                        .checked_sub(1)
                        .ok_or("localization argument missing")?,
                )
                .ok_or("localization argument missing")?;
            let mut value = arg(a)?;
            if let Some((_, mode)) = spec.split_once(':') {
                if mode == "number" {
                    let n = a.as_f64().ok_or("UNKNOWN nonnumeric localized number")?;
                    require(n.fract() == 0., "UNKNOWN noninteger localized number")?;
                    value = format!("{n:.0}");
                    let start = usize::from(value.starts_with('-'));
                    let mut pos = value.len() as isize - 3;
                    while pos > start as isize {
                        value.insert(pos as usize, ',');
                        pos -= 3;
                    }
                } else if mode.contains("plural") {
                    let branch = if a.as_f64() == Some(1.) {
                        "1?"
                    } else {
                        "other?"
                    };
                    let start = mode.find(branch).ok_or("UNKNOWN plural form")? + branch.len();
                    let end = mode[start..].find(';').ok_or("plural delimiter")? + start;
                    value = mode[start..end].into();
                } else {
                    return Err(format!("UNKNOWN localization mode {mode}").into());
                }
            }
            out.push_str(&value);
            rest = &rest[end + 1..];
        }
        out.push_str(rest);
        Ok(out)
    }
}
struct PathSystem;
impl PathSystem {
    fn sqlite() -> std::path::PathBuf {
        std::path::PathBuf::from(std::env::var_os("SystemRoot").unwrap_or("C:\\Windows".into()))
            .join("System32/winsqlite3.dll")
    }
}
