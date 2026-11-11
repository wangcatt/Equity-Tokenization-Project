# simulation/compliance.py

def check_transfer(architecture, sender, receiver, current_time):
    """
    模拟智能合约的合规检查逻辑。
    返回: (is_success: bool, failure_reason: str)
    """
    if architecture == "ERC20":
        # ERC20无额外限制，直接成功
        return True, "Success"

    elif architecture == "ERC1400":
        # 规则：只能从 GENERAL 分区转出代币
        # 我们假设 sender 的 dictionary 中有一个 'partition' 字段
        if sender.get('partition') != 'GENERAL':
            return False, "Insufficient GENERAL partition balance"
        return True, "Success"

    elif architecture == "ERC3643":
        # 规则优先级对齐A的测试用例
        # 1. 发送方是否被撤销
        if sender.get('is_revoked', False):
            return False, "Sender revoked"
        
        # 2. 发送方是否在锁定期
        if sender.get('lockup_until', 0) > current_time:
            return False, "Sender in lockup"
            
        # 3. 接收方是否未授权或已被撤销
        if not receiver.get('is_approved', False) or receiver.get('is_revoked', False):
            return False, "Recipient not approved or revoked"
            
        return True, "Success"

    else:
        return False, "Unknown Architecture"