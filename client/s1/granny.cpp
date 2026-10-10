#include "data.h"
namespace s1 {
// S1-GRANNY-03: independent implementation of the handed-off arithmetic/LZ rules.
struct Entropy {
    Bytes data;
    size_t bit;
    unsigned long long n, d, q;
    Entropy(const Bytes &bytes) : data(bytes), bit(0), n(0), d(128), q(0) {
        data.resize((data.size() + 3) & ~size_t(3), 0);
        n = bits(7);
    }
    unsigned bits(unsigned count) {
        require(bit + count <= data.size() * 8, "type2 entropy exhausted");
        unsigned v = 0;
        while (count--) {
            v = (v << 1) | ((data[bit / 8] >> (7 - bit % 8)) & 1);
            ++bit;
        }
        return v;
    }
    unsigned choice(unsigned total) {
        require(total != 0, "empty arithmetic alphabet");
        while (d <= 8388608) {
            n = n * 256 + bits(8);
            d *= 256;
        }
        q = d / total;
        require(q > 0, "arithmetic zero quotient");
        return (unsigned)std::min(n / q, (unsigned long long)total - 1);
    }
    void consume(unsigned a, unsigned b, unsigned total) {
        require(a < b && b <= total && q * a <= n, "arithmetic bucket");
        n -= q * a;
        d = b == total ? d - q * a : q * (b - a);
    }
    unsigned uniform(unsigned total) {
        unsigned v = choice(total);
        consume(v, v + 1, total);
        return v;
    }
};
struct Model {
    struct Entry {
        unsigned value, weight;
        Entry(unsigned v, unsigned w) : value(v), weight(w) {}
    };
    std::vector<Entry> entries;
    std::vector<unsigned> ranges;
    unsigned capacity, total, threshold, step, rescale, maximumGrowth, rebuilt;
    Model(unsigned maximum = 0, unsigned cap = 0)
        : capacity(cap + 1), total(4), threshold(8), step(4), rebuilt(1) {
        rescale = std::max(256u, std::min(15160u, 32 * maximum));
        maximumGrowth = maximum <= 64 ? 128 : std::min(2 * maximum, rescale / 2 - 32);
        entries.push_back(Entry(0, 4));
        ranges.push_back(0);
        ranges.push_back(16384);
    }
    void rebuild() {
        if (threshold >= rescale) {
            for (size_t i = 0; i < entries.size(); ++i)
                entries[i].weight /= 2;
            for (size_t i = 1; i < entries.size();) {
                if (!entries[i].weight) {
                    entries[i] = entries.back();
                    entries.pop_back();
                } else
                    ++i;
            }
            if (entries.size() > 1) {
                size_t largest = 1;
                for (size_t i = 2; i < entries.size(); ++i)
                    if (entries[i].weight > entries[largest].weight)
                        largest = i;
                std::swap(entries[largest], entries.back());
            }
            if (!entries[0].weight && entries.size() < capacity)
                entries[0].weight = 1;
            total = 0;
            for (size_t i = 0; i < entries.size(); ++i)
                total += entries[i].weight;
        }
        require(total > 0, "empty adaptive model");
        unsigned factor = 131072 / total, sum = 0;
        ranges.clear();
        ranges.push_back(0);
        for (size_t i = 0; i < entries.size(); ++i) {
            sum += entries[i].weight * factor / 8;
            ranges.push_back(sum);
        }
        ranges.back() = 16384;
        rebuilt = (unsigned)entries.size();
        step = step <= maximumGrowth / 2 ? step * 2 : maximumGrowth;
        threshold = total + step;
    }
    unsigned symbol(Entropy &e, unsigned newRange) {
        if (total >= threshold)
            rebuild();
        unsigned code = e.choice(16384), index = 0;
        while (index + 1 < ranges.size() && ranges[index + 1] <= code)
            ++index;
        require(index < rebuilt, "adaptive bucket bounds");
        e.consume(ranges[index], ranges[index + 1], 16384);
        ++entries[index].weight;
        ++total;
        if (index)
            return entries[index].value;
        if (entries.size() > rebuilt && e.uniform(2)) {
            index = rebuilt + e.uniform((unsigned)entries.size() - rebuilt);
            entries[index].weight += 2;
            total += 2;
            return entries[index].value;
        }
        require(entries.size() < capacity, "adaptive model capacity");
        entries.push_back(Entry(0, 2));
        total += 2;
        if (entries.size() == capacity) {
            total -= entries[0].weight;
            entries[0].weight = 0;
        }
        entries.back().value = e.uniform(newRange);
        return entries.back().value;
    }
};
static Bytes decompress(const Bytes &stored, unsigned length, unsigned stop1, unsigned stop2) {
    require(stored.size() >= 36 && stop1 <= stop2 && stop2 <= length, "type2 header/stops");
    Entropy entropy(Bytes(stored.begin() + 36, stored.end()));
    Bytes output;
    output.reserve(length);
    unsigned stops[] = {stop1, stop2, length};
    for (unsigned phase = 0; phase < 3; ++phase) {
        unsigned a = u32(stored, phase * 12), b = u32(stored, phase * 12 + 4),
                 c = u32(stored, phase * 12 + 8);
        if (output.size() == stops[phase])
            continue;
        unsigned alphabet = a & 511, distance = a >> 9, lowCount = std::min(distance + 1, 4u),
                 midCount = std::min(distance / 4 + 1, 256u);
        require(alphabet > 0 && alphabet <= 256, "type2 literal alphabet");
        std::vector<Model> literals(4, Model(alphabet - 1, b & 511)), lengths,
            middles(distance / 1024 + 1, Model(midCount - 1, midCount));
        for (unsigned i = 0; i < 65; ++i)
            lengths.push_back(Model(64, (c >> (8 * std::max(0, 3 - int(i / 16)))) & 255));
        Model low(lowCount - 1, lowCount), high(distance / 1024, (b >> 19) + 1);
        unsigned previous = 0, start = (unsigned)output.size();
        while (output.size() < stops[phase]) {
            unsigned token = lengths[previous].symbol(entropy, 65);
            require(token <= 64, "length token");
            previous = token;
            if (!token)
                output.push_back(Byte(literals[output.size() % 4].symbol(entropy, alphabet)));
            else {
                unsigned count = token <= 60   ? token + 1
                                 : token == 61 ? 128
                                 : token == 62 ? 192
                                 : token == 63 ? 256
                                               : 512;
                unsigned available = std::min(distance, (unsigned)output.size() - start);
                unsigned l = low.symbol(entropy, lowCount), h = high.symbol(entropy, available / 1024 + 1);
                require(h < middles.size(), "distance model index");
                unsigned m = middles[h].symbol(entropy, std::min(available / 4 + 1, 256u)),
                         back = h * 1024 + m * 4 + l + 1;
                require(back <= available && count <= stops[phase] - output.size(),
                        "type2 history/output bounds");
                while (count--)
                    output.push_back(output[output.size() - back]);
            }
        }
    }
    require(output.size() == length, "type2 output length");
    return output;
}
Gr2::Gr2(const Bytes &bytes, const std::map<unsigned, std::string> &dict) : dictionary(dict) {
    static const Byte magic[] = {0x29, 0xde, 0x6c, 0xc0, 0xba, 0xa4, 0x53, 0x2b,
                                 0x25, 0xf5, 0xb7, 0xa5, 0xf6, 0x66, 0xe2, 0xee};
    require(bytes.size() >= 104 && !memcmp(&bytes[0], magic, 16), "GR2 magic/header");
    version = u32(bytes, 32);
    fileSize = u32(bytes, 36);
    crc = u32(bytes, 40);
    tag = u32(bytes, 68);
    marker = u32(bytes, 88);
    require(tag == 2147483697u, "unsupported GR2 type tag");
    require(version == 7 && fileSize == bytes.size() && crc32(bytes, 104) == crc, "GR2 version/size/CRC");
    unsigned count = u32(bytes, 48);
    require(count > 0 && count <= 64, "GR2 section count");
    size_t table = 32ull + u32(bytes, 44);
    bounds(table, size_t(count) * 44, bytes.size(), "GR2 table bounds");
    require(u32(bytes, 16) >= table + size_t(count) * 44 && u32(bytes, 16) <= bytes.size(),
            "GR2 header extent");
    rootType = Ref(u32(bytes, 52), u32(bytes, 56));
    rootRef = Ref(u32(bytes, 60), u32(bytes, 64));
    sections.resize(count);
    for (unsigned i = 0; i < count; ++i) {
        size_t p = table + i * 44;
        Section &s = sections[i];
        s.mode = u32(bytes, p);
        unsigned at = u32(bytes, p + 4), stored = u32(bytes, p + 8), decoded = u32(bytes, p + 12);
        s.stop1 = u32(bytes, p + 20);
        s.stop2 = u32(bytes, p + 24);
        require(decoded <= 32 * 1024 * 1024 && s.stop1 <= s.stop2 && s.stop2 <= decoded,
                "GR2 section limit/stops");
        bounds(at, stored, bytes.size(), "GR2 stored extent");
        Bytes data(bytes.begin() + at, bytes.begin() + at + stored);
        if (s.mode == 0) {
            require(stored == decoded, "GR2 stored length");
            s.bytes.swap(data);
        } else if (s.mode == 2)
            s.bytes = decoded ? decompress(data, decoded, s.stop1, s.stop2) : Bytes();
        else
            throw std::runtime_error("unsupported GR2 compression");
    }
    for (unsigned i = 0; i < count; ++i) {
        size_t p = table + i * 44;
        Section &s = sections[i];
        unsigned at = u32(bytes, p + 28), n = u32(bytes, p + 32);
        bounds(at, size_t(n) * 12, bytes.size(), "GR2 fixup extent");
        s.fixupBytes = Bytes(bytes.begin() + at, bytes.begin() + at + size_t(n) * 12);
        for (unsigned j = 0; j < n; ++j) {
            unsigned source = u32(bytes, at + j * 12);
            Ref dest(u32(bytes, at + j * 12 + 4), u32(bytes, at + j * 12 + 8));
            bounds(source, 4, s.bytes.size(), "GR2 fixup slot");
            section(dest);
            require(s.fixups.insert(std::make_pair(source, dest)).second, "duplicate GR2 source fixup");
        }
        at = u32(bytes, p + 36);
        n = u32(bytes, p + 40);
        bounds(at, size_t(n) * 16, bytes.size(), "GR2 marshal extent");
        for (unsigned j = 0; j < n; ++j) {
            require(u32(bytes, at + j * 16) <= 100000, "GR2 marshal count");
            section(Ref(i, u32(bytes, at + j * 16 + 4)));
            section(Ref(u32(bytes, at + j * 16 + 8), u32(bytes, at + j * 16 + 12)));
        }
    }
    section(rootType);
    section(rootRef);
}
const Bytes &Gr2::section(Ref r) const {
    require(r.section < sections.size() && r.offset < sections[r.section].bytes.size(),
            "GR2 reference bounds");
    return sections[r.section].bytes;
}
unsigned Gr2::word(Ref r) const { return u32(section(r), r.offset); }
Ref Gr2::pointer(Ref r) const {
    word(r);
    const std::map<unsigned, Ref> &f = sections[r.section].fixups;
    std::map<unsigned, Ref>::const_iterator p = f.find(r.offset);
    if (p != f.end())
        return p->second;
    require(word(r) == 0, "unresolved GR2 pointer");
    return Ref();
}
std::string Gr2::string(Ref r) const {
    const Section &s = sections[r.section];
    std::map<unsigned, Ref>::const_iterator p = s.fixups.find(r.offset);
    if (p != s.fixups.end()) {
        Ref dest = p->second;
        const Bytes &data = section(dest);
        size_t end = dest.offset;
        while (end < data.size() && end - dest.offset < 65536 && data[end])
            ++end;
        require(end < data.size() && end - dest.offset < 65536, "GR2 string extent");
        std::string text(data.begin() + dest.offset, data.begin() + end);
        wide(text);
        return text;
    }
    unsigned token = word(r);
    if (!token)
        return "";
    std::map<unsigned, std::string>::const_iterator v = dictionary.find(token);
    require(v != dictionary.end(), "missing GSD key " + J(token).dump());
    return v->second;
}
const std::vector<Member> &Gr2::type(Ref r) {
    if (types.count(r))
        return types[r];
    require(sizing.insert(r).second, "cyclic GR2 inline type size");
    std::vector<Member> fields;
    unsigned widths[] = {0, 0, 4, 8, 8, 8, 0, 12, 4, 68, 4, 1, 1, 1, 1, 2, 2, 2, 2, 4, 4, 2, 4};
    for (unsigned i = 0;; ++i) {
        require(i <= 128, "GR2 descriptor member limit");
        Ref m = r.add(i * 32);
        unsigned kind = word(m);
        if (!kind)
            break;
        require(i < 128 && kind <= 22 && kind != 6, "unsupported GR2 member kind");
        bounds(m.offset, 32, section(m).size(), "GR2 member extent");
        Member f;
        f.kind = kind;
        f.name = string(m.add(4));
        f.child = pointer(m.add(8));
        f.count = word(m.add(12));
        require(!f.name.empty() && f.count <= 100000, "GR2 member name/count");
        f.size = kind == 1 ? size(f.child) : widths[kind];
        require(f.size > 0, "GR2 zero member size");
        fields.push_back(f);
    }
    sizing.erase(r);
    types[r] = fields;
    return types[r];
}
unsigned Gr2::size(Ref r) {
    const std::vector<Member> &fields = type(r);
    unsigned long long n = 0;
    for (size_t i = 0; i < fields.size(); ++i)
        n += (unsigned long long)fields[i].size * std::max(1u, fields[i].count);
    require(n > 0 && n <= 32 * 1024 * 1024, "GR2 type extent");
    return (unsigned)n;
}
static double real32(unsigned bits) {
    float value;
    memcpy(&value, &bits, 4);
    require(_finite(value) != 0, "GR2 nonfinite float");
    return value;
}
J Gr2::value(unsigned kind, Ref child, Ref data, unsigned depth) {
    const Bytes &b = section(data);
    unsigned p = data.offset;
    if (kind == 1)
        return object(child, data, depth + 1);
    if (kind == 2) {
        Ref ref = pointer(data);
        return ref.valid() ? object(child, ref, depth + 1) : J();
    }
    if (kind == 3 || kind == 4 || kind == 7) {
        if (kind == 7) {
            child = pointer(data);
            data = data.add(4);
        }
        unsigned count = word(data);
        require(count <= 100000, "GR2 array limit");
        Ref ref = pointer(data.add(4));
        J out = J::array();
        if (!count)
            return out;
        require(ref.valid() && child.valid(), "GR2 nonempty array null");
        unsigned stride = kind == 4 ? 4 : size(child);
        bounds(ref.offset, size_t(count) * stride, section(ref).size(), "GR2 array extent");
        for (unsigned i = 0; i < count; ++i) {
            Ref item = ref.add(i * stride);
            if (kind == 4)
                item = pointer(item);
            require(item.valid(), "GR2 null object array element");
            out.add(object(child, item, depth + 1));
        }
        return out;
    }
    if (kind == 5) {
        Ref t = pointer(data), o = pointer(data.add(4));
        require(t.valid() == o.valid(), "GR2 variant pair");
        return t.valid() ? object(t, o, depth + 1) : J();
    }
    if (kind == 8)
        return word(data) || sections[data.section].fixups.count(data.offset) ? J(string(data)) : J();
    if (kind == 9) {
        J out = J::object();
        out["flags"] = word(data);
        out["translation"] = J::array();
        out["quaternion"] = J::array();
        out["scale_shear"] = J::array();
        for (unsigned i = 0; i < 16; ++i)
            out[i < 3   ? "translation"
                : i < 7 ? "quaternion"
                        : "scale_shear"]
                .add(real32(word(data.add(4 + 4 * i))));
        return out;
    }
    if (kind == 10)
        return real32(word(data));
    if (kind == 11 || kind == 13)
        return int((signed char)b[p]);
    if (kind == 12 || kind == 14)
        return unsigned(b[p]);
    if (kind == 15 || kind == 17)
        return int((short)u16(b, p));
    if (kind == 16 || kind == 18)
        return u16(b, p);
    if (kind == 19)
        return int(word(data));
    if (kind == 20)
        return word(data);
    if (kind == 21) {
        unsigned h = u16(b, p), exp = (h >> 10) & 31;
        require(exp != 31, "GR2 nonfinite half");
        double v = exp ? ldexp(double((h & 1023) + 1024), int(exp) - 25) : ldexp(double(h & 1023), -24);
        return h & 32768 ? -v : v;
    }
    require(kind == 22 && !pointer(data).valid(), "unsupported GR2 nonempty reference");
    return J();
}
J Gr2::object(Ref t, Ref r, unsigned depth) {
    require(depth <= 64, "GR2 object depth");
    std::pair<Ref, Ref> key(t, r);
    if (objects.count(key))
        return objects[key];
    require(traversing.insert(key).second, "cyclic GR2 object graph");
    bounds(r.offset, size(t), section(r).size(), "GR2 object extent");
    J obj = J::object();
    obj["_section"] = r.section;
    obj["_offset"] = r.offset;
    obj["_type_section"] = t.section;
    obj["_type_offset"] = t.offset;
    const std::vector<Member> fields = type(t);
    unsigned offset = 0;
    for (size_t i = 0; i < fields.size(); ++i) {
        const Member &m = fields[i];
        require(!obj.has(m.name), "duplicate GR2 member name");
        if (m.count) {
            J a = J::array();
            for (unsigned j = 0; j < m.count; ++j)
                a.add(value(m.kind, m.child, r.add(offset + j * m.size), depth));
            obj[m.name] = a;
        } else
            obj[m.name] = value(m.kind, m.child, r.add(offset), depth);
        offset += m.size * std::max(1u, m.count);
    }
    traversing.erase(key);
    objects[key] = obj;
    return obj;
}
J Gr2::root() { return object(rootType, rootRef); }
J Gr2::path(const std::string &p) {
    J current = root();
    std::istringstream stream(p);
    std::string field;
    while (std::getline(stream, field, '.')) {
        if (current.type == J::Array) {
            char *end;
            unsigned index = strtoul(field.c_str(), &end, 10);
            require(!field.empty() && !*end, "GR2 path index");
            current = J(current[index]);
        } else {
            require(current.type == J::Object && current.has(field), "GR2 path field " + field);
            current = J(current[field]);
        }
    }
    return current;
}
Ref Gr2::location(const J &o) const {
    require(o.has("_section"), "object location");
    return Ref((unsigned)o["_section"].num(), (unsigned)o["_offset"].num());
}
Ref Gr2::descriptor(const J &o) const {
    require(o.has("_type_section"), "object type");
    return Ref((unsigned)o["_type_section"].num(), (unsigned)o["_type_offset"].num());
}
Bytes Gr2::rawArray(const J &a, unsigned width) {
    require(a.type == J::Array, "raw array type");
    if (a.a.empty())
        return Bytes();
    Ref r = location(a[0]);
    if (!width)
        width = size(descriptor(a[0]));
    size_t count = a.a.size() * width;
    const Bytes &b = section(r);
    bounds(r.offset, count, b.size(), "raw array bounds");
    return Bytes(b.begin() + r.offset, b.begin() + r.offset + count);
}
J Gr2::dictionaryReport() {
    J obj = root();
    require(obj["DatabaseCRC"].num() == 2, "GSD pairing marker");
    const J &strings = obj["Strings"];
    require(strings.type == J::Array, "GSD strings");
    Bytes digest;
    for (size_t i = 0; i < strings.a.size(); ++i) {
        const J &item = strings[i];
        std::string text;
        unsigned stringFields = 0;
        for (std::map<std::string, J>::const_iterator f = item.o.begin(); f != item.o.end(); ++f)
            if (f->first[0] != '_' && f->second.type == J::String) {
                ++stringFields;
                text = f->second.str();
            }
        require(stringFields == 1, "GSD string record must contain one string (possibly empty)");
        Bytes bytes(text.begin(), text.end());
        unsigned key = ~crc32(bytes);
        require(dictionary.insert(std::make_pair(key, text)).second, "GSD collision");
        append32(digest, (unsigned)bytes.size());
        digest.insert(digest.end(), bytes.begin(), bytes.end());
    }
    J result = J::object();
    result["strings"] = (unsigned)strings.a.size();
    result["unique_keys"] = (unsigned)dictionary.size();
    result["sha256"] = hash(digest);
    return result;
}
} // namespace s1
