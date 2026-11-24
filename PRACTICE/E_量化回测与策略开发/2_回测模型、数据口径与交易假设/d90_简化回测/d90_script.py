"""D90：由现金与持仓市值计算逐期权益、周期收益和资金曲线。

数据：practice_data_source/index_daily/000300.csv（沪深300 指数日线）。
交易假设：收盘给出目标仓位，下一交易日开盘按开盘价成交，不计费用和滑点，
          允许小数份额（指数点位作为价格）。
"""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import PercentFormatter

INITIAL_CASH = 10000.0
START_DATE = "2025-01-01"
END_DATE = "2025-12-31"
ENTRY_SIGNAL_DAY = 50          # 第 50 个交易日收盘给出信号
ENTRY_TARGET_WEIGHT = 0.50
EXIT_SIGNAL_DAYS_FROM_END = 50  # 倒数第 50 个交易日收盘给出信号
EXIT_TARGET_WEIGHT = 0.00

SCRIPT_DIR = Path(__file__).resolve().parent
DATA_FILE = (
    Path.home()
    / "stu/py_practice_file/practice_data_source/index_daily/000300.csv"
)
OUTPUT_DIR = SCRIPT_DIR / "output"
DAILY_FILE = OUTPUT_DIR / "d90_daily_account.csv"
CHART_FILE = OUTPUT_DIR / "d90_equity_curve.png"


def load_bars() -> pd.DataFrame:
    """读取沪深300日线，并按日期区间截取。"""
    bars = pd.read_csv(
        DATA_FILE,
        encoding="utf-8-sig",
        usecols=["date", "open", "close"],
        parse_dates=["date"],
    )
    bars = bars[(bars["date"] >= START_DATE) & (bars["date"] <= END_DATE)]
    bars = bars.reset_index(drop=True)

    if len(bars) < 100:
        raise ValueError(f"交易日不足 100 天，实际 {len(bars)} 天")
    return bars


def run_backtest(bars: pd.DataFrame) -> pd.DataFrame:
    """逐日更新现金、持仓、权益和周期收益。"""
    exit_signal_index = len(bars) - EXIT_SIGNAL_DAYS_FROM_END
    signals = {
        ENTRY_SIGNAL_DAY - 1: ENTRY_TARGET_WEIGHT,
        exit_signal_index: EXIT_TARGET_WEIGHT,
    }

    cash = INITIAL_CASH
    shares = 0.0
    pending_target = None
    previous_equity = INITIAL_CASH
    records = []

    for index, bar in bars.iterrows():
        open_price = float(bar["open"])
        close_price = float(bar["close"])

        traded_shares = 0.0
        if pending_target is not None:
            equity_at_open = cash + shares * open_price
            target_value = pending_target * equity_at_open
            traded_shares = (target_value - shares * open_price) / open_price
            cash -= traded_shares * open_price
            shares += traded_shares
            pending_target = None

        equity = cash + shares * close_price
        period_return = equity / previous_equity - 1
        previous_equity = equity

        records.append(
            {
                "day": index + 1,
                "date": bar["date"],
                "open": open_price,
                "close": close_price,
                "traded_shares": traded_shares,
                "cash": cash,
                "shares": shares,
                "equity": equity,
                "period_return": period_return,
                "target_weight": None,
            }
        )

        if index in signals:
            pending_target = signals[index]
            records[-1]["target_weight"] = pending_target

    result = pd.DataFrame(records)
    equity_gap = (
        result["cash"] + result["shares"] * result["close"] - result["equity"]
    ).abs().max()
    assert equity_gap < 1e-9
    return result


def check_end_position_valuation() -> None:
    """单独核对：期末未卖出的持仓按收盘价计入权益。"""
    cash = INITIAL_CASH
    buy_price = 10.0
    shares = 500.0
    cash -= shares * buy_price
    end_close = 12.0
    position_value = shares * end_close
    equity = cash + position_value

    print("\n期末未平仓核对")
    print(f"买入 500.00 股，价格 {buy_price:.2f}，剩余现金 {cash:.2f}")
    print(f"期末收盘 {end_close:.2f}，未平仓市值 {position_value:.2f}")
    print(f"期末权益 = {cash:.2f} + {position_value:.2f} = {equity:.2f}")
    assert equity == 11000.0
    assert equity == cash + shares * end_close


def print_rows(result: pd.DataFrame, indices: list[int], title: str) -> None:
    """按交易日序号打印账户行。"""
    rows = result.iloc[indices].copy()
    rows["date"] = rows["date"].dt.strftime("%Y-%m-%d")
    rows["period_return"] = rows["period_return"].map(lambda x: f"{x:.4%}")
    rows["target_weight"] = rows["target_weight"].map(
        lambda x: "" if pd.isna(x) else f"{x:.0%}"
    )
    columns = [
        "day", "date", "open", "close", "traded_shares",
        "cash", "shares", "equity", "period_return", "target_weight",
    ]
    print(f"\n{title}")
    print(rows[columns].to_string(index=False, float_format=lambda x: f"{x:.2f}"))


def plot_equity(result: pd.DataFrame) -> None:
    """绘制资金曲线、周期收益与仓位比例。"""
    plt.rcParams["font.sans-serif"] = [
        "Arial Unicode MS",
        "PingFang SC",
        "Microsoft YaHei",
        "SimHei",
        "DejaVu Sans",
    ]
    plt.rcParams["axes.unicode_minus"] = False

    fig, (ax_equity, ax_return, ax_weight) = plt.subplots(
        3,
        1,
        figsize=(11, 8.5),
        sharex=True,
        gridspec_kw={"height_ratios": [3, 1.2, 1]},
    )

    ax_equity.plot(
        result["date"],
        result["equity"],
        color="#1f77b4",
        linewidth=1.8,
        label="权益",
    )
    trades = result[result["traded_shares"] != 0]
    for _, row in trades.iterrows():
        is_buy = row["traded_shares"] > 0
        label = "买入" if is_buy else "卖出"
        ax_equity.scatter(
            row["date"],
            row["equity"],
            color="#d62728",
            s=36,
            zorder=5,
        )
        ax_equity.annotate(
            label,
            (row["date"], row["equity"]),
            textcoords="offset points",
            xytext=(0, -18 if is_buy else 9),
            ha="center",
            va="top" if is_buy else "bottom",
        )
    ax_equity.axhline(
        INITIAL_CASH,
        color="gray",
        linestyle=":",
        linewidth=1,
        label="初始现金",
    )
    ax_equity.set_ylabel("资金曲线（元）")
    ax_equity.set_title(f"沪深300 简化回测：{START_DATE} 至 {END_DATE}")
    ax_equity.grid(True, alpha=0.3)
    ax_equity.legend(loc="upper left")

    ax_return.plot(
        result["date"],
        result["period_return"],
        color="#ff7f0e",
        linewidth=1.2,
    )
    ax_return.axhline(0, color="gray", linewidth=1)
    ax_return.set_ylabel("周期收益")
    ax_return.yaxis.set_major_formatter(PercentFormatter(xmax=1.0, decimals=1))
    ax_return.grid(True, alpha=0.3)

    position_weight = result["shares"] * result["close"] / result["equity"]
    ax_weight.step(
        result["date"],
        position_weight,
        where="post",
        color="#2ca02c",
        linewidth=1.8,
    )
    ax_weight.set_ylabel("仓位比例")
    ax_weight.set_ylim(-0.02, 0.6)
    ax_weight.yaxis.set_major_formatter(PercentFormatter(xmax=1.0))
    ax_weight.grid(True, alpha=0.3)
    ax_weight.set_xlabel("日期")

    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(CHART_FILE, dpi=150)
    plt.close(fig)


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    bars = load_bars()
    result = run_backtest(bars)

    result.rename(
        columns={
            "day": "交易日序号",
            "date": "日期",
            "open": "开盘",
            "close": "收盘",
            "traded_shares": "成交数量",
            "cash": "现金",
            "shares": "持仓",
            "equity": "权益",
            "period_return": "周期收益",
            "target_weight": "收盘目标仓位",
        }
    ).to_csv(DAILY_FILE, index=False, encoding="utf-8-sig")

    entry_exec_index = ENTRY_SIGNAL_DAY
    exit_signal_index = len(result) - EXIT_SIGNAL_DAYS_FROM_END
    print_rows(
        result,
        [ENTRY_SIGNAL_DAY - 1, entry_exec_index],
        "第50天信号与第51天开盘成交",
    )
    print_rows(
        result,
        [exit_signal_index, exit_signal_index + 1],
        "倒数第50天信号与下一交易日开盘成交",
    )

    final = result.iloc[-1]
    cumulative_return = final["equity"] / INITIAL_CASH - 1
    print("\n回测汇总")
    print(f"初始现金：{INITIAL_CASH:.2f}")
    print(f"期末权益：{final['equity']:.2f}")
    print(f"累计收益率：{cumulative_return:.4%}")
    print(f"期末持仓：{final['shares']:.2f} 股")

    check_end_position_valuation()

    plot_equity(result)
    print(f"\n逐日账户已保存：{DAILY_FILE}")
    print(f"资金曲线已保存：{CHART_FILE}")


if __name__ == "__main__":
    main()
