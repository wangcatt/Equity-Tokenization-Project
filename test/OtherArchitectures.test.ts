import { expect } from "chai";
import hre from "hardhat";

describe("Other Architectures", function () {
  let ethers: any;

  beforeEach(async function () {
    const connection = await hre.network.getOrCreate();
    ethers = connection.ethers;
  });

  it("ERC1400Style: GENERAL 可以转账，LOCKED 应该被拒绝", async function () {
    const [owner, alice, bob] = await ethers.getSigners();
    const Token = await ethers.getContractFactory("ERC1400Style");
    const token = await Token.deploy();
    await token.waitForDeployment();

    const GENERAL = ethers.keccak256(ethers.toUtf8Bytes("GENERAL"));
    const LOCKED = ethers.keccak256(ethers.toUtf8Bytes("LOCKED"));

    // 给 alice 铸造 GENERAL 和 LOCKED 的代币
    await token.mintToPartition(alice.address, ethers.parseEther("10"), GENERAL);
    await token.mintToPartition(alice.address, ethers.parseEther("5"), LOCKED);

    // 1. GENERAL 转账成功 (使用新语法)
    await expect(token.connect(alice).transfer(bob.address, ethers.parseEther("5")))
      .to.not.be.revert(ethers);
    
    // 2. 试图从 LOCKED 转账（余额不够会报错，使用新语法）
    await expect(token.connect(alice).transfer(bob.address, ethers.parseEther("10")))
      .to.be.revert(ethers);
  });

  it("ERC3643Style: 未授权接收方应该被拒绝，授权后成功", async function () {
    const [owner, alice, bob] = await ethers.getSigners();
    const Token = await ethers.getContractFactory("ERC3643Style");
    const token = await Token.deploy();
    await token.waitForDeployment();

    // 授权 alice
    await token.setInvestorStatus(alice.address, true, false);
    await token.mint(alice.address, ethers.parseEther("100"));

    // 1. bob 未授权，alice 转给 bob 应该失败
    await expect(token.connect(alice).transfer(bob.address, ethers.parseEther("10")))
      .to.be.revert(ethers);

    // 2. 授权 bob
    await token.setInvestorStatus(bob.address, true, false);
    
    // 3. 再次转账成功
    await expect(token.connect(alice).transfer(bob.address, ethers.parseEther("10")))
      .to.not.be.revert(ethers);

    // 4. 锁定 alice，转账应该失败
    const latestBlock = await ethers.provider.getBlock("latest");
    await token.setLockup(alice.address, latestBlock.timestamp + 86400);
    
    await expect(token.connect(alice).transfer(bob.address, ethers.parseEther("10")))
      .to.be.revert(ethers);
  });
    it("ERC3643Style: 可配置的KYC与锁定期到期测试 (Responding to Feedback)", async function () {
    const [owner, alice, bob] = await ethers.getSigners();
    const Token = await ethers.getContractFactory("ERC3643Style");
    const token = await Token.deploy();
    await token.waitForDeployment();

    // 初始状态：KYC开启，bob未授权
    await token.setInvestorStatus(alice.address, true, false);
    await token.mint(alice.address, ethers.parseEther("100"));

    // 1. 违规拦截：bob未授权，转账失败
    await expect(token.connect(alice).transfer(bob.address, ethers.parseEther("10")))
      .to.be.revert(ethers);

    // 2. 参数配置：管理员关闭KYC强制要求 (模拟监管放宽)
    await token.setKycEnforcement(false);
    
    // 3. 此时转账应该成功
    await expect(token.connect(alice).transfer(bob.address, ethers.parseEther("10")))
      .to.not.be.revert(ethers);

    // 4. 生命周期模拟：锁定 Alice 1天
    const latestBlock = await ethers.provider.getBlock("latest");
    await token.setLockup(alice.address, latestBlock.timestamp + 86400);
    
    // 5. 锁定期内转账失败
    await expect(token.connect(alice).transfer(bob.address, ethers.parseEther("10")))
      .to.be.revert(ethers);

    // 6. 模拟时间流逝 (Hardhat特有功能，直接跳过24小时)
    await ethers.provider.send("evm_increaseTime", [86400]);
    await ethers.provider.send("evm_mine", []); // 挖一个新区块让时间生效
    
    // 7. 锁定到期后，转账成功
    await expect(token.connect(alice).transfer(bob.address, ethers.parseEther("10")))
      .to.not.be.revert(ethers);
  });
});