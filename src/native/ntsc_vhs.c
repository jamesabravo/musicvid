/*
 * ntsc_vhs.c — Standalone C11 port of the ntsc-rs analog NTSC / VHS DSP engine
 *
 * Adapted from crates/ntscrs in ntsc-rs v0.9.7 (https://github.com/valadaptive/ntsc-rs)
 * Original Rust implementation Copyright (c) valadaptive, licensed under
 * MIT OR ISC OR Apache-2.0. Noise hash/simplex routines adapted from Clatter
 * (https://github.com/Ralith/clatter/, MIT/Apache-2.0/zlib).
 *
 * Streams raw RGB24 frames from stdin -> stdout with zero external codec or
 * GUI dependencies (requires only libm and optional OpenMP).
 *
 * Build:
 *   gcc -O3 -ffast-math -fopenmp src/native/ntsc_vhs.c -lm -o bin/ntsc_vhs
 */

#include <errno.h>
#include <math.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifdef _OPENMP
#include <omp.h>
#endif

#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

#define NTSC_PI 3.14159265358979323846f
#define NTSC_SQRT_2 1.4142135623730951f
#define NTSC_FRAC_1_SQRT_2 0.7071067811865475f
#define NTSC_RATE ((315000000.0f / 88.0f) * 4.0f)

/* Deterministic per-pass seed mixing constants (matches ntsc.rs::noise_seeds) */
#define SEED_VIDEO_COMPOSITE 0ULL
#define SEED_VIDEO_CHROMA_I 1ULL
#define SEED_HEAD_SWITCHING 2ULL
#define SEED_TRACKING_NOISE 3ULL
#define SEED_VIDEO_CHROMA_PHASE 4ULL
#define SEED_EDGE_WAVE 5ULL
#define SEED_SNOW 6ULL
#define SEED_CHROMA_LOSS 7ULL
#define SEED_HEAD_SWITCHING_MID_LINE_JITTER 8ULL
#define SEED_VIDEO_CHROMA_Q 9ULL
#define SEED_VIDEO_LUMA 10ULL

/* =========================================================================
 * 1. Enumerations & Effect Configuration (matches settings/standard.rs)
 * ========================================================================= */

typedef enum {
    USE_FIELD_ALTERNATING = 0,
    USE_FIELD_UPPER = 1,
    USE_FIELD_LOWER = 2,
    USE_FIELD_BOTH = 3,
    USE_FIELD_INTERLEAVED_UPPER = 4,
    USE_FIELD_INTERLEAVED_LOWER = 5
} UseField;

typedef enum {
    YIQ_FIELD_UPPER = 0,
    YIQ_FIELD_LOWER = 1,
    YIQ_FIELD_BOTH = 2,
    YIQ_FIELD_INTERLEAVED_UPPER = 3,
    YIQ_FIELD_INTERLEAVED_LOWER = 4
} YiqField;

typedef enum {
    FILTER_TYPE_CONSTANT_K = 0,
    FILTER_TYPE_BUTTERWORTH = 1
} FilterType;

typedef enum {
    LUMA_LOWPASS_NONE = 0,
    LUMA_LOWPASS_BOX = 1,
    LUMA_LOWPASS_NOTCH = 2
} LumaLowpass;

typedef enum {
    CHROMA_LOWPASS_NONE = 0,
    CHROMA_LOWPASS_LIGHT = 1,
    CHROMA_LOWPASS_FULL = 2
} ChromaLowpass;

typedef enum {
    DEMOD_BOX = 0,
    DEMOD_NOTCH = 1,
    DEMOD_ONE_LINE_COMB = 2,
    DEMOD_TWO_LINE_COMB = 3,
    DEMOD_TWO_D = 4,
    DEMOD_TWO_D_ADAPTIVE = 5
} ChromaDemod;

typedef enum {
    VHS_SPEED_NONE = 0,
    VHS_SPEED_SP = 1,
    VHS_SPEED_LP = 2,
    VHS_SPEED_EP = 3
} VHSTapeSpeed;

typedef struct {
    float frequency;
    float intensity;
    int32_t detail;
    bool enabled;
} FbmNoiseSettings;

typedef struct {
    int32_t random_seed;
    UseField use_field;
    FilterType filter_type;
    LumaLowpass input_luma_filter;
    ChromaLowpass chroma_lowpass_in;
    ChromaDemod chroma_demodulation;
    float luma_smear;
    float composite_sharpening;

    bool head_switching_enabled;
    int32_t head_switching_height;
    int32_t head_switching_offset;
    float head_switching_horiz_shift;
    bool head_switching_mid_line_enabled;
    float head_switching_mid_line_pos;
    float head_switching_mid_line_jitter;

    bool tracking_noise_enabled;
    int32_t tracking_noise_height;
    float tracking_noise_wave_intensity;
    float tracking_noise_snow_intensity;
    float tracking_noise_snow_anisotropy;
    float tracking_noise_noise_intensity;

    FbmNoiseSettings composite_noise;

    bool ringing_enabled;
    float ringing_frequency;
    float ringing_power;
    float ringing_intensity;

    FbmNoiseSettings luma_noise;
    FbmNoiseSettings chroma_noise;

    float snow_intensity;
    float snow_anisotropy;

    float chroma_phase_noise_intensity;
    float chroma_phase_error;
    float chroma_delay_horizontal;
    int32_t chroma_delay_vertical;

    bool vhs_settings_enabled;
    VHSTapeSpeed vhs_tape_speed;
    float vhs_chroma_loss;
    bool vhs_sharpen_enabled;
    float vhs_sharpen_intensity;
    float vhs_sharpen_frequency;
    bool vhs_edge_wave_enabled;
    float vhs_edge_wave_intensity;
    float vhs_edge_wave_speed;
    float vhs_edge_wave_frequency;
    int32_t vhs_edge_wave_detail;

    bool chroma_vert_blend;
    ChromaLowpass chroma_lowpass_out;

    bool scale_enabled;
    float horizontal_scale;
    float vertical_scale;
    bool scale_with_video_size;
} NtscEffect;

static void ntsc_effect_init_defaults(NtscEffect *e) {
    memset(e, 0, sizeof(*e));
    e->random_seed = 0;
    e->use_field = USE_FIELD_INTERLEAVED_UPPER;
    e->filter_type = FILTER_TYPE_BUTTERWORTH;
    e->input_luma_filter = LUMA_LOWPASS_NOTCH;
    e->chroma_lowpass_in = CHROMA_LOWPASS_FULL;
    e->chroma_demodulation = DEMOD_NOTCH;
    e->luma_smear = 0.5f;
    e->composite_sharpening = 1.0f;

    e->head_switching_enabled = true;
    e->head_switching_height = 8;
    e->head_switching_offset = 3;
    e->head_switching_horiz_shift = 72.0f;
    e->head_switching_mid_line_enabled = true;
    e->head_switching_mid_line_pos = 0.95f;
    e->head_switching_mid_line_jitter = 0.03f;

    e->tracking_noise_enabled = true;
    e->tracking_noise_height = 12;
    e->tracking_noise_wave_intensity = 15.0f;
    e->tracking_noise_snow_intensity = 0.025f;
    e->tracking_noise_snow_anisotropy = 0.25f;
    e->tracking_noise_noise_intensity = 0.25f;

    e->ringing_enabled = true;
    e->ringing_frequency = 0.45f;
    e->ringing_power = 4.0f;
    e->ringing_intensity = 4.0f;

    e->snow_intensity = 0.00025f;
    e->snow_anisotropy = 0.5f;

    e->composite_noise = (FbmNoiseSettings){0.5f, 0.05f, 1, true};
    e->luma_noise = (FbmNoiseSettings){0.5f, 0.01f, 1, true};
    e->chroma_noise = (FbmNoiseSettings){0.05f, 0.1f, 2, true};

    e->chroma_phase_noise_intensity = 0.001f;
    e->chroma_phase_error = 0.0f;
    e->chroma_delay_horizontal = 0.0f;
    e->chroma_delay_vertical = 0;

    e->vhs_settings_enabled = true;
    e->vhs_tape_speed = VHS_SPEED_LP;
    e->vhs_chroma_loss = 0.000025f;
    e->vhs_sharpen_enabled = true;
    e->vhs_sharpen_intensity = 0.25f;
    e->vhs_sharpen_frequency = 1.0f;
    e->vhs_edge_wave_enabled = true;
    e->vhs_edge_wave_intensity = 0.5f;
    e->vhs_edge_wave_speed = 4.0f;
    e->vhs_edge_wave_frequency = 0.05f;
    e->vhs_edge_wave_detail = 2;

    e->chroma_vert_blend = false;
    e->chroma_lowpass_out = CHROMA_LOWPASS_FULL;

    e->scale_enabled = true;
    e->horizontal_scale = 1.0f;
    e->vertical_scale = 1.0f;
    e->scale_with_video_size = true;
}

/* =========================================================================
 * 2. Deterministic SplitMix64 RNG (matches random.rs)
 * ========================================================================= */

typedef struct {
    uint64_t state;
} SplitMix64;

static inline uint32_t finalize_u32(uint64_t state) {
    state = (state ^ (state >> 33)) * 0x62A9D9ED799705F5ULL;
    state = (state ^ (state >> 28)) * 0xCB24D0A5C88C35B3ULL;
    return (uint32_t)(state >> 32);
}

static inline uint64_t finalize_u64(uint64_t state) {
    state = (state ^ (state >> 30)) * 0xbf58476d1ce4e5b9ULL;
    state = (state ^ (state >> 27)) * 0x94d049bb133111ebULL;
    return state ^ (state >> 31);
}

static inline uint64_t rng_step(SplitMix64 *rng) {
    rng->state += 0x9e3779b97f4a7c15ULL;
    return rng->state;
}

static inline uint64_t rng_u64(SplitMix64 *rng) {
    return finalize_u64(rng_step(rng));
}

static inline int32_t rng_i32(SplitMix64 *rng) {
    return (int32_t)finalize_u32(rng_step(rng));
}

static inline float rng_f32(SplitMix64 *rng) {
    return (float)(finalize_u32(rng_step(rng)) >> 8) * (1.0f / (float)(1u << 24));
}

static inline double rng_f64(SplitMix64 *rng) {
    return (double)(finalize_u64(rng_step(rng)) >> 11) * (1.0 / (double)(1ULL << 53));
}

static inline float rng_range_f32(SplitMix64 *rng, float lo, float hi) {
    return lo + rng_f32(rng) * (hi - lo);
}

static inline SplitMix64 rng_new(uint64_t seed) {
    SplitMix64 r = {seed};
    return r;
}

static inline SplitMix64 rng_mix(SplitMix64 rng, uint64_t input) {
    rng.state += input;
    SplitMix64 out = {rng_u64(&rng)};
    return out;
}

static inline double geometric_lambda(double p) {
    if (p <= 0.0) return -1e30;
    if (p >= 1.0) return -1e30;
    return log(1.0 - p);
}

static inline size_t rng_geometric(SplitMix64 *rng, double lambda) {
    double u = rng_f64(rng);
    if (u < 1e-16) u = 1e-16;
    if (lambda >= 0.0) return SIZE_MAX / 2;
    double val = log(u) / lambda;
    if (val <= 0.0) return 0;
    if (val >= (double)(INT32_MAX)) return (size_t)INT32_MAX;
    return (size_t)val;
}

/* =========================================================================
 * 3. Simplex 1D/2D & FBM Noise (matches noise/hash.rs, grid.rs, simplex.rs)
 * ========================================================================= */

static inline uint32_t hash_1d(uint32_t v) {
    v = (v ^ 2747636419u) * 2654435769u;
    v = (v ^ (v >> 16)) * 2654435769u;
    v = (v ^ (v >> 16)) * 2654435769u;
    return v;
}

static inline uint32_t pcg_3d_x(uint32_t vx, uint32_t vy, uint32_t vz) {
    vx = vx * 1664525u + 1013904223u;
    vy = vy * 1664525u + 1013904223u;
    vz = vz * 1664525u + 1013904223u;

    vx += vy * vz;
    vy += vz * vx;
    vz += vx * vy;

    vx ^= (vx >> 16);
    vy ^= (vy >> 16);
    vz ^= (vz >> 16);

    vx += vy * vz;
    return vx;
}

static inline float gradient_1d(uint32_t hash) {
    uint32_t h = hash >> 28;
    float v = (float)((int32_t)((h & 7u) + 1u));
    return (hash & 0x80000000u) ? -v : v;
}

static inline float simplex_1d(float x, int32_t seed) {
    float fi = floorf(x);
    int32_t i0 = (int32_t)fi;
    int32_t i1 = i0 + 1;
    float x0 = x - fi;
    float x1 = x0 - 1.0f;

    uint32_t gi0 = hash_1d((uint32_t)(i0 ^ seed));
    uint32_t gi1 = hash_1d((uint32_t)(i1 ^ seed));

    float t0 = 1.0f - x0 * x0;
    float t20 = t0 * t0;
    float t40 = t20 * t20;
    float gx0 = gradient_1d(gi0);

    float t1 = 1.0f - x1 * x1;
    float t21 = t1 * t1;
    float t41 = t21 * t21;
    float gx1 = gradient_1d(gi1);

    return (t40 * gx0 * x0) + (t41 * gx1 * x1);
}

static inline void gradient_2d(uint32_t hash, float *gx, float *gy) {
    uint32_t h = hash & 7u;
    bool mask = h < 4u;
    float x_mag = mask ? 1.0f : 2.0f;
    float y_mag = mask ? 2.0f : 1.0f;
    bool h1 = (h & 1u) == 0u;
    bool h2 = (h & 2u) == 0u;
    *gx = (mask ? h1 : h2) ? x_mag : -x_mag;
    *gy = (mask ? h2 : h1) ? y_mag : -y_mag;
}

static inline float simplex_2d(float x, float y, int32_t seed) {
    const float SKEW = (1.7320508f - 1.0f) * 0.5f;
    const float UNSKEW = -(((1.0f / 1.7320508f) - 1.0f) * 0.5f);

    float s = (x + y) * SKEW;
    float ips = floorf(x + s);
    float jps = floorf(y + s);

    int32_t i = (int32_t)ips;
    int32_t j = (int32_t)jps;

    float t = (float)(i + j) * UNSKEW;
    float x0 = x - (ips - t);
    float y0 = y - (jps - t);

    int32_t i1 = (x0 >= y0) ? 1 : 0;
    int32_t j1 = (y0 > x0) ? 1 : 0;

    float x1 = x0 - (float)i1 + UNSKEW;
    float y1 = y0 - (float)j1 + UNSKEW;
    float x2 = x0 - 1.0f + 2.0f * UNSKEW;
    float y2 = y0 - 1.0f + 2.0f * UNSKEW;

    uint32_t us = (uint32_t)seed;
    uint32_t gi0 = pcg_3d_x((uint32_t)i, (uint32_t)j, us);
    uint32_t gi1 = pcg_3d_x((uint32_t)(i + i1), (uint32_t)(j + j1), us);
    uint32_t gi2 = pcg_3d_x((uint32_t)(i + 1), (uint32_t)(j + 1), us);

    float t0 = 0.5f - x0 * x0 - y0 * y0;
    if (t0 < 0.0f) t0 = 0.0f;
    float t1 = 0.5f - x1 * x1 - y1 * y1;
    if (t1 < 0.0f) t1 = 0.0f;
    float t2 = 0.5f - x2 * x2 - y2 * y2;
    if (t2 < 0.0f) t2 = 0.0f;

    float t40 = (t0 * t0) * (t0 * t0);
    float t41 = (t1 * t1) * (t1 * t1);
    float t42 = (t2 * t2) * (t2 * t2);

    float gx0, gy0, gx1, gy1, gx2, gy2;
    gradient_2d(gi0, &gx0, &gy0);
    gradient_2d(gi1, &gx1, &gy1);
    gradient_2d(gi2, &gx2, &gy2);

    return t40 * (gx0 * x0 + gy0 * y0) +
           t41 * (gx1 * x1 + gy1 * y1) +
           t42 * (gx2 * x2 + gy2 * y2);
}

static inline float fbm_1d(float x, int32_t seed, int octaves, float gain, float lacunarity, float freq) {
    float px = x * freq;
    float res = simplex_1d(px, seed);
    float amp = gain;
    for (int o = 1; o < octaves; o++) {
        px *= lacunarity;
        res += simplex_1d(px, seed) * amp;
        amp *= gain;
    }
    return res;
}

static inline float fbm_2d(float x, float y, int32_t seed, int octaves, float gain, float lacunarity, float freq) {
    float px = x * freq;
    float py = y * freq;
    float res = simplex_2d(px, py, seed);
    float amp = gain;
    for (int o = 1; o < octaves; o++) {
        px *= lacunarity;
        py *= lacunarity;
        res += simplex_2d(px, py, seed) * amp;
        amp *= gain;
    }
    return res;
}

/* =========================================================================
 * 4. Rational IIR TransferFunction & 4-Row SIMD Filter (matches filter.rs)
 * ========================================================================= */

typedef struct {
    float num[4];
    float den[4]; /* den[0..len-2] stores denominator without leading 1.0 */
    int len;      /* 1..4 */
} TransferFunction;

static TransferFunction tf_new(const float *num, int num_len, const float *den, int den_len) {
    TransferFunction tf;
    memset(&tf, 0, sizeof(tf));
    tf.len = den_len + 1;
    if (tf.len < 1) tf.len = 1;
    if (tf.len > 4) tf.len = 4;
    for (int i = 0; i < num_len && i < 4; i++) tf.num[i] = num[i];
    for (int i = 0; i < den_len && i < 3; i++) tf.den[i] = den[i];
    return tf;
}

static TransferFunction tf_with_scale(TransferFunction src, float scale) {
    float new_num[4] = {0.0f, 0.0f, 0.0f, 0.0f};
    new_num[0] = scale * src.num[0] + (1.0f - scale);
    for (int i = 1; i < src.len; i++) {
        new_num[i] = scale * src.num[i] + (1.0f - scale) * src.den[i - 1];
    }
    return tf_new(new_num, src.len, src.den, src.len - 1);
}

static TransferFunction tf_mul(const TransferFunction *a, const TransferFunction *b) {
    float a_den_full[4] = {1.0f, 0.0f, 0.0f, 0.0f};
    float b_den_full[4] = {1.0f, 0.0f, 0.0f, 0.0f};
    for (int i = 0; i < a->len - 1; i++) a_den_full[i + 1] = a->den[i];
    for (int i = 0; i < b->len - 1; i++) b_den_full[i + 1] = b->den[i];

    float num[8] = {0};
    float den[8] = {0};
    for (int i = 0; i < a->len; i++) {
        for (int j = 0; j < b->len; j++) {
            num[i + j] += a->num[i] * b->num[j];
            den[i + j] += a_den_full[i] * b_den_full[j];
        }
    }

    int num_len = a->len + b->len - 1;
    while (num_len > 0 && num[num_len - 1] == 0.0f) num_len--;
    int den_full_len = a->len + b->len - 1;
    while (den_full_len > 1 && den[den_full_len - 1] == 0.0f) den_full_len--;

    return tf_new(num, num_len, &den[1], den_full_len - 1);
}

static TransferFunction tf_cascade_self(TransferFunction base, int n) {
    TransferFunction acc = base;
    for (int i = 1; i < n; i++) {
        acc = tf_mul(&acc, &base);
    }
    return acc;
}

static inline void tf_initial_condition(const TransferFunction *tf, float value, float z_out[4]) {
    z_out[0] = z_out[1] = z_out[2] = z_out[3] = 0.0f;
    if (fabsf(value) == 0.0f || tf->len <= 1) return;

    float b_sum = 0.0f;
    float den_sum = 1.0f;
    for (int i = 1; i < tf->len; i++) {
        b_sum += tf->num[i] - tf->den[i - 1] * tf->num[0];
        den_sum += tf->den[i - 1];
    }
    z_out[0] = b_sum / den_sum;

    float a_sum = 1.0f;
    float c_sum = 0.0f;
    for (int i = 1; i < tf->len - 1; i++) {
        a_sum += tf->den[i - 1];
        c_sum += tf->num[i] - tf->den[i - 1] * tf->num[0];
        z_out[i] = (a_sum * z_out[0] - c_sum) * value;
    }
    z_out[0] *= value;
}

typedef enum {
    INIT_ZERO = 0,
    INIT_FIRST_SAMPLE = 1
} InitialCondition;

static void filter_single_row(float *row, size_t width, const TransferFunction *tf, float init_val, size_t delay) {
    if (width == 0) return;
    float z[4];
    tf_initial_condition(tf, init_val, z);
    const float b0 = tf->num[0], b1 = tf->num[1], b2 = tf->num[2], b3 = tf->num[3];
    const float a1 = tf->den[0], a2 = tf->den[1], a3 = tf->den[2];
    const int flen = tf->len;

    size_t total = width + delay;
    for (size_t i = 0; i < total; i++) {
        float x = row[i < width ? i : (width - 1)];
        float y = z[0] + b0 * x;
        if (flen == 2) {
            z[0] = b1 * x - a1 * y;
        } else if (flen == 3) {
            z[0] = z[1] + b1 * x - a1 * y;
            z[1] = b2 * x - a2 * y;
        } else if (flen >= 4) {
            z[0] = z[1] + b1 * x - a1 * y;
            z[1] = z[2] + b2 * x - a2 * y;
            z[2] = b3 * x - a3 * y;
        }
        if (i >= delay) {
            row[i - delay] = y;
        }
    }
}

/* Interleaves 4 rows simultaneously to eliminate serial FMA pipeline stalls */
static void filter_four_rows(float *r0, float *r1, float *r2, float *r3,
                             size_t width, const TransferFunction *tf,
                             const float init_vals[4], size_t delay) {
    if (width == 0) return;
    float z0[4], z1[4], z2[4], z3[4];
    tf_initial_condition(tf, init_vals[0], z0);
    tf_initial_condition(tf, init_vals[1], z1);
    tf_initial_condition(tf, init_vals[2], z2);
    tf_initial_condition(tf, init_vals[3], z3);

    /* Transpose state to SoA so GCC vectorizes across the 4 rows in SSE/AVX */
    float s0[4] = {z0[0], z1[0], z2[0], z3[0]};
    float s1[4] = {z0[1], z1[1], z2[1], z3[1]};
    float s2[4] = {z0[2], z1[2], z2[2], z3[2]};

    const float b0 = tf->num[0], b1 = tf->num[1], b2 = tf->num[2], b3 = tf->num[3];
    const float a1 = tf->den[0], a2 = tf->den[1], a3 = tf->den[2];
    float *rows[4] = {r0, r1, r2, r3};

    size_t warm_end = delay < width ? delay : width;
    for (size_t i = 0; i < delay; i++) {
        size_t idx = i < width ? i : (width - 1);
        float x[4] = {r0[idx], r1[idx], r2[idx], r3[idx]};
        for (int k = 0; k < 4; k++) {
            float y = s0[k] + b0 * x[k];
            s0[k] = s1[k] + b1 * x[k] - a1 * y;
            s1[k] = s2[k] + b2 * x[k] - a2 * y;
            s2[k] = b3 * x[k] - a3 * y;
        }
    }

    for (size_t i = delay; i < width; i++) {
        size_t wr = i - delay;
        float x[4] = {r0[i], r1[i], r2[i], r3[i]};
        float y[4];
        for (int k = 0; k < 4; k++) {
            y[k] = s0[k] + b0 * x[k];
            s0[k] = s1[k] + b1 * x[k] - a1 * y[k];
            s1[k] = s2[k] + b2 * x[k] - a2 * y[k];
            s2[k] = b3 * x[k] - a3 * y[k];
        }
        r0[wr] = y[0];
        r1[wr] = y[1];
        r2[wr] = y[2];
        r3[wr] = y[3];
    }

    size_t tail_start = delay > width ? delay : width;
    float x_last[4] = {r0[width - 1], r1[width - 1], r2[width - 1], r3[width - 1]};
    (void)warm_end;
    for (size_t i = tail_start; i < width + delay; i++) {
        size_t wr = i - delay;
        for (int k = 0; k < 4; k++) {
            float y = s0[k] + b0 * x_last[k];
            s0[k] = s1[k] + b1 * x_last[k] - a1 * y;
            s1[k] = s2[k] + b2 * x_last[k] - a2 * y;
            s2[k] = b3 * x_last[k] - a3 * y;
            rows[k][wr] = y;
        }
    }
}

static void filter_plane(float *plane, size_t width, size_t num_rows,
                         const TransferFunction *tf, InitialCondition init_cond, size_t delay) {
    if (width == 0 || num_rows == 0) return;
    size_t quad_count = num_rows / 4;

#ifdef _OPENMP
#pragma omp parallel for schedule(static)
#endif
    for (size_t q = 0; q < quad_count; q++) {
        size_t base = q * 4;
        float *r0 = plane + (base + 0) * width;
        float *r1 = plane + (base + 1) * width;
        float *r2 = plane + (base + 2) * width;
        float *r3 = plane + (base + 3) * width;
        float iv[4] = {0.0f, 0.0f, 0.0f, 0.0f};
        if (init_cond == INIT_FIRST_SAMPLE) {
            iv[0] = r0[0];
            iv[1] = r1[0];
            iv[2] = r2[0];
            iv[3] = r3[0];
        }
        filter_four_rows(r0, r1, r2, r3, width, tf, iv, delay);
    }

    for (size_t r = quad_count * 4; r < num_rows; r++) {
        float *row = plane + r * width;
        float iv = (init_cond == INIT_FIRST_SAMPLE) ? row[0] : 0.0f;
        filter_single_row(row, width, tf, iv, delay);
    }
}

static TransferFunction make_lowpass(float cutoff, float rate) {
    float dt = 1.0f / rate;
    float tau = 1.0f / (cutoff * 2.0f * NTSC_PI);
    float alpha = dt / (tau + dt);
    float num[1] = {alpha};
    float den[1] = {-(1.0f - alpha)};
    return tf_new(num, 1, den, 1);
}

static TransferFunction make_butterworth(float cutoff, float rate) {
    float freq = fminf(2.0f * cutoff, rate) / rate * NTSC_PI;
    float omega_s = sinf(freq);
    float omega_c = cosf(freq);
    float alpha = omega_s / (2.0f * NTSC_FRAC_1_SQRT_2);
    float gain = 1.0f / (1.0f + alpha);
    float num[3] = {
        (1.0f - omega_c) * 0.5f * gain,
        (1.0f - omega_c) * gain,
        (1.0f - omega_c) * 0.5f * gain
    };
    float den[2] = {
        -2.0f * omega_c * gain,
        (1.0f - alpha) * gain
    };
    return tf_new(num, 3, den, 2);
}

static TransferFunction make_lowpass_for_type(float cutoff, float rate, FilterType ftype) {
    if (ftype == FILTER_TYPE_CONSTANT_K) {
        return tf_cascade_self(make_lowpass(cutoff, rate), 3);
    }
    return make_butterworth(cutoff, rate);
}

static TransferFunction make_notch_filter(float freq, float quality) {
    if (freq < 0.0f) freq = 0.0f;
    if (freq > 1.0f) freq = 1.0f;
    float bw = (freq / quality) * NTSC_PI;
    float f = freq * NTSC_PI;
    float beta = tanf(bw * 0.5f);
    float gain = 1.0f / (1.0f + beta);
    float cf = cosf(f);
    float num[3] = {gain, -2.0f * cf * gain, gain};
    float den[2] = {-2.0f * cf * gain, 2.0f * gain - 1.0f};
    return tf_new(num, 3, den, 2);
}

/* =========================================================================
 * 5. Subpixel Scanline Shifting (matches shift.rs)
 * ========================================================================= */

typedef enum {
    BOUNDARY_EXTEND = 0,
    BOUNDARY_CONSTANT_ZERO = 1
} BoundaryMode;

static inline float shift_pixel(const float *src, size_t width, size_t i,
                                ptrdiff_t shift_int, float shift_frac, float bval) {
    ptrdiff_t w = (ptrdiff_t)width;
    ptrdiff_t l_idx = (ptrdiff_t)i - shift_int - 1;
    ptrdiff_t r_idx = l_idx + 1;
    float left = (l_idx >= 0 && l_idx < w) ? src[l_idx] : bval;
    float right = (r_idx >= 0 && r_idx < w) ? src[r_idx] : bval;
    return left * shift_frac + right * (1.0f - shift_frac);
}

static void shift_row_to(const float *src, float *dst, size_t width, float shift, BoundaryMode bmode) {
    if (width == 0) return;
    ptrdiff_t shift_int = (ptrdiff_t)shift - (shift < 0.0f ? 1 : 0);
    float shift_frac = shift - (float)shift_int;
    float bval = (bmode == BOUNDARY_EXTEND) ? ((shift_int >= 0) ? src[0] : src[width - 1]) : 0.0f;

    ptrdiff_t safe_s = (shift_int + 1 > 0) ? (shift_int + 1) : 0;
    ptrdiff_t safe_e = (ptrdiff_t)width + (shift_int < 0 ? shift_int : 0);
    if (safe_s > (ptrdiff_t)width) safe_s = (ptrdiff_t)width;
    if (safe_e < safe_s) safe_e = safe_s;

    for (size_t i = 0; i < (size_t)safe_s; i++) {
        dst[i] = shift_pixel(src, width, i, shift_int, shift_frac, bval);
    }
    for (size_t i = (size_t)safe_s; i < (size_t)safe_e; i++) {
        size_t base = (size_t)((ptrdiff_t)i - shift_int - 1);
        float left = src[base];
        float right = src[base + 1];
        dst[i] = (left - right) * shift_frac + right;
    }
    for (size_t i = (size_t)safe_e; i < width; i++) {
        dst[i] = shift_pixel(src, width, i, shift_int, shift_frac, bval);
    }
}

static void shift_row_inplace(float *row, size_t width, float shift, BoundaryMode bmode) {
    if (width == 0) return;
    ptrdiff_t shift_int = (ptrdiff_t)shift - (shift < 0.0f ? 1 : 0);
    float shift_frac = shift - (float)shift_int;
    float bval = (bmode == BOUNDARY_EXTEND) ? ((shift_int >= 0) ? row[0] : row[width - 1]) : 0.0f;

    if (shift_int >= 0) {
        for (size_t ii = width; ii > 0; ii--) {
            size_t i = ii - 1;
            row[i] = shift_pixel(row, width, i, shift_int, shift_frac, bval);
        }
    } else {
        for (size_t i = 0; i < width; i++) {
            row[i] = shift_pixel(row, width, i, shift_int, shift_frac, bval);
        }
    }
}

/* =========================================================================
 * 6. YIQ Planar View & NTSC/VHS Signal Passes (matches ntsc.rs)
 * ========================================================================= */

typedef struct {
    float *y;
    float *i;
    float *q;
    float *scratch;
    size_t width;
    size_t height;   /* full viewport logical height */
    size_t num_rows; /* active rows in this field view */
    YiqField field;
} YiqView;

static inline size_t yiq_field_num_rows(YiqField f, size_t h) {
    if (f == YIQ_FIELD_UPPER) return (h + 1) / 2;
    if (f == YIQ_FIELD_LOWER) return (h / 2) > 0 ? (h / 2) : 1;
    return h;
}

static inline size_t yiq_field_actual_rows(YiqField f, size_t h) {
    if (f == YIQ_FIELD_UPPER) return (h + 1) / 2;
    if (f == YIQ_FIELD_LOWER) return h / 2;
    return h;
}

static void video_noise_line(float *row, size_t width, SplitMix64 base_rng,
                             size_t line_idx, float freq, float intensity, int detail) {
    SplitMix64 rng = rng_mix(base_rng, (uint64_t)line_idx);
    int32_t nseed = rng_i32(&rng);
    float offset = rng_f32(&rng) * (float)width;
    int oct = detail < 1 ? 1 : (detail > 5 ? 5 : detail);
    float scale = intensity * 0.25f;

    for (size_t x = 0; x < width; x++) {
        row[x] += fbm_1d(offset + (float)x, nseed, oct, 1.0f, 2.0f, freq) * scale;
    }
}

static void row_speckles(float *row, size_t width, SplitMix64 *rng,
                         float intensity, float anisotropy, float horiz_scale) {
    if (intensity <= 0.0f || width == 0) return;
    double inten = (double)intensity;
    double aniso = (double)anisotropy;
    if (aniso > 0.9999) aniso = 0.9999;
    if (aniso < 0.0) aniso = 0.0;

    double denom = inten * (1.0 - inten) * (1.0 - aniso);
    double line_snow = inten;
    if (denom > 1e-12) {
        double arg = (rng_f64(rng) - inten) / denom;
        if (arg > 60.0) arg = 60.0;
        if (arg < -60.0) arg = -60.0;
        double logistic = exp(arg);
        line_snow = aniso / (1.0 + logistic) + inten * (1.0 - aniso);
    }
    line_snow *= 0.125;
    if (line_snow > 1.0) line_snow = 1.0;
    if (line_snow <= 0.0) return;

    double dist = geometric_lambda(line_snow);
    ptrdiff_t pixel_idx = -64;
    while (1) {
        size_t step = rng_geometric(rng, dist);
        if (step > (size_t)INT32_MAX) break;
        pixel_idx += (ptrdiff_t)step;
        if (pixel_idx >= (ptrdiff_t)width) break;

        float t_len = rng_range_f32(rng, 8.0f, 64.0f) * horiz_scale;
        if (t_len < 1.0f) t_len = 1.0f;
        float t_freq = rng_range_f32(rng, t_len * 3.0f, t_len * 5.0f);
        ptrdiff_t p_end = pixel_idx + (ptrdiff_t)ceilf(t_len);

        SplitMix64 trng = rng_new(rng_u64(rng));
        ptrdiff_t i_start = pixel_idx < 0 ? 0 : pixel_idx;
        ptrdiff_t i_stop = p_end > (ptrdiff_t)width ? (ptrdiff_t)width : p_end;

        for (ptrdiff_t i = i_start; i < i_stop; i++) {
            float x = (float)(i - pixel_idx);
            float env = 1.0f - x / t_len;
            row[i] += cosf((x * NTSC_PI) / t_freq) * (env * env) * rng_range_f32(&trng, -1.0f, 2.0f);
        }
        pixel_idx += 1;
    }
}

static void demodulate_chroma_line(const float *y, float *i_out, float *q_out,
                                   const float *modulated, size_t width, size_t xi) {
    static const float I_INV[4] = {-1.0f, 0.0f, 1.0f, 0.0f};
    static const float Q_INV[4] = {0.0f, -1.0f, 0.0f, 1.0f};
    if (width == 0) return;

    for (size_t idx = 0; idx < width; idx++) {
        size_t oc = (idx + xi) & 3u;
        float cc = y[idx] - modulated[idx];
        float im = cc * I_INV[oc];
        float qm = cc * Q_INV[oc];

        if (idx + 1 < width) {
            size_t or_ = (idx + 1 + xi) & 3u;
            float cr = y[idx + 1] - modulated[idx + 1];
            im += cr * I_INV[or_] * 0.5f;
            qm += cr * Q_INV[or_] * 0.5f;
        }
        if (idx > 0) {
            size_t ol = (idx - 1 + xi) & 3u;
            float cl = y[idx - 1] - modulated[idx - 1];
            im += cl * I_INV[ol] * 0.5f;
            qm += cl * Q_INV[ol] * 0.5f;
        }
        i_out[idx] = im;
        q_out[idx] = qm;
    }
}

static void apply_effect_to_yiq_field(const NtscEffect *eff, YiqView *yiq, size_t frame_num) {
    const size_t width = yiq->width;
    const size_t nrows = yiq->num_rows;
    if (width == 0 || nrows == 0) return;

    float vid_scale = (eff->scale_enabled && eff->scale_with_video_size)
                          ? ((float)yiq->height / 480.0f)
                          : 1.0f;
    float h_scale = vid_scale * (eff->scale_enabled ? eff->horizontal_scale : 1.0f);
    float v_scale = vid_scale * (eff->scale_enabled ? eff->vertical_scale : 1.0f);
    if (h_scale < 0.05f) h_scale = 0.05f;
    if (v_scale < 0.05f) v_scale = 0.05f;
    uint64_t seed = (uint64_t)(uint32_t)eff->random_seed;

    /* 1. Input Luma Filter */
    if (eff->input_luma_filter == LUMA_LOWPASS_BOX && width >= 2) {
#ifdef _OPENMP
#pragma omp parallel for schedule(static)
#endif
        for (size_t r = 0; r < nrows; r++) {
            float *y = yiq->y + r * width;
            float qbuf[4] = {16.0f / 255.0f, 16.0f / 255.0f, y[0], y[1]};
            int qi = 0;
            float sum = qbuf[0] + qbuf[1] + qbuf[2] + qbuf[3];
            for (size_t x = 0; x < width - 2; x++) {
                float c = y[x + 2];
                sum -= qbuf[qi];
                qbuf[qi] = c;
                qi = (qi + 1) & 3;
                sum += c;
                y[x] = sum * 0.25f;
            }
            float last = y[width - 1];
            for (size_t x = width - 2; x < width; x++) {
                sum -= qbuf[qi];
                qbuf[qi] = last;
                qi = (qi + 1) & 3;
                sum += last;
                y[x] = sum * 0.25f;
            }
        }
    } else if (eff->input_luma_filter == LUMA_LOWPASS_NOTCH) {
        TransferFunction nf = make_notch_filter(0.5f, 2.0f);
        filter_plane(yiq->y, width, nrows, &nf, INIT_FIRST_SAMPLE, 0);
    }

    /* 2. Input Chroma Lowpass */
    if (eff->chroma_lowpass_in == CHROMA_LOWPASS_FULL) {
        TransferFunction fi = make_lowpass_for_type(1300000.0f, NTSC_RATE * h_scale, eff->filter_type);
        TransferFunction fq = make_lowpass_for_type(600000.0f, NTSC_RATE * h_scale, eff->filter_type);
        filter_plane(yiq->i, width, nrows, &fi, INIT_ZERO, 2);
        filter_plane(yiq->q, width, nrows, &fq, INIT_ZERO, 4);
    } else if (eff->chroma_lowpass_in == CHROMA_LOWPASS_LIGHT) {
        TransferFunction fl = make_lowpass_for_type(2600000.0f, NTSC_RATE * h_scale, eff->filter_type);
        filter_plane(yiq->i, width, nrows, &fl, INIT_ZERO, 1);
        filter_plane(yiq->q, width, nrows, &fl, INIT_ZERO, 1);
    }

    /* 3. Modulate Chroma into Luma (NTSC Subcarrier) */
    {
        static const float I_MULT[4] = {1.0f, 0.0f, -1.0f, 0.0f};
        static const float Q_MULT[4] = {0.0f, 1.0f, 0.0f, -1.0f};
#ifdef _OPENMP
#pragma omp parallel for schedule(static)
#endif
        for (size_t r = 0; r < nrows; r++) {
            size_t xi = (frame_num + (r << 1)) & 2u;
            float *y = yiq->y + r * width;
            const float *i = yiq->i + r * width;
            const float *q = yiq->q + r * width;
            for (size_t x = 0; x < width; x++) {
                size_t ph = (x + xi) & 3u;
                y[x] += i[x] * I_MULT[ph] + q[x] * Q_MULT[ph];
            }
        }
    }

    /* 4. Composite Preemphasis Sharpening */
    if (eff->composite_sharpening != 0.0f) {
        TransferFunction pf = tf_with_scale(
            make_lowpass((315000000.0f / 88.0f / 2.0f) * h_scale, NTSC_RATE * h_scale),
            -eff->composite_sharpening
        );
        filter_plane(yiq->y, width, nrows, &pf, INIT_ZERO, 0);
    }

    /* 5. Composite Signal Noise */
    if (eff->composite_noise.enabled && eff->composite_noise.intensity > 0.0f) {
        SplitMix64 rng = rng_mix(rng_mix(rng_new(seed), SEED_VIDEO_COMPOSITE), (uint64_t)frame_num);
        float freq = eff->composite_noise.frequency / h_scale;
#ifdef _OPENMP
#pragma omp parallel for schedule(static)
#endif
        for (size_t r = 0; r < nrows; r++) {
            video_noise_line(yiq->y + r * width, width, rng, r, freq,
                             eff->composite_noise.intensity, eff->composite_noise.detail);
        }
    }

    /* 6. RF Snow / Transient Speckles */
    if (eff->snow_intensity > 0.0f && h_scale > 0.0f) {
        SplitMix64 base_rng = rng_mix(rng_mix(rng_new(seed), SEED_SNOW), (uint64_t)frame_num);
#ifdef _OPENMP
#pragma omp parallel for schedule(dynamic, 8)
#endif
        for (size_t r = 0; r < nrows; r++) {
            SplitMix64 r_rng = rng_mix(base_rng, (uint64_t)r);
            row_speckles(yiq->y + r * width, width, &r_rng,
                         eff->snow_intensity * 0.01f, eff->snow_anisotropy, h_scale);
        }
    }

    /* 7. VHS Head Switching at Bottom Edge */
    if (eff->head_switching_enabled && eff->head_switching_height > 0) {
        size_t hs_rows = (size_t)lroundf((float)eff->head_switching_height * v_scale);
        size_t hs_off = (size_t)lroundf((float)(eff->head_switching_offset > 0 ? eff->head_switching_offset : 0) * v_scale);
        if (hs_off < hs_rows && hs_rows > 0) {
            size_t aff = hs_rows - hs_off;
            size_t start_row = (nrows > aff) ? (nrows - aff) : 0;
            size_t cut_off = (aff > nrows) ? (aff - nrows) : 0;
            SplitMix64 rng = rng_mix(rng_mix(rng_new(seed), SEED_HEAD_SWITCHING), (uint64_t)frame_num);

            for (size_t idx = 0; idx < nrows - start_row; idx++) {
                size_t r_global = start_row + idx;
                float *row = yiq->y + r_global * width;
                float *scr = yiq->scratch + r_global * width;
                size_t inv_idx = aff - (idx + cut_off);
                float row_sh = eff->head_switching_horiz_shift *
                               powf((float)(inv_idx + hs_off) / (float)hs_rows, 1.5f);
                SplitMix64 lrng = rng_mix(rng, (uint64_t)inv_idx);
                float noisy_sh = (row_sh + (rng_f32(&lrng) - 0.5f)) * h_scale;

                if (inv_idx == aff && eff->head_switching_mid_line_enabled) {
                    shift_row_to(row, scr, width, noisy_sh, BOUNDARY_CONSTANT_ZERO);
                    SplitMix64 mrng = rng_mix(rng_mix(rng_new(seed), SEED_HEAD_SWITCHING_MID_LINE_JITTER), (uint64_t)frame_num);
                    float jrand = (rng_f32(&mrng) + rng_f32(&mrng)) * 0.5f;
                    float jitter = (jrand - 0.5f) * eff->head_switching_mid_line_jitter;
                    float pos = eff->head_switching_mid_line_pos + jitter;
                    if (pos < 0.0f) pos = 0.0f;
                    size_t copy_start = (size_t)((float)width * pos);
                    if (copy_start < width) {
                        memcpy(row + copy_start, scr + copy_start, (width - copy_start) * sizeof(float));
                        float trans_int = (rng_f32(&mrng) + 0.5f) * 0.5f;
                        float trans_len = 16.0f * h_scale;
                        if (trans_len < 1.0f) trans_len = 1.0f;
                        size_t t_end = copy_start + (size_t)ceilf(trans_len);
                        if (t_end > width) t_end = width;
                        for (size_t x = copy_start; x < t_end; x++) {
                            float u = 1.0f - (float)(x - copy_start) / trans_len;
                            row[x] += (u * u * u) * trans_int;
                        }
                    }
                } else {
                    shift_row_inplace(row, width, noisy_sh, BOUNDARY_CONSTANT_ZERO);
                }
            }
        }
    }

    /* 8. VHS Tracking Noise */
    if (eff->tracking_noise_enabled && eff->tracking_noise_height > 0) {
        size_t tn_rows = (size_t)lroundf((float)eff->tracking_noise_height * v_scale);
        if (tn_rows > 0) {
            SplitMix64 rng = rng_mix(rng_mix(rng_new(seed), SEED_TRACKING_NOISE), (uint64_t)frame_num);
            int32_t nseed = rng_i32(&rng);
            float offset = rng_f32(&rng) * (float)nrows;
            size_t start_row = (nrows > tn_rows) ? (nrows - tn_rows) : 0;
            size_t cut_off = (tn_rows > nrows) ? (tn_rows - nrows) : 0;
            size_t vis_rows = nrows - start_row;

#ifdef _OPENMP
#pragma omp parallel for schedule(static)
#endif
            for (size_t idx = 0; idx < vis_rows; idx++) {
                float s_noise = simplex_1d((offset + (float)idx) * 0.5f, nseed);
                size_t eff_idx = idx + cut_off;
                float iscale = (float)eff_idx / (float)tn_rows;
                float *row = yiq->y + (start_row + idx) * width;
                shift_row_inplace(row, width,
                                  s_noise * iscale * eff->tracking_noise_wave_intensity * 0.25f * h_scale,
                                  BOUNDARY_CONSTANT_ZERO);
                video_noise_line(row, width, rng, eff_idx, 0.25f / h_scale,
                                 (iscale * iscale) * eff->tracking_noise_noise_intensity * 4.0f, 1);
                SplitMix64 srng = rng_mix(rng, (uint64_t)eff_idx);
                row_speckles(row, width, &srng,
                             eff->tracking_noise_snow_intensity * (iscale * iscale),
                             eff->tracking_noise_snow_anisotropy, h_scale);
            }
        }
    }

    /* 9. Demodulate Chroma from Composite Signal */
    {
        ChromaDemod dmode = eff->chroma_demodulation;
        if (nrows < 2 || width < 3) dmode = DEMOD_NOTCH;
        memcpy(yiq->scratch, yiq->y, width * nrows * sizeof(float));
        const float *mod = yiq->scratch;

        if (dmode == DEMOD_BOX) {
#ifdef _OPENMP
#pragma omp parallel for schedule(static)
#endif
            for (size_t r = 0; r < nrows; r++) {
                float *y = yiq->y + r * width;
                const float *m = mod + r * width;
                for (size_t x = 0; x < width; x++) {
                    float m0 = (x > 0) ? m[x - 1] : (16.0f / 255.0f);
                    float m1 = m[x];
                    float m2 = (x + 1 < width) ? m[x + 1] : m[width - 1];
                    float m3 = (x + 2 < width) ? m[x + 2] : m[width - 1];
                    y[x] = (m0 + m1 + m2 + m3) * 0.25f;
                }
                size_t xi = (frame_num + (r << 1)) & 2u;
                demodulate_chroma_line(y, yiq->i + r * width, yiq->q + r * width, m, width, xi);
            }
        } else if (dmode == DEMOD_NOTCH) {
            TransferFunction nf = make_notch_filter(0.5f, 2.0f);
            filter_plane(yiq->y, width, nrows, &nf, INIT_ZERO, 0);
#ifdef _OPENMP
#pragma omp parallel for schedule(static)
#endif
            for (size_t r = 0; r < nrows; r++) {
                size_t xi = (frame_num + (r << 1)) & 2u;
                demodulate_chroma_line(yiq->y + r * width, yiq->i + r * width,
                                       yiq->q + r * width, mod + r * width, width, xi);
            }
        } else if (dmode == DEMOD_ONE_LINE_COMB) {
#ifdef _OPENMP
#pragma omp parallel for schedule(static)
#endif
            for (size_t r = 0; r < nrows; r++) {
                const float *top = (r == 0) ? (mod + width) : (mod + (r - 1) * width);
                const float *bot = mod + r * width;
                float *y = yiq->y + r * width;
                for (size_t x = 0; x < width; x++) y[x] = (top[x] + bot[x]) * 0.5f;
                size_t xi = (frame_num + (r << 1)) & 2u;
                demodulate_chroma_line(y, yiq->i + r * width, yiq->q + r * width, bot, width, xi);
            }
        } else if (dmode == DEMOD_TWO_LINE_COMB) {
#ifdef _OPENMP
#pragma omp parallel for schedule(static)
#endif
            for (size_t r = 0; r < nrows; r++) {
                size_t pr = (r == 0) ? 1 : (r - 1);
                size_t nr = (r == nrows - 1) ? (nrows - 2) : (r + 1);
                const float *pl = mod + pr * width;
                const float *cl = mod + r * width;
                const float *nl = mod + nr * width;
                float *y = yiq->y + r * width;
                for (size_t x = 0; x < width; x++) {
                    y[x] = cl[x] * 0.5f + (pl[x] + nl[x]) * 0.25f;
                }
                size_t xi = (frame_num + (r << 1)) & 2u;
                demodulate_chroma_line(y, yiq->i + r * width, yiq->q + r * width, cl, width, xi);
            }
        } else if (dmode == DEMOD_TWO_D) {
            const float WD = 0.0625f;
            const float WC = 0.5f + 2.0f * (WD * 2.0f);
#ifdef _OPENMP
#pragma omp parallel for schedule(static)
#endif
            for (size_t r = 0; r < nrows; r++) {
                size_t pr = (r == 0) ? 1 : (r - 1);
                size_t nr = (r == nrows - 1) ? (nrows - 2) : (r + 1);
                const float *pl = mod + pr * width;
                const float *cl = mod + r * width;
                const float *nl = mod + nr * width;
                float *y = yiq->y + r * width;
                for (size_t x = 0; x < width; x++) {
                    size_t px = (x < 2) ? (x + 2) : (x - 2);
                    size_t nx = (x > width - 3) ? (x - 2) : (x + 2);
                    y[x] = cl[x] * WC +
                           ((cl[px] + cl[nx]) + (pl[x] + nl[x])) * 0.125f -
                           ((pl[px] + pl[nx]) + (nl[px] + nl[nx])) * WD;
                }
                size_t xi = (frame_num + (r << 1)) & 2u;
                demodulate_chroma_line(y, yiq->i + r * width, yiq->q + r * width, cl, width, xi);
            }
        } else { /* DEMOD_TWO_D_ADAPTIVE */
            const float THRESH = 1e-3f;
            const float DLIM = 2.0f / (THRESH * THRESH);
#ifdef _OPENMP
#pragma omp parallel for schedule(static)
#endif
            for (size_t r = 0; r < nrows; r++) {
                size_t pr = (r == 0) ? 1 : (r - 1);
                size_t nr = (r == nrows - 1) ? (nrows - 2) : (r + 1);
                const float *pl = mod + pr * width;
                const float *cl = mod + r * width;
                const float *nl = mod + nr * width;
                float *y = yiq->y + r * width;
                for (size_t x = 0; x < width; x++) {
                    size_t px = (x < 2) ? (x + 2) : (x - 2);
                    size_t nx = (x > width - 3) ? (x - 2) : (x + 2);
                    float tl = pl[px], t = pl[x], tr = pl[nx];
                    float l = cl[px], c = cl[x], rr = cl[nx];
                    float bl = nl[px], b = nl[x], br = nl[nx];
                    float gx = (tr - tl) + (rr - l) + (br - bl);
                    float gy = (bl - tl) + (b - t) + (br - tr);
                    float gxt = gx * (1.0f / THRESH);
                    float gyt = gy * (1.0f / THRESH);
                    float gd1 = (gx + gy) * (1.0f / (THRESH * NTSC_SQRT_2));
                    float gd2 = (gx - gy) * (1.0f / (THRESH * NTSC_SQRT_2));
                    float ax = 1.0f / (1.0f + gxt * gxt);
                    float ay = 1.0f / (1.0f + gyt * gyt);
                    float norm = 0.25f / (ax + ay);
                    float wx = ax * norm;
                    float wy = ay * norm;
                    float wd1 = norm / fmaxf(1.0f + gd1 * gd1, DLIM);
                    float wd2 = norm / fmaxf(1.0f + gd2 * gd2, DLIM);
                    float wc = 0.5f + 2.0f * (wd1 + wd2);
                    y[x] = c * wc + (l + rr) * wx + (t + b) * wy - ((tl + br) * wd1 + (tr + bl) * wd2);
                }
                size_t xi = (frame_num + (r << 1)) & 2u;
                demodulate_chroma_line(y, yiq->i + r * width, yiq->q + r * width, cl, width, xi);
            }
        }
    }

    /* 10. Luma Smear */
    if (eff->luma_smear > 0.0f) {
        TransferFunction lf = make_lowpass(exp2f(-4.0f * eff->luma_smear) * 0.25f, h_scale);
        filter_plane(yiq->y, width, nrows, &lf, INIT_ZERO, 0);
    }

    /* 11. Ringing Halos */
    if (eff->ringing_enabled && eff->ringing_intensity != 0.0f) {
        float rf = eff->ringing_frequency / h_scale;
        if (rf < 0.0f) rf = 0.0f;
        if (rf > 1.0f) rf = 1.0f;
        TransferFunction nf = tf_with_scale(make_notch_filter(rf, eff->ringing_power), eff->ringing_intensity);
        filter_plane(yiq->y, width, nrows, &nf, INIT_FIRST_SAMPLE, 1);
    }

    /* 12. Luma & Chroma Plane Noise */
    if (eff->luma_noise.enabled && eff->luma_noise.intensity > 0.0f) {
        SplitMix64 rng = rng_mix(rng_mix(rng_new(seed), SEED_VIDEO_LUMA), (uint64_t)frame_num);
        float freq = eff->luma_noise.frequency / h_scale;
#ifdef _OPENMP
#pragma omp parallel for schedule(static)
#endif
        for (size_t r = 0; r < nrows; r++) {
            video_noise_line(yiq->y + r * width, width, rng, r, freq,
                             eff->luma_noise.intensity, eff->luma_noise.detail);
        }
    }

    if (eff->chroma_noise.enabled && eff->chroma_noise.intensity > 0.0f) {
        SplitMix64 rng_i = rng_mix(rng_mix(rng_new(seed), SEED_VIDEO_CHROMA_I), (uint64_t)frame_num);
        SplitMix64 rng_q = rng_mix(rng_mix(rng_new(seed), SEED_VIDEO_CHROMA_Q), (uint64_t)frame_num);
        float freq = eff->chroma_noise.frequency / h_scale;
#ifdef _OPENMP
#pragma omp parallel for schedule(static)
#endif
        for (size_t r = 0; r < nrows; r++) {
            video_noise_line(yiq->i + r * width, width, rng_i, r, freq,
                             eff->chroma_noise.intensity, eff->chroma_noise.detail);
            video_noise_line(yiq->q + r * width, width, rng_q, r, freq,
                             eff->chroma_noise.intensity, eff->chroma_noise.detail);
        }
    }

    /* 13. Chroma Phase Error & Per-Scanline Chroma Phase Noise */
    if (eff->chroma_phase_error != 0.0f || eff->chroma_phase_noise_intensity > 0.0f) {
        SplitMix64 rng = rng_mix(rng_mix(rng_new(seed), SEED_VIDEO_CHROMA_PHASE), (uint64_t)frame_num);
#ifdef _OPENMP
#pragma omp parallel for schedule(static)
#endif
        for (size_t r = 0; r < nrows; r++) {
            float angle = eff->chroma_phase_error;
            if (eff->chroma_phase_noise_intensity > 0.0f) {
                SplitMix64 lrng = rng_mix(rng, (uint64_t)r);
                angle += (rng_f32(&lrng) - 0.5f) * 2.0f * eff->chroma_phase_noise_intensity;
            }
            float rad = angle * NTSC_PI * 2.0f;
            float sa = sinf(rad), ca = cosf(rad);
            float *ip = yiq->i + r * width;
            float *qp = yiq->q + r * width;
            for (size_t x = 0; x < width; x++) {
                float ii = ip[x], qq = qp[x];
                ip[x] = ii * ca - qq * sa;
                qp[x] = ii * sa + qq * ca;
            }
        }
    }

    /* 14. Chroma Horizontal & Vertical Delay */
    if (eff->chroma_delay_horizontal != 0.0f || eff->chroma_delay_vertical != 0) {
        float h_off = eff->chroma_delay_horizontal * h_scale;
        ptrdiff_t v_off = (ptrdiff_t)lroundf((float)eff->chroma_delay_vertical * v_scale);

        if (v_off == 0) {
#ifdef _OPENMP
#pragma omp parallel for schedule(static)
#endif
            for (size_t r = 0; r < nrows; r++) {
                shift_row_inplace(yiq->i + r * width, width, h_off, BOUNDARY_CONSTANT_ZERO);
                shift_row_inplace(yiq->q + r * width, width, h_off, BOUNDARY_CONSTANT_ZERO);
            }
        } else if (v_off < 0) {
            size_t uoff = (size_t)(-v_off);
            for (size_t r = 0; r < nrows; r++) {
                float *di = yiq->i + r * width;
                float *dq = yiq->q + r * width;
                if (r + uoff >= nrows) {
                    memset(di, 0, width * sizeof(float));
                    memset(dq, 0, width * sizeof(float));
                } else {
                    const float *si = yiq->i + (r + uoff) * width;
                    const float *sq = yiq->q + (r + uoff) * width;
                    if (fabsf(h_off) == 0.0f) {
                        memmove(di, si, width * sizeof(float));
                        memmove(dq, sq, width * sizeof(float));
                    } else {
                        shift_row_to(si, di, width, h_off, BOUNDARY_CONSTANT_ZERO);
                        shift_row_to(sq, dq, width, h_off, BOUNDARY_CONSTANT_ZERO);
                    }
                }
            }
        } else {
            size_t uoff = (size_t)v_off;
            for (size_t rr = nrows; rr > 0; rr--) {
                size_t r = rr - 1;
                float *di = yiq->i + r * width;
                float *dq = yiq->q + r * width;
                if (r < uoff) {
                    memset(di, 0, width * sizeof(float));
                    memset(dq, 0, width * sizeof(float));
                } else {
                    const float *si = yiq->i + (r - uoff) * width;
                    const float *sq = yiq->q + (r - uoff) * width;
                    if (fabsf(h_off) == 0.0f) {
                        memmove(di, si, width * sizeof(float));
                        memmove(dq, sq, width * sizeof(float));
                    } else {
                        shift_row_to(si, di, width, h_off, BOUNDARY_CONSTANT_ZERO);
                        shift_row_to(sq, dq, width, h_off, BOUNDARY_CONSTANT_ZERO);
                    }
                }
            }
        }
    }

    /* 15. VHS Tape Emulation Stage (Edge Wave, SP/LP/EP Bandwidth, Chroma Loss, Sharpen) */
    if (eff->vhs_settings_enabled) {
        if (eff->vhs_edge_wave_enabled && eff->vhs_edge_wave_intensity > 0.0f) {
            SplitMix64 rng = rng_mix(rng_new(seed), SEED_EDGE_WAVE);
            int32_t nseed = rng_i32(&rng);
            float offset = rng_f32(&rng) * (float)nrows;
            int oct = eff->vhs_edge_wave_detail < 1 ? 1 : (eff->vhs_edge_wave_detail > 5 ? 5 : eff->vhs_edge_wave_detail);
            float freq = eff->vhs_edge_wave_frequency / v_scale;
            float y_coord = (float)frame_num * eff->vhs_edge_wave_speed;

#ifdef _OPENMP
#pragma omp parallel for schedule(static)
#endif
            for (size_t r = 0; r < nrows; r++) {
                float nval = fbm_2d(offset + (float)r, y_coord, nseed, oct, NTSC_FRAC_1_SQRT_2, 2.0f, freq);
                float shift = (nval / 0.022f) * eff->vhs_edge_wave_intensity * 0.5f * h_scale;
                shift_row_inplace(yiq->y + r * width, width, shift, BOUNDARY_EXTEND);
                shift_row_inplace(yiq->i + r * width, width, shift, BOUNDARY_EXTEND);
                shift_row_inplace(yiq->q + r * width, width, shift, BOUNDARY_EXTEND);
            }
        }

        if (eff->vhs_tape_speed != VHS_SPEED_NONE) {
            float luma_cut = 2400000.0f, chroma_cut = 320000.0f;
            int c_delay_base = 4;
            if (eff->vhs_tape_speed == VHS_SPEED_LP) {
                luma_cut = 1900000.0f;
                chroma_cut = 300000.0f;
                c_delay_base = 5;
            } else if (eff->vhs_tape_speed == VHS_SPEED_EP) {
                luma_cut = 1400000.0f;
                chroma_cut = 280000.0f;
                c_delay_base = 6;
            }

            size_t c_delay = (size_t)lroundf((float)c_delay_base * h_scale);
            TransferFunction lf = make_lowpass_for_type(luma_cut, NTSC_RATE * h_scale, eff->filter_type);
            TransferFunction cf = make_lowpass_for_type(chroma_cut, NTSC_RATE * h_scale, eff->filter_type);
            filter_plane(yiq->y, width, nrows, &lf, INIT_ZERO, 0);
            filter_plane(yiq->i, width, nrows, &cf, INIT_ZERO, c_delay);
            filter_plane(yiq->q, width, nrows, &cf, INIT_ZERO, c_delay);

            TransferFunction lf_comp = tf_with_scale(make_lowpass(luma_cut, NTSC_RATE * h_scale), -1.6f);
            filter_plane(yiq->y, width, nrows, &lf_comp, INIT_ZERO, 0);

            if (eff->vhs_sharpen_enabled && eff->vhs_sharpen_intensity != 0.0f) {
                float f_mult = (eff->filter_type == FILTER_TYPE_CONSTANT_K) ? 4.0f : 1.0f;
                TransferFunction sf = tf_with_scale(
                    make_lowpass_for_type(luma_cut * f_mult * eff->vhs_sharpen_frequency,
                                          NTSC_RATE * h_scale, eff->filter_type),
                    -eff->vhs_sharpen_intensity * 2.0f * eff->vhs_sharpen_frequency
                );
                filter_plane(yiq->y, width, nrows, &sf, INIT_ZERO, 0);
            }
        }

        if (eff->vhs_chroma_loss > 0.0f) {
            SplitMix64 rng = rng_mix(rng_mix(rng_new(seed), SEED_CHROMA_LOSS), (uint64_t)frame_num);
            double dist = geometric_lambda((double)eff->vhs_chroma_loss);
            size_t r = 0;
            while (1) {
                r += rng_geometric(&rng, dist);
                if (r >= nrows) break;
                memset(yiq->i + r * width, 0, width * sizeof(float));
                memset(yiq->q + r * width, 0, width * sizeof(float));
                r += 1;
            }
        }
    }

    /* 16. 1H Delay-Line Vertical Chroma Blend */
    if (eff->chroma_vert_blend && nrows >= 2) {
        float *di = yiq->scratch;
        float *dq = yiq->scratch + width;
        memset(di, 0, width * 2 * sizeof(float));
        for (size_t r = 0; r < nrows; r++) {
            float *ip = yiq->i + r * width;
            float *qp = yiq->q + r * width;
            for (size_t x = 0; x < width; x++) {
                float ci = ip[x], cq = qp[x];
                ip[x] = (di[x] + ci) * 0.5f;
                qp[x] = (dq[x] + cq) * 0.5f;
                di[x] = ci;
                dq[x] = cq;
            }
        }
    }

    /* 17. Output Chroma Lowpass */
    if (eff->chroma_lowpass_out == CHROMA_LOWPASS_FULL) {
        TransferFunction fi = make_lowpass_for_type(1300000.0f, NTSC_RATE * h_scale, eff->filter_type);
        TransferFunction fq = make_lowpass_for_type(600000.0f, NTSC_RATE * h_scale, eff->filter_type);
        filter_plane(yiq->i, width, nrows, &fi, INIT_ZERO, 2);
        filter_plane(yiq->q, width, nrows, &fq, INIT_ZERO, 4);
    } else if (eff->chroma_lowpass_out == CHROMA_LOWPASS_LIGHT) {
        TransferFunction fl = make_lowpass_for_type(2600000.0f, NTSC_RATE * h_scale, eff->filter_type);
        filter_plane(yiq->i, width, nrows, &fl, INIT_ZERO, 1);
        filter_plane(yiq->q, width, nrows, &fl, INIT_ZERO, 1);
    }
}

/* =========================================================================
 * 7. RGB24 <-> YIQ Planar Conversion & Field Blitting (yiq_fielding.rs)
 * ========================================================================= */

static inline void rgb_to_yiq_pixel(const uint8_t *rgb, float *y, float *i, float *q) {
    const float inv255 = 1.0f / 255.0f;
    float r = (float)rgb[0] * inv255;
    float g = (float)rgb[1] * inv255;
    float b = (float)rgb[2] * inv255;
    *y = 0.299f * r + 0.587f * g + 0.114f * b;
    *i = 0.5959f * r - 0.2746f * g - 0.3213f * b;
    *q = 0.2115f * r - 0.5227f * g + 0.3112f * b;
}

static inline void yiq_to_rgb_pixel(float y, float i, float q, uint8_t *rgb) {
    float r = (y + 0.956f * i + 0.619f * q) * 255.0f;
    float g = (y - 0.272f * i - 0.647f * q) * 255.0f;
    float b = (y - 1.106f * i + 1.703f * q) * 255.0f;
    if (r < 0.0f) r = 0.0f; else if (r > 255.0f) r = 255.0f;
    if (g < 0.0f) g = 0.0f; else if (g > 255.0f) g = 255.0f;
    if (b < 0.0f) b = 0.0f; else if (b > 255.0f) b = 255.0f;
    rgb[0] = (uint8_t)r;
    rgb[1] = (uint8_t)g;
    rgb[2] = (uint8_t)b;
}

static YiqField resolve_yiq_field(UseField uf, size_t frame_num) {
    switch (uf) {
        case USE_FIELD_ALTERNATING:
            return (frame_num & 1u) == 0 ? YIQ_FIELD_LOWER : YIQ_FIELD_UPPER;
        case USE_FIELD_UPPER:
            return YIQ_FIELD_UPPER;
        case USE_FIELD_LOWER:
            return YIQ_FIELD_LOWER;
        case USE_FIELD_BOTH:
            return YIQ_FIELD_BOTH;
        case USE_FIELD_INTERLEAVED_UPPER:
            return YIQ_FIELD_INTERLEAVED_UPPER;
        case USE_FIELD_INTERLEAVED_LOWER:
            return YIQ_FIELD_INTERLEAVED_LOWER;
    }
    return YIQ_FIELD_BOTH;
}

static void blit_rgb_to_yiq_single(const uint8_t *rgb, size_t width, size_t vp_h,
                                   YiqField field, float *y, float *i, float *q) {
    size_t nrows = yiq_field_actual_rows(field, vp_h);
    if (nrows == 0 && vp_h > 0) {
        /* 1-pixel tall Lower field edge case */
        for (size_t x = 0; x < width; x++) {
            rgb_to_yiq_pixel(rgb + x * 3, &y[x], &i[x], &q[x]);
        }
        return;
    }

#ifdef _OPENMP
#pragma omp parallel for schedule(static)
#endif
    for (size_t r = 0; r < nrows; r++) {
        size_t src_r = r;
        if (field == YIQ_FIELD_UPPER) src_r = r * 2;
        else if (field == YIQ_FIELD_LOWER) src_r = r * 2 + 1;
        const uint8_t *srow = rgb + src_r * width * 3;
        float *yr = y + r * width;
        float *ir = i + r * width;
        float *qr = q + r * width;
        for (size_t x = 0; x < width; x++) {
            rgb_to_yiq_pixel(srow + x * 3, &yr[x], &ir[x], &qr[x]);
        }
    }
}

static void process_viewport_rgb24(const NtscEffect *eff, uint8_t *vp_rgb,
                                   size_t width, size_t vp_h, size_t frame_num,
                                   float *buf_y, float *buf_i, float *buf_q, float *buf_scratch) {
    if (width == 0 || vp_h == 0) return;
    YiqField field = resolve_yiq_field(eff->use_field, frame_num);

    if (field == YIQ_FIELD_UPPER || field == YIQ_FIELD_LOWER || field == YIQ_FIELD_BOTH) {
        size_t nrows = yiq_field_num_rows(field, vp_h);
        blit_rgb_to_yiq_single(vp_rgb, width, vp_h, field, buf_y, buf_i, buf_q);

        YiqView view = {buf_y, buf_i, buf_q, buf_scratch, width, vp_h, nrows, field};
        apply_effect_to_yiq_field(eff, &view, frame_num);

        size_t skip_parity = (field == YIQ_FIELD_UPPER) ? 1u : ((field == YIQ_FIELD_LOWER) ? 0u : 2u);
#ifdef _OPENMP
#pragma omp parallel for schedule(static)
#endif
        for (size_t dst_r = 0; dst_r < vp_h; dst_r++) {
            uint8_t *drow = vp_rgb + dst_r * width * 3;
            if ((dst_r & 1u) == skip_parity && dst_r != 0 && dst_r != vp_h - 1) {
                /* Bob deinterlace interpolation between adjacent processed lines */
                size_t r_lo = (dst_r - 1) >> 1;
                size_t r_hi = (dst_r + 1) >> 1;
                const float *yl = buf_y + r_lo * width, *yh = buf_y + r_hi * width;
                const float *il = buf_i + r_lo * width, *ih = buf_i + r_hi * width;
                const float *ql = buf_q + r_lo * width, *qh = buf_q + r_hi * width;
                for (size_t x = 0; x < width; x++) {
                    yiq_to_rgb_pixel((yl[x] + yh[x]) * 0.5f,
                                     (il[x] + ih[x]) * 0.5f,
                                     (ql[x] + qh[x]) * 0.5f,
                                     drow + x * 3);
                }
            } else {
                size_t sr = (skip_parity == 2u) ? dst_r : (dst_r >> 1);
                if (sr >= nrows) sr = nrows - 1;
                const float *yr = buf_y + sr * width;
                const float *ir = buf_i + sr * width;
                const float *qr = buf_q + sr * width;
                for (size_t x = 0; x < width; x++) {
                    yiq_to_rgb_pixel(yr[x], ir[x], qr[x], drow + x * 3);
                }
            }
        }
    } else {
        /* InterleavedUpper or InterleavedLower */
        size_t n_up = yiq_field_actual_rows(YIQ_FIELD_UPPER, vp_h);
        size_t n_lo = yiq_field_actual_rows(YIQ_FIELD_LOWER, vp_h);

        if (field == YIQ_FIELD_INTERLEAVED_UPPER) {
            if (n_up > 0) {
                blit_rgb_to_yiq_single(vp_rgb, width, vp_h, YIQ_FIELD_UPPER, buf_y, buf_i, buf_q);
                YiqView v_up = {buf_y, buf_i, buf_q, buf_scratch, width, vp_h, n_up, YIQ_FIELD_UPPER};
                apply_effect_to_yiq_field(eff, &v_up, frame_num * 2);
            }
            if (n_lo > 0) {
                size_t off = n_up * width;
                blit_rgb_to_yiq_single(vp_rgb, width, vp_h, YIQ_FIELD_LOWER,
                                       buf_y + off, buf_i + off, buf_q + off);
                YiqView v_lo = {buf_y + off, buf_i + off, buf_q + off, buf_scratch + off,
                                width, vp_h, n_lo, YIQ_FIELD_LOWER};
                apply_effect_to_yiq_field(eff, &v_lo, frame_num * 2 + 1);
            }
        } else {
            if (n_lo > 0) {
                blit_rgb_to_yiq_single(vp_rgb, width, vp_h, YIQ_FIELD_LOWER, buf_y, buf_i, buf_q);
                YiqView v_lo = {buf_y, buf_i, buf_q, buf_scratch, width, vp_h, n_lo, YIQ_FIELD_LOWER};
                apply_effect_to_yiq_field(eff, &v_lo, frame_num * 2);
            }
            if (n_up > 0) {
                size_t off = n_lo * width;
                blit_rgb_to_yiq_single(vp_rgb, width, vp_h, YIQ_FIELD_UPPER,
                                       buf_y + off, buf_i + off, buf_q + off);
                YiqView v_up = {buf_y + off, buf_i + off, buf_q + off, buf_scratch + off,
                                width, vp_h, n_up, YIQ_FIELD_UPPER};
                apply_effect_to_yiq_field(eff, &v_up, frame_num * 2 + 1);
            }
        }

#ifdef _OPENMP
#pragma omp parallel for schedule(static)
#endif
        for (size_t dst_r = 0; dst_r < vp_h; dst_r++) {
            size_t row_off = (field == YIQ_FIELD_INTERLEAVED_UPPER)
                                 ? (n_up * (dst_r & 1u))
                                 : ((n_lo > 0 ? n_lo : 1) * (1u - (dst_r & 1u)));
            size_t sr = (dst_r >> 1) + row_off;
            if (sr >= vp_h) sr = vp_h - 1;
            const float *yr = buf_y + sr * width;
            const float *ir = buf_i + sr * width;
            const float *qr = buf_q + sr * width;
            uint8_t *drow = vp_rgb + dst_r * width * 3;
            for (size_t x = 0; x < width; x++) {
                yiq_to_rgb_pixel(yr[x], ir[x], qr[x], drow + x * 3);
            }
        }
    }
}

/* =========================================================================
 * 8. CLI Parsing & Raw RGB24 Streaming Entry Point
 * ========================================================================= */

static bool read_exact(FILE *f, uint8_t *buf, size_t n) {
    size_t total = 0;
    while (total < n) {
        size_t got = fread(buf + total, 1, n - total, f);
        if (got == 0) return false;
        total += got;
    }
    return true;
}

static bool write_exact(FILE *f, const uint8_t *buf, size_t n) {
    size_t total = 0;
    while (total < n) {
        size_t put = fwrite(buf + total, 1, n - total, f);
        if (put == 0) return false;
        total += put;
    }
    return true;
}

static void print_usage(const char *prog) {
    fprintf(stderr,
        "Usage: %s --width W --height H [options]\n"
        "Streams raw RGB24 frames from stdin to stdout through the ntsc-rs VHS/NTSC engine.\n"
        "Options:\n"
        "  --vp-top N / --vp-bottom N          Active viewport scanline bounds (default: 0..H)\n"
        "  --frame-offset N                    Starting frame index for phase/noise continuity\n"
        "  --threads N                         OpenMP worker thread count (default: 4)\n"
        "  --seed N                            Random seed (int32)\n"
        "  --use-field 0..5                    0=Alt,1=Upper,2=Lower,3=Both,4=InterUpper,5=InterLower\n"
        "  --filter-type 0|1                   0=ConstantK, 1=Butterworth\n"
        "  --input-luma-filter 0..2            0=None, 1=Box, 2=Notch\n"
        "  --chroma-lowpass-in 0..2            0=None, 1=Light, 2=Full\n"
        "  --chroma-demodulation 0..5          0=Box,1=Notch,2=1Line,3=2Line,4=2D,5=2DAdaptive\n"
        "  --luma-smear F                      Luma smear (0..1)\n"
        "  --composite-preemphasis F           Composite preemphasis sharpening\n"
        "  --composite-noise 0|1 / --composite-noise-intensity F / --composite-noise-frequency F / --composite-noise-detail N\n"
        "  --snow-intensity F / --snow-anisotropy F\n"
        "  --head-switching 0|1 / --head-switching-height N / --head-switching-offset N / --head-switching-horiz-shift F\n"
        "  --head-switching-mid-line 0|1 / --head-switching-mid-line-pos F / --head-switching-mid-line-jitter F\n"
        "  --tracking-noise 0|1 / --tracking-noise-height N / --tracking-noise-wave F / --tracking-noise-snow F\n"
        "  --tracking-noise-snow-anisotropy F / --tracking-noise-noise F\n"
        "  --ringing 0|1 / --ringing-frequency F / --ringing-power F / --ringing-scale F\n"
        "  --luma-noise 0|1 / --luma-noise-intensity F / --luma-noise-frequency F / --luma-noise-detail N\n"
        "  --chroma-noise 0|1 / --chroma-noise-intensity F / --chroma-noise-frequency F / --chroma-noise-detail N\n"
        "  --chroma-phase-error F / --chroma-phase-noise F\n"
        "  --chroma-delay-horiz F / --chroma-delay-vert N\n"
        "  --vhs-settings 0|1 / --vhs-tape-speed 0..3 (0=None,1=SP,2=LP,3=EP)\n"
        "  --vhs-chroma-loss F / --vhs-sharpen 0|1 / --vhs-sharpen-intensity F / --vhs-sharpen-frequency F\n"
        "  --vhs-edge-wave 0|1 / --vhs-edge-wave-intensity F / --vhs-edge-wave-speed F\n"
        "  --vhs-edge-wave-frequency F / --vhs-edge-wave-detail N\n"
        "  --vhs-chroma-vert-blend 0|1 / --chroma-lowpass-out 0..2\n"
        "  --scale-settings 0|1 / --bandwidth-scale F / --vertical-scale F / --scale-with-video-size 0|1\n",
        prog);
}

int main(int argc, char **argv) {
#ifdef _WIN32
    _setmode(_fileno(stdin), _O_BINARY);
    _setmode(_fileno(stdout), _O_BINARY);
#endif

    size_t width = 0, height = 0;
    size_t vp_top = 0, vp_bottom = 0;
    bool vp_bottom_set = false;
    size_t frame_offset = 0;
    int num_threads = 4;

    NtscEffect eff;
    ntsc_effect_init_defaults(&eff);

    for (int i = 1; i < argc; i++) {
        const char *arg = argv[i];
        if (strcmp(arg, "--help") == 0 || strcmp(arg, "-h") == 0) {
            print_usage(argv[0]);
            return 0;
        }
        if (i + 1 >= argc) {
            fprintf(stderr, "ntsc_vhs: missing value for argument '%s'\n", arg);
            return 2;
        }
        const char *val = argv[++i];

        if (strcmp(arg, "--width") == 0) width = (size_t)atol(val);
        else if (strcmp(arg, "--height") == 0) height = (size_t)atol(val);
        else if (strcmp(arg, "--vp-top") == 0) vp_top = (size_t)atol(val);
        else if (strcmp(arg, "--vp-bottom") == 0) { vp_bottom = (size_t)atol(val); vp_bottom_set = true; }
        else if (strcmp(arg, "--frame-offset") == 0) frame_offset = (size_t)atol(val);
        else if (strcmp(arg, "--threads") == 0) num_threads = atoi(val);
        else if (strcmp(arg, "--seed") == 0 || strcmp(arg, "--random_seed") == 0) eff.random_seed = (int32_t)atol(val);
        else if (strcmp(arg, "--use-field") == 0 || strcmp(arg, "--use_field") == 0) eff.use_field = (UseField)atoi(val);
        else if (strcmp(arg, "--filter-type") == 0 || strcmp(arg, "--filter_type") == 0) eff.filter_type = (FilterType)atoi(val);
        else if (strcmp(arg, "--input-luma-filter") == 0 || strcmp(arg, "--input_luma_filter") == 0) eff.input_luma_filter = (LumaLowpass)atoi(val);
        else if (strcmp(arg, "--chroma-lowpass-in") == 0 || strcmp(arg, "--chroma_lowpass_in") == 0) eff.chroma_lowpass_in = (ChromaLowpass)atoi(val);
        else if (strcmp(arg, "--chroma-demodulation") == 0 || strcmp(arg, "--chroma_demodulation") == 0) eff.chroma_demodulation = (ChromaDemod)atoi(val);
        else if (strcmp(arg, "--luma-smear") == 0 || strcmp(arg, "--luma_smear") == 0) eff.luma_smear = strtof(val, NULL);
        else if (strcmp(arg, "--composite-preemphasis") == 0 || strcmp(arg, "--composite_preemphasis") == 0) eff.composite_sharpening = strtof(val, NULL);
        else if (strcmp(arg, "--composite-noise") == 0 || strcmp(arg, "--composite_noise") == 0) eff.composite_noise.enabled = atoi(val) != 0;
        else if (strcmp(arg, "--composite-noise-intensity") == 0 || strcmp(arg, "--composite_noise_intensity") == 0) eff.composite_noise.intensity = strtof(val, NULL);
        else if (strcmp(arg, "--composite-noise-frequency") == 0 || strcmp(arg, "--composite_noise_frequency") == 0) eff.composite_noise.frequency = strtof(val, NULL);
        else if (strcmp(arg, "--composite-noise-detail") == 0 || strcmp(arg, "--composite_noise_detail") == 0) eff.composite_noise.detail = atoi(val);
        else if (strcmp(arg, "--snow-intensity") == 0 || strcmp(arg, "--snow_intensity") == 0) eff.snow_intensity = strtof(val, NULL);
        else if (strcmp(arg, "--snow-anisotropy") == 0 || strcmp(arg, "--snow_anisotropy") == 0) eff.snow_anisotropy = strtof(val, NULL);
        else if (strcmp(arg, "--head-switching") == 0 || strcmp(arg, "--head_switching") == 0) eff.head_switching_enabled = atoi(val) != 0;
        else if (strcmp(arg, "--head-switching-height") == 0 || strcmp(arg, "--head_switching_height") == 0) eff.head_switching_height = atoi(val);
        else if (strcmp(arg, "--head-switching-offset") == 0 || strcmp(arg, "--head_switching_offset") == 0) eff.head_switching_offset = atoi(val);
        else if (strcmp(arg, "--head-switching-horiz-shift") == 0 || strcmp(arg, "--head_switching_horizontal_shift") == 0) eff.head_switching_horiz_shift = strtof(val, NULL);
        else if (strcmp(arg, "--head-switching-mid-line") == 0 || strcmp(arg, "--head_switching_start_mid_line") == 0) eff.head_switching_mid_line_enabled = atoi(val) != 0;
        else if (strcmp(arg, "--head-switching-mid-line-pos") == 0 || strcmp(arg, "--head_switching_mid_line_position") == 0) eff.head_switching_mid_line_pos = strtof(val, NULL);
        else if (strcmp(arg, "--head-switching-mid-line-jitter") == 0 || strcmp(arg, "--head_switching_mid_line_jitter") == 0) eff.head_switching_mid_line_jitter = strtof(val, NULL);
        else if (strcmp(arg, "--tracking-noise") == 0 || strcmp(arg, "--tracking_noise") == 0) eff.tracking_noise_enabled = atoi(val) != 0;
        else if (strcmp(arg, "--tracking-noise-height") == 0 || strcmp(arg, "--tracking_noise_height") == 0) eff.tracking_noise_height = atoi(val);
        else if (strcmp(arg, "--tracking-noise-wave") == 0 || strcmp(arg, "--tracking_noise_wave_intensity") == 0) eff.tracking_noise_wave_intensity = strtof(val, NULL);
        else if (strcmp(arg, "--tracking-noise-snow") == 0 || strcmp(arg, "--tracking_noise_snow_intensity") == 0) eff.tracking_noise_snow_intensity = strtof(val, NULL);
        else if (strcmp(arg, "--tracking-noise-snow-anisotropy") == 0 || strcmp(arg, "--tracking_noise_snow_anisotropy") == 0) eff.tracking_noise_snow_anisotropy = strtof(val, NULL);
        else if (strcmp(arg, "--tracking-noise-noise") == 0 || strcmp(arg, "--tracking_noise_noise_intensity") == 0) eff.tracking_noise_noise_intensity = strtof(val, NULL);
        else if (strcmp(arg, "--ringing") == 0) eff.ringing_enabled = atoi(val) != 0;
        else if (strcmp(arg, "--ringing-frequency") == 0 || strcmp(arg, "--ringing_frequency") == 0) eff.ringing_frequency = strtof(val, NULL);
        else if (strcmp(arg, "--ringing-power") == 0 || strcmp(arg, "--ringing_power") == 0) eff.ringing_power = strtof(val, NULL);
        else if (strcmp(arg, "--ringing-scale") == 0 || strcmp(arg, "--ringing_scale") == 0) eff.ringing_intensity = strtof(val, NULL);
        else if (strcmp(arg, "--luma-noise") == 0 || strcmp(arg, "--luma_noise") == 0) eff.luma_noise.enabled = atoi(val) != 0;
        else if (strcmp(arg, "--luma-noise-intensity") == 0 || strcmp(arg, "--luma_noise_intensity") == 0) eff.luma_noise.intensity = strtof(val, NULL);
        else if (strcmp(arg, "--luma-noise-frequency") == 0 || strcmp(arg, "--luma_noise_frequency") == 0) eff.luma_noise.frequency = strtof(val, NULL);
        else if (strcmp(arg, "--luma-noise-detail") == 0 || strcmp(arg, "--luma_noise_detail") == 0) eff.luma_noise.detail = atoi(val);
        else if (strcmp(arg, "--chroma-noise") == 0 || strcmp(arg, "--chroma_noise") == 0) eff.chroma_noise.enabled = atoi(val) != 0;
        else if (strcmp(arg, "--chroma-noise-intensity") == 0 || strcmp(arg, "--chroma_noise_intensity") == 0) eff.chroma_noise.intensity = strtof(val, NULL);
        else if (strcmp(arg, "--chroma-noise-frequency") == 0 || strcmp(arg, "--chroma_noise_frequency") == 0) eff.chroma_noise.frequency = strtof(val, NULL);
        else if (strcmp(arg, "--chroma-noise-detail") == 0 || strcmp(arg, "--chroma_noise_detail") == 0) eff.chroma_noise.detail = atoi(val);
        else if (strcmp(arg, "--chroma-phase-error") == 0 || strcmp(arg, "--chroma_phase_error") == 0) eff.chroma_phase_error = strtof(val, NULL);
        else if (strcmp(arg, "--chroma-phase-noise") == 0 || strcmp(arg, "--chroma_phase_noise_intensity") == 0) eff.chroma_phase_noise_intensity = strtof(val, NULL);
        else if (strcmp(arg, "--chroma-delay-horiz") == 0 || strcmp(arg, "--chroma_delay_horizontal") == 0) eff.chroma_delay_horizontal = strtof(val, NULL);
        else if (strcmp(arg, "--chroma-delay-vert") == 0 || strcmp(arg, "--chroma_delay_vertical") == 0) eff.chroma_delay_vertical = atoi(val);
        else if (strcmp(arg, "--vhs-settings") == 0 || strcmp(arg, "--vhs_settings") == 0) eff.vhs_settings_enabled = atoi(val) != 0;
        else if (strcmp(arg, "--vhs-tape-speed") == 0 || strcmp(arg, "--vhs_tape_speed") == 0) eff.vhs_tape_speed = (VHSTapeSpeed)atoi(val);
        else if (strcmp(arg, "--vhs-chroma-loss") == 0 || strcmp(arg, "--vhs_chroma_loss") == 0) eff.vhs_chroma_loss = strtof(val, NULL);
        else if (strcmp(arg, "--vhs-sharpen") == 0 || strcmp(arg, "--vhs_sharpen_enabled") == 0) eff.vhs_sharpen_enabled = atoi(val) != 0;
        else if (strcmp(arg, "--vhs-sharpen-intensity") == 0 || strcmp(arg, "--vhs_sharpen") == 0) eff.vhs_sharpen_intensity = strtof(val, NULL);
        else if (strcmp(arg, "--vhs-sharpen-frequency") == 0 || strcmp(arg, "--vhs_sharpen_frequency") == 0) eff.vhs_sharpen_frequency = strtof(val, NULL);
        else if (strcmp(arg, "--vhs-edge-wave") == 0 || strcmp(arg, "--vhs_edge_wave_enabled") == 0) eff.vhs_edge_wave_enabled = atoi(val) != 0;
        else if (strcmp(arg, "--vhs-edge-wave-intensity") == 0 || strcmp(arg, "--vhs_edge_wave") == 0) eff.vhs_edge_wave_intensity = strtof(val, NULL);
        else if (strcmp(arg, "--vhs-edge-wave-speed") == 0 || strcmp(arg, "--vhs_edge_wave_speed") == 0) eff.vhs_edge_wave_speed = strtof(val, NULL);
        else if (strcmp(arg, "--vhs-edge-wave-frequency") == 0 || strcmp(arg, "--vhs_edge_wave_frequency") == 0) eff.vhs_edge_wave_frequency = strtof(val, NULL);
        else if (strcmp(arg, "--vhs-edge-wave-detail") == 0 || strcmp(arg, "--vhs_edge_wave_detail") == 0) eff.vhs_edge_wave_detail = atoi(val);
        else if (strcmp(arg, "--vhs-chroma-vert-blend") == 0 || strcmp(arg, "--vhs_chroma_vert_blend") == 0) eff.chroma_vert_blend = atoi(val) != 0;
        else if (strcmp(arg, "--chroma-lowpass-out") == 0 || strcmp(arg, "--chroma_lowpass_out") == 0) eff.chroma_lowpass_out = (ChromaLowpass)atoi(val);
        else if (strcmp(arg, "--scale-settings") == 0 || strcmp(arg, "--scale_settings") == 0) eff.scale_enabled = atoi(val) != 0;
        else if (strcmp(arg, "--bandwidth-scale") == 0 || strcmp(arg, "--bandwidth_scale") == 0) eff.horizontal_scale = strtof(val, NULL);
        else if (strcmp(arg, "--vertical-scale") == 0 || strcmp(arg, "--vertical_scale") == 0) eff.vertical_scale = strtof(val, NULL);
        else if (strcmp(arg, "--scale-with-video-size") == 0 || strcmp(arg, "--scale_with_video_size") == 0) eff.scale_with_video_size = atoi(val) != 0;
        else {
            fprintf(stderr, "ntsc_vhs: unknown option '%s'\n", arg);
            return 2;
        }
    }

    if (width == 0 || height == 0) {
        fprintf(stderr, "ntsc_vhs: --width and --height must be > 0\n");
        return 2;
    }
    if (!vp_bottom_set || vp_bottom > height) vp_bottom = height;
    if (vp_top >= vp_bottom) {
        vp_top = 0;
        vp_bottom = height;
    }
    size_t vp_h = vp_bottom - vp_top;

#ifdef _OPENMP
    if (num_threads > 0) omp_set_num_threads(num_threads);
#else
    (void)num_threads;
#endif

    size_t frame_bytes = width * height * 3;
    size_t plane_elems = width * vp_h;
    if (plane_elems < width * 2) plane_elems = width * 2;

    uint8_t *frame_buf = (uint8_t *)malloc(frame_bytes);
    float *buf_y = (float *)malloc(plane_elems * sizeof(float));
    float *buf_i = (float *)malloc(plane_elems * sizeof(float));
    float *buf_q = (float *)malloc(plane_elems * sizeof(float));
    float *buf_scratch = (float *)malloc(plane_elems * sizeof(float));

    if (!frame_buf || !buf_y || !buf_i || !buf_q || !buf_scratch) {
        fprintf(stderr, "ntsc_vhs: out of memory allocating buffers for %zux%zu\n", width, height);
        free(frame_buf); free(buf_y); free(buf_i); free(buf_q); free(buf_scratch);
        return 1;
    }

    size_t frame_idx = 0;
    uint8_t *vp_ptr = frame_buf + vp_top * width * 3;
    while (read_exact(stdin, frame_buf, frame_bytes)) {
        process_viewport_rgb24(&eff, vp_ptr, width, vp_h, frame_offset + frame_idx,
                               buf_y, buf_i, buf_q, buf_scratch);
        if (!write_exact(stdout, frame_buf, frame_bytes)) {
            break;
        }
        frame_idx++;
    }

    free(frame_buf);
    free(buf_y);
    free(buf_i);
    free(buf_q);
    free(buf_scratch);
    return 0;
}
