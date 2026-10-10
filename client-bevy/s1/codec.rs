//! Independent implementation of S1-GRANNY's arithmetic/LZ description.
use crate::{Result, require, u32le};
pub fn crc32(data: &[u8]) -> u32 {
    let mut c = !0u32;
    for b in data {
        c ^= *b as u32;
        for _ in 0..8 {
            c = (c >> 1) ^ (0xedb88320u32.wrapping_mul(c & 1));
        }
    }
    !c
}
struct Arithmetic {
    data: Vec<u8>,
    bit: usize,
    n: u64,
    d: u64,
}
impl Arithmetic {
    fn bits(&mut self, count: usize) -> Result<u64> {
        let mut value = 0;
        for _ in 0..count {
            let byte = *self.data.get(self.bit / 8).ok_or("entropy exhausted")?;
            value = (value << 1) | ((byte >> (7 - self.bit % 8)) & 1) as u64;
            self.bit += 1;
        }
        Ok(value)
    }
    fn choice(&mut self, boundaries: &[u64]) -> Result<usize> {
        while self.d <= 8388608 {
            self.n = (self.n << 8) | self.bits(8)?;
            self.d <<= 8;
        }
        let total = *boundaries.last().ok_or("empty arithmetic ranges")?;
        require(total > 0 && self.d >= total, "arithmetic total")?;
        let q = self.d / total;
        let value = (self.n / q).min(total - 1);
        let i = boundaries.partition_point(|&b| b <= value) - 1;
        let a = boundaries[i];
        let b = boundaries[i + 1];
        self.n -= q * a;
        self.d = if b == total {
            self.d - q * a
        } else {
            q * (b - a)
        };
        Ok(i)
    }
    fn uniform(&mut self, total: usize) -> Result<usize> {
        require(total > 0 && total <= (1 << 24), "uniform range")?;
        while self.d <= 8388608 {
            self.n = (self.n << 8) | self.bits(8)?;
            self.d <<= 8;
        }
        let q = self.d / total as u64;
        require(q > 0, "uniform denominator")?;
        let v = (self.n / q).min(total as u64 - 1);
        self.n -= q * v;
        self.d = if v + 1 == total as u64 {
            self.d - q * v
        } else {
            q
        };
        Ok(v as usize)
    }
}
struct Entry {
    weight: u64,
    value: usize,
}
struct Model {
    entries: Vec<Entry>,
    ranges: Vec<u64>,
    total: u64,
    capacity: usize,
    next: u64,
    growth: u64,
    max_growth: u64,
    rescale: u64,
}
impl Model {
    fn new(maximum: usize, capacity: usize) -> Self {
        let rescale = (32 * maximum as u64).clamp(256, 15160);
        Self {
            entries: vec![Entry {
                weight: 4,
                value: 0,
            }],
            ranges: vec![0, 16384],
            total: 4,
            capacity: capacity + 1,
            next: 8,
            growth: 4,
            max_growth: if maximum <= 64 {
                128
            } else {
                (2 * maximum as u64).min(rescale / 2 - 32)
            },
            rescale,
        }
    }
    fn symbol(&mut self, a: &mut Arithmetic, range: usize) -> Result<usize> {
        if self.total >= self.next {
            if self.next >= self.rescale {
                for e in &mut self.entries {
                    e.weight /= 2;
                }
                let mut i = 1;
                while i < self.entries.len() {
                    if self.entries[i].weight == 0 {
                        self.entries.swap_remove(i);
                    } else {
                        i += 1;
                    }
                }
                if self.entries.len() > 1 {
                    let mut best = 1;
                    for i in 2..self.entries.len() {
                        if self.entries[i].weight > self.entries[best].weight {
                            best = i;
                        }
                    }
                    let last = self.entries.len() - 1;
                    self.entries.swap(best, last);
                }
                if self.entries[0].weight == 0 && self.entries.len() < self.capacity {
                    self.entries[0].weight = 1;
                }
                self.total = self.entries.iter().map(|e| e.weight).sum();
            }
            let factor = 131072 / self.total;
            self.ranges = vec![0];
            for e in &self.entries {
                self.ranges
                    .push(self.ranges.last().unwrap() + e.weight * factor / 8);
            }
            *self.ranges.last_mut().unwrap() = 16384;
            self.growth = if self.growth <= self.max_growth / 2 {
                self.growth * 2
            } else {
                self.max_growth
            };
            self.next = self.total + self.growth;
        }
        let i = a.choice(&self.ranges)?;
        self.entries[i].weight += 1;
        self.total += 1;
        if i != 0 {
            return Ok(self.entries[i].value);
        }
        let rebuilt = self.ranges.len() - 1;
        if self.entries.len() > rebuilt && a.uniform(2)? == 1 {
            let i = rebuilt + a.uniform(self.entries.len() - rebuilt)?;
            self.entries[i].weight += 2;
            self.total += 2;
            return Ok(self.entries[i].value);
        }
        require(
            self.entries.len() < self.capacity,
            "adaptive model full escape",
        )?;
        self.total += 2;
        if self.entries.len() + 1 == self.capacity {
            self.total -= self.entries[0].weight;
            self.entries[0].weight = 0;
        }
        let value = a.uniform(range)?;
        self.entries.push(Entry { weight: 2, value });
        Ok(value)
    }
}
pub fn decode(data: &[u8], stops: [usize; 3]) -> Result<Vec<u8>> {
    require(
        data.len() >= 36
            && stops[0] <= stops[1]
            && stops[1] <= stops[2]
            && stops[2] <= 32 * 1024 * 1024,
        "compressed boundaries",
    )?;
    let mut entropy = data[36..].to_vec();
    entropy.resize((entropy.len() + 3) & !3, 0);
    let mut a = Arithmetic {
        data: entropy,
        bit: 0,
        n: 0,
        d: 128,
    };
    a.n = a.bits(7)?;
    let mut output = Vec::with_capacity(stops[2]);
    for phase in 0..3 {
        let aa = u32le(data, 12 * phase)? as usize;
        let bb = u32le(data, 12 * phase + 4)? as usize;
        let cc = u32le(data, 12 * phase + 8)?;
        let alphabet = aa & 511;
        let max_distance = aa >> 9;
        if output.len() == stops[phase] {
            continue;
        }
        require(alphabet > 0 && alphabet <= 256, "literal alphabet")?;
        let mut literals: Vec<_> = (0..4).map(|_| Model::new(alphabet - 1, bb & 511)).collect();
        let mut lengths: Vec<_> = (0..65)
            .map(|i| {
                Model::new(
                    64,
                    ((cc >> (8 * 3usize.saturating_sub(i / 16))) & 255) as usize,
                )
            })
            .collect();
        let low_range = (max_distance + 1).min(4);
        let mut low = Model::new(low_range - 1, low_range);
        let mut high = Model::new(max_distance / 1024, (bb >> 19) + 1);
        let mid_range = (max_distance / 4 + 1).min(256);
        let mut mids: Vec<_> = (0..=max_distance / 1024)
            .map(|_| Model::new(mid_range - 1, mid_range))
            .collect();
        let start = output.len();
        let mut previous = 0;
        while output.len() < stops[phase] {
            let token = lengths[previous].symbol(&mut a, 65)?;
            previous = token;
            if token == 0 {
                let value = literals[output.len() % 4].symbol(&mut a, alphabet)?;
                output.push(value as u8);
            } else {
                let count = if token <= 60 {
                    token + 1
                } else {
                    [128, 192, 256, 512][token - 61]
                };
                let available = max_distance.min(output.len() - start);
                let lo = low.symbol(&mut a, low_range)?;
                let hi = high.symbol(&mut a, available / 1024 + 1)?;
                let mid = mids
                    .get_mut(hi)
                    .ok_or("distance model index")?
                    .symbol(&mut a, (available / 4 + 1).min(256))?;
                let distance = hi * 1024 + mid * 4 + lo + 1;
                require(
                    distance <= available && output.len() + count <= stops[phase],
                    "LZ range",
                )?;
                for _ in 0..count {
                    output.push(output[output.len() - distance]);
                }
            }
        }
    }
    Ok(output)
}
