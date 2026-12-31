// Bake the expanding fire and debris cloud into a compact 8x8 flipbook.
// c++ -O3 -std=c++17 tools/bake_explosion.cpp -o build/bake_explosion
// build/bake_explosion | ffmpeg -f rawvideo -pix_fmt rgba -s 4096x4096 -i - -frames:v 1 build/textures/T_BlastVolume.png
#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <thread>
#include <vector>

namespace {
struct Vec {
    float x,y,z;
    Vec operator+(Vec v) const { return {x+v.x,y+v.y,z+v.z}; }
    Vec operator-(Vec v) const { return {x-v.x,y-v.y,z-v.z}; }
    Vec operator*(float s) const { return {x*s,y*s,z*s}; }
    float squared() const { return x*x+y*y+z*z; }
};

float saturate(float x) { return std::clamp(x,0.f,1.f); }
float mix(float a,float b,float t) { return a+(b-a)*t; }
float smooth(float x) { return x*x*(3-2*x); }
float ramp(float a,float b,float x) { return smooth(saturate((x-a)/(b-a))); }

float field[64][64][64];

void init_noise() {
    uint32_t state = 0x1829ab5u;
    for (auto& plane : field) for (auto& row : plane) for (float& cell : row) {
        state = 1664525u * state + 1013904223u;
        cell = float(state >> 8) * (2.f / 16777216.f) - 1.f;
    }
}

float noise(Vec p) {
    int a = int(std::floor(p.x)), b = int(std::floor(p.y)), c = int(std::floor(p.z));
    float x = smooth(p.x-a), y = smooth(p.y-b), z = smooth(p.z-c);
    auto row = [&](int j, int k) {
        const float* cells = field[k & 63][j & 63];
        return mix(cells[a & 63], cells[(a+1) & 63], x);
    };
    return mix(mix(row(b,c),row(b+1,c),y), mix(row(b,c+1),row(b+1,c+1),y), z);
}

// A warped, advected density field. The different octave directions break
// the alignment of the noise grid, especially at the silhouette.
float turbulence(Vec p) {
    float sum = 0;
    float gain = .53f;
    for (int octave = 0; octave < 5; ++octave) {
        sum += gain * noise(p);
        p = Vec{.8f*p.y-.6f*p.z, -.8f*p.x+.36f*p.y+.48f*p.z,
                .6f*p.x+.48f*p.y+.64f*p.z} * 2.13f + Vec{8.3f,3.8f,7.1f};
        gain *= .57f;
    }
    return sum;
}

struct Lobe {
    Vec position;
    float invRadius2;
};

struct Volume {
    float age, expansion, cooling, thinning;
    std::array<Lobe,23> lobes;

    explicit Volume(float t) : age(t), expansion(.165f+.78f*(1.f-std::exp(-5.4f*t))),
        cooling(ramp(.025f,.84f,t)), thinning(1.f-ramp(.39f,1.f,t)) {
        const float blow = .61f + .39f*(1.f-std::exp(-7*t));
        for (int i=0;i<22;++i) {
            float a = i * 2.399963f;
            float b = .82f*std::sin(i*4.52f+.8f);
            float distance = (.42f+.18f*std::sin(i*17.1f) + .1f*age)*blow;
            float radius = (.285f+.079f*std::sin(i*2.83f+.63f))*(1.12f-.22f*age);
            Vec dir{std::cos(a),std::sin(a),b};
            lobes[i] = {dir * (distance / std::sqrt(dir.squared())), 1.f/(radius*radius)};
        }
        lobes.back() = {{0,0,.03f},4.18f};
    }

    Vec march(float x, float y, float& opacity) const {
        constexpr float step = .032f;
        Vec emitted{};
        opacity = 0;
        x /= expansion;
        y /= expansion;
        const float r2 = x*x + y*y;
        if (r2 > 1.07f) return {};
        const float extent = std::sqrt(1.07f-r2);
        // Keep sub-step jitter spatially stable between exposures.
        const float jitter = .5f+.42f*noise({76*x,76*y,18});
        const float stretch = 1+age*.64f;
        float transmittance = 1;
        for (float z=-extent+jitter*step; z<extent && transmittance>.01f; z+=step) {
            const Vec p{x,y,z};
            float d = 100;
            for (const auto& lobe : lobes) {
                d = std::min(d, (p-lobe.position).squared()*lobe.invRadius2);
            }
            if (d>2.42f) continue;
            const Vec q = p*(2.9f*stretch) + Vec{0,-1.34f*age,2.1f*age};
            const Vec warp{noise(q),noise(q+Vec{0,6,9}),noise(q+Vec{4,8,-2})};
            const Vec advected = p*(4.1f*stretch) + warp*.73f + Vec{0,-age*1.6f,age*2.5f};
            const float curl = turbulence(advected);
            const float folds = turbulence(advected*2.72f+Vec{7.1f,4.7f,9.1f});
            const float radius = std::sqrt(p.squared());
            const float billow = 1.f-std::sqrt(d) + curl*.97f + folds*.38f;
            const float density = ramp(-.02f,.36f,billow) * ramp(1.03f,.81f,radius);
            if (density < .001f) continue;
            const float heat = saturate(.80f - .54f*radius + .50f*billow + .57f*folds
                                       + .32f*warp.z - .89f*cooling - .25f*age);
            const float fire = ramp(.1f,.94f,heat);
            const float front = ramp(-.25f, .52f, -.3f*x-.58f*y-.7f*z+.23f*warp.x);
            const float scatter = .011f + .061f*front*(.57f+.43f*folds) + .061f*fire;
            // Smoke becomes optically thicker as the plasma cools. Integrate
            // radiance and extinction front-to-back, storing premultiplied RGB.
            const float alpha = 1.f-std::exp(-step*density*thinning*(13.f+13.f*(1-fire)));
            const float weight = transmittance*alpha;
            const float red = 4.65f*fire*fire;
            const float orange = red*(.045f + .53f*fire*fire);
            const float blue = orange*(.02f + .31f*fire*fire*fire);
            emitted = emitted + Vec{scatter*.78f + red,scatter*.86f + orange,scatter+blue} * weight;
            transmittance *= (1-alpha);
        }
        opacity = 1-transmittance;
        return emitted;
    }
};

uint8_t channel(float x) {
    return static_cast<uint8_t>(255.f*saturate(x) + .5f);
}
} // namespace

int main(int argc, char** argv) {
    const int size = argc > 1 ? std::atoi(argv[1]) : 512;
    if (size < 32 || size > 512) return 1;
    const int side = 8*size;
    std::vector<uint8_t> pixels(4*side*side);
    init_noise();
    std::atomic<int> next{0};
    auto worker = [&]() {
        for (int i=next++; i<64; i=next++) {
            const Volume explosion(i / 63.f);
            for (int y=0;y<size;++y) for (int x=0;x<size;++x) {
                float a;
                Vec rgb = explosion.march((x+.5f)*2/size-1, (y+.5f)*2/size-1,a);
                int dst = 4*(((i/8)*size+y)*side + (i%8)*size + x);
                pixels[dst] = channel(std::sqrt(rgb.x/5));
                pixels[dst+1] = channel(std::sqrt(rgb.y/5));
                pixels[dst+2] = channel(std::sqrt(rgb.z/5));
                pixels[dst+3] = channel(a);
            }
        }
    };
    std::vector<std::thread> threads;
    const int count = std::clamp(int(std::thread::hardware_concurrency())-2,1,16);
    for (int i=0;i<count;++i) threads.emplace_back(worker);
    for (auto& thread : threads) thread.join();
    return std::fwrite(pixels.data(),1,pixels.size(),stdout) == pixels.size() ? 0 : 1;
}
