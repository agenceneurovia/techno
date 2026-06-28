#!/usr/bin/env python
"""Studio — séparation de stems (Demucs) + transcription MIDI (basic-pitch ONNX).
Usage:
    python studio.py audio ENTREE.wav SORTIE_DIR [--cpu]
"""
import os, sys, argparse, subprocess, shutil, tempfile

# Windows : basic-pitch imprime des emojis -> éviter le crash cp1252.
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
STEMS = ("drums", "bass", "other", "vocals")

def expose_ffmpeg():
    """Rend `ffmpeg` disponible dans le PATH via le binaire portable imageio-ffmpeg."""
    try:
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
        d = os.path.join(tempfile.gettempdir(), "studio_ffmpeg")
        os.makedirs(d, exist_ok=True)
        target = os.path.join(d, "ffmpeg.exe" if os.name == "nt" else "ffmpeg")
        if not os.path.exists(target):
            shutil.copy(exe, target)
        os.environ["PATH"] = d + os.pathsep + os.environ.get("PATH", "")
        return target
    except Exception as e:
        print(f"[warn] ffmpeg portable indisponible: {e}")
        return None

def separate(inp, outdir, cpu):
    """Sépare en stems via l'API Python de Demucs (I/O par soundfile,
    pour contourner torchaudio.load qui exige torchcodec en 2.11+)."""
    import torch, numpy as np, soundfile as sf
    from demucs.pretrained import get_model
    from demucs.apply import apply_model
    device = "cpu" if cpu else ("cuda" if torch.cuda.is_available() else "cpu")
    print(f">> Demucs htdemucs sur {device}")
    model = get_model("htdemucs"); model.to(device); model.eval()
    sr_model = model.samplerate
    wav, sr = sf.read(inp, always_2d=True)        # (n, ch)
    wav = wav.T.astype("float32")                  # (ch, n)
    if wav.shape[0] == 1:
        wav = np.repeat(wav, 2, 0)
    elif wav.shape[0] > 2:
        wav = wav[:2]
    if sr != sr_model:
        import scipy.signal as sps
        g = np.gcd(sr_model, sr)
        wav = sps.resample_poly(wav, sr_model // g, sr // g, axis=1).astype("float32")
    x = torch.from_numpy(wav)
    ref = x.mean(0)
    x = (x - ref.mean()) / (ref.std() + 1e-8)
    with torch.no_grad():
        out = apply_model(model, x[None], device=device, progress=True,
                          split=True, overlap=0.25)[0]
    out = out * ref.std() + ref.mean()
    stems_dir = os.path.join(outdir, "stems"); os.makedirs(stems_dir, exist_ok=True)
    found = []
    for name, source in zip(model.sources, out):
        dst = os.path.join(stems_dir, name + ".wav")
        sf.write(dst, source.cpu().numpy().T, sr_model, subtype="PCM_16")
        found.append((name, dst))
    return found

def transcribe(stems, outdir):
    midi_dir = os.path.join(outdir, "midi"); os.makedirs(midi_dir, exist_ok=True)
    from basic_pitch.inference import predict_and_save
    from basic_pitch import ICASSP_2022_MODEL_PATH
    print(f"[basic-pitch] modèle: {ICASSP_2022_MODEL_PATH}")
    made = []
    for name, wav in stems:
        print(f">> transcription {name} -> MIDI")
        produced = os.path.join(midi_dir,
                                os.path.splitext(os.path.basename(wav))[0] + "_basic_pitch.mid")
        target = os.path.join(midi_dir, name + ".mid")
        for stale in (produced, target):   # idempotence : basic-pitch refuse d'écraser
            if os.path.exists(stale):
                os.remove(stale)
        predict_and_save([wav], midi_dir,
                         save_midi=True, sonify_midi=False,
                         save_model_outputs=False, save_notes=False,
                         model_or_model_path=ICASSP_2022_MODEL_PATH)
        if os.path.exists(produced):
            os.replace(produced, target); made.append((name, target))
    return midi_dir, made

def split_drums(midi_dir):
    drums = os.path.join(midi_dir, "drums.mid")
    if not os.path.exists(drums):
        return
    out = os.path.join(midi_dir, "drums_split")
    print(">> découpage drums par pièce")
    subprocess.run([PY, os.path.join(HERE, "midi_split.py"), drums, out, "--drums"], check=True)

def cmd_audio(a):
    if not os.path.isfile(a.input):
        sys.exit(f"ERREUR: fichier introuvable: {a.input}")
    os.makedirs(a.output, exist_ok=True)
    expose_ffmpeg()
    stems = separate(a.input, a.output, a.cpu)
    if not stems:
        sys.exit("ERREUR: aucun stem produit par Demucs")
    print(f"stems: {[s for s,_ in stems]}")
    midi_dir, made = transcribe(stems, a.output)
    print(f"midi: {[n for n,_ in made]}")
    split_drums(midi_dir)
    print("DONE")

def main():
    ap = argparse.ArgumentParser(description="Studio — stems + transcription MIDI")
    sub = ap.add_subparsers(dest="mode", required=True)
    pa = sub.add_parser("audio", help="séparer en stems puis transcrire en MIDI")
    pa.add_argument("input"); pa.add_argument("output")
    pa.add_argument("--cpu", action="store_true", help="forcer le CPU")
    pa.set_defaults(func=cmd_audio)
    a = ap.parse_args()
    a.func(a)

if __name__ == "__main__":
    main()
