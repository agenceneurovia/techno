# techno — production musicale ORLOV

Repo de travail pour la production de morceaux (artiste **ORLOV**) via **Suno**, avec
outillage d'analyse audio local. Projet perso, hors modèle bi-univers.

## Contenu
- **`CLAUDE.md`** — brief complet du rôle producteur/compositeur : directions esthétiques,
  fiches genre, structures, protocole de composition, conventions de prompt Suno, réglages
  panneau, workflow d'analyse/mastering, et workflow de **décorticage de référence**.
- **`.claude/skills/studio/`** — skill local **Studio** : séparation de stems (Demucs) +
  transcription MIDI (basic-pitch ONNX) + découpe de MIDI. Voir son `SKILL.md`.
- **`references/`** — morceaux de référence à décortiquer (audio gitignoré).
- **`tracks/`** — morceaux en cours (audio gitignoré).
- **`masters/`** — versions masterisées (audio gitignoré).

## Installer le skill Studio
**Python 3.12 via `uv` obligatoire** (pas 3.14). Depuis la racine du repo :
```
cd .claude/skills/studio
uv venv --python 3.12 .venv
uv pip install --python .venv/Scripts/python.exe -r scripts/requirements.txt
uv pip install --python .venv/Scripts/python.exe --no-deps basic-pitch
```

## Usage rapide
```
# découper un MIDI en pistes (+ batterie éclatée)
.venv/Scripts/python scripts/midi_split.py mon.mid sortie/

# stems + transcription MIDI d'un morceau
.venv/Scripts/python scripts/studio.py audio morceau.wav sortie/ --cpu
```

> Note : audio (`*.wav/*.mp3/…`) et venv sont **hors-git** (`.gitignore`). Les MIDI et
> notes d'analyse, eux, sont versionnés.
