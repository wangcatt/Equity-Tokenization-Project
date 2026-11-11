# simulation/sensitivity.py
import pandas as pd
from monte_carlo import run_simulation
from config import DEFAULT_LOCKUP_RATIO, DEFAULT_REVOKED_RATIO

def run_sensitivity():
    print("开始敏感性分析...")
    results = []
    
    # 改变白名单比例，从 50% 到 100%
    whitelist_ratios = [0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
    
    for ratio in whitelist_ratios:
        # 只测 ERC3643 架构的敏感性
        df = run_simulation("ERC3643", ratio, DEFAULT_LOCKUP_RATIO, DEFAULT_REVOKED_RATIO)
        success_rate = df['success'].mean() * 100
        
        results.append({
            'whitelist_ratio': ratio,
            'success_rate': success_rate
        })
        
    sens_df = pd.DataFrame(results)
    sens_df.to_csv("sensitivity_analysis.csv", index=False)
    print("敏感性分析完成，数据已保存至 sensitivity_analysis.csv")

if __name__ == "__main__":
    run_sensitivity()