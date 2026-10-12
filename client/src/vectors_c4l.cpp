#include "vector_probe.h"
#include "m3.h"
namespace c3 {
J c4lWorldVector(Vfs &v, const J &input);
J c4lEventsVector(Vfs &v, const J &input);
J c4lReceiversVector(Vfs &v, const J &input);
J c4lLifecycleVector(Vfs &v, const J &input);
J c4lUnitIconsVector(Vfs &v, const J &input);
J c4lArtLabelsVector(Vfs &v, const J &input);
static J rgba8(Color c) { return numbers(floor(c.r*255+.5), floor(c.g*255+.5), floor(c.b*255+.5), floor(c.a*255+.5)); }
static Color color8(const J &v) { return Color(v[0].num()/255, v[1].num()/255, v[2].num()/255, v[3].num()/255); }
static J richTextVector(Vfs &base, const J &in) {
    J profile = jsonFile(in["runtime_profile_file"].str());
    Vfs v(base.install, base.mods, "client/spec", profile); UI ui(v, 1920, 1080, 1, false); J out = J::object();
    if (in.has("database_sha256")) require(profile["database"]["sha256"].str() == in["database_sha256"].str(), "C4l loaded font DATA identity");
    if (in.has("icon_name")) {
        J icon = ui.inlineIcon(in["icon_name"].str());
        if (icon.type == J::Null) { out["mapping"] = J(); out["emitted_glyphs"] = 0; return out; }
        const Font &f = v.font(icon["font_file"].str());
        out["texture_key"] = icon["font_texture"]; out["font_file"] = icon["font_file"]; out["glyph_id"] = icon["glyph"];
        out["advance"] = f.glyph((unsigned)icon["glyph"].num()).advance(); out["metric_extent"] = numbers(f.w, f.h); return out;
    }
    if (in.has("database_sha256")) {
        J rows = ui.textData().query("SELECT IconName, IconFontTexture FROM IconFontMapping"); std::set<std::string> textures;
        int missing = 0;
        for (size_t i = 0; i < rows.a.size(); ++i) { textures.insert(rows[i]["IconFontTexture"].str()); if (ui.inlineIcon(rows[i]["IconName"].str()).type == J::Null) ++missing; }
        out["mappings"] = (int)rows.a.size(); out["texture_keys"] = (int)textures.size(); out["missing_glyphs"] = missing;
        out["named_colors"] = (int)ui.textData().query("SELECT Type FROM Colors").a.size(); return out;
    }
    if (in.has("icon")) {
        const J &icon = in["icon"]; Glyph g = {};
        g.a = (int)icon["a"].num(); g.b = (int)icon["b"].num(); g.c = (int)icon["c"].num();
        g.w = (int)icon["width"].num(); g.h = (int)icon["height"].num(); g.oy = (int)icon["originy"].num();
        double pad = icon["spacing"].num(), w = icon["metric_extent"][0].num(), h = icon["metric_extent"][1].num();
        out["quad"] = inlineGlyphQuad(g, (int)pad, (int)in["main_baseline"].num(), (int)icon["baseline"].num(), Vec(in["pen"][0].num(), in["pen"][1].num())).json();
        out["uv_rect_xywh"] = numbers((icon["uv_origin"][0].num()-pad)/w, (icon["uv_origin"][1].num()-pad)/h, (g.w+2*pad)/w, (g.h+2*pad)/h);
        out["advance"] = g.advance(); out["line_step"] = in["main_line_step"]; return out;
    }
    const Font &font = v.font(in["font"].str("TwCenMT22")); Color palette[3] = {Color(), Color(), Color()};
    if (in.has("initial_palette")) {
        const char *keys[] = {"primary", "secondary", "tertiary"};
        for (int i = 0; i < 3; ++i) palette[i] = color8(in["initial_palette"][keys[i]]);
    }
    TextRun run = measure(font, in["text"].str(), in["wrap_width"].num(-1), in["truncate_width"].num(-1), 0,
                          &ui, palette[0], palette, in["markup"].boolean(true));
    out["visible_text"] = run.visible; out["line_widths"] = J::array(); out["line_y"] = J::array(); out["visible_lines"] = J::array();
    for (size_t i = 0; i < run.lineWidths.size(); ++i) {
        out["line_widths"].add(run.lineWidths[i]); out["line_y"].add((int)i * font.lineStep()); out["visible_lines"].add("");
    }
    int icons = 0; std::string displayed;
    out["glyph_primary_rgba8"] = J::array(); out["glyph_secondary_rgba8"] = J::array();
    for (size_t i = 0; i < run.glyphs.size(); ++i) {
        const TextGlyph &glyph = run.glyphs[i]; icons += glyph.icon;
        if (!glyph.icon) {
            int line = (int)(glyph.y/font.lineStep()); out["visible_lines"][line] = out["visible_lines"][line].str() + encode(glyph.glyph->ch);
        }
        displayed += glyph.markup;
        out["glyph_primary_rgba8"].add(rgba8(glyph.primary)); out["glyph_secondary_rgba8"].add(rgba8(glyph.secondary));
    }
    out["icon_count"] = icons; out["line_count"] = (int)run.lineWidths.size(); out["token_count"] = run.tokenCount;
    out["final_stack_depth"] = run.stackDepth; out["display_markup"] = displayed; out["display_width"] = run.size.x;
    out["truncation_active"] = run.truncated; out["automatic_wrap_count"] = run.automaticWraps; out["stored_text"] = in["text"];
    out["font_changes"] = 0; out["created_link_targets"] = (int)ui.instanceRoots.size();
    if (in.has("call")) {
        MenuProbe p(ui); p.context = ui.create(parseXml("<Context><Label ID='Text' Font='TwCenMT22'/></Context>"), NULL, NULL, "C4l-text"); p.start();
        p.context->controls["Text"]->truncate = in["truncate_width"].num(-1);
        J args = J::array(); args.add(in["text"]); p.call("Controls.Text:SetText", args);
        out["GetText"] = p.run("Controls.Text:GetText()")[0]["value"];
        int calls = 0; for (size_t i = 0; i < p.lua.calls.a.size(); ++i) calls += p.lua.calls[i]["api"].str() == "Locale.Lookup";
        out["implicit_localization_calls"] = calls;
    }
    return out;
}
J c4lVector(Vfs &v, const std::string &family, const J &in) {
    if (family == "C4-RICHTEXT") return richTextVector(v, in);
    if (family == "C4-WORLDHUD") return c4lWorldVector(v, in);
    if (family == "C4-GAMEEVENTS") return c4lEventsVector(v, in);
    if (family == "C4-SPSESSION") return c4lSessionVector(in);
    if (family == "C4-RECEIVERS") return c4lReceiversVector(v, in);
    if (family == "C4-LIFECYCLE") return c4lLifecycleVector(v, in);
    if (family == "C4-UNITICONS") return c4lUnitIconsVector(v, in);
    if (family == "C4-ARTLABELS") return c4lArtLabelsVector(v, in);
    throw std::runtime_error("NOT RUN: C4l behavior driver not implemented for " + family);
}
}
