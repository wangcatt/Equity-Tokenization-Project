import { expect } from "chai";
import hre from "hardhat";

describe("ERC20Baseline", function () {
  let token: any;
  let owner: any, alice: any, bob: any;
  let ethers: any;

  beforeEach(async function () {
    // 适配 Hardhat 3 的推荐语法
    const connection = await hre.network.getOrCreate();
    ethers = connection.ethers;

    [owner, alice, bob] = await ethers.getSigners();

    const Token = await ethers.getContractFactory("ERC20Baseline");
    token = await Token.deploy();
    await token.waitForDeployment();

    await token.mint(alice.address, ethers.parseEther("100"));
  });

  it("合法转账：alice 转 10 给 bob，余额正确并打印 Gas", async function () {
    const tx = await token.connect(alice).transfer(bob.address, ethers.parseEther("10"));
    const receipt = await tx.wait();

    expect(await token.balanceOf(bob.address)).to.equal(ethers.parseEther("10"));
    expect(await token.balanceOf(alice.address)).to.equal(ethers.parseEther("90"));

    console.log(`\n      ⛽ 合法转账 Gas 消耗: ${receipt.gasUsed.toString()}`);
  });

  it("违规转账：bob 余额为 0，转 10 应该被拒绝 (revert)", async function () {
    // 换成 Hardhat 3 推荐的语法：.to.be.revert(ethers)
    await expect(
      token.connect(bob).transfer(alice.address, ethers.parseEther("10"))
    ).to.be.revert(ethers); 
    
    console.log(`\n      ❌ 违规转账已被成功拦截`);
  });
});