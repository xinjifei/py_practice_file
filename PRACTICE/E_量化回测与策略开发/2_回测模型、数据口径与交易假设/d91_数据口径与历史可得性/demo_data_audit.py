"""教师演示：用不同职责的数据检查公司行为、成交条件和历史股票池。"""

from datetime import date


def economic_return(
    previous_close: float,
    current_close: float,
    split_ratio: float = 1.0,
    cash_per_old_share: float = 0.0,
) -> float:
    """计算持有一股旧股票跨过公司行为后的经济收益。

    previous_close：上一交易日每股收盘价。
    current_close：当前交易日公司行为后的每股收盘价。
    split_ratio：一股旧股票变成多少股新股票；无拆股时为 1。
    cash_per_old_share：一股旧股票在本区间收到的现金；无分红时为 0。
    """
    # 一股旧股票到今天变成 split_ratio 股，再加上收到的现金。
    ending_value = split_ratio * current_close + cash_per_old_share
    # 与昨天一股的价值比较，得到真实持有期间的收益。
    return ending_value / previous_close - 1


# 这组数据只用于演示，与学生练习的数据必须不同。
bars = [
    {
        "date": date(2024, 6, 3),
        "close": 90.0,
        "split_ratio": 1.0,
        "cash": 0.0,
        "tradable": True,
    },
    {
        "date": date(2024, 6, 4),
        "close": 30.0,
        "split_ratio": 3.0,
        "cash": 0.0,
        "tradable": True,
    },
    {
        "date": date(2024, 6, 5),
        "close": 27.0,
        "split_ratio": 1.0,
        "cash": 3.0,
        "tradable": True,
    },
    {
        "date": date(2024, 6, 6),
        "close": 28.0,
        "split_ratio": 1.0,
        "cash": 0.0,
        "tradable": False,
    },
]


# 从第二行起，每天都分别计算“只看原价”和“考虑公司行为”两种收益。
for previous, current in zip(bars, bars[1:]):
    # 原始价格涨跌不知道拆股和现金分红，会把公司行为误认为市场盈亏。
    raw_return = current["close"] / previous["close"] - 1
    # 经济收益把股票数量变化和现金放回同一份持仓权益中。
    total_return = economic_return(
        previous_close=previous["close"],
        current_close=current["close"],
        split_ratio=current["split_ratio"],
        cash_per_old_share=current["cash"],
    )
    print(
        f"{current['date']} 原价涨跌={raw_return:.2%}，"
        f"经济收益={total_return:.2%}"
    )

    # 假设策略每天都想成交；价格存在不等于当天有成交机会。
    if current["tradable"]:
        print("  成交检查：允许尝试按真实成交价模拟")
    else:
        print("  成交检查：停牌，价格可用于估值时也不能假设成交")


def symbols_known_on(
    membership: list[dict[str, object]],
    as_of: date,
) -> set[str]:
    """返回指定历史日期已经生效且尚未退出的股票。

    membership：包含 symbol、effective_from、effective_to 的历史成员记录。
    as_of：回测正在模拟的历史日期，而不是今天查询数据库的日期。
    """
    result = set()
    for row in membership:
        # effective_to 为 None 表示到数据截止日仍未退出。
        not_exited = row["effective_to"] is None or as_of < row["effective_to"]
        if row["effective_from"] <= as_of and not_exited:
            result.add(row["symbol"])
    return result


# 历史成员表保存“何时进入、何时退出”，不只保存今天的快照。
membership_history = [
    {
        "symbol": "甲公司",
        "effective_from": date(2018, 1, 1),
        "effective_to": None,
    },
    {
        "symbol": "乙公司",
        "effective_from": date(2018, 1, 1),
        "effective_to": date(2021, 1, 1),
    },
    {
        "symbol": "丙公司",
        "effective_from": date(2022, 1, 1),
        "effective_to": None,
    },
]

# 2024 年查询到的当前快照只剩甲、丙；拿它回测 2020 年会漏掉乙并提前加入丙。
today_snapshot = {"甲公司", "丙公司"}
historical_snapshot = symbols_known_on(membership_history, date(2020, 6, 1))
print(f"今天股票池：{sorted(today_snapshot)}")
print(f"2020-06-01 当时股票池：{sorted(historical_snapshot)}")
print(f"误删的历史成员：{sorted(historical_snapshot - today_snapshot)}")
print(f"偷看到的未来成员：{sorted(today_snapshot - historical_snapshot)}")
