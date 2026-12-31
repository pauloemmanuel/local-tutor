"""Which models run on this Mac, and how much memory they may use. The only place that decides it.

TUTOR_SIZE=large, full or small forces a size. Without it: large from 24 GB of memory, full from 16 GB, small below.
TUTOR_MODEL changes only the teacher, with the limits of the size and without a lighter teacher to fall back to.

Avoiding swap is more important than a better model. A call needs a teacher, a transcriber and a voice, and it starts only
if all of them, at their peak, leave RESERVE_GB free. If they do not fit, after our own idle models left:
1. a lighter teacher (9B, then 4B, then 2B; the 2B only if it is already on the disk, nobody downloads it for this);
2. the light voice instead of the expressive one, which is only an extra;
3. the teacher alone: the student can type;
4. nothing: the server answers 409 and says how much is missing and which app to close.
"""

import os
from dataclasses import dataclass, replace

import psutil

EAR = "facebook/wav2vec2-lv-60-espeak-cv-ft"
LIGHT = "mlx-community/Kokoro-82M-bf16"
EXPRESSIVE = "mlx-community/chatterbox-turbo-4bit"
# Chatterbox takes the tokenizer of its reference voice from another repo. Kokoro only uses its own.
TOKENIZER = "mlx-community/S3TokenizerV2"
# The light transcriber in every size. The other one keeps 1.1 GB more: "mlx-community/whisper-large-v3-turbo", 1.6
# Not whisper-large-v3-turbo-4bit: the same weights, but in a file name that mlx-whisper 0.4.3 does not read.
TRANSCRIBER, TRANSCRIBER_GB = "mlx-community/whisper-large-v3-turbo-q4", 0.46
# Sizes of the repos on Hugging Face, asked to its API on 2026-12-31.
DOWNLOAD_GB = {EAR: 1.264, LIGHT: 0.389, EXPRESSIVE: 0.417, TOKENIZER: 0.495,
               "mlx-community/Qwen3.5-9B-MLX-4bit": 5.977, "mlx-community/Qwen3.5-4B-MLX-4bit": 3.061,
               "mlx-community/Qwen3.5-2B-MLX-4bit": 1.749,
               "mlx-community/whisper-large-v3-turbo": 1.614, "mlx-community/whisper-large-v3-turbo-q4": 0.464}
# What each model keeps in memory, in GB. "voice" is the light one, "expressive" comes on top of it.
KEEPS_GB = {"transcriber": TRANSCRIBER_GB, "ear": 1.3, "voice": 0.35, "expressive": 1.0}
# The memory that the process uses when only one of these works, over what the models keep.
WORK_GB = 0.5  # estimate
EXPRESSIVE_WORK_GB = 0.75  # measured: its peak is 1.7
# Tokens of the prompt that the teacher reads at once. Fewer need less memory at the peak and more time.
# 2048 is the default of mlx-lm. To compare: TUTOR_PREFILL=512 ./start.sh
PREFILL_STEP = int(os.environ.get("TUTOR_PREFILL") or 2048)


@dataclass(frozen=True)
class Teacher:
    label: str
    repo: str
    keeps: float  # GB in memory
    base_gb: float  # Python, its libraries and buffers, once for the whole process
    # One thread runs all the models, so only one works at a time: a call needs this once, over what the models keep
    # (conversation and cache of the teacher, sound of the transcriber, peak of the light voice).
    work_gb: float
    cache_mb: int  # memory that MLX keeps between answers


@dataclass(frozen=True)
class Size:
    name: str
    teachers: tuple  # the best first, all downloaded
    expressive: bool  # the expressive voice may be used
    ear_alone: bool  # the ear never stays in memory beside another model
    note: str = ""


# Measured as the footprint of the process on a 24 GB Mac.
# mlx-lm never reads the vision part of the files, so the text weights are 4.7, 2.2 and 1.0; the rest is buffers.
# 9B alone: 5.5, with a peak of 6.66, and 0.3 of it is Python with its libraries.
BIG = Teacher("9B", "mlx-community/Qwen3.5-9B-MLX-4bit", 5.2, 1.1, 1.2, 256)
# A call: 4.96, with a peak of 6.18.
MIDDLE = Teacher("4B", "mlx-community/Qwen3.5-4B-MLX-4bit", 3.0, 1.1, 1.3, 256)
# A call: up to 2.7 in total. An older measure, without the details: the split is an estimate.
LITTLE = Teacher("2B", "mlx-community/Qwen3.5-2B-MLX-4bit", 1.6, 0.15, 0.15, 128)

SIZES = {
    "large": Size("large", (BIG, MIDDLE), expressive=True, ear_alone=False),
    "full": Size("full", (MIDDLE,), expressive=True, ear_alone=False),
    # The ear, only for pronunciation,
    # takes the place of the others instead of joining them.
    "small": Size("small", (LITTLE,), expressive=False, ear_alone=True, note="Not tested on a real 8 GB Mac."),
}


def choose(memory_gb, asked=""):
    """``(size, why)``."""
    if asked:
        if asked not in SIZES:
            raise SystemExit(f'TUTOR_SIZE is "{asked}", but it can only be "large", "full" or "small". Remove it to let the tutor choose.')
        return SIZES[asked], f"you asked for it with TUTOR_SIZE={asked}"
    if memory_gb < 16:
        return SIZES["small"], "this Mac has less than 16 GB"
    if memory_gb < 24:
        return SIZES["full"], "this Mac has 16 GB or more"
    return SIZES["large"], "this Mac has 24 GB or more"


def reserve(memory_gb):
    """GB that stay free for macOS and the other apps: a tenth of the Mac, 1 at least.

    Part of what monitor.available() counts is file cache, also of apps that are open: without some of it the Mac gets slow.
    Measured on 24 GB: swap grew by 1 GB when the 4B loaded with 6.3 "available" in psutil, which counted memory of other apps.
    """
    return max(1.0, memory_gb / 10)


def repos(size, teachers):
    """What this size needs to download."""
    return (EAR, TRANSCRIBER, *(t.repo for t in teachers), LIGHT) + ((EXPRESSIVE, TOKENIZER) if size.expressive else ())


def summary():
    """What the first start says before it downloads."""
    wanted = repos(current, TEACHERS)
    total = sum(DOWNLOAD_GB.get(r, 0) for r in wanted)
    extra = "".join(f" plus {r}" for r in wanted if r not in DOWNLOAD_GB)
    others = " or ".join(f"TUTOR_SIZE={name}" for name in SIZES if name != current.name)
    lighter = f" with a lighter teacher ({TEACHERS[-1].label}) for when memory is short," if len(TEACHERS) > 1 else ""
    add = "" if SPARE is None else "\nTo also have the lightest teacher (2B, 1.7 GB) for when memory is very short, start once with TUTOR_SIZE=small."
    return (f"This Mac has {MEMORY_GB:.0f} GB of memory. Models: {current.name} size, because {why}.{' ' * bool(current.note)}{current.note}\n"
            f"All the models together: {total:.1f} GB{extra},{lighter} downloaded only once. To change: {others} before ./start.sh{add}")


MEMORY_GB = psutil.virtual_memory().total / 1024 ** 3
RESERVE_GB = reserve(MEMORY_GB)
current, why = choose(MEMORY_GB, os.environ.get("TUTOR_SIZE", "").strip().lower())
_own = os.environ.get("TUTOR_MODEL")
TEACHERS = (replace(current.teachers[0], label=_own.split("/")[-1], repo=_own),) if _own else current.teachers
# The last step for the bigger sizes, used only if it is on the disk.
SPARE = None if _own or LITTLE in TEACHERS else LITTLE
