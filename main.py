#!/usr/bin/env python3
"""
Trade Bot - 米国株・日本株 セクター資金流入戦略
使い方: python main.py [--top-sectors N] [--top-stocks N]
"""
import argparse
import sys

from strategy.sector_scanner import scan_sectors
from strategy.stock_screener import screen_sector_stocks
from strategy.signal_generator import generate_signals
from report.reporter import print_sector_report, print_signal_report, print_strategy_summary


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Trade Bot: セクター資金流入戦略")
    parser.add_argument("--top-sectors", type=int, default=3, help="スキャンするセクター数 (default: 3)")
    parser.add_argument("--top-stocks", type=int, default=10, help="表示する銘柄数 (default: 10)")
    parser.add_argument("--min-sector-score", type=int, default=30, help="セクタースコア下限 (default: 30)")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    print("\n=== Trade Bot 起動 ===")
    print(f"設定: セクターTOP{args.top_sectors} / 銘柄TOP{args.top_stocks} / セクタースコア下限{args.min_sector_score}")

    # Step 1: セクタースキャン
    print("\n[1/4] セクター資金流入スキャン中...")
    sectors = scan_sectors()
    if not sectors:
        print("エラー: セクターデータ取得失敗")
        sys.exit(1)

    print_sector_report(sectors, top_n=args.top_sectors + 2)

    # Step 2: 注目セクター抽出
    hot_sectors = [s for s in sectors if s["score"] >= args.min_sector_score][:args.top_sectors]
    if not hot_sectors:
        print(f"\n注目セクターなし (スコア{args.min_sector_score}以上のセクターが見つかりません)")
        sys.exit(0)

    hot_etfs = [s["etf"] for s in hot_sectors]
    sector_labels = ", ".join(s["name"] + "(" + s["etf"] + ")" for s in hot_sectors)
    print(f"\n[2/4] 注目セクター: {sector_labels}")

    # Step 3: 個別銘柄スクリーニング
    print("\n[3/4] 銘柄スクリーニング中...")
    screened = screen_sector_stocks(hot_etfs, top_n=5)
    total_screened = sum(len(v) for v in screened.values())
    print(f"  通過銘柄: {total_screened}銘柄")

    # Step 4: シグナル生成
    print("\n[4/4] シグナル生成中 (日本株ラグ分析含む)...")
    us_signals, jp_signals = generate_signals(screened, hot_sectors)

    # レポート出力
    print_signal_report(us_signals, jp_signals, top_n=args.top_stocks)
    print_strategy_summary(sectors, us_signals, jp_signals)


if __name__ == "__main__":
    main()
