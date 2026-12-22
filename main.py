import argparse
from collections import defaultdict
from dataclasses import dataclass
import re


@dataclass(frozen=True)
class Interval:
    start: int
    end: int


@dataclass(frozen=True)
class Period:
    start: int
    end: int
    strength: int


def clock(text: str) -> int:
    match = re.fullmatch(r"([0-9]{2}):([0-9]{2})", text)
    if match:
        hours, minutes = map(int, match.groups())
        if hours < 24 and minutes < 60 or hours == 24 and minutes == 0:
            return hours * 60 + minutes
    raise argparse.ArgumentTypeError("ожидается время от 00:00 до 24:00")


def interval(text: str) -> Interval:
    first, separator, last = text.partition("-")
    if not separator:
        raise argparse.ArgumentTypeError("формат интервала — ЧЧ:ММ-ЧЧ:ММ")
    start, end = clock(first), clock(last)
    if start >= end:
        raise argparse.ArgumentTypeError("конец интервала должен быть позже начала")
    return Interval(start, end)


def strength(text: str) -> int:
    try:
        result = int(text)
    except ValueError as error:
        raise argparse.ArgumentTypeError("сила завесы должна быть целым числом") from error
    if not 1 <= result <= 1_000_000:
        raise argparse.ArgumentTypeError("допустимая сила — от 1 до 1000000")
    return result


def veil(text: str) -> tuple[Interval, int]:
    times, separator, value = text.partition("@")
    if not separator:
        raise argparse.ArgumentTypeError("формат завесы — ЧЧ:ММ-ЧЧ:ММ@сила")
    return interval(times), strength(value)


def coverage(window: Interval, veils: list[tuple[Interval, int]]) -> list[Period]:
    changes: dict[int, int] = defaultdict(int)
    for span, power in veils:
        start, end = max(window.start, span.start), min(window.end, span.end)
        if start < end:
            changes[start] += power
            changes[end] -= power

    power = changes.get(window.start, 0)
    previous = window.start
    periods = []
    for instant in sorted(changes):
        if not window.start < instant < window.end or changes[instant] == 0:
            continue
        periods.append(Period(previous, instant, power))
        power += changes[instant]
        previous = instant
    periods.append(Period(previous, window.end, power))
    return periods


def show_time(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Магическая битва — расписание завес.")
    parser.add_argument("--window", required=True, type=interval, help="период проверки")
    parser.add_argument("--required", required=True, type=strength, help="минимальная суммарная сила")
    parser.add_argument("--veil", action="append", type=veil, default=[], metavar="НАЧАЛО-КОНЕЦ@СИЛА")
    args = parser.parse_args()
    if len(args.veil) > 1000:
        parser.error("допустимо до 1000 завес")

    periods = coverage(args.window, args.veil)
    covered = 0
    longest = 0
    streak = 0
    for item in periods:
        duration = item.end - item.start
        protected = item.strength >= args.required
        covered += duration if protected else 0
        streak = streak + duration if protected else 0
        longest = max(longest, streak)
        label = "защита есть" if protected else "недостаточно"
        print(f"{show_time(item.start)}–{show_time(item.end)} — сила {item.strength}, {label}.")

    total = args.window.end - args.window.start
    print(f"Покрытие — {covered} из {total} мин. ({covered / total:.1%}).")
    print(f"Самый длинный непрерывный период защиты — {longest} мин.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
