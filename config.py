# Sector ETFs (US) and their names
SECTOR_ETFS = {
    "XLK": "テクノロジー",
    "XLI": "資本財・サービス",
    "XLE": "エネルギー",
    "XLF": "金融",
    "XLV": "ヘルスケア",
    "XLY": "一般消費財",
    "XLB": "素材",
    "XLC": "通信サービス",
    "XLP": "生活必需品",
    "XLRE": "不動産",
    "XLU": "公益事業",
}

# Sub-sector breakdown: sector ETF -> subsectors -> stocks
SECTOR_STOCKS: dict[str, dict[str, list[str]]] = {
    "XLK": {
        "半導体製造装置": ["AMAT", "LRCX", "KLAC", "ASML", "TER", "ONTO", "ACMR"],
        "半導体設計(Fabless)": ["NVDA", "AMD", "AVGO", "QCOM", "MRVL"],
        "半導体製造(Foundry)": ["TSM", "INTC", "GFS"],
        "EDA・IP": ["SNPS", "CDNS", "ANSS"],
    },
    "XLI": {
        "産業用ロボット・自動化": ["ROK", "EMR", "HON", "PH", "AME"],
        "試験・計測装置": ["A", "KEYS", "TRMB"],
        "精密機械": ["ITW", "DOV", "IR"],
    },
    "XLV": {
        "医療機器・装置": ["ISRG", "ABT", "MDT", "EW", "BSX", "SYK", "TFX"],
        "診断・検査装置": ["DHR", "BIO", "ILMN", "HOLX"],
    },
    "XLB": {
        "半導体材料": ["EMN", "FMC"],
        "特殊化学品": ["PPG", "SHW", "ECL"],
    },
    "XLE": {
        "エネルギー設備・サービス": ["SLB", "HAL", "BKR"],
        "上流開発": ["XOM", "CVX", "COP"],
    },
    "XLY": {
        "EV・次世代自動車": ["TSLA", "RIVN", "LCID"],
        "自動車部品": ["APTV", "LEA", "BWA"],
    },
}

# US stock -> correlated Japan stocks (ticker.T format for yfinance)
US_TO_JP_MAP: dict[str, list[str]] = {
    # Semiconductor equipment
    "AMAT": ["8035.T", "6146.T", "6920.T"],   # Tokyo Electron, Disco, Lasertec
    "LRCX": ["8035.T", "6146.T"],
    "KLAC": ["6920.T", "6857.T"],              # Lasertec, Advantest
    "ASML": ["6920.T", "8035.T"],
    "TER":  ["6857.T", "6526.T"],              # Advantest, Socionext
    # Semiconductor design
    "NVDA": ["6857.T", "6723.T", "4235.T"],    # Advantest, Renesas, Screen Holdings
    "AMD":  ["6723.T", "6526.T"],
    "AVGO": ["6723.T", "8035.T"],
    # Foundry
    "TSM":  ["4063.T", "3436.T"],              # Shin-Etsu Chemical, SUMCO
    # EDA
    "SNPS": ["4543.T"],                        # Terumo (test/measurement proxy)
    # Medical devices
    "ISRG": ["6869.T", "7741.T"],              # Sysmex, Hoya
    "ABT":  ["4543.T", "6869.T"],
    # Industrial automation
    "ROK":  ["6201.T", "6301.T"],              # Toyota Industries, Komatsu
    "HON":  ["6701.T", "6702.T"],              # NEC, Fujitsu
    # Semiconductor materials
    "EMN":  ["4063.T", "3436.T", "4183.T"],    # Shin-Etsu, SUMCO, Mitsui Chem
    # EV
    "TSLA": ["7203.T", "7267.T", "6752.T"],    # Toyota, Honda, Panasonic
}

# Screening thresholds
VOLUME_SPIKE_RATIO = 1.5       # 5-day avg volume / 20-day avg volume
SECTOR_VOLUME_RATIO = 1.5      # sector ETF volume spike threshold
PRICE_FROM_52W_HIGH = 0.15     # within 15% of 52-week high
RSI_MIN = 45
RSI_MAX = 72
RS_LOOKBACK = 20               # days for relative strength calculation
LAG_DAYS_JP = 3                # expected Japan lag after US signal
