//! The 10-band graphic EQ filter (stereo, interleaved). Used by the music engine and, through singws-dsp-ffi, by the fallback player.

pub const EQ_BANDS_HZ: [f64; 10] = [31.5, 63.0, 125.0, 250.0, 500.0, 1000.0, 2000.0, 4000.0, 8000.0, 16000.0];
pub const EQ_MAX_GAIN_DB: f32 = 12.0;
/// Bandwidth between the half-gain points, in octaves (BASS: 12 semitones).
pub const EQ_BANDWIDTH_OCTAVES: f64 = 1.0;
/// A band counts as flat below this.
const FLAT_DB: f32 = 0.01;

/// RBJ peaking filter.
pub fn peaking(fc: f64, gain_db: f64, bw_octaves: f64, rate: f64) -> [f64; 5] {
    let a = 10f64.powf(gain_db / 40.0);
    let w0 = 2.0 * std::f64::consts::PI * fc.min(rate * 0.49) / rate;
    let alpha = w0.sin() * (std::f64::consts::LN_2 / 2.0 * bw_octaves * w0 / w0.sin()).sinh();
    let a0 = 1.0 + alpha / a;
    [(1.0 + alpha * a) / a0, -2.0 * w0.cos() / a0, (1.0 - alpha * a) / a0, -2.0 * w0.cos() / a0, (1.0 - alpha / a) / a0]
}

/// Ten peaking filters and their memory. Starts flat, which leaves audio untouched.
pub struct StereoEq {
    rate: f64,
    flat: bool,
    coef: [[f64; 5]; 10],
    z: [[[f64; 2]; 2]; 10],
}

impl StereoEq {
    pub fn new(sample_rate: f64) -> Self {
        Self { rate: sample_rate, flat: true, coef: [[0.0; 5]; 10], z: [[[0.0; 2]; 2]; 10] }
    }

    /// Filter memory is kept, so a slider move does not click.
    pub fn set_gains_db(&mut self, gains: &[f32; 10]) {
        self.flat = true;
        for i in 0..10 {
            let g = gains[i].clamp(-EQ_MAX_GAIN_DB, EQ_MAX_GAIN_DB);
            self.flat &= !(g.abs() > FLAT_DB);
            self.coef[i] = peaking(EQ_BANDS_HZ[i], g as f64, EQ_BANDWIDTH_OCTAVES, self.rate);
        }
    }

    pub fn is_flat(&self) -> bool {
        self.flat
    }

    pub fn process(&mut self, buf: &mut [f32]) {
        if self.flat {
            return;
        }
        for frame in buf.chunks_exact_mut(2) {
            for (ch, s) in frame.iter_mut().enumerate() {
                let mut x = *s as f64;
                for band in 0..10 {
                    let [b0, b1, b2, a1, a2] = self.coef[band];
                    let z = &mut self.z[band][ch];
                    let y = b0 * x + z[0];
                    z[0] = b1 * x - a1 * y + z[1];
                    z[1] = b2 * x - a2 * y;
                    x = y;
                }
                *s = x as f32;
            }
        }
    }
}
