use crate::{
    Result,
    assets::{Font, Fpk, Texture, Vfs, hash, json_file, num, text},
    require,
};
use serde_json::{Value as J, json};
fn same(a: &J, e: &J) -> Result<()> {
    if let Some(o) = e.as_object() {
        for (k, v) in o {
            same(a.get(k).ok_or_else(|| format!("missing {k}"))?, v)?;
        }
    } else {
        require(a == e, &format!("expected {e}, actual {a}"))?;
    }
    Ok(())
}
fn check(rows: &mut Vec<J>, kind: &str, name: &str, f: impl FnOnce() -> Result<J>) {
    let mut row = json!({"kind":kind,"name":name,"status":"PASS"});
    match f() {
        Ok(extra) => {
            if let Some(o) = extra.as_object() {
                for (k, v) in o {
                    row[k] = v.clone();
                }
            }
        }
        Err(e) => {
            row["status"] = json!("FAIL");
            row["error"] = json!(e.to_string());
        }
    }
    rows.push(row);
}
pub fn run(v: &mut Vfs) -> Result<J> {
    let mut rows = vec![];
    let fpk = json_file("client/spec/fpk-test-vectors.json")?;
    for e in fpk["packages"].as_array().ok_or("packages")? {
        let path = text(&e["path"]);
        let file = std::fs::read(v.physical(path)?)
            .map_err(|e| e.into())
            .and_then(Fpk::parse);
        check(&mut rows, "fpk-package", path, || {
            let f = file.as_ref().map_err(|e| e.to_string())?;
            require(
                hash(&f.data) == text(&e["sha256"])
                    && f.data.len() == num(&e["size"]) as usize
                    && f.entries.len() == num(&e["entry_count"]) as usize
                    && f.table_end == num(&e["table_end"]) as usize,
                "FPK source/metadata",
            )?;
            Ok(json!({}))
        });
        for e in e["vectors"].as_array().ok_or("entries")? {
            check(
                &mut rows,
                "fpk-entry",
                &format!("{path}::{}", text(&e["name"])),
                || {
                    let f = file.as_ref().map_err(|e| e.to_string())?;
                    let entry = f
                        .entries
                        .get(num(&e["index"]) as usize)
                        .ok_or("FPK entry index")?;
                    require(
                        entry.name == text(&e["name"])
                            && entry.offset == num(&e["offset"]) as usize
                            && entry.size == num(&e["size"]) as usize
                            && entry.low == num(&e["opaque_low"]) as u32
                            && entry.high == num(&e["opaque_high"]) as u32
                            && entry.table == num(&e["table_offset"]) as usize
                            && entry.name.len() == num(&e["name_length"]) as usize,
                        "FPK entry metadata",
                    )?;
                    require(
                        hash(&f.extract(&entry.name)?) == text(&e["sha256"]),
                        "FPK payload digest",
                    )?;
                    Ok(json!({}))
                },
            );
        }
    }
    let data = json_file("client/spec/texture-font-test-vectors.json")?;
    for e in data["dds_vectors"].as_array().ok_or("dds vectors")? {
        let path = text(&e["path"]);
        check(&mut rows, "dds-header", path, || {
            let bytes = v.read(path)?;
            require(
                hash(&bytes) == text(&e["sha256"]) && bytes.len() == num(&e["size"]) as usize,
                "DDS source identity",
            )?;
            let t = Texture::decode(&bytes, false)?;
            same(&t.header, &e["header"])?;
            Ok(match Texture::decode(&bytes, true) {
                Ok(t) => json!({"pixel_decode":"PASS","rgba_sha256":hash(&t.rgba)}),
                Err(e) => json!({"pixel_decode":"UNSUPPORTED","pixel_limit":e.to_string()}),
            })
        });
    }
    for e in data["tile_pairs"].as_array().ok_or("tile pairs")? {
        check(
            &mut rows,
            "tile-pair-C1-zero-transparent",
            text(&e["atlas"]),
            || {
                let a = v.read(text(&e["atlas"]))?;
                let b = v.read(text(&e["index"]))?;
                require(
                    hash(&a) == text(&e["atlas_sha256"]) && hash(&b) == text(&e["index_sha256"]),
                    "tile source hashes",
                )?;
                let t = Texture::reconstruct(
                    &Texture::decode(&a, true)?,
                    &Texture::decode(&b, true)?,
                    true,
                )?;
                require(
                    t.w == num(&e["logical_width"]) as usize
                        && t.h == num(&e["logical_height"]) as usize
                        && hash(&t.raw) == text(&e["decoded_sha256"]),
                    "tile dimensions/digest",
                )?;
                Ok(
                    json!({"C2_rendering_note":"runtime samples tile zero, unlike C1 measurement digest"}),
                )
            },
        );
    }
    for e in data["glyph_metrics"].as_array().ok_or("glyph metrics")? {
        check(&mut rows, "ggxml", text(&e["path"]), || {
            let bytes = v.read(text(&e["path"]))?;
            require(hash(&bytes) == text(&e["sha256"]), "ggxml source hash")?;
            let f = Font::parse(&bytes)?;
            require(
                f.w == num(&e["dimensions"]["width"]) as i32
                    && f.h == num(&e["dimensions"]["height"]) as i32
                    && f.glyphs.len() == num(&e["actual_glyph_count"]) as usize,
                "ggxml dimensions/count",
            )?;
            let gs = f.xml.child("glyphs").ok_or("ggxml glyphs")?;
            for (k, value) in e["glyph_attributes"].as_object().ok_or("glyph attrs")? {
                require(gs.get(k) == text(value), "ggxml global metric")?;
            }
            for sample in e["glyph_samples"].as_array().ok_or("glyph samples")? {
                let g = f.glyph(num(&sample["ch"]) as u32)?;
                same(
                    &json!({"ch":g.ch,"u":g.u,"v":g.v,"width":g.w,"height":g.h,"a":g.a,"b":g.b,"c":g.c,"originx":g.ox,"originy":g.oy}),
                    sample,
                )?;
            }
            require(
                f.textures.len() == e["textures"].as_array().ok_or("textures")?.len()
                    && f.layers.len() == e["styles"].as_array().ok_or("styles")?.len(),
                "ggxml textures/styles count",
            )?;
            for tx in e["textures"].as_array().unwrap() {
                require(
                    f.textures.get(text(&tx["name"])).map(String::as_str) == Some(text(&tx["src"])),
                    "ggxml texture",
                )?;
            }
            Ok(json!({}))
        });
    }
    let mut summary = json!({});
    for r in &rows {
        let key = text(&r["kind"]);
        let status = text(&r["status"]);
        let count = summary[key][status].as_u64().unwrap_or(0);
        summary[key][status] = json!(count + 1);
    }
    Ok(json!({"tests":rows,"summary":summary}))
}
