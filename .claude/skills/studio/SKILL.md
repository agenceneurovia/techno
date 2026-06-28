---
name: studio
description: >-
  Boîte à outils de production audio locale pour ORLOV. Sépare un morceau en
  stems (Demucs : drums/bass/other/vocals) puis transcrit chaque stem en MIDI
  (basic-pitch, backend ONNX), et découpe un MIDI en un fichier par
  instrument/pièce (batterie éclatée par élément). Use quand l'utilisateur veut
  "séparer les stems", "transcrire en MIDI", "extraire la basse/voix/accords
  d'un morceau", "découper un MIDI", "relever une partition depuis l'audio".
---

# Studio — séparation de stems + transcription MIDI

Outillage **local, hors-ligne** (aucune API). Deux modes.

## Pré-requis & installation
**Python 3.12 obligatoire** (pas 3.14 : torch/demucs/basic-pitch n'ont pas tous des
wheels cp314, et basic-pitch épingle `tensorflow<2.15.1` sans wheel >=cp312).
On utilise `uv` pour un Python 3.12 managé, et on installe basic-pitch en `--no-deps`
(backend ONNX, sans TensorFlow) :
```
cd .claude/skills/studio        # depuis la racine du repo techno
uv venv --python 3.12 .venv
uv pip install --python .venv/Scripts/python.exe -r scripts/requirements.txt
uv pip install --python .venv/Scripts/python.exe --no-deps basic-pitch
```
- ffmpeg : embarqué via `imageio-ffmpeg` (exposé automatiquement par les scripts ;
  pas besoin de l'avoir dans le PATH système).
- L'audio est chargé/écrit via `soundfile` (les scripts contournent `torchaudio.load`,
  qui exige `torchcodec` en torchaudio ≥ 2.11).

## Mode `split` — découper un MIDI (aucun modèle requis)
```
.venv/Scripts/python scripts/midi_split.py ENTREE.mid SORTIE_DIR [--drums]
```
- Sans `--drums` : 1 `.mid` par piste/instrument (numérotés), **tempo & métrique préservés**.
  Toute piste sur le canal 10 (drums GM) est aussi éclatée par élément dans `SORTIE_DIR/drums_split/`.
- Avec `--drums` : traite l'entrée comme une batterie et éclate **chaque hauteur** en un
  fichier (Kick/Snare/Hat… via la nomenclature General MIDI).

## Mode `audio` — stems + transcription
```
.venv/Scripts/python scripts/studio.py audio ENTREE.wav SORTIE_DIR [--cpu]
```
Produit :
```
SORTIE_DIR/
  stems/      drums.wav  bass.wav  other.wav  vocals.wav     (Demucs htdemucs)
  midi/       drums.mid  bass.mid  other.mid  vocals.mid     (basic-pitch ONNX)
  midi/drums_split/   un .mid par élément de batterie
```
- `--cpu` force le calcul sur CPU (sinon GPU si dispo).
- Le **1er run télécharge les modèles** Demucs (~80 Mo) et basic-pitch (ONNX).

## Limites connues
- basic-pitch est un transcripteur **de hauteur** : excellent pour basse/voix/lignes
  monophoniques, correct pour `other` (polyphonie), **médiocre pour `drums`**
  (percussions non tonales) — le `drums.mid` sert surtout au découpage rythmique.
- Transcription d'un mix = jamais note-à-note parfait. Toujours vérifier à l'oreille
  dans un DAW / MuseScore.
