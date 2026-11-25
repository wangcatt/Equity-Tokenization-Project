def check_transfer(architecture, sender, receiver, current_time, issuer_type="retail"):
    """
    模拟智能合约的合规检查逻辑。
    返回: (is_success: bool, failure_reason: str)
    """
    is_success = False
    reason = "Success"

    if architecture == "ERC20":
        is_success = True
        
    elif architecture == "ERC1400":
        # 静态限制
        if sender.get('partition') != 'GENERAL':
            reason = "Insufficient GENERAL partition balance"
        else:
            is_success = True
            
    elif architecture == "ERC3643":
        # 动态合规限制
        if sender.get('is_revoked', False):
            reason = "Sender revoked"
        elif sender.get('lockup_until', 0) > current_time:
            reason = "Sender in lockup"
        elif not receiver.get('is_approved', False) or receiver.get('is_revoked', False):
            reason = "Recipient not approved or revoked"
        else:
            is_success = True
            
    # 混合架构：必须同时在GENERAL分区，且在白名单中
    elif architecture == "HYBRID":
        if sender.get('partition') != 'GENERAL':
            reason = "Not in GENERAL partition"
        elif not sender.get('is_approved', False) or not receiver.get('is_approved', False):
            reason = "Not whitelisted"
        else:
            is_success = True
    
    return is_success, reason