from datetime import date
from tabulate import tabulate
from strategy.sector_scanner import scan_sectors
from strategy.signal_generator import Signal


SEPARATOR = "=" * 70


def _fmt_pct(val: float) -> str:
    if val != val:  # nan
        return "N/A"
    return f"{val:.1f}%"


def _fmt_score(score: int) -> str:
    stars = "★" * (score // 20) + "☆" * (5 - score // 20)
    return f"{score:3d} {stars}"


def print_sector_report(sectors: list[dict], top_n: int = 5) -> None:
    print(f"\n{SEPARATOR}")
    print(f"  セクター資金流入ランキング ({date.today()})")
    print(SEPARATOR)

    rows = []
    for s in sectors[:top_n]:
        rows.append([
            s["etf"],
            s["name"],
            _fmt_score(s["score"]),
            f"{s['volume_ratio']:.2f}x" if s["volume_ratio"] == s["volume_ratio"] else "N/A",
            f"{s['rs']:.2f}" if s["rs"] == s["rs"] else "N/A",
            "↑" if s["rs_trend"] else "→",
            f"{s['rsi']:.0f}" if s["rsi"] == s["rsi"] else "N/A",
            ", ".join(s["reasons"][:2]),
        ])

    print(tabulate(
        rows,
        headers=["ETF", "セクター", "スコア", "出来高比", "RS", "RSトレンド", "RSI", "主要因"],
        tablefmt="rounded_outline",
    ))


def print_signal_report(us_signals: list[Signal], jp_signals: list[Signal], top_n: int = 10) -> None:
    print(f"\n{SEPARATOR}")
    print(f"  米国株 買いシグナル TOP{top_n} (1〜2週間ホライズン)")
    print(SEPARATOR)

    us_rows = []
    for sig in us_signals[:top_n]:
        rr = f"+{(sig.target/sig.entry_price - 1)*100:.1f}% / -{(1 - sig.stop_loss/sig.entry_price)*100:.1f}%"
        us_rows.append([
            sig.ticker,
            sig.subsector,
            f"${sig.entry_price:,.2f}",
            f"${sig.stop_loss:,.2f}",
            f"${sig.target:,.2f}",
            rr,
            _fmt_score(sig.score),
            ", ".join(sig.reasons[:2]),
        ])

    if us_rows:
        print(tabulate(
            us_rows,
            headers=["銘柄", "サブセクター", "現在値", "損切", "目標", "損益比", "スコア", "主要因"],
            tablefmt="rounded_outline",
        ))
    else:
        print("  シグナルなし")

    print(f"\n{SEPARATOR}")
    print(f"  日本株 買いシグナル (米国株ラグ連動)")
    print(SEPARATOR)

    jp_rows = []
    for sig in jp_signals[:top_n]:
        rr = f"+{(sig.target/sig.entry_price - 1)*100:.1f}% / -{(1 - sig.stop_loss/sig.entry_price)*100:.1f}%"
        jp_rows.append([
            sig.ticker,
            sig.triggered_by,
            f"¥{sig.entry_price:,.0f}",
            f"¥{sig.stop_loss:,.0f}",
            f"¥{sig.target:,.0f}",
            rr,
            _fmt_score(sig.score),
            ", ".join(sig.reasons[:2]),
        ])

    if jp_rows:
        print(tabulate(
            jp_rows,
            headers=["銘柄", "米国トリガー", "現在値", "損切", "目標", "損益比", "スコア", "主要因"],
            tablefmt="rounded_outline",
        ))
    else:
        print("  シグナルなし")


def print_strategy_summary(top_sectors: list[dict], us_signals: list[Signal], jp_signals: list[Signal]) -> None:
    print(f"\n{SEPARATOR}")
    print("  戦略サマリー")
    print(SEPARATOR)
    hot = [s for s in top_sectors if s["score"] >= 50]
    print(f"  資金流入セクター数  : {len(hot)}件 (スコア50+)")
    print(f"  米国株シグナル数    : {len(us_signals)}件")
    print(f"  日本株シグナル数    : {len(jp_signals)}件")
    if top_sectors:
        best = top_sectors[0]
        print(f"  最注目セクター      : {best['name']} ({best['etf']}) スコア{best['score']}")
    if us_signals:
        print(f"  米国株トップ候補    : {us_signals[0].ticker} ({us_signals[0].subsector})")
    if jp_signals:
        print(f"  日本株トップ候補    : {jp_signals[0].ticker} (米{jp_signals[0].triggered_by}連動)")
    print(f"\n  ※ 本レポートは情報提供目的です。投資判断はご自身の責任で行ってください。")
    print(SEPARATOR)
