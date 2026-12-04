# simulation/config.py

# 成员A提供的真实Gas数据（基于场景A基础转账）
GAS_COSTS = {
    "ERC20": 52143,
    "ERC1400": 80306,
    "ERC3643": 61192,
    "HYBRID": 70000    
}

# 模拟全局参数
NUM_INVESTORS = 1000         # 投资者总数
NUM_TRANSACTIONS = 1000     # 总交易尝试次数
RANDOM_SEED = 42            # 固定随机种子，保证结果可复现
# NUM_SEEDS = 50               # 运行 50 个不同的随机种子

# 默认合规参数
DEFAULT_WHITELIST_RATIO = 0.7  # 默认70%的投资者在白名单
DEFAULT_LOCKUP_RATIO = 0.2     # 默认20%的投资者处于锁定期
DEFAULT_REVOKED_RATIO = 0.1    # 默认10%的投资者被撤销资格