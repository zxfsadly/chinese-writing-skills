#!/usr/bin/env python3
"""Report prose-pattern signals for Chinese web-fiction review.

The report locates passages worth rereading. It does not classify authorship,
score literary quality, or provide targets for mechanical rewriting.
"""

from __future__ import annotations

import argparse
import codecs
import json
import re
import statistics
import sys
from collections import Counter
from pathlib import Path
from typing import Iterable


SUPPORTED_SUFFIXES = {".txt", ".md"}
PATTERNS = {
    "不是…而是/是": re.compile(r"不是[^\n。！？!?]{0,32}(?:而是|是)"),
    "没有立刻…而是": re.compile(r"没有立刻[^\n。！？!?]{0,32}而是"),
    "第一反应不是": re.compile(r"第一反应不是"),
    "他知道/明白/意识到": re.compile(r"(?:他|她|它)(?:知道|明白|意识到)"),
    "这意味着": re.compile(r"这意味着"),
    "真正的问题": re.compile(r"真正的问题"),
    "至少": re.compile(r"至少"),
    "忽然/突然": re.compile(r"(?:忽然|突然)"),
    "于是/因此/随后": re.compile(r"(?:于是|因此|随后)"),
}
LEAD_TRIM_RE = re.compile(
    r"^[\s\u3000‘’“”\"'《》〈〉【】\[\]（）()—…·，。！？!?：:；;、]+"
)
SENTENCE_SPLIT_RE = re.compile(r"(?<=[。！？!?])")
BOM_ENCODINGS = (
    (codecs.BOM_UTF32_LE, "utf-32-le"),
    (codecs.BOM_UTF32_BE, "utf-32-be"),
    (codecs.BOM_UTF8, "utf-8-sig"),
    (codecs.BOM_UTF16_LE, "utf-16-le"),
    (codecs.BOM_UTF16_BE, "utf-16-be"),
)


def configure_utf8_streams() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors="backslashreplace")


def reject_abnormal_nuls(text: str, path: Path) -> None:
    nul_count = text.count("\x00")
    if nul_count and nul_count / max(len(text), 1) >= 0.001:
        raise UnicodeError(f"检测到异常NUL字符：{path}")


def read_text(path: Path) -> str:
    data = path.read_bytes()
    for bom, encoding in BOM_ENCODINGS:
        if data.startswith(bom):
            text = data.decode(encoding).removeprefix("\ufeff")
            reject_abnormal_nuls(text, path)
            return text

    for encoding in ("utf-8", "gb18030"):
        try:
            text = data.decode(encoding)
        except UnicodeDecodeError:
            continue
        reject_abnormal_nuls(text, path)
        return text
    raise UnicodeError(f"无法识别文本编码：{path}")


def collect_files(inputs: Iterable[str]) -> list[Path]:
    files: list[Path] = []
    for raw in inputs:
        path = Path(raw).expanduser()
        if path.is_file() and path.suffix.lower() in SUPPORTED_SUFFIXES:
            files.append(path.resolve())
        elif path.is_dir():
            files.extend(
                item.resolve()
                for item in path.rglob("*")
                if item.is_file() and item.suffix.lower() in SUPPORTED_SUFFIXES
            )
    return sorted(set(files), key=lambda item: str(item).casefold())


def clean_length(value: str) -> int:
    return len(re.sub(r"\s+", "", value))


def normalize_text(value: str) -> str:
    return value.replace("\r\n", "\n").replace("\r", "\n")


def split_paragraphs(text: str) -> list[str]:
    """Support both blank-line and one-paragraph-per-line TXT layouts."""
    lines = [line.strip() for line in text.split("\n")]
    nonempty_lines = [line for line in lines if line]
    blocks = [part.strip() for part in re.split(r"\n\s*\n+", text) if part.strip()]

    if len(blocks) <= 1 and len(nonempty_lines) > 1:
        return nonempty_lines
    if len(blocks) < max(2, len(nonempty_lines) // 3):
        return nonempty_lines
    return blocks


def paragraph_lead(paragraph: str, width: int = 4) -> str:
    cleaned = LEAD_TRIM_RE.sub("", paragraph)
    cleaned = re.sub(r"\s+", "", cleaned)
    return cleaned[:width]


def split_sentences(text: str) -> list[str]:
    sentences: list[str] = []
    for part in SENTENCE_SPLIT_RE.split(text):
        cleaned = re.sub(r"\s+", "", part).strip()
        if cleaned:
            sentences.append(cleaned)
    return sentences


def longest_run(values: list[bool]) -> int:
    longest = 0
    current = 0
    for value in values:
        if value:
            current += 1
            longest = max(longest, current)
        else:
            current = 0
    return longest


def repeated_items(
    values: Iterable[str], minimum: int, top: int
) -> list[dict[str, object]]:
    counts = Counter(value for value in values if value)
    return [
        {"text": value, "count": count}
        for value, count in counts.most_common()
        if count >= minimum
    ][:top]


def analyze(path: Path, top: int) -> dict[str, object]:
    text = normalize_text(read_text(path))
    paragraphs = split_paragraphs(text)
    paragraph_lengths = [clean_length(part) for part in paragraphs]
    paragraph_count = len(paragraphs)
    short_12_flags = [length <= 12 for length in paragraph_lengths]
    short_20_flags = [length <= 20 for length in paragraph_lengths]
    sentences = split_sentences(text)
    short_sentences = [
        sentence for sentence in sentences if 4 <= clean_length(sentence) <= 24
    ]

    return {
        "file": str(path),
        "characters_no_whitespace": clean_length(text),
        "paragraphs": paragraph_count,
        "median_paragraph_length": (
            statistics.median(paragraph_lengths) if paragraph_lengths else 0
        ),
        "paragraphs_le_12_ratio": (
            round(sum(short_12_flags) / paragraph_count, 4) if paragraph_count else 0
        ),
        "paragraphs_le_20_ratio": (
            round(sum(short_20_flags) / paragraph_count, 4) if paragraph_count else 0
        ),
        "longest_le_20_paragraph_run": longest_run(short_20_flags),
        "repeated_paragraph_leads": repeated_items(
            (paragraph_lead(part) for part in paragraphs), minimum=3, top=top
        ),
        "repeated_short_sentences": repeated_items(
            short_sentences, minimum=3, top=top
        ),
        "pattern_counts": {
            name: len(pattern.findall(text)) for name, pattern in PATTERNS.items()
        },
    }


def format_percent(value: float) -> str:
    return f"{value * 100:.1f}%"


def print_repeated(label: str, items: object) -> None:
    values = list(items) if isinstance(items, list) else []
    if values:
        print(
            f"  {label}: "
            + "，".join(f"{item['text']}×{item['count']}" for item in values)
        )
    else:
        print(f"  {label}: 无")


def print_human(
    results: list[dict[str, object]], errors: list[dict[str, str]]
) -> None:
    for result in results:
        print(f"\n{result['file']}")
        print(
            "  字符数(不含空白): {characters_no_whitespace}  段落: {paragraphs}  "
            "段长中位数: {median_paragraph_length}".format(**result)
        )
        print(
            "  短段占比: <=12字 {short12}  <=20字 {short20}  "
            "最长连续<=20字段: {run}".format(
                short12=format_percent(float(result["paragraphs_le_12_ratio"])),
                short20=format_percent(float(result["paragraphs_le_20_ratio"])),
                run=result["longest_le_20_paragraph_run"],
            )
        )
        print_repeated("重复段首", result["repeated_paragraph_leads"])
        print_repeated("重复短句", result["repeated_short_sentences"])
        counts = result["pattern_counts"]
        found = [f"{name}×{count}" for name, count in counts.items() if count]
        print("  模板复查词: " + ("，".join(found) if found else "无"))

    if errors:
        print("\n读取失败：", file=sys.stderr)
        for error in errors:
            print(f"  {error['file']}: {error['error']}", file=sys.stderr)

    print(
        "\n说明：以上数字只用于定位复查位置，不判断作者身份、文本质量，"
        "也不要求机械降低频次。"
    )


def main() -> int:
    configure_utf8_streams()
    parser = argparse.ArgumentParser(
        description="统计中文网文的短段、连续短段、重复段首、重复短句与常见模板。"
    )
    parser.add_argument("inputs", nargs="+", help="TXT/MD文件或目录")
    parser.add_argument(
        "--top", type=int, default=6, help="每个文件显示的重复项数量"
    )
    parser.add_argument("--json", action="store_true", help="输出JSON")
    args = parser.parse_args()

    files = collect_files(args.inputs)
    if not files:
        parser.error("没有找到可读取的TXT或MD文件")

    results: list[dict[str, object]] = []
    errors: list[dict[str, str]] = []
    for path in files:
        try:
            results.append(analyze(path, max(args.top, 1)))
        except (OSError, UnicodeError) as exc:
            errors.append({"file": str(path), "error": str(exc)})

    if args.json:
        print(
            json.dumps(
                {"results": results, "errors": errors},
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        print_human(results, errors)
    return 0 if results else 1


if __name__ == "__main__":
    raise SystemExit(main())
