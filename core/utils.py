from enum import IntEnum


class SendMode(IntEnum):
    """Song send modes."""

    NATIVE_CARD = 1
    ARK_CARD = 2
    RECORD_LINK = 3
    RECORD_LOCAL = 4
    FILE_LINK = 5
    FILE_LOCAL = 6
    TEXT = 7
    MP3_LINK = 8
    MP3_LOCAL = 9


# Mode alias map.
MODE_MAP_CN: dict[str, SendMode] = {
    "原生卡片": SendMode.NATIVE_CARD,
    "卡片": SendMode.NATIVE_CARD,
    "native_card": SendMode.NATIVE_CARD,
    "card": SendMode.NATIVE_CARD,
    "签名卡片": SendMode.ARK_CARD,
    "ark_card": SendMode.ARK_CARD,
    "ark": SendMode.ARK_CARD,
    "语音链接": SendMode.RECORD_LINK,
    "record_link": SendMode.RECORD_LINK,
    "语音": SendMode.RECORD_LOCAL,
    "本地语音": SendMode.RECORD_LOCAL,
    "record": SendMode.RECORD_LOCAL,
    "record_local": SendMode.RECORD_LOCAL,
    "文件链接": SendMode.FILE_LINK,
    "file_link": SendMode.FILE_LINK,
    "文件": SendMode.FILE_LOCAL,
    "本地文件": SendMode.FILE_LOCAL,
    "file": SendMode.FILE_LOCAL,
    "file_local": SendMode.FILE_LOCAL,
    "文本": SendMode.TEXT,
    "text": SendMode.TEXT,
    "mp3链接": SendMode.MP3_LINK,
    "mp3_link": SendMode.MP3_LINK,
    "mp3文件链接": SendMode.MP3_LINK,
    "本地mp3": SendMode.MP3_LOCAL,
    "mp3": SendMode.MP3_LOCAL,
    "mp3_local": SendMode.MP3_LOCAL,
    "本地mp3文件": SendMode.MP3_LOCAL,
}

MODE_KEY_MAP: dict[SendMode, str] = {
    SendMode.NATIVE_CARD: "native_card",
    SendMode.ARK_CARD: "ark_card",
    SendMode.RECORD_LINK: "record_link",
    SendMode.RECORD_LOCAL: "record_local",
    SendMode.FILE_LINK: "file_link",
    SendMode.FILE_LOCAL: "file_local",
    SendMode.TEXT: "text",
    SendMode.MP3_LINK: "mp3_link",
    SendMode.MP3_LOCAL: "mp3_local",
}

ALL_SEND_MODES: tuple[str, ...] = tuple(MODE_KEY_MAP.values())
"""Every send mode key understood by the sender."""

SEND_MODE_ALIASES: dict[str, tuple[str, ...]] = {
    "mp3": ("mp3_local", "mp3_link"),
    "mp3file": ("mp3_local",),
    "mp3文件": ("mp3_local",),
    "mp3链接": ("mp3_link",),
    "voice": ("record_local", "record_link"),
    "语音": ("record_local", "record_link"),
    "语音条": ("record_local", "record_link"),
    "record": ("record_local", "record_link"),
    "audio": ("record_local", "record_link"),
    "card": ("native_card", "ark_card"),
    "卡片": ("native_card", "ark_card"),
    "file": ("file_local", "file_link"),
    "文件": ("file_local", "file_link"),
}
"""Friendly LLM/user facing names expanded into ordered send mode chains."""


def normalize_mode_key(value: str) -> str:
    """Reduce a configured or user supplied mode label to its key.

    Args:
        value: Mode label such as ``record_local(本地语音)`` or ``mp3``.

    Returns:
        The bare mode key, or an empty string when nothing remains.
    """
    return (value or "").split("(", 1)[0].strip().lower()


def resolve_send_modes(spec: str) -> list[str]:
    """Expand a single mode name or alias into an ordered send mode chain.

    Args:
        spec: Mode key, Chinese label, or alias such as ``mp3``/``语音``.

    Returns:
        Known mode keys in attempt order. Unknown input yields an empty list.
    """
    spec = normalize_mode_key(spec)
    if not spec:
        return []
    if spec in ALL_SEND_MODES:
        return [spec]
    alias = SEND_MODE_ALIASES.get(spec) or SEND_MODE_ALIASES.get(spec.replace(" ", ""))
    if alias:
        return list(alias)
    mode = MODE_MAP_CN.get(spec)
    if mode is not None:
        key = MODE_KEY_MAP[mode]
        return list(SEND_MODE_ALIASES.get(key, (key,)))
    return []


NUMERIC_MODE_MAP: dict[int, tuple[str, ...]] = {
    1: ("native_card",),
    2: ("ark_card",),
    3: ("record_link",),
    4: ("record_local", "record_link"),
    5: ("file_link",),
    6: ("file_local", "file_link"),
    7: ("text",),
    8: ("mp3_link",),
    9: ("mp3_local", "mp3_link"),
}
"""Numeric shortcuts accepted in chat input."""

MODE_HELP = (
    "可用模式：原生卡片/签名卡片/语音/语音链接/本地语音/文件/文件链接/本地文件/"
    "mp3/本地mp3/mp3链接/文本，可用逗号或加号组合（如 mp3,语音）；"
    "也可用 1/2/3/4/5/6/7/8/9"
)


def parse_mode_spec(spec: str) -> tuple[list[str], list[str]]:
    """Expand a combined mode specification into ordered send mode keys.

    Args:
        spec: Text such as ``mp3``, ``语音``, ``mp3,voice`` or ``8+4``.

    Returns:
        Known mode keys in attempt order and the unrecognized tokens.
    """
    modes: list[str] = []
    unknown: list[str] = []
    normalized = (
        (spec or "").replace("+", ",").replace("，", ",").replace("、", ",").strip()
    )
    for token in (part.strip() for part in normalized.split(",")):
        if not token:
            continue
        if token.isdigit():
            resolved = list(NUMERIC_MODE_MAP.get(int(token), ()))
        else:
            resolved = resolve_send_modes(token)
        if not resolved:
            unknown.append(token)
            continue
        modes.extend(mode for mode in resolved if mode not in modes)
    return modes, unknown


def parse_user_input(arg: str) -> tuple[int, list[str] | None, str | None]:
    """Parse the selected song input format.

    Args:
        arg: Raw user input after the song name, such as ``1 mp3,语音``.

    Returns:
        A tuple containing the selected index, the chosen send modes, and an
        optional parsing error message.
    """
    parts = arg.split()
    index = 0
    if parts and parts[0].isdigit():
        index = int(parts[0])
        parts = parts[1:]
    if not parts:
        return index, None, None

    modes, unknown = parse_mode_spec(" ".join(parts).replace(" ", ","))
    if unknown:
        return 0, None, f"未知模式「{unknown[0]}」，{MODE_HELP}"
    return index, modes or None, None
