# simulation/monte_carlo.py

import random
import pandas as pd
from config import (
    GAS_COSTS, 
    NUM_INVESTORS, 
    NUM_TRANSACTIONS, 
    RANDOM_SEED, 
    DEFAULT_WHITELIST_RATIO, 
    DEFAULT_LOCKUP_RATIO, 
    DEFAULT_REVOKED_RATIO
)
from compliance import check_transfer

def generate_investors(num, whitelist_ratio, lockup_ratio, revoked_ratio):
    """生成不同类型的投资者代理"""
    investors = []
    for i in range(num):
        investors.append({
            'id': i,
            'is_approved': random.random() < whitelist_ratio,
            'is_revoked': random.random() < revoked_ratio,
            # 假设当前时间从0开始，锁定期截止时间随机分配
            'lockup_until': 1000 if random.random() < lockup_ratio else 0, 
            # 90%的人在GENERAL分区，10%的人在LOCKED分区
            'partition': 'GENERAL' if random.random() > 0.1 else 'LOCKED' 
        })
    return investors

def run_simulation(architecture, whitelist_ratio, lockup_ratio, revoked_ratio):
    """运行单次蒙特卡洛模拟"""
    random.seed(RANDOM_SEED) # 固定随机种子，保证结果可复现
    investors = generate_investors(NUM_INVESTORS, whitelist_ratio, lockup_ratio, revoked_ratio)
    
    records = []
    for tx_id in range(NUM_TRANSACTIONS):
        sender = random.choice(investors)
        receiver = random.choice(investors)
        current_time = random.randint(0, 2000) # 随机模拟交易发生的时间
        
        is_success, reason = check_transfer(architecture, sender, receiver, current_time)
        
        # 计算本次交易的Gas消耗 (失败也会扣Gas)
        # 为了体现合规成本，如果失败，假设Gas消耗为成功时的 60% (执行到一半revert)
        actual_gas = GAS_COSTS[architecture] if is_success else GAS_COSTS[architecture] * 0.6
        
        records.append({
            'architecture': architecture,
            'tx_id': tx_id,
            'success': is_success,
            'gas_used': actual_gas,
            'failure_reason': reason
        })
        
    return pd.DataFrame(records)

if __name__ == "__main__":
    print("="*50)
    print("🚀 开始运行蒙特卡洛模拟 (Monte Carlo Simulation)")
    print("="*50)
    
    architectures = ["ERC20", "ERC1400", "ERC3643"]
    all_results = []
    summary_data = []
    
    for arch in architectures:
        # 运行单次模拟
        df = run_simulation(arch, DEFAULT_WHITELIST_RATIO, DEFAULT_LOCKUP_RATIO, DEFAULT_REVOKED_RATIO)
        all_results.append(df)
        
        # 提取核心统计指标
        total_tx = len(df)
        success_count = df['success'].sum()
        fail_count = total_tx - success_count
        success_rate = (success_count / total_tx) * 100
        
        avg_gas = df['gas_used'].mean()
        total_gas = df['gas_used'].sum()  # 核心指标：总Gas消耗成本
        
        # 打印格式化结果
        print(f"\n📌 [{arch}] 架构")
        print(f"  - 交易成功率: {success_rate:.2f}%")
        print(f"  - 失败/拦截次数: {fail_count} 次")
        print(f"  - 平均单笔 Gas: {avg_gas:,.2f}")
        print(f"  - 总 Gas 成本: {total_gas:,.0f} (这是真金白银的摩擦成本)")
        
        # 收集汇总数据，供前端 Sandbox 或报告使用
        summary_data.append({
            "架构": arch,
            "总尝试次数": total_tx,
            "成功次数": success_count,
            "失败次数": fail_count,
            "成功率(%)": round(success_rate, 2),
            "平均单笔Gas": round(avg_gas, 2),
            "总Gas成本": round(total_gas, 2)
        })
        
    # 保存详细记录（每笔交易的数据）
    final_df = pd.concat(all_results)
    detail_file = "monte_carlo_results.csv"
    final_df.to_csv(detail_file, index=False)
    
    # 保存汇总数据（三种架构对比的结果）
    summary_df = pd.DataFrame(summary_data)
    summary_file = "summary_metrics.csv"
    summary_df.to_csv(summary_file, index=False)
    
    print("\n" + "="*50)
    print(f"✅ 模拟完成！")
    print(f"✅ 详细交易记录已保存至: {detail_file}")
    print(f"✅ 架构汇总指标已保存至: {summary_file}")
    print("="*50)