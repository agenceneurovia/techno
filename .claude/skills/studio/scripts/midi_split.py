#!/usr/bin/env python
"""Découpe un MIDI en un fichier par piste/instrument (tempo préservé).
Les pistes batterie (canal 10 GM) sont éclatées par élément.
Usage:
    python midi_split.py ENTREE.mid SORTIE_DIR [--drums]
"""
import os, sys, argparse
import mido

DRUM_GM = {
    35: "AcousticBassDrum", 36: "Kick", 37: "SideStick", 38: "Snare", 39: "Clap",
    40: "ElecSnare", 41: "LowFloorTom", 42: "ClosedHat", 43: "HighFloorTom",
    44: "PedalHat", 45: "LowTom", 46: "OpenHat", 47: "LowMidTom", 48: "HiMidTom",
    49: "Crash", 50: "HighTom", 51: "Ride", 52: "ChinaCymbal", 53: "RideBell",
    54: "Tambourine", 55: "Splash", 56: "Cowbell", 57: "Crash2", 59: "Ride2",
    60: "HiBongo", 61: "LowBongo", 62: "MuteHiConga", 63: "OpenHiConga",
    64: "LowConga", 65: "HiTimbale", 66: "LowTimbale", 67: "HiAgogo",
    68: "LowAgogo", 69: "Cabasa", 70: "Maracas", 75: "Claves",
    76: "HiWoodblock", 77: "LowWoodblock",
}

def safe(s):
    return "".join(c if (c.isalnum() or c in "-_") else "_" for c in (s or "")).strip("_") or "x"

def global_meta(mid):
    """Liste (temps_absolu, message) des meta tempo/métrique/tonalité, toutes pistes."""
    metas = []
    for tr in mid.tracks:
        t = 0
        for msg in tr:
            t += msg.time
            if msg.is_meta and msg.type in ("set_tempo", "time_signature", "key_signature"):
                metas.append((t, msg.copy()))
    metas.sort(key=lambda x: x[0])
    return metas

def has_notes(tr):
    return any(m.type == "note_on" and m.velocity > 0 for m in tr)

def is_drum_track(tr):
    return any(getattr(m, "channel", None) == 9 for m in tr if m.type in ("note_on", "note_off"))

def write_from_abs(path, ticks, events):
    """events = liste (temps_absolu, message) ; écrit un MIDI mono-piste."""
    out = mido.MidiFile(ticks_per_beat=ticks)
    tr = mido.MidiTrack(); out.tracks.append(tr)
    events = sorted(events, key=lambda x: x[0])
    last = 0
    for t, msg in events:
        m = msg.copy(); m.time = int(t - last); last = t
        tr.append(m)
    tr.append(mido.MetaMessage("end_of_track", time=0))
    out.save(path)

def track_abs(tr):
    out = []; t = 0
    for msg in tr:
        t += msg.time
        out.append((t, msg))
    return out

def split_track_per_pitch(tr, mid, outdir):
    os.makedirs(outdir, exist_ok=True)
    metas = global_meta(mid)
    pitches = sorted({m.note for m in tr if m.type in ("note_on", "note_off")})
    made = []
    for p in pitches:
        ev = [(t, m) for t, m in track_abs(tr) if m.type in ("note_on", "note_off") and m.note == p]
        if not ev:
            continue
        name = DRUM_GM.get(p, f"note{p}")
        path = os.path.join(outdir, f"{p:03d}_{name}.mid")
        write_from_abs(path, mid.ticks_per_beat, metas + ev)
        made.append(path)
    return made

def split_by_track(mid, outdir):
    os.makedirs(outdir, exist_ok=True)
    metas = global_meta(mid)
    made = []; idx = 0
    for tr in mid.tracks:
        if not has_notes(tr):
            continue
        idx += 1
        name = next((m.name for m in tr if m.is_meta and m.type == "track_name"), f"track{idx}")
        ev = [(t, m) for t, m in track_abs(tr) if not (m.is_meta and m.type == "end_of_track")]
        path = os.path.join(outdir, f"{idx:02d}_{safe(name)}.mid")
        write_from_abs(path, mid.ticks_per_beat, metas + ev)
        made.append(path)
        if is_drum_track(tr):
            made += split_track_per_pitch(tr, mid, os.path.join(outdir, "drums_split"))
    return made

def main():
    ap = argparse.ArgumentParser(description="Découpe un MIDI par instrument/pièce.")
    ap.add_argument("input")
    ap.add_argument("outdir")
    ap.add_argument("--drums", action="store_true",
                    help="traite l'entrée comme une batterie : éclate chaque hauteur")
    a = ap.parse_args()
    if not os.path.isfile(a.input):
        sys.exit(f"ERREUR: fichier introuvable: {a.input}")
    os.makedirs(a.outdir, exist_ok=True)
    mid = mido.MidiFile(a.input)
    if a.drums:
        made = []
        for tr in mid.tracks:
            if has_notes(tr):
                made += split_track_per_pitch(tr, mid, a.outdir)
    else:
        made = split_by_track(mid, a.outdir)
    print(f"ticks_per_beat={mid.ticks_per_beat}  pistes_source={len(mid.tracks)}")
    print(f"{len(made)} fichier(s) écrit(s) dans {a.outdir}:")
    for p in made:
        print("  -", os.path.relpath(p, a.outdir))

if __name__ == "__main__":
    main()
