import hre from "hardhat";
import * as fs from "fs";

async function main() {
  console.log("⏳ 开始部署合约并测量 Gas...");
  const connection = await hre.network.getOrCreate();
  const ethers = connection.ethers;
  const [owner, alice, bob] = await ethers.getSigners();

  const csvRows: string[] = ["architecture,scenario,success,gas_used"];

  // 1. ERC20Baseline
  const Token20 = await ethers.getContractFactory("ERC20Baseline");
  const token20 = await Token20.deploy();
  await token20.waitForDeployment();
  await token20.mint(alice.address, ethers.parseEther("1000"));
  
  const tx20 = await token20.connect(alice).transfer(bob.address, ethers.parseEther("10"));
  const rc20 = await tx20.wait();
  csvRows.push(`ERC20Baseline,A_Open_Transfer,true,${rc20?.gasUsed.toString()}`);

  // 2. ERC1400Style
  const Token1400 = await ethers.getContractFactory("ERC1400Style");
  const token1400 = await Token1400.deploy();
  await token1400.waitForDeployment();
  const GENERAL = ethers.keccak256(ethers.toUtf8Bytes("GENERAL"));
  await token1400.mintToPartition(alice.address, ethers.parseEther("1000"), GENERAL);
  
  const tx1400 = await token1400.connect(alice).transfer(bob.address, ethers.parseEther("10"));
  const rc1400 = await tx1400.wait();
  csvRows.push(`ERC1400Style,A_Open_Transfer,true,${rc1400?.gasUsed.toString()}`);

  // 3. ERC3643Style
  const Token3643 = await ethers.getContractFactory("ERC3643Style");
  const token3643 = await Token3643.deploy();
  await token3643.waitForDeployment();
  await token3643.setInvestorStatus(alice.address, true, false);
  await token3643.setInvestorStatus(bob.address, true, false);
  await token3643.mint(alice.address, ethers.parseEther("1000"));
  
  const tx3643 = await token3643.connect(alice).transfer(bob.address, ethers.parseEther("10"));
  const rc3643 = await tx3643.wait();
  csvRows.push(`ERC3643Style,A_Open_Transfer,true,${rc3643?.gasUsed.toString()}`);

  // 写入 CSV
  if (!fs.existsSync("results")) {
    fs.mkdirSync("results");
  }
  fs.writeFileSync("results/gas_raw.csv", csvRows.join("\n"));
  console.log("✅ Gas 测量完成，结果已保存至 results/gas_raw.csv");
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});