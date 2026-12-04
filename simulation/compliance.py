
def check_transfer(
    architecture,
    sender,
    receiver,
    current_time,
    issuer_type="retail"
):
    """
    模拟不同智能合约架构的合规检查。

    返回：
        is_success: bool
        failure_reason: str

    注意：
    1. 保留原有四种架构的核心规则。
    2. 不额外给 HYBRID 增加撤销和时间锁检查。
    3. 失败原因细化，便于后续统计分析。
    """

    # -------------------------
    # ERC20: Unrestricted baseline
    # -------------------------
    if architecture == "ERC20":
        return True, "Success"

    # -------------------------
    # ERC1400: Partition-based restriction
    # -------------------------
    elif architecture == "ERC1400":

        if sender.get("partition") != "GENERAL":
            return False, "Sender not in GENERAL partition"

        return True, "Success"

    # -------------------------
    # ERC3643: Identity-based compliance
    # -------------------------
    elif architecture == "ERC3643":

        # Check 1: Sender revocation
        if sender.get("is_revoked", False):
            return False, "Sender revoked"

        # Check 2: Sender lock-up
        if sender.get("lockup_until", 0) > current_time:
            return False, "Sender in lockup"

        # Check 3: Receiver approval
        if not receiver.get("is_approved", False):
            return False, "Receiver not approved"

        # Check 4: Receiver revocation
        if receiver.get("is_revoked", False):
            return False, "Receiver revoked"

        return True, "Success"

    # -------------------------
    # HYBRID: Partition + whitelist
    # -------------------------
    elif architecture == "HYBRID":

        # Check 1: Sender partition
        if sender.get("partition") != "GENERAL":
            return False, "Sender not in GENERAL partition"

        # Check 2: Sender approval
        if not sender.get("is_approved", False):
            return False, "Sender not approved"

        # Check 3: Receiver approval
        if not receiver.get("is_approved", False):
            return False, "Receiver not approved"

        return True, "Success"

    # -------------------------
    # Unknown architecture
    # -------------------------
    else:
        raise ValueError(
            f"Unknown architecture: {architecture}"
        )
