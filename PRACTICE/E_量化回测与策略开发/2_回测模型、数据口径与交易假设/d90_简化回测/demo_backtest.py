"""教师演示：收盘产生目标，下一期开盘成交，再用收盘价估值。"""

# 每行是一日的开盘价和收盘价；这里只用教学用的理想价格。
bars = [
    (10, 10),
    (10, 9),
    (10, 12),
    (12, 14),
    (14, 8),
    (8, 7),
    (7, 13),
    (13, 12),
]

# 初始现金是 100 元，初始持仓为零。
cash = 100.0
shares = 0

# None 表示此前没有可执行的新目标，尤其覆盖均线尚未形成的预热期。
pending_target = None

# 收盘序列只存已经走到的交易日，避免读到未来价格。
closes = []

# 初始权益是收益率的第一个比较基准。
previous_equity = cash

# enumerate 的第一个参数 bars 是被遍历的日线，第二个参数 start=1 让日号从 1 开始。
for day, (open_price, close_price) in enumerate(bars, start=1):
    # 今天开盘只处理昨天收盘后已经确定的目标。
    if pending_target is not None and pending_target != shares:
        # 这里只允许目标为 0 或 1 股；交易数量由目标减去已有股数得到。
        quantity = pending_target - shares
        # 买入时 quantity 为正，现金减少；卖出时为负，现金增加。
        cash -= quantity * open_price
        # 成交后才更新持仓，假设订单能按开盘价全部成交且没有费用。
        shares += quantity
        # 输出成交，用于核对信号日与成交日没有重叠。
        print(f"第{day}天开盘成交：{quantity:+d}股，价格{open_price}")

    # 把今天收盘价加入历史，此时今天完整日线才可用于均线计算。
    closes.append(close_price)

    # 现金加上收盘持仓市值，得到今天收盘权益；未卖出的股票也计价。
    equity = cash + shares * close_price
    # 本期权益与上一期收盘权益相比；第一天与初始现金相比。
    period_return = equity / previous_equity - 1
    # 更新基准，供下一交易日计算周期收益。
    previous_equity = equity

    # 至少有 3 个已知收盘价时，才同时具备 2 日和 3 日均线。
    if len(closes) >= 3:
        # sum 的参数 closes[-2:] 是最近两个已知收盘价，除以 2 得到短均线。
        fast = sum(closes[-2:]) / 2
        # sum 的参数 closes[-3:] 是最近三个已知收盘价，除以 3 得到长均线。
        slow = sum(closes[-3:]) / 3
        # 短线更高则目标为 1 股，更低则目标为 0 股。
        if fast > slow:
            pending_target = 1
        elif fast < slow:
            pending_target = 0
        else:
            # 均线相等时维持现有持仓；这是本演示明确设定的规则。
            pending_target = shares
    else:
        # 预热期没有完整信号，因此不产生新订单。
        pending_target = None

    # 输出逐日状态，让账户流水可以与规则和时间线逐行核对。
    print(
        f"第{day}天收盘：现金{cash:.2f}，持仓{shares}股，"
        f"权益{equity:.2f}，本期收益{period_return:.2%}，"
        f"下期目标{pending_target}"
    )

# 末日若仍持仓，最终权益已包含它的收盘市值，不要求强行卖出。
print(f"期末：持仓{shares}股，最终权益{previous_equity:.2f}")
