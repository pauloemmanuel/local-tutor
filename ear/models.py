"""Which models run on this Mac, and how much memory they ask for. The only place that decides it.

TUTOR_SIZE=full or TUTOR_SIZE=small forces a size. Without it, a Mac with less than 16 GB gets the small models.
TUTOR_MODEL changes only the teacher; the limits stay those of the size.
"""

import os
from dataclasses import dataclass, field

import psutil

EAR = "facebook/wav2vec2-lv-60-espeak-cv-ft"
LIGHT = "mlx-community/Kokoro-82M-bf16"
EXPRESSIVE = "mlx-community/chatterbox-turbo-4bit"
# Chatterbox takes the tokenizer of its reference voice from another repo. Kokoro only uses its own.
TOKENIZER = "mlx-community/S3TokenizerV2"
# Sizes of the repos on Hugging Face, asked to its API on 2026-12-31.
DOWNLOAD_GB = {EAR: 1.264, LIGHT: 0.389, EXPRESSIVE: 0.417, TOKENIZER: 0.495,
               "mlx-community/Qwen3.5-4B-MLX-4bit": 3.061, "mlx-community/whisper-large-v3-turbo": 1.614,
               "mlx-community/Qwen3.5-2B-MLX-4bit": 1.749, "mlx-community/whisper-large-v3-turbo-q4": 0.464}


@dataclass(frozen=True)
class Size:
    name: str
    teacher: str
    transcriber: str
    needs: dict  # GB free before loading
    call: dict  # GB free before loading in a call, with the teacher already there
    cache_mb: int  # memory that MLX keeps between answers
    expressive: bool  # the expressive voice may be used
    ear_alone: bool  # the ear never stays in memory beside another model
    note: str = field(default="")


SIZES = {
    # Free memory asked before loading: more than the real size on purpose. With less than this, macOS makes room by
    # writing other apps to the SSD (measured: 2 GB of swap for the teacher with 5 GB free and a build running). Measured
    # sizes in GB: teacher 3 (+1.5: with 4.2 free and the other models loaded, swap still grew by 1 GB), transcriber 1.6
    # (+0.9 for its work), light voice 0.33 with a peak well under 1. Our own idle models leave before a new one is
    # refused, so the margins can be small.
    # In a call with the teacher already loaded, the others only need their real size: a call that cannot hear or speak is
    # worse. The risk: with about 5 GB free almost nothing is left, so macOS can write around 1 GB of other apps to the SSD.
    "full": Size("full", "mlx-community/Qwen3.5-4B-MLX-4bit", "mlx-community/whisper-large-v3-turbo",
                 needs={"teacher": 4.5, "transcriber": 2.5, "ear": 2.5, "voice": 1.0}, call={"transcriber": 1.6, "voice": 0.35},
                 cache_mb=256, expressive=True, ear_alone=False),
    # The size of the files plus some work. Measured on a 24 GB Mac: teacher, transcriber and light voice used up to 2.7 GB in a call. Teacher 1.75 (+0.55), transcriber 0.46 (+0.45),
    # ear 1.3 (+0.5). A call keeps about 2.6. macOS alone uses about half of 8 GB, so the margins are thin and the ear
    # (1.3, only for pronunciation) takes the place of the others instead of joining them.
    # Not whisper-large-v3-turbo-4bit: the same weights, but in a file name that mlx-whisper 0.4.3 does not read.
    "small": Size("small", "mlx-community/Qwen3.5-2B-MLX-4bit", "mlx-community/whisper-large-v3-turbo-q4",
                  needs={"teacher": 2.3, "transcriber": 0.9, "ear": 1.8, "voice": 0.8}, call={"transcriber": 0.5, "voice": 0.35},
                  cache_mb=128, expressive=False, ear_alone=True, note="Not tested on a real 8 GB Mac."),
}


def choose(memory_gb, asked=""):
    """``(size, why)``."""
    if asked:
        if asked not in SIZES:
            raise SystemExit(f'TUTOR_SIZE is "{asked}", but it can only be "full" or "small". Remove it to let the tutor choose.')
        return SIZES[asked], f"you asked for it with TUTOR_SIZE={asked}"
    if memory_gb < 16:
        return SIZES["small"], "this Mac has less than 16 GB"
    return SIZES["full"], "this Mac has 16 GB or more"


def repos(size, teacher):
    """What this size needs to download."""
    return (EAR, size.transcriber, teacher, LIGHT) + ((EXPRESSIVE, TOKENIZER) if size.expressive else ())


def summary():
    """What the first start says before it downloads."""
    wanted = repos(current, TEACHER)
    total = sum(DOWNLOAD_GB.get(r, 0) for r in wanted)
    extra = "".join(f" plus {r}" for r in wanted if r not in DOWNLOAD_GB)
    other = "small" if current.name == "full" else "full"
    return (f"This Mac has {MEMORY_GB:.0f} GB of memory. Models: {current.name} size, because {why}.{' ' * bool(current.note)}{current.note}\n"
            f"All the models together: {total:.1f} GB{extra}, downloaded only once. To change: TUTOR_SIZE={other} ./start.sh")


MEMORY_GB = psutil.virtual_memory().total / 1024 ** 3
current, why = choose(MEMORY_GB, os.environ.get("TUTOR_SIZE", "").strip().lower())
TEACHER = os.environ.get("TUTOR_MODEL") or current.teacher
