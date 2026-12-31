"""Master 21 studio-grade CC0 space combat SFX WAVs (44.1 kHz, 16-bit mono PCM)
from downloaded OpenGameArt / Kenney CC0 packs using ffmpeg."""

from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT / "build" / "downloads" / "sfx_extracted"
OUT = ROOT / "build" / "audio"


def src(rel: str) -> str:
    p = EXT / rel
    if not p.is_file():
        raise FileNotFoundError(f"Missing CC0 audio source: {p}")
    return str(p)


def build_single(name: str, rel: str, filters: str = "", trim_end: float | None = None):
    out = OUT / f"{name}.wav"
    af_parts = []
    if trim_end is not None:
        af_parts.append(f"atrim=0:{trim_end:.3f}")
        af_parts.append(f"afade=t=out:st={max(0.0, trim_end - 0.08):.3f}:d=0.08")
    if filters:
        af_parts.append(filters)
    af_parts.append("loudnorm=I=-15:TP=-1.0:LRA=9")
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", src(rel),
        "-af", ",".join(af_parts),
        "-ar", "44100", "-ac", "1", "-c:a", "pcm_s16le",
        str(out),
    ]
    subprocess.run(cmd, check=True)
    print(f"Wrote {out.name} ({out.stat().st_size // 1024} KB)")


def build_layered(name: str, inputs: list[tuple[str, str]], mix_filter: str = ""):
    out = OUT / f"{name}.wav"
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]
    for rel, _ in inputs:
        cmd.extend(["-i", src(rel)])
    parts = []
    labels = []
    for idx, (_, flt) in enumerate(inputs):
        lbl = f"a{idx}"
        parts.append(f"[{idx}:a]{flt}[{lbl}]")
        labels.append(f"[{lbl}]")
    amix = f"{''.join(labels)}amix=inputs={len(inputs)}:duration=longest:normalize=0"
    if mix_filter:
        amix += f",{mix_filter}"
    amix += ",loudnorm=I=-14:TP=-0.8:LRA=9[out]"
    parts.append(amix)
    cmd.extend([
        "-filter_complex", ";".join(parts),
        "-map", "[out]",
        "-ar", "44100", "-ac", "1", "-c:a", "pcm_s16le",
        str(out),
    ])
    subprocess.run(cmd, check=True)
    print(f"Wrote {out.name} ({out.stat().st_size // 1024} KB) [layered]")


def main():
    OUT.mkdir(parents=True, exist_ok=True)

    # Punchy, layered space-cannon weapon fire (replaced pure sine sweeps!)
    build_layered("SFX_Cannon", [
        ("SpaceSFX1/SpaceSFX1/laser1.ogg", "atrim=0:0.30,volume=0.95"),
        ("sci-fi-sfx/shoot_01.ogg", "atrim=0:0.24,volume=0.55,asetrate=44100*0.88,aresample=44100"),
    ], "equalizer=f=240:t=q:w=1.2:g=4,equalizer=f=3200:t=q:w=1.4:g=3")

    build_layered("SFX_Pulse", [
        ("SpaceSFX1/SpaceSFX1/laser4.ogg", "atrim=0:0.26,volume=0.90"),
        ("sci-fi-sfx/shoot_02.ogg", "volume=0.50"),
    ], "equalizer=f=1800:t=q:w=1.2:g=3")

    build_layered("SFX_PlasmaFire", [
        ("SpaceSFX1/SpaceSFX1/laser2.ogg", "atrim=0:0.42,volume=0.95"),
        ("SpaceSFX1/SpaceSFX1/laser6.ogg", "atrim=0:0.28,volume=0.45,asetrate=44100*0.82,aresample=44100"),
    ], "equalizer=f=200:t=q:w=1.0:g=5,equalizer=f=2600:t=q:w=1.2:g=3")

    build_layered("SFX_Ion", [
        ("25-CC0-bang-sfx/cannon_01.ogg", "atrim=0:0.55,afade=t=out:st=0.42:d=0.13,volume=0.80"),
        ("SpaceSFX1/SpaceSFX1/laser5.ogg", "volume=0.85,asetrate=44100*0.76,aresample=44100"),
    ], "equalizer=f=140:t=q:w=1.0:g=6")

    build_layered("SFX_SalvoFire", [
        ("25-CC0-bang-sfx/cannon_02.ogg", "atrim=0:0.75,afade=t=out:st=0.58:d=0.17,volume=0.85"),
        ("SpaceSFX1/SpaceSFX1/laser3.ogg", "volume=0.75,asetrate=44100*0.72,aresample=44100"),
    ], "equalizer=f=110:t=q:w=0.9:g=6")

    build_layered("SFX_Seeker", [
        ("Digital_SFX_Set/laser5.mp3", "atrim=0:0.65,afade=t=out:st=0.50:d=0.15,volume=0.70"),
        ("sci-fi-sfx/shoot_01.ogg", "volume=0.55,asetrate=44100*1.12,aresample=44100"),
    ])

    build_layered("SFX_Rocket", [
        ("sci-fi-sfx/rocket_01.ogg", "atrim=0:1.10,afade=t=out:st=0.90:d=0.20,volume=0.95"),
        ("25-CC0-bang-sfx/shot_01.ogg", "atrim=0:0.35,volume=0.55"),
    ], "equalizer=f=160:t=q:w=1.0:g=5")

    # Massive cinematic explosions with layered low-end crack & boom
    build_layered("SFX_Explosion", [
        ("SpaceSFX1/SpaceSFX1/explosion5.ogg", "atrim=0:1.55,afade=t=out:st=1.25:d=0.30,volume=0.95"),
        ("25-CC0-bang-sfx/bang_01.ogg", "atrim=0:1.0,volume=0.65"),
    ], "equalizer=f=90:t=q:w=0.8:g=7")

    build_layered("SFX_Detonation", [
        ("sci-fi-sfx/explosion_01.ogg", "atrim=0:1.70,afade=t=out:st=1.35:d=0.35,volume=0.95"),
        ("SpaceSFX1/SpaceSFX1/explosion1.ogg", "volume=0.65,asetrate=44100*0.80,aresample=44100"),
        ("25-CC0-bang-sfx/bang_05.ogg", "volume=0.55"),
    ], "equalizer=f=80:t=q:w=0.8:g=8")

    # Shields, hull crunches, interceptions
    build_layered("SFX_ShieldHit", [
        ("space_shield_sounds/space shield sounds - 2.wav", "atrim=0:0.42,afade=t=out:st=0.30:d=0.12,volume=0.95"),
        ("Digital_SFX_Set/zap1.mp3", "atrim=0:0.22,volume=0.35"),
    ])

    build_layered("SFX_HullHit", [
        ("100-CC0-SFX_0/metal_02.ogg", "volume=0.85,asetrate=44100*0.78,aresample=44100"),
        ("100-CC0-SFX_0/hit_01.ogg", "volume=0.90"),
    ], "equalizer=f=180:t=q:w=1.0:g=5")

    build_layered("SFX_Intercept", [
        ("SpaceSFX1/SpaceSFX1/explosion2.ogg", "atrim=0:0.36,afade=t=out:st=0.24:d=0.12,volume=0.80"),
        ("Digital_SFX_Set/zap2.mp3", "atrim=0:0.20,volume=0.50"),
    ])

    # Warp / hyperspace arrivals
    build_single("SFX_WarpIn", "sci-fi-sfx/teleport_02.ogg",
                 filters="equalizer=f=140:t=q:w=1.0:g=4", trim_end=1.45)

    build_layered("SFX_Rift", [
        ("SpaceSFX1/SpaceSFX1/warpout.ogg", "atrim=0:1.65,afade=t=out:st=1.25:d=0.40,volume=0.90"),
        ("sci-fi-sfx/teleport_01.ogg", "volume=0.55"),
    ], "equalizer=f=110:t=q:w=0.9:g=5")

    # Crisp tactical UI, boost, pickup, alert, victory
    build_single("SFX_TargetLock", "Digital_SFX_Set/phaseJump2.mp3", trim_end=0.28)
    build_single("SFX_WeaponSwitch", "100-CC0-SFX_0/switch_01.ogg",
                 filters="asetrate=44100*1.18,aresample=44100", trim_end=0.18)
    build_single("SFX_Pickup", "Digital_SFX_Set/powerUp8.mp3", trim_end=0.48)

    build_layered("SFX_Boost", [
        ("sci-fi-sfx/rocket_01.ogg", "atrim=0:0.65,afade=t=in:st=0:d=0.04,afade=t=out:st=0.42:d=0.23,volume=0.70,asetrate=44100*1.18,aresample=44100"),
        ("Digital_SFX_Set/phaserUp3.mp3", "atrim=0:0.42,volume=0.55"),
    ])

    build_single("SFX_WaveAlert", "SpaceSFX1/SpaceSFX1/message1.ogg", trim_end=0.80)

    build_layered("SFX_Victory", [
        ("Digital_SFX_Set/powerUp3.mp3", "volume=0.85"),
        ("Digital_SFX_Set/threeTone1.mp3", "volume=0.65"),
    ])

    # Seamless subtle deep-space ambience bed (gentle low-passed atmospheric hum)
    out_amb = OUT / "SFX_AmbientSpace.wav"
    cmd_amb = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-stream_loop", "1", "-i", src("sci-fi-sfx/loop_ambient_01.ogg"),
        "-af", "atrim=0:12.0,lowpass=f=480,highpass=f=32,afade=t=in:st=0:d=0.6,afade=t=out:st=11.4:d=0.6,loudnorm=I=-26:TP=-4.0:LRA=6",
        "-ar", "44100", "-ac", "1", "-c:a", "pcm_s16le",
        str(out_amb),
    ]
    subprocess.run(cmd_amb, check=True)
    print(f"Wrote {out_amb.name} ({out_amb.stat().st_size // 1024} KB) [looping bed]")
    print("All 21 mastered CC0 SFX WAVs ready!")


if __name__ == "__main__":
    main()
